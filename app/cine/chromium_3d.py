"""v9.7 (switch: chromium_3d_cards = haan):
Selective Chromium 3D Camera Cards (16:9 Long + 9:16 Shorts) with strict 84% Safe-Margin framing.
Used ONLY where genuinely needed (20-25% of video) so 75-80% stays clean full-screen 35mm visuals.
"""
import os
import json
import time
import shutil
import base64
import socket
import struct
import subprocess
import urllib.request
from pathlib import Path

from common import log


def _find_chromium():
    for name in ("chromium", "chromium-browser", "google-chrome"):
        p = shutil.which(name)
        if p:
            return p
    return None


class _MiniCDP:
    def __init__(self, ws_url):
        host_port, path = ws_url[5:].split("/", 1)
        host, port = host_port.split(":")
        self.sock = socket.create_connection((host, int(port)), timeout=15)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            f"GET /{path} HTTP/1.1\r\nHost: {host_port}\r\nUpgrade: websocket\r\n"
            f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            buf += self.sock.recv(4096)
        self.buf = buf.split(b"\r\n\r\n", 1)[1]
        self.mid = 0

    def _rx(self, n):
        while len(self.buf) < n:
            c = self.sock.recv(65536)
            if not c:
                raise EOFError("CDP WS closed")
            self.buf += c
        o, self.buf = self.buf[:n], self.buf[n:]
        return o

    def cdp(self, method, params=None):
        self.mid += 1
        mid = self.mid
        data = json.dumps({"id": mid, "method": method, "params": params or {}}).encode()
        mask = os.urandom(4)
        h = bytearray([0x81])
        if len(data) < 126:
            h.append(0x80 | len(data))
        elif len(data) < 65536:
            h.append(0x80 | 126)
            h.extend(struct.pack("!H", len(data)))
        else:
            h.append(0x80 | 127)
            h.extend(struct.pack("!Q", len(data)))
        h.extend(mask)
        self.sock.sendall(bytes(h) + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))
        while True:
            b1, b2 = self._rx(2)
            L = b2 & 0x7F
            if L == 126:
                L = struct.unpack("!H", self._rx(2))[0]
            elif L == 127:
                L = struct.unpack("!Q", self._rx(8))[0]
            pay = self._rx(L)
            if (b1 & 0x0F) == 1:
                msg = json.loads(pay.decode("utf-8", errors="ignore"))
                if msg.get("id") == mid:
                    return msg.get("result", {})

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass


