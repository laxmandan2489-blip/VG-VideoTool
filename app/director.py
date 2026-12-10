"""v5.0 HYBRID DIRECTOR – AI mode + Stock mode ab EK hi system (free).

Kaam (ek hi try me, koi re-render loop nahi):
  1) plan()  – Gemini poori script padh ke har line ke har ~2 sec beat ka ALAG shot likhta hai
               (dikhna kya chahiye + stock search query + AI scene prompt + kis shabd pe cut).
  2) Stock khoj (purana system: YouTube, Pexels, Pixabay, X, Pinterest, Archive.org, Wikimedia, NASA...)
     ab har beat ki apni query se chalti hai (visual_brain.PLAN[i]['beats'] me daal ke).
  3) judge_and_fill() – mili hui HAR clip/photo ka frame Gemini Vision dekhta hai (pehle sirf 16 dekhe jaate the),
     0-10 number deta hai. Har beat ko sabse achha, pehle na laga visual milta hai (video ko thodi preference).
     Jo beat khaali rahe (ya sab visual kamzor) -> us beat ke apne prompt se AI photo -> wo bhi Gemini jaanchta hai
     -> kamzor ho to EK baar naye prompt se dobara (poori video dobara nahi).
  4) report() – asli score: Gemini ne jo number diye unka average (khud ko diya hua number nahi).

Sab kuch fail-safe: Gemini band ho to CLIP se andaza, wo bhi na ho to purana tareeka chalta rahega.
"""
import io
import json
import re
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common import log

PASS = 7.0          # is se upar = beat sahi (Gemini 0-10)
MIN_USE = 6.0       # v5.3: is se kam number wala stock KABHI nahi lagta (pehle AI na bane to 3/10 bhi lag jaata tha)
CLIP_MAX = 5.5      # v5.3: CLIP (kamzor aankh) akela kisi visual ko PASS nahi kara sakta
AI_CAP = {"short": 14, "long": 30}   # v7.4 user: jis subject ki asli footage/photo na mile wahan AI photo (beat chhoota nahi)
EXPLAIN_CAP = {"short": 2, "long": 4}
AI_OK = 6.0         # AI photo is se kam -> ek baar dobara
VIDEO_BONUS = 1.8   # v8.9.6: hamesha video > image preference (barabar ya thoda kamzor ho tab bhi video pehle)
STATE = {"on": False, "beats": {}, "lock": {}, "report": {}, "judge": "none", "planner": "rules", "ai_fail": 0}
_LOCK = threading.Lock()

SKIP_SRC = ("aapki footage", "aapka link", "chehra", "ai explainer", "blender", "film trailer", "my_clips")
CARD_SRC = ("map", "news card", "tweet card")
_GEAR_RE = re.compile(r"\b(camera|cameras|lens|lenses|dslr|tripod|photographer|photography|cameraman|film[- ]?crew|"
                      r"filmmaker|videographer|microphone|studio[- ]?light|shutter|clapperboard|gimbal|camcorder)\b", re.I)
_GEAR_LINE_RE = re.compile(r"(कैमरा|लेंस|फोटोग्राफ|शूटिंग|सीसीटीवी|camera|lens|photograph|cctv|shooting|filming|film\s*crew)", re.I)
NEWS_RE = re.compile(r"(रिपोर्ट|खबर|ख़बर|अखबार|अख़बार|कोर्ट|अदालत|सुप्रीम|सरकार|घोषणा|ऐलान|ब्रेकिंग|फैसला|फ़ैसला|आदेश|"
                     r"मंत्रालय|पुलिस ने|के मुताबिक|के अनुसार|सर्वे|रिसर्च|स्टडी|अध्ययन|दावा|report|news|court|"
                     r"government|announced|ruling|verdict|survey|study|according to|official)", re.I)      # v5.1: poori line ka card nahi – sirf pehla beat, baaki asli footage


# ------------------------------------------------------------------ helpers
def _s(x, n=300):
    return re.sub(r"\s+", " ", str(x or "")).strip()[:n]


def _ask_json(key, parts, temperature=0.2, timeout=90):
    try:
        from ai import ask_json
        return ask_json(key, parts, temperature=temperature, timeout=timeout)
    except Exception as e:
        log(f"   (director gemini: {str(e)[:90]})", show=False)
        return None


_QJUNK = re.compile(r"\b(cinematic|footage|stock|b-?roll|shot|shots|scene|camera|lens|shutter|clip|video|4k|hd|"
                    r"close-?up|wide|aerial view|drone|slow motion|establishing)\b", re.I)


def _with_generic(q, show="", ai_p="", place="", who=""):
    """v6.8: jagah / naam wali lambi query (Pixabay pe khaali) ke saath ek SAADI query bhi – 'silchar doloo airport'
    -> 'airport'. q[1] pe rakhte hain kyunki beat_search q[0] + q[1] dono se Pixabay khojta hai."""
    if not q:
        return q
    names = set()
    for t in (place, who):
        names |= {w.lower() for w in re.findall(r"[A-Za-z]+", t or "") if len(w) > 2}
    for t in (show, ai_p):                       # vakya ke beech ke Capital shabd = naam (pehla shabd nahi)
        names |= {m.group(1).lower() for m in re.finditer(r"(?<![.!?]\s)(?<!^)\b([A-Z][a-z]{2,})\b", (t or "").strip())}
    names -= {"the", "and", "with", "airport", "river", "city", "temple", "fort", "bridge", "dam", "road", "station"}
    gen = " ".join(w for w in str(q[0]).split() if w.lower() not in names)
    gen = re.sub(r"\s{2,}", " ", gen).strip()
    if gen and gen.lower() != str(q[0]).lower() and all(gen.lower() != str(x).lower() for x in q):
        q = [q[0], gen] + q[1:]
    return q[:4]


def _clean_q(q):
    """v6.6: stock search me 'camera / footage / cinematic / shot' jaise shabd -> Pexels camera gear deta tha."""
    q2 = re.sub(r"\s{2,}", " ", _QJUNK.sub(" ", str(q or ""))).strip(" ,-")
    return q2 if len(q2.split()) >= 1 and len(q2) >= 3 else ""


def _line_text(s):
    return _s((s or {}).get("script") or (s or {}).get("text"), 400)


# ------------------------------------------------------------------ 0) GitHub Models (FREE, alag quota)
# v5.1: GitHub Actions ka apna GITHUB_TOKEN (workflow me "permissions: models: read") se GPT-4.1 / GPT-4.1-mini
# FREE milta hai – Gemini ki free limit se bilkul alag. Plan + photo jaanch pehle yahin se, phir Gemini, phir Groq.
GH_URL = "https://models.github.ai/inference/chat/completions"
GEO_RE = re.compile(r"(देश|शहर|राज्य|गाँव|गांव|बॉर्डर|सीमा|नक्शा|महाद्वीप|सफर|यात्रा|किलोमीटर|नदी|पहाड़|समुद्र|द्वीप|"
                    r"country|city|state|border|continent|route|journey|km|river|mountain|ocean|island|map|"
                    r"[A-Z][a-z]+ (?:में|से|तक|की|के|का))")
GH = {"dead": set(), "used": ""}


def _gh_token():
    # v5.4.1: GitHub Models (models.github.ai) was permanently retired on July 30, 2026.
    # Returning "" prevents 14-20 wasted HTML-redirect calls/video; routes straight to Gemini 2.5 Flash -> Groq/OpenRouter!
    return ""


def _gh_chat(content, model, max_tokens=3000, timeout=120):
    tok = _gh_token()
    if not tok or model in GH["dead"]:
        return None
    try:
        import requests
        r = requests.post(
            GH_URL, timeout=timeout, allow_redirects=False,
            headers={
                "Authorization": f"Bearer {tok}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "Content-Type": "application/json",
                "User-Agent": "VG-VideoTool/5.4",
            },
            json={"model": model, "temperature": 0.15, "max_tokens": max_tokens,
                  "messages": [{"role": "user", "content": content}]},
        )
        if r.status_code in (401, 403, 404):
            GH["dead"].add(model)
            log(f"   (GitHub Models {model}: {r.status_code} – workflow me 'models: read' + GITHUB_TOKEN chahiye)", show=False)
            return None
        if r.status_code == 429:
            GH["dead"].add(model)
            log(f"   (GitHub Models {model}: aaj/abhi ki limit – Gemini pe ja raha hoon)", show=False)
            return None
        if r.status_code != 200:
            log(f"   (GitHub Models {model}: HTTP {r.status_code} {r.text[:100]})", show=False)
            return None
        if "json" not in (r.headers.get("content-type") or "").lower():
            log(f"   (GitHub Models {model}: non-JSON HTTP {r.status_code} body={r.text[:140]!r})", show=False)
            return None
        txt = r.json()["choices"][0]["message"]["content"]
        from ai import parse_json
        data = parse_json(txt)
        if data is not None:
            GH["used"] = model
        return data
    except Exception as e:
        log(f"   (GitHub Models fail: {str(e)[:90]})", show=False)
        return None


def gh_text(prompt, model="openai/gpt-4.1", max_tokens=4000, timeout=150):
    """GitHub Models se seedha text (HTML waghera) – JSON nahi."""
    tok = _gh_token()
    if not tok or model in GH["dead"]:
        return None
    try:
        import requests
        r = requests.post(
            GH_URL, timeout=timeout, allow_redirects=False,
            headers={
                "Authorization": f"Bearer {tok}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "Content-Type": "application/json",
                "User-Agent": "VG-VideoTool/5.4",
            },
            json={"model": model, "temperature": 0.35, "max_tokens": max_tokens,
                  "messages": [{"role": "user", "content": prompt}]},
        )
        if r.status_code in (401, 403, 404, 429):
            GH["dead"].add(model); return None
        if r.status_code != 200:
            return None
        return r.json()["choices"][0]["message"]["content"]
    except Exception:
        return None


# ------------------------------------------------------------------ 1) beat plan
PLAN_PROMPT = """You are the director + B-roll editor of a top Hindi YouTube Shorts / documentary channel.
Read the WHOLE script first. Understand its TOPIC and GENRE (science, history, money, tech, health, crime...).
Every visual must stay INSIDE that topic. Never drift to another genre (science video -> no random history or
fantasy; nutrition video -> no random space or vault doors). Show what the words are ABOUT, literally.

EXPLAIN LIKE A GREAT TEACHER: break every line into its pieces. Every important noun AND every action in the line
gets its own beat, in the SAME order as spoken. For "if X then Y" / "because X, Y" lines show X happening, then Y
happening (cause -> effect). Example: "agar nashedi cigarette dustbin me phenk de to aag lag jayegi" ->
1) drunk man secretly smoking, 2) he throws the burning cigarette into a dustbin full of paper, 3) paper starts
smoking, 4) flames burst out of the dustbin. Abstract words (rule, law, danger, risk) -> show the concrete thing.

TELL EVERY LINE AS A MINI VISUAL STORY: who -> what they do -> what happens -> how it ends / how they feel.
Example: "kisan ne khet me gehu boya, achhi fasal hui aur wo khush ho gaya" -> 1) the farmer standing in his field
at sunrise, 2) close-up of his hands sowing wheat seeds into the soil, 3) a rich golden wheat crop waving in the wind,
4) the same farmer smiling, holding a bundle of wheat. Feelings (khush, dukhi, dar) -> show the face/body expressing it.
SAME CHARACTER, SAME LOOK: when an (unnamed) person appears in more than one beat or line, describe them ONCE in
"cast" (age, gender, skin, hair, clothes, build: 10-20 English words) and COPY that exact description into every
"ai" prompt where they appear; put the cast key in the beat's "cast". Never change their clothes or age.
{cast}
Main subject of the video: {main}
Each numbered line shows how many beats (shots) it needs: [beats=N]. One beat = one shot of about {step} seconds.

For EVERY beat give:
 "show": ONE concrete, literal English sentence: exactly what the viewer SEES (who + doing what + where).
         It must PROVE the words spoken in that beat. If the line talks about something humans made, show humans
         making / using it. If the line names a country, show that country's people/streets. If it names food,
         show that food being eaten/made. Abstract words -> the closest REAL concrete scene.
         The beats of one line must be DIFFERENT shots (different subject, action, place or camera distance).
 "q": 3 English stock-VIDEO search queries, from exact to easy:
      [0] exact shot (3-5 words, e.g. "man throwing cigarette into dustbin"),
      [1] simple version that surely exists on Pixabay/Archive/NASA/Wikimedia (1-3 words, e.g. "throwing cigarette"),
          v6.8: [1] must be the GENERIC object WITHOUT any place / person / project name
          ("silchar doloo airport runway" -> "airport runway", "airbus a320 silchar" -> "airbus a320"),
      [2] mood/close-up fallback (2-3 words, e.g. "trash can fire").
      Concrete nouns + action only. No abstract words, no text/infographic/sign words.
 "ai": a photorealistic scene for an AI photo generator (25-45 words): subject, action, setting, era, time of day,
       framing (wide / medium / close-up), lighting. Indian topic -> Indian places/objects; show PEOPLE ONLY when the line is
       about people (a lander, rocket, planet, machine, building or object = NO people, NO astronauts). Historical line -> that era's
       clothes and places. NEVER ask for text, signs, logos, screens with writing, charts or numbers.
       NEVER mention cameras, lenses, "shot on", 35mm, photographers, film crews or tripods (the image generator then
       draws a camera!) unless the line itself is about a camera.
 "phrase": the first 1-3 Hindi words (copied EXACTLY from the line) where this beat starts (beat 1 = line start).
 "real": true ONLY if the beat shows a specific REAL named person, a brand logo/product, or one specific recent
         news event that must not be faked. Generic historical or everyday scenes are NOT real (false).
 "type": how to show it:
         "footage" = real stock / YouTube video (default, best),
         "archive" = real old footage/photos of a historical event or era (before ~1995),
         "person"  = a real named person (put the exact English name in "who"; q must contain the name),
         "map"     = a satellite map zoom to a place - ONLY when WHERE something is IS the point of the beat
                     (a country/city/route/border being talked about). Max 1 map in the whole script.
                     Put the place's English name in "place". Never use map for food, science, people or money.
         "ai"      = no real footage can exist (imagination, inside the body, far future, impossible scene),
         "explain" = an animated diagram is clearer than any footage: a rule, a process, a comparison, numbers,
                     how something works step by step. Max 3 "explain" beats in a Short (use for how/why/temperature/process/numbers/unfilmable comparisons). Put a 1-line
                     description of the animation in "show".
MANDATORY ENTITY & MOOD RULES (v5.4):
- Every named country/city (e.g. Japan), historical era (e.g. WW2), or human relationship (e.g. parents/children) in a line MUST get its own beat (never skip named entities!).
- Match emotional MOOD strictly: disaster/cyclone/flood/bankruptcy -> dramatic destruction/crisis footage (NEVER calm pond or happy office).
- For disasters/weather/space use NASA/NOAA/storm destruction keywords; for historical eras use archive newsreel keywords.
STRICT RELEVANCE (v6.6): every "show"/"q" must contain the concrete noun of THAT beat (Japan + ship -> "japanese
warship at sea", never "camera", "photographer", "film reel", "studio", "abstract light", "random people").
Never use the words camera, lens, shutter, footage, cinematic, stock, b-roll, scene, shot in "q".
For each line also give "means": one short English sentence - what the line is really saying.

Return ONLY JSON: {{"topic": "..", "genre": "..", "cast": {{"farmer": "60-year-old Indian farmer, sun-tanned, grey beard, white kurta, red turban"}}, "lines": [{{"n": 1, "means": "..", "beats": [{{"show": "..", "q": ["..",".."], "ai": "..", "phrase": "..", "real": false, "type": "footage", "place": "", "who": "", "cast": ""}}]}}]}}

SCRIPT:
{script}
"""


