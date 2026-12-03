"""v7.0 LINE DIRECTOR – har line ko Nitish Rajput / Dhruv Rathee ki tarah "samjhana".

Kaam:
  1. plan()  – poori script ek baar padh ke har line ke "beats" nikaalta hai:
       name (insaan), place (jagah), year / date, counter (number / paisa / %), label (subject), stamp (BANNED...)
     + har beat KIS HINDI SHABD pe bola gaya (taaki parat thik usi pal aaye).
     Pehle bina-AI niyam (saal / tareekh / number regex), phir AI (Gemini -> Groq/OpenRouter backup) se naam,
     jagah, subject aur English labels. AI fail ho to bhi regex wale beats chalte hain.
  2. subject_times() – hint ke subjects (Modi ; Parliament ; Constitution) kis pal bole gaye -> cut times.
  3. attach() – make_video ke shot plan me har shot ke saath uske overlays (time ke hisaab se) jodta hai.
  4. render_all() – saare overlays ek hi Chrome me pehle se render (tez), render_shot unhe footage pe lagata hai.

Labels hamesha ENGLISH. Captions ko nahi chhoota. style.txt: line_director = haan / nahi.
"""
import difflib
import json
import re
from pathlib import Path

from common import log

PLAN = {}            # line -> [beat]
SUBJ = {}            # line -> [{"s": subject, "word": hindi word}]
CLIPS = {}           # overlay key -> rendered clip dict
STATE = {"on": False, "n_overlays": 0}

_DEV = str.maketrans("०१२३४५६७८९", "0123456789")
MONTHS = {"जनवरी": "JAN", "फरवरी": "FEB", "मार्च": "MAR", "अप्रैल": "APR", "मई": "MAY", "जून": "JUN", "जुलाई": "JUL",
          "अगस्त": "AUG", "सितंबर": "SEP", "सितम्बर": "SEP", "अक्टूबर": "OCT", "अक्तूबर": "OCT", "नवंबर": "NOV",
          "नवम्बर": "NOV", "दिसंबर": "DEC", "दिसम्बर": "DEC", "january": "JAN", "february": "FEB", "march": "MAR",
          "april": "APR", "may": "MAY", "june": "JUN", "july": "JUL", "august": "AUG", "september": "SEP",
          "october": "OCT", "november": "NOV", "december": "DEC"}
_MON_RE = "|".join(sorted(MONTHS, key=len, reverse=True))
DATE_RE = re.compile(rf"\b(\d{{1,2}})\s*({_MON_RE})(?:\s*,?\s*((?:1[6-9]|20)\d{{2}}))?", re.I)
YEAR_RE = re.compile(r"(?<![\d,.])((?:1[6-9]|20)\d{2})(?![\d,.])")
UNIT_WORDS = [
    (r"करोड़|करोड|crore", "CRORE", True), (r"लाख|lakh", "LAKH", True), (r"हज़ार|हजार|thousand", "THOUSAND", True),
    (r"अरब|billion", "BILLION", False), (r"मिलियन|million", "MILLION", False), (r"%|प्रतिशत|फीसदी|percent", "%", False),
    (r"किलोमीटर|km", "KM", False), (r"मीटर|meter", "M", False), (r"किलो|kg", "KG", False), (r"टन|tonne|ton", "TONNES", False),
    (r"साल|वर्ष|years?", "YEARS", False), (r"दिन|days?", "DAYS", False), (r"घंटे|hours?", "HOURS", False),
    (r"लोग|लोगों|people", "PEOPLE", False), (r"सैनिक|soldiers?", "SOLDIERS", False),
]
NUM_RE = re.compile(r"(₹|\$|रुपये|डॉलर)?\s*(\d[\d,]*(?:\.\d+)?)\s*(" + "|".join(u for u, _, _ in UNIT_WORDS) + r")?", re.I)
STAMP_WORDS = {"बैन": "BANNED", "प्रतिबंध": "BANNED", "गिरफ्तार": "ARRESTED", "रद्द": "CANCELLED", "खारिज": "REJECTED",
               "अवैध": "ILLEGAL", "घोटाला": "SCAM", "स्कैम": "SCAM", "फेल": "FAILED", "इस्तीफा": "RESIGNED",
               "फर्जी": "FAKE", "झूठ": "FAKE", "रिकॉर्ड": "RECORD"}   # v7.1: हार / जीत hataye (हार नहीं मानी = galat ठप्पा)
NEG_RE = re.compile(r"^\s*(?:\S+\s+){0,2}?(नहीं|नही|ना|न)(?=\s|$|[।,.!?])")


