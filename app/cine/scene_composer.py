"""v7.3 SCENE COMPOSER – har line ka apna "samjhane wala" scene (Nitish Rajput / Dhruv Rathee / reference videos jaisa).

Fixed template NAHI. Ek "building blocks" library hai (counter, photo cutout, cards + arrows, A vs B, list jisme cheezein
katen / tick hon, doori (Earth -> Moon), India / duniya ka naksha (state / desh highlight), timeline, bars, % donut,
English statement, thappa). Har line ke liye AI (Gemini -> Groq / OpenRouter backup) khud tay karta hai:
  * is line ke subjects kya hain, kaunse blocks, kis kram me, har block KIS HINDI SHABD pe aaye
  * har photo ki search query (asli photo; insaan / cheez ho to background hata ke cutout)
Phir ek hi JS runtime sab blocks ko 3D motion ke saath jodta hai: naya block beech me aata hai, pichhla chhota ho ke
upar chala jaata hai (kahani judti jaati hai). Background = us line ki asli footage ka dhundhla roop / taare / gehra.

style.txt:
  scene_composer = haan          (default haan)
  scene_har_line = 0.6           (Short me kitni lines tak scene, baaki asli footage – 0..1)
"""
import base64
import hashlib
import io
import json
import math
import re
import threading
from pathlib import Path

from common import log

DATA = Path(__file__).resolve().parent / "data"
STATE = {"planned": 0, "rendered": 0, "fail": 0}
PLANS = {}            # line -> scene spec
_LOCK = threading.Lock()
_REMBG = {"s": None, "tried": False}

BLOCKS = ("counter", "hero", "cards", "versus", "list", "distance", "map_india", "map_world", "timeline",
          "statement", "stamp", "bars", "percent")

# ------------------------------------------------------------------ 1. AI planner
_PROMPT = r"""You are the lead motion-graphics editor of a top Hindi explainer channel (style of Nitish Rajput, Dhruv Rathee).
For each numbered Hindi narration line, design ONE short animated explainer SCENE that makes the viewer instantly
understand what that line says, by showing its subjects visually, one after another, exactly when they are spoken.
Build every scene ONLY from these blocks (combine 1-4 per line, in spoken order):
  counter   {"value": number, "prefix": "₹|$|", "suffix": "CRORE|LAKH|KM|%|YEARS|...", "label": "SHORT ENGLISH"}
  hero      {"q": "photo search query", "label": "NAME / THING", "sub": "short role/fact", "cut": true|false}
            (cut=true for a person / object / vehicle / animal / planet -> background removed)
  cards     {"items": [{"q": "...", "label": "..."}], "flow": "arrow|none"}   (2-3 real photos; arrow = cause -> effect / steps)
  versus    {"left": {"q": "...", "label": "...", "value": "optional text"}, "right": {...}}
  list      {"title": "SHORT", "items": ["USA","RUSSIA","CHINA"], "mark": "cross|tick|none"}
  distance  {"from": {"q": "...", "label": "EARTH"}, "to": {"q": "...", "label": "MOON"}, "value": number, "unit": "KM"}
  map_india {"states": ["Assam", ...] (official English state names, may be empty), "label": "SHORT"}
  map_world {"countries": ["India","China", ...] (English country names), "label": "SHORT"}
  timeline  {"points": [{"year": "2019", "label": "CHANDRAYAAN-2"}, ...], "active": index}
  statement {"text": "3-8 word ENGLISH punchline", "accent": ["WORD"]}
  stamp     {"text": "FAILED|BANNED|ARRESTED|RECORD|FIRST|..."}
  bars      {"items": [{"label": "...", "value": number}], "unit": ""}
  percent   {"value": number, "label": "..."}
Every block also has "at": the EXACT Hindi word (copied from the line) where it should appear.
Scene background "bg": "footage" (blurred real footage of that line - default), "stars" (space topics), "dark".
Also give "mode": "scene" when a scene explains the line better than plain footage (numbers, money, comparisons,
lists, distances, places, dates/timelines, claims, how/why, records), or "footage" for pure visual action lines
(launch, crowd, explosion, nature) where real video is best. Use ONLY facts written in the line. English labels,
UPPERCASE, max 4 words. Photo queries: concrete real things ("ISRO Chandrayaan-3 lander Vikram", "Indian Parliament
building", "Narendra Modi"), never abstract words.
Example line: "सिर्फ ₹615 करोड़ में भारत ने वो कर दिखाया जो दुनिया का कोई देश नहीं कर पाया।" ->
{"i": 1, "mode": "scene", "bg": "footage", "steps": [
 {"type": "counter", "value": 615, "prefix": "₹", "suffix": "CRORE", "label": "MISSION BUDGET", "at": "₹615"},
 {"type": "map_india", "states": [], "label": "INDIA", "at": "भारत"},
 {"type": "statement", "text": "NO OTHER COUNTRY DID THIS", "accent": ["NO"], "at": "दुनिया"}]}
Example line: "पृथ्वी से चाँद करीब 3,84,000 किलोमीटर दूर है।" ->
{"i": 6, "mode": "scene", "bg": "stars", "steps": [{"type": "distance", "from": {"q": "planet Earth from space", "label":
"EARTH"}, "to": {"q": "full moon", "label": "MOON"}, "value": 384000, "unit": "KM", "at": "पृथ्वी"}]}
Return ONLY JSON: {"lines": [ ... one object per line ... ]}

Lines:
"""


def _norm_step(s):
    if not isinstance(s, dict):
        return None
    ty = str(s.get("type") or "").strip().lower()
    if ty not in BLOCKS:
        return None
    s = dict(s, type=ty)
    for k in ("label", "sub", "title", "text"):
        if k in s and isinstance(s[k], str):
            s[k] = re.sub(r"[ऀ-ॿ]+", "", s[k]).strip().upper()[:40]
    if ty in ("counter", "percent"):
        try:
            s["value"] = float(str(s.get("value")).replace(",", ""))
        except Exception:
            return None
    if ty == "distance":
        try:
            s["value"] = float(str(s.get("value")).replace(",", ""))
        except Exception:
            return None
        if not (isinstance(s.get("from"), dict) and isinstance(s.get("to"), dict)):
            return None
    if ty == "cards":
        its = [x for x in (s.get("items") or []) if isinstance(x, dict) and x.get("q")][:3]
        if len(its) < 2:
            return None
        s["items"] = its
    if ty == "versus" and not (isinstance(s.get("left"), dict) and isinstance(s.get("right"), dict)):
        return None
    if ty == "list":
        its = [re.sub(r"[ऀ-ॿ]+", "", str(x)).strip().upper()[:22] for x in (s.get("items") or [])]
        its = [x for x in its if x][:5]
        if len(its) < 2:
            return None
        s["items"] = its
    if ty == "hero" and not s.get("q"):
        return None
    if ty == "statement" and not s.get("text"):
        return None
    if ty == "bars":
        its = []
        for x in s.get("items") or []:
            try:
                its.append({"label": str(x.get("label"))[:18].upper(), "value": float(str(x.get("value")).replace(",", ""))})
            except Exception:
                pass
        if len(its) < 2:
            return None
        s["items"] = its[:5]
    if ty == "timeline":
        pts = [p for p in (s.get("points") or []) if isinstance(p, dict) and p.get("year")][:5]
        if len(pts) < 2:
            return None
        s["points"] = pts
    return s


