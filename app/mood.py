"""v6.6 MOOD ENGINE – har line ka mood (Curious / Sad / Engaging / Normal) -> BGM, SFX aur editing usi hisaab se.

* detect_line(text)      : ek line ka mood (Hindi + English shabd, bina internet, turant)
* line_moods(sents, ...) : poori script ke moods (Visual Planner me aapne jo mood lock kiya wo SABSE pehle),
                           phir smoothing (1 akeli line ka mood beech me na kude – BGM baar-baar na badle)
* segments(...)          : time ke hisaab se mood ke tukde (BGM crossfade isi pe)
* build_bed(...)         : 4 mood tracks ko line timestamps pe 1.2-1.5s crossfade ke saath jodta hai
* sfx_gain(mood, cat)    : SFX filter – sad line pe pop/cash/glitch/wrong NAHI, sirf halka whoosh
* LOOK                   : mood -> colour look (render.LOOKS) – editing bhi mood ke hisaab se

Band karna ho to style.txt:  mood_bgm = nahi   (BGM purana)   |   mood_sfx = nahi   |   mood_look = nahi
"""
import random
import re
from pathlib import Path

MOODS = ("curious", "sad", "engaging", "normal")

_RE = {
    "sad": re.compile(
        r"(मौत|रोते|रोती|रो\s*रहे|मर\s*गए|मर\s*गया|मर\s*गई|मारे\s*गए|जान\s*चली|जान\s*गई|शहीद|दुख|दुःख|दर्द|आंसू|आँसू|रो\s*पड़|रोने|"
        r"त्रासदी|हादसा|हादसे|बर्बाद|तबाह|उजड़|अनाथ|बेघर|भूख|गरीबी|अकेल|बीमार|कैंसर|अंतिम\s*संस्कार|"
        r"दफन|लाश|शव|बलिदान|खो\s*दिया|खो\s*दी|कभी\s*नहीं\s*लौट|टूट\s*गया|टूट\s*गई|मासूम|पीड़ित|"
        r"died|death|dead|killed|tragedy|tragic|grief|mourning|funeral|orphan|homeless|starv|suffer|lost\s+everything|"
        r"heartbreak|victim|cancer|sacrifice)", re.I),
    "curious": re.compile(
        r"(रहस्य|राज़|राज\b|सीक्रेट|छुपा|छिपा|अजीब|हैरान|सोचो|सोचिए|कल्पना|क्या\s*आप|क्यों|कैसे|किसने|कौन|"
        r"पता\s*है|जानते\s*हो|सवाल|पहेली|अनसुलझ|किसी\s*को\s*नहीं\s*पता|असली\s*सच|सच\s*क्या|लेकिन\s*असली|"
        r"मगर|पर\s*असली|ट्विस्ट|अचानक|चौंका|गायब|\?|"
        r"mystery|secret|hidden|strange|weird|why|how|who|imagine|unknown|unsolved|twist|suddenly|vanish)", re.I),
    "engaging": re.compile(
        r"(सबसे\s*बड़|सबसे\s*तेज|रिकॉर्ड|दुनिया\s*का\s*पहला|पहली\s*बार|जबरदस्त|कमाल|धमाका|विस्फोट|लॉन्च|"
        r"जीत|जीता|हराया|हमला|युद्ध|मिसाइल|रॉकेट|उड़ान|करोड़|अरब|बिलियन|ट्रिलियन|गुना|तेज़ी|"
        r"खुलासा|बड़ा\s*खुलासा|ब्रेकिंग|वायरल|सुपर|पावर|ताकत|शक्तिशाली|खतरनाक|"
        r"record|fastest|biggest|largest|first\s+ever|launch|explosion|blast|attack|war|missile|rocket|billion|"
        r"trillion|breaking|viral|powerful|massive|insane|incredible|win|won|beat)", re.I),
}
_CTA = re.compile(r"(सब्सक्राइब|फॉलो|लाइक\s*कर|कमेंट|शेयर\s*कर|अगली\s*वीडियो|subscribe|follow|comment)", re.I)

