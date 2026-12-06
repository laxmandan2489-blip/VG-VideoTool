"""v8.0 Editor Brain — har line ka MATLAB samjho (ek hi AI call poori video ke liye).

Line ka matlab tay karta hai editing: tulna -> aamne-saamne, saal badla -> saal/kagaz, ank -> ginti,
insaan ki pehchaan -> cutout + naam, saboot -> akhbaar wali duniya, jhatka -> spotlight + dhuaan...
Pehle GitHub Models (muft, Gemini quota nahi khata) -> phir Gemini -> phir bina-AI niyam.
"""
import json
import re

TYPES = ["person_intro", "compare", "time_jump", "number", "place", "cause_effect", "list",
         "proof", "impact", "explain"]
IMPACTS = ["none", "smoke", "explosion", "fire", "dust", "sparks", "paper"]

_YEAR = re.compile(r"(?<![\d.])((?:1[0-9]|20)\d\d)(?![\d.])")
_DEV_DIG = str.maketrans("०१२३४५६७८९", "0123456789")
_NUM = re.compile(r"(₹|\$|rs\.?\s*)?(\d[\d,]*(?:\.\d+)?)\s*(%|प्रतिशत|percent|करोड़|crore|लाख|lakh|हज़ार|हजार|"
                  r"thousand|million|billion|अरब|किलो|km|किलोमीटर|साल|years?|रुपये|रुपए|रुपया|rupees?)?", re.I)
_CMP = re.compile(r"(बनाम|vs\.?|versus|मुकाबल|तुलना|जबकि|लेकिन\s+\S+\s+ने|दूसरी\s+तरफ|वहीं\s+दूसरी)", re.I)
_CAUSE = re.compile(r"(क्योंकि|इसलिए|इसी\s*वजह|नतीजा|परिणाम|because|so\s+that|जिससे|जिसकी\s+वजह)", re.I)
_IMPACT = re.compile(r"(धमाका|विस्फोट|हमला|आग|तबाह|बर्बाद|मौत|झटका|crash|blast|attack|war|युद्ध|गिर\s*गया|डूब)", re.I)
_PROOF = re.compile(r"(रिपोर्ट|report|अखबार|ख़बर|खबर|सबूत|दस्तावेज़|document|court|अदालत|कोर्ट|FIR|आरोप)", re.I)
_PLACE = re.compile(r"(शहर|देश|(?<![\u0900-\u097F])राज्य|गांव|गाँव|बॉर्डर|सीमा|city|country|state|पहाड़|नदी|समुद्र|map|नक्शा)", re.I)


def _year_of(txt):
    t = str(txt or "").translate(_DEV_DIG)
    for m in _YEAR.finditer(t):                      # v8.3: '2000 billion' / '1500 करोड़' saal nahi
        try:
            import entity_rules as _ER
            if not _ER.is_year_token(t, m.start(), m.end()):
                continue
        except Exception:
            pass
        return m.group(1)
    return ""


def _number_of(txt):
    t = str(txt or "").translate(_DEV_DIG)
    for m in _NUM.finditer(t):
        val = m.group(2).replace(",", "")
        if not val or (_YEAR.fullmatch(val) and not m.group(3)):
            continue
        try:
            v = float(val)
        except Exception:
            continue
        if v < 2 and not m.group(3):
            continue
        unit = (m.group(3) or "").lower()
        pre = (m.group(1) or "").strip()
        unit_en = {"प्रतिशत": "%", "percent": "%", "करोड़": "CRORE", "crore": "CRORE", "लाख": "LAKH", "lakh": "LAKH",
                   "हज़ार": "K", "हजार": "K", "thousand": "K", "अरब": "ARAB", "किलो": "KG", "किलोमीटर": "KM",
                   "km": "KM", "साल": "YEARS", "year": "YEARS", "years": "YEARS", "रुपये": "", "रुपए": "", "रुपया": "",
                   "rupee": "", "rupees": ""}.get(unit, unit.upper())
        if unit in ("रुपये", "रुपए", "रुपया", "rupee", "rupees"):
            pre = "₹"
        return {"from": 0, "to": v, "prefix": "₹" if pre.startswith(("₹", "rs", "Rs")) else ("$" if pre == "$" else ""),
                "unit": unit_en}
    return None


def rules(lines, beats, who, eng=None):
    """Bina AI: regex + director ke subjects se andaaza."""
    out = []
    intro_done = set()
    for i, txt in enumerate(lines):
        b = beats.get(i) or []
        en = (eng[i] if eng and i < len(eng) else "") or ""
        yr = _year_of(txt) or _year_of(en)
        num = _number_of(txt)
        _w = str(who.get(i) or "").strip() if isinstance(who, dict) else ""
        person = bool(_w) and _w.lower() not in intro_done      # v8.3: naam ka parichay ek hi baar, har line nahi
        if person and en and _w.split()[-1].lower() not in en.lower():
            person = False                                       # naam is line me bola hi nahi (sirf 'उन्होंने')
        try:
            import entity_rules as _ER
            _ents = _ER.entities(en) if en else {}
            _vs = _ER.has_versus(txt) or _ER.has_versus(en)
        except Exception:
            _ents, _vs = {}, False
        if (_CMP.search(txt) and len(b) >= 2) or _vs:
            ty = "compare"
        elif yr or re.search(r"(साल\s*(?:बाद|पहले)|सदी\s*बाद|years?\s+later|years?\s+ago|centur(?:y|ies)\s+later)", f"{txt} {en}", re.I):
            ty = "time_jump"
        elif num:
            ty = "number"
        elif _IMPACT.search(txt):
            ty = "impact"
        elif _PROOF.search(txt):
            ty = "proof"
        elif person:
            ty = "person_intro"
            intro_done.add(_w.lower())
        elif len(b) >= 3:
            ty = "list"
        elif _CAUSE.search(txt):
            ty = "cause_effect"
        elif _PLACE.search(txt) or (_ents or {}).get("place"):
            ty = "place"
        else:
            ty = "explain"
        imp = "none"
        if ty == "impact":
            imp = "fire" if re.search(r"(आग|जला|जली|जले|जलकर|लपट|fire|burn|flame)", txt) else ("explosion" if re.search(r"धमाका|विस्फोट|blast", txt) else "smoke")
        out.append({"type": ty, "label": (str(who.get(i)) if person else "")[:28].upper(), "year": yr,
                    "number": num, "impact": imp, "intensity": 2 if ty == "impact" else 1, "focus": []})
    return out


