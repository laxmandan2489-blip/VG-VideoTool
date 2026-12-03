"""v6.37 NON-TEMPLATE COMPOSABLE PRO DOCUMENTARY ENGINE (Pure Code — Zero AI / Zero Paid API).

Combines Nitish Rajput's multi-layer visual storytelling with Johnny Harris / Vox tactile realism:
  - Line-Intent Director + Anti-Clutter Breathing Room (never spams every line; never repeats templates)
  - Multi-Layer Real-Photo Composition:
      * lens_focus_pull   : 0.25s blur -> sharp lens lock on real photo entries
      * timeline_bar      : Bottom horizontal timeline scrubber + glowing dot + red date pill
      * torn_proof        : Jagged torn-paper parchment cutout + animated yellow marker sweep + red circle
      * person_spotlight  : Warm radial spotlight + crisp Name/Role plate over real person photo
      * compare_split     : Dimmed real photo + Green vs Red Before/After stat split + red circle
      * evidence_board    : Dark wood/charcoal desk + polaroid real photo cards + animated dashed arrow
      * stat_stamp        : Crisp tilted documentary stamp (2-WEEK, 47 TONNES, 30 SEC)
      * clock_hud         : Retro corner digital timestamp HUD (06:30 AM)
      * shock_accent      : Red edge tension vignette + BGM silence drop + sub-hit sync
  - 100% Hindi Devanagari (Mukta-ExtraBold) + Latin/Digits (Poppins-ExtraBold) safe, auto-fit width.
  - Controlled by style.txt switch: pro_story_composer = haan (default).
"""
import math
import random
import re
from pathlib import Path

from common import ASSETS, log, run, yes

# --------------------------------------------------------------------------- Regex extractors (Hindi + English)
_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")

_MONTH_HI = (
    r"जनवरी|फरवरी|मार्च|अप्रैल|मई|जून|जुलाई|अगस्त|सितंबर|सितम्बर|अक्टूबर|अक्तूबर|नवंबर|नवम्बर|दिसंबर|दिसम्बर|"
    r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"
)
_DATE_FULL_RE = re.compile(
    rf"(?:\b\d{{1,2}}\s+(?:{_MONTH_HI})(?:\s+(?:18|19|20)\d{{2}})?|(?:{_MONTH_HI})\s+(?:18|19|20)\d{{2}})",
    re.I,
)
_YEAR_RE = re.compile(r"\b(1[6-9]\d{2}|20[0-2]\d)\b")
_TIME_RE = re.compile(
    r"(?:\b\d{1,2}:\d{2}\s*(?:am|pm|बजे)?|\b\d{1,2}\s*(?:am|pm)\b|(?:सुबह|रात|शाम)\s*\d{1,2}\s*बजे|\b\d{1,2}\s*मिनट\b)",
    re.I,
)
_PROOF_RE = re.compile(
    r"(रिपोर्ट|रिसर्च|स्टडी|अखबार|सबूत|कोर्ट|सुप्रीम कोर्ट|हाईकोर्ट|हाई कोर्ट|डेटा|सर्वे|फाइल|दस्तावेज़|खुलासा|आरोप|"
    r"इंडियन एक्सप्रेस|रॉयटर्स|टाइम्स ऑफ इंडिया|बीबीसी|report|study|proof|court|reuters|express|times|tribune|source|record|archive|alleged)",
    re.I,
)
_SHOCK_RE = re.compile(
    r"(लेकिन|मगर|अचानक|चौंक|सीक्रेट|गोपनीय|साजिश|खतरनाक|खतरा|हमला|झड़प|गिरफ्तार|किडनैप|टायर फट|बैन|घोटाला|धोखा|"
    r"मौत|तबाह|विनाश|असली सच|ट्विस्ट|twist|secret|shocking|banned|arrest|danger|crash|scam|leaked|deadly)",
    re.I,
)
_OPTION_RE = re.compile(
    r"(पहला\s*(?:रास्ता|ऑप्शन|विकल्प|लेयर|स्टेप|कदम|तरीका)|दूसरा\s*(?:रास्ता|ऑप्शन|विकल्प|लेयर|स्टेप|कदम|तरीका)|"
    r"तीसरा\s*(?:रास्ता|ऑप्शन|विकल्प|लेयर|स्टेप|कदम|तरीका)|ऑप्शन\s*(?:नंबर\s*)?[123]|option\s*(?:no\.?\s*)?[123]|"
    r"लेयर\s*[123]|layer\s*[123]|स्टेप\s*[123]|step\s*[123]|पहली\s*लेयर|दूसरी\s*लेयर|तीसरी\s*लेयर)",
    re.I,
)
_PERSON_ROLE_RE = re.compile(
    r"(प्रधानमंत्री|राष्ट्रपति|मुख्यमंत्री|वित्त मंत्री|गृह मंत्री|रक्षा मंत्री|कमिश्नर|पुलिस कमिश्नर|डीसीपी|आईएएस|आईपीएस|"
    r"साइंटिस्ट|वैज्ञानिक|एक्टिविस्ट|फाउंडर|सीईओ|डॉ\.?\s*[\w\u0900-\u097F]+|मंत्री\s+[\w\u0900-\u097F]+|"
    r"prime minister|president|minister|commissioner|dcp|founder|ceo|activist|scientist|director)",
    re.I,
)
_STAT_RE = re.compile(
    r"(?:₹|\$|rs\.?\s*)?\b\d+(?:[.,]\d+)?\s*(?:%|करोड़|लाख|हजार|हज़ार|मिलियन|बिलियन|टन|किलोमीटर|किमी|km|ft|फुट|"
    r"साल|दिन|वीक|हफ्ते|महीने|घंटे|मिनट|सेकंड|sec|min|days?|weeks?|years?|tonnes?|crore|lakh|million|billion|mEq/L)\b",
    re.I,
)
_SOURCE_MAP = [
    (r"indian\s*express|इंडियन\s*एक्सप्रेस", "INDIAN EXPRESS"),
    (r"reuters|रॉयटर्स", "REUTERS"),
    (r"times\s*of\s*india|टाइम्स\s*ऑफ\s*इंडिया", "TIMES OF INDIA"),
    (r"tribune|ट्रिब्यून", "THE TRIBUNE"),
    (r"bbc|बीबीसी", "BBC NEWS"),
    (r"rbi|रिज़र्व\s*बैंक|रिजर्व\s*बैंक", "RBI ARCHIVES"),
    (r"isro|इसरो", "ISRO REPORT"),
    (r"supreme\s*court|सुप्रीम\s*कोर्ट", "SUPREME COURT RECORD"),
    (r"high\s*court|हाई\s*कोर्ट|हाईकोर्ट", "HIGH COURT ORDER"),
    (r"nasa|नासा", "NASA ARCHIVES"),
]


