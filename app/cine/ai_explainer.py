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


def _make_realistic_base_b64(scene_desc, W, H, keys, img_path=None):
    """v6.6 FIX: pehle generate_scene_image ko GALAT kram me arguments jaate the (W topic ban jaata, keys H) ->
    har baar crash -> explainer kabhi realistic nahi bana. Ab: line ke ASLI subject ki realistic photo
    (dark studio nahi), base64 JPEG. img_path diya ho (Visual Planner me chuni photo) to wahi."""
    try:
        import base64 as _b64, tempfile as _tf
        src = None
        td_obj = None
        _fb_img = str(img_path) if (img_path and Path(str(img_path)).exists()) else None
        if _fb_img and not keys:
            src = _fb_img
        else:
            import cloud_visuals
            td_obj = _tf.TemporaryDirectory(prefix="vg_exp_base_")
            prompt = (f"{scene_desc}. Realistic, detailed, natural light, the main subject large and clearly visible, "
                      "calm empty area in the upper part of the frame")
            src = cloud_visuals.generate_scene_image(prompt, Path(td_obj.name), topic="", W=W, H=H, keys=keys or {},
                                                     variation=0, raw=True)
            if (not src or not Path(src).exists()) and _fb_img:
                src = _fb_img
        if not src or not Path(src).exists():
            return ""
        with Image.open(src) as im:
            im = im.convert("RGB")
            im.thumbnail((min(int(W), 1280), min(int(H), 1280)))
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=84, optimize=True)
        if td_obj is not None:
            td_obj.cleanup()
        return "data:image/jpeg;base64," + _b64.b64encode(buf.getvalue()).decode("ascii")
    except Exception as e:
        log(f"   (ai_explainer realistic base skip: {str(e)[:90]})", show=True)
        return ""


# ------------------------------------------------------------------ v6.6 PREMIUM REALISTIC TEMPLATE (bina LLM HTML)
# ====================================================================================================
# v6.28 VISUAL EXPLAINER: Hindi text ke dabbe NAHI. Line ki har cheez ko usi kram me 1-3 asli jaisi AI
# photos se dikhata hai (cause -> effect), premium camera motion (push-in / pull-out / pan), focus-pull
# transition, light sweep, step progress bar. Text sirf number ho to (jaise 40%, ₹500, 1947) – count-up ke saath.
# ====================================================================================================
_SPEC_PROMPT = """You are a documentary film editor. This Hindi narration line must be explained ONLY with pictures
(the viewer cannot read; there will be NO on-screen text).
Narration (Hindi): {line}
Scene idea: {desc}
Plan exactly {n} consecutive shots that together make the meaning of the line obvious: show every thing/subject
mentioned, in the SAME ORDER as it is spoken (cause -> effect, before -> after, small -> big, problem -> result).
Each shot must be a DIFFERENT subject or a clearly different view. If the same person appears in several shots,
describe them IDENTICALLY every time (same age, skin, hair, clothes) so it looks like one continuous story.
Return ONLY JSON: {{"shots": [{{"subject": "English, 20-40 words: photorealistic scene for an AI image generator - concrete subject, action, setting, era, framing (wide / medium / close-up), lighting", "label": ""}}]}}
Rules: label = "" unless the line contains a number that belongs to that shot; then label = ONLY that number with
%, ₹, $, km, kg or a year (Latin digits, max 8 characters, NEVER words). Indian topic -> Indian people and places.
NEVER ask for text, signs, letters, logos, screens with writing, charts, diagrams, cameras, lenses or photographers."""

_LABEL_RE = re.compile(r"^[₹$]?\s?[0-9][0-9,.]*\s?(%|km|kg|°c|x|k|m|b|cr|lakh)?$", re.I)
_DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_ANGLES = ("wide establishing view", "medium view of the action", "close-up detail", "different angle, side view")


def _clean_label(x):
    t = re.sub(r"\s+", " ", str(x or "").translate(_DEV_DIGITS)).strip()
    return t if (t and len(t) <= 9 and _LABEL_RE.match(t)) else ""


def _line_number(hindi_line):
    t = str(hindi_line or "").translate(_DEV_DIGITS)
    m = re.search(r"(₹\s?)?([0-9][0-9,.]*)\s*(%|प्रतिशत|फीसदी|km|किलोमीटर)?", t)
    if not m:
        return ""
    unit = m.group(3) or ""
    unit = "%" if unit in ("%", "प्रतिशत", "फीसदी") else ("km" if unit in ("km", "किलोमीटर") else "")
    return _clean_label(f"{m.group(1) or ''}{m.group(2)}{unit}")


def _n_shots(dur):
    d = float(dur or 3.0)
    return 1 if d < 2.2 else (2 if d < 4.2 else 3)