def plan(lines, keys, hints=None, long_mode=False):
    """lines -> {i: spec}. AI na mile to {} (purana tareeka chalta rahega)."""
    PLANS.clear()
    key = (keys or {}).get("GEMINI") or ""
    try:
        import ai
        if not (key or ai.BACKUP["keys"].get("GROQ") or ai.BACKUP["keys"].get("OPENROUTER")):
            return PLANS
    except Exception:
        return PLANS
    for a in range(0, len(lines), 20):
        chunk = list(range(a, min(len(lines), a + 20)))
        rows = []
        for i in chunk:
            h = (hints or {}).get(i)
            rows.append(f"{i + 1}. {lines[i]}" + (f"   (editor hint – subjects: {h})" if h else ""))
        try:
            import ai
            r = ai.ask_json(key, [_PROMPT + "\n".join(rows)], temperature=0.35, timeout=90, budget=150) or {}
        except Exception as e:
            log(f"   (scene composer AI skip: {str(e)[:80]})", show=False)
            continue
        for ln in r.get("lines") or []:
            try:
                i = int(ln.get("i")) - 1
            except Exception:
                continue
            if i not in chunk:
                continue
            steps = [x for x in (_norm_step(s) for s in (ln.get("steps") or [])) if x][:4]
            if not steps:
                continue
            PLANS[i] = {"mode": str(ln.get("mode") or "scene").lower(), "bg": str(ln.get("bg") or "footage").lower(),
                        "steps": steps}
    STATE["planned"] = sum(1 for v in PLANS.values() if v["mode"] == "scene")
    log(f"   🎬 Scene Composer: {STATE['planned']} lines ke liye samjhane wale scene plan hue "
        f"({', '.join(sorted({s['type'] for v in PLANS.values() for s in v['steps']}))})")
    return PLANS


# ------------------------------------------------------------------ 2. assets (asli photo -> cutout)
def _rembg():
    if _REMBG["tried"]:
        return _REMBG["s"]
    _REMBG["tried"] = True
    try:
        from rembg import new_session
        for m in ("isnet-general-use", "u2netp"):
            try:
                _REMBG["s"] = new_session(m); break
            except Exception:
                continue
    except Exception as e:
        log(f"   (cutout engine nahi: {str(e)[:60]} – photo card lagega)", show=False)
    return _REMBG["s"]


def _has_alpha(im):
    if im.mode != "RGBA":
        return False
    a = im.getchannel("A")
    lo, hi = a.getextrema()
    if lo > 200:
        return False
    hist = a.histogram()
    return sum(hist[:20]) > 0.08 * im.size[0] * im.size[1]


def cutout(path):
    """Photo -> background hata ke PNG (RGBA) ya None."""
    from PIL import Image
    try:
        im = Image.open(path)
        im.load()
    except Exception:
        return None
    if _has_alpha(im.convert("RGBA")) and im.mode in ("RGBA", "LA", "P"):
        return im.convert("RGBA")
    s = _rembg()
    if not s:
        return None
    try:
        from rembg import remove
        with _LOCK:
            o = remove(im.convert("RGB"), session=s)
        bb = o.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
        if not bb:
            return None
        o = o.crop(bb)
        cov = sum(o.getchannel("A").histogram()[200:]) / float(o.size[0] * o.size[1])
        if cov < 0.12:                                       # kuch bacha hi nahi – kharab cutout
            return None
        return o
    except Exception as e:
        log(f"   (cutout fail: {str(e)[:60]})", show=False)
        return None


def _search_imgs(q, keys):
    import sources
    pk = (keys or {}).get("PIXABAY")
    out = []
    try:
        import web_sources
        out += [dict(c, kind="image") for c in (web_sources.real_subject_images(q, 3, keys) or [])]
    except Exception:
        pass
    for fn in (lambda: sources.wikimedia(q), lambda: sources.pixabay_images(q, pk, False) if pk else [],
               lambda: sources.openverse(q)):
        try:
            out += [dict(c, kind="image") for c in (fn() or [])[:4]]
        except Exception:
            pass
    return out


def get_image(q, keys, cut=False, used=None, work=None):
    """q -> {"path", "cut": PIL or None, "kind": real|ai} ya None."""
    import sources
    used = used if used is not None else set()
    for c in _search_imgs(q, keys):
        if not c.get("url") or c["url"] in used:
            continue
        p = sources.download(c)
        if not p:
            continue
        used.add(c["url"])
        res = {"path": str(p), "cut": None, "kind": "real"}
        if cut:
            res["cut"] = cutout(p)
        return res
    try:                                                     # asli na mile -> AI (purana niyam)
        import cloud_visuals
        prompt = (f"{q}, isolated single subject centered on a plain light grey background, realistic photo"
                  if cut else f"{q}, realistic documentary photograph")
        p = cloud_visuals.generate_scene_image(prompt, Path(work or sources.CACHE) / "scene_ai", W=1080, H=1080,
                                               keys=keys)
        if p:
            return {"path": str(p), "cut": cutout(p) if cut else None, "kind": "ai"}
    except Exception:
        pass
    return None


def _uri(img_or_path, maxs=1100, fmt="PNG", blur=0, dark=1.0):
    from PIL import Image, ImageFilter, ImageEnhance
    im = img_or_path if hasattr(img_or_path, "size") else Image.open(img_or_path)
    im = im.copy()
    im.thumbnail((maxs, maxs))
    if blur:
        im = im.convert("RGB").filter(ImageFilter.GaussianBlur(blur))
    if dark != 1.0:
        im = ImageEnhance.Brightness(im.convert("RGB")).enhance(dark)
    buf = io.BytesIO()
    if fmt == "JPEG":
        im.convert("RGB").save(buf, "JPEG", quality=86)
    else:
        im.convert("RGBA").save(buf, "PNG", optimize=True)
    return f"data:image/{fmt.lower()};base64," + base64.b64encode(buf.getvalue()).decode()


# ------------------------------------------------------------------ 3. maps (SVG path)
def _rings_path(rings, proj):
    out = []
    for r in rings:
        pts = r if r and isinstance(r[0][0], (int, float)) else (r[0] if r else [])
        if len(pts) < 3:
            continue
        out.append("M" + " L".join("%.1f,%.1f" % proj(x, y) for x, y in pts) + "Z")
    return " ".join(out)