def _prompt(lines, eng, beats):
    rows = []
    for i, t in enumerate(lines):
        subs = [b.get("show", "") for b in (beats.get(i) or [])]
        rows.append(f'{i + 1}. HI: {t}\n   EN: {eng[i] if i < len(eng) else ""}\n   SHOTS: {json.dumps(subs, ensure_ascii=False)}')
    return (
        "You are the senior video editor of an Indian documentary YouTube channel (Nitish Rajput / Dhruv Rathee style). "
        "For EACH numbered narration line decide HOW the editing should EXPLAIN it (the photos/footage are already chosen; "
        "you only decide the editing treatment).\n"
        f"type: one of {TYPES}. person_intro = line introduces/names a real person; compare = two things/people "
        "contrasted; time_jump = a year/date or 'X years later'; number = money/percent/count is the point; place = a "
        "location matters; cause_effect = because/therefore chain; list = 3+ items; proof = report/court/news/document "
        "evidence; impact = shocking/violent/dramatic moment; explain = normal.\n"
        "label: 1-3 word ENGLISH/Hinglish UPPERCASE tag to print on screen (person's name, company, place, key term) or \"\". "
        "NEVER invent quotes or headlines.\n"
        "year: 4-digit year if spoken else \"\". number: {\"from\":0,\"to\":<value>,\"prefix\":\"₹|$|\",\"unit\":\"%|CRORE|LAKH|K|YEARS|...\"} "
        "only if a number is central, else null.\n"
        f"impact: one of {IMPACTS} (visual overlay only for truly dramatic lines, else none).\n"
        "focus: list of the EXACT Hindi words (copied from HI) where each key subject is spoken.\n"
        "intensity: 0 calm, 1 normal, 2 dramatic.\n"
        "Make neighbouring lines DIFFERENT types where honest — variety keeps viewers watching.\n"
        "Return ONLY JSON: {\"lines\":[{\"i\":1,\"type\":\"...\",\"label\":\"\",\"year\":\"\",\"number\":null,"
        "\"impact\":\"none\",\"intensity\":1,\"focus\":[\"...\"]}]}\n\n" + "\n".join(rows)
    )


def _clean(data, n, base):
    out = [dict(x) for x in base]
    for x in (data or {}).get("lines") or []:
        try:
            i = int(x.get("i")) - 1
        except Exception:
            continue
        if not (0 <= i < n):
            continue
        d = out[i]
        ty = str(x.get("type") or "").strip()
        if ty in TYPES:
            d["type"] = ty
        lab = re.sub(r"[^A-Za-z0-9 &.'₹$%-]", "", str(x.get("label") or "")).strip().upper()[:28]
        if lab:
            d["label"] = lab
        yr = _year_of(x.get("year") or "")
        if yr:
            d["year"] = yr
        nm = x.get("number")
        if isinstance(nm, dict) and nm.get("to") not in (None, ""):
            try:
                d["number"] = {"from": float(nm.get("from") or 0), "to": float(str(nm.get("to")).replace(",", "")),
                               "prefix": str(nm.get("prefix") or "")[:2], "unit": str(nm.get("unit") or "")[:8].upper()}
            except Exception:
                pass
        imp = str(x.get("impact") or "none").lower()
        if imp in IMPACTS:
            d["impact"] = imp
        try:
            d["intensity"] = max(0, min(2, int(x.get("intensity", d.get("intensity", 1)))))
        except Exception:
            pass
        fc = x.get("focus")
        if isinstance(fc, list):
            d["focus"] = [str(f).strip() for f in fc if str(f).strip()][:4]
    return out


def plan(lines, eng, beats, who, keys, log=None):
    """Returns (list_of_line_plans, source_name)."""
    log = log or (lambda m, show=True: print(m))
    base = rules(lines, beats, who, eng)
    if not lines:
        return base, "rules"
    pr = _prompt(lines, eng, beats)
    try:
        import director as _d
        data = _d._gh_chat(pr, "openai/gpt-4.1", max_tokens=3500, timeout=90)
        if data and data.get("lines"):
            return _clean(data, len(lines), base), "github-models"
    except Exception as e:
        log(f"   (editbrain plan: GitHub Models skip: {str(e)[:70]})", show=True)
    try:
        gk = (keys or {}).get("GEMINI")
        if gk:
            import director as _d
            data = _d._ask_json(gk, [pr], temperature=0.3, timeout=70)
            if data and data.get("lines"):
                return _clean(data, len(lines), base), "gemini"
    except Exception as e:
        log(f"   (editbrain plan: Gemini skip: {str(e)[:70]})", show=True)
    return base, "rules"