GENERIC_PLACES = {"india", "bharat", "earth", "world", "space", "moon", "asia", "the moon", "globe"}


def _clean(t):
    return re.sub(r"\s+", " ", str(t or "")).strip()


def _norm_w(w):
    return re.sub(r"[^\wऀ-ॿ]", "", str(w or "").translate(_DEV)).lower()


# ------------------------------------------------------------------ 1. rules (bina AI)
def rule_beats(text):
    """Hindi line -> [beat] (year / date / counter / stamp). Har beat me 'word' = jis shabd pe aaye."""
    t = str(text or "").translate(_DEV)
    out, used = [], []
    for m in DATE_RE.finditer(t):
        out.append({"type": "date", "day": m.group(1), "month": MONTHS.get(m.group(2).lower(), m.group(2)[:3].upper()),
                    "year": m.group(3) or "", "word": m.group(1)})
        used.append(m.span())
    for m in YEAR_RE.finditer(t):
        if any(a <= m.start() < b for a, b in used):
            continue
        after = t[m.end():m.end() + 14]
        if re.match(r"\s*(करोड़|करोड|लाख|हजार|हज़ार|रुपये|%|किलो|मीटर|लोग)", after):
            continue                                   # 2014 करोड़ = paisa, saal nahi
        out.append({"type": "year", "text": m.group(1), "word": m.group(1)})
        used.append(m.span())
    for m in NUM_RE.finditer(t):
        if any(a <= m.start() < b or a < m.end() <= b for a, b in used):
            continue
        raw = m.group(2).replace(",", "")
        try:
            val = float(raw)
        except Exception:
            continue
        unit_txt = (m.group(3) or "").lower()
        cur = m.group(1) or ""
        if not unit_txt and not cur:
            continue                                   # bina unit / ₹ ka number (Article 370, No. 15) counter nahi
        if re.search(r"(article|अनुच्छेद|धारा|section|नंबर|no\.?|नं\.?)\s*$", t[max(0, m.start() - 12):m.start()], re.I):
            continue
        suf, indian = "", False
        for pat, lab, ind in UNIT_WORDS:
            if unit_txt and re.fullmatch(pat, unit_txt, re.I):
                suf, indian = lab, ind
                break
        pre = "₹" if cur in ("₹", "रुपये") or (suf in ("CRORE", "LAKH") and not cur) else ("$" if cur in ("$", "डॉलर") else "")
        if suf == "%":
            pre = ""
        out.append({"type": "counter", "value": val, "decimals": 1 if "." in raw else 0, "prefix": pre, "suffix": suf,
                    "indian": bool(indian or pre == "₹"), "word": m.group(2)})
        used.append(m.span())
    for hw, lab in STAMP_WORDS.items():
        k = t.find(hw)
        if lab and k >= 0 and not NEG_RE.match(t[k + len(hw):k + len(hw) + 24]) \
                and not re.search(r"(नहीं|नही)\s*$", t[max(0, k - 10):k]):
            out.append({"type": "stamp", "text": lab, "word": hw})
            break
    return out


# ------------------------------------------------------------------ 2. AI (naam / jagah / subject + English)
_PROMPT = """You are the motion-graphics director for a Hindi documentary channel (Nitish Rajput / Dhruv Rathee style).
For EACH numbered Hindi narration line, list the on-screen callouts an expert editor would put OVER the real footage
so the viewer instantly understands WHO / WHERE / WHAT the line is about. Use ONLY facts in that line.
Types:
  name   = a real person named in the line. text = full name in English, sub = short role (e.g. "Prime Minister of India")
  place  = a real city/state/country/landmark named. text = English name, sub = state/country
  label  = the key subject/thing/organisation of the line (e.g. "PARLIAMENT", "CONSTITUTION", "ISRO", "ARTICLE 370")
  stamp  = only for a strong verdict word in the line (BANNED, ARRESTED, INVALID, SCAM, RESIGNED, REJECTED)
Rules: max 2 callouts per line, most important first; skip filler lines (return []); English only, max 3 words
for text; "word" = the EXACT Hindi word (copy from the line) at which it is spoken. Years, dates and numbers are
handled elsewhere – do NOT return them.
{subj}Return ONLY JSON: {{"lines": [{{"i": 1, "beats": [{{"type": "name", "text": "...", "sub": "...", "word": "..."}}],
"subjects": [{{"s": "<subject exactly as given>", "word": "<Hindi word where it is spoken>"}}]}}]}}

Lines:
{lines}"""