def has_devanagari(text):
    return bool(_DEVANAGARI_RE.search(str(text or "")))


def _load_font(text, size, bold=True):
    from PIL import ImageFont
    if has_devanagari(text):
        cand = [ASSETS / "fonts" / "Mukta-ExtraBold.ttf", ASSETS / "fonts" / "VTBaloo.ttf"]
    else:
        cand = [
            ASSETS / "fonts" / ("Poppins-ExtraBold.ttf" if bold else "Poppins-SemiBold.ttf"),
            ASSETS / "fonts" / "Mukta-ExtraBold.ttf",
        ]
    for p in cand:
        if p.exists():
            try:
                return ImageFont.truetype(str(p), max(12, int(size)))
            except Exception:
                pass
    return ImageFont.load_default()


def _fit_text(draw, text, max_w, base_size, min_size=14, bold=True):
    """Shrink font smoothly or cleanly ellipsize so text NEVER overflows its box."""
    t = str(text or "").strip()
    if not t:
        return "", _load_font("A", base_size, bold=bold)
    sz = int(base_size)
    while sz >= min_size:
        f = _load_font(t, sz, bold=bold)
        if draw.textlength(t, font=f) <= max_w:
            return t, f
        sz -= 2
    f = _load_font(t, min_size, bold=bold)
    while len(t) > 4 and draw.textlength(t + "…", font=f) > max_w:
        t = t[:-1].rstrip()
    return (t + "…") if t else "", f


def _wrap_lines(draw, text, font, max_w, max_lines=3):
    words = str(text or "").strip().split()
    if not words:
        return []
    out, cur = [], ""
    for w in words:
        cand = f"{cur} {w}".strip() if cur else w
        if draw.textlength(cand, font=font) <= max_w:
            cur = cand
        else:
            if cur:
                out.append(cur)
            cur = w
            if len(out) >= max_lines - 1:
                break
    if cur and len(out) < max_lines:
        # Trim last line if still slightly over
        while len(cur) > 4 and draw.textlength(cur, font=font) > max_w:
            cur = cur[:-1].rstrip()
        out.append(cur)
    return out[:max_lines]


def _detect_source_label(text, title=""):
    for pat, lbl in _SOURCE_MAP:
        if re.search(pat, text, re.I):
            return f"SOURCE: {lbl}"
    if re.search(r"कोर्ट|court", text, re.I):
        return "SOURCE: COURT RECORD"
    if re.search(r"रिसर्च|स्टडी|study|research", text, re.I):
        return "SOURCE: RESEARCH REPORT"
    if re.search(r"इतिहास|history|archive|19\d\d", text, re.I):
        return "SOURCE: ARCHIVE RECORD"
    return "SOURCE: FACT BRIEF"


def _is_composable_real_item(item):
    """Only compose OVER real photo/video footage — never over standalone kinetic/map/blender cards."""
    if not isinstance(item, dict):
        return False
    src = str(item.get("src") or "").lower()
    if any(k in src for k in ("kinetic", "doc", "remotion", "blender", "map", "route", "card", "ai_scene")):
        return False
    path = str(item.get("path") or "")
    if not path or not Path(path).exists():
        return False
    return item.get("kind") in ("image", "video")