# SFX filter: (mood -> {category: gain}) – jo category list me nahi wo is mood me BLOCK (0)
SFX_RULES = {
    "sad":      {"whoosh": 0.45, "riser": 0.0, "paper": 0.35},
    "curious":  {"riser": 0.9, "ticks": 0.9, "click": 0.75, "whoosh": 0.85, "ding": 0.6, "paper": 0.6, "typing": 0.7},
    "engaging": {"boom": 1.0, "impact": 1.0, "whoosh": 1.0, "flash": 0.9, "riser": 0.9, "ding": 0.85, "pop": 0.7,
                 "stamp": 0.9, "drop": 0.9, "click": 0.7, "cash": 0.7, "typing": 0.7},
    "normal":   {"paper": 0.9, "click": 0.9, "whoosh": 0.85, "ding": 0.75, "typing": 0.75, "pop": 0.45},
}
# editing ka rang (render.LOOKS) – engaging = channel ka normal punchy look (None)
LOOK = {"sad": "sad", "curious": "curious", "engaging": None, "normal": None}
# BGM ka volume mood ke hisaab se (sad halka, engaging thoda bhara)
BED_GAIN = {"sad": 0.85, "curious": 0.95, "engaging": 1.05, "normal": 0.9}


def _yes(v, d="haan"):
    return str(v if v is not None else d).strip().lower() not in ("nahi", "no", "off", "0", "false", "band")


def detect_line(text):
    t = str(text or "")
    if not t.strip():
        return "normal"
    if _CTA.search(t) and len(t) < 160:
        return "normal"
    hits = {m: len(rx.findall(t)) for m, rx in _RE.items()}
    if hits["sad"] >= 1 and hits["sad"] >= hits["engaging"]:
        return "sad"
    if hits["curious"] >= 1 and hits["curious"] >= hits["engaging"]:
        return "curious"
    if hits["engaging"] >= 1:
        return "engaging"
    return "normal"


def norm(m):
    m = str(m or "").strip().lower()
    alias = {"curiosity": "curious", "mystery": "curious", "suspense": "curious", "sad": "sad", "emotional": "sad",
             "serious": "sad", "tragic": "sad", "engaging": "engaging", "hook": "engaging", "energetic": "engaging",
             "reveal": "engaging", "normal": "normal", "calm": "normal", "fact": "normal", "explainer": "normal"}
    return alias.get(m, m if m in MOODS else "")


def line_moods(texts, locked=None, smooth=True):
    """texts = har line ka text. locked = {line_index: mood} (Visual Planner se – kabhi nahi badlega)."""
    locked = {int(k): norm(v) for k, v in (locked or {}).items() if norm(v)}
    out = [locked.get(i) or detect_line(t) for i, t in enumerate(texts)]
    if texts and 0 not in locked and out[0] == "normal":
        out[0] = "engaging"                       # hook line hamesha thodi energy ke saath
    if smooth and len(out) >= 3:
        for i in range(1, len(out) - 1):          # beech ki akeli line (A B A) -> A  (BGM har 3 sec na badle)
            if i in locked:
                continue
            if out[i - 1] == out[i + 1] and out[i] != out[i - 1] and out[i] != "sad":
                out[i] = out[i - 1]
    return out


def segments(sents, moods, total, min_len=6.0):
    """[(t0, t1, mood)] – chhote tukde (min_len se kam) pados wale me mila diye jaate hain."""
    if not sents or not moods:
        return [(0.0, float(total), "normal")]
    segs = []
    for i, s in enumerate(sents):
        a = 0.0 if i == 0 else float(s.get("start", 0.0))
        b = float(sents[i + 1]["start"]) if i + 1 < len(sents) else float(total)
        m = moods[i] if i < len(moods) else "normal"
        if segs and segs[-1][2] == m:
            segs[-1][1] = b
        else:
            segs.append([a, b, m])
    changed = True
    while changed and len(segs) > 1:
        changed = False
        for k, (a, b, m) in enumerate(segs):
            need = min_len * (0.5 if k == 0 else (0.6 if m == "sad" else 1.0))   # hook ka mood 3s+ ho to rahe
            if b - a >= need:
                continue
            j = k - 1 if k > 0 else k + 1         # chhota tukda pichhle (ya agle) me mila do
            if j < 0 or j >= len(segs):
                continue
            if j < k:
                segs[j][1] = b
            else:
                segs[j][0] = a
            segs.pop(k)
            changed = True
            break
        merged = []
        for sg in segs:                            # merge ke baad same mood paas-paas -> ek
            if merged and merged[-1][2] == sg[2]:
                merged[-1][1] = sg[1]
            else:
                merged.append(sg)
        segs = merged
    return [(float(a), float(b), m) for a, b, m in segs]


