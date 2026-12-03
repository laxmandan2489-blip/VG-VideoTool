"""v7.0 REAL EXPLAINER – "samjhao" wali line ko ASLI photos se samjhana (Nitish Rajput ka evidence-board style).

Pehle Explainer AI photos ka slideshow + Hindi text banata tha. Ab:
  1. AI (sirf soch) line ko 2-3 "panels" me todta hai: har panel = ek asli cheez (search query) + English label
     + flow (cause -> effect / A vs B / steps).
  2. Har panel ki ASLI photo: Wikimedia -> Pixabay -> Openverse. Na mile tabhi AI photo (video ki AI seema ke andar).
  3. Premium cinematic board render: peeche pehli photo ka dhundhla-dark background + film grain + slow camera
     push; aage photo-cards 3D me udte hue aate hain (har panel apne hisse ke time pe), neeche English tag,
     panels ke beech chamakte arrows (ya VS). Captions ki jagah khaali.
"""
import base64
import io
import json
import re
from pathlib import Path

from common import log

_PROMPT = """You plan a 2-3 panel visual explainer for ONE line of a Hindi documentary narration. The viewer must
understand the line from REAL PHOTOS only. Line (Hindi): {line}
Context: {desc}
Return ONLY JSON: {{"flow": "arrow" | "vs" | "steps", "panels": [{{"q": "2-5 word English photo search query for a REAL
photo (concrete object/place/person/scene, no abstract words)", "label": "1-3 word ENGLISH caption, UPPERCASE"}}]}}
Rules: 2 or 3 panels in the order the line explains them (cause -> effect, before -> after, A vs B). Use real named
people/places/organisations when the line names them. No text/diagram/chart queries."""


def _plan(desc, line, keys):
    key = (keys or {}).get("GEMINI") or ""
    try:
        import ai
        if key or ai.BACKUP["keys"].get("GROQ") or ai.BACKUP["keys"].get("OPENROUTER"):
            r = ai.ask_json(key, [_PROMPT.format(line=line, desc=desc)], temperature=0.3, timeout=40, budget=60) or {}
            pans = [p for p in (r.get("panels") or []) if isinstance(p, dict) and str(p.get("q") or "").strip()][:3]
            if len(pans) >= 2:
                for p in pans:
                    p["label"] = re.sub(r"[ऀ-ॿ]", "", str(p.get("label") or p["q"])).strip().upper()[:24] \
                        or str(p["q"]).upper()[:24]
                fl = str(r.get("flow") or "arrow").lower()
                return {"flow": fl if fl in ("arrow", "vs", "steps") else "arrow", "panels": pans}
    except Exception as e:
        log(f"   (real explainer plan skip: {str(e)[:80]})", show=False)
    parts = [x.strip(" .,") for x in re.split(r"\||;|->|→|\bvisuals:\b|,", str(desc or "")) if len(x.strip()) > 3][:3]
    if len(parts) < 2:
        return None
    return {"flow": "arrow", "panels": [{"q": p[:60], "label": " ".join(p.split()[:3]).upper()} for p in parts]}


def _real_photo(q, keys, used):
    import sources
    pk = (keys or {}).get("PIXABAY")
    for fn in (lambda: sources.wikimedia(q), lambda: sources.pixabay_images(q, pk, False) if pk else [],
               lambda: sources.openverse(q)):
        try:
            cands = fn() or []
        except Exception:
            cands = []
        for c in cands[:4]:
            if c.get("url") in used:
                continue
            p = sources.download(dict(c, kind="image"))
            if p:
                used.add(c.get("url"))
                return Path(p), "real"
    try:
        import cloud_visuals
        p = cloud_visuals.generate_scene_image(f"{q}, real documentary photograph", Path(sources.CACHE), W=1080, H=1080,
                                               keys=keys)
        if p:
            return Path(p), "ai"
    except Exception:
        pass
    return None, ""


def _b64(path, maxs=1200, blur=0):
    from PIL import Image, ImageFilter, ImageEnhance
    with Image.open(path) as im:
        im = im.convert("RGB")
        im.thumbnail((maxs, maxs))
        if blur:
            im = im.filter(ImageFilter.GaussianBlur(blur))
            im = ImageEnhance.Brightness(im).enhance(0.42)
        buf = io.BytesIO(); im.save(buf, "JPEG", quality=86)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