_RES_CACHE = {}


def _low_res(it):
    """v9.2: video ka chhota hissa < 720p (ya 720 se kam lambi photo) = low quality -> None/kaaran."""
    try:
        p = str(it.get("path") or "")
        src = str(it.get("src") or "").lower()
        if not p or it.get("whole") or re.search(r"map|card|cloud|flux|ai |kinetic|blender|logo|entity \(brand|chart", src):
            return None
        if p in _RES_CACHE:
            return _RES_CACHE[p]
        w = h = 0
        if it.get("kind") == "video":
            r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                "stream=width,height", "-of", "csv=p=0", p], capture_output=True, text=True, timeout=20)
            wh = [int(x) for x in re.findall(r"\d+", r.stdout)[:2]]
            if len(wh) == 2:
                w, h = wh
            bad = bool(w and h and min(w, h) < int(_LOWQ["video"]))
        else:
            from PIL import Image
            with Image.open(p) as im:
                w, h = im.size
            bad = bool(w and h and max(w, h) < int(_LOWQ["image"]))
        res = f"low quality ({w}x{h})" if bad else None
        _RES_CACHE[p] = res
        return res
    except Exception:
        return None


_LOWQ = {"video": 720, "image": 900}
_LAD_NOISE = re.compile(r"\b(archive|archival|photo|photos|photograph|footage|image|images|picture|pictures|hd|4k|"
                        r"real|old|vintage|rare|clip|video|stock|b-?roll)\b", re.I)
_LAD_GENERIC = {"indian", "india", "the", "a", "an", "army", "war", "pakistan", "pakistani", "chinese", "china", "us",
                "new", "old", "big", "first", "world", "national", "battle", "air", "force", "navy"}


def _ladder(q):
    """v9.2: lambi query ko peeche se chhota karte jao (shor-shabd hata kar). Insaan ka poora naam kabhi nahi kat-ta;
    aam shabd (indian / air / army) par khatam hone wala tukda nahi; akela shabd sirf jab bahut khaas (longewala)."""
    q = re.sub(r"\s+", " ", _LAD_NOISE.sub(" ", str(q or ""))).strip()
    ws = q.split()
    if not ws:
        return []
    if len(ws) <= 3 and all(w.isalpha() and w.lower() not in _LAD_GENERIC for w in ws):
        return [q]                                   # naam jaisa (kuldip singh chandpuri) – poora hi
    out = [q]
    for n in range(len(ws) - 1, 0, -1):
        part = ws[:n]
        last = part[-1].lower()
        if n == 1:
            if last in _LAD_GENERIC or len(last) < 8 or last.isdigit():
                break
        elif last in _LAD_GENERIC and n < len(ws) - 0 and not any(w.isdigit() for w in part) and n > 2:
            continue
        elif last in ("air", "indian", "the", "of", "and", "new"):
            continue
        out.append(" ".join(part))
    return list(dict.fromkeys(out))


def _guess_word(sent, subject):
    """v7.6: subject (English) kis Hindi shabd pe bola gaya – bina AI (naam / English shabd ke liye translit milaan)."""
    import difflib
    _gen = ("the", "and", "india", "indian", "portrait", "photo", "aerial", "view", "close", "footage", "image",
            "building", "statue", "river", "city", "map", "night", "day", "old", "new")
    raw_ = [t for t in re.findall(r"[a-z]{3,}", str(subject or "").lower())]
    toks = [t for t in raw_ if t not in _gen] + [a + b for a, b in zip(raw_, raw_[1:])]
    best, sc = "", 0.0
    for w in (sent or {}).get("words") or []:
        wt = str(w.get("w") or "").strip(",.।!?")
        if len(wt) < 2:
            continue
        try:
            from visual_brain import _lat_norm as _ln
            wl = _ln(wt)
        except Exception:
            wl = wt.lower()
        for t in toks:
            r = difflib.SequenceMatcher(None, wl, t).ratio()
            if r > sc:
                best, sc = wt, r
    return best if sc >= 0.72 else ""


def _subject_words(sents, mh, key):
    """v7.6: ek AI call – har hint subject ka Hindi shabd (jahan wo bola gaya). {line: {subject_lower: word}}."""
    rows = []
    for i, subs in sorted(mh.items()):
        if 0 <= i < len(sents) and subs:
            rows.append(f"{i + 1}. {_line_text(sents[i])}\n   subjects: {json.dumps(subs, ensure_ascii=False)}")
    if not rows or not key:
        return {}
    pr = ("For each numbered Hindi line, for EACH listed subject give the EXACT single Hindi word copied from that line "
          "where the subject is spoken (the word that names it, e.g. 'शाहजहाँ' for 'shah jahan portrait', 'संसद' for "
          "'indian parliament'). If not spoken, give \"\". Return ONLY JSON: {\"lines\": [{\"i\": 1, \"map\": "
          "{\"<subject>\": \"<hindi word>\"}}]}\n\n" + "\n".join(rows))
    out = {}
    try:
        data = _ask_json(key, [pr], temperature=0.1, timeout=60) or {}
        for x in data.get("lines") or []:
            try:
                i = int(x.get("i")) - 1
            except Exception:
                continue
            m = x.get("map") or {}
            if isinstance(m, dict):
                out[i] = {str(k).strip().lower(): str(v).strip() for k, v in m.items() if v}
    except Exception as e:
        log(f"   (subject shabd milaan skip: {str(e)[:60]})", show=False)
    return out


def plan(sents, eng, spans, keys, main="", long_mode=False, chunk=8):
    """Gemini se har line ke har beat ka shot. STATE['beats'][i] = [beat dict, ...] (len = spans k)."""
    STATE["beats"].clear()
    STATE["cast"] = {}                                   # v6.29b: kirdaar ka ek hi roop poori video me
    key = (keys or {}).get("GEMINI")
    n = len(sents)
    step = 4.0 if long_mode else 2.0
    if key or _gh_token():
        for a in range(0, n, chunk):
            idx = list(range(a, min(n, a + chunk)))
            ctx = ""
            if a > 0:
                ctx = "(Earlier lines for context only, do not plan them:)\n" + "\n".join(
                    f"- {_line_text(sents[j])}" for j in range(max(0, a - 3), a)) + "\n"
            body = ctx + "\n".join(
                f"{j + 1}. [beats={spans[j][2]}] {_line_text(sents[j])}"
                + (f"   (English: {_s(eng[j], 220)})" if j < len(eng) and eng[j] else "") for j in idx)
            data = None
            _cast_txt = ""
            if STATE.get("cast"):
                _cast_txt = ("Characters already defined earlier (reuse these EXACT keys and descriptions, add new ones only "
                             "for new people):\n" + "\n".join(f"- {k_}: {v_}" for k_, v_ in STATE["cast"].items()))
            _pp = PLAN_PROMPT.format(main=main or "(find it from the script)", step=step, script=body, cast=_cast_txt)
            for mdl in ("openai/gpt-4.1", "openai/gpt-4.1-mini"):        # v5.1: GitHub Models (alag free quota)
                data = _gh_chat(_pp, mdl, max_tokens=4000, timeout=150)
                if isinstance(data, dict) and isinstance(data.get("lines"), list):
                    STATE["planner"] = "github " + mdl.split("/")[-1]
                    break
                data = None
            for _try in range(2):
                if data or not key:
                    break
                data = _ask_json(key, [_pp], temperature=0.35, timeout=90)   # v6.3: 25s me 8 line ka plan aksar poora nahi hota tha
                if isinstance(data, dict) and isinstance(data.get("lines"), list):
                    STATE["planner"] = "gemini/backup"
                    break
                data = None
            if not data:
                log(f"   (director plan: lines {a + 1}-{idx[-1] + 1} Gemini se nahi bani – purana plan)", show=False)
                continue
            if isinstance(data.get("cast"), dict):
                for ck_, cv_ in list(data["cast"].items())[:8]:
                    ck_ = _s(ck_, 30).lower()
                    if ck_ and ck_ not in STATE["cast"] and isinstance(cv_, str) and len(cv_.split()) >= 4:
                        STATE["cast"][ck_] = _s(cv_, 200)
            for x in data["lines"]:
                try:
                    j = int(x.get("n")) - 1
                except Exception:
                    continue
                if j not in idx:
                    continue
                if data.get("topic") and not STATE.get("topic"):
                    STATE["topic"] = _s(data.get("topic"), 80) + (f" ({_s(data.get('genre'), 30)})" if data.get("genre") else "")
                if x.get("means"):
                    STATE.setdefault("means", {})[j] = _s(x.get("means"), 200)
                bs = []
                for b in (x.get("beats") or []):
                    if not isinstance(b, dict):
                        continue
                    show = _s(b.get("show"), 200)
                    ai_p = _s(b.get("ai"), 420) or show
                    _ck = _s(b.get("cast"), 30).lower()
                    _cd = STATE.get("cast", {}).get(_ck) if _ck else None
                    if _cd and _cd.lower()[:40] not in ai_p.lower():
                        ai_p = _s(f"{_cd}. {ai_p}", 560)      # v6.29b: same kirdaar, same kapde har shot me
                    q = [_clean_q(_s(q_, 50)) for q_ in (b.get("q") or []) if isinstance(q_, str) and _s(q_)][:3]
                    q = [q_ for q_ in q if q_]
                    if not show and not q:
                        continue
                    typ = _s(b.get("type"), 12).lower() or "footage"
                    if typ not in ("footage", "archive", "person", "map", "ai", "explain"):
                        typ = "footage"
                    who = _s(b.get("who"), 60)
                    if typ == "person" and who and not any(who.lower() in q_.lower() for q_ in q):
                        q = [f"{who}"] + q
                    if typ == "archive":
                        q = q + [f"{q[0]} archive footage"] if q else q
                    if typ != "person":
                        q = _with_generic(q, show, ai_p, _s(b.get("place"), 60), who)
                    bs.append({"show": show or (q[0] if q else ""), "q": (q or [show[:40]])[:4], "ai": ai_p,
                               "phrase": _s(b.get("phrase"), 40), "real": bool(b.get("real")) or typ == "person",
                               "type": typ, "place": _s(b.get("place"), 60), "who": who})
                if bs:
                    STATE["beats"][j] = bs
    # v6.38 MULTI-SUBJECT ACCURATE HINTS: align each beat to its exact ';' subject (e.g. Modi ; Parliament ; Constitution)
    _mhints = STATE.get("multi_hints") or {}
    _sw = _subject_words(sents, _mhints, key) if _mhints else {}
    STATE["fixed_beats"] = set()
    if _mhints:
        for _mi, _msubs in _mhints.items():
            if 0 <= _mi < n and isinstance(_msubs, list) and len(_msubs) >= 1:
                _ex_bs = list(STATE["beats"].get(_mi) or [])
                _aligned = []
                for _bi, _sq in enumerate(_msubs[:3]):
                    _sqc = _clean_q(_s(_sq, 60)) or _s(_sq, 60)
                    if not _sqc:
                        continue
                    _base_b = dict(_ex_bs[_bi]) if _bi < len(_ex_bs) and isinstance(_ex_bs[_bi], dict) else {}
                    # v6.41 SMART SIMPLIFIED FALLBACK: exact subject first, then cleaner shorter version of same subject!
                    _toks = [t_ for t_ in _sqc.split() if not re.match(r"^(19\d\d|20\d\d|night|day|closeup|aerial|exterior|interior|crowd|modern|old)$", t_, re.I)]
                    _simple_q = " ".join(_toks[:3]).strip() if len(_toks) >= 2 else ""
                    _extra_q = [_simple_q] if (_simple_q and _simple_q.lower() != _sqc.lower()) else []
                    _old_qs = [q_ for q_ in (_base_b.get("q") or []) if q_ and q_.lower() not in (_sqc.lower(), _simple_q.lower())]
                    # v8.3: script ka doosra raasta ("x / y") pehle, phir apne-aap chhota roop (aakhri 2 shabd)
                    _alts_l = (STATE.get("multi_alts") or {}).get(_mi) or []
                    _alt_q = [_clean_q(_s(a_, 60)) or _s(a_, 60) for a_ in (_alts_l[_bi] if _bi < len(_alts_l) else [])]
                    _head = ""          # v8.4.1: 'aakhri 2 shabd' wali query hatayi ("Singh portrait" jaisa kachra)
                    # v9.2 KHOJ KI SEEDHI: "longewala war memorial" na mile -> "longewala war" -> "longewala"
                    _lad = []
                    for _lq in [_sqc] + _alt_q:
                        _lad += _ladder(_lq)
                    _extra_q = [q_ for q_ in (_alt_q + _lad + _extra_q + ([_head] if _head else [])) if q_]
                    _ph_ = (_sw.get(_mi) or {}).get(_sq.strip().lower()) or _guess_word(sents[_mi], _sqc)
                    _aligned.append({
                        "show": _sqc,
                        "q": list(dict.fromkeys([_sqc] + _extra_q + _old_qs))[:7],
                        "ai": (_base_b.get("ai") if len(_msubs) >= 2 and _bi < len(_ex_bs) else "") or _sqc,
                        "phrase": _ph_ or "",
                        "real": True,
                        "type": _base_b.get("type") if _base_b.get("type") in ("person", "archive", "map") else "footage",
                        "place": _base_b.get("place") or "",
                        "who": _base_b.get("who") or "",
                    })
                if _aligned:
                    STATE["beats"][_mi] = _aligned
                    if len(_aligned) >= 2:
                        STATE["fixed_beats"].add(_mi)   # v7.6: jitne subject utne hi shot – extra shot NAHI
    # fallback: Gemini ka purana per-line plan (show / ai_prompt / q)
    try:
        import sources
    except Exception:
        sources = None
    for i in range(n):
        need = max(1, int(spans[i][2]))
        bs = list(STATE["beats"].get(i) or [])
        if i in STATE.get("fixed_beats", ()) and bs:
            need = len(bs)
        if not bs:
            rp = (getattr(sources, "RAW_PLAN", {}) or {}).get(i) or {} if sources else {}
            show = _s((getattr(sources, "SHOW", {}) or {}).get(i) if sources else "", 200) or _s(rp.get("show"), 200) \
                or _s(eng[i] if i < len(eng) else "", 200)
            ai_p = _s(rp.get("ai_prompt"), 400) or show
            qs = [q_ for q_ in (rp.get("q") or []) if isinstance(q_, str)][:4]
            if not qs:
                # v9.0: pehle yahan "show[:40]" tha = anuvaad ke pehle 40 akshar ("True story of the historic encount")
                # -> Pixabay library/fireworks/rocket deta tha. Ab line ke 2-3 asli shabd (v89 lock baad me subject lagata hai).
                try:
                    _kw = sources.keywords(show) if sources else []
                except Exception:
                    _kw = []
                qs = [x_ for x_ in (" ".join(_kw[:3]), " ".join(_kw[:2])) if x_] or [show[:40]]
            angles = ("wide establishing shot", "medium shot", "close-up detail shot", "low angle shot")
            bs = [{"show": show, "q": [qs[k % len(qs)]], "ai": f"{angles[k % 4]}, {ai_p}", "phrase": "",
                   "real": False} for k in range(need)]
        while len(bs) < need:                        # Gemini ne kam beat diye -> alag angle se bharo
            b0 = bs[len(bs) % len(bs)]
            bs.append(dict(b0, ai=f"another view, close-up detail, {b0['ai']}", phrase=""))
        STATE["beats"][i] = bs[:need]
    try:                                              # v8.9: har beat ka apna subject (Kalam + ISRO rocket), zero-API
        import v89_guard as _v89
        _fx_lines = set(STATE.get("fixed_beats", ()))
        _bb = {i_: v_ for i_, v_ in STATE["beats"].items() if i_ not in _fx_lines}
        _before = {i_: len(v_) for i_, v_ in _bb.items()}
        _v89.fix_beats(_bb, [_line_text(s_) for s_ in sents], eng, spans, main=main)
        for i_, v_ in _bb.items():
            STATE["beats"][i_] = v_
            if len(v_) != _before.get(i_):
                STATE["fixed_beats"].add(i_)            # naye subject beat ko trim mat karo
    except Exception as _v89e:
        log(f"   (v8.9 beat lock skip: {str(_v89e)[:80]})", show=False)
    STATE["on"] = True
    good = sum(1 for i in range(n) if STATE["beats"].get(i))
    log(f"   🎬 Director: {good}/{n} lines ke liye {sum(len(v) for v in STATE['beats'].values())} alag beat-shot plan bane")
    return STATE["beats"]


