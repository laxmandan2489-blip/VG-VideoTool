"""VG Fact Video Tool – ek command me poori video.

   script.txt  ->  awaaz  ->  visuals  ->  edit  ->  output/xxx.mp4
"""
import sys, os, re, time, shutil, datetime, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path
import edit_style
from common import (log, fail, read_style, yes, num, find_script, read_keys, check_ffmpeg, no_console_freeze, KEY_SOURCE,
                    run, duration, safe_name, TOOL, OUT, WORK, LOG_FILE, ASSETS)


STAGES = []            # v3.6: (naam, shuru time) – kis kaam me kitna samay laga
_log0 = log


def log(msg, show=True):
    m_ = re.match(r"^(\d)\) ", msg or "")
    if m_:
        STAGES.append(({"1": "script", "2": "awaaz + Whisper", "3": "footage khoj + jaanch", "4": "editing (shots)",
                        "5": "captions + sound", "6": "final video", "7": "thumbnail/title", "8": "Gemini review"}
                       .get(m_.group(1), msg[:20]), time.time()))
    _log0(msg, show)


def _pick_topic_bg(found_list, work_dir):
    """v6.12: Video ke already-found asli topic visuals se 1 saaf photo/frame nikaalo (explainer/stat card pe khaali void rokne ke liye)."""
    try:
        for pair in (found_list or []):
            its = pair[0] if isinstance(pair, (list, tuple)) and pair else (pair if isinstance(pair, list) else [])
            for it in (its or []):
                if not isinstance(it, dict) or it.get("face"):
                    continue
                p_ = Path(str(it.get("path") or ""))
                if not p_.exists() or "card_" in p_.name:
                    continue
                if it.get("kind") == "image":
                    return str(p_)
                if it.get("kind") == "video":
                    fr = Path(work_dir) / "shots" / "topic_bg_frame.jpg"
                    if not fr.exists():
                        fr.parent.mkdir(parents=True, exist_ok=True)
                        run(["ffmpeg", "-y", "-v", "error", "-ss", "0.5", "-i", str(p_), "-frames:v", "1", "-q:v", "2", str(fr)])
                    if fr.exists() and fr.stat().st_size > 4000:
                        return str(fr)
    except Exception as _tbe:
        log(f"   ⚠️ topic bg frame skip: {_tbe}", show=True)
    return None


def _clean_title(t, default="KEY FACT"):
    """v3.84 FIX: Never render raw Python list string like ['CHANDRAYAAN...'] on video."""
    if isinstance(t, (list, tuple)):
        t = t[0] if t else ""
    s = str(t or "").strip()
    return s or default


def _jsafe(o):
    """v3.10 FIX: numpy number (float32) JSON me – pehle isi se video banne ke BAAD crash -> bot ne safe mode me
    poori video DOBARA banayi (15 Nov log)."""
    try:
        return o.item()
    except Exception:
        return str(o)


def stage_report(end=None):
    end = end or time.time()
    agg = {}
    for k, (nm, t0) in enumerate(STAGES):
        t1 = STAGES[k + 1][1] if k + 1 < len(STAGES) else end
        agg[nm] = agg.get(nm, 0) + (t1 - t0)
    tot = sum(agg.values())
    return tot, sorted(agg.items(), key=lambda x: -x[1])


SECTIONS = []          # v2.11: [(line_index, "section ka naam")]  – "## naam" wali lines se
FORMAT = {"v": None}   # "lambi" / "short" – script ki pehli line LONG / SHORT se
MARKS = {}             # v2.14: line -> ["boom", ...]  (script me [boom])
FX = {}                # v2.15: line -> [("map", "Chamoli"), ("label", "1:14 PM"), ...]  (fx.py)


USER_HINT = {}   # v3.18: line -> aapka (English) hint
CONTENT_MODE = {"v": None}  # v3.66: script me "MODE: history" (auto / news / influencer / history / science ...)
_VOICE_NOTE = {"v": ""}


def _local_report():
    try:
        import local_brain
        return local_brain.report()
    except Exception:
        return ""


def _vplan_on():
    """v8.3: V-Editor ki script (line index pakka – koi split/jod nahi). Naam purana rakha (andar use hota hai)."""
    try:
        import veditor_runner
        return bool(veditor_runner.VP.get("on"))
    except Exception:
        return False


USER_AI_HINT = {}  # v3.58: line -> explicit "|| AI: ..." cinematic AI scene prompt
HERMES_VISUALS = {}  # v9.22: line -> {"url": ..., "query": ...} curated by Hermes AI
_NEWS_N = {"n": 0, "last": -9}   # v9.1: poori video ka ek hi akhbaar-card hisaab
USER_REAL = set()  # v9.1: '|| REAL: ...' lines – stock (Pixabay) nahi, sirf asli (Wikimedia/YouTube/news/logo)

# v3.18: '/' ya '//' ke baad = visual hint ("लाइन / Voyager 1 spacecraft"). Hint NAHI maana jaata jab slash:
# URL ka hissa ho (https://), do number ke beech ho (24/7, 1/2), ya do Hindi shabdon me chipka ho (और/या).
_DEV = re.compile(r"[\u0900-\u097F]")


def split_slash_hint(s):
    i = 0
    while True:
        i = s.find("/", i)
        if i < 0: return s, ""
        j = i
        while j < len(s) and s[j] == "/": j += 1
        before = s[i - 1] if i > 0 else ""; after = s[j] if j < len(s) else ""
        n = j - i
        tok_a = s.rfind(" ", 0, i) + 1; tok_b = s.find(" ", j); tok = s[tok_a:(tok_b if tok_b >= 0 else len(s))]
        bad = (n > 2 or before == ":" or (before.isdigit() and after.isdigit())
               or bool(_DEV.match(before or " ") and _DEV.match(after or " "))
               or bool(re.search(r"https?:|www\.|\.(com|org|net|in|gov)\b", tok, re.I)))
        if not bad and s[:i].strip() and s[j:].strip():
            return s[:i].strip(), s[j:].strip()
        i = j


def part_cut_time(sent, eng_line, st, en):
    """v3.18 FIX ("awaaz pehle, visual baad me"): lambi line ke 2 visual pehle aadhe-aadhe TIME pe badalte the. Ab
    doosra visual us SHABD pe aata hai jahan line ka doosra hissa shuru hota hai (comma / 'और' / 'लेकिन' / 'जो',
    warna English hisse ke anupaat se). Dono shot kam se kam 1 sec. Return time ya None."""
    ws = sent.get("words") or []
    if len(ws) < 6 or not all(isinstance(w.get("start"), (int, float)) for w in ws): return None
    n = len(ws); idx = None; best_sc = 0.0
    lo, hi = int(n * 0.25), int(n * 0.75)
    for k_ in range(max(1, lo), min(n - 1, hi) + 1):
        prev = str(ws[k_ - 1].get("w", "")); cur = str(ws[k_].get("w", "")).strip(",.।")
        punct = prev.endswith((",", "।", ";"))
        if punct or cur in ("और", "लेकिन", "पर", "जो", "जिसे", "जिसके", "क्योंकि", "फिर", "तो"):
            sc_ = abs(k_ - n / 2) - (n * 0.25 if punct else 0)        # comma wali jagah sabse pehle
            if idx is None or sc_ < best_sc: idx, best_sc = k_, sc_
    if idx is None:
        try:
            import visual_pick as _vp
            prt = _vp.split_parts(eng_line, 2)
            if len(prt) == 2:
                idx = int(round(n * len(prt[0].split()) / max(1, len(prt[0].split()) + len(prt[1].split()))))
        except Exception:
            idx = None
    if not idx or not (0 < idx < n): return None
    t = float(ws[idx]["start"])
    return t if (t - st >= 1.0 and en - t >= 1.0) else None


def read_script(path):
    raw = path.read_text(encoding="utf-8-sig", errors="replace")
    title = None; topic_kw = []; lines = []; hints = []
    SECTIONS.clear(); FORMAT["v"] = None; MARKS.clear(); FX.clear(); CONTENT_MODE["v"] = None; HERMES_VISUALS.clear()
    try:
        import hermes_visual_bridge as _hvb
        raw, _hv_map = _hvb.extract_hermes_visuals(raw)
        if _hv_map:
            HERMES_VISUALS.update(_hv_map)
    except Exception:
        pass
    import fx
    # v4.25: Pre-join accidental mid-sentence Hindi line breaks (e.g. "हजारों\nलीटर पानी... || hint")
    _raw_lines = [ln.strip() for ln in raw.splitlines()]
    _joined_lines = []
    for _ln in _raw_lines:
        if not _ln:
            continue
        if (_joined_lines
                and "||" not in _joined_lines[-1]
                and not re.match(r"^(LONG|SHORT|LAMBI|MODE:|TITLE:|TOPIC:|FORMAT:|#)", _joined_lines[-1], re.I)
                and not re.match(r"^(LONG|SHORT|LAMBI|MODE:|TITLE:|TOPIC:|FORMAT:|#|\[)", _ln, re.I)
                and not _joined_lines[-1].endswith(("।", ".", "?", "!", ":", "]"))
                and re.search(r"[\u0900-\u097F]", _joined_lines[-1])
                and re.search(r"[\u0900-\u097F]", _ln)):
            _joined_lines[-1] = _joined_lines[-1] + " " + _ln
        else:
            _joined_lines.append(_ln)
    _pending_fxl = []
    _pending_marks = []
    _pending_hint = ""
    for ln in _joined_lines:
        s = ln.strip()
        if not s:
            continue
        # v4.13/v4.14: strip stray LLM markdown (** / __) & foreign CJK/Bengali/Arabic glitch chars
        s = re.sub(r"\*{2,}|_{2,}", "", s).strip()
        s = re.sub(r"[\u4E00-\u9FFF\u3400-\u4DBF\u0980-\u09FF\u0600-\u06FF\u0400-\u04FF]+", "", s)
        s = re.sub(r"\s{2,}", " ", s).strip()
        if s.startswith("*") and not s.startswith("* "):
            s = s.lstrip("*").strip()
        if s.endswith("*"):
            s = s.rstrip("*").strip()
        if not s:
            continue
        if s.startswith("##"):
            name = s.lstrip("#").strip()
            # v4.33: NEVER add generic "अध्याय 1..9" / "भाग 1..9" / "Chapter 1..9" / "Part 1..9" chapter cards!
            if name and not re.search(r"^(?:अध्याय|भाग|अंक|खंड|adhyaay|adhyay|bhaag|bhag|chapter|part|block|section)\s*[0-9०-९\-:.]*", name, re.I):
                SECTIONS.append((len(lines), name))
            continue
        # Also strip accidental leading "अध्याय 1:" / "भाग 2:" / "Chapter 3:" from spoken lines
        s = re.sub(r"^(?:अध्याय|भाग|अंक|chapter|part|block)\s*[0-9०-९]+\s*[:\-—–।]?\s*", "", s, flags=re.I).strip()
        if not s:
            continue
        if s.startswith("#"):
            continue
        # v9.0: "LONG: 1971 के ..." / "SHORT - ..." – mode shabd line ke aage chipka ho to awaaz/caption me na aaye
        _mpre = re.match(r"^(LONG|SHORT|LAMBI)\s*[:\-–—|]\s*(?=\S)", s, re.I)
        if _mpre and re.search(r"[ऀ-ॿ]", s[_mpre.end():]):
            if not lines:
                FORMAT["v"] = "short" if _mpre.group(1).upper() == "SHORT" else "lambi"
            s = s[_mpre.end():].strip()
        # v9.0: "[AI: photorealistic ...] Hindi line" – [AI:] tag pehle bolne/likhne me aa jaata tha. Ab ye
        # '|| AI: ...' hint ban jaata hai (wahi AI photo prompt), Hindi line saaf rehti hai.
        try:
            import hermes_visual_bridge as _hvb_ln
            s, _hv_tags = _hvb_ln.extract_inline_visual_tags(s)
            if _hv_tags:
                _t0 = _hv_tags[0]
                if _t0.get("url"):
                    HERMES_VISUALS.setdefault(len(lines), _t0)
                elif _t0.get("query") and "||" not in s:
                    s = f"{s} || {_t0['query']}".strip()
        except Exception:
            pass
        _ai_tags = re.findall(r"\[\s*(?:AI|AI\s*IMAGE|AI\s*PHOTO|IMAGE)\s*:\s*([^\]]+)\]", s, re.I)
        if _ai_tags:
            s = re.sub(r"\s*\[\s*(?:AI|AI\s*IMAGE|AI\s*PHOTO|IMAGE)\s*:\s*[^\]]+\]\s*", " ", s, flags=re.I).strip()
            if "||" not in s and not re.search(r"//\s*AI\s*:", s, re.I):
                s = f"{s} || AI: {_ai_tags[0].strip()}".strip()   # sirf tag wali line -> agli line ka hint
        up = s.upper()
        if not lines and up.strip(" .:!") in ("LONG", "LAMBI", "LONG VIDEO", "LAMBI VIDEO", "FORMAT: LONG", "FORMAT: LAMBI"):
            FORMAT["v"] = "lambi"; continue
        if not lines and up.strip(" .:!") in ("SHORT", "SHORTS", "FORMAT: SHORT"):
            FORMAT["v"] = "short"; continue
        if up.startswith("TITLE:"):
            title = [x.strip() for x in s.split(":", 1)[1].split("|") if x.strip()]; continue
        if up.startswith(("MODE:", "CATEGORY:", "CONTENT MODE:", "STYLE:")):     # v3.81: content + editing style mode
            _cm = s.split(":", 1)[1].strip().lower() or None
            CONTENT_MODE["v"] = _cm
            continue
        if up.startswith("KEYWORDS:"):
            topic_kw = [x.strip().lower() for x in s.split(":", 1)[1].split(",") if x.strip()]; continue
        if up.startswith(("HOOK TEXT", "FACT CHECK", "SCRIPT:")) or re.match(r"^\d+\.\s", s) and len(lines) > 3 and not re.search(r"[ऀ-ॿ]{3}", s):
            if up.startswith(("HOOK TEXT", "FACT CHECK")):
                break
            continue
        hint = ""
        # v4.32: Also handle `// AI: ...` (even mid-line) so it NEVER leaks into voice or subtitles!
        if "||" in s:
            s, hint = [x.strip() for x in s.split("||", 1)]
        elif re.search(r"//\s*AI\s*:", s, re.I):
            _m_ai_sl = re.search(r"//\s*(AI\s*:[^\u0900-\u097F।]+)", s, re.I)
            if _m_ai_sl:
                hint = _m_ai_sl.group(1).strip()
                s = re.sub(r"\s*//\s*AI\s*:[^\u0900-\u097F।]+", " ", s, flags=re.I).strip()
        else:
            # v3.18: user slash se bhi batata hai ki line pe kya dikhe:  "लाइन / Voyager 1 spacecraft"  ya  "लाइन // ..."
            # (https:// wala slash, 24/7 jaise number aur ‘और/या’ jaise Hindi shabd hint nahi maane jaate)
            s, hint = split_slash_hint(s)
        s, fxl, marks = fx.parse_tags(s)                          # v2.15: [map: ..] [label: ..] + [boom] sound
        if hint:
            hint, fx2, m2 = fx.parse_tags(hint); fxl += fx2; marks += m2
        if not s:
            # v4.25: NEVER drop orphan [explain:] / [route:] / [news:] tags on tag-only lines — attach to next spoken line!
            if fxl: _pending_fxl.extend(fxl)
            if marks: _pending_marks.extend(marks)
            if hint and not _pending_hint: _pending_hint = hint
            continue
        if _pending_fxl:
            fxl = _pending_fxl + fxl
            _pending_fxl = []
        if _pending_marks:
            marks = _pending_marks + marks
            _pending_marks = []
        if _pending_hint and not hint:
            hint = _pending_hint
            _pending_hint = ""
        if marks: MARKS[len(lines)] = [m.lower() for m in marks]
        if fxl: FX[len(lines)] = fxl
        # v3.80 FIX: safe micro-beat split (never empty line, never double '।')
        if not hint and len(s.split()) >= 15 and not fxl and not marks and not _vplan_on():   # v6.6: vplan index pakka
            _parts = re.split(r"(?:,\s*|\s+(?=(?:लेकिन|बल्कि|मगर|परंतु|जबकि)\b))", s, maxsplit=1)
            _parts = [p_.strip(" ,।") for p_ in _parts if p_.strip(" ,।")]
            if len(_parts) == 2 and len(_parts[0].split()) >= 5 and len(_parts[1].split()) >= 5:
                _p0 = _parts[0] if _parts[0].endswith(("।", "?", "!")) else (_parts[0] + "।")
                lines.append(_p0); hints.append("")
                lines.append(_parts[1]); hints.append("")
                continue
        lines.append(s); hints.append(hint)
    return lines, hints, title, topic_kw


def gemini_wait(fn, style, what):
    """v2.15b: Gemini busy -> sirf `gemini_try` (2) baar aur, 30-40 sec ruk ke. Phir bina Gemini aage (jaldi video)."""
    import ai
    rounds = int(num(style, "gemini_try", 0, 3)) if style.get("gemini_try") not in (None, "") else 2
    for k in range(1, rounds + 1):
        wait = random.uniform(30, 40)
        log(f"   ⏳ Gemini busy hai ({what}), {wait:.0f} sec baad dobara try ({k}/{rounds})")
        time.sleep(wait)
        r = fn()
        if r:
            log(f"   Gemini mil gaya ✓ ({what})")
            return r
        if not ai.BUSY["flag"] and what != "awaaz":
            break                                   # busy nahi, koi aur galti – intezaar bekaar
    return None


def section_voice(lines, style, work, key):
    """Lambi video: har section ki awaaz alag banao (5 min tak ek jaisi rahe), phir jodo."""
    import numpy as np, voice
    starts = [i for i, _ in SECTIONS if i < len(lines)]
    if not starts or starts[0] != 0: starts = [0] + starts
    bounds = list(zip(starts, starts[1:] + [len(lines)]))
    voice.reset_tts_lock()
    pieces = []; sents = []; t = 0.0; ref_rms = None
    gap = np.zeros(int(0.32 * voice.SR), dtype=np.float32)
    for k, (a, b) in enumerate(bounds):
        if b <= a: continue
        sub = work / f"sec_{k}"; sub.mkdir(exist_ok=True)
        log(f"   awaaz: section {k+1}/{len(bounds)}")
        r = voice.gemini_voice(lines[a:b], style, sub, key)
        if not r:
            log("   section awaaz nahi bani – poori ek saath try karunga", show=False); return None
        x = voice.edge_fade(voice.load_wav(r[0]), ms=16)
        if ref_rms is None:
            ref_rms = float(np.sqrt(np.mean(x * x)))
        else:
            x = voice.match_rms(x, ref_rms)
        for s in r[1]:
            s = dict(s); s["start"] += t; s["end"] += t
            s["words"] = [dict(w, start=w["start"] + t, end=w["end"] + t) for w in s["words"]]
            sents.append(s)
        pieces += [x, gap]; t += (len(x) + len(gap)) / voice.SR
    if len(sents) != len(lines):
        log(f"   section awaaz lines match nahi ({len(sents)} vs {len(lines)})", show=False)
    wav = work / "voice.wav"; voice.save_wav(wav, np.concatenate(pieces))
    return wav, sents


def build_fx(sents, events, eng, total, W, H, style, work, joined, gkey, ink_times, pro):
    """v2.15: label / bubble / list / gola / ink ki ASS lines. events (number) jo inse takraate hain hata deta hai."""
    if not pro:
        return []
    import fx, render
    font = work / "fonts" / "VTBaloo.ttf"
    if not font.exists(): font = render.FONT
    at = render.ass_time
    out = []; busy = []; golas = []
    auto = yes(style.get("auto_patti", "nahi"))       # v2.17: laal patti sirf [label: ..] likhne pe (apne-aap nahi)
    for i, s in enumerate(sents):
        st = s["start"] if i else 0.15
        nx = sents[i + 1]["start"] if i + 1 < len(sents) else total
        t0 = st + 0.15; t1 = max(t0 + 1.2, min(nx + 0.2, t0 + 3.4, total))
        items = list(FX.get(i, []))
        if auto and not any(n_ in ("label", "map", "news") for n_, _ in items):
            lb = fx.auto_label(s.get("script") or s["text"])
            if lb: items.append(("label", lb))
        for name, val in items:
            try:
                if name == "label" and val:
                    pass  # v3.90 FIX: middle red pill removed (no triple text with top animated counter + bottom caption)
                elif name == "bubble" and val:
                    out += fx.bubble_events(val, t0, t1, W, H, font, at); busy.append((t0, t1))
                elif name == "list" and val:
                    out += fx.list_events(re.split(r"[,،;]", val), t0, max(t1, nx), W, H, at); busy.append((t0, t1))
                elif name == "gola":
                    pass  # v3.90 FIX: red circle & arrow disabled per user preference
            except Exception as e:
                log(f"   (line {i+1} ka {name} effect skip: {e})", show=False)
    for e in events:                                  # purane arrow/circle -> naya gola
        if e["kind"] in ("arrow", "circle") and not any(abs(e["t0"] - g[0]) < 1.5 for g in golas):
            si = max([k for k, s in enumerate(sents) if s["start"] <= e["t0"]] or [0])
            golas.append((e["t0"], min(total, e["t0"] + 1.8), eng[si] if si < len(eng) else ""))
    # v3.90 FIX: red circle & arrow (gola) completely disabled
    if False and golas:
        frames = [fx.frame_at(joined, (a + b) / 2, work, k) for k, (a, b, _) in enumerate(golas)]
        ok = [(k, f) for k, f in enumerate(frames) if f]
        pts = fx.locate([f for _, f in ok], [golas[k][2] for k, _ in ok], gkey) if gkey and ok else []
        where = {k: p for (k, _), p in zip(ok, pts)}
        for k, (a, b, subj) in enumerate(golas):
            p = where.get(k)
            if not p:                                # v3.86 FIX: target frame me nahi mila -> galat cheez par red circle/arrow mat lagao!
                continue
            cx, cy = int(p[0] * W), int(p[1] * H)
            out += fx.gola_events(a, b, cx, cy, W, H, at); busy.append((a, b))
        log(f"   gola: {len(golas)} ({sum(1 for k in range(len(golas)) if where.get(k))} pe Gemini ne jagah dhoondhi)", show=False)
    # v2.17: ink (laal dhuan) band
    if busy:                                          # bada number text label/gola ke upar na aaye
        events[:] = [e for e in events if e["kind"] != "number"
                     or not any(a - 0.8 < e["t0"] < b + 0.2 for a, b in busy)]
    if out:
        log(f"   pro effects: {len(busy)} graphics, {len(ink_times)} ink transitions ✓")
    return out