def india_svg(states, w, h):
    d = json.load(open(DATA / "india_map.json", encoding="utf-8"))
    lon0, lon1, lat0, lat1 = 68.0, 97.5, 6.5, 37.2
    s = min(w / (lon1 - lon0), h / ((lat1 - lat0) * 1.08))
    ox = (w - (lon1 - lon0) * s) / 2
    proj = lambda x, y: (ox + (x - lon0) * s, (lat1 - y) * s * 1.08)
    want = {str(x).strip().lower() for x in (states or [])}
    base, hi = [], []
    for name, v in d["states"].items():
        p = _rings_path(v.get("rings") or [], proj)
        (hi if name.lower() in want else base).append(p)
    outline = _rings_path(d["india"], proj)
    return {"outline": outline, "base": " ".join(base), "hi": " ".join(hi), "n_hi": len(hi)}


def world_svg(countries, w, h):
    d = json.load(open(DATA / "world_map.json", encoding="utf-8"))
    alias = {"usa": "united states of america", "us": "united states of america", "america": "united states of america",
             "united states": "united states of america", "russia": "russia", "uk": "united kingdom", "britain":
             "united kingdom", "south korea": "south korea", "uae": "united arab emirates"}
    want = {alias.get(str(c).lower().strip(), str(c).lower().strip()) for c in (countries or [])}
    names = {k.lower(): k for k in d}
    sel = [names[c] for c in want if c in names]
    lon0, lon1, lat0, lat1 = -170.0, 190.0, -58.0, 80.0
    if sel:                                                  # chune deshon ke aas-paas zoom
        xs, ys = [], []
        for k in sel:
            for r in d[k]["rings"]:
                for x, y in (r if r and isinstance(r[0][0], (int, float)) else r[0]):
                    xs.append(x); ys.append(y)
        if xs:
            cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            span = max(max(xs) - min(xs), (max(ys) - min(ys)) * 1.4, 40) * 1.5
            lon0, lon1 = cx - span / 2, cx + span / 2
            lat0, lat1 = cy - span / 2.6, cy + span / 2.6
    s = min(w / (lon1 - lon0), h / (lat1 - lat0))
    ox, oy = (w - (lon1 - lon0) * s) / 2, (h - (lat1 - lat0) * s) / 2
    proj = lambda x, y: (ox + (x - lon0) * s, oy + (lat1 - y) * s)
    base, hi = [], []
    for k, v in d.items():
        p = _rings_path(v.get("rings") or [], proj)
        (hi if k in sel else base).append(p)
    return {"base": " ".join(base), "hi": " ".join(hi), "n_hi": len(sel)}


