"""v8.6 ZERO-API LOCAL VISION SCORER — API limit khatam hone par bhi 85+ quality & real footage lock.

Problem pehle: Gemini / Groq / Cloudflare Vision quota khatam -> director.py CLIP_MAX = 5.5 lagata tha,
jisse 100% asli HD photo/clip ko bhi 5.5/10 (55/100) milta tha aur achhi footage reject ho jaati thi.

Solution (100% CPU, ZERO API key, ZERO daily limit):
  1) CLIP semantic match + negative margin (aankh.py): strong match (v >= 0.25, neg < v) -> calibrated 6.5..9.2/10.
  2) OpenCV sharpness + exposure + non-blank quality check: blur/kaali/text-slide ko turant neeche karta hai.
  3) OpenCV face check: jab line me insaan ho aur saaf chehra mile -> portrait boost (+0.6).
  4) Strict negative guard: watermark / cartoon / blank / news banner abhi bhi <= 3.0 par reject hote hain.

style.txt switch: zero_api_vision = haan (default haan; nahi = purana CLIP_MAX = 5.5)
"""
import re
from pathlib import Path

import cv2
import numpy as np

from common import log

_CASCADE = None
_PERSON_HINT = re.compile(
    r"\b(portrait|face|interview|speech|modi|tata|ambani|salman|shah\s*rukh|dhoni|kohli|kalam|musk|"
    r"gandhi|shivaji|pratap|ashoka|einstein|president|prime\s*minister|founder|ceo|actor|player|king|queen|"
    r"soldier|captain|major|scientist)\b",
    re.I,
)


def _yes(v, d="haan"):
    return str(v if v not in (None, "") else d).strip().lower() in ("haan", "ha", "yes", "y", "1", "on", "true")


def enabled(style=None):
    if isinstance(style, dict) and "zero_api_vision" in style:
        return _yes(style.get("zero_api_vision"), "haan")
    try:
        from common import read_style
        st = read_style() or {}
        return _yes(st.get("zero_api_vision"), "haan")
    except Exception:
        return True


def _face_detector():
    global _CASCADE
    if _CASCADE is not None:
        return _CASCADE
    try:
        p = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
        if p.exists():
            c = cv2.CascadeClassifier(str(p))
            if not c.empty():
                _CASCADE = c
                return _CASCADE
    except Exception:
        pass
    _CASCADE = False
    return _CASCADE


def _quality_metrics(pil_im):
    """Returns (sharp_ok, bright_ok, has_face, penalty)."""
    try:
        arr = np.asarray(pil_im.convert("RGB"), dtype=np.uint8)
        if arr.size < 400:
            return False, False, False, 3.5
        if min(arr.shape[0], arr.shape[1]) < 360:
            return False, False, False, 3.2  # v8.9.3: reject tiny low-res thumbnails/videos
            return False, False, False, 3.5
        gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
        mean_b = float(gray.mean())
        std_b = float(gray.std())
        lap = float(cv2.Laplacian(gray, cv2.CV_64F).var())

        penalty = 0.0
        bright_ok = 24.0 <= mean_b <= 236.0 and std_b >= 24.0  # v8.8: khali dhundhla/orange frame reject
        if not bright_ok:
            penalty += 2.5
        sharp_ok = lap >= 45.0
        if lap < 25.0:
            penalty += 2.8  # v8.9: low-quality blurry clip reject
        elif lap < 45.0:
            penalty += 1.2

        has_face = False
        det = _face_detector()
        if det:
            small = cv2.resize(gray, (240, int(240 * gray.shape[0] / max(1, gray.shape[1]))))
            faces = det.detectMultiScale(small, scaleFactor=1.15, minNeighbors=4, minSize=(24, 24))
            has_face = len(faces) > 0
        return sharp_ok, bright_ok, has_face, penalty
    except Exception:
        return True, True, False, 0.0