def _local_spec(scene_desc, hindi_line, n=2):
    desc = re.sub(r"\|\s*line meaning:.*$", "", str(scene_desc or ""), flags=re.I).strip()
    parts = [x.strip(" ,.") for x in re.split(r";|→|->|\|", desc) if x and len(x.strip()) >= 4]
    if not parts:
        parts = [desc or "documentary scene"]
    shots = []
    for k in range(n):
        base = parts[k % len(parts)]
        shots.append({"subject": f"{_ANGLES[k % 4]}, {base}" if k >= len(parts) else base, "label": ""})
    num = _line_number(hindi_line)
    if num:
        shots[-1]["label"] = num
    return {"shots": shots, "subject": shots[0]["subject"], "headline": "", "steps": []}


def explain_spec(scene_desc, hindi_line, keys=None, n=2):
    """Return {"shots": [{"subject": English prompt, "label": number-or-""}], "subject": first prompt}."""
    key = (keys or {}).get("GEMINI") or ""
    try:
        import ai
        if key or ai.BACKUP["keys"].get("GROQ") or ai.BACKUP["keys"].get("OPENROUTER"):
            r = ai.ask_json(key, [_SPEC_PROMPT.format(line=hindi_line, desc=scene_desc, n=n)], temperature=0.35,
                            timeout=40, budget=60) or {}
            shots = []
            for x in (r.get("shots") or [])[:3]:
                if isinstance(x, dict) and len(str(x.get("subject") or "").split()) >= 3:
                    shots.append({"subject": re.sub(r"\s+", " ", str(x["subject"])).strip()[:300],
                                  "label": _clean_label(x.get("label"))})
            if shots:
                return {"shots": shots, "subject": shots[0]["subject"], "headline": "", "steps": []}
    except Exception as e:
        log(f"   (explainer spec AI skip: {str(e)[:80]})", show=False)
    return _local_spec(scene_desc, hindi_line, n)