_HTML = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
__FONTS__
html,body{margin:0;width:__W__px;height:__H__px;overflow:hidden;background:#07090d}
#cam{position:absolute;inset:0;perspective:1600px;transform-origin:50% 45%}
#bg{position:absolute;inset:-6%;width:112%;height:112%;object-fit:cover}
#vig{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 42%,rgba(0,0,0,0) 0%,rgba(0,0,0,.55) 62%,rgba(0,0,0,.92) 100%)}
#grain{position:absolute;inset:0;opacity:.10;mix-blend-mode:overlay}
.card{position:absolute;transform-style:preserve-3d}
.ph{display:block;object-fit:cover;border:__B__px solid #f3f1ea;border-radius:__RR__px;box-shadow:0 __S1__px __S2__px rgba(0,0,0,.65)}
.tag{position:absolute;left:50%;white-space:nowrap;font-family:'VGPopB',sans-serif;color:#fff;letter-spacing:.06em;
 background:linear-gradient(100deg,rgba(9,11,17,.95),rgba(14,18,28,.85));padding:.28em .8em .3em;border-radius:.3em;
 box-shadow:0 10px 28px rgba(0,0,0,.6),inset 0 0 0 1px rgba(255,255,255,.12)}
.num{font-family:'VGAnton',sans-serif;color:#FFC24B;margin-right:.5em}
.vs{position:absolute;font-family:'VGAnton',sans-serif;color:#fff;text-shadow:0 0 30px #FF3B30,0 6px 20px #000}
svg{position:absolute;inset:0;overflow:visible;z-index:5;pointer-events:none}
</style></head><body><div id="cam"><img id="bg" src="__BG__"><canvas id="grain" width="320" height="560"></canvas>
<div id="vig"></div><div id="cards"></div><svg id="arr" width="__W__" height="__H__"></svg></div>
<script>(function(){
const P = __PANELS__, FLOW = "__FLOW__", D = __DUR__, W = __W__, H = __H__, U = __U__;
const c01 = x => Math.max(0, Math.min(1, x)), seg = (t, a, b) => c01((t - a) / (b - a));
const eOut = x => 1 - Math.pow(1 - x, 3), eExpo = x => x >= 1 ? 1 : 1 - Math.pow(2, -10 * x);
const spring = x => x >= 1 ? 1 : 1 - Math.exp(-6 * x) * Math.cos(9 * x);
const cards = document.getElementById('cards'), arr = document.getElementById('arr');
const n = P.length, portrait = H > W;
const cw = portrait ? W * (n === 2 ? 0.70 : 0.60) : W * (n === 2 ? 0.38 : 0.285);
const ch = cw * (portrait ? (n === 2 ? 0.64 : 0.53) : 0.66);
const pos = [];
for (let k = 0; k < n; k++) {
  if (portrait) { const y0 = H * 0.07, span = H * 0.675 - ch - y0;
    pos.push([W * (k % 2 ? 0.36 : 0.04), y0 + (n === 1 ? 0 : span * k / (n - 1)), (k % 2 ? 3 : -3)]); }
  else { const x0 = W * 0.045, span = W * 0.91 - cw;
    pos.push([x0 + span * k / Math.max(1, n - 1), H * 0.17 + (k % 2 ? H * 0.13 : 0), (k % 2 ? 2.5 : -2.5)]); }
}
const els = P.map((p, k) => {
  const c = document.createElement('div'); c.className = 'card';
  c.style.left = pos[k][0] + 'px'; c.style.top = pos[k][1] + 'px'; c.style.width = cw + 'px';
  c.innerHTML = `<img class="ph" src="${p.img}" style="width:${cw}px;height:${ch}px">` +
    `<div class="tag" style="font-size:${U * 0.40}px;top:${ch - U * 0.35}px"><span class="num">0${k + 1}</span>${p.label}</div>`;
  cards.appendChild(c); return c; });
const T = P.map((p, k) => Math.max(0, Math.min(D - 1.2, (D * 0.82) * k / n)));
let paths = [];
if (FLOW !== 'vs') for (let k = 0; k + 1 < n; k++) {
  const a = pos[k], b = pos[k + 1];
  const x1 = a[0] + cw * (portrait ? (k % 2 ? 0.2 : 0.8) : 1.0), y1 = a[1] + ch * (portrait ? 1.0 : 0.5);
  const x2 = b[0] + cw * (portrait ? (k % 2 ? 0.8 : 0.2) : 0.0), y2 = b[1] + (portrait ? 0 : ch * 0.5);
  const mx = (x1 + x2) / 2 + (portrait ? 0 : 0), my = (y1 + y2) / 2 - (portrait ? 0 : U * 1.2);
  const g = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  g.setAttribute('d', `M${x1},${y1} Q${portrait ? (x1 + x2) / 2 + (k % 2 ? -U : U) : mx},${my} ${x2},${y2}`);
  g.setAttribute('fill', 'none'); g.setAttribute('stroke', '#FFC24B'); g.setAttribute('stroke-width', U * 0.11);
  g.setAttribute('stroke-linecap', 'round');
  g.style.filter = 'drop-shadow(0 0 8px rgba(255,194,75,.8))';
  const m = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
  m.setAttribute('r', U * 0.20); m.setAttribute('fill', '#FF3B30'); m.style.filter = 'drop-shadow(0 0 10px #FF3B30)';
  arr.appendChild(g); arr.appendChild(m); paths.push([g, m, k]);
}
let vs = null;
if (FLOW === 'vs' && n >= 2) { vs = document.createElement('div'); vs.className = 'vs'; vs.textContent = 'VS';
  vs.style.fontSize = U * 1.6 + 'px'; cards.appendChild(vs);
  const a = pos[0], b = pos[1]; vs.style.left = ((a[0] + b[0]) / 2 + cw / 2 - U * 0.75) + 'px'; vs.style.top = ((a[1] + b[1]) / 2 + ch / 2 - U * 0.8) + 'px'; }
// grain
const gc = document.getElementById('grain').getContext('2d'); let seed = 7;
const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
window.renderAt = t => {
  document.getElementById('cam').style.transform = `scale(${1.0 + 0.05 * (t / D)}) translateY(${-H * 0.006 * t / D}px)`;
  document.getElementById('bg').style.transform = `translateX(${-W * 0.02 * t / D}px)`;
  els.forEach((c, k) => { const p = seg(t, T[k], T[k] + 0.75), s = spring(p);
    c.style.opacity = c01(p * 3);
    c.style.transform = `translateZ(${(1 - eExpo(p)) * 600}px) translateY(${(1 - s) * H * 0.04}px) rotateX(${(1 - eOut(p)) * 40}deg) rotateZ(${pos[k][2] * (0.4 + 0.6 * eOut(p))}deg)`;
    c.style.filter = `blur(${(1 - eOut(p)) * 10}px) brightness(${t > T[k] + 0.9 && k < n - 1 && t > T[k + 1] ? 0.72 : 1})`;
    const tag = c.querySelector('.tag'); const tp = eOut(seg(t, T[k] + 0.35, T[k] + 0.85));
    tag.style.transform = `translate(-50%, ${(1 - tp) * U * 0.6}px)`; tag.style.opacity = tp; });
  paths.forEach(([g, m, k]) => { const L = g.getTotalLength(), p = eOut(seg(t, T[k + 1] - 0.4, T[k + 1] + 0.2));
    g.style.strokeDasharray = `${L} ${L}`; g.style.strokeDashoffset = L * (1 - p); g.style.opacity = p > 0 ? 1 : 0;
    const pt = g.getPointAtLength(Math.max(0.01, L * p));
    m.setAttribute('cx', pt.x); m.setAttribute('cy', pt.y); m.style.opacity = p > 0.02 ? 1 : 0; });
  if (vs) { const p = seg(t, T[1] - 0.2, T[1] + 0.35); vs.style.opacity = c01(p * 2);
    vs.style.transform = `scale(${p < 1 ? 2.4 - 1.4 * p * p : 1 + 0.05 * Math.sin(t * 6)})`; }
  seed = 7 + Math.floor(t * 24); const id = gc.createImageData(320, 560);
  for (let i = 0; i < id.data.length; i += 4) { const v = rnd() * 255; id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 255; }
  gc.putImageData(id, 0, 0);
  return true;
};
window.renderAt(0);
})();</script></body></html>"""


def render(scene_desc, hindi_line, dur, out_mp4, W, H, style, keys, fps=30, bg_path=None):
    pl = _plan(scene_desc, hindi_line, keys)
    if not pl:
        return None
    used, panels = set(), []
    n_ai = 0
    for p in pl["panels"]:
        img, kind = _real_photo(p["q"], keys, used)
        if img:
            panels.append({"img": _b64(img), "label": re.sub(r"[<>&\"]", "", p["label"]), "_path": str(img)})
            n_ai += kind == "ai"
    if len(panels) < 2 or n_ai >= len(panels):
        log(f"   (real explainer: asli photo kam mili ({len(panels)}) – normal visual chalega)", show=False)
        return None
    from cine.overlay_fx import _font_css
    from cine.ai_explainer import render_html_to_mp4
    u = round(min(W, H) * (0.086 if W < H else 0.060), 2)
    html = (_HTML.replace("__FONTS__", _font_css()).replace("__W__", str(W)).replace("__H__", str(H))
            .replace("__BG__", _b64(panels[0]["_path"], 900, blur=18)).replace("__B__", str(max(6, int(u * 0.12))))
            .replace("__RR__", str(int(u * 0.12))).replace("__S1__", str(int(u * 0.3))).replace("__S2__", str(int(u * 0.9)))
            .replace("__PANELS__", json.dumps([{k: v for k, v in p.items() if k != "_path"} for p in panels]))
            .replace("__FLOW__", pl["flow"]).replace("__DUR__", f"{float(dur):.3f}").replace("__U__", str(u)))
    r = render_html_to_mp4(html, out_mp4, W, H, dur, style=style, fps=fps)
    if r:
        log(f"   ✨ Real Explainer: {len(panels)} asli panel ({', '.join(p['label'] for p in panels)}) – {pl['flow']}")
    return r