def main():
    t0 = time.time()
    no_console_freeze()
    LOG_FILE.write_text(f"=== {datetime.datetime.now()} ===\n", encoding="utf-8")
    print("\n" + "=" * 56)
    print("   VG FACT VIDEO TOOL  –  video ban rahi hai, ruko...")
    print("=" * 56 + "\n")
    check_ffmpeg()

    style = read_style(TOOL / "style.txt")
    BOT = bool(os.environ.get("VG_BOT"))
    import json
    if os.environ.get("VG_STYLE_JSON"):                      # v2.8: bot se aayi setting (voice=meri waghera)
        try: style.update(json.loads(os.environ["VG_STYLE_JSON"]))
        except Exception: pass
    if os.environ.get("VG_SAFE"):                 # v2.14: pichhli koshish fail – sabse seedha, pakka tareeka
        # v3.13 FIX (Bug A): SAFE MODE sirf Gemini footage-check band karta hai – offline CLIP (ai_aankh) aur
        # download ke baad wali clip_jaanch CHALU rehti hai (pehle CHECK off -> AANKH bhi off ho jaata tha)
        style.update({"footage_check": "nahi", "ai_aankh": "haan", "clip_jaanch": "haan",
                      "layer": "nahi", "check_bot": "nahi", "photo_3d": "nahi",
                      "beat_cut": "nahi", "punch_shuru": "nahi", "loop_ending": "nahi", "stabilize": "nahi",
                      "pro_effects": "nahi", "awaaz_check": "nahi"})
        log("   SAFE MODE: seedhe tareeke se bana raha hoon")
    PREV = None
    if os.environ.get("VG_PREV") and Path(os.environ["VG_PREV"]).exists():   # v2.8: sudhaar (feedback)
        PREV = json.loads(Path(os.environ["VG_PREV"]).read_text(encoding="utf-8"))
        style.update(PREV.get("style_over") or {})
    if BOT:                                   # phone se chal raha hai: laptop pe kuch mat kholo
        style["youtube_kholo"] = "nahi"; style["script_pehle_dikhao"] = "nahi"
    keys = read_keys()
    try:                                          # v3.12: Gemini ki limit khatam -> Groq / OpenRouter backup
        import ai as _ai_b
        _ai_b.BACKUP["keys"] = {k_: keys[k_] for k_ in ("GROQ", "OPENROUTER") if keys.get(k_)}
    except Exception:
        pass
    try:                                          # v3.1: laptop ke hisaab se settings (RAM/VRAM/CPU)
        import hardware
        HW = hardware.load_profile()
        if not style.get("ek_saath_shots"):
            style["ek_saath_shots"] = str(HW.get("parallel_shots", 2))
        try:                                      # v3.6 TEZ: Whisper ek hi baar, 'small' (Hindi pe 'base' fail hota tha)
            import align as _al
            _w1 = style.get("whisper_ek_model") or ("small" if (HW.get("ram_gb") or hardware.ram_gb() or 0) >= 6 else "base")
            if yes(style.get("whisper_ek_baar", "haan")): _al.ONE["size"] = _w1
        except Exception:
            pass
        log(f"   🏷 VideoTool version: {(Path(__file__).parent / 'VERSION').read_text(encoding='utf-8').strip()}  "
            f"(folder: {Path(__file__).resolve().parent.parent})")
        log(f"   💻 hardware profile: {HW.get('parallel_shots')} shots ek saath, Blender {HW.get('blender_engine')} "
            f"x{HW.get('blender_scale')}, FreeVideo local: {'haan' if HW.get('freevideo_ok') else 'nahi'}", show=False)
    except Exception as e:
        HW = {}; log(f"   (hardware profile skip: {e})", show=False)
    sp = Path(os.environ["VG_SCRIPT"]) if os.environ.get("VG_SCRIPT") else find_script()   # v2.8: Telegram bot
    if not sp:
        fail("script.txt kahin nahi mili (tool folder / Documents / Downloads / Desktop). Script Notepad me 'script.txt' naam se save karo.")
    log(f"1) Script: {sp}")
    # v8.3 V-EDITOR: "VEDIT_ID: <project>" -> bani video ke aapke badle hue visuals / effect / caption wali script
    try:
        import veditor_runner
        if yes(style.get("caption_devanagari", "haan")):   # v8.3.2: Hindi shabd devanagari me (Laindar/Holivud jaisi galat spelling khatam)
            style["caption_lipi"] = "hindi"
        veditor_runner.apply_prefs(style)              # aapki pakki pasand (caption rang/font) har video me
        _vp_sp = veditor_runner.prepare(sp, style)
        if _vp_sp:
            sp = _vp_sp
    except Exception as _vpe:
        fail(f"V-Editor project load nahi hua: {_vpe}")
    # v5.4: 100% Automatic Hindi Countdown Viral Clips Mode (VIRAL_CLIP: <url>)
    try:
        _raw_sc = sp.read_text(encoding="utf-8", errors="ignore")
        _vc_m = re.search(r"(?im)^\s*VIRAL_CLIP\s*:\s*((?:https?://|ytsearch1:|xsearch:).+)", _raw_sc)
        if _vc_m:
            _vc_url = _vc_m.group(1).strip()
            _vc_cat_m = re.search(r"(?im)^\s*CATEGORY\s*:\s*(.+)", _raw_sc)
            _vc_tit_m = re.search(r"(?im)^\s*TITLE_HINT\s*:\s*(.+)", _raw_sc)
            _vc_cat = _vc_cat_m.group(1).strip() if _vc_cat_m else "viral"
            _vc_tit = _vc_tit_m.group(1).strip() if _vc_tit_m else ""
            style["format"] = "short"
            style["category"] = _vc_cat
            _vc_xa = re.search(r"(?im)^\s*X_ALSO\s*:\s*(.+)", _raw_sc)      # v6.3.3: YouTube + X dono se best
            _vc_yv = re.search(r"(?im)^\s*YT_VIEWS\s*:\s*(\d+)", _raw_sc)
            if _vc_xa:
                style["vc_x_also"] = _vc_xa.group(1).strip()
            if _vc_yv:
                style["vc_yt_views"] = int(_vc_yv.group(1))
            _vc_work = WORK / ("vc_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
            import viral_clip_maker
            _vc_out = viral_clip_maker.run_viral_clip_pipeline(_vc_url, _vc_tit, _vc_cat, style, keys, _vc_work)
            log(f"\n✅ DONE (Hindi Countdown Viral Clip): {_vc_out} ({time.time()-t0:.1f}s)")
            return
    except SystemExit:
        raise
    except Exception as _vce:
        if "VIRAL_CLIP" in (_raw_sc if "_raw_sc" in locals() else ""):
            fail(f"Hindi Countdown viral clip render fail: {_vce}")
    # v6.5: Category-wise 5-6 Min Long Series Parts (SERIES_MODE: chori_kaand / police_kaand / ...)
    try:
        _raw_sc2 = sp.read_text(encoding="utf-8", errors="ignore")
        _ser_m = re.search(r"(?im)^\s*SERIES_MODE\s*:\s*([a-z0-9_\-]+)", _raw_sc2)
        if _ser_m:
            if not yes(style.get("series_mode", "haan")):
                fail("series_mode style.txt me band hai (series_mode = nahi).")
            _ser_key = _ser_m.group(1).strip().lower()
            style["format"] = "long"
            style["category"] = _ser_key
            _ser_work = WORK / ("series_" + _ser_key + "_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
            import series_maker
            _ser_out = series_maker.run_series_pipeline(_ser_key, style, keys, _ser_work)
            log(f"\n✅ DONE (Series Long Video): {_ser_out} ({time.time()-t0:.1f}s)")
            return
    except SystemExit:
        raise
    except Exception as _sere:
        if "SERIES_MODE" in (_raw_sc2 if "_raw_sc2" in locals() else ""):
            fail(f"Series video render fail: {_sere}")
    # v2.6: script.txt me "TOPIC: ..." ho to Gemini poori script likhega
    import writer
    script_data = None
    _raw_ld = sp.read_text(encoding="utf-8", errors="ignore")
    _ld_m = re.search(r"(?im)^\s*LONG_DOC\s*:\s*(.+)", _raw_ld)
    topic = _ld_m.group(1).strip() if _ld_m else writer.read_topic(sp)
    if topic:
        # v6.6 FIX: Long video me format "lambi" hota hai ("long" nahi) aur cloud script ki pehli line "LONG" –
        # pehle Long TOPIC: kabhi investigative writer tak nahi pahunchta tha.
        _is_long_req = (str(style.get("format", "")).lower() in ("long", "lambi")
                        or bool(re.match(r"\s*(LONG|LAMBI)\b", _raw_ld, re.I)))
        _use_long_doc = bool(_ld_m) or (_is_long_req and yes(style.get("long_fresh_scripts", "haan")))
        if _use_long_doc:
            script_data = writer.write_long_investigative_script(topic, keys.get("GEMINI"), sp)
        else:
            script_data = writer.write_script(topic, keys.get("GEMINI"), sp)
        if not script_data:
            fail("Script nahi ban payi. Gemini key check karo ya thodi der baad chalao.")
        if isinstance(script_data, dict) and script_data.get("_local"):
            _VOICE_NOTE["v"] = ((_VOICE_NOTE["v"] + "\n") if _VOICE_NOTE["v"] else "") + \
                "🧠 Script LOCAL BRAIN ne likhi (Gemini band tha) – publish se pehle facts check karo"
        if yes(style.get("script_pehle_dikhao", "nahi")):
            log("\n   Script script.txt me likh di hai. Padh lo, kuch badalna ho to badlo, phir 2_VIDEO_BANAO dobara chalao.")
            if os.name == "nt":
                try: os.startfile(sp)
                except Exception: pass
            return
    lines, hints, title, topic_kw = read_script(sp)
    if not lines:
        fail("script.txt khaali hai.")
    try:                                          # v8.9: naam/label registry har video me saaf
        import v89_guard as _v89r
        _v89r.reset()
    except Exception:
        pass
    if FORMAT["v"]:
        style["format"] = FORMAT["v"]
    LEARN = {}; LEARN_NOTE = ""
    if yes(style.get("seekha_style", "haan")):          # v2.16: bot ne reels se jo seekha – uska mel
        try:
            import seekho
            LEARN, LEARN_NOTE = seekho.learned_style(style.get("format", "short"))
            mine = set(json.loads(os.environ.get("VG_STYLE_JSON") or "{}")) | set((PREV or {}).get("style_over") or {})
            LEARN = {k: v for k, v in LEARN.items() if k not in mine}
            if LEARN:
                style.update(LEARN)
                log(f"   🧠 seekhi hui editing laga raha hoon ({LEARN_NOTE}): " +
                    ", ".join(f"{k}={v}" for k, v in list(LEARN.items())[:8]))
        except Exception as e:
            log(f"   (seekha style skip: {e})", show=False)
    try:
        import ai as _ai
        _ai.MAX_TRY["n"] = int(num(style, "gemini_try", 0, 3)) + 1 if style.get("gemini_try") not in (None, "") else 3
    except Exception:
        pass
    LONG = style.get("format") == "lambi"
    if LONG:
        # v3.56 Dedicated LONG News + Fact Documentary Mode (Dhruv Rathee / Nitish Rajput style; Shorts untouched)
        for k, v in {"visual_badle_har": style.get("lambi_clip_har", "5"), "line_max_clips": "2",
                     "flash_har_clip": "nahi", "caption_size": style.get("lambi_caption_size", "46"),
                     "caption_jagah": "neeche", "caption_shabd": "5", "effect_har": "0", "shake": "nahi",
                     "documentary_mode": "haan"}.items():
            style[k] = v
        # v4.18: Never auto-insert unwanted 'भाग 2..6' popups; only show chapters if script explicitly has ## headings
        log(f"   LAMBI NEWS+FACT DOCUMENTARY mode ✓  (16:9, {len(SECTIONS)} chapters)")
    try:                                              # v6.6: Nitish Rajput / Dhruv Rathee naapi hui editing spec
        edit_style.apply_ref_spec(style, LONG, log)
    except Exception as _rse:
        log(f"   (ref editing spec skip: {_rse})", show=False)
    # v6.29 VISUAL-FIRST (default ON): screen par likhe Hindi text cards band – har line ka matlab visuals se.
    # Band: zabardasti lagne wale stat/saal/news/full-form/keyword dabbe + bada keyword typography + news/tweet card.
    # Chalu rehte hain: subtitles, shuru ka hook title, explainer me sirf number (40%, ₹500).
    # Telegram: /textcard on -> purane text cards wapas | /textcard off -> visual-first
    try:
        _vf_sf = Path(__file__).resolve().parent.parent / "seekha" / "aapki_settings.json"
        _vf_set = json.loads(_vf_sf.read_text(encoding="utf-8", errors="ignore") or "[]") if _vf_sf.exists() else []
        _vf_on = "textcards_on" not in (_vf_set if isinstance(_vf_set, list) else [])
    except Exception:
        _vf_on = True
    if _vf_on and yes(style.get("visual_first", "haan")):
        # v6.29b: text card KAHIN-KAHIN: Short me max 1, Long me max 3 – sirf bada number / saal / full-form wali
        # line pe, jahan achhi asli footage NA ho; bolne wali Hindi line card par nahi. Bada keyword typography band.
        style["keyword_text"] = "nahi"
        style["_vf"] = "haan"
        log("   🎨 VISUAL-FIRST: har line visuals + 3D motion se; text card sirf kahin-kahin (/textcard on = purana)")
    FB = None
    if PREV and os.environ.get("VG_FEEDBACK"):
        import feedback
        FB = feedback.parse(keys.get("GEMINI"), lines, os.environ["VG_FEEDBACK"])
        style.update(FB["style"])
        if FB["text_fixes"]:
            raw = sp.read_text(encoding="utf-8").splitlines(); k = -1; outl = []
            body = [l for l in raw]
            # script me sirf asli lines badlo (comment / TITLE chhod ke)
            for l in body:
                st_ = l.strip()
                if st_ and not st_.startswith("#") and not st_.upper().startswith(("TITLE:", "KEYWORDS:")):
                    k += 1
                    if k in FB["text_fixes"]:
                        hint = l.split("||", 1)[1] if "||" in l else ""
                        l = FB["text_fixes"][k] + (f" ||{hint}" if hint else "")
                outl.append(l)
            sp.write_text("\n".join(outl) + "\n", encoding="utf-8")
            lines, hints, title, topic_kw = read_script(sp)
        log(f"   SUDHAAR: {FB['note']}")
        log(f"   footage badlegi: {'sab lines' if FB['all_footage'] else ', '.join(str(i+1) for i in FB['bad_lines']) or '-'}"
            f" | setting: {FB['style'] or '-'} | shabd: {len(FB['text_fixes'])} line")
    log(f"   {len(lines)} lines mili.")
    if (yes(style.get("fact_check", "haan")) and not os.environ.get("VG_FACE") and style.get("voice") != "meri"
            and not PREV):                                   # v7.0: tathya jaanch (Google Search) – awaaz se pehle
        try:
            import fact_check
            lines, _nfx = fact_check.check(lines, keys, style)
        except Exception as _fce:
            log(f"   (fact check skip: {str(_fce)[:80]})", show=False)
    if KEY_SOURCE: log(f"   keys file: {KEY_SOURCE[0]}")
    log(f"   Pixabay key: {'mili ✓' if keys.get('PIXABAY') else 'NAHI MILI ✗  (videos ghatiya aayengi!)'}")
    log(f"   Gemini key : {'mili ✓' if keys.get('GEMINI') else 'NAHI MILI ✗'}")
    if not keys.get("PIXABAY") or not keys.get("GEMINI"):
        log("   -> Documents\\api keys.txt me likho:  PIXABAY=...  aur  GEMINI=...  (har ek nayi line pe)")
        log("      (file ka naam 'api keys.txt' ho, aur wo Documents ya VideoTool folder me ho)")

    # v3.40 CHECKPOINT & RESUME: deterministic work folder per script so crashes resume from exact stage!
    import hashlib as _hl_res
    _s_sig = _hl_res.sha1(("|".join(lines) + ("|LONG" if LONG else "|SHORT")).encode("utf-8", errors="ignore")).hexdigest()[:12]
    if yes(style.get("resume_checkpoint", "haan")) and not PREV:
        work = WORK / f"resume_{_s_sig}"
    else:
        work = WORK / datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    (work / "shots").mkdir(parents=True, exist_ok=True)
    (work / "fonts").mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    try:                                          # v2.15: font pehle hi (map/news card ke Hindi akshar ke liye)
        from common import ASSETS
        from common import copy_font
        copy_font(ASSETS / "fonts" / "VTBaloo.ttf", work / "fonts" / "VTBaloo.ttf")
    except Exception:
        pass

    # ---------------- 2) voice
    import voice, sources, render
    res = None
    FACE = os.environ.get("VG_FACE") if os.environ.get("VG_FACE") and yes(style.get("chehra", "haan")) else None
    cache = (PREV or {}).get("voice_cache") if PREV else None
    reuse = bool(cache and FB is not None and not FB["text_fixes"] and not (set(FB["style"]) & {"ai_speed", "awaaz_bhaari"})
                 and Path(cache.get("wav", "")).exists())
    _vcp = work / "voice_checkpoint.json"
    if not reuse and yes(style.get("resume_checkpoint", "haan")) and (work / "voice.wav").exists() and _vcp.exists():
        try:
            _saved_s = json.loads(_vcp.read_text(encoding="utf-8"))
            if isinstance(_saved_s, list) and len(_saved_s) == len(lines):
                log("2) ♻️ Resume Checkpoint: purani awaaz aur Whisper timing mil gayi ✓ (dobara nahi banegi)")
                wav = work / "voice.wav"; sents = _saved_s; res = (wav, sents); reuse = True
        except Exception:
            pass
    # v8.5 V-EDITOR MAIN VOICE REPLACE (style.txt: veditor_inshot = haan)
    if not res and yes(style.get("veditor_inshot", "haan")):
        try:
            import veditor_runner as _vpr_v
            if _vpr_v.on():
                _vr_wav = _vpr_v.voice_override(work)
                if _vr_wav and Path(_vr_wav).exists():
                    log("2) 🎤 V-Editor: aapki NAYI voiceover file lag rahi hai (Audio Replace)...")
                    import align as _al_vr
                    _ss_vr = [{"text": l, "script": l, "start": 0, "end": 0,
                               "words": [{"w": w, "start": 0, "end": 0} for w in voice.split_words(l)]} for l in lines]
                    if _al_vr.align(_ss_vr, _vr_wav, style.get("whisper_model_meri", "small")):
                        res = (_vr_wav, _ss_vr); reuse = True
        except Exception as _vre:
            log(f"   ⚠️ V-Editor voice replace skip: {str(_vre)[:80]}", show=True)
    if reuse and not res:
        log("2) Pichhli awaaz hi use kar raha hoon (shabd nahi badle)...")
        shutil.copy(cache["wav"], work / "voice.wav"); wav = work / "voice.wav"
        sents = json.loads(Path(cache["sents"]).read_text(encoding="utf-8")); res = (wav, sents)
    elif FACE:
        log("2) Aapki video ki awaaz le raha hoon (chehra mode)...")
        res = voice.sync_voice(Path(FACE), lines, style, work)
    elif style.get("voice") == "meri":
        log("2) Aapki recording le raha hoon...")
        wav, sents = voice.my_voice(lines, style, work)
        res = (wav, sents)
    if res and not reuse and (FACE or style.get("voice") == "meri") and lines:
        # captions script ki sahi spelling me, lekin time aapki awaaz ka
        try:
            import align
            ss = [{"text": l, "script": l, "start": 0, "end": 0,
                   "words": [{"w": w, "start": 0, "end": 0} for w in voice.split_words(l)]} for l in lines]
            if align.align(ss, res[0], style.get("whisper_model_meri", "small")):
                res = (res[0], ss)
        except Exception as e:
            log(f"   (script spelling skip: {e})", show=False)
    elif style.get("voice") == "gemini":
        if keys.get("GEMINI"):
            log(f"2) Gemini ki natural awaaz bana raha hoon ({style.get('gemini_awaaz','charon')})...")
            res = None
            if LONG and len(SECTIONS) >= 2:
                res = section_voice(lines, style, work, keys["GEMINI"])
            if not res:
                voice.reset_tts_lock()
                res = voice.gemini_voice_checked(lines, style, work, keys["GEMINI"])   # v2.15: chhooti line pakdo
            if not res and voice.TTS_BUSY["flag"] and not voice.TTS_QUOTA["out"]:
                res = gemini_wait(lambda: (section_voice(lines, style, work, keys["GEMINI"]) if LONG and len(SECTIONS) >= 2
                                           else None) or voice.gemini_voice_checked(lines, style, work, keys["GEMINI"]),
                                  style, "awaaz")
            try:                                       # v8.3: video kabhi na ruke – local brain on ho to awaaz badal ke chalo
                import local_brain as _lbv
                _never_stop = _lbv.enabled() and yes(style.get("video_kabhi_na_ruke", "haan"))
            except Exception:
                _never_stop = False
            if not res and _never_stop:
                log("   ⚠️ Gemini awaaz nahi mili – video rokne ki jagah Microsoft / LOCAL awaaz se bana raha hoon "
                    "(style: video_kabhi_na_ruke = nahi se purana 'ruko' tareeka)", show=True)
                _VOICE_NOTE["v"] = "🗣 Gemini awaaz limit – is video me dusri awaaz"
            if not res and not _never_stop and yes(style.get("awaaz_gate", "haan")) and not os.environ.get("VG_ALLOW_MS"):
                # v2.17c: awaaz chupchaap nahi badlegi – rukko aur poochho
                why = ("Aapki Gemini key ki AAJ ki awaaz limit khatam ho gayi hai." if voice.TTS_QUOTA["out"]
                       else "Gemini ki awaaz abhi nahi mil rahi (busy / internet).")
                log("   ⛔ " + why + " Video nahi bana raha (awaaz badalni nahi chahiye).")
                if os.environ.get("VG_RESULT"):
                    Path(os.environ["VG_RESULT"]).write_text(json.dumps({"gate": "awaaz", "why": why,
                                                                          "quota": voice.TTS_QUOTA["out"]}), encoding="utf-8")
                sys.exit(43)
            if not res:
                log("   Gemini awaaz nahi bani (limit/internet) – Microsoft awaaz use kar raha hoon.")
        else:
            log("2) GEMINI key nahi mili (api keys.txt) – Microsoft awaaz use kar raha hoon.")
    if res:
        wav, sents = res
    else:
        log(f"2) AI awaaz bana raha hoon ({style.get('ai_awaaz','madhur')})...")
        wav, sents = voice.ai_voice(lines, style, work)
    total = voice.load_wav(wav).shape[0] / voice.SR + 0.6
    log(f"   awaaz ready: {total:.1f} second")
    # v2.6: Gemini/apni awaaz me shabdon ka time andaze se hota hai -> Whisper se sahi karo
    if res and not reuse and not FACE and style.get("voice") != "meri" and yes(style.get("caption_timing_sahi", "haan")):
        try:
            import align
            align.align(sents, wav, style.get("whisper_model", "base"))
            if yes(style.get("resume_checkpoint", "haan")) and (work / "voice.wav").exists() and len(sents) == len(lines):
                (work / "voice_checkpoint.json").write_text(json.dumps(sents, ensure_ascii=False), encoding="utf-8")
        except Exception as e:
            log(f"   (captions timing sudhaar skip: {e})", show=False)

    # ---------------- 3) visuals
    log("3) Har line ke liye visuals dhoond raha hoon...")
    W, H = render.size_for(style)
    cut = num(style, "visual_badle_har", 0.4, 6)
    # translate all lines (for search)
    if os.environ.get("VG_NO_GEMINI_WAIT"):
        sources.CHECK["on"] = False
    gq = sources.gemini_queries([s.get("script") or s["text"] for s in sents], keys.get("GEMINI"))
    import ai
    GEM_NOTE = _VOICE_NOTE["v"] or ""             # v8.3: awaaz badli ho to note
    if keys.get("GEMINI") and not gq and ai.BUSY["flag"] and not os.environ.get("VG_NO_GEMINI_WAIT"):
        gq = gemini_wait(lambda: sources.gemini_queries([s.get("script") or s["text"] for s in sents],
                                                       keys.get("GEMINI")), style, "footage")
        if not gq:
            sources.CHECK["on"] = False
            GEM_NOTE = ("⚠️ Gemini kaafi der tak nahi mila, isliye footage bina Gemini check ke lagi hai. "
                        "Sahi karwani ho to bas likho: footage sahi karo")
            log("   " + GEM_NOTE)
    if gq: log("   Gemini ne har line ke liye search shabd chune ✓")
    eng = []
    sources.WHO_ON["on"] = yes(style.get("asli_photos", "haan"))
    for i, s in enumerate(sents):
        txt = s.get("script") or s["text"]
        h = hints[i] if i < len(hints) and hints[i] else ""
        urls = re.findall(r"https?://\S+", h)                 # v2.10: script me link
        if urls:
            import footageflow_engine
            sources.LINKS[i] = urls
            sources.LINK_POLICIES[i] = footageflow_engine.parse_link_hint(h)
            h = re.sub(r"https?://\S+", "", h).strip(" ,|")
        if h and re.match(r"^\s*(follow|subscribe|cta|follow karo|like|share|end)\s*[.!]?\s*$", h, re.I):
            h = ""                                               # v3.18: '|| follow' = CTA line, search shabd nahi
        if h and re.search(r"[\u0900-\u097F]", h):          # v3.18: Hindi me likha hint -> English (search ke liye)
            try:
                h = sources.translate(h) or h
            except Exception:
                pass
        if h and re.match(r"^\s*real\s*:\s*", h, re.I):
            h = re.sub(r"^\s*real\s*:\s*", "", h, flags=re.I).strip()   # v9.1: '|| REAL: ...' = sirf asli photo/video
            USER_REAL.add(i)
        if h and re.match(r"^\s*ai\s*:\s*", h, re.I):
            _aip = re.sub(r"^\s*ai\s*:\s*", "", h, flags=re.I).strip()
            if _aip:
                USER_AI_HINT[i] = _aip
                h = _aip
        # v6.38 MULTI-SUBJECT ACCURATE HINTS: split "subject1 ; subject2 ; subject3" into per-beat clean queries!
        _multi_parts = []
        if h and i not in USER_AI_HINT and yes(style.get("multi_subject_hints", "haan")):
            _multi_parts = [p_.strip() for p_ in h.split(";") if p_.strip()][:3]
            # v8.3: "subject / doosra raasta" – pehla na mile to doosra (wahi matlab, milne wala)
            _multi_alts = [[a_.strip() for a_ in p_.split(" / ")[1:] if a_.strip()][:2] for p_ in _multi_parts]
            _multi_parts = [p_.split(" / ")[0].strip() for p_ in _multi_parts]
            if len(_multi_parts) >= 1:                       # v7.6: 1 subject wali line bhi (beat = wahi subject)
                try:
                    import director as _dir_mh
                    _dir_mh.STATE.setdefault("multi_hints", {})[i] = _multi_parts
                    if any(_multi_alts):
                        _dir_mh.STATE.setdefault("multi_alts", {})[i] = _multi_alts
                except Exception:
                    pass
                h = _multi_parts[0]
        if h: USER_HINT[i] = h                                       # v3.18: aapka hint = is line ka sabse pakka nirdesh
        e = h or sources.SHOW.get(i) or sources.translate(txt)      # v2.17: Edit Director ka "kya dikhe"
        if h:                                                       # v3.1: hint ke English naam se caption spelling
            try:
                import translit
                for nm_ in re.findall(r"\b[A-Z][A-Za-z]{3,}(?:\s[A-Z][a-z]{2,})?\b", h):
                    translit.learn_name(txt, nm_)
            except Exception:
                pass
        eng.append(e)
        log(f"   line {i+1}: {e[:60]} | {gq[i] if gq and i < len(gq) else ''}", show=False)
    try:                                           # v3.1: mukhya insaan/brand (2+ lines me, ya Gemini 'who')
        from collections import Counter
        cw = Counter(v for v in sources.WHO.values() if v)
        for h_ in hints:                                           # hint me baar-baar aane wala naam (CarryMinati x8)
            for nm_ in re.findall(r"\b[A-Z][a-z]+[A-Z][A-Za-z]+\b|\b[A-Z][a-z]{2,}\s[A-Z][a-z]{2,}\b", h_ or ""):
                cw[nm_] += 1
        if cw:
            nm_, c_ = cw.most_common(1)[0]
            bio = sum(1 for x in sources.RAW_PLAN.values() if str((x or {}).get("domain", "")).lower() == "biography")
            if c_ >= 2 or bio >= max(2, len(sents) // 3):
                sources.MAIN.update(name=nm_, all_lines=bio >= len(sents) // 2 or c_ >= len(sents) // 2)
                log(f"   👤 video ka mukhya naam: {nm_} – baaki lines pe bhi isi ki clip/photo dhoondhunga", show=False)
        import yt_clips
        yt_clips.ON["on"] = yes(style.get("youtube_clips", "haan"))
        yt_clips.ON["max_per_video"] = int(num(style, "youtube_clips_max", 1, 40)) if style.get("youtube_clips_max") else 24
        yt_clips.ON["budget"] = float(num(style, "youtube_clips_time", 30, 900)) if style.get("youtube_clips_time") else (180.0 if yes(style.get("jaldi", "nahi")) else 420.0)
        yt_clips.reset()
    except Exception as e:
        log(f"   (main entity skip: {e})", show=False)
    if not topic_kw and sources.GTOPIC:
        topic_kw = list(sources.GTOPIC)                       # v2.10: Gemini ka topic ("brother" jaisa galat nahi)
    if not topic_kw:
        # topic = strongest words of the first two lines
        topic_kw = (sources.keywords(eng[0]) + (sources.keywords(eng[1]) if len(eng) > 1 else []))[:3]
    log(f"   topic: {', '.join(topic_kw) or '-'}")
    # v3.1: SCENE PLANNER – har line ka validate kiya hua scene (subject, camera, transition, sfx, avoid, template)
    SCENES = []
    try:
        import scene_plan
        SCENES = scene_plan.build([s_.get("script") or s_["text"] for s_ in sents], eng, sents, sources.RAW_PLAN,
                                  sources.WHO, work)
        for i_, sc_ in enumerate(SCENES):
            if sc_.get("avoid") and i_ not in sources.AVOID:
                sources.AVOID[i_] = tuple(sc_["avoid"][:3])
        log(f"   🎬 scene plan: {len(SCENES)} scenes ({'Gemini' if sources.RAW_PLAN else 'offline'}) – "
            + scene_plan.summary(SCENES)[:200], show=False)
    except Exception as e:
        log(f"   (scene plan skip: {e})", show=False)
    # v3.1: v3.0 CINE layer ab sach me juda hai (pehle sirf changelog me tha): Style Bible + Storyboard ->
    # reference-reel jaisa keyword typography (POISON / 30-35% / naam), auto 3D map, count-up, stamps
    SB = []; BIBLE = None
    if yes(style.get("cine", "haan")):
        try:
            from cine import bible as _bible, storyboard as _sb
            _lines = [s_.get("script") or s_["text"] for s_ in sents]
            BIBLE = _bible.build(_lines, eng, style, work)
            SB = _sb.build(_lines, eng, keys, style, who={i_: [n_] for i_, n_ in sources.WHO.items()}, fx_tags=FX,
                           use_llm=yes(style.get("storyboard_ai", "nahi")), work=work)
            _bible.copy_fonts(work / "fonts")
            log(f"   🎬 storyboard: {sum(1 for x in SB if x.get('kw'))} keyword, "
                f"{sum(1 for x in SB if x.get('graphic') == 'map')} map, theme {BIBLE['theme']}", show=False)
        except Exception as e:
            SB = []; log(f"   (storyboard skip: {e})", show=False)
    # v3.2: GLOBAL VISUAL IDENTITY LOCK – poori script samajh ke, koi visual dhoondhne se PEHLE
    LOCK = None
    SHOTS = []                                         # v3.8: har line ka shot list
    try:
        import identity_lock
        LOCK = identity_lock.build([s_.get("script") or s_["text"] for s_ in sents], eng, hints, sources.WHO,
                                   sources.GEMINI_RAW, SCENES, work)
        log("   🔒 identity lock: " + identity_lock.summary(LOCK))
        sources.LOCK_REF["v"] = LOCK
        if LOCK["main_subject"] and LOCK["main_type"] in ("person", "brand"):
            n_main = sum(1 for x in LOCK["scenes"] if x["uses_main"])
            sources.MAIN.update(name=LOCK["main_subject"], all_lines=n_main >= max(2, len(sents) // 2))
        forb = tuple(LOCK["forbidden_subjects"][:3])
        for i_, sc_ in enumerate(LOCK["scenes"]):
            sources.AVOID[i_] = tuple(dict.fromkeys(tuple(sources.AVOID.get(i_, ())) + forb))[:5]
            if sc_["uses_main"] and LOCK["main_type"] == "person":
                sources.NO_AI_PHOTO.add(i_)            # asli insaan ki nakli AI photo nahi (misleading)
        try:                                           # v3.8: har line ka shot list + doosre kirdaar (rivals)
            SHOTS[:] = identity_lock.shot_plan(LOCK, eng)
            for i_, sp_ in enumerate(SHOTS):
                if sp_["rivals"]:
                    sources.AVOID[i_] = tuple(dict.fromkeys(tuple(sp_["rivals"]) + tuple(sources.AVOID.get(i_, ()))))[:5]
            _rv = [f"{i_+1}:{sp_['subject'] or '-'} (na: {', '.join(sp_['rivals']) or '-'})" for i_, sp_ in enumerate(SHOTS)]
            log("   🎯 line ka subject: " + "; ".join(_rv[:6]) + (" ..." if len(_rv) > 6 else ""), show=False)
        except Exception as _se:
            log(f"   (shot list skip: {_se})", show=False)
        if SCENES:                                     # Blender sirf lock-allowed templates
            for i_, sc_ in enumerate(SCENES):
                if i_ < len(LOCK["scenes"]) and not identity_lock.allows_template(LOCK, sc_.get("blender_template"),
                                                                                  LOCK["scenes"][i_]):
                    sc_["blender_template"] = None
    except Exception as e:
        LOCK = None; log(f"   (identity lock skip: {e})", show=False)

    FILM = None                                        # v3.6: script ka topic koi film hai? -> uska official trailer
    if yes(style.get("film_trailer", "haan")):
        try:
            import entity as _ent
            from translit import word as _tw
            _names = list((LOCK or {}).get("secondary_subjects") or [])
            if title: _names.append(" ".join(_tw(x) for x in title[0].split()))
            if LOCK and LOCK.get("topic"): _names.append(" ".join(LOCK["topic"].split()[:3]))
            _names += [h for h in hints if h][:2]
            # v3.18 FIX (Voyager 1 video me film trailer): pehle 'रोल' jaisa shabd 'कंट्रोल' ke andar bhi mil jaata tha.
            # Ab POORE shabd milte hain; 'फिल्म/मूवी/ट्रेलर' = pakka saboot, 'सीन/शूट/रोल/किरदार' = kamzor (2 chahiye).
            _toks = set(t_.lower() for t_ in re.findall(r"[\u0900-\u097F]+|[A-Za-z]+", " ".join(lines)))
            _strong = _toks & {"फिल्म", "फ़िल्म", "फिल्मों", "मूवी", "film", "films", "movie", "movies", "trailer",
                               "ट्रेलर", "vfx", "वीएफएक्स", "सिनेमा"}
            _weak = _toks & {"सीन", "शूट", "शूटिंग", "रोल", "किरदार", "एक्टर", "डायरेक्टर"}
            if _strong or len(_weak) >= 2:
                FILM = _ent.find_film(list(dict.fromkeys(_names)), strong=bool(_strong))
        except Exception as _fe:
            log(f"   (film check skip: {_fe})", show=False)

    try:                                               # v3.17: Copilot/Teams/Outlook/Apple... ka SAHI (brand) matlab
        import brand_sense
        _all = " ".join([s_.get("script") or s_["text"] for s_ in sents] + list(eng))
        for i_, s_ in enumerate(sents):
            _sn = brand_sense.detect(s_.get("script") or s_["text"], eng[i_] if i_ < len(eng) else "", _all)
            if not _sn: continue
            _neg = [d_ for _, d_ in brand_sense.negatives(_sn)]
            if _neg:
                sources.AVOID[i_] = tuple(dict.fromkeys(tuple(_neg) + tuple(sources.AVOID.get(i_, ()))))[:6]
            if LOCK and i_ < len(LOCK["scenes"]):
                _q = LOCK["scenes"][i_].get("query") or ""
                LOCK["scenes"][i_]["query"] = brand_sense.fix_query(_q, _sn) if _q else brand_sense.queries(_sn)[0]
            if gq and i_ < len(gq) and isinstance(gq[i_], list):
                gq[i_] = list(dict.fromkeys(brand_sense.queries(_sn)[:2] + [brand_sense.fix_query(q_, _sn) for q_ in gq[i_]
                                                                             if isinstance(q_, str)]))
            log(f"   🏷 line {i_+1}: {', '.join(_sn)} = brand/app (galat matlab NAHI: {'; '.join(_neg)[:80] or '-'})", show=False)
    except Exception as _bse:
        log(f"   (brand sense skip: {_bse})", show=False)
    VBRAIN = None
    if yes(style.get("visual_brain", "haan")):
        try:                                           # v3.66: UNIVERSAL VISUAL BRAIN (category + asli insaan/event)
            import visual_brain as _vbm
            _vl = [s_.get("script") or s_["text"] for s_ in sents]
            _vbm.build(_vl, eng, keys, mode=CONTENT_MODE["v"] or style.get("content_mode", "auto"),
                       main=(LOCK or {}).get("main_subject") or "", raw_plan=sources.RAW_PLAN,
                       use_ai=yes(style.get("visual_brain_ai", "haan")), work=work)
            for i_ in range(len(sents)):
                if _vbm.is_real_line(i_):
                    sources.NO_AI_PHOTO.add(i_)        # asli insaan/event ki nakli AI photo kabhi nahi
                _w = _vbm.who_for(i_)
                if _w and not sources.WHO.get(i_) and _vbm.SCRIPT["how"] == "AI" and (_vbm.PLAN.get(i_) or {}).get("how") == "AI":
                    sources.WHO[i_] = _w               # Wikidata/Commons/YouTube (asli) path chalu
            _vbm.fact_check_async(_vl, keys, style)    # background – sirf report me (script kabhi nahi badalti)
            VBRAIN = _vbm
        except Exception as _vbe:
            VBRAIN = None; log(f"   (visual brain skip: {_vbe})", show=False)
    AIPLAN = {}
    if yes(style.get("ai_plan", "haan")):
        try:                                           # v3.16: AI app (ChatGPT/Claude/Gemini) ka copy-paste plan
            import ai_bridge
            AIPLAN = ai_bridge.load_for(sents, work)
            if AIPLAN:
                log(f"   🤝 AI plan mila (aapke ChatGPT/Claude/Gemini app se): {len(AIPLAN)} lines ke visual/editing nirdesh")
                for i_, x_ in AIPLAN.items():
                    if x_.get("avoid"):
                        sources.AVOID[i_] = tuple(dict.fromkeys(tuple(x_["avoid"]) + tuple(sources.AVOID.get(i_, ()))))[:6]
                    if x_.get("show"):
                        sources.SHOW[i_] = x_["show"][:158]       # har jaanch (CLIP/Gemini) isi se milayegi
                    if x_.get("visual") == "map" and x_.get("entity") and not FX.get(i_) and \
                            not (SB and i_ < len(SB) and SB[i_].get("graphic") == "map"):
                        FX.setdefault(i_, []).append(("map", x_["entity"]))
                _g = next((x_.get("_genre") for x_ in AIPLAN.values() if x_.get("_genre")), "")
                if _g in edit_style.PRESETS and str(style.get("edit_style", "auto")).strip().lower() == "auto":
                    style["edit_style"] = _g
        except Exception as _abe:
            AIPLAN = {}; log(f"   (AI plan skip: {_abe})", show=False)
    try:                                               # v3.16: Editing Style Library (vishay ke hisaab se pro niyam)
        edit_style.apply(style, [s_.get("script") or s_["text"] for s_ in sents], eng, LOCK, SCENES, log)
    except Exception as _ese:
        log(f"   (edit style skip: {_ese})", show=False)

    _LD_ON = yes(style.get("line_director", "nahi"))   # v7.2: default band (Scene Composer aane tak)   # v7.0 Line Director (Nitish/Dhruv jaisi parat)
    if _LD_ON:
        try:
            import line_director as _ldp
            _ldp.plan(sents, USER_HINT, keys, style)
        except Exception as _lde:
            _LD_ON = False; log(f"   (Line Director plan skip: {str(_lde)[:90]})")
    try:                                               # v7.2: footage quality ki seema (style.txt min_quality = 720)
        sources.MIN_SIDE.update(image=int(num(style, "min_quality", 0, 2160)) if style.get("min_quality") else 650,
                                video=int(num(style, "min_quality", 0, 2160)) if style.get("min_quality") else 700)
    except Exception:
        pass
    try:                                               # v7.0 ASLI PEHLE: ek video me AI photo ki seema
        import cloud_visuals as _cvcap                 # (style.txt: ai_photo_max = 2 ; Long default 6)
        _cvcap.ai_cap_reset(int(num(style, "ai_photo_max", 0, 40)) if style.get("ai_photo_max") else None)   # v7.2: purana (seema nahi)
        log(f"   🧭 AI photo seema: {_cvcap.AI_CAP['max'] if _cvcap.AI_CAP['max'] is not None else 'purana niyam (jahan asli na mile wahan AI)'}")
    except Exception as _cce:
        log(f"   (AI seema skip: {_cce})", show=False)
    plan = []      # (start, end, item)
    EDL_CUTS = []  # v3.6
    line_start = {}  # shot index -> sentence index (naye line ka pehla shot)
    credits = []
    spans = []
    for i, s in enumerate(sents):
        st = s["start"] if i else 0.0
        en = sents[i + 1]["start"] if i + 1 < len(sents) else total
        _eff_cut = min(float(cut or 2.0), 2.0) if not LONG else (2.4 if st < 15.0 else min(float(cut or 3.5), 3.5))
        k = max(1, int(-(-(en - st) // _eff_cut)))
        if i == 0 and en - st >= 2.0: k = max(k, 2)   # v4.31: hook + strict 2.0s Short pacing (BOTH AI & Stock!)
        _max_c = max(4, int(num(style, "line_max_clips", 1, 6))) if not LONG else int(num(style, "line_max_clips", 1, 6))
        spans.append((st, en, min(k, _max_c)))

    # v5.0 HYBRID DIRECTOR: AI mode + Stock mode ab ek hi system. Har ~2 sec beat ka ALAG shot plan (Gemini),
    # stock khoj har beat ki query se, phir har mili clip Gemini Vision se jaanch, khaali beat -> beat ka apna AI prompt.
    DIRECTOR_ON = yes(style.get("director", "haan"))
    DIRECTOR_REP = {}
    if DIRECTOR_ON:
        try:
            import director as _dir
            _dir_main = (LOCK or {}).get("main_subject") or (" ".join(topic_kw) if topic_kw else "")
            _dir.plan(sents, eng, spans, keys, main=_dir_main, long_mode=LONG)
            try:
                import visual_brain as _vb_dir
                _dir.inject(_vb_dir)
            except Exception:
                pass
        except Exception as _de:
            DIRECTOR_ON = False; log(f"   (director plan skip: {str(_de)[:100]})")

    # v2: 4 lines ek saath dhoondhta hai (pehle se ~3-4 guna tez)
    sources.PHOTO_MODE["v"] = style.get("photo", "kam")
    from concurrent.futures import ThreadPoolExecutor
    sources.CHECK["on"] = yes(style.get("footage_check", "haan"))
    if os.environ.get("VG_AVOID") and Path(os.environ["VG_AVOID"]).exists():     # v2.17c: dobara try – purani clips nahi
        sources._used.update(u for u in Path(os.environ["VG_AVOID"]).read_text(encoding="utf-8").split() if u)
    sources.GEM_FOOTAGE["on"] = yes(style.get("gemini_footage", "nahi"))
    # v3.15 FIX (15 Nov video: green-screen clip ka hara hatane pe sab gayab -> khaali sunset/baadal background):
    # default ab green screen clip NAHI lagti. style.txt: green_screen = key -> purana tareeka.
    sources.GREEN["mode"] = style.get("green_screen", "nahi")
    # v3.13 FIX (Bug A): CLIP (offline AI aankh) Gemini / footage_check se ALAG – sirf ai_aankh = nahi se band
    sources.AANKH["on"] = yes(style.get("ai_aankh", "haan"))     # v2.15: CLIP
    sources.VERIFY["on"] = yes(style.get("clip_jaanch", "haan"))        # v2.17: download ke baad 3 frame jaanch
    sources.AI_PHOTO["on"] = yes(style.get("ai_photo", "haan"))         # v2.17: sahi footage na mile -> AI photo
    sources.STRICT_SCORE["v"] = num(style, "footage_sakhti", 3, 10) if style.get("footage_sakhti") else 7.0
    if sources.AANKH["on"]:
        try:
            import aankh
            if not aankh.ready(): sources.AANKH["on"] = False
        except Exception as e:
            sources.AANKH["on"] = False; log(f"   (AI aankh band: {e})", show=False)
    sources.STRICT["on"] = yes(style.get("khali_line_pichhli_clip", "haan"))
    sources.brave_setup(keys)                          # v3.13: Brave (1-2 keys)
    VPICK = yes(style.get("visual_pick", "haan"))
    try:
        import visual_pick
        visual_pick.TRACE.clear(); visual_pick.USE.clear()
        visual_pick.SOCIAL["on"] = yes(style.get("social_clips", "haan"))      # v3.67: Twitter/X + Pinterest
        try:
            import social_visuals as _sv0
            _sv0.reset()
        except Exception:
            pass
        visual_pick.SCRIPT["all"] = " ".join([s_.get("script") or s_["text"] for s_ in sents] + list(eng))   # v3.17
        visual_pick.ON.update(on=VPICK, any_channel=yes(style.get("youtube_kisi_bhi_channel", "nahi")),
                              topic_yt=yes(style.get("youtube_topic_clips", "haan")),
                              n=int(num(style, "visual_kitne", 4, 20)) if style.get("visual_kitne") else 12,
                              video_bonus=float(num(style, "video_bonus", 0, 10)) / 100 if style.get("video_bonus") else 0.03)
        if VPICK:
            log(f"   🎯 visual picker: poori line padh ke {visual_pick.ON['n']} visual/line, video pehle"
                + (f", Brave keys: {len(sources.BRAVE_KEYS)}" if sources.BRAVE_KEYS else ", Brave key nahi"))
            _mn = (LOCK or {}).get("main_subject") or ""
            _fl = (FILM or {}).get("label", "") if FILM else ""
            visual_pick.TOPIC.update(lock=bool(yes(style.get("topic_lock", "haan")) and (
                (_mn and (LOCK or {}).get("main_type") in ("person", "brand")) or _fl)), main=_mn, film=_fl)
            if visual_pick.TOPIC["lock"]:
                log(f"   🔒 topic lock: video '{_mn or _fl}' ke baare me – random stock (anjaan log, janwar, baadal, "
                    f"abstract) nahi; sahi na mile to '{_mn or _fl}' ki apni official video ka naya hissa")
                if yes(style.get("subject_pool", "haan")):
                    try:
                        import subject_pool
                        subject_pool.build(_mn, _fl, keys, context=" ".join(list(eng) + list(topic_kw or [])))
                    except Exception as _spe:
                        log(f"   (subject pool skip: {_spe})", show=False)
            visual_pick.HINT.clear(); visual_pick.HINT.update(USER_HINT)   # v3.18
            if yes(style.get("line_brief", "haan")):          # v3.13 ADD-ON: AI poori line ka matlab -> search
                visual_pick.make_brief([s_.get("script") or s_["text"] for s_ in sents], eng, keys,
                                       (LOCK or {}).get("main_subject") or "", (FILM or {}).get("label", "") if FILM else "")
    except Exception as _vpe:
        VPICK = False; log(f"   (visual picker band: {_vpe})", show=False)
    done_n = [0]
    import threading as _thT
    _TIMES = {}; _TL = _thT.Lock()

    def _tadd(k, v):
        with _TL: _TIMES[k] = _TIMES.get(k, 0.0) + v

    def job(i):
        _hv_spec = HERMES_VISUALS.get(i)
        if _hv_spec and _hv_spec.get("url"):
            try:
                import hermes_visual_bridge as _hvb_j
                _hv_item = _hvb_j.fetch_hermes_visual(_hv_spec, i, work, style=style)
                if _hv_item:
                    log(f"   line {i+1}: 🎯 Hermes curated {_hv_item['kind']} ({_hv_item['src']})", show=False)
                    done_n[0] += 1
                    log(f"   visuals: {min(done_n[0], len(sents))}/{len(sents)} lines ✓")
                    return [_hv_item], ""
            except Exception as _hve:
                log(f"   (hermes visual skip line {i+1}: {str(_hve)[:80]})", show=False)
        if _hv_spec and (str(_hv_spec.get("kind") or "").lower() == "ai" or _hv_spec.get("ai")) and not USER_AI_HINT.get(i):
            USER_AI_HINT[i] = str(_hv_spec.get("ai") or _hv_spec.get("prompt") or _hv_spec.get("query") or eng[i]).strip()
        elif _hv_spec and _hv_spec.get("query") and not USER_HINT.get(i):
            USER_HINT[i] = _hv_spec["query"]
        if USER_AI_HINT.get(i) and yes(style.get("ai_visual_auto", "haan")):
            # v3.58: Explicit "|| AI: ..." hint -> skip slow stock search, route straight to cinematic AI scene!
            log(f"   line {i+1}: ✨ direct AI scene hint -> {USER_AI_HINT[i][:55]}", show=False)
            return [{"kind": "image", "path": "", "credit": "", "src": "pending_ai_hint", "score": 0.0}], ""
        extra = gq[i] if gq and i < len(gq) else None
        if VBRAIN is not None:                              # v3.66: is line ki category ke hisaab se AI aankh
            try:
                import aankh as _ak
                _ak.set_line_relax(VBRAIN.neg_relax(i))
            except Exception:
                pass
        if LOCK and i < len(LOCK["scenes"]):               # v3.2: kahani ke context wali query sabse pehle
            extra = [LOCK["scenes"][i]["query"]] + [q_ for q_ in (extra or []) if q_ != LOCK["scenes"][i]["query"]]
        if SHOTS and i < len(SHOTS):                        # v3.8: shot list (action / close-up / wide) aage
            extra = list(dict.fromkeys(SHOTS[i]["queries"] + list(extra or [])))[:6]
        if VBRAIN is not None:                              # v3.66: exact person/event queries, heuristics se pehle
            try:
                _bq = VBRAIN.queries(i)
                if _bq:
                    extra = list(dict.fromkeys(_bq[:3] + list(extra or [])))[:7]
            except Exception:
                pass
        if AIPLAN.get(i, {}).get("queries"):                # v3.16: aapke AI app ka plan SABSE pehle
            extra = list(dict.fromkeys(AIPLAN[i]["queries"] + list(extra or [])))[:7]
        if DIRECTOR_ON:                                     # v5.0: har beat ki apni query (director plan)
            try:
                import director as _dq
                _dqs = _dq.queries(i)
                if _dqs:
                    extra = list(dict.fromkeys(_dqs[:4] + list(extra or [])))[:8]
            except Exception:
                pass
        if USER_HINT.get(i):                                # v3.18: script ka '/' ya '||' hint – sabse pehle, AI se bhi pehle
            try:
                import visual_pick as _vh
                _ld = _vh.hint_ladder(USER_HINT[i])
            except Exception:
                _ld = [USER_HINT[i]]
            extra = list(dict.fromkeys(_ld + list(extra or [])))[:7]
        try:
            import visual_pick as _vq
            _vq.EXTRA_Q[i] = [q_ for q_ in ((gq[i] if gq and i < len(gq) else []) or []) if isinstance(q_, str)][:4]
        except Exception:
            pass
        _t_a = time.time()
        _light = bool(VPICK and yes(style.get("tez_khoj", "haan")))       # v3.78: same kaam 2 baar nahi
        r = sources.find_visuals(i, eng[i], topic_kw, spans[i][2], keys, extra_queries=extra,
                                 line=sents[i].get("script") or sents[i]["text"], light=_light)
        _tadd("1 asli/entity khoj", time.time() - _t_a)
        _yk = keys.get("YOUTUBE") or keys.get("YOUTUBEAPI") or keys.get("YOUTUBEAPIKEY")
        _cta = bool(LOCK and i < len(LOCK["scenes"]) and LOCK["scenes"][i].get("cta"))
        if FILM and not _cta and isinstance(r, tuple) and isinstance(r[0], list):   # v3.13b: key na ho to yt-dlp
            try:                                       # v3.6: film ki line -> uske official trailer ka hissa sabse pehle
                import yt_clips
                _kw = [q_ for q_ in (extra or []) if isinstance(q_, str)][:3]
                _sp = SHOTS[i] if SHOTS and i < len(SHOTS) else {}
                _fc = yt_clips.film_clip(FILM, _yk, _kw, verify_text=_sp.get("verify", ""), avoid=_sp.get("rivals", ()))
                if _fc:
                    r = ([dict(c_, entity=FILM["label"], src=f"film trailer: {FILM['label']}") for c_ in _fc] + r[0], r[1])
            except Exception as _fe:
                log(f"   (film trailer clip skip: {_fe})", show=False)
        if VPICK and isinstance(r, tuple) and not (LOCK and i < len(LOCK["scenes"]) and LOCK["scenes"][i].get("cta")):
            _t_b = time.time()
            try:                                       # v3.13: POORI LINE se 10-12 visual -> score -> video pehle
                import visual_pick
                r = visual_pick.improve(i, r, eng[i], sents[i].get("script") or sents[i]["text"], keys, spans[i][2],
                                        LOCK, FILM, SHOTS[i] if SHOTS and i < len(SHOTS) else None)
                r = (sources.green_fix(r[0], i, topic_kw, keys, eng[i]), r[1])
            except Exception as _ve:
                log(f"   (visual picker skip line {i+1}: {str(_ve)[:120]})", show=False)
            _tadd("2 visual picker (khoj+CLIP)", time.time() - _t_b)
        if _light and isinstance(r, tuple) and not r[0]:
            _t_c = time.time()                        # v3.78: picker se kuch nahi -> purani poori khoj (backup)
            r = sources.find_visuals(i, eng[i], topic_kw, spans[i][2], keys, extra_queries=extra,
                                     line=sents[i].get("script") or sents[i]["text"], light=False)
            _tadd("3 backup poori khoj", time.time() - _t_c)
        try:
            import hermes_visual_bridge as _hvb_pf
            _cands = r[0] if isinstance(r, tuple) and isinstance(r[0], list) else []
            _has_vid = any((c_.get("kind") == "video" and c_.get("path")) for c_ in _cands)
            _has_good_img = any((c_.get("kind") == "image" and c_.get("path") and float(c_.get("score") or 0) >= 0.24) for c_ in _cands)
            if not _has_vid and not _has_good_img and _hvb_pf.pinterest_first_enabled(style):
                _pq = USER_HINT.get(i) or (extra[0] if extra else "") or (eng[i] if i < len(eng) else "")
                _pin = _hvb_pf.pinterest_fallback_search(_pq, i, work, style=style)
                if _pin:
                    r = ([_pin] + list(_cands), r[1] if isinstance(r, tuple) and len(r) > 1 else "")
                    log(f"   line {i+1}: 📌 Pinterest HD fallback added", show=False)
        except Exception:
            pass
        done_n[0] += 1
        log(f"   visuals: {min(done_n[0], len(sents))}/{len(sents)} lines ✓")      # v2.6: progress, taaki ruka hua na lage
        return r
    # v2.8: aapki apni footage (Telegram / Drive) pehle
    user_assign = {}
    if os.environ.get("VG_FOOTAGE"):
        try:
            import footage
            user_assign = footage.assign(os.environ["VG_FOOTAGE"], [s.get("script") or s["text"] for s in sents],
                                         os.environ.get("VG_NOTES", ""), keys.get("GEMINI"), work)
        except Exception as e:
            log(f"   (aapki footage nahi lag payi: {e})")
    prev_items = {int(k): v for k, v in ((PREV or {}).get("items") or {}).items()} if PREV else {}
    redo = set(range(len(sents))) if FB and FB["all_footage"] else set(FB["bad_lines"]) if FB else set()
    if FB:
        for i, its in prev_items.items():            # purani (galat) clips dobara nahi aayengi
            if i in redo:
                for it in its:
                    if it.get("url"): sources._used.add(it["url"])
    face_lines = set()
    if FACE:
        want = style.get("chehra_lines", "shuru,twist,aakhir")
        if "shuru" in want: face_lines.add(0)
        if "aakhir" in want: face_lines.add(len(sents) - 1)
        if "twist" in want:
            for i, s in enumerate(sents):
                if 0 < i < len(sents) - 1 and re.search(r"(लेकिन|सोचो|इमैजिन|असली)", s.get("script") or s["text"]):
                    face_lines.add(i); break

    def job2(i):
        txt_i = (sents[i].get("script") or sents[i]["text"]).lower()
        try:                                           # v8.3: V-Editor me pakka kiya -> wahi, kuch aur nahi
            import veditor_runner as _vpr
            if _vpr.locked(i):
                _its = _vpr.materialize(i, sents[i].get("script") or sents[i]["text"], spans[i], W, H, style, keys,
                                        work, fps=render.FPS)
                if _its:
                    return (_its, [])
                log(f"   ⚠️ line {i+1}: V-Editor ke visual download nahi hue – auto visual lagega")
        except Exception as _vpe2:
            log(f"   ⚠️ line {i+1}: V-Editor visual fail ({str(_vpe2)[:80]}) – auto visual lagega")
        if i == len(sents) - 1 and i > 0 and i not in user_assign and re.search(r"(फॉलो|फोलो|सब्सक्राइब|subscribe|follow)", txt_i):
            return ([], [])       # v2.17c: aakhri "follow" line – pichhli achhi clip + ek hi subscribe button (stock nahi)
        if i in face_lines:
            return ([{"kind": "video", "path": Path(FACE), "credit": "", "src": "chehra", "face": True}], [])
        if i in user_assign:
            its = [{"kind": "video" if Path(p).suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp") else "image",
                    "path": Path(p), "credit": "", "src": "aapki footage"} for p in user_assign[i]]
            return (its, [])
        if i in prev_items and i not in redo:
            its = [dict(it, path=Path(it["path"])) for it in prev_items[i] if Path(it["path"]).exists()]
            if its: return (its, [])
        if yes(style.get("multi_desh_map", "nahi" if yes(style.get("map_sirf_tag", "haan")) else "haan")) and i not in face_lines:   # v8.4.1: 3+ desh -> duniya ka naksha + teer
            try:
                from cine import multi_route as _mr
                _cn = _mr.countries_in(str(sents[i].get("script") or sents[i]["text"] or ""), eng[i] if i < len(eng) else "")
                if len(_cn) >= 3:
                    _st_i, _en_i = spans[i][0], spans[i][1]
                    _out_mr = work / "shots" / f"mroute_{i:02d}.mp4"
                    if _mr.render(_cn, max(1.8, _en_i - _st_i), _out_mr, W, H, style, fps=render.FPS,
                                  times=_mr.word_times(sents[i], _cn, _st_i)):
                        log(f"   🗺 line {i+1}: duniya ka naksha + teer – {' → '.join(_cn)}")
                        return ([{"kind": "video", "path": _out_mr, "credit": "Map: Natural Earth", "src": "map multi",
                                  "whole": True, "ss": 0.0}], [])
            except Exception as _mre:
                log(f"   (multi desh map skip: {str(_mre)[:70]})", show=False)
        _geo_ok = bool(re.search(r"(बॉर्डर|सीमा|देश|महाद्वीप|सफर|यात्रा|किलोमीटर|नक्शा|राज्य|शहर|नदी|पहाड़|समुद्र|रास्ता|"
                                 r"border|country|continent|route|journey|km|map|ocean|river|city|state)",
                                 str(sents[i].get("script") or sents[i]["text"] or ""), re.I))
        if SB and i < len(SB) and SB[i].get("graphic") == "map" and SB[i].get("place") and i not in user_assign \
                and i not in face_lines and yes(style.get("map", "haan")) and not DIRECTOR_ON:   # v5.2: Director khud tay karta hai
            _pl_name = str((SB[i]["place"] or {}).get("name") or "").strip().lower()
            _can_cmap = False
            with _fx_map_lock:
                if _fx_map_state["count"] < _fx_map_max and (_pl_name not in _fx_map_state["places"]) and (i - _fx_map_state["last_i"]) >= 6:
                    _can_cmap = True
            if _can_cmap:
                try:                               # v3.1 + v4.23: shares global map cap with [map:] (max 1 Short / 2 Long!)
                    from cine import mapanim
                    mout = work / "shots" / f"cmap_{i:02d}.mp4"
                    dur_m = max(1.6, spans[i][1] - spans[i][0])  # v8.5 exact span (no end cut)
                    _pn = str((SB[i]["place"] or {}).get("name") or "")      # v5.2: pehle asli satellite (Google Earth jaisa)
                    if not (_pn and fx.map_clip(_pn, _pn, dur_m, mout, W, H, style, work, fps=render.FPS)):
                        mapanim.render(SB[i]["place"], dur_m, mout, W, H, style,
                                       BIBLE["palette"] if (BIBLE and BIBLE.get("palette")) else mapanim._default_pal(), fps=render.FPS)
                    with _fx_map_lock:
                        _fx_map_state["count"] += 1
                        if _pl_name: _fx_map_state["places"].add(_pl_name)
                        _fx_map_state["last_i"] = i
                    log(f"   line {i+1}: 3D map – {SB[i]['place'].get('name')}")
                    return ([{"kind": "video", "path": mout, "credit": "Map data: OpenStreetMap / Natural Earth",
                              "src": "map", "whole": True, "ss": 0.0}], [])
                except Exception as e:
                    log(f"   (map line {i+1} skip: {e})", show=False)
        if blender_first(i):
            log(f"   line {i+1}: 3D Blender scene pehle ({SCENES[i]['blender_template']}) – footage nahi dhoondh raha")
            return ([], [])
        r = fx_line(i)
        if r:
            return r
        if VMODE_AI or DIRECTOR_ON:
            # v4.31 UNLOCKED AI CINEMATIC DOCUMENTARY MODE (Default ON):
            # - ONLY named real celebrities/people (face_lines or explicit person in RAW_PLAN) use real Wikimedia portraits.
            # - EVERY other line (including real:true factual lines!) generates ultra-realistic 35mm AI beats every ~2.0s!
            # v4.34 SMART 50/50 HYBRID (Real HD Video + 35mm Realistic AI):
            # - Named real person/celebrity -> real Wikimedia portrait via job(i)
            # - Subscribe/Comment CTA line -> clean main-topic hero visual (NEVER AI 'ubscribe' or Chinese phone!)
            # - Strong real HD video clip (score >= 0.265) -> put REAL VIDEO on Beat 1 + 35mm AI on Beat 2/3!
            # - Otherwise -> 2-4 distinct candid 35mm AI beats (every ~2.0s in Shorts, 2.4s/4.0s in Longs)
            _rp_m = (sources.RAW_PLAN.get(i) or {})
            _has_named_person = (i in face_lines) or bool(str(_rp_m.get("person") or "").strip())
            _line_hi_raw = str(lines[i] if i < len(lines) else "")
            _is_cta_line = (i >= max(1, len(lines) - 2)) and bool(re.search(r"(सब्सक्राइब|कमेंट|फॉलो|subscribe|comment|follow|अगली वीडियो)", _line_hi_raw, re.I))
            if not _has_named_person:
                try:
                    import cloud_visuals as _cv_ai
                    _real_vids = []
                    # Layer 2 (v4.35): Auto 30fps Detailed Moving Hindi/Hinglish Explainer on key rule/law/process/comparison lines!
                    _exp_cap = 5 if LONG else 2
                    _exp_cap = 0 if DIRECTOR_ON else (3 if LONG else 1)   # v5.3: Director khud "explain" beat banata hai
                    with _fx_map_lock:
                        _exp_cnt = getattr(main, "_auto_exp_cnt", 0)
                        _exp_last = getattr(main, "_auto_exp_last", -9)
                    _is_explain_worthy = (
                        not _is_cta_line and not USER_AI_HINT.get(i)
                        and _exp_cnt < _exp_cap and (i - _exp_last) >= 3
                        and 1 <= i <= max(1, len(lines) - 2)
                        and bool(re.search(r"(नियम|कानून|जुर्माना|लाइसेंस|डिस्क्लेमर|प्रतिशत|गणित|तरीका|वजह|कैसे|तुलना|फायदा|बचत|रद्द|सिस्टम|प्रक्रिया|rule|law|fine|license|tax|gst|how|percent|compare)", _line_hi_raw, re.I))
                    )
                    if _is_explain_worthy and yes(style.get("ai_explainer", "haan")):
                        try:
                            from cine import ai_explainer as _aie
                            _ex_dur = max(2.2, float(sents[i]["end"]) - float(sents[i]["start"])) if i < len(sents) else 4.0
                            _ex_out = work / "shots" / f"auto_explain_{i:02d}.mp4"
                            _ex_desc = str(_rp_m.get("action") or _rp_m.get("subject") or (eng[i] if i < len(eng) else _line_hi_raw))
                            if DIRECTOR_ON:
                                try:
                                    import director as _dex
                                    _bt = _dex.beat_texts(i)
                                    if _bt:
                                        _ex_desc = f"{eng[i] if i < len(eng) else ''} | visuals: " + "; ".join(_bt)
                                except Exception:
                                    pass
                            with _fx_map_lock:             # v5.0: doosra thread same samay pe counter na tode
                                if getattr(main, "_auto_exp_cnt", 0) >= _exp_cap:
                                    raise RuntimeError("explainer limit")
                                main._auto_exp_cnt = getattr(main, "_auto_exp_cnt", 0) + 1
                                main._auto_exp_last = i
                            # v5.0 FIX: pehle "render_ai_explainer" bulaya jaata tha – ye function hai hi nahi (asli naam
                            # render_explainer) -> v4.35 ka Auto Explainer kabhi chala hi nahi, error chhupa rehta tha.
                            if _aie.render_explainer(_ex_desc, _line_hi_raw, _ex_dur, _ex_out, W, H, style, keys, fps=render.FPS):
                                log(f"   ✨ line {i+1}: Auto 30fps Detailed Moving Explainer ready ✓")
                                return ([{"kind": "video", "path": _ex_out, "credit": "", "src": "ai explainer", "whole": True, "ss": 0.0}], [])
                        except Exception as _aee:
                            log(f"   (auto explainer skip line {i+1}: {str(_aee)[:60]})", show=False)

                    if DIRECTOR_ON:
                        return job(i)        # v5.0: Director baad me har beat jaanch ke stock / AI tay karega
                    # Layer 1 (v4.35): Check strong relevant REAL MOVING HD VIDEO on EVERY line (videos first, images only when no strong video!)
                    if not USER_AI_HINT.get(i):
                        try:
                            _j_its, _j_rej = job(i)
                            _real_vids = [x for x in (_j_its or []) if x.get("kind") == "video" and float(x.get("score") or 0) >= 0.255]
                        except Exception:
                            _real_vids = []
                    _h_clean = re.sub(r"^AI\s*:\s*", "", str(hints[i] if i < len(hints) else "") or "", flags=re.I).strip()
                    _u_parts = [str(_rp_m.get(k_) or "").strip() for k_ in ("subject", "action", "place") if _rp_m.get(k_)]
                    _u_desc = ", ".join(_u_parts)
                    _en_line = str(eng[i] if i < len(eng) and eng[i] else "")
                    if _is_cta_line:
                        _scene_prompt = f"cinematic wide golden-hour documentary hero shot of {_clean_title(title, 'Indian documentary subject')}, real-world outdoor scene"
                    else:
                        _scene_prompt = _h_clean or _u_desc or _en_line or _line_hi_raw
                        if _u_desc and _h_clean and len(_h_clean.split()) <= 6:
                            _scene_prompt = f"{_h_clean}, {_u_desc}"
                    _line_st = float(sents[i]["start"]) if i < len(sents) else 0.0
                    _line_dur = max(0.0, float(sents[i]["end"]) - _line_st) if i < len(sents) else 0.0
                    _beat_step = 2.0 if not LONG else (2.4 if _line_st < 15.0 else 3.5)
                    _need_beats = max(1, min(4, int(-(-_line_dur // _beat_step)))) if _line_dur > 0 else 1
                    _angles = [
                        f"wide candid documentary shot, {_scene_prompt}",
                        f"medium close-up focusing on real-life action and texture, {_scene_prompt}",
                        f"natural candid close-up perspective in authentic daylight, {_scene_prompt}",
                        f"atmospheric side-angle documentary detail shot, {_scene_prompt}",
                    ]
                    _hybrid_list = []
                    if _real_vids:
                        _hybrid_list.append(_real_vids[0])
                    _ai_needed = max(0, _need_beats - len(_hybrid_list))
                    for _bi in range(_ai_needed):
                        _ap = _cv_ai.generate_scene_image(
                            _angles[(_bi + len(_hybrid_list)) % len(_angles)], work / "ai_visuals",
                            topic=_clean_title(title, ""), W=W, H=H, keys=keys, variation=(i * 7 + _bi + 1)
                        )
                        if _ap and Path(_ap).exists():
                            _hybrid_list.append({"kind": "image", "path": Path(_ap), "credit": "",
                                                 "src": "cloud flux (AI Cinematic)", "fullbleed": True, "score": 0.36})
                        else:
                            break
                    if _hybrid_list:
                        _tag_h = "Hybrid Video+AI" if _real_vids else "AI Cinematic 35mm"
                        log(f"   🎬 line {i+1}: {_tag_h} ready ({len(_hybrid_list)} shots, ~{_beat_step:.1f}s pace) ✓")
                        return (_hybrid_list, [])
                except Exception as _vme:
                    log(f"   (vmode ai fallback to stock on line {i+1}: {str(_vme)[:60]})", show=False)
        return job(i)
    import threading as _th
    _BF = {"n": 0, "lock": _th.Lock()}
    try:
        from cine import blender_engine as _be
        _BL_OK = bool(_be.find_blender() or os.environ.get("VG_BPY_PYTHON"))
    except Exception:
        _BL_OK = False

    def blender_first(i):
        """v3.1: kab Blender 3D footage se PEHLE:  auto = number/stat wali line (3D chart, max 2)  |
        haan = science/space/ocean/tech/number lines (max blender_max). Naam wali (insaan/brand) line pe kabhi nahi."""
        mode = (style.get("blender3d") or "nahi").strip().lower()
        if not _BL_OK or mode != "haan" or not SCENES or i >= len(SCENES):   # v3.4: 3D sirf "haan" pe
            return False
        sc = SCENES[i]; tpl = sc.get("blender_template")
        if not tpl or tpl == "abstract" or sources.WHO.get(i) or i in user_assign or i in face_lines:
            return False
        if mode == "haan":
            ok = sc.get("domain") in ("space", "ocean", "biology", "science", "technology", "geography") or tpl == "infographic"
            lim = int(num(style, "blender_max", 0, 20)) if style.get("blender_max") else 4
        else:
            ok = tpl == "infographic" and bool(re.search(r"[0-9०-९]", sents[i].get("script") or sents[i]["text"])); lim = 2
        if not ok: return False
        with _BF["lock"]:
            if _BF["n"] >= lim: return False
            _BF["n"] += 1
        return True
    import fx
    PRO = yes(style.get("pro_effects", "haan"))
    def _safe_trim(txt, limit):
        t_s = re.sub(r"\s+", " ", str(txt or "")).strip()
        if len(t_s) <= limit:
            return t_s
        cut = t_s[:limit].rsplit(" ", 1)[0].strip(" ,.;:-—|")
        return cut if len(cut) >= max(8, limit // 2) else t_s[:limit].strip()

    # v4.30: AI Cinematic Documentary Mode is DEFAULT ON! (Only switches to Stock Mode if user tapped /vmode stock -> "vmode_stock")
    VMODE_AI = True
    try:
        _sf = Path(__file__).resolve().parent.parent / "seekha" / "aapki_settings.json"
        if _sf.exists():
            _sd = json.loads(_sf.read_text(encoding="utf-8", errors="ignore") or "[]")
            if isinstance(_sd, list):
                VMODE_AI = ("vmode_stock" not in _sd)
            elif isinstance(_sd, dict):
                VMODE_AI = not bool(_sd.get("vmode_stock"))
    except Exception:
        VMODE_AI = True
    if DIRECTOR_ON:
        log("   🎬 Visual Mode: v5.0 HYBRID DIRECTOR (asli video + AI – har beat Gemini Vision se jaancha hua, ek hi try)")
    elif VMODE_AI:
        log("   🎬 Visual Mode: AI Cinematic Documentary (v4.30 Default ON — 100% Script-Matched 35mm AI + Fast Cuts!)")
    else:
        log("   🔎 Visual Mode: Purana Stock Search (/vmode stock active)")
    _fx_map_lock = _th.Lock()
    _fx_map_state = {"count": 0, "places": set(), "last_i": -99}
    _map_cutout_state = {"count": 0}
    try:
        _fx_map_max = int(float(style.get("auto_map", 2 if LONG else 1) or (2 if LONG else 1)))
    except Exception:
        _fx_map_max = 2 if LONG else 1
    if yes(style.get("map_sirf_tag", "haan")):
        _fx_map_max = 0      # v9.1: naksha SIRF jahan script me [map:] / [route:] likha – apne-aap map band
    def places_resolve_country(nm):
        try:
            from cine import places as _pl, multi_route as _mr3
            c = _mr3.countries_in(nm, nm)
            if c:
                return c[0]
            r = _pl.resolve(nm)
            return (r or {}).get("country") or None
        except Exception:
            return None

    def fx_line(i):
        """v2.15 + v4.18: [explain:] / [route:] / [map:] (hard capped) / [news:] (realistic broadsheet)."""
        if not PRO: return None
        _fxl = sorted(FX.get(i, []), key=lambda nv: 0 if nv[0] in ("chart", "pie", "trend", "timeline", "quote") else 1)
        for name, val in _fxl:                     # v8.4.1: aapke likhe chart/pie/trend tag AI explainer se pehle
            dur = max(1.6, spans[i][1] - spans[i][0])
            if name == "explain" and val and yes(style.get("ai_explainer", "haan")):
                try:
                    from cine import ai_explainer as _aiexp
                    out = work / "shots" / f"explain_{i:02d}.mp4"
                    log(f"   ✨ line {i+1}: dynamic AI 30fps explainer bana raha hoon – {val.strip()[:55]}")
                    if _aiexp.render_explainer(val.strip(), lines[i] if i < len(lines) else "", dur, out, W, H, style, keys):
                        return ([{"kind": "video", "path": out, "credit": "", "src": "ai explainer", "whole": True, "ss": 0.0}], [])
                except Exception as _ae:
                    log(f"   (ai explainer fallback: {str(_ae)[:70]})", show=False)
            if (name == "route" or (name == "map" and ("->" in val or "→" in val))) and val and yes(style.get("map", "haan")):
                try:                                   # v8.4.1: A -> B -> C (2+ teer) = duniya ka naksha, desh bolte hi teer
                    _stops = [x_.strip() for x_ in re.split(r"->|→", val.split("|")[0]) if x_.strip()]
                    if len(_stops) >= 3:
                        from cine import multi_route as _mr2
                        _cn2 = []
                        for x_ in _stops:
                            _r = places_resolve_country(x_)
                            if _r and _r not in _cn2:
                                _cn2.append(_r)
                        if len(_cn2) >= 3:
                            _o2 = work / "shots" / f"mroute_{i:02d}.mp4"
                            if _mr2.render(_cn2, dur, _o2, W, H, style, fps=render.FPS,
                                           times=_mr2.word_times(sents[i], _cn2, spans[i][0])):
                                return ([{"kind": "video", "path": _o2, "credit": "", "src": "map multi", "whole": True, "ss": 0.0}], [])
                except Exception as _mre2:
                    log(f"   (multi route skip: {str(_mre2)[:60]})", show=False)
                try:                                   # v8.9: line me 3+ desh (Singapore jaisa chhota bhi) -> hamesha multi_route
                    from cine import multi_route as _mr4
                    _cn4 = _mr4.countries_in(str(sents[i].get("script") or sents[i]["text"] or ""), eng[i] if i < len(eng) else "")
                    for x_ in [x_.strip() for x_ in re.split(r"->|→", val.split("|")[0]) if x_.strip()]:
                        _r4 = places_resolve_country(x_)
                        if _r4 and _r4 not in _cn4:
                            _cn4.append(_r4)
                    if len(_cn4) >= 3:
                        _o4 = work / "shots" / f"mroute_{i:02d}.mp4"
                        if _mr4.render(_cn4, dur, _o4, W, H, style, fps=render.FPS,
                                       times=_mr4.word_times(sents[i], _cn4, spans[i][0])):
                            log(f"   🗺 line {i+1}: {len(_cn4)} desh -> multi route ({' → '.join(_cn4)})")
                            return ([{"kind": "video", "path": _o4, "credit": "", "src": "map multi", "whole": True, "ss": 0.0}], [])
                except Exception as _mre4:
                    log(f"   (v8.9 multi route skip: {str(_mre4)[:60]})", show=False)
                try:
                    from cine import route_map as _rmap
                    out = work / "shots" / f"route_{i:02d}.mp4"
                    log(f"   line {i+1}: satellite route map bana raha hoon – {val.strip()[:55]}")
                    if _rmap.render_route(val.strip(), dur, out, W, H, style, BIBLE["palette"] if BIBLE else {}):
                        return ([{"kind": "video", "path": out, "credit": "", "src": "map", "whole": True, "ss": 0.0}], [])
                except Exception as _re:
                    log(f"   (route map fallback: {str(_re)[:70]})", show=False)
            if name == "map" and val and yes(style.get("map", "haan")):
                _m_line_hi = str(lines[i] if i < len(lines) else "")
                # v8.9.4 FIX: fx.parse_tags() already stripped [map: ...] into marks -> always honor explicit [map:] tag!
                _explicit_map_tag = True
                place, _, lab = val.partition("|")
                _pk = place.split(",")[-1].strip().lower() or place.strip().lower()
                with _fx_map_lock:
                    _skip_fxm = (not _explicit_map_tag) and (_fx_map_state["count"] >= _fx_map_max or _pk in _fx_map_state["places"] or (i - _fx_map_state["last_i"]) < 6)
                if _skip_fxm:
                    log(f"   line {i+1}: map limit/repeat skip ({place.strip()}) -> asli footage chalegi", show=False)
                    continue
                out = work / "shots" / f"map_{i:02d}.mp4"
                log(f"   line {i+1}: map bana raha hoon – {place.strip()}")
                _mok = False
                try:                                   # v8.9: line me subject (UPI / 4G / Data / Modi / ISRO) -> map ke upar icon popup
                    import v89_guard as _v89m
                    _p_parts = [x_.strip() for x_ in place.split(",") if x_.strip()]
                    # v9.2: "Rajasthan, India" = EK jagah (desh ke andar), 2 desh ka raasta nahi. Pehle ye India par
                    # khatam hone wala raasta ban jaata tha – Rajasthan tak zoom hi nahi hota tha.
                    if len(_p_parts) >= 2:
                        try:
                            from cine import places as _plh
                            _r0 = _plh.resolve(_p_parts[0]) or {}
                            _last_c = places_resolve_country(_p_parts[-1])
                            if (_r0.get("country") and _last_c and str(_r0.get("country")).lower() == str(_last_c).lower()
                                    and _p_parts[0].lower() != str(_last_c).lower()):
                                _p_parts = [_p_parts[0]]
                        except Exception:
                            pass
                    _real_cut_p = None
                    _real_q, _real_lab = _v89m.map_real_subject(_m_line_hi + " " + (eng[i] if i < len(eng) else ""))
                    # v9.1: [map: United States | Donald Trump] -> desh ka naksha, phir wahin se Trump ki ASLI photo nikle
                    if lab.strip() and re.search(r"[A-Za-z]{3,}", lab) and not places_resolve_country(lab.strip()):
                        _real_q, _real_lab = lab.strip(), lab.strip().upper()[:28]
                    if not _real_q:
                        try:                            # line me bada naam (person) ho to wahi cutout
                            import entity_rules as _ERmp
                            _pp = (_ERmp.entities(eng[i] if i < len(eng) else "") or {}).get("person") or []
                            if _pp:
                                _real_q, _real_lab = _pp[0], _pp[0].upper()[:28]
                        except Exception:
                            pass
                    if _real_q and yes(style.get("map_real_cutout", "haan")) and yes(style.get("fly_to_map", "haan")) and _map_cutout_state["count"] < int(num(style, "map_real_cutout_max", 2, 10)):
                        try:
                            import director as _dir_mc
                            _mc_res = _dir_mc._fetch_real_subject_photos(_real_q, keys, max_n=1)
                            if _mc_res and _mc_res[0].get("path") and Path(_mc_res[0]["path"]).exists():
                                _real_cut_p = str(_mc_res[0]["path"])
                        except Exception as _mce:
                            log(f"   (map real cutout skip: {str(_mce)[:60]})", show=False)
                    if len(_p_parts) >= 2 and all(places_resolve_country(x_) for x_ in _p_parts) and yes(style.get("fly_to_map", "haan")):
                        from cine import map_fly as _mfy2
                        _stops_m = [{"name": x_, "label": x_.upper()} for x_ in _p_parts[:5]]
                        if _real_cut_p:
                            _stops_m[-1]["cutout"] = _real_cut_p
                            _stops_m[-1]["sub"] = _real_lab
                        _mok = bool(_mfy2.render_fly_to(_stops_m, dur, out, W, H, style, fps=render.FPS, india_mode=False))
                        if _mok and _real_cut_p:
                            with _fx_map_lock:
                                _map_cutout_state["count"] += 1
                    if not _mok and _real_cut_p and yes(style.get("fly_to_map", "haan")):
                        from cine import map_fly as _mfy2
                        _p_nm2 = _p_parts[0] if _p_parts else place.strip()
                        _ind2 = bool(places_resolve_country(_p_nm2) in (None, "India")) and _p_nm2.lower() not in ("india", "bharat")
                        _mok = bool(_mfy2.render_fly_to([{"name": _p_nm2, "label": (lab.strip() or _p_nm2).upper(),
                                                          "sub": _real_lab, "cutout": _real_cut_p}],
                                                        dur, out, W, H, style, fps=render.FPS, india_mode=_ind2))
                        if _mok:
                            with _fx_map_lock:
                                _map_cutout_state["count"] += 1
                            log(f"   🗺 line {i+1}: map + REAL cutout – {_p_nm2} • {_real_lab}")
                    if not _mok:
                        _ms_lab, _ms_ic = _v89m.map_subject(_m_line_hi + " " + (eng[i] if i < len(eng) else ""))
                        if _ms_lab and _v89m.sw("map_subject_popup", style) and yes(style.get("fly_to_map", "haan")):
                            from cine import map_fly as _mfy2
                            _p_nm2 = _p_parts[0] if _p_parts else place.strip()
                            _ic_p = _v89m.make_icon(_ms_ic, work / "shots" / f"mapicon_{i:02d}.png")
                            _ind2 = bool(places_resolve_country(_p_nm2) in (None, "India")) and _p_nm2.lower() not in ("india", "bharat")
                            _mok = bool(_mfy2.render_fly_to([{"name": _p_nm2, "label": (lab.strip() or _p_nm2).upper(), "sub": _ms_lab,
                                                              "cutout": str(_ic_p) if _ic_p else None}],
                                                            dur, out, W, H, style, fps=render.FPS, india_mode=_ind2))
                        if _mok:
                            log(f"   🗺 line {i+1}: map + subject popup – {_p_nm2} • {_ms_lab}")
                except Exception as _v89me:
                    log(f"   (v8.9 map popup skip: {str(_v89me)[:60]})", show=False)
                    _mok = False
                if not _mok and yes(style.get("fly_to_map", "haan")):
                    try:                               # v9.2: bharat ka rajya/shehar -> apna offline naksha, wahi jagah chamke
                        from cine import places as _plq, map_fly as _mfq
                        _p0 = place.split(",")[0].strip()
                        _rq = _plq.resolve(_p0) or {}
                        if str(_rq.get("country") or "") == "India" and _rq.get("kind") in ("state", "city"):
                            _mok = bool(_mfq.render_fly_to([{"name": _p0, "label": (lab.strip() or _p0).upper()}],
                                                           dur, out, W, H, style, fps=render.FPS, india_mode=True))
                    except Exception as _mqe:
                        log(f"   (india map skip: {str(_mqe)[:60]})", show=False)
                if not _mok:
                    _mok = fx.map_clip(place.strip(), lab.strip() or place.split(",")[0].strip(), dur, out, W, H, style, work)
                if not _mok and yes(style.get("fly_to_map", "haan")):           # v8.9: Fly-To Map + Cutout Popup support
                    try:
                        from cine import map_fly as _mfy
                        _p_nm = place.split(",")[0].strip()
                        _sub_m = ""
                        if re.search(r"इंटरनेट|internet|4जी|5जी|टावर|tower|नेटवर्क", _m_line_hi, re.I): _sub_m = "INTERNET & 4G/5G"
                        elif re.search(r"मोदी|modi", _m_line_hi, re.I): _sub_m = "NARENDRA MODI"
                        elif re.search(r"डेटा|data", _m_line_hi, re.I): _sub_m = "GLOBAL DATA HUB"
                        elif re.search(r"राफेल|rafale|सेना|army", _m_line_hi, re.I): _sub_m = "DEFENCE DEPLOYMENT"
                        if _sub_m:
                            _ind_m = _p_nm.lower() in ("gujarat", "ladakh", "delhi", "new delhi", "rajasthan", "jaipur", "mumbai", "maharashtra", "punjab", "kashmir", "kerala", "tamil nadu", "uttar pradesh", "madhya pradesh", "bihar", "assam", "bengal", "karnataka", "goa")
                            _mok = bool(_mfy.render_fly_to([{"name": _p_nm, "label": _p_nm.upper(), "sub": _sub_m}], dur, out, W, H, style, fps=render.FPS, india_mode=_ind_m))
                    except Exception:
                        _mok = False
                if not _mok and yes(style.get("map_3d_fallback", "haan")):      # v8.3.2: internet/satellite fail -> 3D map
                    try:
                        from cine import mapanim as _ma3
                        _mok = _ma3.render_name(place.split(",")[0].strip(), dur, out, W, H, style,
                                                BIBLE["palette"] if BIBLE else None, label=(lab.strip() or None))
                        if _mok:
                            log(f"   line {i+1}: satellite nahi mila -> 3D map ({place.strip()})")
                    except Exception:
                        _mok = False
                if _mok:
                    with _fx_map_lock:
                        _fx_map_state["count"] += 1
                        _fx_map_state["places"].add(_pk)
                        _fx_map_state["last_i"] = i
                    return ([{"kind": "video", "path": out, "credit": "", "src": "map", "whole": True, "ss": 0.0}], [])
            if name in ("chart", "pie", "trend", "timeline", "quote") and val and yes(style.get("mograph", "haan")):
                try:                                   # v8.3.2: animated chart / timeline / quote card
                    from cine import mograph as _mg
                    out = work / "shots" / f"mg_{name}_{i:02d}.mp4"
                    _acc = None
                    try:
                        _acc = tuple(BIBLE["palette"]["accent"]) if BIBLE and BIBLE.get("palette") else None
                    except Exception:
                        _acc = None
                    _ttl = ""
                    if name in ("chart", "pie", "trend", "timeline"):
                        _ttl = _safe_trim(str(lines[i] if i < len(lines) else ""), 34) if yes(style.get("mograph_title", "haan")) else ""
                    if _mg.render(name, val, dur, out, W, H, style, fps=render.FPS, title=_ttl, acc=_acc):
                        log(f"   📊 line {i+1}: {name} graphic bana")
                        return ([{"kind": "video", "path": out, "credit": "", "src": "mograph", "whole": True, "ss": 0.0}], [])
                    log(f"   (line {i+1}: [{name}:] samajh nahi aaya – asli footage)", show=False)
                except Exception as _mge:
                    log(f"   (mograph skip: {str(_mge)[:70]})", show=False)
            if name == "tweet" and val and yes(style.get("news_card", "haan")):
                _tp = [x.strip() for x in val.split("|")]
                _t_auth = _tp[0] if len(_tp) >= 1 and _tp[0] else "Official Post"
                _t_hnd = _tp[1] if len(_tp) >= 3 else ("@" + re.sub(r"[^a-zA-Z0-9_]", "", _t_auth.lower())[:18])
                _t_body = _tp[2] if len(_tp) >= 3 else (_tp[1] if len(_tp) == 2 else (lines[i] if i < len(lines) else val))
                out = work / "shots" / f"tweet_{i:02d}.mp4"
                log(f"   🐦 line {i+1}: viral social tweet proof card bana raha hoon")
                try:
                    from cine import doc_cards as _dc_tw
                    _pal = (BIBLE.get("palette") if isinstance(BIBLE, dict) else None) or {}
                    if _dc_tw.render_tweet_card(_t_auth, _t_hnd, _t_body, "", dur, out, W, H, style, _pal, fps=render.FPS):
                        return ([{"kind": "video", "path": out, "credit": "", "src": "tweet card", "whole": True, "ss": 0.0}], [])
                except Exception as _twe:
                    log(f"   (tweet card fallback: {str(_twe)[:70]})", show=False)
            if name == "news" and val and yes(style.get("news_card", "haan")):
                # v9.1: aapka likha [news:] tag hi akhbaar lagata hai (apne-aap nahi). Poori video me Short = 1, Long = 2.
                with _fx_map_lock:
                    if _NEWS_N["n"] >= int(num(style, "news_card_max", 0, 6) if style.get("news_card_max") else (2 if LONG else 1)) \
                            or i - _NEWS_N["last"] < 2:
                        log(f"   line {i+1}: akhbaar card seema poori – asli footage chalegi", show=False)
                        continue
                    _NEWS_N["n"] += 1; _NEWS_N["last"] = i
                head, _, srcn = val.partition("|")
                try:                                     # v9.1: asli akhbaar jaisi chhoti headline, script ki line nahi
                    import v89_guard as _v9n
                    head = _v9n.news_headline(lines[i] if i < len(lines) else "", head.strip()) or head
                except Exception:
                    pass
                out = work / "shots" / f"news_{i:02d}.mp4"
                log(f"   line {i+1}: realistic news proof card bana raha hoon")
                try:
                    from cine import doc_cards as _dc_n
                    _pal = (BIBLE.get("palette") if isinstance(BIBLE, dict) else None) or {}
                    # v4.35: Show Bold Headline + ACTUAL spoken Hindi news detail paragraph highlighted in yellow!
                    try:                                 # v9.1: neeche alag chhoti line (saal • jagah • ank), poori script line nahi
                        _art_para = _v9n.news_deck(lines[i] if i < len(lines) else "", head)
                        _yr_n = (_v9n._YEAR.search(str(lines[i] if i < len(lines) else "").translate(_v9n._DEV_DIG)) or [None])[0] or ""
                    except Exception:
                        _art_para, _yr_n = "", ""
                    if _dc_n.render_news_highlight(_safe_trim(srcn.strip() or "NEWS REPORT", 28), _safe_trim(head.strip(), 72), _art_para, dur, out, W, H, style, _pal, date_str=_yr_n):  # v8.9.3 whole card
                        return ([{"kind": "video", "path": out, "credit": "", "src": "news card", "whole": True, "ss": 0.0}], [])
                except Exception as _dce:
                    log(f"   (realistic news card fallback: {str(_dce)[:80]})", show=False)
                base = job(i)
                photo = None
                for it in (base[0] if base else []):
                    p_ = Path(it["path"])
                    if it["kind"] == "image": photo = p_; break
                    fp = work / "shots" / f"newsph_{i:02d}.jpg"
                    try:
                        d_ = duration(p_) or 2
                        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{d_*0.4:.2f}", "-i", p_, "-frames:v", "1", "-q:v", "2", fp])
                        photo = fp; break
                    except Exception:
                        continue
                try:
                    fx.news_clip(head.strip(), srcn.strip(), photo, dur, out, W, H, style, work)
                    cr = [it for it in (base[0] if base else [])][:1]
                    return ([{"kind": "video", "path": out, "credit": cr[0].get("credit", "") if cr else "",
                              "src": "news card", "whole": True, "ss": 0.0}], [])
                except Exception as e:
                    log(f"   (news card nahi bana: {str(e)[:100]})", show=False)
                    return base
        return None
    def job3(i):                                   # v2.14: ek line ki galti se poori video na ruke
        try:
            return job2(i)
        except Exception as e:
            log(f"   line {i+1}: footage me galti ({str(e)[:80]}) – pichhli line ki clip lagegi")
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                import traceback; f.write(traceback.format_exc())
            return ([], [])
    _nthr = int(os.environ.get("VG_VISUAL_THREADS") or (HW.get("visual_search_threads", 4) if HW else 4))
    _t_vs = time.time()
    with ThreadPoolExecutor(max_workers=max(1, _nthr)) as ex:
        found = list(ex.map(job3, range(len(sents))))
    log(f"   ⏱ footage khoj {(time.time() - _t_vs)/60:.1f} min ({_nthr} lines ek saath) – " +
        ", ".join(f"{k[2:]} {v/60:.1f}" for k, v in sorted(_TIMES.items())) + " (thread-minute)")
    log(f"   visuals: {len(sents)}/{len(sents)} lines ✓ (sab lines ki khoj poori)")   # v3.5: "9/10 pe atki" jaisa na dikhe
    try:                                               # v3.15 TOPIC LOCK: khaali line -> kinetic card/Blender se PEHLE
        import visual_pick as _vp, subject_pool as _sp  # mukhya insaan/film ki apni video ka naya hissa
        if VPICK and _vp.TOPIC["lock"]:
            for i_, (its_, kw_) in enumerate(found):
                if its_ or (LOCK and i_ < len(LOCK["scenes"]) and LOCK["scenes"][i_].get("cta")): continue
                _pc = _sp.next_clip(i_, "", sources.AVOID.get(i_, ()))
                if _pc: found[i_] = ([_pc], kw_)
    except Exception as _fe:
        log(f"   (topic fill skip: {_fe})", show=False)
    _DIR_DONE = False
    if DIRECTOR_ON:
        try:                                           # v5.0 HYBRID DIRECTOR: har beat ki asli jaanch + AI fill (ek hi try)
            import director as _dir2
            _skip = set(user_assign) | set(face_lines) | {i_ for i_ in range(len(sents))
                                                              if any(x_.get("user_pick") for x_ in (found[i_][0] or []))}
            for i_ in range(len(sents)):
                _t_ = str(sents[i_].get("script") or sents[i_]["text"] or "").lower()
                pass   # v5.3: subscribe/CTA line bhi Director bharta hai (pehle purani kamzor photo dobara aati thi)
            _dtopic = (LOCK or {}).get("main_subject") or (" ".join(topic_kw) if topic_kw else _clean_title(title, ""))
            _dir2.STATE["real_only"] = set(USER_REAL)
            DIRECTOR_REP = _dir2.judge_and_fill(found, sents, eng, keys, work, W, H, topic=_dtopic, skip_lines=_skip,
                                                user_ai=dict(USER_AI_HINT), face_lines=face_lines, style=style,
                                                search_fn=job, spans=spans,
                                                map_fn=(lambda _pl, _du, _out: fx.map_clip(_pl, _pl.split(",")[0].strip(), _du, _out,
                                                                                           W, H, style, work, fps=render.FPS))
                                                if yes(style.get("map", "haan")) else None,
                                                max_maps=max(0, _fx_map_max - _fx_map_state["count"]),
                                                long_mode=LONG,
                                                explain_fn=(lambda _d, _l, _du, _out: __import__("cine.ai_explainer", fromlist=["x"])
                                                            .render_explainer(_d, _l, _du, _out, W, H, style, keys, fps=render.FPS))
                                                if (yes(style.get("ai_explainer", "haan")) and not yes(style.get("director_mosaic_off", "haan"))) else None,
                                                time_budget_s=float(num(style, "director_time_s", 60, 1800))
                                                if style.get("director_time_s") else (900 if LONG else 420))
            _DIR_DONE = bool(DIRECTOR_REP and DIRECTOR_REP.get("beats"))
            if yes(style.get("no_blank_fix_card", "haan")):
                try:
                    import cloud_visuals as _cv_fix
                    _seen_files = set()
                    _fixed_cards = 0
                    for _fi in sorted(found.keys()):
                        _flst, _fpool = found[_fi]
                        if not _flst:
                            continue
                        _new_flst = []
                        for _fc in _flst:
                            _fp = str(_fc.get("path") or "")
                            _fsrc = str(_fc.get("src") or "").lower()
                            _is_blank = (_fsrc == "explain card" or "fix_card_" in _fp or _fsrc == "explainer (director)")
                            _is_dup = bool(_fp and _fp in _seen_files and _fsrc not in ("map", "map multi", "news card"))
                            _is_real_person = any(k in _fsrc for k in ("wikipedia", "wikimedia", "entity", "person"))
                            _is_weak_stock = (
                                yes(style.get("line_accurate_strict", "haan"))
                                and _fc.get("vscore") is not None
                                and float(_fc["vscore"]) < 7.5
                                and not _is_real_person
                                and _fsrc not in ("map", "map multi", "news card")
                            )
                            if _is_blank or _is_dup or _is_weak_stock:
                                _rep_it = None
                                for _cand in (_fpool or []):
                                    _cp2 = str(_cand.get("path") or "")
                                    if _cp2 and _cp2 not in _seen_files and Path(_cp2).exists():
                                        _rep_it = dict(_cand, dir=True)
                                        break
                                if _rep_it is None and yes(style.get("ai_photo", "haan")):
                                    _ai_pr = str(eng[_fi] if _fi < len(eng) else lines[_fi])
                                    _l_src_txt = str(lines[_fi] if _fi < len(lines) else "")
                                    _has_ppl = bool(re.search(r"(person|people|scientist|soldier|man|woman|crowd|army|team|leader|player|कलाम|मोदी|पुतिन|विराट|सैनिक|वैज्ञानिक)", f"{_ai_pr} {_l_src_txt}", re.I))
                                    _ai_suffix = ", cinematic 35mm documentary photograph, no text, no letters" + ("" if _has_ppl else ", empty scene, no people, no humans")
                                    _ai_p = _cv_fix.generate_scene_image(
                                        _ai_pr + _ai_suffix,
                                        work / "ai_visuals", topic="", W=W, H=H, keys=keys,
                                        variation=9000 + _fi * 37 + _fixed_cards, raw=True
                                    )
                                    if _ai_p and Path(_ai_p).exists():
                                        _rep_it = {"kind": "image", "path": Path(_ai_p), "credit": "",
                                                   "src": "cloud flux (v899)", "fullbleed": True, "score": 0.36,
                                                   "dir": True, "vscore": 8.2, "vwhy": "v8.9.9 line-accurate -> AI"}
                                if _rep_it is not None:
                                    _fc = _rep_it
                                    _fp = str(_fc.get("path") or "")
                                    _fixed_cards += 1
                            if _fp:
                                _seen_files.add(_fp)
                            _new_flst.append(_fc)
                        found[_fi] = (_new_flst, _fpool)
                    if _fixed_cards:
                        log(f"   ✅ v8.9.8: {_fixed_cards} blank/duplicate cards replaced with real/AI visuals")
                    if isinstance(DIRECTOR_REP, dict) and DIRECTOR_REP.get("score") is not None:
                        _honest = []
                        for _fi in sorted(found.keys()):
                            for _fc in (found[_fi][0] or []):
                                if _fc.get("vscore") is not None:
                                    _honest.append(float(_fc["vscore"]))
                                elif str(_fc.get("src") or "").lower() in ("explain card", "explainer (director)"):
                                    _honest.append(3.5)
                        if _honest:
                            DIRECTOR_REP["score"] = round(sum(_honest) / len(_honest) * 10)
                except Exception as _f898e:
                    log(f"   (v8.9.8 fix pass skip: {str(_f898e)[:80]})", show=False)
        except Exception as _dje:
            log(f"   (director jaanch skip: {str(_dje)[:120]})")
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                import traceback; f.write(traceback.format_exc())
    # v3.1: jin lines ki sahi footage nahi mili -> (local AI video) -> Blender 3D -> animated kinetic card
    # (pehle seedha static text card lagta tha jo "atka hua frame" jaisa dikhta tha)
    FALLBACK_SRC = {}
    try:
        import fallback_visuals
        fallback_visuals.NO_BROLL = set(USER_AI_HINT) | set(USER_REAL)   # v9.2
        FALLBACK_SRC = fallback_visuals.fill(found, sents, spans, SCENES, style, keys, work, W, H, render.FPS,
                                             sources.KEYW, last_follow_skip=True)
    except Exception as e:
        log(f"   (fallback visuals skip: {e})", show=False)
    VREP = {}
    if LOCK and yes(style.get("visual_gate", "haan")) and not _DIR_DONE:   # v5.0: Director ne jaanch kar li to dobara nahi
        try:                                           # v3.2: PRE-RENDER VISUAL GATE (verify -> reject -> replace)
            import visual_verify
            log("   🎯 visual jaanch: har scene kahani + lock se mila raha hoon...")
            VREP = visual_verify.gate(found, sents, LOCK, keys, style, work, spans, W, H, render.FPS,
                                      rounds=int(num(style, "visual_gate_round", 0, 3)) if style.get("visual_gate_round") else 2,
                                      plan_scenes=SCENES)
            log(f"   🎯 visual relevance: {VREP['relevance_pct']}% sahi ({VREP['relevant']}/{VREP['scenes_total']}), "
                f"safe fallback {VREP['safe_fallback']}, fail lines: {VREP['failed_lines'] or 'koi nahi'}")
        except Exception as e:
            log(f"   (visual gate skip: {e})", show=False)
    try:                                               # v3.4: YouTube clips ka saaf haal
        import yt_clips
        _ys = yt_clips.status()
        log(f"   🎞 YouTube clips: {_ys['n']} lagi, {_ys['fail']} nahi kati" +
            (f" – wajah: {_ys['why'][-140:]}" if _ys["fail"] and not _ys["n"] else ""))
        if _ys["fail"] and not _ys["n"]:
            log("   ⚠️ YouTube clip ek bhi nahi kati – INSTALL_DEPENDENCIES.bat dobara chalao (yt-dlp + Deno update)")
    except Exception:
        pass
    if yes(style.get("jaldi", "nahi")):                # v3.6: sabse tez mode
        style["check_bot"] = "nahi"; style["visual_gate_round"] = "1"
        log("   ⚡ jaldi mode: Gemini poori-video review + dobara render band")
    # v5.0 ONE-SHOT: Director pehle hi har shot jaanch leta hai -> poori video dobara render (GitHub minute khaane wala) default band
    qc_rounds = int(num(style, "check_bot_round", 0, 3)) if yes(style.get("check_bot", "nahi" if DIRECTOR_ON else "haan")) else 0
    # v3.84 SPEED + QUALITY LOOP: Shorts me default 1 targeted fix round (target 82, budget 12 min)
    # taaki GitHub Actions 38 min na khaye (~6-8 min me ready). style.txt se kabhi bhi badha sakte hain.
    _def_qtarget = 85.0 if LONG else 80.0  # v3.86: Shorts me 80+ pe turant deliver; <80 pe hi 1 fix round
    _def_qrounds = 2 if LONG else 1
    _def_qmin = 25 if LONG else 12
    QL = {"on": yes(style.get("quality_loop", "nahi" if DIRECTOR_ON else "haan")),
          "target": float(num(style, "quality_target", 50, 100)) if style.get("quality_target") else _def_qtarget,
          "budget": float(os.environ.get("VG_TIME_BUDGET_MIN") or style.get("quality_time_min") or _def_qmin) * 60,
          "hist": [], "t_round": time.time(), "best": {}, "stuck": set()}
    if QL["on"]:
        qc_rounds = max(qc_rounds, int(num(style, "quality_rounds", 0, 6)) if style.get("quality_rounds") else _def_qrounds)
    if FB and (FB["all_footage"] or FB["bad_lines"]): qc_rounds = max(qc_rounds, 2)
    name = None
    BEATS = []
    if yes(style.get("beat_cut", "haan")) and style.get("music_awaaz", "22") != "0":
        try:
            mf = render.pick_music(style); style["_music"] = str(mf)
            BEATS = render.music_beats(mf, total)
            log(f"   music beats: {len(BEATS)} (cut beat pe)", show=False)
        except Exception as e:
            log(f"   (beat skip: {e})", show=False)
    DPLAN = {"v": None}

    def _cta_visual(i_cta):
        """v3.16: CTA / follow line ke liye mukhya vishay ka best visual."""
        main_lines = [j_ for j_ in range(i_cta) if LOCK and j_ < len(LOCK["scenes"]) and LOCK["scenes"][j_].get("uses_main")
                      and not LOCK["scenes"][j_].get("cta")]
        order_ = list(dict.fromkeys(main_lines + [0] + list(range(i_cta - 1, -1, -1))))
        best_ = None
        # v3.18 (user 17 Nov: "end me wahi shuru wali clip dobara") – pehle aisa visual jo video me abhi tak NAHI laga
        used_ = {str((x_[2] or {}).get("path")) for x_ in plan if len(x_) > 2 and isinstance(x_[2], dict)}
        for fresh_only in (True, False):
            for want_kind in ("video", "image"):
                for j_ in order_:
                    for x in (found[j_][0] if j_ < len(found) else []):
                        if x.get("face") or x.get("whole") or x.get("kind") != want_kind: continue
                        if x.get("src") in ("map", "news card"): continue
                        if fresh_only and str(x.get("path")) in used_: continue
                        if best_ is None or (x.get("score") or 0) > (best_.get("score") or 0):
                            best_ = x
                    if best_: break
                if best_: break
            if best_: break
        if best_:
            log(f"   line {i_cta+1}: follow/CTA line – mukhya vishay ka shot wapas ({best_.get('src', '')})", show=False)
            return [dict(best_, show_name=False, crop_v=int(best_.get("crop_v") or 0) + 1)]
        return []
    MOODS_V = []
    try:                                              # v6.6 MOOD: har line ka mood -> BGM, SFX, rang, effects
        import mood as _mood_m
        MOODS_V = _mood_m.line_moods([s_.get("script") or s_["text"] for s_ in sents], style.get("_mood_lock") or {})
        style["_line_moods"] = MOODS_V
        log(f"   🎭 line mood: {_mood_m.summary(MOODS_V)}")
    except Exception as _mde:
        log(f"   (mood skip: {_mde})", show=False)

    def _mood_of(li):
        return MOODS_V[li] if MOODS_V and li is not None and 0 <= li < len(MOODS_V) else "normal"
    if yes(style.get("scene_composer", "nahi")):     # v7.3 SCENE COMPOSER (v7.4: default band): har line ka samjhane wala scene
        try:
            from cine import scene_composer as _scm
            import subprocess
            _sc_lines = [s_.get("script") or s_["text"] for s_ in sents]
            _scm.plan(_sc_lines, keys, hints=USER_HINT, long_mode=LONG)
            _cand = [i_ for i_, v_ in _scm.PLANS.items() if v_.get("mode") == "scene" and i_ < len(found)]
            _ratio = float(num(style, "scene_har_line", 0, 1)) if style.get("scene_har_line") else (0.45 if LONG else 0.6)
            _cap = max(1, int(round(len(sents) * _ratio)))
            _pri = {"counter": 0, "distance": 0, "versus": 1, "list": 1, "map_world": 1, "map_india": 1, "bars": 1,
                    "percent": 1, "timeline": 2, "cards": 2, "statement": 3, "stamp": 3, "hero": 4}
            _cand.sort(key=lambda i_: (min(_pri.get(x_["type"], 5) for x_ in _scm.PLANS[i_]["steps"]), i_))
            _keep = set()
            for i_ in _cand:                           # lagatar 3 scene nahi – beech me asli footage
                if len(_keep) >= _cap:
                    break
                if (i_ - 1 in _keep and i_ - 2 in _keep) or (i_ + 1 in _keep and i_ + 2 in _keep) or \
                        (i_ - 1 in _keep and i_ + 1 in _keep):
                    continue
                if any(x_.get("face") or x_.get("user_pick") or str(x_.get("src", "")) == "aapki footage"
                       for x_ in (found[i_][0] or [])):
                    continue
                _keep.add(i_)

            def _sc_bg(i_):
                for x_ in (found[i_][0] or []):
                    p_ = Path(str(x_.get("path") or ""))
                    if not p_.exists():
                        continue
                    if x_.get("kind") == "image":
                        return p_
                    fr_ = work / "shots" / f"scene_bg_{i_:02d}.jpg"
                    try:
                        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "0.8", "-i", str(p_), "-frames:v", "1",
                                        str(fr_)], capture_output=True, timeout=60)
                        if fr_.exists():
                            return fr_
                    except Exception:
                        pass
                return None

            def _sc_job(i_):
                st_ = sents[i_]["start"] if i_ else 0.0
                en_ = sents[i_ + 1]["start"] if i_ + 1 < len(sents) else total
                return i_, _scm.build(i_, sents[i_], st_, en_, W, H, keys, work, bg_path=_sc_bg(i_),
                                      fps=render.FPS, style=style)
            from concurrent.futures import ThreadPoolExecutor as _TPS
            with _TPS(max_workers=2) as _exs:
                for i_, out_ in _exs.map(_sc_job, sorted(_keep)):
                    if out_:
                        found[i_] = ([{"kind": "video", "path": Path(out_), "credit": "", "src": "scene composer",
                                       "whole": True, "ss": 0.0}], found[i_][1] if len(found[i_]) > 1 else [])
            log(f"   🎬 Scene Composer: {_scm.STATE['rendered']}/{len(_keep)} lines par samjhane wala scene "
                f"(baaki lines asli footage)")
        except Exception as _sce:
            log(f"   (Scene Composer skip: {str(_sce)[:120]})")
    PREV_TR = {}; SHOT_DONE = {}                       # v3.6: dobara round me sirf badle shots dobara banenge
    EBS = {}                                           # v8.0: Editor Brain session (poori video me ek)
    for qc_round in range(qc_rounds + 1):
        QL["t_round"] = time.time()
        plan = []; line_start = {}; credits = []; KW_BEHIND = set(); NAME_SHOWN = set(); HERO_N = [-1]
        NAME_T = []                                    # v3.17: naam patti kab dikhi (keyword se takraav nahi)
        prev_items = []
        IMG_USED = {}                                  # v3.13: photo path -> kitni baar lagi (repeat NAHI)
        _UG = None; _USED_IMGS = set(); _DOC_BEATS = None   # v5.0 FIX: har round naya (pehle round-2 me sab "used" lagta tha)
        def _ukey(x): return str(x.get("path"))
        for i, s in enumerate(sents):
            st, en, k = spans[i]
            d = en - st
            items, kw = found[i]
            # v3.13 FIX ("ek photo 4 baar" + "chehra zoom"): jo photo pehle lag chuki – dobara nahi. Line ke liye sirf
            # purani photo bachi ho to: pichhli line ki video ka ALAG hissa, warna doosri line ki koi na-lagi photo/video.
            fresh = [x for x in items if x["kind"] != "image" or IMG_USED.get(_ukey(x), 0) == 0]
            if items and not fresh:
                alt = [x for x in prev_items if x["kind"] == "video"]
                if not alt:
                    pool_ = [x for j_, (its_, _) in enumerate(found) if j_ != i for x in its_
                             if x["kind"] == "video" and not x.get("face") and not x.get("whole")]
                    pool_ += [x for j_, (its_, _) in enumerate(found) if j_ != i for x in its_
                              if x["kind"] == "image" and IMG_USED.get(_ukey(x), 0) == 0 and
                              (x.get("entity") and x.get("entity") == items[0].get("entity"))]
                    alt = pool_[:1]
                if alt:
                    log(f"   line {i+1}: photo pehle lag chuki – repeat ki jagah doosra visual ({alt[0].get('src', '')})", show=False)
                    fresh = [dict(alt[0])]
                else:
                    log(f"   ⚠️ line {i+1}: koi naya visual nahi – wahi photo dobara (alag camera move)", show=False)
                    fresh = items[:1]
            items = fresh
            imgs_only = items and all(x["kind"] == "image" for x in items)
            if imgs_only and len(items) < k:
                if not LONG and d > 2.2:
                    k = max(len(items), min(4, int(-(-d // 2.0))))  # v4.31: Shorts mein har ~2.0s par naya shot/angle!
                else:
                    k = max(1, len(items))
                    if len(items) == 1 and items[0].get("hero") and d > 3.6:
                        k = 2
            if any(x.get("part") == 1 for x in items) and d >= 2.4:
                k = max(k, 2)                             # v3.13: line 2 hisse me -> kam se kam 2 shot
            is_follow = (i == len(sents) - 1 and i > 0 and
                         bool(re.search(r"(फॉलो|फोलो|सब्सक्राइब|subscribe|follow)", (s.get("script") or s["text"]).lower())))
            if not items and is_follow:
                # v3.16 FIX (log 16 Nov: "follow karo" line pe Thekua (mithai) ki photo – kyunki pichhli line ki
                # photo chalti rehti thi). Ab: video ke MUKHYA vishay ka sabse achha visual (hook / main-subject line ki
                # video pehle) – jaise pro editor end me hook wala shot wapas laata hai. Map / chehra / text nahi.
                items = _cta_visual(i)
            if not items and not is_follow:
                try:                                  # v3.15 TOPIC LOCK: khaali line pe text card nahi – mukhya
                    import visual_pick as _vp        # insaan/film ki apni video (doosri line wali, naya hissa)
                    if _vp.TOPIC["lock"]:
                        _own = [x for j_, (its_, _) in enumerate(found) if j_ != i for x in its_
                                if x["kind"] == "video" and (x.get("pool") or x.get("entity")) and not x.get("face")]
                        if not _own:
                            import subject_pool
                            _pc = subject_pool.next_clip(i, "", sources.AVOID.get(i, ()))
                            _own = [_pc] if _pc else []
                        if _own:
                            items = [dict(random.choice(_own), show_name=False)]
                            log(f"   line {i+1}: koi sahi visual nahi – '{_vp.TOPIC['main'] or _vp.TOPIC['film']}' ki apni "
                                f"video ka doosra hissa (text card nahi)", show=False)
                except Exception as _te:
                    log(f"   (topic fill skip: {_te})", show=False)
            _vb_real_i = False
            try:
                import visual_brain as _vb_chk
                _vb_real_i = _vb_chk.is_real_line(i)
            except Exception:
                pass
            if not items and prev_items and not _vb_real_i and yes(style.get("khali_line_pichhli_clip", "haan")):
                items = [dict(x, credit=x.get("credit", "")) for x in prev_items]   # v2.7: galat clip se behtar
            if any(x["kind"] == "video" and not x.get("whole") for x in items):
                prev_items = [x for x in items if x["kind"] == "video" and not x.get("whole")]
            src_names = ", ".join(sorted({x.get("src", "my_clips") for x in items})) or "text card"
            log(f"   line {i+1}/{len(sents)}: {len(items)}/{k} visuals ({src_names})")
            if items and (items[0].get("face") or items[0].get("whole")):
                k = 1                                     # chehra / map / news: poori line ek shot
            elif i == 0 and items and d >= 2.2 and yes(style.get("hook_tez_cut", "haan")):
                k = max(k, min(int(style.get("_hook_cuts", "3") or 3), int(d // 1.1)))   # v3.6 HOOK (v3.16: genre se)
                if imgs_only: k = max(1, min(k, len(items)))   # v3.15 FIX: hook ke chakkar me wahi photo 2 baar nahi
            elif LONG and st < 15.0 and items and d >= 3.2 and yes(style.get("hook_tez_cut", "haan")):
                # v4.29 LONG 15s FALL-FIRST HOOK PACING (MagnatesMedia / Fern style): fast cuts in first 15s
                _lh_cut = float(style.get("_long_hook_cut", "2.6") or 2.6)
                k = max(k, min(3, max(1, int(d // max(1.8, _lh_cut)))))
                if imgs_only: k = max(1, min(k, len(items)))
            _nd = len({str(x.get("path") or x.get("url")) for x in items})
            if items and _nd < k and not (items[0].get("face") or items[0].get("whole") or
                                          (imgs_only and items[0].get("hero"))) and \
                    yes(style.get("jump_cut_kam", "haan")):
                # v3.16 PRO NIYAM (log 16 Nov: ek hi clip ad98a.. line 1 me 3 baar kaat ke = 'jump cut', amateur
                # lagta hai): jitne ALAG visual hain utne hi cut. Ek clip ho to ek lamba shot (camera move ke saath),
                # sirf tab tukde jab shot 4.2 sec se lamba ho jaaye.
                k_new = max(_nd, int(-(-d // (2.0 if not LONG else 4.0))), 1)  # v4.31: strict 2.0s Short cuts (AI + Stock!)
                if k_new < k:
                    log(f"   line {i+1}: {_nd} alag visual – {k} ki jagah {k_new} shot (jump cut nahi)", show=False)
                    k = k_new
            if items and all(x.get("dir") for x in items):
                k = len(items)                            # v5.0: Director ne har beat ka verified shot diya – utne hi cut
            _HS_SUBJ = None                               # v7.0: hint ke subjects – bolne ke kram me, har ek ka shot
            try:
                if USER_HINT.get(i) and items and not (items[0].get("face") or items[0].get("whole")):
                    import visual_pick as _vps
                    _hsl = _vps.split_subjects(USER_HINT[i])
                    _byp = {}
                    for _x in items:
                        _pp = _x.get("part")
                        if isinstance(_pp, int) and 0 <= _pp < len(_hsl) and _pp not in _byp:
                            _byp[_pp] = _x
                    if len(_hsl) >= 2 and len(_byp) >= 2:
                        _ordp = sorted(_byp)[:max(1, int(d // 0.9))]
                        items = [_byp[_pp] for _pp in _ordp] + [x for x in items if all(x is not _byp[_q] for _q in _ordp)]
                        k = len(_ordp)
                        _HS_SUBJ = [_hsl[_pp] for _pp in _ordp]
                        log(f"   🎯 line {i+1}: {k} subject alag-alag shot me – {', '.join(_HS_SUBJ)}")
            except Exception as _hse:
                log(f"   (hint subjects skip: {_hse})", show=False)
            try:                                        # v8.4.1: visual BOLNE ke kram me (pehle Nadir Shah, phir Delhi)
                if not _HS_SUBJ and k >= 2 and len(items) >= k and all(isinstance(it_.get("beat"), int) for it_ in items[:k]) \
                        and yes(style.get("visual_bolne_kram", "haan")):
                    import visual_brain as _vb_or
                    _tm = [_vb_or.beat_word_time(i, s, it_.get("beat")) for it_ in items[:k]]
                    if sum(1 for x_ in _tm if x_ is not None) >= 2:
                        _ord = sorted(range(k), key=lambda q_: (_tm[q_] if _tm[q_] is not None else 1e9, q_))
                        if _ord != list(range(k)):
                            items = [items[q_] for q_ in _ord] + items[k:]
                            log(f"   ⏱ line {i+1}: visual bolne ke kram me lagaye", show=False)
            except Exception as _ore:
                log(f"   (kram skip: {_ore})", show=False)
            seg = d / k
            pts = [st + q * seg for q in range(k + 1)]
            try:
                import visual_brain as _vb_bt
                _bidx = [it_.get("beat") for it_ in items] if (len(items) == k and all(isinstance(it_.get("beat"), int)
                                                                                    for it_ in items)) else None
                _bpts = _vb_bt.beat_cut_times(i, s, st, en, k, beat_idx=_bidx)   # v6.28: jo beat lage unke shabd
                if _bpts and len(_bpts) == k + 1:
                    pts = _bpts
            except Exception:
                pass
            if k == 2 and len(items) >= 2 and items[1].get("part") == 1:
                _pc = part_cut_time(s, eng[i] if i < len(eng) else "", st, en)   # v3.18: hissa-2 tab jab uski baat shuru
                if _pc: pts[1] = _pc
            if _HS_SUBJ:
                try:
                    import line_director as _ldt
                    pts = _ldt.subject_times(i, s, _HS_SUBJ, st, en)
                except Exception:
                    pass
            if k > 1 and not (items and (items[0].get("face") or items[0].get("whole"))):
                try:                                    # v8.9: koi shot 1.4s se chhota nahi (0.6-0.8s flash cut band)
                    import v89_guard as _v89s
                    _k0 = k
                    pts, items, k = _v89s.min_shot(pts, items, float(style.get("min_shot", "1.4") or 1.4), style)
                    if k != _k0:
                        log(f"   line {i+1}: {_k0} -> {k} shot (har shot >= 1.4s)", show=False)
                except Exception as _mse:
                    log(f"   (min shot skip: {_mse})", show=False)
            if BEATS and k > 1:                         # v2.14: line ke andar ke cut music ki beat pe
                for q in range(1, k):
                    near = [b for b in BEATS if abs(b - pts[q]) <= 0.3 and b - pts[q - 1] >= 1.0 and pts[q + 1] - b >= 1.0]
                    if near: pts[q] = min(near, key=lambda b: abs(b - pts[q]))
            if _UG is None:
                from unique_guard import UniqueAssetGuard
                _UG = UniqueAssetGuard()
            if _DOC_BEATS is None:
                _DOC_BEATS = {"stat": 0, "year": 0, "news": 0, "parallax": 0, "fullform": 0, "last_line": -9}
            for j in range(k):
                # v4.29 VIRAL DOCUMENTARY DIRECTOR (Shorts + Longs): high-impact proof beats
                # (StatCounterPro, Giant YearReveal + Red Stamp, NewsHighlight yellow sweep, 2.5D CutoutParallax)
                # NEVER overrides explicit whole-line tags ([explain:], [route:], [tweet:], [news:], map)
                _doc_forced = None
                _has_whole_tag = bool(items and (items[0].get("whole") or items[0].get("user_pick")))
                _min_beat_gap = 3 if LONG else 2
                # v4.30: Universal Auto Full-Form Callout (e.g. "आरएसी यानी रिजर्वेशन अगेंस्ट कैंसिलेशन" / "TTE यानी...")
                _ltxt_ff = str(s.get("script") or s["text"] or "")
                _ff_m = re.search(
                    r"(?:^|[\s,।])([A-Z]{2,6}|आरएसी|टीटीई|आईआरसीटीसी|पीएनआर|जीडीपी|यूपीआई|नासा|इसरो|एआई|डीएनए|जीएसटी|आरबीआई|सेबी|सीबीआई|एनसीईआरटी|एटीएम|ओटीपी)\s*(?:यानी|मतलब|का\s+मतलब|का\s+फुल\s+फॉर्म|stands\s+for|full\s+form\s+hai)\s+([^।,!?]{6,68})",
                    _ltxt_ff, re.I
                )
                _vf_m = yes(style.get("_vf", "nahi"))
                _vf_good = bool(items and items[0].get("kind") == "video" and items[0].get("dir")
                                and float(items[0].get("vscore") or 0) >= 6.0)   # achhi asli footage -> card nahi
                _vf_cap = 3 if LONG else 1
                _vf_used = sum(v_ for k_, v_ in _DOC_BEATS.items() if k_ in ("stat", "year", "news", "parallax", "fullform"))
                _vf_block = _vf_m and (_vf_good or _vf_used >= _vf_cap)
                if (_ff_m and not _vf_block and yes(style.get("documentary_mode", "haan")) and not _has_whole_tag
                        and _DOC_BEATS["fullform"] < (3 if LONG else 2)
                        and ((i == 0 and j == k - 1 and k >= 2) or (i >= 1 and j == 0))
                        and not yes(style.get("nitish_doc_mode", "haan")) and not _DOC_BEATS.get(f"ff_line_{i}")):
                    try:
                        from cine import doc_cards as _dc_ff, bible as _bib_ff
                        from translit import word as _tw_ff
                        _ACR_MAP = {"आरएसी": "RAC", "टीटीई": "TTE", "आईआरसीटीसी": "IRCTC", "पीएनआर": "PNR",
                                    "जीडीपी": "GDP", "यूपीआई": "UPI", "नासा": "NASA", "इसरो": "ISRO", "एआई": "AI",
                                    "डीएनए": "DNA", "जीएसटी": "GST", "आरबीआई": "RBI", "सेबी": "SEBI", "सीबीआई": "CBI",
                                    "एटीएम": "ATM", "ओटीपी": "OTP", "एनसीईआरटी": "NCERT"}
                        _raw_acr = _ff_m.group(1).strip()
                        _acr = _ACR_MAP.get(_raw_acr, _raw_acr.upper())
                        _ff_raw = _ff_m.group(2).strip()
                        _ff_clean = _safe_trim(" ".join(_tw_ff(w_) for w_ in _ff_raw.split()), 48).title()
                        _bc_ff = work / "shots" / f"doc_ff_{i:02d}_{j}.mp4"
                        if not _bc_ff.exists():
                            _pal_ff = _bib_ff.build(lines, eng, style)["palette"]
                            _dc_ff.render_fullform_card(_acr, _ff_clean, "" if _vf_m else _safe_trim(_ltxt_ff, 64),
                                                        max(1.8, pts[j + 1] - pts[j] + 0.15),
                                                        _bc_ff, W, H, style, _pal_ff, fps=render.FPS)
                        if _bc_ff.exists() and _bc_ff.stat().st_size > 6000:
                            _doc_forced = {"kind": "video", "path": _bc_ff, "credit": "", "src": "kinetic card", "ss": 0.0, "beat_sfx": "ding"}
                            _DOC_BEATS["fullform"] += 1
                            _DOC_BEATS[f"ff_line_{i}"] = True
                            _DOC_BEATS["last_line"] = i
                    except Exception as _ffe:
                        log(f"   (fullform beat skip: {_ffe})", show=False)

                if _vf_m and _doc_forced is not None:
                    _vf_used += 1
                    _vf_block = _vf_used >= _vf_cap
                _tpl_used = int(_DOC_BEATS.get("stat", 0)) + int(_DOC_BEATS.get("year", 0)) + int(_DOC_BEATS.get("news", 0)) + int(_DOC_BEATS.get("parallax", 0)) + int(_DOC_BEATS.get("fullform", 0)) + int(_DOC_BEATS.get("v94", 0))
                _tpl_cap_max = int(num(style, "max_templates_long" if LONG else "max_templates_short", 0, 12)) if style.get("max_templates_long" if LONG else "max_templates_short") else (4 if LONG else 2)
                _tpl_gap = max(_min_beat_gap, 4) if yes(style.get("clean_template_cap", "haan")) else _min_beat_gap
                _tpl_ok = (not yes(style.get("clean_template_cap", "haan"))) or (_tpl_used < _tpl_cap_max)
                if (_doc_forced is None and _tpl_ok and not _vf_block and yes(style.get("documentary_mode", "haan")) and not _has_whole_tag and j == 0
                        and not yes(style.get("nitish_doc_mode", "haan")) and 1 <= i <= len(sents) - 2 and (i - _DOC_BEATS["last_line"]) >= _tpl_gap):
                    _ltxt = str(s.get("script") or s["text"] or "")
                    _kw_i = str(sources.KEYW.get(i) or "")
                    _dur_b = max(1.6, pts[j + 1] - pts[j] + 0.15)
                    try:
                        from cine import doc_cards as _dc, bible as _bible
                        _pal_b = _bible.build(lines, eng, style)["palette"]
                        _stat_cap = 3 if LONG else 1
                        _year_cap = (2 if LONG else 1) if yes(style.get("_year_beat", "haan")) else 0
                        _is_action_line = bool(re.search(r"(लॉन्च|उड़ान|क्रैश|हमला|विस्फोट|launch|liftoff|crash|explosion|blast|attack)", _ltxt, re.I))
                        _news_cap = 3 if LONG else (0 if (_is_action_line and items) else 1)
                        _px_cap = 2 if LONG else 1
                        if items and items[0].get("dir") and (items[0].get("vscore") is None or
                                                              float(items[0].get("vscore") or 0) >= 6.5):
                            _news_cap = 0; _px_cap = 0   # v5.1: jaancha hua sahi shot ko text/parallax card se nahi dhakna
                        if _vf_m:
                            _news_cap = 0; _px_cap = 0   # v6.29b: visual-first – sirf number / saal card (kahin-kahin)
                        _stat_pat = r"(?:[₹$€]\s*\d[\d,.]*\s*(?:करोड़|लाख|अरब|हजार|Cr|Crore|Lakh|Million|Billion|K|M|B)?|\d[\d,.]*\s*(?:%|प्रतिशत|लाख|करोड़|अरब|मिलियन|बिलियन|हजार|फीट|किलोमीटर|°C|डिग्री|Cr\b|Crore|Lakh|Million|Billion))"
                        _yr_m = re.search(r"\b(19[4-9]\d|20[0-2]\d)\b", _ltxt)
                        # Beat A: Big number / money / percent -> StatCounterProCard
                        if _DOC_BEATS["stat"] < _stat_cap and re.search(_stat_pat, _ltxt, re.I):
                            _mnum = re.search(_stat_pat, _ltxt, re.I)
                            _val_s = (_kw_i if re.search(r"\d", _kw_i) else (_mnum.group(0) if _mnum else _kw_i)).strip()
                            _val_s = re.sub(r"\s*(?:प्रतिशत|प्रतीशत|percent|pratisht|pratishat)\b", "%", _val_s, flags=re.I).replace(" %", "%")
                            if _val_s:
                                _bc = work / "shots" / f"doc_stat_{i:02d}.mp4"
                                if not _bc.exists():
                                    _stmp = "ALERT" if re.search(r"(खतरनाक|स्कैम|scam|danger|हमला|माइनस|-\d)", _ltxt, re.I) else ""
                                    _rem_ok = None
                                    _t_clean = _clean_title(title, "KEY FACT")
                                    _sub_clean = _ltxt[:56].rsplit(" ", 1)[0] if len(_ltxt) > 56 else _ltxt
                                    if _vf_m: _sub_clean = ""          # v6.29b: bolne wali line card par nahi
                                    if yes(style.get("remotion_beats", "haan")):
                                        from cine import remotion_bridge as _rb
                                        _rem_ok = _rb.render_beat("stat_slam", {"value": _val_s[:18], "label": _safe_trim(_t_clean, 26), "sub": _sub_clean, "stamp": _stmp}, _dur_b, _bc, W, H, render.FPS)
                                    if not _rem_ok:
                                        _dc.render_stat_pro(_val_s[:18], _safe_trim(_t_clean, 26), _dur_b, _bc, W, H, style, _pal_b, bg_path=_pick_topic_bg(found, work),
                                                            sub=_sub_clean, stamp=_stmp, trend="up", fps=render.FPS)
                                _doc_forced = {"kind": "video", "path": _bc, "credit": "", "src": "kinetic card", "ss": 0.0}
                                _DOC_BEATS["stat"] += 1; _DOC_BEATS["last_line"] = i
                        # Beat Y (v6.0 Nitish Rajput): Multi-Year Horizontal Timeline Scrubber OR Giant Year Reveal (BOTH Short & Long!)
                        elif _DOC_BEATS["year"] < _year_cap and _yr_m and not (_is_action_line and items) \
                                and not (i == 0 and yes(style.get("hook_line1_only", "haan")) and
                                         (yes(style.get("hf_hook", "haan")) or yes(style.get("hook_text", "haan")))):   # v8.9: hook me saal hai -> neeche dobara nahi
                            _all_yrs = list(dict.fromkeys(re.findall(r"\b(19[4-9]\d|20[0-2]\d)\b", _ltxt)))
                            _yr_s = _all_yrs[-1] if _all_yrs else _yr_m.group(1)
                            _bc = work / "shots" / f"doc_year_{i:02d}.mp4"
                            if not _bc.exists():
                                _ysub = _ltxt[:76].rsplit(" ", 1)[0] if len(_ltxt) > 76 else _ltxt
                                if _vf_m: _ysub = ""
                                if len(_all_yrs) >= 2:
                                    _ms = [(y_, _ysub if y_ == _yr_s else "") for y_ in sorted(_all_yrs)[:4]]
                                    _dc.render_timeline(_safe_trim(_clean_title(title, "TIMELINE"), 28), _ms, len(_ms) - 1, _dur_b, _bc, W, H, style, _pal_b, fps=render.FPS)
                                else:
                                    _ystmp = ""
                                    if re.search(r"(आपातकाल|इमरजेंसी|emergency)", _ltxt, re.I): _ystmp = "EMERGENCY"
                                    elif re.search(r"(स्कैम|घोटाला|धोखा|scam|fraud)", _ltxt, re.I): _ystmp = "SCAM"
                                    elif re.search(r"(बैन|प्रतिबंध|रद्द|invalid|banned|illegal)", _ltxt, re.I): _ystmp = "BANNED"
                                    elif re.search(r"(फैसला|अदालत|कोर्ट|verdict|court)", _ltxt, re.I): _ystmp = "VERDICT"
                                    elif re.search(r"(रिकॉर्ड|इतिहास|पहली बार|record|historic)", _ltxt, re.I): _ystmp = "RECORD"
                                    elif re.search(r"(लॉन्च|शुरू|launch|founded)", _ltxt, re.I): _ystmp = "LAUNCH"
                                    _rem_yr = None
                                    if yes(style.get("remotion_beats", "haan")):
                                        try:
                                            from cine import remotion_bridge as _rb
                                            _rem_yr = _rb.render_beat("year_roll", {"year": _yr_s, "label": _ysub, "stamp": _ystmp}, _dur_b, _bc, W, H, render.FPS)
                                        except Exception:
                                            _rem_yr = None
                                    if not _rem_yr:
                                        _dc.render_year_reveal(_yr_s, _ysub, _dur_b, _bc, W, H, style, _pal_b, stamp=_ystmp, fps=render.FPS)
                            if _bc.exists() and _bc.stat().st_size > 8000:
                                _doc_forced = {"kind": "video", "path": _bc, "credit": "", "src": "kinetic card", "ss": 0.0, "beat_sfx": "boom"}
                                _DOC_BEATS["year"] += 1; _DOC_BEATS["last_line"] = i
                        # Beat B: Breaking news/report/court/survey proof -> NewsHighlightCard (yellow highlighter sweep!)
                        elif _DOC_BEATS["news"] < _news_cap and bool(re.search(r"(रिपोर्ट|खबर|अखबार|कोर्ट|सुप्रीम|सरकार|घोषणा|ब्रेकिंग|कानून|नियम|रिसर्च|सर्वे|स्टडी|फैसला|report|news|court|study|announced|banned|order|survey|research)", _ltxt, re.I)):
                            _ym = re.search(r"\b(1[89]\d\d|20[0-2]\d)\b", _ltxt)
                            _nm = re.search(r"(रिपोर्ट|रिसर्च|सर्वे|अदालत|कोर्ट|सुप्रीम|सरकार|ब्रेकिंग|न्यूज़|खबर|वैज्ञानिक|अध्ययन|स्टडी|घोषणा|कानून|फैसला|report|study|survey|court|breaking|news|research|government|official|confirmed)", _ltxt, re.I)
                            _hl = (_ym.group(1) if _ym else (_kw_i[:20] if _kw_i else (_nm.group(1) if _nm else "FACT"))).strip()
                            if not yes(style.get("fact_brief_overlay", "nahi")): continue  # v8.9: torn FACT BRIEF overlay default band
                            _dtag = f"ARCHIVE • {_ym.group(1)}" if _ym else "NEWS & FACT BRIEF"
                            _bc = work / "shots" / f"doc_news_{i:02d}.mp4"
                            if not _bc.exists():
                                _rem_ok = None
                                _t_clean = _clean_title(title, "FACT BRIEF")
                                if yes(style.get("remotion_beats", "haan")):
                                    from cine import remotion_bridge as _rb
                                    _rem_ok = _rb.render_beat("news_highlight", {"source": _safe_trim(_t_clean, 28), "headline": _safe_trim(_ltxt, 115), "highlight": _hl, "dateStr": _dtag}, _dur_b, _bc, W, H, render.FPS)
                                if not _rem_ok:
                                    _dc.render_news_highlight(_safe_trim(_t_clean, 28), _safe_trim(_ltxt, 115),
                                                              _hl, _dur_b, _bc, W, H, style, _pal_b, date_str=_dtag, fps=render.FPS)
                            _doc_forced = {"kind": "video", "path": _bc, "credit": "", "src": "kinetic card", "ss": 0.0}
                            _DOC_BEATS["news"] += 1; _DOC_BEATS["last_line"] = i
                        # Beat C: Archival/entity photo -> Real Blender 3D Documentary Stage (if Blender available), else 2.5D CutoutParallax!
                        elif _DOC_BEATS["parallax"] < _px_cap and items and items[0].get("kind") == "image" and Path(str(items[0].get("path", ""))).exists():
                            _bc = work / "shots" / f"doc_px_{i:02d}.mp4"
                            if not _bc.exists():
                                _bl_ok = None
                                _bdoc_def = "haan" if (HW and HW.get("cycles_ok")) else "nahi"
                                if yes(style.get("blender_doc_stage", _bdoc_def)):
                                    try:
                                        from cine import blender_engine as _be
                                        _bl_ok = _be.render(_bc, max(30, int(round(_dur_b * render.FPS))), W, H,
                                                            "doc_stage", camera="orbit", palette=_pal_b,
                                                            image_path=items[0]["path"], log=log)
                                    except Exception:
                                        _bl_ok = None
                                if not _bl_ok:
                                    _dc.render_cutout_parallax(items[0]["path"], (_kw_i or _clean_title(title, "FACT"))[:14],
                                                               _dur_b, _bc, W, H, style, _pal_b, fps=render.FPS)
                            _doc_forced = {"kind": "video", "path": _bc, "credit": "", "src": "kinetic card", "ss": 0.0}
                            _DOC_BEATS["parallax"] += 1; _DOC_BEATS["last_line"] = i
                        # Beat N (v9.4 Phase-2 Auto-Wiring — switch: nitish_auto_wire = haan):
                        # Auto-trigger Nitish Long Route/Timeline/Flowchart OR Viral Shorts Stamp Counter
                        elif yes(style.get("nitish_auto_wire", "haan")):
                            if yes(style.get("hermes_director", "haan")):
                                try:
                                    import hermes_director as _hd
                                    _hd_plan = _hd.refine_scene_beat(_ltxt, is_long=LONG, keys=keys, style=style)
                                except Exception as _hde:
                                    log(f"  hermes_director skip: {_hde}", show=True)
                            _bc_n = work / "shots" / f"doc_v94_{i:02d}.mp4"
                            _m_route = re.search(r"([A-Za-zऀ-ॿ]{3,16})\s*(?:से|to)\s*([A-Za-zऀ-ॿ]{3,16}).*?(\d+[\d,\.]*\s*(?:km|किमी|किलोमीटर))", _ltxt, re.I)
                            _m_stmp = re.search(r"(दिवालिया|स्कैम|घोटाला|इनवैलिड|बैन|इतिहास|रिकॉर्ड|scam|invalid|banned|record|crisis)", _ltxt, re.I)
                            _m_num = re.search(r"(\d[\d,\.]*)\s*(करोड़|लाख|टन|बिलियन|मिलियन|%|x|गुना|crore|million|billion)", _ltxt, re.I)
                            if _m_route and not _bc_n.exists():
                                _c3d_ok = None
                                if yes(style.get("chromium_3d_cards", "haan")):
                                    try:
                                        from cine import chromium_3d as _c3d
                                        _c3d_ok = _c3d.render_3d_card("route_map", {"origin": _m_route.group(1), "dest": _m_route.group(2), "dist": _m_route.group(3)}, _dur_b, _bc_n, W, H, style, fps=render.FPS)
                                    except Exception as _ce3:
                                        log(f"  chromium_3d route fallback: {_ce3}", show=True)
                                if not _c3d_ok:
                                    _dc.render_dark_route_zoom(_m_route.group(1), _m_route.group(2), _m_route.group(3), _dur_b, _bc_n, W, H, style, _pal_b, fps=render.FPS)
                            elif (not LONG) and _m_stmp and _m_num and not _bc_n.exists():
                                _nv = float(_m_num.group(1).replace(",", ""))
                                _dc.render_shorts_stamp_counter(_safe_trim(_clean_title(title, "FACT"), 32), 0, _nv, " " + _m_num.group(2), _m_stmp.group(1), _dur_b, _bc_n, W, H, style, _pal_b, fps=render.FPS)
                            elif LONG and _yr_m and not _bc_n.exists():
                                _dc.render_scrolling_timeline_bar(_yr_m.group(1), _safe_trim(_ltxt, 78), _dur_b, _bc_n, W, H, style, _pal_b, bg_path=_pick_topic_bg(found, work), fps=render.FPS)
                            elif yes(style.get("skia_camera_engine", "haan")) and _m_stmp and not _bc_n.exists():
                                try:
                                    from cine import skia_camera as _skc
                                    _skc.render_skia_board(
                                        str(_bc_n),
                                        title=_safe_trim(_clean_title(title, "EVIDENCE"), 44),
                                        highlight_text=_safe_trim(_ltxt, 76),
                                        stamp_text=_m_stmp.group(1),
                                        image_path=str(_pick_topic_bg(found, work) or ""),
                                        duration=_dur_b,
                                        aspect="16:9" if LONG else "9:16",
                                        style=style,
                                    )
                                except Exception as _ske:
                                    log(f"  skia_camera fallback: {_ske}", show=True)
                            if _bc_n.exists() and _bc_n.stat().st_size > 8000:
                                _doc_forced = {"kind": "video", "path": _bc_n, "credit": "", "src": "kinetic card", "ss": 0.0, "beat_sfx": "whoosh"}
                                _DOC_BEATS["v94"] = int(_DOC_BEATS.get("v94", 0)) + 1
                                _DOC_BEATS["last_line"] = i
                    except Exception as _dbe:
                        log(f"   (doc beat skip: {_dbe})", show=False)
                if _doc_forced is not None:
                    it = _doc_forced
                    continue_normal = False
                else:
                    continue_normal = True
                if not continue_normal:
                    pass
                elif j < len(items):
                    cand_it = items[j]
                    # v4.30 UNIVERSAL NO-REPEAT GUARD (BOTH videos AND photos!): never repeat the same photo/clip across scenes!
                    if cand_it.get("dir"):
                        pass                              # v5.0: Director ne pehle hi jaanch + repeat-check kar liya
                    elif cand_it.get("kind") in ("video", "image") and not str(cand_it.get("src", "")).startswith(("kinetic", "map", "blender")):
                        if _UG.is_duplicate(cand_it):
                            alt_unused = [x for x in items[j + 1:] if not _UG.is_duplicate(x)]
                            if alt_unused:
                                cand_it = alt_unused[0]
                            else:
                                # v4.30: Generate a fresh 35mm candid AI scene instead of repeating the same stock photo/video!
                                _dup_replaced = False
                                if yes(style.get("ai_visual_auto", "haan")):
                                    try:
                                        import cloud_visuals as _cv_dup
                                        _q_dup = str(sources.SHOW.get(i) or (eng[i] if i < len(eng) and eng[i] else s.get("script") or s["text"]))
                                        _ai_dup = _cv_dup.generate_scene_image(f"candid documentary shot, {_q_dup}, shot {j+1}", work / "ai_visuals",
                                                                               topic=_clean_title(title, ""), W=W, H=H, keys=keys)
                                        if _ai_dup and Path(_ai_dup).exists():
                                            cand_it = {"kind": "image", "path": Path(_ai_dup), "credit": "", "src": "cloud flux (unique)", "fullbleed": True}
                                            _dup_replaced = True
                                    except Exception:
                                        pass
                                if not _dup_replaced:
                                    try:
                                        from cine import doc_cards as _dcd, bible as _bibd
                                        _dup_mp4 = work / "shots" / f"doc_uniq_{i:02d}_{j}.mp4"
                                        if not _dup_mp4.exists():
                                            _pal_d = _bibd.build(lines, eng, style)["palette"]
                                            _lt = str(s.get("script") or s["text"] or "")
                                            _kw_d = str(sources.KEYW.get(i) or "")
                                            # v5.4.2: NEVER put fake newspaper card on non-news duplicate lines!
                                            if re.search(r"(रिपोर्ट|खबर|अखबार|कोर्ट|सुप्रीम|सरकार|ब्रेकिंग|report|news|court|study|announced)", _lt, re.I):
                                                yes(style.get("fact_brief_overlay", "nahi")) and _dcd.render_news_highlight(_safe_trim(_clean_title(title, "FACT BRIEF"), 28), _safe_trim(_lt, 110),
                                                                           _kw_d, max(1.0, pts[j + 1] - pts[j] + 0.15),
                                                                           _dup_mp4, W, H, style, _pal_d, fps=render.FPS)
                                            else:
                                                from cine import cards as _cd_d
                                                _cd_d.render_word(_safe_trim(_kw_d or _clean_title(title, "KEY FACT"), 22), "" if yes(style.get("_vf", "nahi")) else _safe_trim(_lt, 68),
                                                                  max(1.0, pts[j + 1] - pts[j] + 0.15), _dup_mp4, W, H, style, _pal_d, fps=render.FPS)
                                        cand_it = {"kind": "video", "path": _dup_mp4, "credit": "", "src": "kinetic card", "ss": 0.0}
                                    except Exception:
                                        cand_it = items[j]  # guaranteed non-None safe fallback
                    it = cand_it if cand_it is not None else items[j]
                    # v3.34 EXACT-SCENE UPGRADE: if stock clip has weak relevance (<0.23) and Cloud Flux is ON,
                    # generate the EXACT scene demanded by the script line instead of showing generic trees/flags!
                    # v3.55 UNIVERSAL ANY-TOPIC VISUAL ROUTER (zero hardcoded topics — works for ANY niche!)
                    _rp_i = sources.RAW_PLAN.get(i) or {}
                    _ft_ai = str(_rp_i.get("footage_type") or "").lower()
                    _vmode = str(_rp_i.get("visual_mode") or "").upper()
                    _needs_ai = bool(USER_AI_HINT.get(i)) or (_vmode == "AI_SCENE") or (_ft_ai in ("3d", "graphic", "ai"))
                    _weak_stock = (it is not None and it.get("score") is not None and float(it.get("score") or 1.0) < 0.30)   # v7.2: purana niyam wapas
                    # v3.66 FIX (sabse badi wajah "visual match nahi"): pehle score < 0.30 pe ASLI clip bhi AI photo se
                    # badal jaati thi (CLIP me sahi clip bhi 0.22-0.30 hoti hai). Ab visual_brain tay karta hai.
                    _ai_ok = (_needs_ai or _weak_stock) and not (it is not None and it.get("dir"))
                    if _ai_ok and it is not None:
                        try:
                            import visual_brain as _vbr
                            _ai_ok = _vbr.allow_ai_override(i, it, _needs_ai, bool(USER_AI_HINT.get(i)), style)
                            # v4.26 WEAK-SHOT AUTO-AI UPGRADE (100% FREE Pollinations Flux, zero card!):
                            # If best stock/YT match is genuinely weak (<0.255) on a non-celebrity line (allow_ai_fill=True),
                            # upgrade to exact 9:16 photorealistic AI scene instead of showing irrelevant stock!
                            _sc_now = float(it.get("score") or 1.0) if it.get("score") is not None else 1.0
                            _src_now = str(it.get("src", "")).lower()
                            _auto_ai_cap = 6 if LONG else 3
                            if (not _ai_ok and _sc_now < 0.255
                                    and getattr(main, "_weak_ai_cnt", 0) < _auto_ai_cap
                                    and not _src_now.startswith(("wikimedia", "thing:", "chehra", "kinetic", "map", "blender", "nasa", "cloud", "ai explainer"))
                                    and _vbr.allow_ai_fill(i, style)):
                                _ai_ok = True
                        except Exception:
                            _ai_ok = bool(USER_AI_HINT.get(i))
                    if (it is not None and yes(style.get("ai_visual_auto", "haan"))
                            and j == 0 and _ai_ok
                            and not str(it.get("src", "")).startswith(("kinetic", "map", "blender", "nasa", "cloud"))):
                        try:
                            import cloud_visuals as _cv2
                            from cine import doc_cards as _dc2, bible as _bib2
                            _q_exact = str(USER_AI_HINT.get(i) or _rp_i.get("ai_prompt") or sources.SHOW.get(i) or (eng[i] if i < len(eng) and eng[i] else s.get("script") or s["text"]))
                            _ai_ex = _cv2.generate_scene_image(_q_exact, work / "ai_visuals", topic=_clean_title(title, ""), W=W, H=H, keys=keys, variation=(i * 11 + j + 3), force=bool(USER_AI_HINT.get(i)))
                            if _ai_ex:
                                # v3.59 + v4.26: Full-screen immersive AI scene (smooth Ken Burns, no repetitive dark box!)
                                if not USER_AI_HINT.get(i):
                                    main._weak_ai_cnt = getattr(main, "_weak_ai_cnt", 0) + 1
                                it = {"kind": "image", "path": _ai_ex, "credit": "", "src": "cloud flux", "fullbleed": True}
                        except Exception:
                            pass
                    if it is not None:
                        if it.get("kind") == "image":
                            _ip_str = str(it.get("path") or "")
                            if _ip_str in _USED_IMGS and not (i in face_lines) and not it.get("dir"):
                                try:
                                    import cloud_visuals as _cv_unq
                                    _q_u = str(sources.SHOW.get(i) or (eng[i] if i < len(eng) and eng[i] else s.get("script") or s["text"]))
                                    _ai_u = _cv_unq.generate_scene_image(_q_u, work / "ai_visuals", topic=_clean_title(title, ""),
                                                                         W=W, H=H, keys=keys, variation=(len(_USED_IMGS) + i * 13 + j + 5))
                                    if _ai_u and Path(_ai_u).exists():
                                        it = {"kind": "image", "path": Path(_ai_u), "credit": "", "src": "cloud flux (unique)", "fullbleed": True}
                                        _ip_str = str(_ai_u)
                                except Exception:
                                    pass
                            if _ip_str:
                                _USED_IMGS.add(_ip_str)
                        _UG.register(it)
                elif items:
                    _beat_ai_done = False
                    # v4.32: First check unused VIDEO clips (video preference over image!), then fresh AI beat
                    _unused_vids = [x for x in items if x.get("kind") == "video" and not _UG.is_duplicate(x)]
                    if _unused_vids:
                        it = dict(_unused_vids[0])
                        _beat_ai_done = True
                    elif (VMODE_AI or yes(style.get("ai_visual_auto", "haan"))) and j >= 1 and (i not in face_lines):
                        try:
                            import cloud_visuals as _cv_b2
                            _q_b2 = str(sources.SHOW.get(i) or (eng[i] if i < len(eng) and eng[i] else s.get("script") or s["text"]))
                            _ai_b2 = _cv_b2.generate_scene_image(f"different documentary angle, candid real-world shot, {_q_b2}, beat {j+1}",
                                                                 work / "ai_visuals", topic=_clean_title(title, ""), W=W, H=H, keys=keys, variation=(i * 11 + j + 3))
                            if _ai_b2 and Path(_ai_b2).exists():
                                it = {"kind": "image", "path": Path(_ai_b2), "credit": "", "src": "cloud flux (beat)", "fullbleed": True}
                                _beat_ai_done = True
                        except Exception:
                            pass
                    if not _beat_ai_done:
                        vids = [x for x in items if x["kind"] == "video"]
                        if vids:
                            it = dict(vids[j % len(vids)])     # video ka alag hissa (video preferred over repeating image!)
                        else:
                            # v4.35 GLOBAL ZERO PHOTO REPEAT GUARANTEE (blocks A->A AND A->B->A across entire video!)
                            _cand_p = str(items[0].get("path") or "")
                            if _cand_p and _cand_p in _USED_IMGS:
                                if plan:
                                    plan[-1] = (plan[-1][0], pts[j + 1], plan[-1][2])
                                    continue
                            it = dict(items[0])
                else:
                    # v3.1: static Hindi text card NAHI (upar faltu Hindi likha aata tha) -> chalta kinetic keyword card
                    it = None
                    _ai_fill_item = None
                    try:
                        from fallback_visuals import key_phrase
                        from cine import cards as _cards, doc_cards as _dc, bible as _bible
                        kc = work / "shots" / f"kcard_{i:02d}_{j}.mp4"
                        if not kc.exists():
                            _pal = _bible.build(lines, eng, style)["palette"]
                            _kw = sources.KEYW.get(i) or key_phrase(s.get("script") or s["text"])
                            _dur_k = max(0.8, pts[j + 1] - pts[j] + 0.2)
                            _txt_line = str(s.get("script") or s["text"] or "")
                            # v3.22 FREE CLOUD AI VISUAL: generate exact scene visual (0% GPU load) + 2.5D Parallax!
                            _ai_img = None
                            _fill_ok = True
                            try:
                                import visual_brain as _vbf
                                _fill_ok = _vbf.allow_ai_fill(i, style)   # v3.66: asli insaan ki nakli photo nahi
                            except Exception:
                                pass
                            # v4.22 ZERO-BLANK SMART AI FALLBACK: When no real photo/video matched a line,
                            # auto-trigger 30fps AI Explainer (for mechanisms/processes/stats) or photorealistic AI Scene (even if line has numbers!)
                            _auto_exp_done = False
                            if _fill_ok and yes(style.get("ai_explainer", "haan")) and not hasattr(main, "_auto_exp_cnt"):
                                main._auto_exp_cnt = 0
                            _auto_exp_cap = 2 if LONG else 1
                            _is_concept_line = bool(re.search(
                                r"(कैसे|काम करता|सिस्टम|सर्वर|डेटा|तकनीक|सेंसर|कानून|नियम|ग्लिच|मैकेनिज्म|प्रोसेस|प्रक्रिया|नेटवर्क|सॉफ्टवेयर|ट्रैक|how|works|system|server|data|process|rule|network|law)",
                                _txt_line, re.I
                            ))
                            if _fill_ok and yes(style.get("ai_explainer", "haan")) and _is_concept_line and getattr(main, "_auto_exp_cnt", 0) < _auto_exp_cap and _dur_k >= 2.2:
                                try:
                                    from cine import ai_explainer as _aiexp_fb
                                    _exp_prompt = (eng[i] if i < len(eng) and eng[i] else _txt_line)
                                    log(f"   ✨ line {i+1}: koi stock nahi mila -> auto 30fps AI Explainer bana raha hoon...")
                                    if _aiexp_fb.render_explainer(str(_exp_prompt)[:160], _txt_line, _dur_k, kc, W, H, style, keys, bg_path=_pick_topic_bg(found, work)):
                                        main._auto_exp_cnt = getattr(main, "_auto_exp_cnt", 0) + 1
                                        _auto_exp_done = True
                                except Exception as _aefb:
                                    log(f"   (auto ai explainer fallback skip: {str(_aefb)[:70]})", show=False)
                            if (not _auto_exp_done) and _fill_ok and yes(style.get("ai_visual_auto", "haan")):
                                try:
                                    import cloud_visuals as _cv
                                    _q_desc = (eng[i] if i < len(eng) and eng[i] else _txt_line)
                                    _ai_img = _cv.generate_scene_image(_q_desc, work / "ai_visuals", topic=_clean_title(title, ""), W=W, H=H, keys=keys, variation=(i * 11 + j + 3))
                                except Exception as _cve:
                                    log(f"   (cloud visual skip: {_cve})", show=False)
                            if _auto_exp_done:
                                pass
                            elif _ai_img:
                                # v6.28: AI photo ke peeche Hindi keyword NAHI – seedhi photo + camera motion (render deta hai)
                                _ai_fill_item = {"kind": "image", "path": Path(_ai_img), "credit": "", "src": "cloud flux (fill)",
                                                 "fullbleed": True}
                            elif yes(style.get("documentary_mode", "haan")):
                                if re.search(r"\d", str(_kw)):
                                    _stmp = "ALERT" if re.search(r"(खतरनाक|danger|scam|बैन|ban)", _txt_line, re.I) else ""
                                    _dc.render_stat_pro(str(_kw), _clean_title(title, "KEY FACT")[:28], _dur_k, kc, W, H, style, _pal,
                                                        sub="", stamp=_stmp, fps=render.FPS, bg_path=_pick_topic_bg(found, work))   # v6.28: bolne wali line likhna band
                                else:
                                    # v5.4: NEVER put fake newspaper card as filler on non-news lines — use clean broadcast card!
                                    # v6.28: filler card par bolne wali Hindi line nahi likhte (subtitle me pehle se hai)
                                    _cards.render_word(str(_kw)[:22] or _clean_title(title, "KEY FACT")[:22], "", _dur_k, kc, W, H, style, _pal, fps=render.FPS)
                            else:
                                _cards.render_word(_kw, "", _dur_k, kc, W, H, style, _pal, fps=render.FPS)
                        it = {"kind": "video", "path": kc, "credit": "", "src": "kinetic card", "ss": 0.0}
                        if _ai_fill_item is not None:
                            it = _ai_fill_item
                    except Exception as _ke:
                        log(f"   (kinetic card fail: {_ke})", show=False)
                    if it is None:
                        card = work / "shots" / f"card_{i:02d}_{j}.jpg"
                        render.text_card((sources.KEYW.get(i) or _clean_title(title, "THE VIRAL GYAAN"))[:26], card, W, H, i)
                        it = {"kind": "image", "path": card, "credit": ""}
                if not isinstance(it, dict):
                    _fb_card = work / "shots" / f"card_safe_{i:02d}_{j}.jpg"
                    if not _fb_card.exists():
                        render.text_card((sources.KEYW.get(i) or _clean_title(title, "THE VIRAL GYAAN"))[:26], _fb_card, W, H, i)
                    it = {"kind": "image", "path": _fb_card, "credit": "", "src": "safe fallback"}
                _hook_on = yes(style.get("hf_hook", "haan")) or yes(style.get("hook_text", "haan"))
                if it.get("hero"):
                    # v3.1: naam patti sirf video me PEHLI baar; har hero shot alag camera move (ek jaisa nahi)
                    en_ = it.get("entity") or ""
                    if en_ in NAME_SHOWN or j > 0: it = dict(it, show_name=False)
                    # v3.15 FIX (15 Nov: shuru me 3 text ek saath – hook title + bada naam + naam patti, Yash ka
                    # chehra dhak gaya): hook ke 3.2 sec tak naam patti / peeche wala bada text NAHI
                    if _hook_on and pts[j] < 3.2: it = dict(it, show_name=False)
                    NAME_SHOWN.add(en_)
                    if it.get("show_name", True) is not False and en_:
                        try:                                # v8.9: ek naam ek hi baar (NARENDRA MODI x2 nahi)
                            import v89_guard as _v89n
                            if _v89n.sw("ek_naam_ek_baar") and _v89n.name_seen(en_):
                                it = dict(it, show_name=False)
                            else:
                                _v89n.mark_name(en_)
                        except Exception:
                            pass
                    if it.get("show_name", True) is not False and en_:
                        NAME_T.append((pts[j], pts[j] + 2.8))
                    HERO_N[0] += 1
                    it = dict(it, motion=("depth_push", "pan", "pull_out")[HERO_N[0] % 3], seed=HERO_N[0])   # card-frame nahi
                if (it.get("hero") and it.get("role") != "logo" and j == 0 and SB and i < len(SB) and SB[i].get("kw")
                        and yes(style.get("allow_text_behind", "nahi"))     # v8.9: photo ke peeche bada kata naam (BENGALU) band
                        and not (_hook_on and pts[j] < 3.2)
                        and SB[i].get("kind") != "name" and re.match(r"^[A-Z0-9%₹ .,-]+$", str(SB[i]["kw"]))):
                    it = dict(it, kw_behind=SB[i]["kw"]); KW_BEHIND.add(i)   # v3.1: keyword subject ke peechhe
                if it.get("face"): it = dict(it, ss=pts[j])
                if it.get("whole"): it = dict(it, ss=0.0)
                if it.get("kind") == "image":
                    IMG_USED[_ukey(it)] = IMG_USED.get(_ukey(it), 0) + 1
                    if not it.get("focus_text"):          # v3.13: crop/camera line ke subject ki taraf
                        try:
                            import identity_lock as _il
                            _mn = (LOCK or {}).get("main_subject") or ""
                            it = dict(it, focus_text=(it.get("entity") or _il.kw_show(eng[i], _mn) or _mn)[:70])
                        except Exception:
                            pass
                plan.append((pts[j], pts[j + 1], it))
                if j == 0: line_start[len(plan) - 1] = i
                if it.get("credit") and it["credit"] not in credits:
                    credits.append(it["credit"])

        # v6.6 PLAN GUARD: poori video me ZERO repeat + Shorts me koi shot 2s se lamba nahi (naya, usi line ka visual)
        try:
            import plan_guard as _pg
            _pools = {}
            try:
                import director as _dpool
                _pools = {int(k_): list(v_ or []) for k_, v_ in (_dpool.STATE.get("pool") or {}).items()}
                _bprompts = {i_: [b_.get("ai") or b_.get("show") for b_ in (bs_ or [])]
                             for i_, bs_ in (_dpool.STATE.get("beats") or {}).items()}
            except Exception:
                _bprompts = {}
            for i_ in range(len(sents)):              # director ke bina: line ke na-lage asli visual bhi spare
                _used_p = {str(x_[2].get("path")) for x_ in plan if isinstance(x_[2], dict)}
                _pools.setdefault(i_, [])
                _pools[i_] += [x_ for x_ in (found[i_][0] if i_ < len(found) else []) or []
                               if x_.get("kind") in ("video", "image") and str(x_.get("path")) not in _used_p
                               and not x_.get("whole") and not x_.get("face")]
                if not _bprompts.get(i_):
                    _bprompts[i_] = [str(sources.SHOW.get(i_) or (eng[i_] if i_ < len(eng) else "") or "")]

            def _pg_ai(prompt, seed):
                _li = seed // 53
                try:
                    import visual_brain as _vbg
                    if not _vbg.allow_ai_fill(_li, style):
                        return None                    # asli insaan ki nakli AI photo nahi
                except Exception:
                    pass
                if _li in sources.NO_AI_PHOTO or not yes(style.get("ai_visual_auto", "haan")):
                    return None
                import cloud_visuals as _cvg
                return _cvg.generate_scene_image(prompt, work / "ai_visuals", topic=_clean_title(title, ""), W=W, H=H,
                                                 keys=keys, variation=seed, raw=True)
            plan, line_start, _PG_REP = _pg.guard(plan, line_start, sents, style, long_mode=LONG, pools=_pools,
                                                  beat_prompts=_bprompts, ai_fn=_pg_ai)
        except Exception as _pge:
            log(f"   (plan guard skip: {str(_pge)[:120]})")
        # ---------------- 4) render shots
        log(f"4) {len(plan)} scenes edit kar raha hoon (zoom, flash)...")
        files = []
        eh = int(num(style, "effect_har", 0, 10))
        import motion
        tb = motion.TransitionBank() if yes(style.get("transition", "haan")) else None
        if tb is not None and style.get("_tr_kw"):
            tb.pref_kw = style["_tr_kw"]                 # v6.6: Nitish/Dhruv spec wale transitions pehle
        # v2.1: references jaisa – line ke andar seedhe fast cuts; transition sirf jab baat badle
        gap = num(style, "transition_gap", 1.5, 30)
        lo_g, hi_g = max(1.5, gap - 0.5), gap + 0.5
        if tb and tb.all:
            log(f"   transitions: {len(tb.all)} " + ("(lambi video: sirf naya section shuru hone pe)" if LONG
                                                    else f"(har {lo_g:.1f}-{hi_g:.1f} second, clip badalne pe)"))
        else:
            tb = None
        FACT = re.compile(r"(पहला|पहली|दूसरा|दूसरी|तीसरा|तीसरी|चौथा|आखिरी|लेकिन|पर असली|और सुनो|सुनो|फैक्ट|fact)", re.I)
        cycle = [e for e, k in (("punch", "zoom"), ("shake", "shake")) if yes(style.get(k, "haan"))]
        if not tb and yes(style.get("flash", "haan")):
            cycle = ["flash"] + cycle
        effects = []   # (time, effect, sound-flag/transition)
        jobs = []      # v2.18: shots baad me ek saath banenge
        EB = None                                     # v8.0 EDITOR BRAIN: line ka matlab + photo ke andar subject -> editing
        if yes(style.get("edit_brain", "haan")):
            try:
                if EBS.get("s") is None:
                    from cine import editbrain as _ebm
                    EBS["s"] = _ebm.Session(sents, eng, style, keys, work, W, H, render.FPS,
                                            topic=" ".join(topic_kw) if isinstance(topic_kw, list) else str(topic_kw),
                                            title=_clean_title(title, ""), category=style.get("category") or "",
                                            log=log)
                EB = EBS["s"]
                EB.prepare(plan, line_start)
                if not EB.on:
                    EB = None
            except Exception as _ebe:
                log(f"   ⚠️ Editor Brain band (purani editing chalegi): {str(_ebe)[:120]}", show=True)
                EB = None
        last_tr = -99.0; inner = 0
        INK = []; last_ink = -99.0                   # v2.15: laal ink-splash transition ke time
        try:                                          # v2.17: pro motion recipes (3D photo, card flip, whip...)
            import recipe
            recipe.CARD_EFFECTS["on"] = style.get("card_effects", "nahi")
            _rall = recipe.load_all() if PRO else {}
            _blk = edit_style.fx_blocked(style)              # v3.16: tyohaar pe 'mystery_dust' jaisa effect nahi
            CH = recipe.Chooser(style, {k_: v_ for k_, v_ in _rall.items() if k_ not in _blk})
            if CH.on and CH.r and yes(style.get("effect_director", "haan")):      # v2.17b: line ka matlab/mood
                if qc_round == 0 or DPLAN.get("v") is None:
                    DPLAN["v"] = recipe.director_plan([s_.get("script") or s_["text"] for s_ in sents], CH.r,
                                                      keys.get("GEMINI"), CH.max)
                CH.plan = DPLAN["v"]
                if AIPLAN:                                  # v3.16: aapke AI app ka effect chunav pehle
                    _map = {"3d_photo": "3d_photo", "glow": "cinematic_glow", "punch_zoom": "zoom_hit",
                            "slow_zoom_out": "zoom_out_reveal"}
                    _ap = {i_: _map[x_["effect"]] for i_, x_ in AIPLAN.items()
                           if _map.get(x_.get("effect")) in CH.r and i_ < len(sents) - 1}
                    if _ap: CH.plan = dict(list(_ap.items())[:CH.max])
                if CH.plan is not None:
                    log(f"   🎬 Edit Director ne {len(CH.plan)} jagah effect chune (line ka matlab dekh ke)")
        except Exception as e:
            CH = None; log(f"   (motion effects band: {e})", show=False)
        used_fx = []; plan_look = {}

        def _ai_tr(li):
            return str((AIPLAN.get(li) or {}).get("transition") or "") if li is not None else ""

        def _cur_line(n_):
            ks_ = [k_ for k_ in line_start if k_ <= n_]
            return line_start[max(ks_)] if ks_ else 0
        ink_on = False                               # v2.17: laal ink/dhuan effect hata diya (user: kaam ka nahi)
        ink_gap = num(style, "ink_gap", 3, 60) if style.get("ink_gap") else 8.0
        lo_g, hi_g = max(1.5, gap - 0.5), gap + 0.5      # v2.5: gap=2.5 -> har 2-3 second
        next_gap = random.uniform(lo_g, hi_g)
        # v3.47 PRO J-CUT FLOW: shift visual cut 0.18s earlier on clean sentence starts so video flows smoothly
        if yes(style.get("pro_editing", "haan")) and len(plan) >= 3:
            _jplan = list(plan)
            for _jn in range(1, len(_jplan)):
                if _jn in line_start:
                    _pa, _pb, _pit = _jplan[_jn - 1]
                    _ca, _cb, _cit = _jplan[_jn]
                    _is_card_c = str(_cit.get("src", "")).lower().startswith(("kinetic", "doc", "remotion", "blender", "news", "map", "cloud"))
                    if not _is_card_c and _ca > 2.8 and (_pb - _pa) >= 1.4 and (_cb - _ca) >= 1.2:
                        _shift = 0.14
                        _jplan[_jn - 1] = (_pa, round(_pb - _shift, 3), _pit)
                        _jplan[_jn] = (round(_ca - _shift, 3), _cb, _cit)
            plan = _jplan
        if _LD_ON:                                     # v7.0 LINE DIRECTOR: shabd ke time pe premium parat
            try:
                import line_director as _lda
                plan = _lda.attach(plan, line_start, sents, style, long_mode=LONG)
                _lda.render_all(plan, W, H, render.FPS, work)
            except Exception as _lae:
                log(f"   (Line Director parat skip: {str(_lae)[:100]})")
        # v6.37 NON-TEMPLATE COMPOSABLE PRO STORY COMPOSER (Line-Intent + Anti-Clutter + Tactile Layers + 6-Layer J-Cut SFX)
        _PRO_COMP_BY_LINE = {}
        if yes(style.get("pro_story_composer", "haan")):
            try:
                import pro_composer as _pro_comp
                _pc_cues = _pro_comp.plan_story_composition(sents, found, style, long_mode=LONG, title=title)
                if _pc_cues:
                    style["_pro_audio_cues"] = _pc_cues           # SFX cues (aapke sound effects) waise hi
                for _li_p in range(min(len(sents), len(found))):
                    _its_p = (found[_li_p][0] if isinstance(found[_li_p], (list, tuple)) and found[_li_p] else []) or []
                    if _its_p and isinstance(_its_p[0], dict) and _its_p[0].get("pro_comp"):
                        if _LD_ON:                              # v7.0: LD chalu -> purani Hindi PIL parat nahi
                            _its_p[0].pop("pro_comp", None)
                        else:
                            _PRO_COMP_BY_LINE[_li_p] = _its_p[0]["pro_comp"]
                if _LD_ON:                                      # plan ke items me bhi (same dict / copy dono)
                    plan = [(a_, b_, ({k_: v_ for k_, v_ in it_.items() if k_ != "pro_comp"} if isinstance(it_, dict) else it_))
                            for a_, b_, it_ in plan]
            except Exception as _pce:
                log(f"   ⚠️ pro_story_composer plan skip: {str(_pce)[:80]}", show=False)
        for n, (a, b, it) in enumerate(plan):
            if n in line_start and line_start[n] in _PRO_COMP_BY_LINE and isinstance(it, dict) and not it.get("pro_comp"):
                it = dict(it, pro_comp=_PRO_COMP_BY_LINE[line_start[n]])
            eff = None; trans = None
            t_cut = round(a * render.FPS) / render.FPS
            new_line = n in line_start
            big = new_line and bool(FACT.search(sents[line_start[n]]["text"]))
            # v3.42 PRO DOCUMENTARY PACING: no random flash/transition spam!
            # Clean hard cuts on normal shots; real transitions ONLY at motivated narrative beats (min 6.5s gap)
            # and ALWAYS paired with a clean synced whoosh sound.
            every_cut = yes(style.get("flash_har_clip", "nahi"))
            sec_start = new_line and line_start[n] in {i for i, _ in SECTIONS}
            li_ = line_start.get(n)
            _pro_ed = yes(style.get("pro_editing", "haan"))
            _min_tr_gap = num(style, "transition_min_gap", 2.0, 20.0) if style.get("transition_min_gap") else (6.5 if _pro_ed else 3.0)
            _in_safe_win = (t_cut >= 2.5) and (t_cut <= max(3.0, total - 4.0))
            _scene_shift = False
            if new_line and SCENES and li_ is not None and li_ > 0 and li_ < len(SCENES):
                _prev_m = SCENES[li_ - 1].get("emotion") or SCENES[li_ - 1].get("domain")
                _curr_m = SCENES[li_].get("emotion") or SCENES[li_].get("domain")
                _scene_shift = bool(_curr_m and _curr_m != _prev_m)
            _motivated_beat = new_line and _in_safe_win and (
                sec_start or big or _scene_shift or (_ai_tr(li_) not in ("", "cut"))
            )
            want_ink = ink_on and n > 0 and new_line and (
                any(nm == "ink" for nm, _ in FX.get(li_, [])) or bool(it.get("whole"))
                or (big and not LONG and t_cut - last_ink >= ink_gap))
            if want_ink and t_cut - last_ink >= 2.0:
                INK.append(t_cut); last_ink = t_cut; last_tr = t_cut
                effects.append((t_cut, "mark", "whoosh"))
            elif LONG:
                if sec_start and n > 0 and (t_cut - last_tr >= _min_tr_gap):
                    if tb:
                        trans = dict(tb.pick()); trans["gain"] = 1.0
                        effects.append((t_cut, "transition", trans))
                    last_tr = t_cut
                it = dict(it, kb=True)
            elif n > 0 and _motivated_beat and (t_cut - last_tr >= _min_tr_gap):
                want_tr = None
                if new_line and SCENES and line_start[n] < len(SCENES):
                    want_tr = SCENES[line_start[n]].get("transition")
                if new_line and _ai_tr(li_) == "cut":
                    want_tr = "cut"
                if MOODS_V and want_tr != "cut" and yes(style.get("mood_edit", "haan")):
                    _mm = _mood_of(line_start[n]) if new_line else "normal"   # v6.6: transition bhi mood ke hisaab se
                    if _mm == "sad" and want_tr in (None, "", "flash", "glitch", "whip", "zoom"):
                        want_tr = "fade"
                    elif _mm == "curious" and want_tr in (None, "", "flash", "glitch"):
                        want_tr = "light_leak"
                    elif _mm == "engaging" and want_tr in (None, "", "fade"):
                        want_tr = "whip"
                if tb and want_tr != "cut":
                    _tk = (n, str(it.get("path")))
                    trans = dict(PREV_TR[_tk]) if _tk in PREV_TR else dict(tb.pick(want_tr))
                    PREV_TR[_tk] = dict(trans)
                    trans["gain"] = 1.0
                    effects.append((t_cut, "transition", trans))
                    last_tr = t_cut
                elif every_cut and cycle and want_tr != "cut":
                    eff = cycle[0]
                    effects.append((t_cut, eff, "whoosh"))
                    last_tr = t_cut
            rc = None
            if CH and new_line and _mood_of(line_start[n]) == "sad" and yes(style.get("mood_edit", "haan")):
                pass                                   # v6.6: sad / serious line pe zoom-hit / flip jaisa effect nahi
            elif CH and new_line:
                li = line_start[n]; fl = FX.get(li, [])
                forced = next((v for nm, v in fl if nm == "fx" and v), None)
                busy = any(nm in ("label", "bubble", "list", "gola", "map", "news") for nm, _ in fl)
                rc = CH.pick(li, t_cut, sents[li].get("script") or sents[li]["text"], it,
                             who=sources.WHO.get(li), forced=forced, busy=busy)
                if rc and rc["transition"] and trans:           # pro niyam: ek cut pe ek hi transition
                    effects = [e_ for e_ in effects if e_[2] is not trans]; trans = None
                if rc and rc.get("sound") and yes(style.get("effect_sfx", "nahi")):
                    effects.append((t_cut, "mark", rc["sound"]))
            # v4.29: Documentary beat SFX (year slam / stat tick / news paper tear) + script-motivated AI SFX
            _b_sfx = it.get("beat_sfx") or (style.get("_sfx_accent") if str(it.get("src", "")).startswith("kinetic card") else "")
            if n > 0 and new_line and not trans and _b_sfx and not any(abs(e_[0] - t_cut) < 2.2 for e_ in effects):
                effects.append((t_cut + 0.04, "sfx", (_b_sfx, 0.52)))
            elif n > 0 and new_line and not trans and AIPLAN.get(li_, {}).get("sfx") in ("impact", "boom", "riser", "ding") \
                    and not any(abs(e_[0] - t_cut) < 2.2 for e_ in effects):
                _sx = {"impact": "boom"}.get(AIPLAN[li_]["sfx"], AIPLAN[li_]["sfx"])
                effects.append((t_cut, "sfx", (_sx, 0.48)))
            if new_line and SCENES and line_start[n] < len(SCENES) and yes(style.get("scene_look", "haan")):
                _sc = SCENES[line_start[n]]                         # v3.1: itihaas = B&W archive, khatra = laal tint
                # v3.16 FIX (log 16 Nov: Chhath Puja ki sunehri shaam B&W ho gayi – Gemini ne 'history' bola tha):
                # B&W archive look sirf jab line me sach me PURANA daur ho (saal <= 1995 / British / azadi /
                # world war / emergency...) aur edit style isse allow kare (tyohaar / tech / science me nahi).
                if _sc.get("domain") == "history" and not it.get("hero") and \
                        edit_style.archive_ok(sents[line_start[n]].get("script") or sents[line_start[n]]["text"],
                                              eng[line_start[n]] if line_start[n] < len(eng) else "", style):
                    it = dict(it, look="archive")
                elif _sc.get("emotion") == "danger": it = dict(it, look="danger")
                plan_look[line_start[n]] = it.get("look")
            elif not new_line and plan_look.get(_cur_line(n)):
                it = dict(it, look=plan_look[_cur_line(n)])
            if not it.get("look") and yes(style.get("mood_look", "haan")) and MOODS_V:
                try:                                   # v6.6: mood ka rang (sad = thanda/kam rang, curious = teal)
                    _lk = _mood_m.LOOK.get(_mood_of(_cur_line(n)))
                    if _lk and _lk in render.LOOKS and not it.get("user_pick_nolook"):
                        it = dict(it, look=_lk)
                except Exception:
                    pass
            if EB is not None:                          # v8.0: Editor Brain is shot ko edit karega?
                try:
                    _eb_it = EB.assign(n, it, _cur_line(n), float(a), float(b - a), bool(new_line), effects)
                    if isinstance(_eb_it, dict) and _eb_it.get("eb"):
                        it = _eb_it
                        if trans:                           # ek cut pe ek hi transition (Editor Brain ka apna entry)
                            effects = [e_ for e_ in effects if e_[2] is not trans]; trans = None
                        rc = None
                except Exception as _ebe:
                    log(f"   (editbrain shot {n+1} skip: {str(_ebe)[:80]})", show=True)
            fa = int(round(a * render.FPS)); fb = int(round(b * render.FPS))
            d = max(2, fb - fa) / render.FPS
            out = work / "shots" / f"shot_{n:03d}.mp4"
            jobs.append((n, it, d, out, eff, trans, rc, line_start.get(n)))
            files.append(out)

        # v2.18: shots EK SAATH (2-3) bante hain – pehle ek-ek karke banta tha (dheema)
        def _shot_key(job):
            n_, it_, d_, out_, eff_, trans_, rc_, li_ = job
            import hashlib as _hl
            keep = {k_: str(v_) for k_, v_ in (it_ or {}).items() if k_ in (
                "kind", "path", "ss", "crop_v", "motion", "kw_behind", "look", "show_name", "seed", "whole", "face", "kb", "pro_comp", "ov",
                "eb")}
            raw = json.dumps([n_, keep, round(d_, 3), eff_, (trans_ or {}).get("file") and str(trans_.get("file")),
                              (trans_ or {}).get("ss"), (rc_ or {}).get("name"), li_], sort_keys=True, default=str)
            return _hl.md5(raw.encode()).hexdigest()[:16]

        def do_shot(job):
            n_, it_, d_, out_, eff_, trans_, rc_, li_ = job
            _k = _shot_key(job)
            if _k in SHOT_DONE and Path(SHOT_DONE[_k]).exists():   # v3.6: pichhle round ka wahi shot – dobara mat banao
                shutil.copy(SHOT_DONE[_k], out_)
                done_s[0] += 1; REUSED[0] += 1
                return
            _do_shot(job)
            try:
                if Path(out_).exists() and n_ not in SHOT_FAIL:
                    keep_ = Path(out_).with_name(f"done_{_k}.mp4"); shutil.copy(out_, keep_); SHOT_DONE[_k] = str(keep_)
            except Exception:
                pass

        def _do_shot(job):
            n_, it_, d_, out_, eff_, trans_, rc_, li_ = job
            # Optional script-aware Blender scene rendering. Stock footage remains the
            # default; Blender failure safely falls back to the existing renderer.
            r_ = None
            blender_on = yes(style.get("blender3d_purana", "nahi"))   # v3.1: naya engine fallback_visuals.py me
            if blender_on and li_ is not None:
                try:
                    from cine import blender3d as _b3
                    _line = sents[li_].get("script") or sents[li_]["text"]
                    _kind = _b3.visual_type(_line)
                    if _kind != "cinematic":
                        _b_out = _b3.render_scene(out_, duration=d_, resolution=(W, H), kind=_kind)
                        r_ = bool(_b_out)
                        if r_: log(f"   🧊 Blender scene: {_kind} (shot {n_+1})", show=False)
                except Exception as _be:
                    log(f"   Blender fallback shot {n_+1}: {_be}", show=False)
            if not r_ and yes(style.get("resume_checkpoint", "haan")) and Path(out_).exists() and Path(out_).stat().st_size > 8000:
                log(f"   ♻️ shot {n_+1} checkpoint se liya ✓", show=False)
                r_ = out_
            if not r_ and EB is not None and isinstance(it_, dict) and it_.get("eb"):
                r_ = EB.render(it_, d_, out_, style, n_, render.enc_args(style), render.grade_vf(style))   # v8.0
            if not r_:
                if isinstance(it_, dict) and it_.get("eb"):
                    it_ = {k_: v_ for k_, v_ in it_.items() if k_ != "eb"}
                r_ = render.render_shot(it_, d_, out_, style, n_, eff_, trans_)
            if r_ and rc_ and li_ is not None:
                newp = recipe.apply(rc_, it_, out_, d_, W, H, style, work,
                                    sents[li_].get("script") or sents[li_]["text"], sources.KEYW.get(li_, ""))
                if newp:
                    os.replace(newp, out_); used_fx.append(f"line {li_+1}: {rc_['name']}")
            if not r_:
                card = work / "shots" / f"card_fix_{n_}.jpg"
                render.text_card((sources.KEYW.get(li_) if li_ is not None else "") or _clean_title(title, "THE VIRAL GYAAN")[:26], card, W, H, n_)
                render.render_shot({"kind": "image", "path": card}, d_, out_, style, n_)
                log(f"   ⚠️ shot {n_+1} nahi bana – fallback card laga (QC me likha jayega)")
                SHOT_FAIL.append(n_)
            try:                                       # v9.12 EXACT CUMULATIVE FRAME SYNC: zero audio-visual drift
                import shotfix
                _a_t, _b_t, _ = plan[n_]
                _exact_f = max(2, int(round(_b_t * render.FPS)) - int(round(_a_t * render.FPS))) if yes(style.get("exact_av_sync", "haan")) else max(2, int(round(d_ * render.FPS)))
                ok_, _ = shotfix.ensure(out_, _exact_f, W, H, render.enc_args(style), log)
                if not ok_: SHOT_FAIL.append(n_)
            except Exception as _se:
                log(f"   (shot guard skip: {_se})", show=False)
            done_s[0] += 1
            if done_s[0] % 5 == 0 or done_s[0] == len(jobs):
                log(f"   {done_s[0]}/{len(jobs)} scenes ✓")
        done_s = [0]; SHOT_FAIL = []; REUSED = [0]
        nw = int(num(style, "ek_saath_shots", 1, 4)) if style.get("ek_saath_shots") else \
            max(1, min(3, (os.cpu_count() or 2) // 2))
        if nw > 1:
            from concurrent.futures import ThreadPoolExecutor as _TPE
            with _TPE(max_workers=nw) as ex_:
                list(ex_.map(do_shot, jobs))
        else:
            for j_ in jobs: do_shot(j_)
        if REUSED[0]: log(f"   ⚡ {REUSED[0]}/{len(jobs)} shots pichhle round se wahi rakhe (dobara nahi banaye)")
        if EB is not None:                              # v8.0: Editor critic — kharab edit shot purane tareeke se
            try:
                for _bn in EB.critic(jobs):
                    _bj = next((j_ for j_ in jobs if j_[0] == _bn), None)
                    if not _bj:
                        continue
                    _n2, _it2, _d2, _o2, _e2, _t2, _r2, _l2 = _bj
                    _it2 = {k_: v_ for k_, v_ in (_it2 or {}).items() if k_ != "eb"}
                    if render.render_shot(_it2, _d2, _o2, style, _n2, _e2, None):
                        try:
                            import shotfix
                            shotfix.ensure(_o2, max(2, int(round(_d2 * render.FPS))), W, H, render.enc_args(style), log)
                        except Exception:
                            pass
            except Exception as _ce:
                log(f"   (editor critic skip: {str(_ce)[:80]})", show=True)
        if used_fx: log("   🎬 motion effects: " + ", ".join(used_fx))
        try:                                           # v3.6: EDL – har cut ki list (review + DaVinci ke liye)
            import edl as _edl
            EDL_CUTS[:] = _edl.build(plan, line_start, sents, render.SHOT_SS, files, effects)
        except Exception as _ee:
            log(f"   (EDL skip: {_ee})", show=False)
        lst = work / "list.txt"
        lst.write_text("".join(f"file 'shots/{f.name}'\n" for f in files), encoding="utf-8")
        joined = work / "joined.mp4"
        _cam_ok = False
        if yes(style.get("continuous_camera", style.get("ae_3d_camera", "haan"))) and len(files) >= 2:
            try:
                from cine import continuous_cam as _ccam
                _cam_ok = _ccam.join_continuous(files, joined, work, style, fps=render.FPS)
            except Exception as _ce:
                log(f"   (continuous cam skip: {_ce})", show=False)
        if not _cam_ok:
            run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst.name, "-c", "copy", joined.name], cwd=work)

        # ---------------- 5) captions, overlay, audio
        log("5) Captions, logo, sound effects, music laga raha hoon...")
        events = motion.find_events(sents, style, total)
        # v3.61: Suppress duplicate big number/year overlays during doc_stat / doc_news card windows (no 2011 stacked on News Card!)
        _card_wins = [(a_, b_) for (a_, b_, it_) in plan if it_ and any(k in str(it_.get("path", "")) for k in ("doc_stat_", "doc_news_"))]
        if _card_wins and events:
            events = [ev for ev in events if not (ev.get("type") in ("number", "year", "stat") and any((a_ - 0.5) <= float(ev.get("time", -9)) <= (b_ + 0.5) for a_, b_ in _card_wins))]
        try:
            if yes(style.get("emotion_memes", "nahi")) and (not LONG or yes(style.get("long_memes", "nahi"))):
                import emotion_fx as _efx
                _efx.plan_emotion_overlays(sents, total, work, busy=[(s_["start"], s_["end"]) for s_ in sents if any(str(x.get("src", "")).startswith(("kinetic", "map", "blender", "name card")) for x in (found[sents.index(s_)][0] if sents.index(s_) < len(found) else []))])
        except Exception as _efe:
            log(f"   (emotion fx skip: {_efe})", show=False)
        fx_ev = build_fx(sents, events, eng, total, W, H, style, work, joined, keys.get("GEMINI"), INK, PRO)
        if SB and BIBLE and yes(style.get("keyword_text", "haan")):
            try:                                   # v3.1: reference jaisa bada keyword (POISON / 30-35% / naam)
                from cine import kinetic
                own = set()                         # jin lines ka visual khud text dikhata hai -> wahan keyword nahi
                for i_, (its_, _k) in enumerate(found):
                    if any(str(x.get("src", "")).startswith(("kinetic card", "name card", "map", "blender3d"))
                           or x.get("role") == "logo" for x in its_):
                        own.add(i_)
                own |= KW_BEHIND
                seen_kw = set(); SBk = []
                for x in SB:                       # v3.1: ek keyword poori video me EK hi baar (CARRYMINATI x3 nahi)
                    k_ = str(x.get("kw") or "").upper()
                    if x["i"] in own or (k_ and k_ in seen_kw) or (k_ and k_.replace(" ", "") in
                                                                     {e_.upper().replace(" ", "") for e_ in NAME_SHOWN}):
                        SBk.append(dict(x, kw=None))
                    else:
                        SBk.append(x); seen_kw.add(k_)
                # v3.17 FIX (dono videos: "Internet Ka Jhatka" hook + "WORLD", "NVIDIA" naam patti + "12", "JENSEN Huang"
                # slide ke upar – ek saath 2-3 text). PRO NIYAM: screen pe ek waqt EK bada text.
                busy_k = list(NAME_T)
                if yes(style.get("hf_hook", "haan")) or yes(style.get("hook_text", "haan")):
                    busy_k.append((0.0, 3.4))
                # v3.51 ZERO DOUBLE-TEXT FIX: never draw kinetic/number ASS text on top of Documentary/Stat/News/Polaroid cards!
                for _pa, _pb, _pit in plan:
                    _psrc = str((_pit or {}).get("src") or "").lower()
                    _ppath = str((_pit or {}).get("path") or "").lower()
                    if any(k in _psrc or k in _ppath for k in ("kinetic", "doc_", "kcard_", "remotion", "blender", "polaroid", "news", "stat", "card_")):
                        busy_k.append((max(0.0, _pa - 0.15), _pb + 0.15))
                GENERIC = {"WORLD", "DUNIYA", "SHOCKING", "AMAZING", "BIG", "BADA", "BADI", "HUGE", "NEW", "REAL", "TRUTH",
                           "SACH", "SECRET", "MYSTERY", "FACT", "FACTS", "INTERNET", "VIDEO", "PEOPLE", "LOG", "THING",
                           "SURPRISE", "HAIRAAN", "CHAUKANE", "UNBELIEVABLE", "INCREDIBLE", "WOW", "TODAY", "AAJ"}
                SBk = [dict(x, kw=None) if str(x.get("kw") or "").strip().upper() in GENERIC else x for x in SBk]
                if yes(style.get("hook_line1_only", "haan")) and (yes(style.get("hf_hook", "haan")) or yes(style.get("hook_text", "haan"))):
                    # v8.9: Line 1 ka saal/number hook title me hai -> keyword typography me dobara "2016" nahi
                    SBk = [dict(x, kw=None) if (x.get("i") == 0 and re.search(r"\d", str(x.get("kw") or ""))) else x for x in SBk]
                try:                                     # v8.9: ek frame me caption ke alawa EK hi text – Editor Brain label/saal
                    _jb_v89 = {j_[0]: j_[1] for j_ in jobs if isinstance(j_[1], dict)}
                    for _n_v, (_pa_v, _pb_v, _pit_v) in enumerate(plan):
                        _eb_v = (_jb_v89.get(_n_v) or {}).get("eb") or {}
                        if isinstance(_eb_v, dict) and (_eb_v.get("label") or _eb_v.get("year") or _eb_v.get("number")):
                            busy_k.append((max(0.0, _pa_v - 0.15), _pb_v + 0.15))
                except Exception:
                    pass
                kin = kinetic.events(SBk, sents, total, W, H, BIBLE, render.ass_time, style, busy_k)
                fx_ev = list(fx_ev) + kin
                for x in (SBk if yes(style.get("keyword_sfx", "haan")) else []):
                    if x.get("kw") and x["i"] < len(sents):   # v3.1: bade keyword pe saaf DING (boom kharab laga)
                        # v3.45: Script-aware keyword SFX (numbers/money -> click/ding, archival/text -> paper; never random)
                        _ktxt = str(sents[x["i"]].get("script") or sents[x["i"]]["text"] or "")
                        _kw_snd = style.get("keyword_sound") or ("ding" if re.search(r"[0-9०-९₹$%]|करोड़|लाख|मिलियन|बिलियन", _ktxt) else "paper")
                        effects.append((sents[x["i"]]["start"] + 0.08, "sfx", (_kw_snd, 0.38)))
                log(f"   🔤 keyword typography: {sum(1 for x in SBk if x.get('kw'))} lines", show=False)
            except Exception as e:
                log(f"   (keyword typography skip: {e})", show=False)
        if PRO:                                   # v2.15: purane PNG arrow/gola ki jagah naya pro gola
            events = [e for e in events if e["kind"] not in ("arrow", "circle")
                      and (e["kind"] != "x" or yes(style.get("x_nishaan", "nahi")))]     # v2.17: laal ❌ bhi band
        # v3.51: Remove `number` ASS popups that would overlap Documentary/Fact/Stat cards!
        _card_wins = [(max(0.0, _pa - 0.15), _pb + 0.15) for _pa, _pb, _pit in plan
                      if any(k in (str((_pit or {}).get("src") or "").lower() + " " + str((_pit or {}).get("path") or "").lower())
                             for k in ("kinetic", "doc_", "kcard_", "remotion", "blender", "polaroid", "news", "stat", "card_"))]
        events = [e for e in events if not (e["kind"] == "number" and any(e["t0"] < wb and e["t1"] > wa for wa, wb in _card_wins))]
        if events:
            log("   motion graphics: " + ", ".join(e["kind"] for e in events))
        ass = work / "subs.ass"
        hook = (title[:2] if title else None) if yes(style.get("upar_text", "nahi")) else None   # v2.17: upar ka text band
        if not hook and yes(style.get("upar_text", "nahi")):
            w0 = re.sub(r"[।,!?\"'“”]", "", lines[0]).split()
            hook = [" ".join(w0[:4])] + ([" ".join(w0[4:8])] if len(w0) > 4 else [])
        for i, s_ in enumerate(sents):
            if sources.KEYW.get(i): s_["key"] = sources.KEYW[i]
        sec_t = [(sents[i]["start"], nm) for i, nm in SECTIONS if 0 < i < len(sents)]
        cards = sec_t if (LONG and yes(style.get("section_card", "haan"))) else []
        HFH = work / "hook_hf.webm"
        if HFH.exists(): HFH.unlink()
        _first_src = str((plan[0][2].get("src") or "") if (plan and plan[0][2]) else "").lower()
        _first_path = str((plan[0][2].get("path") or "") if (plan and plan[0][2]) else "").lower()
        _first_has_own_title = any(k in _first_src or k in _first_path for k in ("explainer", "explain_", "news card", "news_", "tweet"))
        if yes(style.get("graphic_saaf", "haan")) and (_first_src.startswith(("map", "mograph", "route"))
                                                      or any(k in _first_path for k in ("route_", "fxmap_", "mg_", "map_"))):
            _first_has_own_title = True             # v8.4.1: pehla shot map/graphic -> upar hook title nahi (map saaf dikhe)
        if yes(style.get("hf_hook", "haan")) and not _first_has_own_title:   # v4.34: Zero overlap with Line-1 Explainer/Newspaper!
            try:
                import hf_hook
                from translit import word as _tw
                _badge_h = style.get("_hook_badge") or "VIRAL FACT"
                _acc_h = style.get("_hook_accent") or "#FACC15"
                if title:
                    # v4.35: Crisp punchy 4-5 word Hook Title ONLY (never dump a 15-word sentence!)
                    _raw_t = (title[1] if len(title) > 1 and len(title[1].split()) <= 6 else title[0])
                    _t1 = " ".join(_tw(x) for x in title[0].split()[:5])
                    _t2 = " ".join(_tw(x) for x in _raw_t.split()[:5])
                else:
                    _w0 = re.sub(r'[।,!?"\'“”]', "", lines[0]).split()
                    _t1 = _badge_h
                    _t2 = " ".join(_tw(x) for x in _w0[:5])
                _hl_h = sources.KEYW.get(0, "")
                try:                                    # v8.9: hook SIRF Line 1/2 ke subject se, shabd par kata, saal ek baar
                    import v89_guard as _v89h
                    if _v89h.sw("hook_line1_only", style):
                        _t1, _t2, _hy = _v89h.hook_titles(lines, title, _tw, badge=_badge_h)
                        if _hl_h and not any(_v89h._low(_hl_h) in _v89h._low(x_) for x_ in (_t1, _t2, lines[0])):
                            _hl_h = ""                  # highlight shabd Line 1 ka hi ho
                        if _hy:
                            style["_v89_hook_year"] = _hy   # niche dobara "2016" nahi
                except Exception as _v89he:
                    log(f"   (v8.9 hook skip: {_v89he})", show=False)
                if hf_hook.render_hook(_t1, _t2, HFH, hl=_hl_h, W=W, H=H, badge=_badge_h, accent=_acc_h):
                    hook = None                      # ASS wala upar ka text nahi (do title ek saath nahi)
                    effects.append((0.08, "sfx", ("boom" if LONG else "whoosh", 0.42)))
            except Exception as _he:
                log(f"   (Viral hook skip: {_he})", show=False)
        _cap_style = dict(style, **(EB.caption_overrides() if EB is not None else {}))   # v8.0: har video caption alag
        if _cap_style.get("_eb_capfont"):
            try:                                        # naye caption fonts libass ke liye work/fonts me
                from common import ASSETS as _AS
                for _ff in (_AS / "fonts").glob("*.ttf"):
                    if not (work / "fonts" / _ff.name).exists():
                        shutil.copy(_ff, work / "fonts" / _ff.name)
            except Exception as _fe:
                log(f"   (caption fonts copy skip: {_fe})", show=True)
                _cap_style.pop("_eb_capfont", None)
        cap_times = render.write_ass(sents, ass, _cap_style, total, events, hook, cards,
                                     endscreen=LONG and yes(style.get("end_screen", "haan")), extra=fx_ev)
        from common import copy_font
        copy_font(render.FONT, work / "fonts" / render.FONT.name)
        for _fn in ("Poppins-ExtraBold.ttf", "Mukta-ExtraBold.ttf", "BebasNeue-Regular.ttf", "Poppins-SemiBold.ttf"):
            if (ASSETS / "fonts" / _fn).exists():            # v3.1: viral caption fonts libass ke liye
                copy_font(ASSETS / "fonts" / _fn, work / "fonts" / _fn)
        overlay = work / "overlay.png"
        render.overlay_png(style, overlay, title)
        audio = work / "mix.wav"
        if SCENES and yes(style.get("scene_sfx", "nahi")):   # v3.1: mood wali sound (riser/shimmer), max 3, awaaz ke neeche
            nsfx = 0
            for li, sc_ in enumerate(SCENES):
                if nsfx >= 3 or li == 0 or li >= len(sents): continue
                if sc_.get("sfx") in ("riser", "shimmer") and not MARKS.get(li):
                    t_ = sents[li]["start"] + (0.0 if sc_["sfx"] == "riser" else 0.1)
                    effects.append((t_, "mark", sc_["sfx"])); nsfx += 1
        for li, names in MARKS.items():
            if li < len(sents):
                for nm in names:
                    effects.append((sents[li]["start"] + 0.05, "mark", nm))
        try:                                           # v8.3.2: V-Editor ki awaaz-patti (SFX + aapki audio)
            import veditor_runner as _ver
            _vsfx, _vaud = _ver.audio_track(work)
            if _vsfx is not None:
                style["_ve_sfx_only"] = "1"
                effects = [e_ for e_ in effects if e_[1] not in ("sfx", "mark")] + \
                          [(float(x_["t"]), "vsfx", (x_["cat"], float(x_.get("gain", 0.5)))) for x_ in _vsfx]
                log(f"   ✏️ V-Editor: {len(_vsfx)} SFX aapki list se (auto SFX band)")
            for a_ in (_vaud or []):
                effects.append((float(a_["t"]), "vaudio", (a_["path"], float(a_.get("gain", 1.0)), float(a_.get("dur") or 0))))
            if _vaud:
                log(f"   ✏️ V-Editor: {len(_vaud)} aapki audio file mix me")
        except Exception as _vae:
            log(f"   (V-Editor audio skip: {str(_vae)[:80]})", show=False)
        render.PLACED_SFX.clear()
        render.mix_audio(wav, sents, effects, cap_times, style, audio, total, motion.sounds_for(events),
                         [t for t, _ in sec_t] if LONG else [])
        if render.BROKEN_SFX and "mere_sounds ke" not in GEM_NOTE:   # v3.5: kharab sound files (sirf click) – user ko saaf batao
            _bc = sorted({b_.split("/")[0] for b_ in render.BROKEN_SFX})
            log(f"   ⚠️ mere_sounds ki {len(render.BROKEN_SFX)} files kharab (andar sirf ~5 ms awaaz = 'bat' click), "
                f"chhod di: {', '.join(_bc)}")
            GEM_NOTE = (GEM_NOTE + "\n" if GEM_NOTE else "") + (
                f"🔊 mere_sounds ke in folders ki files kharab hain (andar awaaz hi nahi, sirf click): {', '.join(_bc)}. "
                "Pixabay se dobara download karke daalo – tab transition whoosh bhi bajegi.")

        # ---------------- 6) final
        if not name:
            first = re.sub(r"[^\wऀ-ॿ ]", "", lines[0])
            name = f"{datetime.datetime.now():%Y-%m-%d_%H%M}_{safe_name(first, 30)}"
        out = OUT / f"{name}.mp4"
        log("6) Final video bana raha hoon (2-5 minute, neeche % dikhega – band mat karna)...")
        render.final_mux(joined, overlay, ass, audio, out, style, total, work, events)
        # v2.7: check bot – kharab lines ki footage badal ke dobara
        bad = None
        if QL["on"]:
            try:                                       # v3.77: score dekho -> target se kam -> kamzor lines dobara
                import video_review as _vrq
                _rv = _vrq.review(out, EDL_CUTS, sents, work / "subs.ass", W, H, total, style, LOCK)
                _sc = float(_rv.get("score") or 0); QL["hist"].append(_sc)
                _el = time.time() - t0; _rt = time.time() - QL["t_round"]
                for l_, c_ in (_rv.get("line_clip") or {}).items():
                    QL["best"].setdefault(l_ - 1, c_)
                weak = [l_ - 1 for l_ in (_rv.get("weak_lines") or []) if 0 <= l_ - 1 < len(sents)]
                weak = [i for i in weak if i not in face_lines and i not in user_assign and i not in QL["stuck"]
                        and not (found[i][0] and found[i][0][0].get("whole"))]
                log(f"   🎯 Quality loop round {qc_round + 1}: score {_sc:.0f}/100 (target {QL['target']:.0f}), "
                    f"kamzor lines: {[i + 1 for i in weak] or '-'}")
                if _sc >= QL["target"]:
                    log("   ✅ target score mil gaya"); break
                est = _rt + 75 * len(weak)
                if qc_round >= qc_rounds or not weak or _el + est > QL["budget"]:
                    log("   ⚠️ target nahi pahuncha – " + ("rounds khatam" if qc_round >= qc_rounds else
                        "badalne layak line nahi bachi" if not weak else
                        f"samay khatam ({_el/60:.0f} min ho gaye, agla round ~{est/60:.0f} min)") +
                        " – sabse achha version bhej raha hoon")
                    break
                bad = {i: "video review: line se kam mel" for i in weak}
            except Exception as e:
                log(f"   (quality loop skip: {e})", show=False); bad = None
        if bad is None:
            if qc_round >= qc_rounds:
                break
            try:
                import qc
                bad = qc.check(out, sents, keys.get("GEMINI"), work, complaint=os.environ.get("VG_FEEDBACK", ""))
                bad = {i: w for i, w in bad.items() if i not in face_lines and i not in user_assign
                       and not (found[i][0] and found[i][0][0].get("whole"))}
            except Exception as e:
                log(f"   (check bot skip: {e})", show=False); bad = {}
        if not bad:
            break
        log(f"   {len(bad)} line(s) ki footage badal ke dobara bana raha hoon (round {qc_round+1})...")
        done_n[0] = len(sents) - len(bad)
        try:                                   # v3.77: dobara khoj me zyada mehnat (zyada candidates, X/Pinterest 2 query)
            import visual_pick as _vpq
            _vpq.ON["n"] = max(_vpq.ON.get("n", 12), 20); _vpq.SOCIAL["queries"] = 2
        except Exception:
            pass
        changed = 0
        for i in bad:
            old_ = found[i]
            for it in found[i][0]:
                if it.get("url"): sources._used.add(it["url"])
            try:
                new_ = job(i)                  # purani clips _used me hain -> nayi clips aayengi
            except Exception as _je:
                log(f"   line {i+1}: dobara khoj fail ({str(_je)[:80]}) – purani rakhi", show=False)
                QL["stuck"].add(i); continue
            try:                               # v3.77: nayi footage purani se behtar nahi -> purani hi rakho
                _ns = max([float(x.get("score")) for x in (new_[0] or []) if x.get("score") is not None] or [-1.0])
                _os = max([float(x.get("score")) for x in (old_[0] or []) if x.get("score") is not None] or [-1.0])
                if new_[0] and (_ns < 0 or _ns > _os + 0.005 or _os < 0):
                    found[i] = new_; changed += 1
                else:
                    QL["stuck"].add(i)
                    log(f"   line {i+1}: isse behtar footage nahi mili – purani hi rakhi", show=False)
            except Exception:
                found[i] = new_; changed += 1
        if QL["on"] and not changed:
            log("   ⚠️ kisi kamzor line ki behtar footage nahi mili – aur round se fayda nahi")
            break
        if LOCK and yes(style.get("visual_gate", "haan")):
            try:                               # v3.2: badli hui lines ki bhi jaanch
                import visual_verify
                VREP = visual_verify.gate(found, sents, LOCK, keys, style, work, spans, W, H, render.FPS, rounds=1,
                                          only=set(bad), plan_scenes=SCENES)
            except Exception as e:
                log(f"   (visual gate skip: {e})", show=False)
        try:                                   # v3.1: dobara bhi khali -> Blender / kinetic (static card nahi)
            import fallback_visuals
            fallback_visuals.NO_BROLL = set(USER_AI_HINT) | set(USER_REAL)   # v9.2
            FALLBACK_SRC.update(fallback_visuals.fill(found, sents, spans, SCENES, style, keys, work, W, H, render.FPS,
                                                      sources.KEYW))
        except Exception as e:
            log(f"   (fallback visuals skip: {e})", show=False)

    try:                                          # v2.15: map ki photo ka credit
        import fx
        for c in sorted(fx.MAP_CREDIT):
            if f"Map – {c}" not in credits: credits.append(f"Map – {c}")
        if fx.MAP_CREDIT and "Map – place data © OpenStreetMap contributors (ODbL)" not in credits:
            credits.append("Map – place data © OpenStreetMap contributors (ODbL)")
    except Exception:
        pass
    # ---------------- v2.17c: QUALITY GATE – bane to sahi bane, warna mat bhejo
    GATE = {"ok": True, "why": []}; QC_REPORT = {}; REVIEW = {}
    try:
        import qc as _qc
        nl = len(sents)
        last_follow = bool(re.search(r"(फॉलो|फोलो|सब्सक्राइब|subscribe|follow)", (sents[-1].get("script") or sents[-1]["text"]).lower()))
        empty = [i for i, (its, _k) in enumerate(found) if not its and not (last_follow and i == nl - 1)]
        cards = [i for i, (its, _k) in enumerate(found) if its and all("card_" in str(x.get("path", "")) for x in its)]
        weak = len(set(empty) | set(cards))
        if nl and weak / nl > num(style, "gate_khali_had", 0.1, 0.9) if style.get("gate_khali_had") else (nl and weak / nl > 0.34):
            GATE["why"].append(f"{weak}/{nl} lines ki sahi footage nahi mili (pichhli clip / text lagana pada)")
        tech = _qc.technical(out, sents)
        if len(tech) >= 2:
            GATE["why"].append(f"{len(tech)} jagah kaala / atka hua shot")
        if _qc.LAST.get("gemini") and _qc.LAST.get("lines") and _qc.LAST["bad"] / _qc.LAST["lines"] > 0.5:
            GATE["why"].append(f"Gemini review: {_qc.LAST['bad']}/{_qc.LAST['lines']} lines ka visual kamzor tha")
        if not sources.CHECK["on"] or (not sources.AANKH["on"] and not keys.get("GEMINI")):
            GATE["why"].append("footage ki jaanch band thi (AI aankh / Gemini dono nahi)")
        if style.get("voice") == "gemini" and os.environ.get("VG_ALLOW_MS") and not (res and not reuse):
            pass
        # v3.1: FINAL MP4 QC (streams, lambai, size, fps, kaala/atka frame, clipping, A/V farak)
        try:
            import final_qc
            last_follow2 = last_follow
            scene_info = [{"line": i + 1, "source": (FALLBACK_SRC.get(i) or ", ".join(sorted({str(x.get("src", "footage"))
                           for x in its})) or ("previous clip" if (last_follow2 and i == nl - 1) else "none"))}
                          for i, (its, _k) in enumerate(found)]
            for i_, sc_ in enumerate(SCENES or []):
                if i_ < len(scene_info): scene_info[i_].update(domain=sc_.get("domain"), want=sc_.get("subject"))
            ok_q, probs, qrep = final_qc.check(out, W, H, total, render.FPS, sents, work / "subs.ass", scene_info,
                                               last_line_ok=not last_follow2)
            if not ok_q and any("lambai" in p_ for p_ in probs) and not qrep.get("probe_failed"):   # v3.5: galat jaanch pe re-encode nahi
                if final_qc.repair(out, audio, total, work):
                    ok_q, probs, qrep = final_qc.check(out, W, H, total, render.FPS, sents, work / "subs.ass",
                                                       scene_info, last_line_ok=not last_follow2)
                    log("   🛠 QC repair: video ki lambai theek ki")
            QC_REPORT.update(qrep)
            QC_REPORT["audio_mix_qa"] = dict(render.MIX_QA)          # v3.5: peak / clipping / chatak (local)
            if EDL_CUTS:
                import edl as _edl
                _base = Path(out).with_suffix("")
                _edl.write(EDL_CUTS, _base, render.FPS, Path(out).stem)
                log(f"   📋 EDL: {len(EDL_CUTS)} cuts ({_base.name}_EDL.edl)")
            try:                                                      # v3.13 (Bug D): asset trace
                import asset_trace as _trace, visual_pick as _vp
                _td = _trace.build(sents, found, plan, files, line_start, EDL_CUTS, _vp.TRACE, sources.REJECTED,
                                   render.FPS)
                _tp = _trace.write(_td, Path(out).with_suffix(""))
                log(f"   🧭 Asset trace: {_trace.one_line(_td)} ({_tp.name})")
                QC_REPORT["trace_summary"] = _td["summary"]
            except Exception as _te:
                log(f"   (asset trace skip: {_te})", show=False)
            try:                                                      # v3.6: VIDEO REVIEW – poori video ki jaanch
                import video_review
                RV = video_review.review(out, EDL_CUTS, sents, work / "subs.ass", W, H, total, style, LOCK)
                REVIEW.update(RV)
                log("   🧐 Video Review: " + video_review.summary(RV))
            except Exception as _re_:
                log(f"   (video review skip: {_re_})", show=False)
            if SHOT_FAIL: probs = probs + [f"{len(SHOT_FAIL)} shot(s) render fail – fallback laga"]
            log("   🧪 Final QC: " + ("PASS ✓" if ok_q and not SHOT_FAIL else "FAIL – " + "; ".join(probs)))
            if not ok_q:
                GATE["why"] += ["QC: " + p_ for p_ in probs]
        except Exception as e:
            log(f"   (final QC skip: {e})", show=False)
        if VREP:
            tgt = num(style, "relevance_target", 50, 100) if style.get("relevance_target") else 95.0
            if VREP.get("relevance_incl_safe_pct", 0) < tgt or VREP.get("failed_lines"):
                GATE["why"].append(f"visual relevance {VREP['relevance_pct']}% (fallback ke saath "
                                   f"{VREP['relevance_incl_safe_pct']}%) < {tgt:.0f}% – fail lines {VREP['failed_lines']}")
        GATE["ok"] = not GATE["why"]
        log("   🧪 Quality gate: " + ("PASS ✓" if GATE["ok"] else "FAIL – " + "; ".join(GATE["why"])))
    except Exception as e:
        log(f"   (quality gate skip: {e})", show=False)
    VREPORT = {}
    DIRECTOR_SCRIPT_P = None
    try:                                               # v5.0: Director ka beat-wise report (artifact me upload hota hai)
        import director as _dmd
        _dm = _dmd.report_md(sents, found)
        if _dm:
            DIRECTOR_SCRIPT_P = Path(str(Path(out).with_suffix("")) + "_DIRECTOR_VISUAL_REPORT.md")
            DIRECTOR_SCRIPT_P.write_text(_dm, encoding="utf-8")
    except Exception:
        pass
    try:                                               # v3.66: VISUAL REPORT – har line: samjha kya, chuna kya, kyun
        import visual_brain as _vbw, visual_pick as _vpw
        if _vbw.PLAN:
            _vbw.fact_wait(40)
            _jp, _mp, _vs = _vbw.write_report(Path(out).with_suffix(""), sents, plan, line_start, found, _vpw.TRACE,
                                              sources.REJECTED, VREP)
            try:                                       # v3.67: yt-dlp / X / Pinterest ka haal (Telegram caption me)
                import yt_clips as _ytw, social_visuals as _svw
                _ys = _ytw.status(); _ss = _svw.status()
                _vs["youtube"] = {"clips": _ys.get("n", 0), "fail": _ys.get("fail", 0), "blocked": _ys.get("blocked", 0),
                                  "why": str(_ys.get("why", ""))[:140]}
                _vs["social"] = {"x": _ss["x"].get("n", 0), "pinterest": _ss["pinterest"].get("n", 0),
                                 "why": (_ss["x"].get("why") or _ss["pinterest"].get("why") or "")[:140]}
                _jd = json.loads(_jp.read_text(encoding="utf-8")); _jd["summary"] = _vs
                _jp.write_text(json.dumps(_jd, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
                with open(_mp, "a", encoding="utf-8") as _f:
                    _f.write(f"\n## Sources ka haal\n- YouTube (yt-dlp): {_vs['youtube']['clips']} clip, "
                             f"{_vs['youtube']['fail']} fail, {_vs['youtube']['blocked']} block – {_vs['youtube']['why'] or 'theek'}\n"
                             f"- Twitter/X: {_vs['social']['x']} clip | Pinterest: {_vs['social']['pinterest']} clip"
                             f" – {_vs['social']['why'] or 'theek'}\n")
            except Exception:
                pass
            VREPORT = {"json": str(_jp), "md": str(_mp), "summary": _vs}
            QC_REPORT["visual_report"] = _vs
            log("   🧾 Visual report: " + _vbw.one_line(_vs) + f" ({_mp.name})")
    except Exception as _vre:
        log(f"   (visual report skip: {_vre})", show=False)
    STYLE_NOTE = ""
    if LEARN.get("visual_badle_har") and not LONG:      # v2.16: bani video seekhe style se mili?
        try:
            import seekho
            STYLE_NOTE = seekho.style_check(out, style.get("visual_badle_har"))
            log("   " + STYLE_NOTE)
        except Exception:
            pass
    if yes(style.get("repeat_memory", "haan")):
        try:                                           # v6.6: agli videos me yahi clips pehle na aayein
            import repeat_memory as _rmem
            _nrm = _rmem.record([x_[2] for x_ in plan if isinstance(x_[2], dict)], _clean_title(title, ""))
            log(f"   🧠 repeat memory: {_nrm} clips yaad (agli {_rmem.KEEP_VIDEOS} videos me pehle nahi aayengi)", show=False)
        except Exception as _rme:
            log(f"   (repeat memory skip: {_rme})", show=False)
    # v2.6 + v3.93: title, description, hashtags, thumbnail, Reel Cover, Designer IG Story, upload kit
    kit = None; drive_day = None; md = None; reel_cover_p = None; ig_story_p = None
    try:
        import meta
        log("7) Thumbnail, Reel Cover, Designer Story, title & description bana raha hoon...")
        md = meta.make_meta(keys.get("GEMINI"), lines, script_data, style, credits)
        chapters = []
        if LONG and SECTIONS:
            first = SECTIONS[0][1] if SECTIONS[0][0] == 0 else "शुरुआत"
            chapters = [(0.0, first)] + [(sents[i]["start"], nm) for i, nm in SECTIONS if 0 < i < len(sents)]
        tsrc = []
        for its, _k in found:
            for it in its:
                if it.get("face") or str(it.get("path", "")).find("card_") >= 0 or it.get("src") == "news card": continue
                if (str(it["path"]), it["kind"]) not in tsrc: tsrc.append((str(it["path"]), it["kind"]))
        _th_topic = ", ".join([e for e in eng[:2] if e] + list(topic_kw)[:2])
        kit = meta.upload_kit(out, md, credits, style, work, ai_voice=style.get("voice") != "meri", frame_src=joined,
                              chapters=chapters, srcs=tsrc, key=keys.get("GEMINI"),
                              topic=_th_topic)
        try:
            _cat_nm = style.get("category") or (script_data.get("category") if isinstance(script_data, dict) else "") or "general"
            reel_cover_p, ig_story_p = meta.make_reel_cover_and_story(out, md, out.with_suffix(""), work, srcs=tsrc, category=_cat_nm)
        except Exception as _se:
            log(f"   (reel cover/story skip: {_se})", show=False)
        drive_day = meta.to_drive(out, style)
    except Exception as e:
        log(f"   (upload kit nahi bana: {e})")

    if yes(style.get("edit_kit", "haan")) and render.LAST_FINAL.get("cmd"):
        try:                                           # v3.16: Edit Kit – galat visual khud badlo (CapCut / BADLO folder)
            import edit_kit
            edit_kit.export(out, work, files, plan, line_start, sents, render.FPS, W, H, render.LAST_FINAL, voice_wav=wav)
        except Exception as _eke:
            log(f"   (edit kit nahi bana: {str(_eke)[:120]})", show=False)
    for fn_ in ("VISUAL_RELEVANCE_REPORT.json", "VISUAL_RELEVANCE_REPORT.md", "SCENE_VERIFICATION_REPORT.json",
                "identity_lock.json"):
        try:                                           # v3.2: report video ke saath
            if (work / fn_).exists(): shutil.copy(work / fn_, OUT / f"{name}_{fn_}")
        except Exception:
            pass
    cr = OUT / f"{name}_credits.txt"
    body = ["Description me ye paste kar sakte ho:", "",
            "Visuals: " + ", ".join(sorted({c.split(' – ')[0] for c in credits})) if credits else "Visuals: own graphics", "",
            "Poori list:"] + [f"- {c}" for c in credits]
    if style.get("voice") != "meri":
        body += ["", "Note: is video me AI awaaz hai. Upload ke time YouTube 'altered/synthetic content' ka sawaal poochhe to sach batana."]
    cr.write_text("\n".join(body), encoding="utf-8")

    # cleanup old temp folders (keep last 3)
    olds = sorted([p for p in WORK.glob("2*") if p.is_dir()])[:-3]
    for p in olds: shutil.rmtree(p, ignore_errors=True)

    mins = (time.time() - t0) / 60
    print("\n" + "=" * 56)
    print(f"  VIDEO TAIYAAR!  ({mins:.1f} minute lage)")
    print(f"  {out}")
    print("  output folder khol raha hoon...")
    print("=" * 56 + "\n")
    try:                                               # v3.6: samay ka hisaab (kahan time gaya)
        tot_, parts_ = stage_report()
        log("   ⏱ kul " + f"{tot_/60:.1f} min – " + ", ".join(f"{n_} {t_/60:.1f}" for n_, t_ in parts_[:6] if t_ >= 5))
    except Exception:
        pass
    try:                                               # v3.15: providers ka haal + mahine ka hisaab
        import providers as _pv
        log("   🌐 providers: " + _pv.health_line())
        _m = _pv.save_usage()
        if _m.get("_brave_dollar_estimate"):
            log(f"   🌐 Brave is mahine ~${_m['_brave_dollar_estimate']} ka use (free credit ~$5/mahina)")
    except Exception:
        pass
    try:                                               # v8.0: Editor Brain look/moves yaad (agli video alag)
        if EBS.get("s") is not None:
            EBS["s"].finish()
    except Exception:
        pass
    log(f"DONE {out}", show=False)
    if os.environ.get("VG_RESULT"):
        base = str(out.with_suffix(""))
        jd = Path(os.environ["VG_RESULT"]).parent / (Path(os.environ["VG_RESULT"]).stem + "_data")
        jd.mkdir(parents=True, exist_ok=True)
        shutil.copy(wav, jd / "voice.wav")
        (jd / "sents.json").write_text(json.dumps(sents, ensure_ascii=False), encoding="utf-8")
        items = {str(i): [{"kind": it["kind"], "path": str(it["path"]), "url": it.get("url"), "credit": it.get("credit", ""),
                           "src": it.get("src", ""), "whole": bool(it.get("whole")),
                           "ss": it.get("ss"), "yt": it.get("yt")}                    # v8.3: V-Editor ke liye
                          for it in found[i][0] if not it.get("face")] for i in range(len(found))}
        _eb_proj = {}
        try:                                           # v8.3: V-Editor – look + har line ka effect
            if EBS.get("s") is not None:
                _eb_proj = {"look": EBS["s"].look_for_project(),
                            "line_moves": {str(k_): v_ for k_, v_ in (EBS["s"].line_moves or {}).items()},
                            "line_specs": {str(k_): v_ for k_, v_ in (getattr(EBS["s"], "line_specs", {}) or {}).items()}}
        except Exception:
            _eb_proj = {}
        over = {k: v for k, v in style.items() if k in ("voice",) or (FB and k in FB["style"])}
        if PREV: over = dict(PREV.get("style_over") or {}, **over)
        Path(os.environ["VG_RESULT"]).write_text(json.dumps({
            "video": str(out), "upload": str(kit) if kit else None, "drive": str(drive_day) if drive_day else None,
            "thumbs": [base + x for x in ("_thumbnail_short.jpg", "_thumbnail_ai_short.jpg", "_thumbnail_16x9.jpg",
                                          "_thumbnail_ai_16x9.jpg") if Path(base + x).exists()],
            "minutes": round(mins, 1), "script": str(sp), "items": items, "style_over": over,
            "visual_report": VREPORT.get("md"), "visual_summary": VREPORT.get("summary"),
            "format": style.get("format", "short"), "gate": GATE, "qc": QC_REPORT,
            "meta": md or {}, "reel_cover": str(reel_cover_p) if reel_cover_p else None,
            "ig_story": str(ig_story_p) if ig_story_p else None,
            "category": style.get("category") or "general",
            "review": {k: REVIEW.get(k) for k in ("score", "verdict", "issues", "not_done")} if REVIEW else {},
            "director_script": str(DIRECTOR_SCRIPT_P) if DIRECTOR_SCRIPT_P else None,
            "director": {k: (DIRECTOR_REP or {}).get(k) for k in ("score", "judge", "planner", "beats", "weak_lines",
                                                                   "ai_shots", "video_shots", "ai_fail", "ai_why")} if DIRECTOR_REP else {},
            "timing": (lambda tp: f"⏱ {tp[0]/60:.1f} min: " + ", ".join(f"{n_} {t_/60:.1f}" for n_, t_ in tp[1][:4] if t_ >= 5))(stage_report()),
            "voice_cache": {"wav": str(jd / "voice.wav"), "sents": str(jd / "sents.json")},
            "editbrain": _eb_proj, "veditor": bool(_vplan_on()),
            "sfx": list(getattr(render, "PLACED_SFX", []) or [])[:200],
            "music_awaaz": style.get("music_awaaz", ""),
            "note": "\n".join(x for x in ((FB["note"] if FB else ""), GEM_NOTE, _local_report(),
                                           (f"🧠 {LEARN_NOTE} laga" if LEARN else ""), STYLE_NOTE) if x),
            "env": {k: os.environ[k] for k in ("VG_FOOTAGE", "VG_NOTES", "VG_VOICE", "VG_FACE", "VG_STYLE_JSON")
                    if os.environ.get(k)}}, ensure_ascii=False, default=_jsafe), encoding="utf-8")
    if os.name == "nt" and not BOT:
        try: os.startfile(OUT)
        except Exception: pass
    if not GATE["ok"] and yes(style.get("quality_gate", "haan")) and BOT:
        sys.exit(44)                                   # bot video nahi bhejega – wajah + buttons


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:
        import traceback
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(traceback.format_exc())
        fail(f"{type(e).__name__}: {e}")