# --------------------------------------------------------------------------- A) LINE-INTENT STORY COMPOSER
def plan_story_composition(sents, found, style, long_mode=False, title=""):
    """Analyze the whole script and assign non-template, subject-aware compositions per line.

    Mutates qualifying found[i][0][0] dicts by attaching `pro_comp` (leaving all other fields intact).
    Returns a list of audio cues: [(t_start_sec, cue_kind, meta_dict), ...].
    """
    audio_cues = []
    if not yes((style or {}).get("pro_story_composer", "haan")):
        return audio_cues
    if not sents or not found:
        return audio_cues

    vb_plan = {}
    try:
        import visual_brain as _vb
        vb_plan = dict(getattr(_vb, "PLAN", {}) or {})
    except Exception:
        vb_plan = {}

    n_lines = min(len(sents), len(found))
    composed_streak = 0
    last_side = "left"
    last_mode = ""
    prev_option_img = None
    prev_option_lbl = ""
    option_count = 0
    total_composed = 0
    # Respect breathing room: max ~58% lines have graphic overlays; rest stay clean breathing shots!
    max_composed = max(3, int(n_lines * (0.58 if long_mode else 0.55)))

    for i in range(n_lines):
        items = (found[i][0] if isinstance(found[i], (list, tuple)) and found[i] else []) or []
        if not items or not _is_composable_real_item(items[0]):
            composed_streak = 0
            continue

        it0 = items[0]
        txt = str(sents[i].get("script") or sents[i].get("text") or "").strip()
        t_start = float(sents[i].get("start", 0.0))
        is_image = (it0.get("kind") == "image")
        vb = vb_plan.get(i) or {}

        # Always keep the final closing line CLEAN & cinematic (Anti-Clutter rule)
        if i == n_lines - 1:
            if is_image:
                it0["pro_comp"] = {"mode": "clean_breath", "focus_pull": True}
            continue

        # Enforce Breathing Room after 2 consecutive composed lines (3 allowed only for connected options)
        opt_m = _OPTION_RE.search(txt)
        if composed_streak >= 2 and not opt_m:
            if is_image:
                it0["pro_comp"] = {"mode": "clean_breath", "focus_pull": True}
            composed_streak = 0
            last_mode = "clean_breath"
            continue

        if total_composed >= max_composed:
            if is_image:
                it0["pro_comp"] = {"mode": "clean_breath", "focus_pull": True}
            continue

        # Extract concrete facts from THIS exact line
        date_m = _DATE_FULL_RE.search(txt)
        year_m = _YEAR_RE.search(txt)
        time_m = _TIME_RE.search(txt)
        proof_m = _PROOF_RE.search(txt)
        shock_m = _SHOCK_RE.search(txt)
        person_m = _PERSON_ROLE_RE.search(txt)
        stats = [m.group(0).strip() for m in _STAT_RE.finditer(txt)]
        # Deduplicate stats preserving order
        stats = list(dict.fromkeys(stats))

        date_str = (date_m.group(0).strip() if date_m else (year_m.group(1) if year_m else ""))
        time_str = time_m.group(0).strip() if time_m else ""
        person_name = str(vb.get("person") or vb.get("org") or "").strip()
        place_name = str(vb.get("place") or "").strip()

        # Dynamic side alternation (no repetitive template feel)
        side = "right" if last_side == "left" else "left"
        tilt = round(((i * 17) % 5 - 2) * 0.9, 1)  # -1.8 to +1.8 deg

        comp = None

        # 1) CONNECTED EVIDENCE BOARD (Option 1 -> Option 2 -> Option 3 / Layer 1 -> 2 -> 3)
        if opt_m and is_image:
            lbl_raw = opt_m.group(0).strip().upper()
            # v6.40 FIX: Never repeat identical option label (e.g. "दूसरा रास्ता -> दूसरा रास्ता" on recap line!)
            if prev_option_lbl and lbl_raw[:22] == prev_option_lbl:
                opt_m = None
        if opt_m and is_image:
            option_count += 1
            lbl_raw = opt_m.group(0).strip().upper()
            short_sub = txt[:48].rsplit(" ", 1)[0] if len(txt) > 48 else txt
            comp = {
                "mode": "evidence_board",
                "card_label": lbl_raw[:22],
                "sub_label": short_sub[:44],
                "prev_path": prev_option_img if (option_count >= 2 and prev_option_img) else "",
                "prev_label": prev_option_lbl if (option_count >= 2 and prev_option_lbl) else "",
                "img_path": str(it0.get("path") or ""),
                "tilt": tilt,
                "side": side,
            }
            prev_option_img = str(it0.get("path") or "")
            prev_option_lbl = lbl_raw[:22]
            audio_cues.append((t_start, "evidence_board", {"line": i}))

        # 2) BEFORE / AFTER STAT COMPARISON SPLIT (2 distinct numbers/stats in one line!)
        elif len(stats) >= 2 and last_mode != "compare_split":
            hdr = place_name or person_name or (title[:24] if title else "DATA REPORT")
            comp = {
                "mode": "compare_split",
                "header": str(hdr).strip()[:28].upper(),
                "left_val": stats[0][:18],
                "right_val": stats[1][:18],
                "left_lbl": date_str[:16] if date_str else "BEFORE",
                "right_lbl": "NOW / RESULT",
                "shock_right": bool(shock_m),
                "focus_pull": is_image,
            }
            audio_cues.append((t_start, "compare_split", {"line": i}))

        # 3) TORN-PAPER PROOF CUTOUT + YELLOW MARKER SWEEP + RED CIRCLE (+ optional timeline!)
        elif proof_m and last_mode != "torn_proof":
            hl_phrase = stats[0] if stats else (date_str or proof_m.group(0).strip())
            comp = {
                "mode": "torn_proof",
                "source": _detect_source_label(txt, title),
                "headline": txt[:96].rsplit(" ", 1)[0] if len(txt) > 96 else txt,
                "highlight": hl_phrase[:28],
                "date_str": date_str[:18],
                "stamp": stats[0][:16] if (stats and stats[0] != hl_phrase) else "",
                "side": side,
                "tilt": tilt,
                "focus_pull": is_image,
            }
            audio_cues.append((t_start, "torn_proof", {"line": i}))

        # 4) SHOCK / TWIST ACCENT (Red vignette + digital clock / stamp + BGM Silence Drop!)
        elif shock_m and i > 0 and last_mode != "shock_accent":
            comp = {
                "mode": "shock_accent",
                "clock": time_str[:16],
                "stamp": (stats[0][:16] if stats else (date_str[:16] if date_str else "")),
                "side": side,
                "focus_pull": is_image,
            }
            audio_cues.append((t_start, "shock_accent", {"line": i}))

        # 5) BOTTOM TIMELINE SCRUBBER + OPTIONAL STAMP (Date / Year line!)
        elif date_str and last_mode != "timeline_bar":
            comp = {
                "mode": "timeline_bar",
                "date_str": date_str[:20].upper(),
                "year_num": int(year_m.group(1)) if year_m else 2026,
                "stamp": stats[0][:16] if stats else "",
                "clock": time_str[:16],
                "side": side,
                "focus_pull": is_image,
            }
            audio_cues.append((t_start, "timeline_bar", {"line": i}))

        # 6) PERSON SPOTLIGHT + NAME/ROLE PLATE
        elif (person_m or person_name) and is_image and last_mode != "person_spotlight":
            pname = person_name or (person_m.group(0).strip() if person_m else "")
            role = (person_m.group(0).strip() if (person_m and person_name and person_m.group(0).lower() not in person_name.lower()) else place_name)
            if len(pname) >= 3:
                comp = {
                    "mode": "person_spotlight",
                    "name": pname[:28],
                    "role": str(role or "")[:30],
                    "side": side,
                    "focus_pull": True,
                }
                audio_cues.append((t_start, "person_spotlight", {"line": i}))

        # 7) CLEAN BREATHING SHOT (with subtle Lens Focus-Pull on real photos, ZERO clutter!)
        if comp is None:
            if is_image:
                it0["pro_comp"] = {"mode": "clean_breath", "focus_pull": True}
            composed_streak = 0
            last_mode = "clean_breath"
            continue

        it0["pro_comp"] = comp
        composed_streak += 1
        total_composed += 1
        last_side = side
        last_mode = comp["mode"]

    if total_composed:
        log(f"   🎬 Pro Story Composer: {total_composed}/{n_lines} lines multi-layer composed (baaki clean breathing shots)", show=True)
    return audio_cues