def _ai_plan(lines, hints, keys):
    key = (keys or {}).get("GEMINI") or ""
    try:
        import ai
        if not (key or ai.BACKUP["keys"].get("GROQ") or ai.BACKUP["keys"].get("OPENROUTER")):
            return {}
    except Exception:
        return {}
    try:
        import visual_pick
        split = visual_pick.split_subjects
    except Exception:
        def split(h):
            return [x.strip() for x in re.split(r"[;,+|]", h or "") if x.strip()]
    res = {}
    for a in range(0, len(lines), 28):                       # lambi video: 28 line ek baar
        chunk = list(range(a, min(len(lines), a + 28)))
        rows, subj_rows = [], []
        for i in chunk:
            rows.append(f"{i + 1}. {lines[i]}")
            hs = split(hints.get(i, "")) if hints.get(i) else []
            if len(hs) >= 2:
                subj_rows.append(f"line {i + 1} subjects: {json.dumps(hs, ensure_ascii=False)}")
        subj = ("For lines that list 'subjects', also return for EACH subject the Hindi word where the line speaks "
                "about it (in 'subjects').\n" + "\n".join(subj_rows) + "\n") if subj_rows else ""
        try:
            import ai
            r = ai.ask_json(key, [_PROMPT.format(lines="\n".join(rows), subj=subj)], temperature=0.2, timeout=60,
                            budget=90) or {}
            for ln in r.get("lines") or []:
                try:
                    i = int(ln.get("i")) - 1
                except Exception:
                    continue
                if i in chunk:
                    res[i] = ln
        except Exception as e:
            log(f"   (line director AI skip: {str(e)[:80]})", show=False)
    return res


# ------------------------------------------------------------------ 3. plan
def plan(sents, hints, keys, style=None):
    """sents = make_video sents (words ke time ke saath). hints = {line: user hint}. PLAN / SUBJ bharta hai."""
    PLAN.clear(); SUBJ.clear()
    lines = [s.get("script") or s.get("text") or "" for s in sents]
    ai_r = _ai_plan(lines, hints or {}, keys)
    for i, ln in enumerate(lines):
        beats = rule_beats(ln)
        for b in (ai_r.get(i) or {}).get("beats") or []:
            if not isinstance(b, dict):
                continue
            ty = str(b.get("type") or "").lower()
            tx = _clean(b.get("text"))[:34]
            if ty not in ("name", "place", "label", "stamp") or not tx or re.search(r"[ऀ-ॿ]", tx):
                continue
            if ty == "stamp" and (any(x["type"] == "stamp" for x in beats) or re.search(r"(नहीं|नही)", ln)):
                continue
            if ty == "place" and tx.strip().lower() in GENERIC_PLACES:
                continue                                   # "INDIA" / "EARTH" pin har jagah – shor, samajh nahi
            beats.append({"type": ty, "text": tx, "sub": _clean(b.get("sub"))[:40], "word": _clean(b.get("word"))})
        PLAN[i] = beats
        sj = [x for x in (ai_r.get(i) or {}).get("subjects") or [] if isinstance(x, dict) and x.get("s")]
        if sj:
            SUBJ[i] = sj
    n = sum(len(v) for v in PLAN.values())
    log(f"   🎬 Line Director: {n} callouts ({sum(1 for v in PLAN.values() if v)} lines) – naam / jagah / saal / "
        f"number / subject {'(AI + niyam)' if ai_r else '(sirf niyam – AI nahi mila)'}")
    return PLAN


# ------------------------------------------------------------------ 4. word -> time
def _translit(w):
    try:
        from translit import word as tw
        return tw(w).lower()
    except Exception:
        return w.lower()


def word_time(sent, word, after=0.0):
    """Hindi shabd (ya number) line me kab bola gaya -> absolute time ya None."""
    ws = sent.get("words") or []
    if not ws or not word:
        return None
    target = _norm_w(word)
    if not target:
        return None
    best, best_sc = None, 0.0
    for w in ws:
        if float(w.get("start") or 0) < after - 0.05:
            continue
        cw = _norm_w(w.get("w"))
        if not cw:
            continue
        if cw == target or (len(target) >= 3 and (cw.startswith(target) or target.startswith(cw) and len(cw) >= 3)):
            return float(w["start"])
        sc = difflib.SequenceMatcher(None, cw, target).ratio()
        if re.search(r"[a-z]", target) and not re.search(r"[a-z]", cw):
            sc = max(sc, difflib.SequenceMatcher(None, _translit(cw), target).ratio())
        if sc > best_sc:
            best, best_sc = float(w["start"]), sc
    return best if best_sc >= 0.72 else None