def inject(vb_module):
    """visual_brain.PLAN[i]['beats'] me daalo -> visual_pick har beat ki alag khoj + word-timestamp pe cut."""
    if vb_module is None:
        return
    for i, bs in STATE["beats"].items():
        try:
            p = vb_module.PLAN.get(i)
            if not isinstance(p, dict):
                p = {}
                vb_module.PLAN[i] = p
            p["beats"] = [{"subject": b["show"], "query": (b["q"] or [b["show"]])[0], "phrase": b.get("phrase", "")}
                          for b in bs]
        except Exception:
            pass


def queries(i):
    out = []
    for b in STATE["beats"].get(i) or []:
        out += [q for q in b.get("q") or [] if q]
    return list(dict.fromkeys(out))[:6]


def beat_texts(i):
    return [b["show"] for b in STATE["beats"].get(i) or []]


# ------------------------------------------------------------------ frames
def _frame(item, width=384):
    p = item.get("path")
    if not p or not Path(str(p)).exists():
        return None
    try:
        from PIL import Image
        if item.get("kind") == "image" or Path(str(p)).suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
            im = Image.open(p).convert("RGB")
        else:
            ss = float(item.get("ss") or 0.0) + 1.0
            r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{ss:.2f}", "-i", str(p), "-frames:v", "1",
                                "-vf", f"scale={width}:-2", "-f", "image2pipe", "-vcodec", "mjpeg", "-"],
                               capture_output=True, timeout=20, stdin=subprocess.DEVNULL)
            if not r.stdout:
                r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(p), "-frames:v", "1",
                                    "-vf", f"scale={width}:-2", "-f", "image2pipe", "-vcodec", "mjpeg", "-"],
                                   capture_output=True, timeout=20, stdin=subprocess.DEVNULL)
            if not r.stdout:
                return None
            im = Image.open(io.BytesIO(r.stdout)).convert("RGB")
        im.thumbnail((width, width * 2))
        return im
    except Exception:
        return None


def _jpg(im):
    b = io.BytesIO()
    im.save(b, "JPEG", quality=70)
    return b.getvalue()


# ------------------------------------------------------------------ 2) judge (Gemini Vision, sab ke sab)
_WIKI_HINT = {}


def _wiki_face_hint(name):
    """v5.4: Free Wikipedia summary check for real named person verification. v6.3: cache (har row pe network nahi)."""
    k = str(name or "").strip().lower()
    if k in _WIKI_HINT:
        return _WIKI_HINT[k]
    _WIKI_HINT[k] = ""
    try:
        import requests, urllib.parse
        u = "https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(str(name).strip().replace(" ", "_"))
        r = requests.get(u, timeout=4, headers={"User-Agent": "VG-VideoTool/5.4"})
        if r.status_code == 200:
            d = r.json()
            _WIKI_HINT[k] = (d.get("description") or "")[:90]
            return _WIKI_HINT[k]
    except Exception:
        pass
    return ""


JUDGE_PROMPT = """You are a very strict B-roll editor of a top Hindi Shorts channel. Topic of the video: {topic}.
For each candidate you get the narration line (Hindi + English), the planned beats (what must be seen) and one frame.
Score 0-10 how well the frame SHOWS what is being said:
 10 = exactly what the line/beat says (right subject, right action, right place/era)
  8 = clearly the right subject and context - a viewer instantly connects it to the words
  6 = right topic, generic but acceptable
  4 = weak: same broad topic but wrong subject/action/place/era
  2 = wrong or misleading (different person/country/thing, different genre than the video)
  0 = unrelated; OR burned-in titles/subtitles/big text/watermark/logo; OR a slide/diagram/whiteboard/screenshot
      of a web page; OR cartoon/clip-art when real footage is needed; OR black, washed-out, blurry or tiny frame;
      OR cameras / camera lenses / tripods / photographers / film crews / studio gear / microphones when the line
      is NOT about them; OR generic filler (bokeh lights, abstract particles, random smiling people, sky timelapse)
"b" = beat number (1..N) the frame fits best, "why" = 3-8 words.
Return ONLY JSON: {{"r": [{{"c": 1, "s": 7, "b": 1, "why": ".."}}]}}"""


def _row_text(n, row):
    cid, lt, et, bts, im = row
    bl = " | ".join(f"{k + 1}) {b}" for k, b in enumerate(bts)) or "-"
    _rt_res = f"Candidate {n}: LINE: \"{lt[:220]}\" (English: {et[:200]}) BEATS: {bl[:500]}"
    # v5.4.2: Wikipedia person identity check for real named people (stops wrong guest faces!)
    try:
        _bts_str = " ".join(str(x) for x in (row[3] or []))
        _m_cap = re.search(r"\b([A-Z][a-z]{2,}\s+[A-Z][a-z]{2,})\b", _bts_str)
        if _m_cap:
            _wh = _wiki_face_hint(_m_cap.group(1))
            if _wh:
                return _rt_res + f" [VERIFY PERSON {_m_cap.group(1)}: {_wh}]"
    except Exception:
        pass
    return _rt_res

def _parse_judge(data, rows):
    out = {}
    if isinstance(data, dict):
        for r in data.get("r") or data.get("results") or []:
            try:
                n = int(r.get("c") or r.get("n")) - 1
                if 0 <= n < len(rows):
                    s = max(0.0, min(10.0, float(r.get("s") if r.get("s") is not None else r.get("score"))))
                    b = int(r.get("b") or 1) - 1
                    out[rows[n][0]] = (s, b, _s(r.get("why"), 80))
            except Exception:
                continue
    return out


def _judge_gh(rows):
    """GitHub Models GPT-4.1-mini vision: har candidate ka text + uski photo saath-saath (detail low = sasta)."""
    import base64
    content = [{"type": "text", "text": JUDGE_PROMPT.format(topic=STATE.get("topic") or "see lines")}]
    for n, row in enumerate(rows, 1):
        content.append({"type": "text", "text": _row_text(n, row)})
        content.append({"type": "image_url", "image_url": {
            "url": "data:image/jpeg;base64," + base64.b64encode(_jpg(row[4])).decode(), "detail": "low"}})
    for mdl in ("openai/gpt-4.1-mini", "openai/gpt-4.1"):
        data = _gh_chat(content, mdl, max_tokens=1500, timeout=120)
        res = _parse_judge(data, rows)
        if res:
            return res, "github " + mdl.split("/")[-1]
    return {}, ""


def _judge_gemini(key, rows):
    if STATE.get("gemini_dead"):
        return {}
    parts = [JUDGE_PROMPT.format(topic=STATE.get("topic") or "see lines")]
    for n, row in enumerate(rows, 1):
        parts += [_row_text(n, row), {"jpg": _jpg(row[4])}]
    try:
        from ai import _ask_gemini, parse_json        # sirf Gemini (backup Groq 5 photo se zyada nahi le sakta)
        txt = _ask_gemini(key, parts, True, False, 0.1, 60, 2, 120)
        if not txt:
            # v6.3: ek baar ki hichki pe poori video ke liye band nahi – 2 baar lagatar fail tab band
            STATE["gemini_fail"] = int(STATE.get("gemini_fail") or 0) + 1
            try:                                      # v6.6: chupchaap nahi – asli wajah log me dikhe
                import ai as _aiw
                _why = "limit/busy" if _aiw.BUSY.get("flag") else "khaali jawab"
            except Exception:
                _why = "khaali jawab"
            log(f"   ⚠️ Gemini vision judge ne jawab nahi diya ({_why}) – backup judge pe ja raha hoon")
            if STATE["gemini_fail"] >= 2:
                STATE["gemini_dead"] = True
            return {}
        STATE["gemini_fail"] = 0
        return _parse_judge(parse_json(txt), rows)
    except Exception as e:
        log(f"   ⚠️ director gemini judge fail: {str(e)[:120]}")
        return {}


def _judge_backup(keys, rows):
    """Groq / OpenRouter free vision: 1 request me max 3 photo, photo usi kram me jaise candidates likhe."""
    out = {}
    try:
        import free_ai
        bk = {k: v for k, v in (keys or {}).items() if k in ("GROQ", "OPENROUTER") and v}
        if not bk or STATE.get("backup_judge_dead"):
            return out
        _t_start = time.time()
        _fails = 0
        for a in range(0, len(rows), 3):
            if time.time() - _t_start > 150:
                log("   ⏱️ Backup vision judge 150s limit – baaki CLIP/local vision pe", show=True)
                break
            ch = rows[a:a + 3]
            prompt = JUDGE_PROMPT.format(topic=STATE.get("topic") or "see lines") + \
                "\nThe images are attached in the SAME order as the candidates.\n" + \
                "\n".join(_row_text(n, r) for n, r in enumerate(ch, 1)) + "\nReply with JSON only."
            txt, who = free_ai.ask_vision(bk, prompt, [_jpg(r[4]) for r in ch], timeout=45)
            if txt:
                from ai import parse_json
                _parsed = _parse_judge(parse_json(txt), ch)
                if _parsed:
                    out.update(_parsed)
                    _fails = 0
                    continue
            _fails += 1
            if _fails >= 2:
                STATE["backup_judge_dead"] = True
                log("   ⚠️ Backup vision judge 2 baar lagatar fail – aage CLIP/local vision pe ja raha hoon", show=True)
                break
    except Exception as e:
        log(f"   ⚠️ director backup judge fail: {str(e)[:120]}")
    return out