def _esc(t):
    return (str(t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def _img_b64(src, W, H):
    with Image.open(src) as im:
        im = im.convert("RGB")
        im.thumbnail((min(int(W), 1280), min(int(H), 1280)))
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=86, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _shot_images(shots, W, H, keys, bg_path=None, bg_first=False):
    """Har shot ki AI photo (ek saath, parallel). Return list of (b64, label) – jo bani wahi."""
    import tempfile as _tf
    from concurrent.futures import ThreadPoolExecutor
    td = _tf.mkdtemp(prefix="vg_vexp_")
    has_bg = bool(bg_path and Path(str(bg_path)).exists())

    def _one(k):
        if k == 0 and bg_first and has_bg:
            return str(bg_path)
        try:
            import cloud_visuals
            prompt = (f"{shots[k]['subject']}. Photorealistic documentary photograph, natural light, rich detail, "
                      "the main subject large and clearly visible")
            p = cloud_visuals.generate_scene_image(prompt, Path(td), topic="", W=W, H=H, keys=keys or {},
                                                   variation=k + 1, raw=True)
            return p if (p and Path(p).exists()) else None
        except Exception as e:
            log(f"   (visual explainer shot {k + 1} skip: {str(e)[:70]})", show=False)
            return None

    with ThreadPoolExecutor(max_workers=3) as ex:
        paths = list(ex.map(_one, range(len(shots))))
    out = []
    for k, p in enumerate(paths):
        if not p and has_bg and not any(o[2] for o in out):
            p = str(bg_path)                                   # koi photo na bane to Planner / topic photo
        if not p:
            continue
        try:
            out.append((_img_b64(p, W, H), shots[k].get("label") or "", p == str(bg_path)))
        except Exception:
            continue
    try:
        shutil.rmtree(td, ignore_errors=True)
    except Exception:
        pass
    return [(b, lab) for b, lab, _ in out]


def visual_html(frames, W, H, dur, font_css=""):
    """frames = [(b64, label)]. Deterministic window.renderAt(t) – har shot apna camera move."""
    n = len(frames)
    fs_lab = int(min(W, H) * 0.16)
    imgs = "".join(f'<img class="sh" id="s{k}" src="{b}">' for k, (b, _) in enumerate(frames))
    labs = [lab for _, lab in frames]
    bars = "".join(f'<div class="bar"><div class="fill" id="f{k}"></div></div>' for k in range(n)) if n > 1 else ""
    import json as _json
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{font_css}
html,body{{margin:0;width:{W}px;height:{H}px;overflow:hidden;background:#05070d;font-family:'MuktaLocal',system-ui,sans-serif}}
.sh{{position:absolute;left:0;top:0;width:{W}px;height:{H}px;object-fit:cover;opacity:0;will-change:transform,opacity,filter}}
#vig{{position:absolute;inset:0;z-index:60;box-shadow:inset 0 0 {int(min(W, H) * 0.22)}px rgba(0,0,0,.55);pointer-events:none}}
#low{{position:absolute;z-index:61;left:0;right:0;bottom:0;height:{int(H * 0.32)}px;background:linear-gradient(180deg,rgba(0,0,0,0),rgba(0,0,0,.5))}}
#sweep{{position:absolute;z-index:58;top:-20%;height:140%;width:{int(W * 0.45)}px;opacity:0;mix-blend-mode:screen;
background:linear-gradient(100deg,rgba(255,255,255,0) 0%,rgba(255,236,170,.30) 50%,rgba(255,255,255,0) 100%);transform:skewX(-14deg)}}
#flash{{position:absolute;z-index:59;inset:0;background:#fff;opacity:0;mix-blend-mode:soft-light}}
#bars{{position:absolute;z-index:70;top:{int(H * 0.035)}px;left:50%;transform:translateX(-50%);display:flex;gap:{int(W * 0.012)}px}}
.bar{{width:{int(W * 0.09)}px;height:{max(4, int(H * 0.0045))}px;border-radius:4px;background:rgba(255,255,255,.28);overflow:hidden}}
.fill{{height:100%;width:0;background:#FACC15;box-shadow:0 0 10px #FACC15}}
#lab{{position:absolute;z-index:71;left:50%;top:{int(H * (0.14 if H >= W else 0.12))}px;transform:translateX(-50%);opacity:0;
color:#fff;font-size:{fs_lab}px;font-weight:800;letter-spacing:1px;white-space:nowrap;
text-shadow:0 0 28px rgba(250,204,21,.85),0 8px 30px rgba(0,0,0,.85);-webkit-text-stroke:2px rgba(0,0,0,.35)}}
</style></head><body>{imgs}<div id="sweep"></div><div id="flash"></div><div id="vig"></div><div id="low"></div>
<div id="bars">{bars}</div><div id="lab"></div>
<script>
var D={float(dur):.3f},N={n},L={_json.dumps(labs, ensure_ascii=False)},W={int(W)};
function cl(x){{return Math.max(0,Math.min(1,x));}}
function ease(x){{x=cl(x);return 1-Math.pow(1-x,3);}}
function ein(x){{x=cl(x);return x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;}}
function fmt(lbl,p){{var m=String(lbl).match(/^([₹$]?\\s?)([0-9][0-9,.]*)(.*)$/);if(!m)return lbl;
 var raw=m[2].replace(/,/g,'');var v=parseFloat(raw);if(isNaN(v))return lbl;
 if(/^(1[0-9]|20)[0-9][0-9]$/.test(raw))return lbl;
 var dec=(raw.split('.')[1]||'').length;var c=(v*ein(p)).toFixed(dec);
 if(m[2].indexOf(',')>=0)c=Number(c).toLocaleString('en-IN');return m[1]+c+m[3];}}
window.renderAt=function(t){{
 var seg=D/N,TR=Math.min(0.42,seg*0.3);
 var act=Math.min(N-1,Math.floor(t/seg));
 for(var k=0;k<N;k++){{
  var el=document.getElementById('s'+k);var st=k*seg;
  if(t<st-0.001&&k>0){{el.style.opacity=0;continue;}}
  var p=cl((t-st)/(seg+TR));var inn=k==0?1:ein((t-st)/TR);var mode=k%4,sc,tx=0,ty=0;
  if(mode==0){{sc=1.05+0.13*p;ty=-1.2*p;}}
  else if(mode==1){{sc=1.20-0.12*p;}}
  else if(mode==2){{sc=1.14;tx=3.2-6.4*p;}}
  else{{sc=1.14;tx=-3.2+6.4*p;ty=-0.8*p;}}
  sc+= (1-inn)*0.06;
  el.style.opacity=inn;el.style.zIndex=k;
  el.style.filter='blur('+((1-inn)*7).toFixed(2)+'px) saturate(1.08) contrast(1.04)';
  el.style.transform='scale('+sc.toFixed(4)+') translate('+tx.toFixed(3)+'%,'+ty.toFixed(3)+'%)';
 }}
 var ls=t-act*seg;
 var sw=document.getElementById('sweep');var sp=cl(ls/0.9);
 sw.style.opacity=(sp>0&&sp<1)?(Math.sin(sp*Math.PI)*0.9).toFixed(3):0;sw.style.left=(-0.5*W+sp*1.6*W)+'px';
 var fl=document.getElementById('flash');fl.style.opacity=(act>0?Math.max(0,0.22-ls*0.9):0).toFixed(3);
 for(var b=0;b<N&&N>1;b++){{var f=document.getElementById('f'+b);
  f.style.width=(b<act?100:(b==act?cl(ls/seg)*100:0)).toFixed(1)+'%';}}
 var lb=document.getElementById('lab');var lt=L[act]||'';
 if(lt){{var e=ease((ls-0.15)/0.45);lb.textContent=fmt(lt,cl((ls-0.15)/0.8));lb.style.opacity=e.toFixed(3);
  lb.style.transform='translateX(-50%) scale('+(0.7+0.3*e+0.04*Math.sin(cl(ls/0.6)*Math.PI))+')';}}
 else{{lb.style.opacity=0;}}
 return 'OK';
}};
window.renderAt(0);
</script></body></html>"""


def render_template_explainer(scene_desc, hindi_line, dur, out_mp4, W, H, style, keys, fps=30, spec=None, bg_path=None,
                              bg_first=True):
    """v6.28: VISUAL explainer – 1-3 AI photos + premium motion. Hindi text box bilkul nahi.
    bg_path (Visual Planner me chuni photo) pehla shot banta hai; bg_first=False -> sirf fallback."""
    n = _n_shots(dur)
    if not spec or not spec.get("shots"):
        desc = scene_desc
        if spec and spec.get("subject"):
            desc = spec["subject"]
        spec = explain_spec(desc, hindi_line, keys, n=n)
    shots = (spec.get("shots") or [])[:n] or _local_spec(scene_desc, hindi_line, n)["shots"]
    frames = _shot_images(shots, W, H, keys, bg_path=bg_path, bg_first=bg_first)
    if not frames:
        log("   (visual explainer: ek bhi photo nahi bani – skip, baaki visuals chalenge)", show=False)
        return None
    html = visual_html(frames, W, H, dur, _mukta_font_css())
    res = render_html_to_mp4(html, out_mp4, W, H, dur, style=style, fps=fps)
    if res:
        log(f"   ✨ visual explainer ({len(frames)} shots, bina Hindi text): "
            + " → ".join(str(s.get('subject'))[:40] for s in shots[:len(frames)]), show=False)
    return res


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


def render_html_to_mp4(html_str, out_mp4, W, H, dur, style=None, fps=30, cap_fmt="png"):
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
        for _w in range(30):                      # v6.6: photo + Hindi font load hone tak ruko (pehle kaala frame)
            try:
                rdy = cdp.call("Runtime.evaluate", {"expression": "Array.from(document.images).every(function(i){return i.complete})"
                                                                 " && (!document.fonts || document.fonts.status==='loaded')",
                                                    "returnByValue": True})
                if (rdy.get("result") or {}).get("value") is True:
                    break
            except Exception:
                break
            time.sleep(0.1)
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
            "-f", "image2pipe", "-vcodec", ("mjpeg" if cap_fmt == "jpeg" else "png"), "-r", str(fps), "-i", "-",
            "-vf", f"scale={W}:{H}", "-an",
        ] + e_args + [str(out_mp4)]
        ff_proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)

        for i in range(total_frames):
            t_sec = i / fps
            cdp.call("Runtime.evaluate", {"expression": f"window.renderAt({t_sec:.4f});"})
            shot = cdp.call("Page.captureScreenshot", ({"format": "jpeg", "quality": 92} if cap_fmt == "jpeg"
                                                        else {"format": "png"}))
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


def render_explainer(scene_desc, hindi_line, dur, out_mp4, W, H, style, keys, fps=30, bg_path=None):
    """End-to-end explainer -> MP4 (returns path or None).
    v6.28: default = VISUAL explainer (sirf photos + motion, Hindi text box nahi).
    style.txt: explainer_engine = llm -> purana Gemini-HTML (text wala) tareeka."""
    eng_ = str((style or {}).get("explainer_engine", "visual")).strip().lower()   # v7.7: purana (real = galat photo: bakri / Buddha)
    if eng_ == "real":                       # v7.0: ASLI photos ka evidence-board (English labels, arrows, 3D)
        try:
            from cine import real_explainer
            r_ = real_explainer.render(scene_desc, hindi_line, dur, out_mp4, W, H, style, keys, fps=fps, bg_path=bg_path)
            if r_:
                return r_
        except Exception as e:
            log(f"   (real explainer skip: {str(e)[:90]})", show=False)
        eng_ = "visual"                      # v7.2: asli photo na mili -> purana visual explainer (pehle jaisa)
    if eng_ != "llm":
        try:
            return render_template_explainer(scene_desc, hindi_line, dur, out_mp4, W, H, style, keys, fps=fps,
                                             bg_path=bg_path, bg_first=False)
        except Exception as e:
            log(f"   (visual explainer skip: {str(e)[:90]})", show=False)
            return None
    html = generate_html_scene(scene_desc, hindi_line, W, H, dur, keys, style=style)
    if not html:
        return None
    res = render_html_to_mp4(html, out_mp4, W, H, dur, style=style, fps=fps)
    if res:
        log(f"   ✨ AI dynamic 30fps explainer ready: {str(scene_desc)[:55]}", show=False)
    return res