# --------------------------------------------------------------------------- B) TACTILE OVERLAY DRAWING (PIL)
def _draw_torn_paper(W, H, comp):
    """Draw a realistic jagged torn-edge parchment newspaper cutout with subtle grain & red circle."""
    from PIL import Image, ImageDraw
    import numpy as np

    vertical = H > W
    pw = int(W * (0.76 if vertical else 0.38))
    ph = int(H * (0.24 if vertical else 0.42))
    paper = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(paper, "RGBA")

    # Procedurally jagged torn-paper polygon
    rng = random.Random(abs(hash(comp.get("headline", ""))) % 10000)
    pad = 12
    pts = []
    # Top torn edge
    for x in range(pad, pw - pad, 14):
        pts.append((x, pad + rng.randint(-4, 5)))
    # Right torn edge
    for y in range(pad, ph - pad, 14):
        pts.append((pw - pad + rng.randint(-5, 4), y))
    # Bottom torn edge
    for x in range(pw - pad, pad, -14):
        pts.append((x, ph - pad + rng.randint(-5, 5)))
    # Left torn edge
    for y in range(ph - pad, pad, -14):
        pts.append((pad + rng.randint(-4, 5), y))

    # Drop shadow
    sh_pts = [(x + 6, y + 8) for x, y in pts]
    d.polygon(sh_pts, fill=(0, 0, 0, 125))
    # Warm aged parchment fill
    d.polygon(pts, fill=(242, 232, 206, 246), outline=(175, 155, 118, 220))

    # Subtle paper fiber grain via numpy
    arr = np.array(paper, dtype=np.int16)
    mask = arr[:, :, 3] > 200
    noise = np.random.default_rng(42).integers(-9, 10, size=(ph, pw, 1))
    arr[:, :, :3] = np.clip(arr[:, :, :3] + noise * mask[:, :, None], 0, 255)
    paper = Image.fromarray(arr.astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(paper, "RGBA")

    # Top red accent bar + Source header
    src_txt = str(comp.get("source") or "SOURCE: FACT BRIEF")
    f_src = _load_font(src_txt, int(pw * 0.052), bold=True)
    d.rectangle((pad + 14, pad + 16, pw - pad - 14, pad + 20), fill=(185, 32, 32, 235))
    src_fit, f_src = _fit_text(d, src_txt, pw - 2 * pad - 32, int(pw * 0.050), min_size=14, bold=True)
    d.text((pad + 16, pad + 26), src_fit, font=f_src, fill=(140, 24, 24, 255))

    # Headline / fact text
    head_txt = str(comp.get("headline") or "").strip()
    f_hd = _load_font(head_txt, int(pw * 0.058), bold=True)
    lines = _wrap_lines(d, head_txt, f_hd, pw - 2 * pad - 36, max_lines=4)
    y_cur = pad + 26 + int(pw * 0.075)
    lh = int(pw * 0.078)

    # Create separate highlighter overlay PNG for progressive wipe-in!
    hl_img = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl_img, "RGBA")
    hl_word = str(comp.get("highlight") or "").strip().lower()
    circled = False

    for idx_l, ln in enumerate(lines):
        # Highlight key line (first matching line or line 1)
        if (hl_word and hl_word in ln.lower()) or (not circled and idx_l == min(1, len(lines) - 1)):
            tw = int(d.textlength(ln, font=f_hd))
            hx0 = pad + 12
            hx1 = min(pw - pad - 12, hx0 + tw + 12)
            # Warm translucent yellow marker sweep
            hd.rounded_rectangle((hx0, y_cur + 2, hx1, y_cur + lh - 4), radius=6, fill=(255, 224, 30, 145))
            # Hand-drawn red ellipse around key section
            hd.ellipse((hx0 - 4, y_cur - 3, min(pw - pad - 8, hx0 + min(tw + 14, int(pw * 0.52))), y_cur + lh + 2),
                       outline=(215, 28, 28, 225), width=3)
            circled = True
        d.text((pad + 16, y_cur), ln, font=f_hd, fill=(26, 24, 22, 255))
        y_cur += lh

    # Slight organic tilt
    tilt = float(comp.get("tilt") or 1.4)
    paper = paper.rotate(tilt, expand=True, resample=Image.BICUBIC)
    hl_img = hl_img.rotate(tilt, expand=True, resample=Image.BICUBIC)

    # Place on full-frame RGBA canvases
    base_ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    mark_ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    side = comp.get("side", "right")
    if vertical:
        px = (W - paper.width) // 2
        py = int(H * 0.12)
    else:
        px = int(W * 0.04) if side == "left" else max(int(W * 0.04), W - paper.width - int(W * 0.045))
        py = int(H * 0.10)
    base_ov.alpha_composite(paper, (px, py))
    mark_ov.alpha_composite(hl_img, (px, py))
    return base_ov, mark_ov