def track_for(mood, tool_dir, assets_dir, rng=None):
    """music/<mood>/ (aapki copyright-free files) pehle, phir assets/music/<mood>.wav (built-in)."""
    rng = rng or random
    exts = (".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac")
    user = Path(tool_dir) / "music" / mood
    if user.exists():
        fs = sorted(p for p in user.iterdir() if p.suffix.lower() in exts and p.stat().st_size > 20000)
        if fs:
            return rng.choice(fs)
    for ext in (".mp3", ".wav"):                   # v8.3: built-in music ab MP3 (repo halka)
        p = Path(assets_dir) / "music" / f"{mood}{ext}"
        if p.exists():
            return p
    return None


def build_bed(sents, moods, total, sr, load_fn, loop_fn, tool_dir, assets_dir, xfade_s=1.3, min_len=6.0, log=None):
    """Mood ke hisaab se BGM (numpy array, length = total*sr). Har tukde pe us mood ka track, 1.3s crossfade."""
    import numpy as np
    n = int((total + 0.5) * sr)
    segs = segments(sents, moods, total, min_len=min_len)
    cache, offs = {}, {}
    bed = np.zeros(n, dtype=np.float32)
    xf = int(max(0.6, min(1.5, xfade_s)) * sr)
    used = []
    for k, (a, b, m) in enumerate(segs):
        p = track_for(m, tool_dir, assets_dir)
        if p is None:
            p = track_for("normal", tool_dir, assets_dir)
        if p is None:
            continue
        if str(p) not in cache:
            try:
                x = load_fn(p)
                cache[str(p)] = x / (np.sqrt(np.mean(x ** 2)) + 1e-9) * 0.18 if len(x) else None
            except Exception:
                cache[str(p)] = None
        x = cache[str(p)]
        if x is None:
            continue
        i0 = max(0, int(a * sr) - (xf // 2 if k else 0))
        i1 = min(n, int(b * sr) + (xf // 2 if k + 1 < len(segs) else 0))
        if i1 <= i0:
            continue
        L = i1 - i0
        off = offs.get(str(p), 0)                  # same track dobara aaye to aage se chale (shuru se repeat nahi)
        src = loop_fn(np.concatenate([x[off:], x[:off]]) if off else x, L)
        offs[str(p)] = (off + L) % max(1, len(x))
        env = np.ones(L, dtype=np.float32) * BED_GAIN.get(m, 1.0)
        f_in = min(xf, L // 2) if k else 0
        f_out = min(xf, L // 2) if k + 1 < len(segs) else 0
        if f_in > 1:                               # equal-power crossfade (beech me awaaz na gire)
            env[:f_in] *= np.sin(np.linspace(0, np.pi / 2, f_in)).astype(np.float32)
        if f_out > 1:
            env[-f_out:] *= np.cos(np.linspace(0, np.pi / 2, f_out)).astype(np.float32)
        bed[i0:i1] += src[:L] * env
        used.append(f"{a:.0f}-{b:.0f}s {m} ({Path(p).name})")
    if log:
        log("   🎵 mood BGM: " + " | ".join(used[:10]) + (" ..." if len(used) > 10 else ""), show=False)
    return bed, segs


def mood_at(t, sents, moods):
    """Time t pe kis line ka mood chal raha hai."""
    if not sents or not moods:
        return "normal"
    k = 0
    for i, s in enumerate(sents):
        if float(s.get("start", 0.0)) <= t + 0.05:
            k = i
        else:
            break
    return moods[k] if k < len(moods) else "normal"


def sfx_gain(mood, cat):
    """SFX filter: 0 = block. Category ke naam me se base (cine_boom -> boom) bhi samjhta hai."""
    c = str(cat or "").lower()
    rules = SFX_RULES.get(mood or "normal", SFX_RULES["normal"])
    for key, g in rules.items():
        if key == c or c.startswith(key):
            return g
    if c in ("impact",) and "boom" in rules:
        return rules["boom"]
    return 0.0


def summary(moods):
    from collections import Counter
    c = Counter(moods)
    return ", ".join(f"{m} {c[m]}" for m in MOODS if c.get(m))