# ------------------------------------------------------------------ 4. runtime (HTML + JS block library)
_HTML = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>__FONTS__
html,body{margin:0;width:__W__px;height:__H__px;overflow:hidden;background:#05070b}
.abs{position:absolute}.big{font-family:'VGAnton',sans-serif;color:#fff;line-height:1}
.pop{font-family:'VGPopB',sans-serif;color:#fff;letter-spacing:.05em}.kick{font-family:'VGPopS',sans-serif;letter-spacing:.22em;color:#FFC24B}
.slot{position:absolute;transform-origin:50% 50%;will-change:transform,opacity,filter}
.tag{display:inline-block;font-family:'VGPopB',sans-serif;color:#fff;letter-spacing:.06em;padding:.3em .85em;border-radius:.32em;
 background:linear-gradient(100deg,rgba(9,11,17,.95),rgba(14,18,28,.85));box-shadow:0 10px 30px rgba(0,0,0,.6),inset 0 0 0 1px rgba(255,255,255,.14)}
.photo{object-fit:cover;border:__B__px solid #f3f1ea;border-radius:__R__px;box-shadow:0 24px 60px rgba(0,0,0,.65)}
.cut{object-fit:contain;filter:drop-shadow(0 26px 40px rgba(0,0,0,.7)) drop-shadow(0 0 30px rgba(255,194,75,.18))}
</style></head><body>
<div id="bgw" class="abs" style="inset:0;overflow:hidden"></div>
<div id="vig" class="abs" style="inset:0;background:radial-gradient(ellipse at 50% 38%,rgba(0,0,0,0) 0%,rgba(0,0,0,.55) 60%,rgba(0,0,0,.9) 100%)"></div>
<canvas id="grain" class="abs" width="270" height="480" style="inset:0;width:100%;height:100%;opacity:.07;mix-blend-mode:overlay"></canvas>
<div id="stage" class="abs" style="inset:0;perspective:1600px"></div>
<script>(function(){
const S=__SPEC__,W=__W__,H=__H__,U=__U__,D=S.dur,ACC='#FF3B30',GOLD='#FFC24B';
const c01=x=>Math.max(0,Math.min(1,x)),seg=(t,a,b)=>c01((t-a)/(b-a)),eo=x=>1-Math.pow(1-x,3),ei=x=>x*x*x,
 ex=x=>x>=1?1:1-Math.pow(2,-10*x),sp=x=>x>=1?1:1-Math.exp(-6.2*x)*Math.cos(9.2*x),
 eb=x=>{const c1=1.70158,c3=c1+1;return 1+c3*Math.pow(x-1,3)+c1*Math.pow(x-1,2);};
const el=(tag,css,html)=>{const e=document.createElement(tag);if(css)e.style.cssText=css;if(html!==undefined)e.innerHTML=html;return e;};
const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[m]));
const fmtN=(v,dec,ind)=>{let s=v.toFixed(dec||0);let [a,b]=s.split('.');a=ind?a.replace(/(\d)(?=(\d\d)+\d$)/g,'$1,'):a.replace(/\B(?=(\d{3})+(?!\d))/g,',');return b?a+'.'+b:a;};
const portrait=H>W;
// main slot + mini positions (captions ki jagah neeche khaali)
const MAIN=portrait?{x:W*.04,y:H*.20,w:W*.92,h:H*.47}:{x:W*.05,y:H*.17,w:W*.90,h:H*.50};
const MINI=portrait?[{x:W*.03,y:H*.045,w:W*.46,h:H*.13},{x:W*.51,y:H*.045,w:W*.46,h:H*.13}]:[{x:W*.03,y:H*.03,w:W*.30,h:H*.13},{x:W*.67,y:H*.03,w:W*.30,h:H*.13}];
// ---------------- background
const bgw=document.getElementById('bgw');let bgImg=null,stars=null;
if(S.bg==='footage'&&S.bgsrc){bgImg=el('img',`position:absolute;left:-6%;top:-6%;width:112%;height:112%;object-fit:cover`);bgImg.src=S.bgsrc;bgw.appendChild(bgImg);}
else if(S.bg==='stars'){stars=el('canvas',`position:absolute;inset:0`);stars.width=W;stars.height=H;bgw.appendChild(stars);bgw.style.background='radial-gradient(ellipse at 50% 30%,#0d1530 0%,#03040a 70%)';}
else{bgw.style.background='radial-gradient(ellipse at 50% 35%,#1a1f2b 0%,#07090d 75%)';}
let sd=13;const rn=()=>(sd=(sd*16807)%2147483647)/2147483647;const st=[...Array(320)].map(()=>[rn()*W,rn()*H,rn()*1.9+.3,rn()]);
const gc=document.getElementById('grain').getContext('2d');
// ---------------- blocks
const stage=document.getElementById('stage');
function box(){const b=el('div','position:absolute;left:0;top:0;width:100%;height:100%');return b;}
const B={};
B.counter=(s,w,h)=>{const r=box();const fs=Math.min(h*.42,w*.24);
 const n=el('div',`position:absolute;left:0;right:0;top:${h*.18}px;text-align:center;font-family:VGAnton;font-size:${fs}px;color:#fff;line-height:1;text-shadow:0 0 ${U*.6}px rgba(255,194,75,.5),0 ${fs*.06}px ${fs*.14}px #000`);
 const v=el('span');n.innerHTML=(s.prefix?`<span style="color:${GOLD};font-size:.6em;vertical-align:.3em;margin-right:.04em">${esc(s.prefix)}</span>`:'');n.appendChild(v);
 if(s.suffix)n.insertAdjacentHTML('beforeend',`<span style="color:${GOLD};font-size:.4em;margin-left:.1em">${esc(s.suffix)}</span>`);
 const bar=el('div',`position:absolute;left:${w*.22}px;right:${w*.22}px;top:${h*.18+fs*1.07}px;height:${U*.09}px;border-radius:9px;background:linear-gradient(90deg,${ACC},${GOLD});transform-origin:center`);
 const lab=el('div',`position:absolute;left:0;right:0;text-align:center;top:${h*.18+fs*1.07+U*.3}px;font-family:VGPopB;font-size:${U*.5}px;color:#fff;letter-spacing:.08em;text-shadow:0 3px 14px #000`,esc(s.label||''));
 r.append(n,bar,lab);const ind=s.prefix==='₹'||/CRORE|LAKH/.test(s.suffix||'');
 r.upd=lt=>{v.textContent=fmtN(s.value*ex(seg(lt,.05,1.2)),s.decimals||(s.value%1?1:0),ind);bar.style.transform=`scaleX(${ex(seg(lt,.3,.9))})`;lab.style.opacity=eo(seg(lt,.5,.9));};return r;};
B.hero=(s,w,h,A)=>{const r=box();const a=A[s._a];let img;
 if(a&&a.cut){img=el('img',`position:absolute;left:${w*.08}px;top:${h*.02}px;width:${w*.84}px;height:${h*.78}px`);img.className='cut';img.src=a.cut;}
 else if(a){const iw=w*.78,ih=Math.min(h*.72,iw*.68);img=el('img',`position:absolute;left:${(w-iw)/2}px;top:${h*.04}px;width:${iw}px;height:${ih}px`);img.className='photo';img.src=a.src;}
 else img=el('div');
 const t=el('div',`position:absolute;left:0;right:0;bottom:${h*.03}px;text-align:center`);t.innerHTML=`<span class="tag" style="font-size:${U*.55}px">${esc(s.label||'')}</span>`+(s.sub?`<div class="kick" style="font-size:${U*.32}px;margin-top:${U*.16}px;text-shadow:0 2px 10px #000">${esc(s.sub)}</div>`:'');
 r.append(img,t);r.upd=lt=>{const p=sp(seg(lt,0,.8));img.style.transform=`translateY(${(1-p)*h*.08}px) scale(${.85+.15*p+.04*lt/Math.max(1,D)})`;img.style.opacity=c01(lt*4);
 const q=eo(seg(lt,.35,.8));t.style.opacity=q;t.style.transform=`translateY(${(1-q)*U*.5}px)`;};return r;};
B.cards=(s,w,h,A)=>{const r=box();const n=s.items.length;const cw=portrait?w*(n===2?.62:.52):w*(n===2?.40:.29),ch=cw*(portrait?(n===2?.62:.52):.66);
 const pos=s.items.map((it,k)=>portrait?[k%2?w-cw-w*.02:w*.02,(h-ch-U*.6)*(n===1?0:k/(n-1))]:[ (w-cw)*(k/Math.max(1,n-1)),h*.12+(k%2?h*.12:0)]);
 const cs=s.items.map((it,k)=>{const c=el('div',`position:absolute;left:${pos[k][0]}px;top:${pos[k][1]}px;width:${cw}px`);const a=A[it._a];
  c.innerHTML=(a?`<img class="photo" src="${a.src}" style="width:${cw}px;height:${ch}px;display:block">`:'')+`<div style="text-align:center;margin-top:-${U*.45}px"><span class="tag" style="font-size:${U*.42}px"><span style="font-family:VGAnton;color:${GOLD};margin-right:.4em">0${k+1}</span>${esc(it.label||'')}</span></div>`;r.appendChild(c);return c;});
 const sv=document.createElementNS('http://www.w3.org/2000/svg','svg');sv.setAttribute('width',w);sv.setAttribute('height',h);sv.style.cssText='position:absolute;left:0;top:0;overflow:visible';r.appendChild(sv);
 const ar=[];if(s.flow!=='none')for(let k=0;k+1<n;k++){const a=pos[k],b=pos[k+1];const x1=a[0]+cw*(portrait?.5:1),y1=a[1]+ch*(portrait?1:.5),x2=b[0]+cw*(portrait?.5:0),y2=b[1]+(portrait?0:ch*.5);
  const p=document.createElementNS('http://www.w3.org/2000/svg','path');p.setAttribute('d',`M${x1},${y1} Q${(x1+x2)/2+(portrait?(k%2?-U:U):0)},${(y1+y2)/2-(portrait?0:U)} ${x2},${y2}`);
  p.setAttribute('fill','none');p.setAttribute('stroke',GOLD);p.setAttribute('stroke-width',U*.11);p.setAttribute('stroke-linecap','round');p.style.filter='drop-shadow(0 0 8px rgba(255,194,75,.8))';sv.appendChild(p);ar.push(p);}
 const T=s.items.map((it,k)=>it._t||k*0.7);
 r.upd=lt=>{cs.forEach((c,k)=>{const p=seg(lt,T[k],T[k]+.7);c.style.opacity=c01(p*3);c.style.transform=`perspective(1200px) translateZ(${(1-ex(p))*500}px) rotateX(${(1-eo(p))*35}deg) rotateZ(${(k%2?2:-2)*eo(p)}deg)`;c.style.filter=`blur(${(1-eo(p))*8}px)`;});
  ar.forEach((p,k)=>{const L=p.getTotalLength(),q=eo(seg(lt,T[k+1]-.35,T[k+1]+.25));p.style.strokeDasharray=`${L} ${L}`;p.style.strokeDashoffset=L*(1-q);});};return r;};
B.versus=(s,w,h,A)=>{const r=box();const cw=portrait?w*.46:w*.36,ch=cw*1.05;const side=(o,k)=>{const a=A[o._a];const c=el('div',`position:absolute;top:${h*.06}px;${k?'right':'left'}:0;width:${cw}px;text-align:center`);
  c.innerHTML=(a?(a.cut?`<img class="cut" src="${a.cut}" style="width:${cw}px;height:${ch}px">`:`<img class="photo" src="${a.src}" style="width:${cw}px;height:${ch}px">`):'')+`<div style="margin-top:${U*.2}px"><span class="tag" style="font-size:${U*.46}px">${esc(o.label||'')}</span></div>`+(o.value?`<div class="big" style="font-size:${U*.9}px;color:${k?ACC:GOLD};margin-top:${U*.2}px">${esc(o.value)}</div>`:'');r.appendChild(c);return c;};
 const L=side(s.left,0),R=side(s.right,1);const vs=el('div',`position:absolute;left:0;right:0;top:${h*.30}px;text-align:center;font-family:VGAnton;font-size:${U*1.7}px;color:#fff;text-shadow:0 0 30px ${ACC},0 6px 20px #000`,'VS');r.appendChild(vs);
 const tr=s.right._t||.8;r.upd=lt=>{const a=sp(seg(lt,0,.7)),b=sp(seg(lt,tr,tr+.7));L.style.transform=`translateX(${(1-a)*-w*.4}px) rotateY(${(1-a)*30}deg)`;L.style.opacity=c01(a*2);
  R.style.transform=`translateX(${(1-b)*w*.4}px) rotateY(${(1-b)*-30}deg)`;R.style.opacity=c01(b*2);const v=seg(lt,tr+.3,tr+.6);vs.style.opacity=c01(v*2);vs.style.transform=`scale(${v<1?2.5-1.5*v*v:1+.04*Math.sin(lt*6)})`;};return r;};
B.list=(s,w,h)=>{const r=box();const n=s.items.length;const ttl=el('div',`position:absolute;left:0;right:0;top:${h*.02}px;text-align:center`,s.title?`<span class="kick" style="font-size:${U*.4}px;text-shadow:0 2px 10px #000">${esc(s.title)}</span>`:'');r.appendChild(ttl);
 const rows=s.items.map((it,k)=>{const y=h*.14+k*(Math.min(h*.82/n,U*1.55));const c=el('div',`position:absolute;left:${w*.12}px;right:${w*.12}px;top:${y}px;height:${U*1.2}px;border-radius:${U*.2}px;background:linear-gradient(100deg,rgba(9,11,17,.94),rgba(16,20,30,.86));box-shadow:0 12px 30px rgba(0,0,0,.55),inset 0 0 0 1px rgba(255,255,255,.12);display:flex;align-items:center;padding:0 ${U*.5}px;box-sizing:border-box`);
  c.innerHTML=`<span style="font-family:VGAnton;color:${GOLD};font-size:${U*.6}px;margin-right:${U*.4}px">0${k+1}</span><span class="pop" style="font-size:${U*.6}px">${esc(it)}</span>`;
  const mk=s.mark==='tick'?el('div',`position:absolute;right:${U*.4}px;top:${U*.15}px;width:${U*.9}px;height:${U*.9}px;border-radius:50%;background:#19c37d;color:#fff;font-family:VGPopB;font-size:${U*.6}px;text-align:center;line-height:${U*.9}px`,'✓'):(s.mark==='cross'?el('div',`position:absolute;left:-${U*.15}px;right:-${U*.15}px;top:${U*.55}px;height:${U*.13}px;background:${ACC};box-shadow:0 0 16px ${ACC};transform-origin:left`):null);
  if(mk)c.appendChild(mk);r.appendChild(c);return [c,mk];});
 const T=s.items.map((it,k)=>.15+k*.32);r.upd=lt=>{ttl.style.opacity=eo(seg(lt,0,.4));rows.forEach(([c,mk],k)=>{const p=sp(seg(lt,T[k],T[k]+.6));c.style.opacity=c01(p*3);c.style.transform=`translateX(${(1-p)*(k%2?1:-1)*w*.3}px) rotateY(${(1-p)*(k%2?-25:25)}deg)`;
  if(mk){const q=ex(seg(lt,T[k]+.45,T[k]+.75));mk.style.transform=s.mark==='cross'?`scaleX(${q})`:`scale(${q})`;}});};return r;};
B.distance=(s,w,h,A)=>{const r=box();const fa=A[s.from._a],ta=A[s.to._a];const fw=Math.min(w*.48,h*.62),tw=Math.min(w*.32,h*.40);
 const f=el('img',`position:absolute;left:-${w*.04}px;top:${h-fw*.95}px;width:${fw}px;height:${fw}px;object-fit:contain`),t=el('img',`position:absolute;right:${w*.02}px;top:0;width:${tw}px;height:${tw}px;object-fit:contain`);
 f.className=t.className='cut';if(fa)f.src=fa.cut||fa.src;if(ta)t.src=ta.cut||ta.src;if(fa&&!fa.cut){f.style.borderRadius='50%';f.style.objectFit='cover';}if(ta&&!ta.cut){t.style.borderRadius='50%';t.style.objectFit='cover';}
 const sv=document.createElementNS('http://www.w3.org/2000/svg','svg');sv.setAttribute('width',w);sv.setAttribute('height',h);sv.style.cssText='position:absolute;left:0;top:0;overflow:visible';
 const x1=fw*.42,y1=h-fw*.92,x2=w-tw*.95,y2=tw*.5;const p=document.createElementNS('http://www.w3.org/2000/svg','path');p.setAttribute('d',`M${x1},${y1} Q${x1+w*.02},${y2} ${x2},${y2}`);
 p.setAttribute('fill','none');p.setAttribute('stroke',GOLD);p.setAttribute('stroke-width',U*.1);p.setAttribute('stroke-linecap','round');p.style.filter='drop-shadow(0 0 10px rgba(255,194,75,.9))';
 const dot=document.createElementNS('http://www.w3.org/2000/svg','circle');dot.setAttribute('r',U*.2);dot.setAttribute('fill','#fff');dot.style.filter='drop-shadow(0 0 14px #fff)';sv.append(p,dot);
 const lab=el('div',`position:absolute;left:${portrait?w*.40:w*.38}px;top:${portrait?h*.42:h*.30}px`);const km=el('span');lab.innerHTML=`<div class="kick" style="font-size:${U*.34}px">DISTANCE</div>`;const big=el('div',`font-family:VGAnton;font-size:${U*1.55}px;color:#fff;line-height:1;text-shadow:0 0 30px rgba(255,194,75,.5),0 10px 24px #000`);big.appendChild(km);big.insertAdjacentHTML('beforeend',`<span style="color:${GOLD};font-size:.42em;margin-left:.1em">${esc(s.unit||'')}</span>`);lab.appendChild(big);
 const lf=el('div',`position:absolute;left:${fw*.25}px;top:${h-U*.2}px`,`<span class="tag" style="font-size:${U*.42}px">${esc(s.from.label||'')}</span>`),lt_=el('div',`position:absolute;right:${tw*.15}px;top:${tw+U*.1}px`,`<span class="tag" style="font-size:${U*.42}px">${esc(s.to.label||'')}</span>`);
 r.append(sv,f,t,lab,lf,lt_);const T2=s.to._t||.5;const ind=/KM|LAKH|CRORE/.test(s.unit||'');
 r.upd=lt=>{const a=sp(seg(lt,0,.7)),b=sp(seg(lt,T2,T2+.7));f.style.transform=`translateX(${(1-a)*-w*.3}px) rotate(${lt*6}deg)`;f.style.opacity=c01(a*3);t.style.transform=`translate(${(1-b)*w*.3}px,${(1-b)*-h*.1}px)`;t.style.opacity=c01(b*3);
  const L=p.getTotalLength(),q=eo(seg(lt,T2+.3,T2+1.5));p.style.strokeDasharray=`${L} ${L}`;p.style.strokeDashoffset=L*(1-q);const pt=p.getPointAtLength(Math.max(.1,L*q));dot.setAttribute('cx',pt.x);dot.setAttribute('cy',pt.y);dot.style.opacity=q>0&&q<1?1:0;
  const lp=seg(lt,T2+.4,T2+1.6);km.textContent=fmtN(s.value*ex(lp),0,ind);lab.style.opacity=c01(lp*4);lab.style.transform=`scale(${.8+.2*sp(seg(lt,T2+.4,T2+1))})`;lf.style.opacity=eo(seg(lt,.5,.9));lt_.style.opacity=eo(seg(lt,T2+.4,T2+.8));};return r;};
B.map_india=(s,w,h,A)=>{const r=box();const m=s._map;const sv=el('div','position:absolute;left:0;top:0',`<svg width="${w}" height="${h*.86}" style="overflow:visible"><defs><linearGradient id="tri" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FF9933"/><stop offset=".5" stop-color="#ffffff"/><stop offset="1" stop-color="#138808"/></linearGradient><filter id="gl"><feGaussianBlur stdDeviation="9" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>
 <path class="o" d="${m.outline}" fill="${m.n_hi?'rgba(30,36,48,.92)':'url(#tri)'}" stroke="#fff" stroke-width="3" filter="url(#gl)"/>${m.n_hi?`<path class="hs" d="${m.hi}" fill="${ACC}" stroke="#fff" stroke-width="2" style="filter:drop-shadow(0 0 14px ${ACC})"/>`:''}</svg>`);
 const lab=el('div',`position:absolute;left:0;right:0;top:${h*.86}px;text-align:center`,`<span class="tag" style="font-size:${U*.55}px">${esc(s.label||'INDIA')}</span>`);r.append(sv,lab);const o=sv.querySelector('.o'),hs=sv.querySelector('.hs');
 r.upd=lt=>{const p=seg(lt,0,.9);sv.style.transform=`perspective(1200px) rotateX(${(1-sp(p))*50}deg) scale(${.7+.3*eo(p)})`;sv.style.opacity=c01(p*3);o.style.strokeDasharray='9000';o.style.strokeDashoffset=9000*(1-eo(seg(lt,0,1.1)));
  if(hs){const q=seg(lt,.7,1.2);hs.style.opacity=q*(0.75+0.25*Math.sin(lt*5));}lab.style.opacity=eo(seg(lt,.5,.9));};return r;};
B.map_world=(s,w,h)=>{const r=box();const m=s._map;const sv=el('div','position:absolute;left:0;top:0',`<svg width="${w}" height="${h*.86}" style="overflow:visible"><path d="${m.base}" fill="rgba(120,130,150,.35)" stroke="rgba(255,255,255,.35)" stroke-width="1"/><path class="hs" d="${m.hi}" fill="${ACC}" stroke="#fff" stroke-width="2" style="filter:drop-shadow(0 0 16px ${ACC})"/></svg>`);
 const lab=el('div',`position:absolute;left:0;right:0;top:${h*.86}px;text-align:center`,`<span class="tag" style="font-size:${U*.55}px">${esc(s.label||'')}</span>`);r.append(sv,lab);const hs=sv.querySelector('.hs');
 r.upd=lt=>{const p=seg(lt,0,.9);sv.style.transform=`scale(${1.25-.25*eo(p)})`;sv.style.opacity=c01(p*2.5);hs.style.opacity=seg(lt,.5,1.0)*(0.8+0.2*Math.sin(lt*5));lab.style.opacity=eo(seg(lt,.6,1));};return r;};
B.timeline=(s,w,h)=>{const r=box();const n=s.points.length,y=h*.5;const line=el('div',`position:absolute;left:${w*.06}px;right:${w*.06}px;top:${y}px;height:${U*.08}px;background:linear-gradient(90deg,rgba(255,255,255,.2),#fff,rgba(255,255,255,.2));transform-origin:left`);r.appendChild(line);
 const ps=s.points.map((p,k)=>{const x=w*.1+(w*.8)*(n===1?0:k/(n-1));const act=k===(s.active==null?n-1:s.active);const d=el('div',`position:absolute;left:${x-U*.3}px;top:${y-U*.26}px;width:${U*.6}px;height:${U*.6}px;border-radius:50%;background:${act?ACC:'#fff'};box-shadow:0 0 ${act?U*.7:U*.3}px ${act?ACC:'#fff'}`);
  const cw_=Math.min(w*.9/n,U*5.2);const lx=Math.max(0,Math.min(w-cw_,x-cw_/2));const yl=el('div',`position:absolute;left:${lx}px;width:${cw_}px;text-align:center;top:${y-U*1.75}px`,`<div style="font-family:VGAnton;font-size:${U*(act?1.2:.95)}px;color:${act?GOLD:'#fff'};text-shadow:0 4px 14px #000">${esc(p.year)}</div>`);
  const ll=el('div',`position:absolute;left:${x-cw_/2}px;width:${cw_}px;text-align:center;top:${y+U*.62}px`,`<span class="tag" style="font-size:${U*.34}px;${act?'box-shadow:0 0 0 2px '+GOLD+' inset;':''}">${esc(String(p.label||'').toUpperCase())}</span>`);yl.appendChild(ll);ll.style.position='static';ll.style.marginTop=(U*2.35)+'px';r.append(d,yl);return [d,yl];});
 r.upd=lt=>{line.style.transform=`scaleX(${ex(seg(lt,0,.8))})`;ps.forEach(([d,yl],k)=>{const p=sp(seg(lt,.3+k*.3,.8+k*.3));d.style.transform=`scale(${p})`;yl.style.opacity=c01(p*2);yl.style.transform=`translateY(${(1-p)*-U*.5}px)`;});};return r;};
B.statement=(s,w,h)=>{const r=box();const words=String(s.text||'').split(/\s+/).filter(Boolean);const acc=(s.accent||[]).map(x=>String(x).toUpperCase());
 const wrap=el('div',`position:absolute;left:${w*.04}px;right:${w*.04}px;top:${h*.18}px;text-align:center;font-family:VGAnton;font-size:${Math.min(U*1.45,w*.9/Math.max(6,Math.max(...words.map(x=>x.length))*0.55*2.2))}px;line-height:1.08;color:#fff;text-shadow:0 8px 26px #000`);
 const sp_=words.map(wd=>{const e=el('span','display:inline-block;margin:0 .14em',esc(wd));if(acc.includes(wd.replace(/[^A-Z0-9']/g,'')))e.style.color=GOLD;wrap.appendChild(e);return e;});r.appendChild(wrap);
 const ul=el('div',`position:absolute;left:${w*.3}px;right:${w*.3}px;top:${h*.82}px;height:${U*.09}px;background:${ACC};box-shadow:0 0 14px ${ACC};transform-origin:center`);r.appendChild(ul);
 r.upd=lt=>{sp_.forEach((e,k)=>{const p=sp(seg(lt,k*.09,k*.09+.55));e.style.opacity=c01(p*3);e.style.transform=`translateY(${(1-p)*U*.8}px) rotateX(${(1-p)*70}deg)`;e.style.filter=`blur(${(1-eo(seg(lt,k*.09,k*.09+.4)))*6}px)`;});ul.style.transform=`scaleX(${ex(seg(lt,.4+words.length*.09,.9+words.length*.09))})`;};return r;};
B.stamp=(s,w,h)=>{const r=box();const txt=esc(String(s.text||'').toUpperCase());const fs=Math.min(U*1.9,w*.8/Math.max(4,txt.length)*1.6);
 const e=el('div',`position:absolute;left:50%;top:${h*.45}px;font-family:VGAnton;font-size:${fs}px;letter-spacing:.06em;color:${ACC};padding:${fs*.1}px ${fs*.3}px;border:${fs*.09}px solid ${ACC};border-radius:${fs*.14}px;white-space:nowrap;background:rgba(255,59,48,.10);filter:drop-shadow(0 8px 20px rgba(0,0,0,.5))`,txt);r.appendChild(e);
 r.upd=lt=>{const p=seg(lt,0,.3);const sc=p<1?2.6-1.6*ei(p):1+.06*Math.exp(-(lt-.3)*9)*Math.cos((lt-.3)*40);e.style.transform=`translate(-50%,-50%) scale(${sc}) rotate(${-10+(1-p)*8}deg)`;e.style.opacity=c01(p*2.5);};return r;};
B.bars=(s,w,h)=>{const r=box();const n=s.items.length,mx=Math.max(...s.items.map(x=>x.value))||1;const bh=Math.min(U*1.15,h*.8/n);
 const rows=s.items.map((it,k)=>{const y=h*.08+k*(bh+U*.35);const lab=el('div',`position:absolute;left:${w*.03}px;top:${y}px;width:${w*.30}px;height:${bh}px;display:flex;align-items:center;justify-content:flex-end;padding-right:${U*.3}px;box-sizing:border-box`,`<span class="pop" style="font-size:${U*.42}px;text-shadow:0 2px 10px #000">${esc(it.label)}</span>`);
  const bar=el('div',`position:absolute;left:${w*.34}px;top:${y}px;height:${bh}px;width:${(w*.56)*(it.value/mx)}px;border-radius:${U*.15}px;background:linear-gradient(90deg,${k===0?ACC:'#3a7bd5'},${k===0?GOLD:'#6fb1fc'});transform-origin:left;box-shadow:0 10px 26px rgba(0,0,0,.5)`);
  const v=el('div',`position:absolute;top:${y}px;height:${bh}px;display:flex;align-items:center;font-family:VGAnton;font-size:${U*.7}px;color:#fff;text-shadow:0 3px 12px #000`);r.append(lab,bar,v);return [lab,bar,v,it,y];});
 r.upd=lt=>{rows.forEach(([lab,bar,v,it],k)=>{const p=ex(seg(lt,.2+k*.25,1.1+k*.25));bar.style.transform=`scaleX(${p})`;lab.style.opacity=eo(seg(lt,k*.25,.4+k*.25));v.textContent=fmtN(it.value*p,it.value%1?1:0,false)+(s.unit?' '+s.unit:'');v.style.left=(w*.34+(w*.56)*(it.value/mx)*p+U*.25)+'px';v.style.opacity=c01(p*3);});};return r;};
B.percent=(s,w,h)=>{const r=box();const R=Math.min(w,h)*.33,cx=w/2,cy=h*.42,C=2*Math.PI*R;
 const sv=el('div','position:absolute;left:0;top:0',`<svg width="${w}" height="${h}"><circle cx="${cx}" cy="${cy}" r="${R}" fill="none" stroke="rgba(255,255,255,.14)" stroke-width="${U*.55}"/><circle class="a" cx="${cx}" cy="${cy}" r="${R}" fill="none" stroke="${GOLD}" stroke-width="${U*.55}" stroke-linecap="round" transform="rotate(-90 ${cx} ${cy})" stroke-dasharray="${C} ${C}" style="filter:drop-shadow(0 0 14px rgba(255,194,75,.7))"/></svg>`);
 const n=el('div',`position:absolute;left:0;right:0;top:${cy-U*.95}px;text-align:center;font-family:VGAnton;font-size:${U*1.6}px;color:#fff`);const lab=el('div',`position:absolute;left:0;right:0;top:${cy+R+U*.6}px;text-align:center`,`<span class="tag" style="font-size:${U*.5}px">${esc(s.label||'')}</span>`);
 r.append(sv,n,lab);const a=sv.querySelector('.a');r.upd=lt=>{const p=ex(seg(lt,.1,1.3));a.style.strokeDashoffset=C*(1-p*s.value/100);n.textContent=fmtN(s.value*p,s.value%1?1:0)+'%';lab.style.opacity=eo(seg(lt,.6,1));};return r;};
// ---------------- director: steps ko slots me chalana
const steps=S.steps.map((s,k)=>{const slot=el('div','');slot.className='slot';slot.style.left=MAIN.x+'px';slot.style.top=MAIN.y+'px';slot.style.width=MAIN.w+'px';slot.style.height=MAIN.h+'px';stage.appendChild(slot);
 const fn=B[s.type]||B.statement;const r=fn(s,MAIN.w,MAIN.h,S.assets);slot.appendChild(r);return {s,slot,r,t0:s._t0};});
const MINI_OK={counter:1,statement:0,stamp:0,map_india:1,map_world:1,hero:1,percent:1,distance:0,cards:0,versus:0,list:0,timeline:0,bars:0};
function place(k,t){const st_=steps[k],nx=steps.slice(k+1).find(x=>x.t0<=t);const lt=t-st_.t0;
 if(lt<0){st_.slot.style.opacity=0;return;}
 let sc=1,tx=0,ty=0,op=1,bl=0;
 if(nx){const q=eo(seg(t,nx.t0-.05,nx.t0+.45));const later=steps.slice(k+1).filter(x=>x.t0<=t).length;
  const minis=steps.slice(0,k).filter(x=>MINI_OK[x.s.type]).length;
  if(MINI_OK[st_.s.type]&&minis<2&&later<=2){const m=MINI[minis%2];const s2=Math.min(m.w/MAIN.w,m.h/MAIN.h);sc=1-(1-s2)*q;tx=(m.x+m.w/2-(MAIN.x+MAIN.w/2))*q;ty=(m.y+m.h/2-(MAIN.y+MAIN.h/2))*q;}
  else{op=1-q;bl=q*10;sc=1-.12*q;ty=-H*.04*q;}}
 const ent=seg(lt,0,.18);op*=c01(ent*1.2+(lt>0?.0:0));
 st_.slot.style.opacity=op;st_.slot.style.filter=bl?`blur(${bl}px)`:'none';st_.slot.style.transform=`translate(${tx}px,${ty}px) scale(${sc})`;st_.r.upd(lt);}
window.renderAt=t=>{
 if(bgImg)bgImg.style.transform=`scale(${1+.07*t/D}) translateX(${-W*.015*t/D}px)`;
 if(stars){const c=stars.getContext('2d');c.clearRect(0,0,W,H);st.forEach(([x,y,z,p])=>{c.fillStyle=`rgba(255,255,255,${.3+.45*Math.abs(Math.sin(t*2.2+p*9))})`;c.beginPath();c.arc(x,(y+t*6*z)%H,z,0,7);c.fill();});}
 sd=7+Math.floor(t*24);const id=gc.createImageData(270,480);for(let i=0;i<id.data.length;i+=4){const v=rn()*255;id.data[i]=id.data[i+1]=id.data[i+2]=v;id.data[i+3]=255;}gc.putImageData(id,0,0);
 for(let k=0;k<steps.length;k++)place(k,t);return true;};
window.renderAt(0);
})();</script></body></html>"""


def _timeline(sent, steps, st, en):
    """Har step ka time (scene ke andar) – jis shabd pe bola gaya. Kam se kam 0.9s ka gap."""
    try:
        import line_director as L
    except Exception:
        L = None
    dur = max(1.2, en - st)
    ts = []
    prev = st
    for k, s in enumerate(steps):
        t = L.word_time(sent, s.get("at"), prev) if (L and s.get("at")) else None
        if t is None:
            t = st + dur * k / max(1, len(steps))
        t = max(t - 0.12, prev if k == 0 else prev + 0.9)
        ts.append(t)
        prev = t
    ts = [min(max(0.0, t - st), max(0.0, dur - 0.9)) for t in ts]
    ts[0] = 0.0
    return ts


def build(i, sent, st, en, W, H, keys, work, bg_path=None, fps=30, style=None):
    """Line i ka scene -> mp4 path ya None."""
    spec = PLANS.get(i)
    if not spec or spec.get("mode") != "scene":
        return None
    out = Path(work) / "shots" / f"scene_{i:02d}.mp4"
    if out.exists() and out.stat().st_size > 20000:
        return str(out)
    steps = [dict(s) for s in spec["steps"]]
    # v9.21: VS / versus block sirf asli tulna wali line pe (style.txt: vs_sirf_tulna = haan | nahi)
    try:
        import pro_composer as _pcv
        if not _pcv._is_compare_line(sent, style or {}):
            _ns = []
            for s_ in steps:
                if s_.get("type") == "versus":
                    _its = [dict(s_[k]) for k in ("left", "right") if isinstance(s_.get(k), dict) and s_[k].get("q")]
                    if len(_its) >= 2:
                        _ns.append({"type": "cards", "items": _its, "at": s_.get("at")})
                        log(f"   line {i + 1}: VS card hataya (line me tulna nahi) -> cards", show=False)
                    continue
                _ns.append(s_)
            steps = _ns or steps
            if not steps or all(s_.get("type") == "versus" for s_ in steps):
                return None
    except Exception as _ve:
        log(f"   (VS gate skip: {str(_ve)[:60]})", show=False)
    ts = _timeline(sent, steps, st, en)
    assets, used = [], set()
    u = round(min(W, H) * (0.086 if W < H else 0.060), 2)

    def add_asset(q, cut):
        r_ = get_image(q, keys, cut=cut, used=used, work=work)
        if not r_:
            return None
        a = {"src": _uri(r_["path"], 1100, "JPEG")}
        if r_.get("cut") is not None:
            a["cut"] = _uri(r_["cut"], 1000, "PNG")
        assets.append(a)
        return len(assets) - 1

    ok_steps = []
    for s, t0 in zip(steps, ts):
        s["_t0"] = round(t0, 3)
        ty = s["type"]
        try:
            if ty == "hero":
                s["_a"] = add_asset(s["q"], bool(s.get("cut")))
                if s["_a"] is None:
                    continue
            elif ty == "cards":
                for k, it in enumerate(s["items"]):
                    it["_a"] = add_asset(it["q"], False)
                    it["_t"] = 0.0 if k == 0 else 0.75 * k
                if sum(1 for it in s["items"] if it.get("_a") is not None) < 2:
                    continue
            elif ty == "versus":
                for side in ("left", "right"):
                    if s[side].get("q"):
                        s[side]["_a"] = add_asset(s[side]["q"], True)
                s["right"]["_t"] = 0.8
            elif ty == "distance":
                s["from"]["_a"] = add_asset(s["from"].get("q") or s["from"].get("label") or "earth", True)
                s["to"]["_a"] = add_asset(s["to"].get("q") or s["to"].get("label") or "moon", True)
                s["to"]["_t"] = 0.5
                if s["from"]["_a"] is None or s["to"]["_a"] is None:
                    continue
            elif ty == "map_india":
                s["_map"] = india_svg(s.get("states"), (W * 0.92 if W < H else W * 0.5), H * 0.47 * 0.86)
            elif ty == "map_world":
                s["_map"] = world_svg(s.get("countries"), W * 0.92, H * 0.47 * 0.86)
                if not s["_map"]["n_hi"]:
                    continue
        except Exception as e:
            log(f"   (scene step skip line {i + 1} {ty}: {str(e)[:60]})", show=False)
            continue
        ok_steps.append(s)
    if not ok_steps:
        STATE["fail"] += 1
        return None
    bg = spec.get("bg") or "footage"
    bgsrc = ""
    if bg == "footage":
        try:
            if bg_path and Path(str(bg_path)).exists():
                bgsrc = _uri(bg_path, 900, "JPEG", blur=16, dark=0.42)
        except Exception:
            bgsrc = ""
        if not bgsrc:
            bg = "dark"
    dur = max(1.6, en - st + 0.15)
    sp = {"dur": dur, "bg": bg, "bgsrc": bgsrc, "steps": ok_steps, "assets": assets}
    from cine.overlay_fx import _font_css
    from cine.ai_explainer import render_html_to_mp4
    html = (_HTML.replace("__FONTS__", _font_css()).replace("__W__", str(W)).replace("__H__", str(H))
            .replace("__U__", str(u)).replace("__B__", str(max(6, int(u * 0.12)))).replace("__R__", str(int(u * 0.14)))
            .replace("__SPEC__", json.dumps(sp, ensure_ascii=False)))
    out.parent.mkdir(parents=True, exist_ok=True)
    r = render_html_to_mp4(html, str(out), W, H, dur, style=style or {}, fps=fps, cap_fmt="jpeg")
    if r:
        STATE["rendered"] += 1
        log(f"   🎬 line {i + 1}: scene ✓ ({' → '.join(s['type'] for s in ok_steps)})")
        return r
    STATE["fail"] += 1
    return None
