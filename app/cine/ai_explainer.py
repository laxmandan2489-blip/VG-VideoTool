"""v4.17 ZERO-TEMPLATE DYNAMIC AI HTML5/CANVAS/SVG 30FPS EXPLAINER ENGINE.

Triggered by script tag:
  [explain: <any complex concept, mechanism, process, comparison, or timeline>]
  [anim: <any visual explanation>]

How it works ($0 FREE, zero external pip/npm dependencies):
  1. Gemini / Groq (via app/ai.py) writes a brand-new, self-contained HTML5 Canvas/SVG
     animation tailored to THAT exact line (ZERO fixed templates!) exposing `window.renderAt(t)`.
  2. A pure-Python Chrome DevTools Protocol (CDP) driver steps `window.renderAt(t)` frame-by-frame
     at 30fps in headless Chrome/Chromium and pipes crisp PNG frames directly into FFmpeg.
  3. Strict Visual Quality Gate checks mid-frame variance & detail before encoding; if anything
     fails or looks blank, returns None silently so the untouched Visual Search Engine handles it.
"""
import base64
import hashlib
import io
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

from common import log


def _find_chrome():
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        p = shutil.which(name)
        if p:
            return p
    return None


# ------------------------------------------------------------------ Minimal Pure-Python WebSocket (RFC6455) for CDP
class _CDPClient:
    def __init__(self, ws_url, timeout=15.0):
        m = re.match(r"^ws://([^:/]+):(\d+)(/.*)$", ws_url)
        if not m:
            raise RuntimeError(f"Bad WS URL: {ws_url}")
        host, port, path = m.group(1), int(m.group(2)), m.group(3)
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode("ascii"))
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("WS handshake closed")
            buf += chunk
        self._extra = buf.split(b"\r\n\r\n", 1)[1]
        self._id = 0

    def _recv_exact(self, n):
        out = bytearray()
        if self._extra:
            take = min(n, len(self._extra))
            out.extend(self._extra[:take])
            self._extra = self._extra[take:]
        while len(out) < n:
            chunk = self.sock.recv(min(65536, n - len(out)))
            if not chunk:
                raise RuntimeError("WS EOF")
            out.extend(chunk)
        return bytes(out)

    def _send_text(self, s):
        data = s.encode("utf-8")
        mask = os.urandom(4)
        header = bytearray([0x81])
        ln = len(data)
        if ln < 126:
            header.append(0x80 | ln)
        elif ln < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", ln))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", ln))
        header.extend(mask)
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(data))
        self.sock.sendall(bytes(header) + masked)

    def _recv_msg(self):
        chunks = []
        while True:
            b1, b2 = self._recv_exact(2)
            fin = (b1 & 0x80) != 0
            opcode = b1 & 0x0F
            masked = (b2 & 0x80) != 0
            ln = b2 & 0x7F
            if ln == 126:
                ln = struct.unpack("!H", self._recv_exact(2))[0]
            elif ln == 127:
                ln = struct.unpack("!Q", self._recv_exact(8))[0]
            mask = self._recv_exact(4) if masked else None
            payload = self._recv_exact(ln)
            if mask:
                payload = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
            if opcode == 8:
                raise RuntimeError("WS closed by Chrome")
            if opcode == 9:  # ping -> pong
                continue
            chunks.append(payload)
            if fin:
                return b"".join(chunks).decode("utf-8", errors="replace")

    def call(self, method, params=None):
        self._id += 1
        cid = self._id
        self._send_text(json.dumps({"id": cid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self._recv_msg())
            if msg.get("id") == cid:
                if "error" in msg:
                    raise RuntimeError(str(msg["error"]))
                return msg.get("result") or {}

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass



def _mukta_font_css():
    """Embed local assets/fonts/Mukta-ExtraBold.ttf as offline-safe @font-face for crisp Hindi."""
    try:
        import base64 as _b64
        root_dir = Path(__file__).resolve().parent.parent.parent
        font_p = root_dir / "assets" / "fonts" / "Mukta-ExtraBold.ttf"
        if not font_p.exists():
            return ""
        b64 = _b64.b64encode(font_p.read_bytes()).decode("ascii")
        return (
            "@font-face{font-family:'MuktaLocal';"
            f"src:url(data:font/ttf;base64,{b64}) format('truetype');"
            "font-weight:800;font-style:normal;}"
        )
    except Exception:
        return ""


def _make_realistic_base_b64(scene_desc, W, H, keys):
    """v6.5: Generate realistic dark-studio no-text base visual via Cloudflare FLUX (base64 JPEG)."""
    try:
        import base64 as _b64, tempfile as _tf
        import cloud_visuals
        prompt = (
            f"Photorealistic dark broadcast studio documentary photography of {scene_desc}, "
            "cinematic rim lighting, deep navy slate background, shallow depth of field, "
            "editorial National Geographic Vox style, ultra sharp, strictly NO text, NO letters, "
            "NO words, NO watermark, NO cartoon, NO UI boxes"
        )
        with _tf.TemporaryDirectory(prefix="vg_exp_base_") as td:
            out_img = Path(td) / "base.jpg"
            res = cloud_visuals.generate_scene_image(prompt, out_img, W, H, keys or {})
            if not res or not Path(res).exists():
                return ""
            with Image.open(res) as im:
                im = im.convert("RGB")
                im.thumbnail((min(int(W), 1280), min(int(H), 1280)))
                buf = io.BytesIO()
                im.save(buf, format="JPEG", quality=82, optimize=True)
            return "data:image/jpeg;base64," + _b64.b64encode(buf.getvalue()).decode("ascii")
    except Exception as e:
        log(f"   (ai_explainer realistic base skip: {str(e)[:90]})", show=True)
        return ""


_PREMIUM_SYSTEM_PROMPT = """You are a Senior Broadcast Motion-Graphics Director for Nitish Rajput, Dhruv Rathee, and Vox.
Write a COMPLETE, SELF-CONTAINED HTML5 file that renders a REALISTIC, PREMIUM 30fps animated documentary explainer for the given scene.

STRICT TECHNICAL REQUIREMENTS:
1. Viewport is EXACTLY {W}x{H} pixels (`overflow:hidden; margin:0; background:#070b14; font-family:'MuktaLocal',system-ui,sans-serif;`).
2. Include `<style>__FONT_CSS__</style>` inside `<head>` so Devanagari Hindi renders crisp offline.
3. ZERO external URLs, ZERO CDN scripts, ZERO external fonts or images!
   - If a realistic studio base visual is provided (`__HAS_BASE__`), render `<img id="bgBase" src="__BASE_IMG__" ...>` as a full-bleed subtle Ken-Burns background layer (opacity 0.42–0.55) underneath a dark editorial vignette gradient so the explainer looks photorealistic, NOT like a cheap flat cartoon!
4. MUST define a global deterministic function:
     window.renderAt = function(t) {{ ... }};
   where `t` is elapsed time in seconds from `0.0` to `{DUR:.2f}`. Call `window.renderAt(0)` once on load.
5. STRICT 3-ZONE ZERO-OVERLAP LAYOUT (CRITICAL — ZERO TEXT COLLISIONS!):
   - ZONE 1 (TOP 8% to 20% height): ONE short crisp headline (max 4-5 Hindi/Hinglish words, >=44px bold, centered, dark glass pill).
   - ZONE 2 (MIDDLE 23% to 68% height): Clear cause-effect visual flow or realistic spotlight diagram (STRICTLY MAX 3 short nodes/steps with clean animated Bezier arrows, glowing active highlight, or crisp stat bar). Every node box must have generous padding and >=24px gap so NO text or label EVER overlaps another element!
   - ZONE 3 (BOTTOM 72% to 100% height): 100% EMPTY SAFE ZONE FOR SUBTITLES! Draw NOTHING below 70% height!
6. REALISTIC EDITORIAL CLARITY (ANTI-CARTOON RULE):
   - NEVER draw crude cartoon people, cartoon ships, stick figures, cluttered 6-box grids, or paragraphs.
   - Use simple Hindi/Hinglish cause-effect labels (2-4 words each) that make a viewer understand the exact point in 2 seconds.
   - STRICT FACTUAL LOCK: Use ONLY numbers, dates, and names present in the narration/scene — never invent fake stats.
7. Return ONLY raw HTML starting with `<!DOCTYPE html>` and ending with `</html>` (no markdown fences)."""

# ------------------------------------------------------------------ AI Dynamic HTML5 Motion-Graphics Generator
_SYSTEM_PROMPT = """You are a Senior Broadcast Motion-Graphics Director for Nitish Rajput, Dhruv Rathee, Vox, and MagnatesMedia.
Write a COMPLETE, SELF-CONTAINED HTML5 file that renders a CINEMA-GRADE, VISUALLY RICH 30fps animated documentary explainer for the given scene.

STRICT TECHNICAL REQUIREMENTS:
1. Viewport is EXACTLY {W}x{H} pixels (overflow:hidden; margin:0; background:#090d16;).
2. ZERO external URLs, ZERO CDN scripts, ZERO external fonts or images (100% offline-safe pure HTML5 Canvas 2D + rich SVG paths).
3. MUST define a global deterministic function:
     window.renderAt = function(t) {{ ... }};
   where `t` is elapsed time in seconds from `0.0` to `{DUR:.2f}`.
   Every call to `window.renderAt(t)` MUST immediately redraw the entire {W}x{H} canvas/SVG for timestamp `t` (NO requestAnimationFrame dependency!). Also call `window.renderAt(0)` once on load.
4. PREMIUM BROADCAST DOCUMENTARY DESIGN (STRICT BAN ON CHEAP TEXT-ONLY BOXES!):
   - NEVER draw boring stacked plain text boxes, cheap cartoon silhouettes (no cartoon ships, flags, people, animals, or YouTube subscribe buttons!), or overlapping text labels!
   - ONLY render sleek Nitish Rajput editorial motion graphics (crisp data charts, horizontal timeline scrubbers, split-screen emerald vs crimson comparisons, and dark geopolitical route maps).
   - MANDATORY VISUAL HERO DIAGRAM (NITISH RAJPUT / VOX DOCUMENTARY STANDARD — AT LEAST 60% OF VISUAL AREA):
     * STRICT FACTUAL ACCURACY LOCK: Display ONLY numbers, dates, names, and claims explicitly present in the narration/scene description — NEVER invent fake percentages, fake rupee/dollar figures, or fake dates!
     * Draw a genuine, detailed, multi-part animated vector/Canvas ILLUSTRATION tailored to the scene:
       - Geopolitics / Geography / Routes: dark desaturated map silhouette with glowing crimson dashed route line, pulsing location pins, and clean distance/border callout tag.
       - Comparisons / Decisions / Policy (A vs B or 3 Options): crisp Nitish Rajput split-screen (emerald checkmark vs crimson cross) OR 3-option dark slate cards connected by animated glowing dashed arrows.
       - Timelines / History / Investigations: animated bottom horizontal timeline scrubber rail with tick marks and glowing active year node + editorial torn-paper dossier card with yellow highlighter sweep & hand-drawn red circle.
       - Mechanisms / Tech / Science / Finance: animated schematic cutaway, moving signals/data particles along Bezier paths, or sleek bar/line chart with rolling counter and glowing red highlight ring.
   - CINEMATIC LIGHTING & DEPTH (VOX / FERN / DHRUV RATHEE LOOK):
     * Rich deep editorial slate backdrop (#0a0f1c -> #060911) with soft radial studio spotlight, ultra-subtle 28px drafting grid (rgba(255,255,255,0.04)), layered glass/paper panels with crisp 1.5px rim light and soft shadows, and warm documentary gold (#FACC15), crisp emerald (#22C55E), and alert red (#EF4444) focal accents.
     * Smooth cubic ease-out & subtle camera drift/zoom so EVERY frame feels alive like After Effects!
   - MOBILE-FIRST TYPOGRAPHY & SAFE ZONES:
     * Keep ALL elements strictly inside central 84% width and 10%-74% height (LEAVE BOTTOM 26% COMPLETELY CLEAR FOR SUBTITLES!).
     * Short punchy labels ONLY (max 2-5 words per label, NEVER paragraphs!): Title >= 46px bold, Callout numbers >= 56px bold, Labels >= 30px bold (`system-ui, -apple-system, Arial, sans-serif`). ZERO text clipping or box overflow!
     * Pace the animation smoothly across the FULL `0.0` to `{DUR:.2f}` seconds so nothing freezes early or restarts.
5. Return ONLY raw HTML starting with `<!DOCTYPE html>` and ending with `</html>` (no markdown fences, no commentary)."""


def generate_html_scene(scene_desc, hindi_line, W, H, dur, keys, style=None):
    """Ask Gemini / Groq to write a brand-new zero-template HTML5 animated explainer for this exact line."""
    try:
        import ai
        key = (keys or {}).get("GEMINI") or ""
        try:
            import director as _dgh
            _gh_ok = bool(_dgh._gh_token())
        except Exception:
            _dgh = None; _gh_ok = False
        if not key and not _gh_ok and not (ai.BACKUP["keys"].get("GROQ") or ai.BACKUP["keys"].get("OPENROUTER")):
            return None
        _prem_on = str((style or {}).get("premium_explainer", "haan")).strip().lower() not in ("nahi", "no", "off", "0", "false")
        base_b64 = _make_realistic_base_b64(scene_desc, W, H, keys) if _prem_on else ""
        font_css = _mukta_font_css() if _prem_on else ""
        sys_p = _PREMIUM_SYSTEM_PROMPT if _prem_on else _SYSTEM_PROMPT
        prompt = (
            sys_p.format(W=W, H=H, DUR=float(dur))
            .replace("__HAS_BASE__", "YES" if base_b64 else "NO")
            + f"\n\nSCENE TO ANIMATE IN DETAIL: {scene_desc}\n"
            + (f"NARRATION CONTEXT (Hindi): {hindi_line}\n" if hindi_line else "")
            + "\nBuild a crisp, realistic, zero-overlap cause-effect visual explanation in simple Hindi/Hinglish!"
        )
        raw = _dgh.gh_text(prompt, "openai/gpt-4.1", 4000, 120) if _gh_ok else None   # v5.3: GitHub Models pehle
        if not raw:
            raw = ai.ask(key, [prompt], temperature=0.35, timeout=55)
        if not raw:
            return None
        txt = re.sub(r"^```[a-zA-Z]*\s*", "", raw.strip())
        txt = re.sub(r"\s*```$", "", txt.strip())
        m = re.search(r"(<!DOCTYPE html[\s\S]*?</html>|<html[\s\S]*?</html>)", txt, re.I)
        if not m:
            return None
        html = m.group(1)
        if "renderAt" not in html:
            return None
        if _prem_on:
            html = html.replace("__FONT_CSS__", font_css)
            if base_b64:
                html = html.replace("__BASE_IMG__", base_b64)
            else:
                html = re.sub(r'<img[^>]*__BASE_IMG__[^>]*>', '', html, flags=re.I)
        return html
    except Exception as e:
        log(f"   (ai_explainer HTML gen skip: {str(e)[:100]})", show=True)
        return None


def _frame_quality_ok(png_bytes):
    """Strict Visual Quality Gate: reject blank/solid/broken renders."""
    try:
        with Image.open(io.BytesIO(png_bytes)) as im:
            gray = np.asarray(im.convert("L").resize((256, 256)), dtype=np.float32)
            std = float(gray.std())
            if std < 11.0:
                return False, f"blank/flat frame (std={std:.1f})"
            lap = (
                -4.0 * gray[1:-1, 1:-1]
                + gray[:-2, 1:-1] + gray[2:, 1:-1]
                + gray[1:-1, :-2] + gray[1:-1, 2:]
            )
            sharp = float(lap.var())
            if sharp < 12.0:
                return False, f"low-detail frame (sharp={sharp:.1f})"
            return True, "ok"
    except Exception as e:
        return False, str(e)


def render_html_to_mp4(html_str, out_mp4, W, H, dur, style=None, fps=30):
    """Render deterministic HTML5 `window.renderAt(t)` animation to 30fps HD MP4 via headless Chrome CDP."""
    chrome_bin = _find_chrome()
    if not chrome_bin:
        log("   (ai_explainer skip: Chrome/Chromium not installed)", show=False)
        return None

    dur = max(2.0, min(12.0, float(dur or 3.8)))  # v4.30: full line duration (zero loop/blink on 8-11s lines!)
    total_frames = max(20, int(round(dur * fps)))
    tmp_dir = Path(tempfile.mkdtemp(prefix="vg_aiexp_"))
    html_file = tmp_dir / "scene.html"
    html_file.write_text(html_str, encoding="utf-8")

    # Pick a free local port for CDP
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()

    chrome_cmd = [
        chrome_bin,
        "--headless=new",
        "--no-sandbox",
        "--disable-setuid-sandbox",
        "--disable-gpu",
        "--disable-dev-shm-usage",
        "--hide-scrollbars",
        f"--window-size={W},{H}",
        f"--remote-debugging-port={port}", "--remote-allow-origins=*",
        f"--user-data-dir={tmp_dir / 'prof'}",
        "about:blank",
    ]
    chrome_proc = None
    cdp = None
    ff_proc = None
    try:
        chrome_proc = subprocess.Popen(
            chrome_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL
        )
        ws_url = None
        for _ in range(40):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=1.5) as resp:
                    tabs = json.loads(resp.read().decode("utf-8"))
                    for tab in tabs:
                        if tab.get("type") == "page" and tab.get("webSocketDebuggerUrl"):
                            ws_url = tab["webSocketDebuggerUrl"]
                            break
                if ws_url:
                    break
            except Exception:
                time.sleep(0.15)
        if not ws_url:
            raise RuntimeError("Chrome CDP did not start")

        cdp = _CDPClient(ws_url, timeout=20.0)
        cdp.call("Page.enable")
        cdp.call("Emulation.setDeviceMetricsOverride", {
            "width": W, "height": H, "deviceScaleFactor": 1, "mobile": False
        })
        ft = cdp.call("Page.getFrameTree")
        fid = ft["frameTree"]["frame"]["id"]
        cdp.call("Page.setDocumentContent", {"frameId": fid, "html": html_str})
        time.sleep(0.15)
        chk = cdp.call("Runtime.evaluate", {
            "expression": f"(typeof window.renderAt === 'function') ? (window.renderAt({dur * 0.55:.3f}), 'OK') : 'WAIT'",
            "returnByValue": True,
        })
        if (chk.get("result") or {}).get("value") != "OK":
            raise RuntimeError("renderAt function missing or errored")

        mid_shot = cdp.call("Page.captureScreenshot", {"format": "png"})
        mid_png = base64.b64decode(mid_shot["data"])
        q_ok, q_why = _frame_quality_ok(mid_png)
        if not q_ok:
            log(f"   🧹 ai_explainer QC reject ({q_why}) -> falling back safely", show=False)
            return None

        # Pipe all frames directly into FFmpeg
        try:
            from render import enc_args
            e_args = enc_args(style or {})
        except Exception:
            e_args = ["-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p"]

        ff_cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-f", "image2pipe", "-vcodec", "png", "-r", str(fps), "-i", "-",
            "-vf", f"scale={W}:{H}", "-an",
        ] + e_args + [str(out_mp4)]
        ff_proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)

        for i in range(total_frames):
            t_sec = i / fps
            cdp.call("Runtime.evaluate", {"expression": f"window.renderAt({t_sec:.4f});"})
            shot = cdp.call("Page.captureScreenshot", {"format": "png"})
            ff_proc.stdin.write(base64.b64decode(shot["data"]))

        ff_proc.stdin.close()
        if ff_proc.wait() != 0:
            raise RuntimeError("FFmpeg encode failed")
        return str(out_mp4)
    except Exception as e:
        log(f"   (ai_explainer render skip: {str(e)[:90]})", show=False)
        return None
    finally:
        if cdp:
            cdp.close()
        if ff_proc and ff_proc.poll() is None:
            try:
                ff_proc.kill()
            except Exception:
                pass
        if chrome_proc:
            try:
                chrome_proc.terminate()
                chrome_proc.wait(timeout=3)
            except Exception:
                try:
                    chrome_proc.kill()
                except Exception:
                    pass
        shutil.rmtree(tmp_dir, ignore_errors=True)


def render_explainer(scene_desc, hindi_line, dur, out_mp4, W, H, style, keys, fps=30):
    """End-to-end zero-template dynamic AI HTML5 30fps explainer -> MP4 (returns path or None)."""
    html = generate_html_scene(scene_desc, hindi_line, W, H, dur, keys, style=style)
    if not html:
        return None
    res = render_html_to_mp4(html, out_mp4, W, H, dur, style=style, fps=fps)
    if res:
        log(f"   ✨ AI dynamic 30fps explainer ready: {str(scene_desc)[:55]}", show=False)
    return res
