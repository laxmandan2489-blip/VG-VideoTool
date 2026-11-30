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
_SPEC_PROMPT = """You design a premium Hindi documentary explainer card (Nitish Rajput / Dhruv Rathee style).
Narration line (Hindi): {line}
What the scene is about: {desc}
Return ONLY JSON: {{"headline": "2-5 Hindi words, the core point", "steps": ["2-5 Hindi words", "..."],
"subject": "English: one concrete photo subject that literally shows this line (real object/place/people, no text)"}}
Rules: steps = 2 or 3 short cause -> effect points IN ORDER, using ONLY facts/numbers present in the line
(never invent numbers). Devanagari Hindi (English names/numbers allowed). No emojis.
subject: never cameras, lenses, studios, screens, charts or text."""


def _local_spec(scene_desc, hindi_line):
    t = re.sub(r"\s+", " ", str(hindi_line or "")).strip(" ।.!?")
    parts = [x.strip(" ,।") for x in re.split(r",|।|\s(?:और|लेकिन|मगर|क्योंकि|इसलिए|तो|जिससे|पर)\s", t) if x and x.strip(" ,।")]
    parts = [" ".join(x.split()[:5]) for x in parts if len(x.split()) >= 2][:3]
    if len(parts) < 2:
        w = t.split()
        parts = [" ".join(w[:4]), " ".join(w[4:8])] if len(w) >= 6 else [t]
    head = " ".join(t.split()[:4])
    return {"headline": head, "steps": [x for x in parts if x][:3],
            "subject": re.sub(r"\|.*$", "", str(scene_desc or "")).strip()[:160]}


def explain_spec(scene_desc, hindi_line, keys=None):
    key = (keys or {}).get("GEMINI") or ""
    try:
        import ai
        if key or ai.BACKUP["keys"].get("GROQ") or ai.BACKUP["keys"].get("OPENROUTER"):
            r = ai.ask_json(key, [_SPEC_PROMPT.format(line=hindi_line, desc=scene_desc)], temperature=0.3,
                            timeout=40, budget=60) or {}
            steps = [re.sub(r"\s+", " ", str(x)).strip()[:40] for x in (r.get("steps") or []) if str(x).strip()][:3]
            if r.get("headline") and len(steps) >= 2:
                return {"headline": str(r["headline"]).strip()[:40], "steps": steps,
                        "subject": str(r.get("subject") or scene_desc)[:200]}
    except Exception as e:
        log(f"   (explainer spec AI skip: {str(e)[:80]})", show=False)
    return _local_spec(scene_desc, hindi_line)