def _build_card_html(kind, data, W, H):
    is_short = H > W
    safe_w = int(W * 0.84)
    title = str(data.get("title", "FACT BRIEF")).replace("<", "&lt;")[:48]
    sub = str(data.get("sub", "")).replace("<", "&lt;")[:140]
    hl = str(data.get("highlight", "")).replace("<", "&lt;")[:42]
    origin = str(data.get("origin", "INDIA")).replace("<", "&lt;")[:18]
    dest = str(data.get("dest", "WORLD")).replace("<", "&lt;")[:18]
    dist = str(data.get("dist", "")).replace("<", "&lt;")[:16]
    opts = [str(o).replace("<", "&lt;")[:42] for o in (data.get("options") or [])[:3]]

    if kind == "route_map":
        body = f"""
        <div class="stage">
          <div class="map-card">
            <svg viewBox="0 0 600 400" width="100%" height="100%">
              <g stroke="#24344d" stroke-width="1.5" fill="none">
                <ellipse cx="300" cy="200" rx="250" ry="150" stroke-dasharray="6 8"/>
                <ellipse cx="300" cy="200" rx="145" ry="88"/>
                <path d="M 40 340 Q 220 260, 320 200 T 560 90"/>
              </g>
              <path id="rline" d="M 115 305 Q 290 215, 485 110" fill="none" stroke="#ef4444" stroke-width="7" stroke-linecap="round" stroke-dasharray="560" stroke-dashoffset="560"/>
              <circle cx="115" cy="305" r="11" fill="#22c55e" stroke="#fff" stroke-width="3"/>
              <rect x="40" y="324" width="150" height="30" rx="6" fill="#0b1019" stroke="#f5b82e" stroke-width="2"/>
              <text x="115" y="344" text-anchor="middle" fill="#f8fafc" font-weight="900" font-size="13">{origin}</text>
              <g id="dpin" opacity="0">
                <circle cx="485" cy="110" r="12" fill="#ef4444" stroke="#fff" stroke-width="3"/>
                <rect x="410" y="60" width="150" height="30" rx="6" fill="#0b1019" stroke="#f5b82e" stroke-width="2"/>
                <text x="485" y="80" text-anchor="middle" fill="#f5b82e" font-weight="900" font-size="13">{dest}</text>
              </g>
              <g id="kbdg" opacity="0">
                <rect x="225" y="182" width="150" height="38" rx="8" fill="#f5b82e"/>
                <text x="300" y="207" text-anchor="middle" fill="#0b1019" font-weight="900" font-size="17">{dist or 'ROUTE'}</text>
              </g>
            </svg>
          </div>
        </div>"""
        anim_js = """
        const rp = easeOut(clamp(p / 0.68));
        document.getElementById("rline").style.strokeDashoffset = 560 * (1 - rp);
        document.getElementById("dpin").style.opacity = easeOut((rp - 0.6) / 0.4);
        document.getElementById("kbdg").style.opacity = easeOut((rp - 0.3) / 0.35);
        document.querySelector(".map-card").style.transform = `rotateX(${20 - 8*p}deg) rotateY(${-6 + 12*p}deg) scale(${0.94 + 0.06*p})`;
        """
    elif kind == "flowchart":
        cards_html = "".join(
            f'<div class="opt" id="opt{i}"><span class="otag">OPTION {i+1}</span><span class="otxt">{o}</span></div>'
            for i, o in enumerate(opts)
        )
        body = f"""
        <div class="stage">
          <div class="flow-wrap">
            <div class="fhead">{title}</div>
            {cards_html}
          </div>
        </div>"""
        anim_js = """
        [0,1,2].forEach(i => {
          const el = document.getElementById("opt" + i);
          if (!el) return;
          const e = easeOut((p - i*0.20) / 0.32);
          el.style.opacity = e;
          el.style.transform = `translateX(${(1-e)*80}px) translateZ(${20 + i*10}px)`;
        });
        document.querySelector(".flow-wrap").style.transform = `rotateY(${-5 + 10*p}deg)`;
        """
    else:
        # 3D Torn-Edge Newspaper Proof Card (safe margin locked)
        body = f"""
        <div class="stage">
          <div class="news-card">
            <div class="nmeta"><span>VERIFIED RECORD</span><span>DOCUMENTARY BRIEF</span></div>
            <div class="nhead">{title}</div>
            <div class="nbody">{sub} <span class="hlw">{hl}<span class="hlb" id="hlb"></span></span></div>
          </div>
        </div>"""
        anim_js = """
        const e = easeOut(p / 0.35);
        document.querySelector(".news-card").style.transform = `rotate(${2.2 - 1.5*p}deg) rotateY(${-8 + 14*p}deg) scale(${0.90 + 0.10*e})`;
        document.getElementById("hlb").style.width = (easeOut((p - 0.28) / 0.45) * 100) + "%";
        """

    return f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><style>
    *{{box-sizing:border-box;margin:0;padding:0}}
    html,body{{width:{W}px;height:{H}px;overflow:hidden;background:radial-gradient(circle at 50% 45%,#161f2e 0%,#070a10 80%);font-family:'Inter','Noto Sans Devanagari','DejaVu Sans',sans-serif;color:#f8fafc}}
    .stage{{width:{W}px;height:{H}px;display:flex;align-items:center;justify-content:center;perspective:1050px;padding:{int(H*0.08)}px {int(W*0.08)}px}}
    .map-card{{width:{safe_w}px;height:{int(safe_w * (0.72 if is_short else 0.56))}px;background:radial-gradient(circle,#182334 0%,#0b1019 80%);border:2px solid rgba(245,184,46,0.45);border-radius:14px;box-shadow:0 32px 70px rgba(0,0,0,0.88);overflow:hidden}}
    .flow-wrap{{width:{safe_w}px;display:flex;flex-direction:column;gap:14px;transform-style:preserve-3d}}
    .fhead{{background:#f5b82e;color:#0b1019;font-weight:900;font-size:{24 if is_short else 28}px;padding:12px 18px;border-radius:10px;text-align:center}}
    .opt{{background:#111827;border:2px solid rgba(245,184,46,0.65);border-radius:12px;padding:16px 20px;display:flex;flex-direction:column;gap:4px;opacity:0;box-shadow:0 18px 40px rgba(0,0,0,0.78)}}
    .otag{{color:#f5b82e;font-size:13px;font-weight:900;letter-spacing:1px}}
    .otxt{{color:#f8fafc;font-size:{20 if is_short else 22}px;font-weight:800}}
    .news-card{{width:{safe_w}px;background:linear-gradient(145deg,#f4ebd8 0%,#e7dac0 100%);color:#1c1917;padding:24px 26px 32px 26px;border-top:6px solid #1c1917;box-shadow:0 30px 65px rgba(0,0,0,0.88);clip-path:polygon(0 0,100% 0,100% 96%,94% 99%,86% 96%,78% 100%,68% 96%,58% 99%,48% 96%,38% 100%,28% 96%,18% 99%,8% 96%,0 99%)}}
    .nmeta{{display:flex;justify-content:space-between;font-size:12px;font-weight:800;color:#57534e;border-bottom:2px solid #292524;padding-bottom:6px;margin-bottom:10px}}
    .nhead{{font-family:'DejaVu Serif',Georgia,serif;font-size:{23 if is_short else 27}px;font-weight:900;line-height:1.2;margin-bottom:10px}}
    .nbody{{font-family:'DejaVu Serif',Georgia,serif;font-size:{16 if is_short else 18}px;line-height:1.5;color:#292524}}
    .hlw{{position:relative;display:inline-block;padding:1px 4px;font-weight:900;color:#0c0a09}}
    .hlb{{position:absolute;left:0;top:0;bottom:0;width:0%;background:rgba(250,204,21,0.82);z-index:-1}}
    </style></head><body>{body}<script>
    function clamp(v,a=0,b=1){{return Math.max(a,Math.min(b,v))}}
    function easeOut(t){{t=clamp(t);return 1-Math.pow(1-t,3)}}
    window.renderAt=function(p){{{anim_js}}};
    window.renderAt(0);
    </script></body></html>"""


def render_3d_card(kind, data, dur, out_path, W, H, style, fps=24):
    """Render a safe-margin 3D Chromium card MP4. Returns out_path or None on unavailable/skip."""
    if str(style.get("chromium_3d_cards", "haan")).strip().lower() in ("nahi", "no", "false", "0", "off"):
        return None
    chrome_bin = _find_chromium()
    if not chrome_bin:
        return None
    out_p = Path(out_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    port = 9230 + (os.getpid() % 50)
    chrome = subprocess.Popen([
        chrome_bin, "--headless=new", "--no-sandbox", "--disable-gpu-sandbox",
        "--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl",
        f"--remote-debugging-port={port}", f"--window-size={W},{H}", "about:blank"
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    ws_url = None
    for _ in range(35):
        try:
            tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=2).read().decode())
            for t in tabs:
                if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                    ws_url = t["webSocketDebuggerUrl"]
                    break
            if ws_url:
                break
        except Exception:
            time.sleep(0.25)

    if not ws_url:
        chrome.terminate()
        return None

    ws = None
    ff = None
    try:
        ws = _MiniCDP(ws_url)
        ws.cdp("Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False})
        fid = ws.cdp("Page.getFrameTree")["frameTree"]["frame"]["id"]
        ws.cdp("Page.setDocumentContent", {"frameId": fid, "html": _build_card_html(kind, data, W, H)})
        time.sleep(0.45)

        n_frames = max(12, int(round(dur * fps)))
        ff = subprocess.Popen([
            "ffmpeg", "-y", "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps),
            "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(out_p)
        ], stdin=subprocess.PIPE, stderr=subprocess.PIPE)

        for i in range(n_frames):
            p = i / float(max(1, n_frames - 1))
            ws.cdp("Runtime.evaluate", {"expression": f"window.renderAt({p:.4f})"})
            shot = ws.cdp("Page.captureScreenshot", {"format": "jpeg", "quality": 88})
            ff.stdin.write(base64.b64decode(shot["data"]))
        ff.stdin.close()
        if ff.wait() == 0 and out_p.exists() and out_p.stat().st_size > 5000:
            return out_p
    except Exception as e:
        log(f"chromium_3d skip ({kind}): {e}", show=True)
    finally:
        if ws:
            ws.close()
        chrome.terminate()
    return None