def subject_times(i, sent, subjects, st, en):
    """Hint subjects ke shot cut times (k+1 points). Bolne ka kram; na mile to barabar hisse."""
    k = len(subjects)
    eq = [st + q * (en - st) / k for q in range(k + 1)]
    if k < 2:
        return eq
    amap = {}
    for x in SUBJ.get(i) or []:
        amap[str(x.get("s") or "").strip().lower()] = x.get("word")
    times = []
    prev = st
    for s in subjects:
        w = amap.get(str(s).strip().lower())
        t = word_time(sent, w, prev) if w else None
        if t is None:
            t = word_time(sent, s, prev)               # English naam (Modi) translit se
        times.append(t)
        if t is not None:
            prev = t
    pts = [st]
    for q in range(1, k):
        t = times[q]
        lo = pts[-1] + 0.9                             # har subject kam se kam 0.9 sec
        hi = en - 0.9 * (k - q)
        if t is None or not (lo <= t - 0.12 <= hi):
            t = eq[q] + 0.12
        pts.append(round(min(max(t - 0.12, lo), hi), 3))   # cut thoda pehle (J-cut) – shabd pe visual taiyaar
    pts.append(en)
    ok = all(pts[q + 1] - pts[q] >= 0.85 for q in range(k))
    return pts if ok else eq


# ------------------------------------------------------------------ 5. shots ke saath overlays jodna
NO_OV_SRC = ("kinetic", "doc", "remotion", "news", "map", "explainer", "ai explainer", "card", "subscribe", "chehra",
             "blender", "route", "tweet")


def _spec(b, sent):
    ty = b["type"]
    if ty == "year":
        sub = ""
        m = DATE_RE.search(str(sent.get("script") or sent.get("text") or "").translate(_DEV))
        if m and not m.group(3):
            sub = MONTHS.get(m.group(2).lower(), "")
        return {"type": "year", "text": b["text"], "sub": sub}
    if ty == "date":
        return {"type": "date", "day": b.get("day", ""), "month": b.get("month", ""), "year": b.get("year", "")}
    if ty == "counter":
        return {k: b[k] for k in ("type", "value", "decimals", "prefix", "suffix", "indian") if k in b} | \
            {"label": b.get("label", "")}
    if ty == "name":
        return {"type": "name", "text": b["text"], "sub": b.get("sub", ""), "kicker": ""}
    if ty == "place":
        return {"type": "place", "text": b["text"], "sub": b.get("sub", "")}
    if ty == "stamp":
        return {"type": "stamp", "text": b["text"]}
    return {"type": "label", "text": b["text"], "kicker": ""}


def _name_ok(it, name, strict=False):
    """Naam-tag sirf usi shot pe jisme wahi insaan ho (credit / url / entity me naam). Video clip (news) bhi chalegi
    jab title me naam ho. strict=False: koi doosra naam na dikhe to bhi chalega."""
    blob = " ".join(str(it.get(k) or "") for k in ("credit", "url", "entity", "src", "title", "path")).lower()
    blob = re.sub(r"[_%]|2c|20", " ", blob)
    toks = [w for w in re.findall(r"[a-z]{4,}", str(name).lower())]
    return bool(toks and any(w in blob for w in toks))      # sirf pakka milaan (galat chehre pe naam nahi)