def _esc(t):
    return (str(t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def template_html(spec, base_b64, W, H, dur, font_css="", ref_style=True):
    """Deterministic premium explainer: asli photo (Ken Burns) + upar headline + beech me 2-3 animated
    cause->effect cards + teer. Neeche 28% KHAALI (subtitles). window.renderAt(t) har frame."""
    vertical = H >= W
    steps = [s for s in (spec.get("steps") or []) if s][:3] or [spec.get("headline") or ""]
    n = len(steps)
    fs_head = int(min(W, H) * (0.068 if vertical else 0.052))
    fs_step = int(min(W, H) * (0.050 if vertical else 0.040))
    cards = []
    for k, st in enumerate(steps):
        cards.append(f'<div class="card" id="c{k}"><div class="num">{k + 1}</div><div class="txt">{_esc(st)}</div></div>')
        if k + 1 < n:
            cards.append(f'<div class="arrow" id="a{k}"><svg viewBox="0 0 40 40"><path d="M20 4 L20 30 M10 21 L20 33 L30 21" '
                         f'stroke="#FACC15" stroke-width="4.5" fill="none" stroke-linecap="round" stroke-linejoin="round" '
                         f'pathLength="1" id="ap{k}"/></svg></div>')
    flow = "column" if vertical else "row"
    rot = "0deg" if vertical else "-90deg"
    bg = f'<img id="bg" src="{base_b64}">' if base_b64 else '<div id="bg" class="nobg"></div>'
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{font_css}
html,body{{margin:0;width:{W}px;height:{H}px;overflow:hidden;background:#090D16;font-family:'MuktaLocal','Noto Sans Devanagari',system-ui,sans-serif}}
#bg{{position:absolute;left:0;top:0;width:{W}px;height:{H}px;object-fit:cover;transform-origin:50% 45%}}
.nobg{{background:radial-gradient(circle at 50% 40%,#1d2b4a,#05070d 70%)}}
#shade{{position:absolute;inset:0;background:linear-gradient(180deg,rgba(3,6,14,.80) 0%,rgba(3,6,14,.30) 26%,rgba(3,6,14,.38) 58%,rgba(3,6,14,.86) 100%)}}
#vig{{position:absolute;inset:0;box-shadow:inset 0 0 {int(min(W,H)*0.25)}px rgba(0,0,0,.75)}}
#head{{position:absolute;left:50%;top:{int(H*0.08)}px;transform:translateX(-50%);max-width:{int(W*0.88)}px;padding:{int(fs_head*0.34)}px {int(fs_head*0.78)}px;
background:{'rgba(10,14,22,.82)' if ref_style else 'rgba(8,12,24,.72)'};border:{'0' if ref_style else '2px solid rgba(250,204,21,.85)'};
border-left:{'10px solid #FACC15' if ref_style else '2px solid rgba(250,204,21,.85)'};border-radius:{int(fs_head*0.24) if ref_style else int(fs_head*0.5)}px;
color:#fff;font-size:{fs_head}px;font-weight:800;text-align:center;line-height:1.22;letter-spacing:0.3px;
box-shadow:0 16px 48px rgba(0,0,0,.68);backdrop-filter:blur(10px)}}
#bar{{position:absolute;left:50%;top:{int(H*0.085 + fs_head*1.9)}px;height:5px;background:#FACC15;transform:translateX(-50%);border-radius:3px;box-shadow:0 0 18px #FACC15}}
#flow{{position:absolute;left:{int(W*0.07)}px;right:{int(W*0.07)}px;top:{int(H*0.25)}px;height:{int(H*0.42)}px;display:flex;flex-direction:{flow};
align-items:center;justify-content:center;gap:{int(min(W,H)*0.018)}px}}
.card{{display:flex;align-items:center;gap:{int(fs_step*0.45)}px;padding:{int(fs_step*0.46)}px {int(fs_step*0.78)}px;
background:{'rgba(12,16,26,.86)' if ref_style else 'rgba(10,14,26,.80)'};
border:{'1px solid rgba(255,255,255,.16)' if ref_style else '2px solid rgba(255,255,255,.18)'};
border-left:{'8px solid #FACC15' if ref_style else '2px solid rgba(255,255,255,.18)'};
border-radius:{int(fs_step*0.24) if ref_style else int(fs_step*0.45)}px;color:#fff;font-size:{fs_step}px;font-weight:800;line-height:1.22;
box-shadow:0 16px 44px rgba(0,0,0,.65);backdrop-filter:blur(10px);width:{int(W*(0.84 if vertical else 0.27))}px;max-width:{int(W*(0.86 if vertical else 0.28))}px;opacity:0}}
.num{{flex:0 0 auto;width:{int(fs_step*1.25)}px;height:{int(fs_step*1.25)}px;border-radius:50%;background:#FACC15;color:#111;display:flex;
align-items:center;justify-content:center;font-size:{int(fs_step*0.75)}px}}
.arrow{{width:{int(fs_step*1.3)}px;height:{int(fs_step*1.3)}px;transform:rotate({rot});opacity:0}}
.arrow svg{{width:100%;height:100%}}
</style></head><body>{bg}<div id="shade"></div><div id="vig"></div>
<div id="head">{_esc(spec.get("headline"))}</div><div id="bar"></div><div id="flow">{"".join(cards)}</div>
<script>
var D={float(dur):.3f},N={n};
function ease(x){{x=Math.max(0,Math.min(1,x));return 1-Math.pow(1-x,3);}}
window.renderAt=function(t){{
 var bg=document.getElementById('bg');var p=t/D;
 bg.style.transform='scale('+(1.04+0.08*p)+') translate('+(-1.2*p)+'%,'+(-0.8*p)+'%)';
 var h=document.getElementById('head');var e=ease((t-0.05)/0.45);
 h.style.opacity=e;h.style.transform='translateX(-50%) translateY('+((1-e)*-24)+'px)';
 var bar=document.getElementById('bar');bar.style.width=(ease((t-0.3)/0.6)*{int(W*0.42)})+'px';
 var span=Math.max(0.6,(D-0.9)/N);
 for(var k=0;k<N;k++){{
  var c=document.getElementById('c'+k);var t0=0.55+k*span;var ek=ease((t-t0)/0.4);
  var active=(t>=t0&&(k==N-1||t<t0+span));
  c.style.opacity=(ek*(active?1:0.62)).toFixed(3);
  c.style.transform='translateY('+((1-ek)*30)+'px) scale('+(active?1.0+0.03*Math.sin(Math.min(1,(t-t0)/0.5)*Math.PI):0.97)+')';
  c.style.borderColor=active?'rgba(250,204,21,0.95)':'rgba(255,255,255,0.18)';
  c.style.boxShadow=active?'0 0 34px rgba(250,204,21,0.45),0 12px 36px rgba(0,0,0,0.6)':'0 12px 36px rgba(0,0,0,0.6)';
  var a=document.getElementById('a'+k);
  if(a){{var ea=ease((t-(t0+span-0.35))/0.35);a.style.opacity=ea;var ap=document.getElementById('ap'+k);
   ap.style.strokeDasharray='1';ap.style.strokeDashoffset=(1-ea).toFixed(3);}}
 }}
 return 'OK';
}};
window.renderAt(0);
</script></body></html>"""


def render_template_explainer(scene_desc, hindi_line, dur, out_mp4, W, H, style, keys, fps=30, spec=None, bg_path=None):
    """v6.6: premium realistic explainer – LLM ka HTML nahi chahiye (hamesha same quality, kabhi blank nahi)."""
    spec = spec or explain_spec(scene_desc, hindi_line, keys)
    base = _make_realistic_base_b64(spec.get("subject") or scene_desc, W, H, keys, img_path=bg_path)
    _ref_st = str((style or {}).get("explainer_ref_style", "haan")).strip().lower() not in ("nahi", "no", "off", "0", "false")
    html = template_html(spec, base, W, H, dur, _mukta_font_css(), ref_style=_ref_st)
    res = render_html_to_mp4(html, out_mp4, W, H, dur, style=style, fps=fps)
    if res:
        log(f"   ✨ premium explainer ({'asli photo' if base else 'bina photo'}): {spec.get('headline')} -> "
            + " → ".join(spec.get("steps") or []), show=False)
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


def render_explainer(scene_desc, hindi_line, dur, out_mp4, W, H, style, keys, fps=30, bg_path=None):
    """End-to-end 30fps explainer -> MP4 (returns path or None).
    v6.6: default engine = 'template' (asli photo + saaf Hindi cards, premium & hamesha bharosemand).
    style.txt: explainer_engine = llm  -> purana Gemini-HTML tareeka pehle."""
    eng_ = str((style or {}).get("explainer_engine", "template")).strip().lower()
    prem = str((style or {}).get("premium_explainer", "haan")).strip().lower() not in ("nahi", "no", "off", "0", "false")
    if prem and eng_ != "llm":
        try:
            r = render_template_explainer(scene_desc, hindi_line, dur, out_mp4, W, H, style, keys, fps=fps, bg_path=bg_path)
            if r:
                return r
        except Exception as e:
            log(f"   (premium explainer template skip: {str(e)[:90]})", show=False)
    html = generate_html_scene(scene_desc, hindi_line, W, H, dur, keys, style=style)
    if not html:
        return None
    res = render_html_to_mp4(html, out_mp4, W, H, dur, style=style, fps=fps)
    if res:
        log(f"   ✨ AI dynamic 30fps explainer ready: {str(scene_desc)[:55]}", show=False)
    return res