def _judge_cf(keys, rows):
    """v6.3.7: Cloudflare Workers AI vision backup (llama-4-scout / mistral-small) – CLIP se pehle asli aankh."""
    out = {}
    import base64, os, requests
    tok = ((keys or {}).get("CF_API_TOKEN") or os.environ.get("CF_API_TOKEN") or os.environ.get("CLOUDFLARE_API_TOKEN") or "").strip()
    if not tok or STATE.get("cf_judge_dead"):
        return out
    acc = ((keys or {}).get("CF_ACCOUNT_ID") or os.environ.get("CF_ACCOUNT_ID") or os.environ.get("CLOUDFLARE_ACCOUNT_ID")
           or "79108b20de09ead3bfff43e738f1b8b9").strip()
    from ai import parse_json
    _cf_t0 = time.time()
    _cf_fails = 0
    for a in range(0, len(rows), 3):
        if time.time() - _cf_t0 > 120:
            log("   ⏱️ Cloudflare vision judge 120s limit – baaki CLIP/local vision pe", show=True)
            break
        ch = rows[a:a + 3]
        content = [{"type": "text", "text": JUDGE_PROMPT.format(topic=STATE.get("topic") or "see lines") +
                    "\nThe images are attached in the SAME order as the candidates.\n" +
                    "\n".join(_row_text(n, r) for n, r in enumerate(ch, 1)) + "\nReply with JSON only."}]
        for r_item in ch:
            content.append({"type": "image_url", "image_url": {
                "url": "data:image/jpeg;base64," + base64.b64encode(_jpg(r_item[4])).decode()}})
        got = None
        for mdl in ("@cf/meta/llama-4-scout-17b-16e-instruct", "@cf/mistralai/mistral-small-3.1-24b-instruct"):
            for attempt in range(2):
                try:
                    resp = requests.post(
                        f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/{mdl}",
                        headers={"Authorization": f"Bearer {tok}"}, timeout=90,
                        json={"messages": [{"role": "user", "content": content}], "max_tokens": 1200, "temperature": 0.1}
                    )
                    if resp.status_code == 429 and attempt == 0 and "4006" not in (resp.text or ""):
                        time.sleep(5)
                        continue
                    if resp.status_code != 200:
                        if "4006" in (resp.text or "") or "daily free allocation" in (resp.text or "").lower():
                            STATE["cf_judge_dead"] = True
                            log("   ⚠️ Cloudflare vision judge: roz ki free limit (4006) khatam")
                            return out
                        log(f"   ⚠️ CF vision judge {mdl.split('/')[-1][:18]}: HTTP {resp.status_code}")
                        break
                    rj = (resp.json() or {}).get("result") or {}
                    txt = rj.get("response") if isinstance(rj, dict) else ""
                    if isinstance(txt, dict):
                        txt = json.dumps(txt)
                    parsed = _parse_judge(parse_json(txt), ch)
                    if parsed:
                        got = parsed
                        break
                except Exception as e:
                    log(f"   ⚠️ CF vision judge fail: {str(e)[:100]}")
                    break
            if got:
                out.update(got)
                _cf_fails = 0
                break
        if not got:
            _cf_fails += 1
            if _cf_fails >= 2:
                STATE["cf_judge_dead"] = True
                log("   ⚠️ Cloudflare vision judge 2 baar lagatar fail – aage CLIP/local vision pe", show=True)
                break
    return out


def _clip_judge(rows):
    """Gemini band -> v8.6 Zero-API Local Vision (style.txt: zero_api_vision = haan), warna purana CLIP_MAX=5.5."""
    try:
        import local_vision as _lv
        if _lv.enabled():
            _lout = _lv.judge_rows(rows)
            if _lout:
                return _lout
    except Exception as _lve:
        log(f"   ⚠️ local_vision fallback to clip: {str(_lve)[:80]}", show=True)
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
            s = max(0.0, min(10.0, (v - 0.17) / 0.015))      # 0.17 -> 0, ~0.32 -> 10
            if float(neg[0]) > v + 0.02:
                s = min(s, 3.0)
            out[cid] = (round(min(s, CLIP_MAX), 1), max(0, best - 1), "clip andaza")
    except Exception as e:
        log(f"   (director clip judge skip: {str(e)[:80]})", show=False)
    return out


def judge(rows, keys, batch=10, threads=2):
    """v5.1 jaanch ki chain: GitHub Models (alag free quota) -> Gemini -> Groq/OpenRouter -> CLIP andaza."""
    key = (keys or {}).get("GEMINI")
    res, who = {}, set()
    if not rows:
        return res
    try:                                                 # v8.3: sirf_local test -> sirf CLIP (bina API)
        import local_brain as _lb
        if _lb.sirf_local():
            r = _clip_judge(rows)
            if r:
                STATE["judge"] = "local-vision" if any("local-vision" in str(v[2]) for v in r.values()) else "clip"
            return r or {}
    except Exception:
        pass
    chunks = [rows[a:a + batch] for a in range(0, len(rows), batch)]
    if _gh_token():
        with ThreadPoolExecutor(max_workers=threads) as ex:
            for r, w in ex.map(_judge_gh, chunks):
                if r:
                    res.update(r); who.add(w)
    miss = [r for r in rows if r[0] not in res]
    if miss and key:
        chunks = [miss[a:a + batch] for a in range(0, len(miss), batch)]
        with ThreadPoolExecutor(max_workers=threads) as ex:
            for r in ex.map(lambda ch: _judge_gemini(key, ch), chunks):
                if r:
                    res.update(r); who.add("gemini")
    miss = [r for r in rows if r[0] not in res]
    if miss:
        r = _judge_backup(keys, miss)
        if r:
            res.update(r); who.add("groq/openrouter")
    miss = [r for r in rows if r[0] not in res]
    if miss and STATE.get("cf_vision_on", True):
        r = _judge_cf(keys, miss)
        if r:
            res.update(r); who.add("cf-vision")
    miss = [r for r in rows if r[0] not in res]
    if miss:
        r = _clip_judge(miss)
        if r:
            res.update(r)
            _jtag = "local-vision" if any("local-vision" in str(v[2]) for v in r.values()) else "clip"
            who.add(_jtag)
    if who:
        old = set(x for x in str(STATE.get("judge") or "").split("+") if x and x != "none")
        STATE["judge"] = "+".join(sorted(old | who))
    return res


# ------------------------------------------------------------------ dedupe (dHash, poori video me)
class _Dedup:
    """Ek hi photo/clip (ya lagbhag same dikhne wali) poori video me dobara nahi. AI photo bhi isme aati hai."""

    def __init__(self, thr=9):
        self.thr = thr
        self.keys = set()
        self.hashes = []
        self._cache = {}

    def _key(self, it):
        return str(it.get("url") or "").split("#")[0].lower() or str(it.get("path") or "")

    def _dh(self, it):
        k = str(it.get("path") or "") + "|" + str(it.get("ss") or "")
        if k not in self._cache:
            try:
                from unique_guard import _dhash
                im = _frame(it, 160)
                self._cache[k] = _dhash(im) if im is not None else None
            except Exception:
                self._cache[k] = None
        return self._cache[k]

    def is_duplicate(self, it):
        if self._key(it) in self.keys:
            return True
        h = self._dh(it)
        return h is not None and any(bin(h ^ x).count("1") <= self.thr for x in self.hashes)

    def register(self, it):
        self.keys.add(self._key(it))
        h = self._dh(it)
        if h is not None:
            self.hashes.append(h)


def _prior(it):
    """Jaanch na ho paye to purane picker (CLIP) ke score se andaza; wo bhi na ho to 7 (rakh lo)."""
    try:
        v = it.get("score")
        if v is not None:
            return max(0.0, min(10.0, (float(v) - 0.17) / 0.015))
    except Exception:
        pass
    return 7.0


# ------------------------------------------------------------------ 3) AI fill
_PEOPLE_RE = re.compile(r"\b(man|men|woman|women|people|person|persons|crowd|soldiers?|scientists?|engineers?|workers?|"
                        r"farmers?|child|children|boy|girl|king|queen|army|staff|team|audience|family|students?|doctor|"
                        r"police|leader|businessman|officer|villagers?|traders?|astronauts?|pilot|player|fans|guard|"
                        r"monk|priest|chef|artist|crew|mob|protesters?|portrait|face|he|she|they)\b", re.I)