# v9.0 OFF-TOPIC GUARD: CLIP ka akela number (0.25 = 7/10) dhokha deta hai – "true story" line pe library ki kitaabein,
# "aasmaan se kahar" pe aatishbaazi / rocket, Param Vir Chakra pe phool bhi 7+ le jaate the. Ab har photo ko aam
# stock-photo vishayon se bhi milaate hain: agar photo line se zyada kisi BAAHRI vishay jaisi hai -> reject.
# (prompt, regex: line me ye shabd ho to ye vishay baahri nahi)
_DISTRACT = [
    ("books on library shelves", r"book|library|किताब|पुस्तक|लाइब्रेरी"),
    ("fireworks in the night sky", r"firework|diwali|आतिशबाज|पटाख|दिवाली"),
    ("a flower close-up", r"flower|फूल|garden|बगीच"),
    ("a space rocket or space shuttle launch", r"rocket|space|isro|nasa|रॉकेट|अंतरिक्ष|इसरो"),
    ("colorful aerobatic airshow planes with smoke trails", r"airshow|air show|एयर\s*शो"),
    ("a robot or humanoid android", r"robot|android|रोबोट"),
    ("a woman in a fashion portrait", r"woman|women|girl|lady|महिला|लड़की|औरत|रानी|queen"),
    ("a wedding or party celebration", r"wedding|party|celebrat|शादी|पार्टी|जश्न"),
    ("food on a plate", r"food|dish|meal|खाना|भोजन|व्यंजन"),
    ("a tropical beach with sea", r"beach|sea|ocean|island|समुद्र|बीच|द्वीप"),
    ("modern city skyline with skyscrapers", r"city|skyline|building|tower|शहर|इमारत|बिल्डिंग"),
    ("business people in an office meeting", r"office|business|company|meeting|ऑफिस|कंपनी|बिजनेस|बैठक"),
    ("a campfire or bonfire", r"campfire|bonfire|अलाव|आग|fire"),
    ("a cute pet dog or cat", r"dog|cat|pet|कुत्त|बिल्ली"),
    ("a Hindu temple or religious statue", r"temple|statue|god|मंदिर|मूर्ति|भगवान|गुरुद्वारा|gurdwara"),
    ("a concert stage with lights", r"concert|music|stage|singer|गाना|संगीत|मंच"),
    ("children playing", r"child|kid|boy|बच्च|लड़का"),
    ("a smartphone or laptop screen", r"phone|laptop|computer|screen|app|फोन|मोबाइल|कंप्यूटर"),
    ("a football or cricket sports match", r"football|cricket|match|sport|फुटबॉल|क्रिकेट|मैच|खेल"),
]
_DIS_CACHE = {}


def _off_topic(aankh, im, texts, line_txt, best_v):
    """(is_off, worst_label, margin). Line ke shabdon wale vishay chhod ke baaki se milaao."""
    try:
        low = (str(line_txt or "") + " " + " ".join(str(t or "") for t in texts)).lower()
        labs = [d for d, rx in _DISTRACT if not re.search(rx, low, re.I)]
        if not labs:
            return False, "", 1.0
        sim, _n = aankh.scores_batch([im], labs)
        row = list(sim[0])
        k = max(range(len(row)), key=lambda x: row[x])
        dv = float(row[k])
        return dv > best_v + 0.004, labs[k], round(best_v - dv, 3)
    except Exception:
        return False, "", 1.0


def judge_rows(rows):
    """Multi-signal offline vision scorer returning {cid: (score_0_10, best_beat_idx, reason)}."""
    out = {}
    try:
        import aankh
        if not aankh.ready():
            return out
        for cid, lt, et, bts, im in rows:
            texts = [t for t in ([et] + list(bts)) if t][:5] or [lt]
            sim, neg = aankh.scores_batch([im], texts)
            row = list(sim[0])
            best = max(range(len(row)), key=lambda k: row[k])
            v = float(row[best])
            nv = float(neg[0])
            margin = v - nv

            # Calibrated semantic score: 0.18 -> 3.0, 0.24 -> 7.0, 0.29+ -> 9.0
            s = max(0.0, min(9.2, 3.0 + (v - 0.18) * 56.0))
            if margin > 0.035:
                s = min(9.2, s + 0.5)
            elif nv > v + 0.015:
                # Strict watermark / blank / cartoon / banner rejection
                s = min(s, 3.0)

            sharp_ok, bright_ok, has_face, q_pen = _quality_metrics(im)
            s = max(1.0, s - q_pen)

            _is_ai = str(cid).startswith(("ai:", "card:", "fix:"))   # apni banayi AI photo ka prompt hi line hai
            _off, _olab, _om = (False, "", 1.0) if _is_ai else _off_topic(aankh, im, texts, lt, v)
            if _off:                                # v9.0: photo line se zyada kisi baahri vishay jaisi -> reject
                out[cid] = (min(s, 3.0), max(0, best - 1), f"local-vision off-topic ({_olab})")
                continue
            if _om < 0.012:                         # baal-baal bachi: line se pakka mel nahi -> PASS (7) se neeche
                s = min(s, 6.4)

            try:                                   # v8.9: photo par pehle se chhapa bada quote/text -> 0/10
                import v89_guard as _v89
                if _v89.sw("quote_photo_reject"):
                    _th = _v89.text_heavy(im, lt)
                    if _th[0]:
                        out[cid] = (0.0, max(0, best - 1), "local-vision quote/text photo (" + _th[2] + ")")
                        continue
            except Exception:
                pass

            want_person = bool(_PERSON_HINT.search(" ".join(texts)))
            if want_person and has_face and s >= 5.0:
                s = min(9.2, s + 0.6)

            why = "local-vision" + ("+face" if (want_person and has_face) else "")
            if not sharp_ok or not bright_ok:
                why += " (low-q)"
            out[cid] = (round(s, 1), max(0, best - 1), why)
    except Exception as e:
        log(f"   ⚠️ local_vision skip: {str(e)[:90]}", show=True)
    return out