def attach(plan_list, line_start, sents, style, long_mode=False):
    """plan_list = [(a, b, item)]. Har shot item me 'ov' = [(spec, t_rel, dur)] jodta hai. Return naya plan."""
    if not PLAN:
        return plan_list
    starts = sorted(line_start.items())                      # (shot_idx, line_idx)

    def line_of(n):
        li = None
        for sn, l_ in starts:
            if sn <= n:
                li = l_
            else:
                break
        return li
    new = []
    for a, b, it in plan_list:                               # v7.1: purani naam-typography / keyword-behind band
        if isinstance(it, dict) and (it.get("show_name", True) or it.get("kw_behind")):
            it = dict(it, show_name=False, kw_behind="")
        new.append((a, b, it))
    hook_until = 3.2 if str((style or {}).get("hook_text", "haan")).lower() in ("haan", "yes", "1", "on") else 0.0
    used_zone_t = {}                                         # zone -> last end time (takraav nahi)
    last_type_t = {}
    max_per_shot = 2                                         # alag zone (upar / neeche) me hi – takraav check neeche
    count = 0
    for li, beats in sorted(PLAN.items()):
        if not beats or li >= len(sents):
            continue
        sent = sents[li]
        shots = [n for n in range(len(new)) if line_of(n) == li]
        if not shots:
            continue
        ls, le = new[shots[0]][0], new[shots[-1]][1]
        prio = {"stamp": 0, "name": 1, "year": 2, "date": 2, "counter": 3, "place": 4, "label": 5}
        placed = 0
        for b in sorted(beats, key=lambda x: prio.get(x["type"], 9)):
            if placed >= (3 if long_mode else 2):
                break
            t = word_time(sent, b.get("word"), ls)
            if t is None:
                t = ls + 0.25 + placed * 0.9
            t = max(ls, min(t, le - 1.2))
            if b["type"] in ("year", "counter", "stamp") and t < hook_until <= le - 1.4:
                t = hook_until + 0.05                        # hook title ke baad (upar wali jagah tab khaali)
            # kis shot me?
            n_hit = None
            for n in shots:
                a, bb, it = new[n]
                if a - 0.01 <= t < bb:
                    n_hit = n; break
            if n_hit is None:
                continue
            a, bb, it = new[n_hit]
            if bb - t < 1.3:                                 # shot khatam hone wala – agle shot ki shuruaat pe
                nxt = [n for n in shots if n > n_hit]
                if nxt:
                    n_hit = nxt[0]; a, bb, it = new[n_hit]; t = a + 0.12
                else:
                    t = max(a, bb - 1.3)
            if not isinstance(it, dict):
                continue
            src = str(it.get("src", "")).lower()
            if it.get("whole") or it.get("face") or src.startswith(NO_OV_SRC):
                continue
            if len(it.get("ov") or []) >= max_per_shot:
                continue
            from cine.overlay_fx import ZONE_OF
            sp = _spec(b, sent)
            zone = ZONE_OF.get(sp["type"], "low")
            if zone == "top" and a + (t - a) < hook_until:    # hook title (upar) se takraav nahi
                continue
            if sp["type"] == "name" and not _name_ok(it, b["text"]):
                alt = [n for n in shots if isinstance(new[n][2], dict) and _name_ok(new[n][2], b["text"], strict=True)]
                if not alt:
                    continue                                 # galat insaan ki photo pe naam-tag NAHI
                n_hit = alt[0]; a, bb, it = new[n_hit]; t = a + 0.12
            if used_zone_t.get(zone, -9) > t - 0.2:
                continue
            if sp["type"] in ("year", "counter", "stamp") and last_type_t.get(sp["type"] + str(sp.get("text") or sp.get("value")), -99) > t - 20:
                continue                                       # wahi saal / number 20 sec me dobara nahi
            dur = round(min(max(1.5, bb - t), 3.2 if sp["type"] in ("name", "place", "label", "date") else 2.8), 2)
            ovs = list(it.get("ov") or []) + [(sp, round(t - a, 3), dur)]
            new[n_hit] = (a, bb, dict(it, ov=ovs))
            used_zone_t[zone] = t + dur
            last_type_t[sp["type"] + str(sp.get("text") or sp.get("value"))] = t
            placed += 1; count += 1
    STATE["n_overlays"] = count
    log(f"   🎬 Line Director: {count} premium parat footage ke upar (shabd ke time pe)")
    return new


# ------------------------------------------------------------------ 6. render (ek Chrome, sab overlays)
def _key(sp, dur):
    import hashlib
    return hashlib.md5(json.dumps([sp, round(dur, 2)], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:14]


def render_all(plan_list, W, H, fps, work):
    from cine.overlay_fx import OverlayRenderer
    jobs = []
    for a, b, it in plan_list:
        for sp, tr, dur in (it.get("ov") or []) if isinstance(it, dict) else []:
            k = _key(sp, dur)
            if k not in CLIPS and k not in [j[0] for j in jobs]:
                jobs.append((k, sp, dur))
    if not jobs:
        return 0
    R = OverlayRenderer(W, H, fps)
    ok = 0
    try:
        for k, sp, dur in jobs:
            c = R.render(sp, dur, Path(work) / "overlays" / k)
            if c:
                CLIPS[k] = c; ok += 1
    finally:
        R.close()
    log(f"   ✨ {ok}/{len(jobs)} premium parat render ✓")
    return ok


def apply(shot_mp4, item, W, H, enc, fps):
    """render_shot ke baad – is shot ke overlays footage ke upar."""
    ovs = (item or {}).get("ov") or []
    if not ovs:
        return shot_mp4
    from cine.overlay_fx import composite
    clips = [(CLIPS.get(_key(sp, dur)), tr) for sp, tr, dur in ovs]
    clips = [(c, t) for c, t in clips if c]
    if not clips:
        return shot_mp4
    r = composite(shot_mp4, clips, W, H, enc, fps)
    return r or shot_mp4