def _has_faces(path):
    """v8.3.2: AI photo me chehre? (OpenCV Haar, CPU, ~50ms). Kuch gadbad -> False."""
    try:
        import cv2
        im = cv2.imread(str(path))
        if im is None:
            return False
        g = cv2.cvtColor(cv2.resize(im, (min(720, im.shape[1]), int(im.shape[0] * min(720, im.shape[1]) / im.shape[1]))),
                         cv2.COLOR_BGR2GRAY)
        casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        if casc.empty():
            return False
        faces = casc.detectMultiScale(g, 1.12, 6, minSize=(max(18, g.shape[1] // 30),) * 2)
        return len(faces) > 0
    except Exception:
        return False


def _ai_image(prompt, work, W, H, keys, topic, seed):
    """v8.3.2: line insaan ki nahi -> prompt me 'koi insaan nahi' + baad me chehra-jaanch (chaand par saadi wali
    auratein / lander ke paas astronaut jaisi galti nahi)."""
    try:
        import cloud_visuals
        people_ok = bool(_PEOPLE_RE.search(str(prompt or "")))
        pr = str(prompt or "")
        if not people_ok:
            pr += ", empty scene, no people, no humans, no astronauts, no crowd, no text, no letters, no writing"
        for k in range(2):
            p = cloud_visuals.generate_scene_image(pr, Path(work) / "ai_visuals", topic="" if not people_ok else topic,
                                                   W=W, H=H, keys=keys, variation=seed + k * 977, raw=True)
            if not (p and Path(p).exists()):
                return None
            if people_ok or not _has_faces(p):
                return Path(p)
            log(f"   🚫 AI photo me insaan aa gaye (line insaan ki nahi) – dobara: {pr[:50]}", show=True)
            pr = "object only, nobody in frame, " + pr
        return None
    except Exception as e:
        log(f"   ⚠️ director AI photo fail: {str(e)[:120]}")
        return None


def _special(items):
    for x in items or []:
        if x.get("face") or x.get("whole"):
            return True
        if str(x.get("src", "")).lower().startswith(SKIP_SRC):
            return True
    return False


def _fetch_real_subject_photos(subject, keys, max_n=2, cache=None):
    """v6.31: Priority-2 real photos for named person / fort / monument / org (Wikidata -> Wikipedia/Wikimedia/Pinterest)."""
    subj = (subject or "").strip()
    if not subj or len(subj) < 2:
        return []
    ck = subj.lower()
    if cache is not None and ck in cache:
        return list(cache[ck])
    out, seen = [], set()
    try:
        import sources
        cands = []
        try:
            import entity as _ent
            e = _ent.resolve(subj) or {}
            if e and e.get("type") in ("person", "place", "brand", "thing"):
                for m in _ent.media(e, 4):
                    if m.get("kind") == "image" and m.get("url"):
                        cands.append(dict(m, entity=e.get("label") or subj, _real_subject=True, _rsrc=f"entity ({e.get('type')})"))
        except Exception as _ee:
            log(f"   ⚠️ real subject entity skip ({subj[:30]}): {str(_ee)[:80]}", show=True)
        try:
            import web_sources as _ws
            _wq = [subj]
            try:                                         # v8.4.1: akela jagah ka naam -> pehchaan (Punjab -> Golden Temple)
                import visual_sanity as _vs0
                _wq = (_vs0.place_queries(subj)[:2] or []) + [subj]
            except Exception:
                pass
            for _q1 in _wq[:3]:
                for m in _ws.real_subject_images(_q1, n=4, keys=keys):
                    if m.get("url"):
                        cands.append(dict(m, entity=subj, _real_subject=True, _rsrc="real photo (wiki/pinterest)"))
                if len(cands) >= 6:
                    break
        except Exception as _we:
            log(f"   ⚠️ real subject web skip ({subj[:30]}): {str(_we)[:80]}", show=True)
        try:                                             # v8.4.1: 'Ravens, Tower of London' / 'Kingfisher in Ludhiana' hatao
            import visual_sanity as _vs1
            _nb = len(cands)
            cands = [c for c in cands if not _vs1.mismatch(f"{c.get('title', '')} {c.get('credit', '')} {c.get('url', '')}", subj)]
            if len(cands) < _nb:
                log(f"   🚫 {subj[:30]}: {_nb - len(cands)} photo hatayi (jaanwar/kachra, line se matlab nahi)", show=False)
        except Exception:
            pass
        for c in cands:
            u = str(c.get("url") or "").split("?")[0]
            if not u or u in seen:
                continue
            seen.add(u)
            p = sources.download(c)
            if not p:
                continue
            try:
                import visual_quality_gate as _vqg
                _ok, _why = _vqg.check(p, "image")
                if not _ok:
                    continue
            except Exception:
                pass
            out.append({
                "kind": "image", "path": p, "url": c.get("url"),
                "credit": c.get("credit", ""), "src": c.get("_rsrc") or "real subject photo",
                "entity": c.get("entity") or subj, "_real_subject": True, "hero": True,
            })
            if len(out) >= max_n:
                break
    except Exception as _fe:
        log(f"   ⚠️ real subject fetch error ({subj[:30]}): {str(_fe)[:90]}", show=True)
    if cache is not None:
        cache[ck] = list(out)
    return out


def judge_and_fill(found, sents, eng, keys, work, W, H, topic="", skip_lines=(), user_ai=None, face_lines=(),
                   style=None, time_budget_s=420, search_fn=None, map_fn=None, spans=None, max_maps=1,
                   explain_fn=None, long_mode=False):
    """found[i] = (items, kw). Har normal line ko verified visual deta hai (item['dir']=True). Jo beat sahi na bhare,
    wo hata diya jaata hai (pichhla shot lamba chalega) – ek hi clip 2 baar NAHI."""
    t0 = time.time()
    if long_mode and time_budget_s < 900:
        time_budget_s = 900   # v5.4.3: 15-min budget for 5-6 min Long videos (no 2nd-half cutoff!)
    user_ai = user_ai or {}
    STATE["judge"] = "none"; STATE["ai_fail"] = 0; STATE["fix"] = None
    STATE["gemini_fail"] = 0; STATE["gemini_dead"] = False; STATE["backup_judge_dead"] = False
    _st = style or {}
    def _on(k, d="haan"):
        return str(_st.get(k, d)).strip().lower() not in ("nahi", "no", "off", "0", "false", "band")
    REAL_FIRST = _on("asli_pehle")        # v6.3: asli visual 6/10+ ho to AI nahi
    REAL_SUBJ_FIRST = _on("asli_subject_pehle")  # v6.31: Real Video > Real Subject Photo > Generic Stock > AI
    EXPLAIN_OVER_REAL = _on("explainer_over_real", "haan")  # v6.36: Multi-stop maps + explainer badges over real media
    GENERIC_STOCK_ON = _on("generic_stock", "nahi")         # v6.36: Generic Pixabay filler deprioritized by default
    V637_FIX = _on("visual_fix_v637")     # v6.3.7: CLIP deadlock fix + CF vision backup (style.txt switch)
    STATE["cf_vision_on"] = V637_FIX
    STATE["face_rej"] = 0; STATE["beat_search"] = {}
    if topic and not STATE.get("topic"):
        STATE["topic"] = _s(topic, 80)
    vertical = H > W
    guard = _Dedup()
    _RM = None
    if _on("repeat_memory"):
        try:
            import repeat_memory as _RM
            _RM.load()
        except Exception:
            _RM = None
    STATE["pool"] = {}

    def _BANNED_GEAR(c, li):
        """v6.6: camera/lens/studio gear wali clip (url/title/query me) – jab line camera ke baare me NA ho."""
        meta = " ".join(str(c["it"].get(k_) or "") for k_ in ("url", "title", "tags", "_q", "query", "alt")).lower()
        if not _GEAR_RE.search(meta):
            return False
        return not _GEAR_LINE_RE.search(_line_text(sents[li]) + " " + _s(eng[li] if li < len(eng) else "", 300))
    # v5.1: map / news / tweet card -> sirf pehla beat; us line ke baaki beat ke liye asli footage khojo
    cards = {}
    for i in range(len(found)):
        its = list(found[i][0] or [])
        if i in skip_lines or i in face_lines or not its or not STATE["beats"].get(i):
            continue
        if any(str(x.get("src", "")).lower().startswith(CARD_SRC) for x in its) and \
                not any(str(x.get("src", "")).lower().startswith(SKIP_SRC) or x.get("face") for x in its):
            card = next(x for x in its if str(x.get("src", "")).lower().startswith(CARD_SRC))
            if str(card.get("src", "")).lower().startswith("news") and not NEWS_RE.search(_line_text(sents[i])):
                # v6.3: line me koi khabar/report/faisla nahi -> akhbaar wala card filler nahi (cyclone wali galti)
                log(f"   📰 line {i + 1}: news card hataya (line khabar ki nahi) – asli footage khojenge", show=False)
                found[i] = ([x for x in its if not str(x.get("src", "")).lower().startswith("news")], found[i][1])
                continue
            cards[i] = dict(card, whole=False, ss=0.0, dir=True, vscore=None, vwhy="card", beat=0)
            found[i] = ([], found[i][1])
    if cards and search_fn is not None:
        def _srch(i):
            try:
                r = search_fn(i)
                return i, list((r[0] if isinstance(r, tuple) else r) or [])
            except Exception:
                return i, []
        with ThreadPoolExecutor(max_workers=2) as ex:
            for i, its in ex.map(_srch, list(cards)):
                its = [x for x in its if not str(x.get("src", "")).lower().startswith(CARD_SRC + SKIP_SRC)
                       and not x.get("whole")]
                found[i] = (its, found[i][1])
        log(f"   🗺 Director: {len(cards)} card-line (map/news/tweet) – card sirf pehle beat pe, baaki asli footage")
    # v5.3: jis line pe koi footage hi nahi (jaise subscribe wali aakhri line) -> uske beats ki khoj
    empties = [i for i in range(len(found)) if i not in cards and i not in skip_lines and i not in face_lines
               and STATE["beats"].get(i) and not (found[i][0] or [])]
    if empties and search_fn is not None:
        def _srch2(i):
            try:
                r = search_fn(i)
                return i, [x for x in list((r[0] if isinstance(r, tuple) else r) or [])
                           if not x.get("whole") and not str(x.get("src", "")).lower().startswith(CARD_SRC + SKIP_SRC)]
            except Exception:
                return i, []
        with ThreadPoolExecutor(max_workers=2) as ex:
            for i, its in ex.map(_srch2, empties):
                found[i] = (its, found[i][1])
    # v5.3: apni LIBRARY (pichhli videos me 8/10+ pass hui clips) se bhi candidates
    try:
        import clip_library as _lib
        _lib.load()
        lib_jobs = []
        for i in range(len(found)):
            if i in skip_lines or i in face_lines or not STATE["beats"].get(i):
                continue
            if any(x.get("face") or x.get("whole") for x in (found[i][0] or [])):
                continue
            texts = [b["show"] for b in STATE["beats"][i]] + [q for b in STATE["beats"][i] for q in (b.get("q") or [])]
            have = {str(x.get("url") or "") for x in (found[i][0] or [])}
            if not _on("library_use", "nahi"):       # v9.1: purani library band – har video har line ki taaza khoj
                continue
            for e in _lib.find(texts, n=3, exclude=have):
                lib_jobs.append((i, e))
        if lib_jobs:
            def _mat(x):
                i, e = x
                return i, _lib.materialize(e)
            with ThreadPoolExecutor(max_workers=2) as ex:
                got = [(i, it) for i, it in ex.map(_mat, lib_jobs) if it]
            for i, it in got:
                found[i] = (list(found[i][0] or []) + [it], found[i][1])
            if got:
                log(f"   📚 Library: pichhli videos ki {len(got)} pass hui clips bhi muqable me")
    except Exception as _le:
        log(f"   (library skip: {str(_le)[:80]})", show=False)
    # v6.3: HAR BEAT KI APNI ASLI KHOJ (Pixabay / Wikimedia / NASA / Archive) – judge ke saamne zyada asli maal
    if _on("asli_khoj"):
        try:
            import beat_search as _bsr
            _bl = {}
            for i in range(len(found)):
                if i in skip_lines or i in face_lines or i in cards or not STATE["beats"].get(i):
                    continue
                if any(x.get("face") or x.get("whole") or str(x.get("src", "")).lower().startswith(SKIP_SRC)
                       for x in (found[i][0] or [])):
                    continue
                if i in user_ai and user_ai.get(i):
                    continue                              # aapne "|| AI:" likha hai -> wahi
                _bl[i] = STATE["beats"][i]
            _have = [x.get("url") for i in range(len(found)) for x in (found[i][0] or [])]
            _bud = 420 if long_mode else 240
            _got = _bsr.search_all(_bl, keys, _have, per_beat=3, max_dl=(110 if long_mode else 60), budget_s=_bud)
            for i, its in _got.items():
                found[i] = (list(found[i][0] or []) + its, found[i][1])
            STATE["beat_search"] = dict(_bsr.STATS)
            log(f"   🔎 Beat khoj: {_bsr.STATS['beats']} beat, {_bsr.STATS['found']} asli mile, "
                f"{_bsr.STATS['dl']} download -> judge ke saamne ({_bsr.STATS['secs']}s)")
        except Exception as _bse:
            log(f"   (beat khoj skip: {str(_bse)[:100]})", show=False)
    # v6.42 PER-SUBJECT MULTI-BEAT FETCH: When script has "apj abdul kalam ; atal bihari vajpayee",
    # fetch dedicated real photos for Beat 1 & Beat 2 so Beat 0 (Kalam) NEVER steals Beat 1 (Vajpayee)!
    _mh_all = STATE.get("multi_hints") or {}
    if _mh_all and _on("strict_subject_sync", "haan"):
        try:
            import web_sources as _ws_mh
            _mh_added = 0
            for _mi, _msubs in _mh_all.items():
                if not (0 <= _mi < len(found)) or _mi in skip_lines or _mi in face_lines:
                    continue
                if not isinstance(_msubs, list) or len(_msubs) < 2:
                    continue
                # Tag Beat-0 initial items so Beat 1/2 prefer their own subject!
                _base_its = [dict(x_, beat_lock=0) if isinstance(x_, dict) and "beat_lock" not in x_ else x_
                             for x_ in (found[_mi][0] or [])]
                _have_u = {str(x_.get("url") or "") for x_ in _base_its if isinstance(x_, dict)}
                for _bj, _subj in enumerate(_msubs[1:3], start=1):
                    _sq = str(_subj or "").strip()
                    if not _sq:
                        continue
                    _got_s = []
                    try:
                        _got_s = _ws_mh.real_subject_images(_sq, limit=3, exclude=_have_u) or []
                    except Exception:
                        _got_s = []
                    for _gi in _got_s[:2]:
                        if isinstance(_gi, dict) and _gi.get("path") and Path(str(_gi["path"])).exists():
                            _gi = dict(_gi, beat_lock=_bj, real_subject=True)
                            _base_its.append(_gi)
                            if _gi.get("url"): _have_u.add(str(_gi["url"]))
                            _mh_added += 1
                found[_mi] = (_base_its, found[_mi][1])
            if _mh_added:
                log(f"   🎯 Multi-Subject Beat Sync: {_mh_added} alag-subject real photos jodi gayi ✓", show=True)
        except Exception as _mhe:
            log(f"   (multi-subject beat fetch skip: {str(_mhe)[:80]})", show=False)
    try:
        import visual_brain as _vb
    except Exception:
        _vb = None
    # v6.31: Har person / place / fort / org line ke liye REAL subject photos judge ke saamne (AI/generic stock se pehle)
    if REAL_SUBJ_FIRST:
        try:
            _rs_cache = {}
            _rs_added = 0
            for i in range(len(found)):
                if i in skip_lines or i in face_lines or not STATE["beats"].get(i):
                    continue
                if i in user_ai and user_ai.get(i):
                    continue
                _subjs = []
                for _b in (STATE["beats"].get(i) or []):
                    if _b.get("type") == "person" and _b.get("who"):
                        _subjs.append(str(_b["who"]).strip())
                if _vb is not None:
                    _pl_i = _vb.PLAN.get(i) or {}
                    for _k in ("person", "place", "org"):
                        _v = str(_pl_i.get(_k) or "").strip()
                        if _v and _v not in _subjs:
                            _subjs.append(_v)
                if not _subjs:
                    continue
                _have_u = {str(x.get("url") or "") for x in (found[i][0] or [])}
                _subjs = [x_ for x_ in _subjs if x_.strip().lower() not in ("usa", "u.s.a.", "global", "world", "earth", "india", "people", "human", "humans")]
                for _sj in _subjs[:2]:
                    _rphs = _fetch_real_subject_photos(_sj, keys, max_n=2, cache=_rs_cache)
                    _new_r = [x for x in _rphs if str(x.get("url") or "") not in _have_u]
                    if _new_r:
                        found[i] = (list(found[i][0] or []) + _new_r, found[i][1])
                        _have_u.update(str(x.get("url") or "") for x in _new_r)
                        _rs_added += len(_new_r)
            if _rs_added:
                log(f"   📸 Asli Subject Photos (v6.31): {_rs_added} real person/place/fort photos judge ke saamne", show=True)
        except Exception as _rje:
            log(f"   ⚠️ real subject inject skip: {str(_rje)[:100]}", show=True)
    n = len(found)
    lines_todo = []
    for i in range(n):
        items = list(found[i][0] or [])
        if i in skip_lines or i in face_lines or _special(items) or not STATE["beats"].get(i):
            # whole-line cards / aapki footage / chehra: un ko guard me register karo (repeat na ho)
            for x in items:
                if guard: guard.register(x)
            continue
        lines_todo.append(i)
    # --- a) saare candidates ka frame + Gemini jaanch (ek saath, batch me)
    rows, cmap = [], {}
    def _prep(i):
        out = []
        _max_c = 5 if _on("judge_fast_fallback", "haan") else 20
        for k, it in enumerate((found[i][0] or [])[:_max_c]):
            if it.get("kind") not in ("video", "image") or not it.get("path"):
                continue
            im = _frame(it)
            if im is not None:
                out.append((f"{i}:{k}", i, it, im))
        return out
    with ThreadPoolExecutor(max_workers=2) as ex:
        for lst in ex.map(_prep, lines_todo):
            for cid, i, it, im in lst:
                cmap[cid] = (i, dict(it, _ar=round(im.width / max(1, im.height), 3)))
                rows.append((cid, _line_text(sents[i]), _s(eng[i] if i < len(eng) else "", 220), beat_texts(i), im))
    log(f"   🎯 Director: {len(rows)} mili clips/photos AI aankh (GitHub/Gemini) se jaanch raha hoon ({len(lines_todo)} lines)...")
    J = judge(rows, keys)
    # v6.3: ASLI CHEHRA CHECK – person beat wali line pe galat insaan ka frame reject
    if _on("chehra_check"):
        try:
            import face_check as _fc
            who_by_line = {}
            for i in lines_todo:
                ws = [b.get("who") for b in (STATE["beats"].get(i) or []) if b.get("type") == "person" and b.get("who")]
                if ws:
                    who_by_line[i] = ws[0]
            if who_by_line and _fc.ready():
                for cid, i_, et_, bts_, im_ in [(r[0], cmap[r[0]][0], r[2], r[3], r[4]) for r in rows]:
                    if i_ not in who_by_line:
                        continue
                    ok = _fc.check(im_, who_by_line[i_])
                    if ok is False:
                        old = J.get(cid) or (5.0, 0, "")
                        J[cid] = (min(2.0, float(old[0])), old[1], f"galat chehra (ye {who_by_line[i_]} nahi)")
                        STATE["face_rej"] += 1
                    elif ok is True and cid in J:
                        old = J[cid]
                        J[cid] = (min(10.0, float(old[0]) + 1.0), old[1], (old[2] + " • chehra mila").strip(" •"))
                if STATE["face_rej"]:
                    log(f"   🧑 Chehra check: {STATE['face_rej']} frame me galat insaan tha – hata diye")
        except Exception as _fce:
            log(f"   (chehra check skip: {str(_fce)[:80]})", show=False)
    # v8.9: photo par pehle se chhapa quote/text (Pinterest motivational poster) + galat desh -> 0/10 (zero-API, OpenCV)
    try:
        import v89_guard as _v89q
        _qrej = 0
        for _r in rows:
            _cid, _lt, _et = _r[0], _r[1], _r[2]
            _it_q = cmap[_cid][1]
            _mrej = _v89q.meta_reject(" ".join(str(_it_q.get(k_) or "") for k_ in ("title", "tags", "credit", "url", "_q")),
                                      f"{_lt} {_et}")
            if not _mrej and hasattr(_v89q, "subject_meta_reject"):
                _mrej = _v89q.subject_meta_reject(_it_q, f"{_lt} {_et}", STATE["beats"].get(cmap[_cid][0]), _st)
            _th = (False, 0, "")
            if _v89q.sw("quote_photo_reject") and not str(_it_q.get("src") or "").lower().startswith(SKIP_SRC):
                _th = _v89q.text_heavy(_r[4], _lt)
            if not _mrej and _it_q.get("kind") == "image" and _v89q.sw("min_res_480"):
                try:                                    # v8.9 Step B: chhoti (< 480px) photo HD video me dhundhli
                    from PIL import Image as _PILq
                    with _PILq.open(str(_it_q.get("path"))) as _pq:
                        if max(_pq.size) < 480:
                            _mrej = f"low-res {_pq.size[0]}x{_pq.size[1]}"
                except Exception:
                    pass
            _src_q = str(_it_q.get("src") or "").lower()
            if not _mrej and _on("low_quality_block"):
                _lr = _low_res(_it_q)                  # v9.2: dhundhli / chhoti footage kahin se bhi nahi
                if _lr:
                    _mrej = _lr
            if (not _mrej and cmap[_cid][0] in STATE.get("real_only", set())
                    and re.search(r"pixabay|pexels|openverse|library|stock|topic b-roll|coverr|mixkit|videvo", _src_q)):
                _mrej = "REAL hint: stock nahi (sirf asli)"      # v9.1: '|| REAL:' line pe Pixabay/stock kabhi nahi
            if _mrej or _th[0]:
                _old = J.get(_cid) or (5.0, 0, "")
                J[_cid] = (0.0, _old[1], ("v8.9 " + (_mrej or ("quote/text photo: " + _th[2])))[:90])
                _qrej += 1
        if _qrej:
            log(f"   🚫 v8.9: {_qrej} photo/clip hataye (chhapa quote-text / galat desh / India Gate spam)")
    except Exception as _v89qe:
        log(f"   (v8.9 text/country check skip: {str(_v89qe)[:80]})", show=False)
    # --- a2) Planner ne jahan "map" kaha (aur line sach me jagah ki baat kare) -> asli satellite map (Google Earth jaisa)
    map_items = {}
    # v6.41 FIX: Never spam random maps on every city mention! Max 1 map only when genuinely needed (strict_subject_sync=haan)
    _strict_sync = _on("strict_subject_sync", "haan")
    _eff_max_maps = min(max_maps, 1) if _strict_sync else (max(max_maps, (8 if long_mode else 3)) if EXPLAIN_OVER_REAL else max_maps)
    if max_maps <= 0:
        _eff_max_maps = 0                              # v9.1: map sirf script ke [map:] tag par (apne-aap nahi)
    if map_fn is not None and _eff_max_maps > 0:
        mj = []
        _last_mp = ""
        for i in lines_todo:
            if i in cards:
                continue
            _pl_auto = "" if _strict_sync else str(((_vb.PLAN.get(i) or {}).get("place") if _vb is not None else "") or "").strip()
            _has_geo = bool(GEO_RE.search(_line_text(sents[i])) or (EXPLAIN_OVER_REAL and _pl_auto))
            if not _has_geo:
                continue
            _picked_mp = None
            for j, b in enumerate(STATE["beats"].get(i) or []):
                if b.get("type") == "map" and b.get("place"):
                    _picked_mp = (i, j, str(b["place"]).strip()); break
            if _picked_mp is None and EXPLAIN_OVER_REAL and _pl_auto:
                _picked_mp = (i, 0, _pl_auto)
            if _picked_mp and _picked_mp[2].lower() != _last_mp:
                mj.append(_picked_mp)
                _last_mp = _picked_mp[2].lower()
            if len(mj) >= _eff_max_maps:
                break
        def _mk(x):
            i, j, place = x
            try:
                k = len(STATE["beats"][i]) or 1
                dur = (float(spans[i][1]) - float(spans[i][0])) if spans else 4.0
                dur = max(2.6, dur * min(1.0, 2.0 / k) + 0.3)          # map ko kam se kam 2 beat ka samay
                out = Path(work) / "shots" / f"dmap_{i:02d}_{j}.mp4"
                out.parent.mkdir(parents=True, exist_ok=True)
                p = map_fn(place, dur, out)
                return (i, j, p, place)
            except Exception as e:
                log(f"   (director map skip: {str(e)[:80]})", show=False)
                return (i, j, None, place)
        with ThreadPoolExecutor(max_workers=2) as ex:
            for i, j, p, place in ex.map(_mk, mj):
                if p and Path(str(p)).exists():
                    map_items[(i, j)] = {"kind": "video", "path": Path(str(p)), "credit": "Satellite imagery (map tiles)",
                                         "src": "map (director)", "ss": 0.0, "dir": True, "vscore": None,
                                         "vwhy": f"map: {place}", "beat": j}
                    log(f"   🛰 line {i + 1}: satellite map – {place}")
    # --- a3) v5.3: "explain" beats -> chalti hui animated diagram video (rule / process / comparison)
    exp_items = {}
    ecap = max(EXPLAIN_CAP["long" if long_mode else "short"], (12 if long_mode else 5)) if EXPLAIN_OVER_REAL else EXPLAIN_CAP["long" if long_mode else "short"]
    if explain_fn is not None and ecap > 0:
        ej = []
        _CTA_BAN_RE = re.compile(r"(सब्सक्राइब|subscribe|फॉलो|follow|अगली\s*वीडियो|लाइक\s*करें|कमेंट\s*करें|comment|channel)", re.I)
        _OBJ_COUNT_RE = re.compile(r"\b\d+\s*(फ्रिगेट|फ्रिगेट्स|जहाज|युद्धपोत|मिसाइल|विमान|टैंक|ships?|frigates?|warships?|planes?|tanks?|missiles?)\b", re.I)
        _TRUE_EXP_RE = re.compile(r"(कैसे|तुलना|बनाम|vs|फ़र्क|अंतर|प्रक्रिया|नियम|कानून|डेटा|प्रतिशत|%|टाइमलाइन|timeline|compare|process|how\s+it\s+works|step)", re.I)
        for i in lines_todo:
            if i in cards:
                continue
            _l_raw = _line_text(sents[i])
            if _CTA_BAN_RE.search(_l_raw) or i >= len(sents) - 1:
                continue   # v6.1: NEVER draw cartoon HTML5 Subscribe/Outro animations!
            if i in (STATE.get("multi_hints") or {}):
                continue   # v7.7: aapne hint me subject diye -> wahi subject dikhenge, explainer card NAHI
            if _OBJ_COUNT_RE.search(_l_raw) and not _TRUE_EXP_RE.search(_l_raw):
                continue   # v6.1: NEVER draw MS-Paint cartoon ships/objects in HTML5 Canvas!
            for j, b in enumerate(STATE["beats"].get(i) or []):
                if b.get("type") == "explain" and (i, j) not in map_items:
                    ej.append((i, j)); break
            if len(ej) >= ecap:
                break
        def _ex(x):
            i, j = x
            try:
                k = len(STATE["beats"][i]) or 1
                dur = (float(spans[i][1]) - float(spans[i][0])) if spans else 4.0
                dur = max(3.0, dur * min(1.0, 2.0 / k) + 0.3)
                out = Path(work) / "shots" / f"dexp_{i:02d}_{j}.mp4"
                out.parent.mkdir(parents=True, exist_ok=True)
                b = STATE["beats"][i][j]
                p = explain_fn(f"{b['show']} | line meaning: {(STATE.get('means') or {}).get(i, '')}", _line_text(sents[i]),
                               dur, out)
                return i, j, p
            except Exception as e:
                log(f"   (director explain skip: {str(e)[:80]})", show=False)
                return i, j, None
        with ThreadPoolExecutor(max_workers=2) as ex:
            for i, j, p in ex.map(_ex, ej):
                if p and Path(str(p)).exists():
                    exp_items[(i, j)] = {"kind": "video", "path": Path(str(p)), "credit": "", "src": "explainer (director)",
                                         "ss": 0.0, "dir": True, "vscore": None, "vwhy": "animated explain", "beat": j}
                    log(f"   ✨ line {i + 1}: animated explainer beat ready")
    # --- b) har beat ko sabse achha visual (pehle na laga, video ko thodi preference)
    try:
        import v89_guard as _V89
    except Exception:
        _V89 = None
    plan_out, need_ai = {}, []
    cand_by = {}
    for i in lines_todo:
        beats = STATE["beats"][i]
        k = len(beats)
        cands = []
        start_j = 0
        for cid, (ii, it) in cmap.items():
            if ii != i:
                continue
            if cid in J:
                s, b, why = J[cid]
                cands.append({"cid": cid, "it": it, "s": s, "b": b, "why": why, "judged": True})
            else:                                       # jaanch nahi ho payi (Gemini + CLIP dono band):
                cands.append({"cid": cid, "it": it, "s": _prior(it), "b": -1,   # purane picker pe bharosa,
                              "why": "jaanch nahi hui", "judged": False})       # AI se andha nahi badlenge
        line_real = bool(_vb and _vb.is_real_line(i))
        chosen = [None] * k
        used = set()
        skip_j = set()
        if i in cards:
            chosen[0] = cards[i]; start_j = 1
            if str(cards[i].get("src", "")).startswith("map") and k >= 3:
                skip_j.add(1)                        # map ki zoom animation ko 2 beat ka samay
        for (mi, mj_), mit in list(map_items.items()) + list(exp_items.items()):
            if mi == i:
                chosen[mj_] = mit
                if mj_ + 1 < k:
                    skip_j.add(mj_ + 1)
        for j in range(start_j, k):
            if chosen[j] is not None or j in skip_j:
                continue
            best, best_eff = None, -1e9
            for c in cands:
                if c["cid"] in used:
                    continue
                if guard and guard.is_duplicate(c["it"]):
                    continue
                if _BANNED_GEAR(c, i):
                    continue
                ar = float(c["it"].get("_ar") or 1.0)
                _is_rs = bool(c["it"].get("_real_subject") or c["it"].get("real_subject") or c["it"].get("entity") or c["it"].get("pool"))
                _need_rs = bool(beats[j].get("type") == "person" or beats[j].get("real") or line_real)
                _is_gen_stock = ("pixabay" in str(c["it"].get("src") or "").lower()) and not _is_rs
                _bl_val = c["it"].get("beat_lock")
                _bl_bonus = (2.6 if int(_bl_val) == j else -2.4) if _bl_val is not None else 0.0
                eff = c["s"] + (VIDEO_BONUS if c["it"].get("kind") == "video" else 0.0) + (0.8 if c["b"] == j else 0.0) + _bl_bonus \
                    + (1.2 if (REAL_SUBJ_FIRST and _is_rs and _need_rs) else (0.4 if (REAL_SUBJ_FIRST and _is_rs) else 0.0)) \
                    - (2.6 if (EXPLAIN_OVER_REAL and not GENERIC_STOCK_ON and _is_gen_stock) else 0.0) \
                    + (0.7 if vertical and ar < 0.8 else 0.0) - (0.4 if vertical and ar > 1.9 else 0.0) \
                    + (0.3 if str(c["it"].get("src", "")).startswith("library") else 0.0) \
                    - (2.5 if _RM is not None and _RM.recent(c["it"]) else 0.0) \
                    + (1.2 if (c["it"].get("kind") == "video" and c["s"] >= MIN_USE
                               and (beats[j].get("type") == "person" or beats[j].get("real"))) else 0.0)
                # v9.1: insaan / jagah / sanstha: asli VIDEO (Putin bolte hue, Parliament) photo se pehle
                if _V89 is not None:                    # v8.9: Kalam ki photo ISRO-rocket beat par nahi (beat ka apna subject)
                    eff += _V89.beat_affinity(c["it"], beats, j)
                if eff > best_eff:
                    best, best_eff = c, eff
            _clip_min = 5.3 if _on("strict_clip_filter", "haan") else 5.0
            _clip_ok = V637_FIX and best is not None and "clip andaza" in str(best.get("why")) and best["s"] >= _clip_min
            if user_ai.get(i) and _on("ai_hint_sirf_ai"):
                need_ai.append((i, j, None))             # v9.1: '|| AI:' line = stock nahi, seedha AI drishya
                continue
            if _V89 is not None and best is not None and _V89.sw("concept_ai_first") and best["s"] < 6.5 \
                    and _V89.is_concept_beat(beats[j], _line_text(sents[i])):
                # v8.9: UPI / Big Tech / Data center jaisa concept + asli footage kamzor -> sand-phone / Earth / India Gate
                # ki jagah seedha free AI chain (Cloudflare FLUX -> Pollinations -> HF -> local CPU)
                need_ai.append((i, j, None))
                continue
            if _V89 is not None and best is not None and _V89.beat_affinity(best["it"], beats, j) <= -3.0:
                need_ai.append((i, j, None))             # sirf doosre beat ka subject mila -> is beat ka nahi
                continue
            _stk = bool(re.search(r"pixabay|pexels|openverse|stock|b-roll|coverr|mixkit|videvo|library",
                                  str((best or {}).get("it", {}).get("src") or ""), re.I)) and _on("stock_sakht")
            if best is not None and (best["s"] >= PASS or (beats[j].get("real") and best["s"] >= 5.0 and not _stk)
                                     or (REAL_FIRST and best.get("judged") and best["s"] >= MIN_USE and not _stk
                                         and "clip andaza" not in str(best.get("why")))
                                     or (_clip_ok and not _stk)):
                # v9.1: Pixabay/stock SIRF tab jab line se pakka mel (7/10+); thoda-sa mel = AI drishya
                # v6.3: asli visual 6/10+ (AI aankh ne jaancha) -> wahi; AI photo sirf jab asli na mile
                used.add(best["cid"])
                it = dict(best["it"], dir=True, vscore=best["s"] if best.get("judged") else None, vwhy=best["why"], beat=j)
                chosen[j] = it
                if guard: guard.register(it)
            else:
                need_ai.append((i, j, best))
        plan_out[i] = chosen
        cand_by[i] = (cands, used)                 # v6.6: line ke candidates – final step me spare/alt ke liye
    # --- c) khaali beats -> beat ka apna AI prompt (har beat alag)
    def _gen(job):
        i, j, best = job
        b = STATE["beats"][i][j]
        if i >= len(sents) - 1 and re.search(r"(सब्सक्राइब|subscribe|फॉलो|follow|अगली\s*वीडियो|लाइक|कमेंट)",
                                             _line_text(sents[i]), re.I):
            return (i, j, None, "")                  # v7.4: subscribe line pe AI nahi (tasveer me ulta-pulta Hindi likha aata tha)
        if i in user_ai and user_ai.get(i):
            _parts = [x_.strip() for x_ in str(user_ai[i]).split(";") if x_.strip()][:2]   # v9.1: 'drishya 1 ; drishya 2'
            _pp = _parts[j % len(_parts)] if _parts else str(user_ai[i])
            prompt = f"{('wide establishing view', 'closer view', 'detail view', 'low angle view')[j % 4]}, {_pp}"
        else:
            prompt = b.get("ai") or b.get("show")
        if best is not None and not best.get("judged") and best["s"] >= 5.0:
            return (i, j, None, prompt)              # jaanch band – theek-thaak asli clip ko andhe me AI se nahi badlenge
        if b.get("real") and best is not None and best["s"] >= 4.0:
            return (i, j, None, prompt)              # asli event/insaan: nakli AI se behtar asli (thoda kamzor) clip
        if b.get("real") and _vb is not None and (_vb.PLAN.get(i) or {}).get("person") and not user_ai.get(i):
            return (i, j, None, prompt)              # asli insaan ki nakli AI photo kabhi nahi
        p = _ai_image(prompt, work, W, H, keys, topic, seed=i * 31 + j * 7 + 1)
        if p is None:                                # v8.0: ek baar seedhe-saade prompt se dobara
            p = _ai_image(f"{b.get('show') or prompt}, clear simple photo, subject large in frame", work, W, H, keys,
                          topic, seed=i * 31 + j * 7 + 4441)
        if p is None:
            STATE["ai_fail"] += 1
            if best is not None and best["s"] >= 5.0 and "off-topic" not in str(best.get("why")) and _on("stock_before_card"):
                log(f"   🎞 line {i+1} beat {j+1}: AI photo nahi bani -> card ki jagah theek asli footage ({best['s']}/10)", show=False)
                return (i, j, None, prompt)          # v9.0: neeche 'final' me ye stock lagega (likha hua card nahi)
            if _on("explain_card", "nahi"):                  # v8.0: AI bhi nahi -> matlab samjhane wala card (pichhli photo nahi)
                try:
                    from cine.editbrain import cards as _ebc
                    _cp = Path(work) / "ai_visuals" / f"explain_card_{i}_{j}.jpg"
                    _cp.parent.mkdir(parents=True, exist_ok=True)
                    _made_cp = _ebc.explain_card(b.get("show") or prompt, W, H, _cp, seed=i * 131 + j,
                                      headline=_line_text(sents[i]) if i < len(sents) else None)
                    if _made_cp and Path(_made_cp).exists():
                        log(f"   🃏 line {i+1} beat {j+1}: AI photo nahi bani -> samjhane wala card", show=True)
                        return (i, j, _made_cp, "EXPLAIN_CARD")
                    log(f"   ⚠️ line {i+1} beat {j+1}: explain card skipped -> blank orange screen nahi lagayenge", show=False)
                except Exception as _ece:
                    log(f"   (explain card fail: {str(_ece)[:80]})", show=True)
        return (i, j, p, prompt)
    gen_res = []
    if need_ai:
        # v5.3: AI kabhi samay ki wajah se chhoot-ta nahi (v5.2 me 7 min ki seema se chupchaap chhoot jaata tha).
        # Limit bachane ke liye max AI_CAP photo – pehle wo beat jinka stock sabse kamzor / bilkul nahi; har line ka
        # pehla beat pehle (line ki shuruaat khaali na lage).
        cap = AI_CAP["long" if long_mode else "short"]
        order = sorted(need_ai, key=lambda x: (x[1] > 0, (x[2]["s"] if x[2] is not None else -1), x[0], x[1]))
        todo_ai = order[:cap]
        if len(need_ai) > cap:
            log(f"   🎨 Director: {len(need_ai)} khaali beat – AI limit bachane ke liye sirf {cap} sabse zaroori pe AI photo")
        log(f"   🎨 Director: {len(todo_ai)} beat ke liye sahi footage nahi mili – unke apne prompt se AI photo...")
        with ThreadPoolExecutor(max_workers=2) as ex:
            gen_res = list(ex.map(_gen, todo_ai))
    best_by = {(i, j): best for i, j, best in need_ai}
    # --- d) AI photo bhi Gemini jaanchega; kamzor -> ek baar naye prompt se
    ai_rows, ai_map = [], {}
    for i, j, p, prompt in gen_res:
        if p is None:
            continue
        if prompt == "EXPLAIN_CARD":                 # v8.0: card ko AI judge nahi karta (wo photo nahi, samjhaane wala card)
            ai_map[f"card:{i}:{j}"] = (i, j, p, prompt)
            continue
        im = _frame({"kind": "image", "path": p})
        if im is None:
            continue
        cid = f"ai:{i}:{j}"
        ai_map[cid] = (i, j, p, prompt)
        ai_rows.append((cid, _line_text(sents[i]), _s(eng[i] if i < len(eng) else "", 220),
                        [STATE["beats"][i][j]["show"]], im))
    AJ = judge(ai_rows, keys) if ai_rows else {}
    redo = [(cid, v) for cid, v in ai_map.items() if (AJ.get(cid) or (0,))[0] < AI_OK and not cid.startswith("card:")]
    if redo and time.time() - t0 < time_budget_s:
        def _regen(x):
            cid, (i, j, p, prompt) = x
            b = STATE["beats"][i][j]
            why = (AJ.get(cid) or (0, 0, ""))[2]
            p2_prompt = f"{b['show']}. {b.get('ai', '')}. Make the main subject large, clear and obvious in frame"
            p2 = _ai_image(p2_prompt, work, W, H, keys, topic, seed=i * 31 + j * 7 + 977)
            return cid, p2, p2_prompt, why
        with ThreadPoolExecutor(max_workers=2) as ex:
            rg = list(ex.map(_regen, redo))
        r2_rows = []
        for cid, p2, pr2, _w in rg:
            if not p2:
                continue
            im = _frame({"kind": "image", "path": p2})
            if im is None:
                continue
            i, j, _, _ = ai_map[cid]
            r2_rows.append((cid + ":2", _line_text(sents[i]), _s(eng[i] if i < len(eng) else "", 220),
                            [STATE["beats"][i][j]["show"]], im))
            ai_map[cid + ":2"] = (i, j, p2, pr2)
        AJ.update(judge(r2_rows, keys) if r2_rows else {})
    # har beat ka sabse achha AI version
    best_ai = {}
    for cid, (i, j, p, pr) in ai_map.items():
        s = (AJ.get(cid) or (None,))[0]
        s = 5.0 if s is None else s                     # jaanch na ho payi -> neutral (score me nahi gina jaata)
        if (i, j) not in best_ai or s > best_ai[(i, j)][0]:
            best_ai[(i, j)] = (s, p, (AJ.get(cid) or (0, 0, ""))[2], cid in AJ)
    # --- e) final: har beat bharo
    for i in lines_todo:
        chosen = plan_out[i]
        cands, used = cand_by.get(i, ([], set()))
        for j in range(len(chosen)):
            if chosen[j] is not None:
                continue
            ai = best_ai.get((i, j))
            st = best_by.get((i, j))
            _ai_clip_only = bool(ai) and V637_FIX and "clip andaza" in str(ai[2] or "")
            ai_ok = bool(ai) and (not ai[3] or ai[0] >= (4.5 if _ai_clip_only else AI_OK))  # v6.3.7: CLIP cap 5.5 pe AI reject nahi
            real_ok = st is not None and st["s"] >= MIN_USE and "clip andaza" not in str(st.get("why"))
            _st_clip_min = 5.3 if _on("strict_clip_filter", "haan") else 5.0
            _st_clip_ok = V637_FIX and st is not None and "clip andaza" in str(st.get("why")) and st["s"] >= _st_clip_min
            if ai_ok and (st is None or ai[0] >= st["s"] - 0.5) and not (REAL_FIRST and real_ok):
                it = {"kind": "image", "path": Path(ai[1]), "credit": "", "src": "cloud flux (director)",
                      "fullbleed": True, "score": 0.36, "dir": True, "vscore": ai[0] if (AJ and ai[3]) else None,
                      "vwhy": ai[2], "beat": j}
                chosen[j] = it
                if guard: guard.register(it)
            elif st is not None and (st["s"] >= MIN_USE or _st_clip_ok) and not (guard and guard.is_duplicate(st["it"])):
                it = dict(st["it"], dir=True, vscore=st["s"] if st.get("judged") else None, vwhy=st["why"], beat=j)
                chosen[j] = it
                if guard: guard.register(it)
            elif (ai is None and st is not None and st["s"] >= 5.0 and "off-topic" not in str(st.get("why"))
                  and _on("stock_before_card") and not (guard and guard.is_duplicate(st["it"]))):
                # v9.0: AI bani hi nahi (quota khatam) -> khaali/likha card ki jagah theek-thaak asli footage
                it = dict(st["it"], dir=True, vscore=st["s"] if st.get("judged") else None,
                          vwhy=str(st["why"]) + " (AI nahi bani – asli)", beat=j)
                chosen[j] = it
                if guard: guard.register(it)
            elif ai and ai[0] >= 4.0:
                # v7.4 user: subject ki asli footage nahi mili -> beat HATANE ki jagah uski AI photo (thodi kamzor bhi)
                it = {"kind": "image", "path": Path(ai[1]), "credit": "", "src": "cloud flux (director)",
                      "fullbleed": True, "score": 0.33, "dir": True, "vscore": ai[0] if (AJ and ai[3]) else None,
                      "vwhy": str(ai[2] or "") + " (asli nahi mila – AI)", "beat": j}
                chosen[j] = it
                if guard: guard.register(it)
            # v5.3: 6 se kam wala stock nahi lagta – beat hat jaata hai (Terms of Service jaisi photo kabhi nahi)
        # v5.1: abhi bhi khaali beat -> HATA do (pichhla sahi shot thoda lamba chalega). Pehle yahan wahi clip
        # dobara lagti thi -> video me ek hi cheez 2-3 baar dikhti thi.
        # v5.4 ZERO BEAT DROP: if a beat is empty, try an alternate timestamp segment (+3.0s) of an already-approved video on this line
        _valid_vids = [c for c in chosen if c is not None and c.get("kind") == "video" and c.get("path")]
        # v6.6: pehle khaali beat pe USI video ka doosra hissa lagta tha (same clip 2-3 baar dikhti thi).
        # Ab pehle is line ke baaki ACHHE (6/10+) na-lage candidates, alt-cut sirf lambi (10s+) clip ka, 3s+ door.
        for _bi in range(len(chosen)):
            if chosen[_bi] is not None:
                continue
            _alt = sorted([c for c in cands if c["cid"] not in used and c["s"] >= MIN_USE and c.get("judged")
                           and not (guard and guard.is_duplicate(c["it"])) and not _BANNED_GEAR(c, i)],
                          key=lambda c: -c["s"])
            if _alt:
                used.add(_alt[0]["cid"])
                chosen[_bi] = dict(_alt[0]["it"], dir=True, vscore=_alt[0]["s"], vwhy=_alt[0]["why"], beat=_bi)
                if guard: guard.register(chosen[_bi])
        _AC_OK = _on("alt_cut")
        for _bi in range(len(chosen)):
            if chosen[_bi] is None and _valid_vids and _AC_OK:
                _base_v = _valid_vids[_bi % len(_valid_vids)]
                try:
                    from common import duration as _vdur
                    _cdur = float(_vdur(_base_v["path"]) or 6.0)
                except Exception:
                    _cdur = 6.0
                _max_ss = max(0.0, _cdur - 2.3)
                if _cdur < 10.0:
                    continue                             # chhoti clip ka doosra hissa = wahi scene dobara
                _taken = [float(c.get("ss") or 0.0) for c in chosen if c is not None and str(c.get("path")) == str(_base_v.get("path"))]
                _alt_ss = None
                for _cand_ss in [x * 0.5 for x in range(0, int(_max_ss * 2) + 1)]:
                    if all(abs(_cand_ss - t_) >= 3.5 for t_ in _taken):
                        _alt_ss = _cand_ss; break
                if _alt_ss is None:
                    continue
                chosen[_bi] = dict(_base_v, ss=round(_alt_ss, 2), beat=_bi, vwhy=str(_base_v.get("vwhy") or "") + " (alt-cut)")
        fin = [c for c in chosen if c is not None]
        try:                                       # v6.6: plan_guard ke liye – is line ke achhe, na-lage visuals
            STATE["pool"][i] = [dict(c["it"], dir=True, vscore=c["s"], vwhy=c["why"] + " (spare)")
                                for c in sorted(cands, key=lambda c: -c["s"])
                                if c["cid"] not in used and c.get("judged") and c["s"] >= MIN_USE
                                and not _BANNED_GEAR(c, i)][:4]
        except Exception:
            pass
        _l_fb = _line_text(sents[i])
        _is_cta_fb = (i >= len(sents) - 1) or bool(re.search(r"(सब्सक्राइब|subscribe|फॉलो|follow|अगली\s*वीडियो|लाइक|कमेंट)", _l_fb, re.I))
        if not fin and not _is_cta_fb and explain_fn is not None and len(exp_items) < ecap + 1:
            try:                                       # poori line khaali -> animated explainer (galat photo se behtar)
                dur = (float(spans[i][1]) - float(spans[i][0]) + 0.3) if spans else 4.0
                out = Path(work) / "shots" / f"dexp_{i:02d}_all.mp4"
                p = explain_fn(" ; ".join(b["show"] for b in STATE["beats"][i]), _line_text(sents[i]), dur, out)
                if p and Path(str(p)).exists():
                    fin = [{"kind": "video", "path": Path(str(p)), "credit": "", "src": "explainer (director)",
                            "ss": 0.0, "dir": True, "vscore": None, "vwhy": "line khaali – explainer", "beat": 0}]
                    exp_items[(i, 0)] = fin[0]
            except Exception:
                pass
        if fin:
            if EXPLAIN_OVER_REAL and not _is_cta_fb:
                try:
                    _src0 = str(fin[0].get("src") or "").lower()
                    if not any(k in _src0 for k in ("map", "explainer", "news", "tweet")):
                        _ltxt = _line_text(sents[i])
                        _mnum = re.search(r"(?:₹\s*)?\d[\d,\.]*\s*(?:%|करोड़|लाख|हजार|साल|सालों|km|किमी|किलोमीटर|एकड़|million|billion|crore|lakh|cr)?", _ltxt, re.I)
                        _pl_lbl = ""
                        if _vb is not None:
                            _pi = _vb.PLAN.get(i) or {}
                            _pl_lbl = str(_pi.get("place") or _pi.get("person") or _pi.get("org") or "").strip()
                        if _mnum and len(_mnum.group(0).strip()) >= 2:
                            fin[0] = dict(fin[0], exp_badge={"num": _mnum.group(0).strip()[:18], "label": _pl_lbl[:24]})
                        elif _pl_lbl and len(_pl_lbl) >= 3:
                            fin[0] = dict(fin[0], exp_badge={"num": "", "label": _pl_lbl[:26]})
                except Exception as _ebe:
                    log(f"   ⚠️ exp_badge attach skip (line {i+1}): {str(_ebe)[:70]}", show=True)
            found[i] = (fin, found[i][1])
        else:
            found[i] = ([], found[i][1])           # kamzor/galat visual nahi; purana system pichhla shot chalayega
    # --- e2) v8.2 SUDHAR: score target se kam -> sirf KAMZOR shots badlo (poori video phenk kar 1 ghanta
    # dobara banane ki jagah). Kram: kamzor shot ki AI photo (judge ne zyada number diya to lagao) -> phir bhi
    # 7/10 se kam aur line me doosra achha shot hai -> galat shot hatao (pichhla achha shot lamba) -> warna
    # samjhane wala card (galat visual se behtar).
    try:
        _tgt = float(str(_st.get("min_visual_score", "85")).split()[0]) / 10.0
    except Exception:
        _tgt = 8.5
    if _on("fix_weak_shots") and STATE.get("judge") not in ("clip", "none", ""):
        try:
            def _cur():
                vv = [float(c["vscore"]) for i_ in lines_todo for c in (found[i_][0] or [])
                      if c.get("dir") and c.get("vscore") is not None]
                return (sum(vv) / len(vv)) if vv else None
            _t_before = _cur()
            if _t_before is not None and _t_before < _tgt:
                _weak = [(i_, k_, c) for i_ in lines_todo for k_, c in enumerate(found[i_][0] or [])
                         if c.get("dir") and c.get("vscore") is not None and float(c["vscore"]) < 7.5]
                _weak.sort(key=lambda x: float(x[2]["vscore"]))
                try:
                    _wmax = int(str(_st.get("fix_weak_max", "14")).split()[0])
                except Exception:
                    _wmax = 14
                _weak = _weak[:_wmax]
                log(f"   🔧 Sudhar: visual score {_t_before * 10:.0f} (< {_tgt * 10:.0f}) — {len(_weak)} kamzor shot "
                    f"badal raha hoon (poori video phenkne ki jagah)", show=True)
                _jobs = []
                for i_, k_, c in _weak:
                    j_ = int(c.get("beat") or 0)
                    if i_ in STATE["beats"] and j_ < len(STATE["beats"][i_]) and not str(c.get("src", "")).startswith("cloud flux"):
                        _jobs.append((i_, j_, None))
                _gres = []
                if _jobs:
                    with ThreadPoolExecutor(max_workers=2) as ex:
                        _gres = list(ex.map(_gen, _jobs))
                _rows, _rmap = [], {}
                for i_, j_, p_, pr_ in _gres:
                    if p_ is None or pr_ == "EXPLAIN_CARD":
                        continue
                    im = _frame({"kind": "image", "path": p_})
                    if im is None:
                        continue
                    cid = f"fix:{i_}:{j_}"
                    _rmap[cid] = (i_, j_, p_)
                    _rows.append((cid, _line_text(sents[i_]), _s(eng[i_] if i_ < len(eng) else "", 220),
                                  [STATE["beats"][i_][j_]["show"]], im))
                _FJ = judge(_rows, keys) if _rows else {}
                _n_ai = _n_drop = _n_card = 0
                for i_, k_, c in _weak:
                    lst = found[i_][0] or []
                    if c not in lst:
                        continue
                    j_ = int(c.get("beat") or 0)
                    cid = f"fix:{i_}:{j_}"
                    old = float(c["vscore"])
                    ns = (_FJ.get(cid) or (None,))[0]
                    if ns is not None and float(ns) >= max(old + 0.5, 7.5):
                        lst[lst.index(c)] = {"kind": "image", "path": Path(_rmap[cid][2]), "credit": "",
                                             "src": "cloud flux (director)", "fullbleed": True, "score": 0.36,
                                             "dir": True, "vscore": float(ns),
                                             "vwhy": f"sudhar: AI {old:.1f}->{float(ns):.1f}", "beat": j_}
                        _n_ai += 1
                        continue
                    if old >= 7.0:
                        continue
                    others = [x for x in lst if x is not c and (x.get("vscore") is None or float(x.get("vscore") or 0) >= 7.5)]
                    if others:
                        lst.remove(c)                      # galat/kamzor shot hatao — pichhla achha shot lamba chalega
                        _n_drop += 1
                    elif _on("explain_card", "nahi"):
                        try:
                            from cine.editbrain import cards as _ebc
                            _cp = Path(work) / "ai_visuals" / f"fix_card_{i_}_{j_}.jpg"
                            _cp.parent.mkdir(parents=True, exist_ok=True)
                            _ebc.explain_card(STATE["beats"][i_][j_]["show"] if i_ in STATE["beats"] and j_ < len(STATE["beats"][i_]) else _line_text(sents[i_]),
                                              W, H, _cp, seed=i_ * 131 + j_ + 7, headline=_line_text(sents[i_]))
                            lst[lst.index(c)] = {"kind": "image", "path": _cp, "credit": "", "src": "explain card",
                                                 "fullbleed": True, "score": 0.3, "dir": True, "vscore": None,
                                                 "vwhy": f"sudhar: kamzor shot ({old:.1f}) ki jagah samjhane wala card", "beat": j_}
                            _n_card += 1
                        except Exception as _fce:
                            log(f"   (sudhar card skip: {str(_fce)[:60]})", show=True)
                    found[i_] = (lst, found[i_][1])
                _t_after = _cur()
                STATE["fix"] = {"before": round(_t_before * 10), "after": round(_t_after * 10) if _t_after else None,
                                "ai": _n_ai, "drop": _n_drop, "card": _n_card}
                log(f"   🔧 Sudhar ka nateeja: {_t_before * 10:.0f} -> {(_t_after or 0) * 10:.0f} "
                    f"({_n_ai} AI photo behtar, {_n_drop} galat shot hataye, {_n_card} samjhane wale card)", show=True)
        except Exception as _fxe:
            log(f"   ⚠️ Sudhar step skip: {str(_fxe)[:120]}", show=True)
    # --- f) asli score
    sc = []
    per_line = {}
    for i in lines_todo:
        vs = [float(c.get("vscore")) for c in (found[i][0] or []) if c.get("dir") and c.get("vscore") is not None]
        if vs:
            per_line[i + 1] = round(sum(vs) / len(vs) * 10)
            sc += vs
    total = None if STATE.get('judge') in ('clip', 'none', '') else (round(sum(sc) / len(sc) * 10) if sc else None)
    weak = [l_ for l_, v in per_line.items() if v < 70]
    n_ai = sum(1 for i in lines_todo for c in found[i][0] or [] if str(c.get("src", "")).startswith("cloud flux"))
    n_vid = sum(1 for i in lines_todo for c in found[i][0] or [] if c.get("dir") and c.get("kind") == "video")
    try:                                               # v5.3: 8/10+ asli clips library me (agli videos ke liye)
        import clip_library as _lib2
        n_saved = 0
        for i in lines_todo:
            for c in found[i][0] or []:
                if c.get("dir") and (c.get("vscore") or 0) >= 8 and "judged_by_clip" not in str(c.get("vwhy")):
                    bs = STATE["beats"].get(i) or []
                    b = bs[c.get("beat") or 0] if bs and (c.get("beat") or 0) < len(bs) else {}
                    if _lib2.add(c, [b.get("show", "")] + list(b.get("q") or []), c.get("vscore"), STATE.get("topic", "")):
                        n_saved += 1
        _lib2.save()
        if n_saved:
            log(f"   📚 Library: {n_saved} nayi pass hui clips yaad rakhi (kul {_lib2.size()})")
    except Exception as _lse:
        log(f"   (library save skip: {str(_lse)[:80]})", show=False)
    try:
        import cloud_visuals as _cvr
        ai_why = _cvr.last_error_summary()
    except Exception:
        ai_why = ""
    STATE["report"] = {"score": total, "judge": STATE["judge"], "fix": STATE.get("fix"), "planner": STATE.get("planner"), "ai_fail": STATE["ai_fail"],
                       "ai_why": ai_why if STATE["ai_fail"] else "",
                       "beats": len(sc), "lines": per_line, "weak_lines": weak,
                       "ai_shots": n_ai, "video_shots": n_vid, "special_lines": n - len(lines_todo),
                       "seconds": round(time.time() - t0),
                       "beat_search": STATE.get("beat_search") or {}, "face_rej": STATE.get("face_rej", 0)}
    if STATE["ai_fail"]:
        try:
            import cloud_visuals as _cvl
            _w = _cvl.last_error_summary()
        except Exception:
            _w = ""
        log(f"   ⚠️ Director: {STATE['ai_fail']} AI photo nahi bani ({_w or 'wajah upar log me'}) – un beats pe agla shot lamba chala")
    log(f"   🎯 Director score: {total if total is not None else '?'}/100 ({STATE['judge']} ne {len(sc)} shot dekhe) – "
        f"{n_vid} asli video, {n_ai} AI photo, kamzor lines: {weak or 'koi nahi'} [{round(time.time() - t0)}s]")
    return STATE["report"]


def report_md(sents=None, found=None):
    """v5.2 VISUAL SCRIPT: har line – tool ne kya samjha, har beat me kya dikhana tha, kya laga, kitne number, kyun.
    Ye file Gemini / kisi editor ko seedhe de sakte ho."""
    r = STATE.get("report") or {}
    out = [f"# Visual Script – {r.get('score', '?')}/100", "",
           f"Topic: {STATE.get('topic') or '-'} | Plan: {STATE.get('planner')} | Jaanch: {r.get('judge', '-')}",
           f"Asli khoj (v6.3): {(r.get('beat_search') or {}).get('dl', 0)} beat-clips judge ke saamne | "
           f"AI photo: {r.get('ai_shots', 0)} | asli video: {r.get('video_shots', 0)} | galat chehra hataye: {r.get('face_rej', 0)}", ""]
    n = len(sents) if sents else (max(STATE["beats"]) + 1 if STATE["beats"] else 0)
    for i in range(n):
        bs = STATE["beats"].get(i) or []
        line = _line_text(sents[i]) if sents else ""
        out.append(f"## Line {i + 1}" + (f" – {(r.get('lines') or {}).get(i + 1)}/100" if (r.get('lines') or {}).get(i + 1) else ""))
        if line:
            out.append(f"> {line}")
        if (STATE.get("means") or {}).get(i):
            out.append(f"- **Matlab:** {STATE['means'][i]}")
        its = list((found[i][0] if found and i < len(found) else []) or [])
        by_beat = {x.get("beat"): x for x in its if x.get("beat") is not None}
        for j, b in enumerate(bs):
            got = by_beat.get(j)
            tag = b.get("type", "footage") + (f": {b.get('place') or b.get('who')}" if (b.get("place") or b.get("who")) else "")
            line_b = f"- Beat {j + 1}" + (f" (\"{b['phrase']}\" se)" if b.get("phrase") else "") + f" [{tag}] – dikhana: {b['show']}"
            if got:
                sc = got.get("vscore")
                line_b += f"  \n  → laga: {str(got.get('src', ''))[:40]}" + (f" – {sc:.0f}/10" if sc is not None else "") + \
                          (f" ({got.get('vwhy')})" if got.get("vwhy") else "")
            elif str((by_beat.get(j - 1) or {}).get("src", "")).startswith("map"):
                line_b += "  \n  → map ki zoom animation ko yahan tak ka samay diya"
            else:
                line_b += "  \n  → ye beat hata diya (sahi visual nahi mila, pichhla shot lamba chala)"
            out.append(line_b)
        if not bs and its:
            out.append("- (special: " + ", ".join(sorted({str(x.get('src', ''))[:30] for x in its})) + ")")
        out.append("")
    return "\n".join(out)