_WRONG_COUNTRIES = (
    "germany", "german", "thailand", "thai", "vietnam", "brazil", "mexico", "turkey", "spain",
    "italy", "sweden", "norway", "poland", "greece", "nigeria", "kenya", "indonesia", "philippines", "portugal", "sintra",
)


def metadata_mismatch(meta_text, line_text):
    """v8.8: Rejects obvious wrong-country / wrong-model stock (e.g., germany-flag for Indian flag, thailand for Tata, Nano for Jaguar)."""
    m = str(meta_text or "").lower()
    l = str(line_text or "").lower()
    if not m or not l:
        return ""
    for wc in _WRONG_COUNTRIES:
        if wc in m and wc not in l:
            return f"wrong_country({wc})"
    if ("jaguar" in l or "land rover" in l or "जगुआर" in l) and ("nano" in m and "jaguar" not in m):
        return "wrong_car(nano_for_jlr)"
    if ("rafale" in l or "राफेल" in l) and any(x in m for x in ("gripen", "saab", "f-16", "f16", "su-30")) and "rafale" not in m:
        return "wrong_jet(not_rafale)"
    # v8.9.2: Block Chinese Alipay/WeChat QR on Indian UPI lines & foreign tabloids (Münchner, Daily Mail, The Sun)
    if any(x in m for x in ("alipay", "wechat", "weixin", "zhifubao")) and "china" not in l and "चीन" not in l:
        return "wrong_app(chinese_qr)"
    if any(x in m for x in ("münchner", "munchner", "daily mail", "daily_mail", "the_sun", "daily_mirror")) and "uk" not in l and "britain" not in l:
        return "wrong_newspaper(foreign)"
    # v8.9.3: Block Chinese Alipay/WeChat QR on Indian UPI lines & foreign tabloids (Münchner, Daily Mail, The Sun)
    if any(x in m for x in ("alipay", "wechat", "weixin", "zhifubao")) and "china" not in l and "चीन" not in l:
        return "wrong_app(chinese_qr)"
    if any(x in m for x in ("münchner", "munchner", "daily mail", "daily_mail", "the_sun", "daily_mirror")) and "uk" not in l and "britain" not in l:
        return "wrong_newspaper(foreign)"
    # v8.9.3: Block Buddha/temple statue photos on Kalam/Modi/scientist lines unless temple/buddha is mentioned
    if any(x in m for x in ("buddha", "buddhist", "temple", "statue")) and not any(x in l for x in ("buddha", "बुद्ध", "temple", "मंदिर", "statue", "मूर्ति")):
        return "wrong_subject(temple_statue)"
    # v8.9.4: Reject hand-drawn sketches/crayon drawings, football on space lines, and large group photos when solo portrait is wanted
    if any(x in m for x in ("drawing", "sketch", "crayon", "painting_by_kids", "cartoon")) and "sketch" not in l:
        return "wrong_style(drawing_sketch)"
    if any(x in m for x in ("football", "soccer", "soccer_ball")) and not any(x in l for x in ("football", "फुटबॉल", "soccer", "fifa", "messi", "ronaldo")):
        return "wrong_subject(football)"
    if any(x in m for x in ("group_photo", "staff_photo", "squibb", "conference_group")) and any(x in l for x in ("portrait", "साराभाई", "sarabhai", "kalam", "modi", "tata")):
        return "wrong_portrait(group_photo)"
    # v8.9.6: Reject off-topic Delhi/India Gate, snow in desert lines, and random child flag photos
    if any(x in m for x in ("delhi-gate", "delhi gate", "india-gate", "india gate")) and not any(x in l for x in ("india gate", "delhi gate", "इंडिया गेट", "दिल्ली गेट")):
        return "wrong_landmark(gate_spam)"
    if any(x in m for x in ("snow", "glacier", "blizzard", "winter")) and any(x in l for x in ("desert", "रेगिस्तान", "pokhran", "पोखरण", "rajasthan", "राजस्थान", "thar")):
        return "wrong_weather(snow_in_desert)"
    if any(x in l for x in ("निधन", "मौत", "शोक", "अंतिम संस्कार", "death", "funeral", "mourning", "passed away")) and any(x in m for x in ("wimbledon", "press_meet", "futsal", "award", "red_carpet", "party", "celebration")):
        return "wrong_mood(happy_event_on_sad_line)"
    if any(x in m for x in ("indian-boy", "indian boy", "child", "kid")) and not any(x in l for x in ("child", "kid", "boy", "बच्चा", "बच्चे", "लड़का")):
        return "wrong_subject(random_kid)"
    try:                                          # v8.9: Dubai/Burj Khalifa/New York/Eiffel/London + India Gate spam
        import v89_guard as _v89
        return _v89.meta_reject(meta_text, line_text)
    except Exception:
        pass
    return ""