def _draw_timeline_bar(ov, W, H, comp):
    """Draw Nitish Rajput style bottom horizontal timeline scrubber + red date pill."""
    from PIL import ImageDraw

    d = ImageDraw.Draw(ov, "RGBA")
    vertical = H > W
    bar_h = int(H * (0.085 if vertical else 0.115))
    y0 = H - bar_h - int(H * (0.14 if vertical else 0.04))
    y_mid = y0 + int(bar_h * 0.62)

    # Dark translucent strip
    d.rectangle((0, y0, W, y0 + bar_h), fill=(10, 12, 16, 175))
    # Horizontal white line
    margin = int(W * 0.07)
    d.line((margin, y_mid, W - margin, y_mid), fill=(220, 220, 220, 190), width=3)

    # Year ticks
    yr = int(comp.get("year_num") or 2026)
    ticks = [yr - 2, yr - 1, yr, yr + 1, yr + 2]
    f_tk = _load_font("2026", int(W * (0.024 if vertical else 0.013)), bold=False)
    cx = W // 2
    for idx_t, tv in enumerate(ticks):
        tx = int(margin + (W - 2 * margin) * (idx_t / (len(ticks) - 1)))
        d.line((tx, y_mid - 10, tx, y_mid + 10), fill=(210, 210, 210, 200), width=2)
        tl = str(tv)
        tw = int(d.textlength(tl, font=f_tk))
        d.text((tx - tw // 2, y_mid - 32), tl, font=f_tk, fill=(210, 210, 210, 215))
        if idx_t == 2:
            cx = tx

    # Glowing white dot at center
    d.ellipse((cx - 14, y_mid - 14, cx + 14, y_mid + 14), fill=(255, 255, 255, 75))
    d.ellipse((cx - 8, y_mid - 8, cx + 8, y_mid + 8), fill=(255, 255, 255, 255))

    # Red date pill above center dot
    date_txt = str(comp.get("date_str") or str(yr)).strip()
    dt_fit, f_dt = _fit_text(d, date_txt, int(W * 0.48), int(W * (0.040 if vertical else 0.022)), min_size=16, bold=True)
    tw = int(d.textlength(dt_fit, font=f_dt))
    pw = tw + 36
    ph = int(W * (0.062 if vertical else 0.036))
    px0 = cx - pw // 2
    py0 = y0 - ph // 2
    d.rounded_rectangle((px0, py0, px0 + pw, py0 + ph), radius=8, fill=(196, 26, 26, 245), outline=(255, 255, 255, 220), width=2)
    d.text((px0 + 18, py0 + int(ph * 0.16)), dt_fit, font=f_dt, fill=(255, 255, 255, 255))


def _draw_stamp_or_clock(ov, W, H, stamp="", clock="", side="left"):
    from PIL import Image, ImageDraw

    vertical = H > W
    if stamp:
        st = str(stamp).strip().upper()
        bw = int(W * (0.34 if vertical else 0.18))
        bh = int(W * (0.11 if vertical else 0.062))
        st_im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st_im, "RGBA")
        sd.rounded_rectangle((4, 4, bw - 4, bh - 4), radius=12, fill=(180, 22, 22, 210), outline=(255, 220, 120, 240), width=3)
        st_fit, f_st = _fit_text(sd, st, bw - 24, int(bh * 0.46), min_size=14, bold=True)
        tw = int(sd.textlength(st_fit, font=f_st))
        sd.text(((bw - tw) // 2, int(bh * 0.22)), st_fit, font=f_st, fill=(255, 248, 232, 255))
        st_im = st_im.rotate(-7 if side == "left" else 7, expand=True, resample=Image.BICUBIC)
        px = int(W * 0.05) if side == "left" else W - st_im.width - int(W * 0.05)
        py = int(H * (0.07 if vertical else 0.06))
        ov.alpha_composite(st_im, (px, py))

    if clock:
        d = ImageDraw.Draw(ov, "RGBA")
        cl = str(clock).strip().upper()
        cl_fit, f_cl = _fit_text(d, cl, int(W * 0.35), int(W * (0.036 if vertical else 0.020)), min_size=14, bold=True)
        tw = int(d.textlength(cl_fit, font=f_cl))
        cw = tw + 28
        ch = int(W * (0.060 if vertical else 0.034))
        cx0 = int(W * 0.045)
        cy0 = H - ch - int(H * (0.24 if vertical else 0.10))
        d.rounded_rectangle((cx0, cy0, cx0 + cw, cy0 + ch), radius=6, fill=(12, 14, 18, 215), outline=(255, 90, 90, 220), width=2)
        d.text((cx0 + 14, cy0 + int(ch * 0.16)), cl_fit, font=f_cl, fill=(245, 245, 245, 255))


def _draw_person_spotlight(W, H, comp):
    from PIL import Image, ImageDraw

    vertical = H > W
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov, "RGBA")

    # Subtle edge darkening bands so subject in center pops
    for k in range(1, 14):
        a = int(8 * k)
        m = int(W * 0.012 * (14 - k))
        d.rectangle((0, 0, W, m), fill=(0, 0, 0, a // 3))
        d.rectangle((0, H - m, W, H), fill=(0, 0, 0, a // 2))

    # Crisp Nitish/Vox Name + Role Plate
    name_t = str(comp.get("name") or "").strip()
    role_t = str(comp.get("role") or "").strip()
    max_tw = int(W * (0.76 if vertical else 0.42))
    n_fit, f_n = _fit_text(d, name_t, max_tw - 40, int(W * (0.046 if vertical else 0.026)), min_size=16, bold=True)
    r_fit, f_r = _fit_text(d, role_t, max_tw - 40, int(W * (0.030 if vertical else 0.017)), min_size=13, bold=False) if role_t else ("", None)
    w1 = int(d.textlength(n_fit, font=f_n))
    w2 = int(d.textlength(r_fit, font=f_r)) if r_fit else 0
    bw = min(max_tw, max(w1, w2) + 52)
    bh = int(W * (0.105 if vertical else 0.062)) if r_fit else int(W * (0.070 if vertical else 0.042))
    bx = int(W * 0.05) if comp.get("side") == "left" else W - bw - int(W * 0.05)
    by = H - bh - int(H * (0.18 if vertical else 0.08))

    d.rounded_rectangle((bx, by, bx + bw, by + bh), radius=10, fill=(14, 16, 22, 224), outline=(255, 200, 35, 195), width=2)
    d.rounded_rectangle((bx, by, bx + 10, by + bh), radius=5, fill=(255, 198, 25, 255))
    d.text((bx + 24, by + int(bh * 0.14)), n_fit, font=f_n, fill=(255, 255, 255, 255))
    if r_fit:
        d.text((bx + 24, by + int(bh * 0.56)), r_fit, font=f_r, fill=(255, 214, 70, 240))
    return ov


def _draw_compare_split(W, H, comp):
    """Dimmed real photo + Yellow Header + Left vs Right Green/Red pill split + Red Circle."""
    from PIL import Image, ImageDraw

    vertical = H > W
    ov = Image.new("RGBA", (W, H), (8, 10, 14, 128))
    d = ImageDraw.Draw(ov, "RGBA")

    # Top yellow header banner (POTASSIUM REPORT style)
    hdr = str(comp.get("header") or "DATA COMPARISON").strip()
    h_fit, f_h = _fit_text(d, hdr, int(W * 0.78), int(W * (0.046 if vertical else 0.026)), min_size=16, bold=True)
    hw = int(d.textlength(h_fit, font=f_h)) + 44
    hh = int(W * (0.072 if vertical else 0.042))
    hx0 = (W - hw) // 2
    hy0 = int(H * (0.18 if vertical else 0.14))
    d.rounded_rectangle((hx0, hy0, hx0 + hw, hy0 + hh), radius=8, fill=(255, 208, 24, 248))
    d.text((hx0 + 22, hy0 + int(hh * 0.16)), h_fit, font=f_h, fill=(18, 18, 20, 255))

    # Vertical dashed divider in center
    cy0 = hy0 + hh + int(H * 0.05)
    cy1 = int(H * (0.68 if vertical else 0.78))
    for y in range(cy0, cy1, 22):
        d.line((W // 2, y, W // 2, min(cy1, y + 12)), fill=(255, 255, 255, 170), width=3)

    # Left & Right cards
    lv = str(comp.get("left_val") or "")
    rv = str(comp.get("right_val") or "")
    ll = str(comp.get("left_lbl") or "BEFORE")
    rl = str(comp.get("right_lbl") or "AFTER")
    shock_r = bool(comp.get("shock_right"))

    box_w = int(W * (0.40 if vertical else 0.32))
    box_h = int(H * (0.12 if vertical else 0.22))
    ym = (cy0 + cy1) // 2 - box_h // 2

    sides_data = [
        (W // 2 - box_w - int(W * 0.04), ll, lv, (34, 165, 86, 232) if shock_r else (46, 52, 66, 232), False),
        (W // 2 + int(W * 0.04), rl, rv, (205, 36, 36, 236) if shock_r else (34, 165, 86, 232), shock_r),
    ]
    for bx, lbl, val, col, draw_red_ring in sides_data:
        lf, f_l = _fit_text(d, lbl, box_w - 20, int(W * (0.032 if vertical else 0.018)), min_size=13, bold=True)
        ltw = int(d.textlength(lf, font=f_l))
        d.text((bx + (box_w - ltw) // 2, ym - int(W * (0.052 if vertical else 0.030))), lf, font=f_l, fill=(242, 242, 242, 245))
        d.rounded_rectangle((bx, ym, bx + box_w, ym + box_h), radius=14, fill=col, outline=(255, 255, 255, 200), width=2)
        vf, f_v = _fit_text(d, val, box_w - 24, int(W * (0.056 if vertical else 0.034)), min_size=16, bold=True)
        vtw = int(d.textlength(vf, font=f_v))
        d.text((bx + (box_w - vtw) // 2, ym + int(box_h * 0.28)), vf, font=f_v, fill=(255, 255, 255, 255))
        if draw_red_ring:
            d.ellipse((bx - 12, ym - 12, bx + box_w + 12, ym + box_h + 12), outline=(255, 50, 50, 240), width=5)

    return ov


def _draw_evidence_board(W, H, comp):
    """Dark charcoal/wood evidence desk + Polaroid real photo card(s) + animated dashed yellow arrow."""
    from PIL import Image, ImageDraw, ImageOps
    import numpy as np

    vertical = H > W
    # Dark textured desk background (semi-transparent over real shot or rich dark board)
    rng = np.random.default_rng(77)
    base_arr = np.full((H, W, 4), (16, 18, 22, 236), dtype=np.uint8)
    grain = rng.integers(-6, 7, size=(H, W, 1))
    base_arr[:, :, :3] = np.clip(base_arr[:, :, :3].astype(np.int16) + grain, 0, 255).astype(np.uint8)
    board = Image.fromarray(base_arr, "RGBA")
    arrow_ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    def make_polaroid(img_path, label, cw, ch, dim=False, tilt=0.0):
        pol = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pol, "RGBA")
        pd.rounded_rectangle((8, 10, cw - 2, ch - 2), radius=8, fill=(0, 0, 0, 145))
        pd.rounded_rectangle((0, 0, cw - 10, ch - 10), radius=6, fill=(242, 238, 228, 255))
        pad = 14
        pic_w = cw - 10 - 2 * pad
        pic_h = int((ch - 10) * 0.74)
        try:
            im = Image.open(img_path).convert("RGB")
            im = ImageOps.fit(im, (pic_w, pic_h), method=Image.LANCZOS)
            if dim:
                im = im.point(lambda v: int(v * 0.55))
            pol.paste(im, (pad, pad))
        except Exception:
            pd.rectangle((pad, pad, pad + pic_w, pad + pic_h), fill=(40, 44, 52, 255))
        lf, f_l = _fit_text(pd, label, pic_w, int(cw * 0.082), min_size=14, bold=True)
        ltw = int(pd.textlength(lf, font=f_l))
        pd.text((pad + (pic_w - ltw) // 2, pad + pic_h + int((ch - 10 - pic_h - pad) * 0.25)), lf, font=f_l, fill=(24, 24, 26, 255))
        return pol.rotate(tilt, expand=True, resample=Image.BICUBIC)

    cur_img = comp.get("img_path") or ""
    prev_img = comp.get("prev_path") or ""
    cur_lbl = str(comp.get("card_label") or "OPTION").strip()
    prev_lbl = str(comp.get("prev_label") or "PREVIOUS").strip()

    if prev_img and Path(prev_img).exists():
        # Two-card connected layout with animated dashed yellow curved arrow!
        cw = int(W * (0.44 if vertical else 0.34))
        ch = int(cw * 0.88)
        p1 = make_polaroid(prev_img, prev_lbl, cw, ch, dim=True, tilt=-2.5)
        p2 = make_polaroid(cur_img, cur_lbl, int(cw * 1.08), int(ch * 1.08), dim=False, tilt=2.0)
        if vertical:
            x1, y1 = int(W * 0.06), int(H * 0.16)
            x2, y2 = W - p2.width - int(W * 0.06), int(H * 0.44)
        else:
            x1, y1 = int(W * 0.07), (H - p1.height) // 2 - 20
            x2, y2 = W - p2.width - int(W * 0.07), (H - p2.height) // 2 + 10
        board.alpha_composite(p1, (x1, y1))
        board.alpha_composite(p2, (x2, y2))

        # Dashed curved yellow arrow on arrow_ov
        ad = ImageDraw.Draw(arrow_ov, "RGBA")
        sx, sy = x1 + p1.width - 10, y1 + p1.height // 2
        ex, ey = x2 + 10, y2 + p2.height // 2
        mx, my = (sx + ex) // 2, min(sy, ey) - int(H * 0.10)
        steps = 28
        for k in range(0, steps, 2):
            t0, t1 = k / steps, min(1.0, (k + 1.2) / steps)
            px0 = (1 - t0) ** 2 * sx + 2 * (1 - t0) * t0 * mx + t0 ** 2 * ex
            py0 = (1 - t0) ** 2 * sy + 2 * (1 - t0) * t0 * my + t0 ** 2 * ey
            px1 = (1 - t1) ** 2 * sx + 2 * (1 - t1) * t1 * mx + t1 ** 2 * ex
            py1 = (1 - t1) ** 2 * sy + 2 * (1 - t1) * t1 * my + t1 ** 2 * ey
            ad.line((px0, py0, px1, py1), fill=(255, 212, 36, 245), width=6)
        # Arrowhead
        ad.polygon([(ex, ey), (ex - 22, ey - 14), (ex - 18, ey + 14)], fill=(255, 212, 36, 255))
    else:
        # Single hero polaroid card centered on dark desk
        cw = int(W * (0.76 if vertical else 0.48))
        ch = int(cw * 0.85)
        p2 = make_polaroid(cur_img, cur_lbl, cw, ch, dim=False, tilt=float(comp.get("tilt") or 1.5))
        board.alpha_composite(p2, ((W - p2.width) // 2, (H - p2.height) // 2))

    # Crisp yellow top label for current option
    bd = ImageDraw.Draw(board, "RGBA")
    sub = str(comp.get("sub_label") or cur_lbl).strip()
    sf, f_s = _fit_text(bd, sub, int(W * 0.84), int(W * (0.042 if vertical else 0.024)), min_size=15, bold=True)
    stw = int(bd.textlength(sf, font=f_s))
    bd.text(((W - stw) // 2, int(H * (0.08 if vertical else 0.07))), sf, font=f_s, fill=(255, 214, 48, 255))
    return board, arrow_ov


def _draw_shock_vignette(W, H, comp):
    from PIL import Image, ImageDraw
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov, "RGBA")
    # Red tension edge glow
    for k in range(1, 10):
        a = int(12 * k)
        m = int(min(W, H) * 0.011 * (10 - k))
        d.rectangle((0, 0, W, m), fill=(195, 16, 16, a // 2))
        d.rectangle((0, H - m, W, H), fill=(195, 16, 16, a // 2))
        d.rectangle((0, 0, m, H), fill=(195, 16, 16, a // 2))
        d.rectangle((W - m, 0, W, H), fill=(195, 16, 16, a // 2))
    _draw_stamp_or_clock(ov, W, H, stamp=comp.get("stamp", ""), clock=comp.get("clock", ""), side=comp.get("side", "left"))
    return ov


# --------------------------------------------------------------------------- C) FAST SINGLE-PASS FFmpeg COMPOSITOR
def apply_composition(shot_path, comp, dur, W, H, style, enc_args_fn=None):
    """Apply the line's composed tactile layers onto `shot_path` in ONE fast FFmpeg pass."""
    if not shot_path or not comp or not yes((style or {}).get("pro_story_composer", "haan")):
        return shot_path
    sp = Path(str(shot_path))
    if not sp.exists():
        return shot_path

    mode = str(comp.get("mode") or "")
    focus_pull = bool(comp.get("focus_pull"))

    try:
        from PIL import Image

        if enc_args_fn is None:
            import render as _r
            enc_args_fn = _r.enc_args

        # 1) Pure Clean Breathing Shot -> optional 0.25s Johnny Harris Lens Focus-Pull ONLY (zero clutter!)
        if mode == "clean_breath":
            if not focus_pull or dur < 0.8:
                return shot_path
            tmp_out = sp.with_suffix(".fp.mp4")
            fc_fp = "[0:v]split[s0][s1];[s1]gblur=sigma=6,format=rgba,fade=t=out:st=0:d=0.25:alpha=1[bl];[s0][bl]overlay=0:0:shortest=1[v]"
            run(["ffmpeg", "-y", "-v", "error", "-i", str(sp), "-filter_complex", fc_fp, "-map", "[v]", "-an"] + enc_args_fn(style) + [str(tmp_out)])
            if tmp_out.exists() and tmp_out.stat().st_size > 10000:
                tmp_out.replace(sp)
            return shot_path

        ov1 = None
        ov2 = None  # Animated secondary layer (marker sweep or dashed arrow wipe-in!)
        if mode == "torn_proof":
            ov1, ov2 = _draw_torn_paper(W, H, comp)
            if comp.get("date_str"):
                _draw_timeline_bar(ov1, W, H, comp)
            if comp.get("stamp"):
                _draw_stamp_or_clock(ov1, W, H, stamp=comp["stamp"], side=("right" if comp.get("side") == "left" else "left"))
        elif mode == "timeline_bar":
            ov1 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            _draw_timeline_bar(ov1, W, H, comp)
            _draw_stamp_or_clock(ov1, W, H, stamp=comp.get("stamp", ""), clock=comp.get("clock", ""), side=comp.get("side", "left"))
        elif mode == "person_spotlight":
            ov1 = _draw_person_spotlight(W, H, comp)
        elif mode == "compare_split":
            ov1 = _draw_compare_split(W, H, comp)
        elif mode == "evidence_board":
            ov1, ov2 = _draw_evidence_board(W, H, comp)
        elif mode == "shock_accent":
            ov1 = _draw_shock_vignette(W, H, comp)
        else:
            return shot_path

        if ov1 is None:
            return shot_path

        p1 = sp.with_suffix(".pc1.png")
        ov1.save(p1)
        p2 = None
        if ov2 is not None:
            p2 = sp.with_suffix(".pc2.png")
            ov2.save(p2)

        tmp_out = sp.with_suffix(".pc.mp4")
        base_f = "[0:v]split[s0][s1];[s1]gblur=sigma=5,format=rgba,fade=t=out:st=0:d=0.22:alpha=1[bl];[s0][bl]overlay=0:0:shortest=1[b0]" if (focus_pull and mode != "evidence_board") else "[0:v]copy[b0]"

        if p2 is not None:
            # v6.40 TRUE MOTION (ultra-fast): Smooth slide-in + REAL left-to-right animated reveal for yellow marker / dashed arrow!
            slide_y = "if(lt(t,0.28), 32*(1-t/0.28), 0)"
            wipe_x = "if(lt(t,0.34), -W, if(lt(t,0.88), -W*(1-(t-0.34)/0.54), 0))"
            fc = (
                f"{base_f};"
                "[1:v]format=rgba,fade=t=in:st=0.06:d=0.22:alpha=1[o1];"
                "[2:v]format=rgba,fade=t=in:st=0.34:d=0.18:alpha=1[o2];"
                f"[b0][o1]overlay=x=0:y='{slide_y}':shortest=1[v1];"
                f"[v1][o2]overlay=x='{wipe_x}':y=0:shortest=1[v]"
            )
            cmd = [
                "ffmpeg", "-y", "-v", "error",
                "-i", str(sp), "-loop", "1", "-i", str(p1), "-loop", "1", "-i", str(p2),
                "-filter_complex", fc, "-map", "[v]", "-an", "-shortest",
            ] + enc_args_fn(style) + [str(tmp_out)]
        else:
            slide_y1 = "if(lt(t,0.26), 28*(1-t/0.26), 0)"
            fc = (
                f"{base_f};"
                "[1:v]format=rgba,fade=t=in:st=0.06:d=0.22:alpha=1[o1];"
                f"[b0][o1]overlay=x=0:y='{slide_y1}':shortest=1[v]"
            )
            cmd = [
                "ffmpeg", "-y", "-v", "error",
                "-i", str(sp), "-loop", "1", "-i", str(p1),
                "-filter_complex", fc, "-map", "[v]", "-an", "-shortest",
            ] + enc_args_fn(style) + [str(tmp_out)]

        run(cmd)
        if tmp_out.exists() and tmp_out.stat().st_size > 10000:
            tmp_out.replace(sp)
        p1.unlink(missing_ok=True)
        if p2 is not None:
            p2.unlink(missing_ok=True)
    except Exception as e:
        log(f"   ⚠️ pro_composer skip ({mode}): {str(e)[:80]}", show=True)
    return shot_path
