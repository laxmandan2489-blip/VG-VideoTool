"""v3.13 VISUAL PICKER – POORI LINE padh ke visual (sirf naam padh ke nahi).

User ki maang (15 Nov 2026):
  * "Yash ka Ravan wala look" line pe Yash ki koi bhi event photo NAHI – poori line ka matlab (Yash + Ravana look)
    search me jaaye.
  * Lambi line ko 2 hisson me todo, har hisse ka apna visual.
  * Har line ke liye 10-12 visual (video + photo) jama karo, sabko SCORE karo (AI aankh / CLIP), sabse achha lagao.
  * VIDEO ko hamesha pehle mauka – photo sirf tab jab koi video sahi na lage.
  * YouTube search quota khatam ho to Brave video search / yt-dlp search (quota nahi lagta).

Flow (make_video.job ke andar, sources.find_visuals ke BAAD):
  1. split_parts()   – line -> 1 ya 2 hisse
  2. line_queries()  – har hisse ke chhote, poore-matlab wale search shabd (+ mukhya naam + film ka naam)
  3. gather()        – Brave video, yt-dlp YouTube search, Pixabay/Pexels video, Brave photo + pehle se mile items
  4. score()         – thumbnail ka CLIP score (line + hissa + subject), video ko +bonus
  5. pick()          – har hisse ke liye sabse achha; video pehle; download + 3-frame jaanch (sources.verify)
Har candidate ka score + wajah TRACE me (asset tracing – Bug D).
"""
import math, re, random, threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from common import log, CACHE

ON = {"on": True, "n": 12, "video_bonus": 0.03, "min": 0.180, "any_channel": False, "split_words": 13,
      "stock_min": 0.25, "real_subject_first": True, "generic_stock": False}
# v3.15 TOPIC LOCK (user 15 Nov: "Yash ki baat ho to Yash ke around hi visual – billi, baadal, anjaan log, stick
# figures NAHI"). Insaan / film wali video me stock footage tabhi jab wo line se pakka mile aur 'kachra' na ho.
TOPIC = {"lock": False, "main": "", "film": ""}
SOCIAL = {"on": True, "kinds": ("x", "pin"), "per": 1, "queries": 1}   # v3.67: style: social_clips = haan/nahi
JUNK = {"animal": ("a cat, dog or other animal", ("cat", "dog", "animal", "bird", "lion", "tiger")),
        "sky": ("clouds and sky", ("cloud", "sky", "weather")),
        "nature": ("a nature landscape with trees, mountains or sunset", ("nature", "forest", "tree", "sunset", "mountain", "landscape")),
        "abstract": ("abstract colorful light particles or bokeh", ("abstract", "particle", "bokeh")),
        "icons": ("simple cartoon icons, stick figures or pictograms", ("icon", "cartoon", "animation", "infographic")),
        "cartoon_3d": ("a 3D rendered cartoon character, smiling animated mascot, or Pixar-style avatar holding a sign",
                       ("cartoon", "mascot", "pixar", "animated character", "avatar", "comic")),
        "religious_art": ("a Hindu deity painting, god statue, religious devotional poster, or mythological artwork",
                          ("temple", "mandir", "god", "deity", "religion", "religious", "puja", "worship", "mythology",
                           "ramayan", "mahabharat", "festival", "diwali", "holi", "shiva temple", "devotee")),
        "talking_head": ("a man or youtuber sitting indoors in a room talking directly into a webcam or collar mic",
                         ("youtuber", "influencer", "podcast", "interview", "speech", "addressed", "said", "creator", "vlog")),
        "silhouette": ("plain white silhouettes of people", ("silhouette", "shadow")),
        "train": ("a moving train or film strip", ("train", "strip", "railway")),
        # v3.17 (NVIDIA video: Rubin spec sheet, GTC poster, kata hua 'EO ON COMPAN' slide): text bhari slide
        "slide": ("a presentation slide, poster or spec sheet full of small text",
                  ("slide", "chart", "document", "spec", "presentation", "report", "headline", "screenshot", "graph",
                   "poster", "letter", "newspaper"))}
PERSON_LABEL = "a photo of an unknown man or woman"
PERSON_WORDS = (r"(लोग|लोगों|यूज़र|यूजर|users?|people|crowd|भीड़|कर्मचारी|employees?|workers?|किसान|farmers?|छात्र|students?|"
                r"बच्चे|children|सीईओ|ceo|cfo|founder|संस्थापक|नेता|मंत्री|minister|actor|अभिनेता|वैज्ञानिक|scientist|"
                r"डॉक्टर|doctor|पुलिस|police|भक्त|devotees?|परिवार|family)")
STOCK_SRC = ("pixabay", "pexels", "archive", "nasa", "wikimedia", "smithsonian", "openverse", "searx", "brave photo",
             "brave", "pehle mila")
TRACE = {}                 # line -> {...}
CTX = threading.local()    # v3.17: is line ka sandarbh (thread-safe): neg labels, insaan hai ya nahi, naam
SCRIPT = {"all": ""}       # v3.17: poori script (brand ka matlab samajhne ke liye)
STYLE_WORDS = re.compile(r"\b(footage|illustration|animation|animated|visualization|archive|archival|image|photo|video|"
                         r"close\s*up|closeup|aerial|drone|cinematic|stock|hd|4k|research|shot|scene)\b", re.I)
CTA_HINT = re.compile(r"^\s*(follow|subscribe|cta|follow karo|like|share|end)\s*[.!]?\s*$", re.I)


SUBJECT_SPLIT = re.compile(r"\s*[+;|,]\s*")   # v7.5: sirf ; + | , – "bread and butter" ek hi subject


def split_subjects(hint):
    """v7.0: hint -> alag subjects (kram wahi). 'Modi + Parliament ; Constitution' / 'Modi, Parliament and
    Constitution' -> ['Modi', 'Parliament', 'Constitution']. Ek hi subject ho to [hint]."""
    h = re.sub(r"^\s*AI\s*:\s*", "", str(hint or ""), flags=re.I).strip()
    if not h:
        return []
    parts = [p.strip(" .:-") for p in SUBJECT_SPLIT.split(h)]
    parts = [p for p in parts if len(p) > 2]
    out = []
    for p in parts:
        if p.lower() not in [o.lower() for o in out]:
            out.append(p)
    return out or [h]


def hint_ladder(hint):
    """v3.18: aapka hint bahut khaas ho ("Sistan sand boa Eryx sistanensis snake crawling sand") to stock site pe
    kuch nahi milta. Isliye seedhi: (1) poora hint, (2) 'footage/illustration/close up' jaise shabd hata ke,
    (3) pehle 4 shabd, (4) aakhri 3 shabd. CLIP jaanch hamesha POORE hint se hoti hai – random nahi aata."""
    h = re.sub(r"\s+", " ", hint or "").strip()
    if not h: return []
    core = re.sub(r"\s+", " ", STYLE_WORDS.sub(" ", h)).strip()
    ws = core.split()
    try:                                             # v9.2: peeche se chhota karti seedhi (aakhri-3-shabd wala kachra nahi)
        import director as _dl
        lad = []
        for part in [x.strip() for x in re.split(r"\s*/\s*|\s*;\s*", core) if x.strip()]:
            lad += _dl._ladder(part)
        out = [h, core] + lad
    except Exception:
        out = [h, core, " ".join(ws[:4])]
    return [q for q in dict.fromkeys(out) if q and len(q) > 2]


MOVIE_WORDS = re.compile(r"\b(official\s+trailer|trailer|teaser|movie\s+(scene|clip)|full\s+movie|film\s+scene|"
                         r"hindi\s+dubbed|gameplay|walkthrough|music\s+video|lyric(al)?\s+video|movie|movies|bollywood|hollywood|"
                         r"web\s*series|episode|full\s+hd\s+movie|scene\s+from|song|songs|gaana|lyrics?|remix|jukebox|"
                         r"official\s+audio|video\s+song)\b", re.I)
# v3.85 FIX: Block YouTube interview-Q&A / exam / PPT / coaching / reaction videos (caused banking interview slides & random YouTubers!)
GARBAGE_YT_WORDS = re.compile(r"\b(interview\s+questions?|mock\s+interview|job\s+interview|hr\s+interview|"
                              r"banking\s+exam|ibps|ssc\s+cgl|upsc\s+prep|neet\s+prep|jee\s+prep|coaching|"
                              r"questions?\s+and\s+answers?|q\s*&\s*a|mcq|syllabus|lecture\s+\d|full\s+course|"
                              r"tutorial\s+for\s+beginners|link\s+in\s+description|reaction\s+video|"
                              r"how\s+to\s+crack|tips\s+and\s+tricks|pdf\s+notes|ppt\s+presentation|"
                              r"growing\s+professional|what\s+is\s+the\s+capital|gk\s+question|"
                              r"general\s+knowledge|quiz\s+time|trivia\s+quiz|guess\s+the)\b", re.I)
# v4.23 SMART CONTEXT-AWARE YT FILTER: keeps ALL real news/science/event footage ON,
# blocks off-topic skits/lofi/DIY crafts, and blocks gaming clips ONLY when script is NOT about gaming!
OFFTOPIC_YT_WORDS = re.compile(
    r"\b(dhar\s+mann|instantly\s+regrets|poor\s+shames|lukrembo|lo-?fi\s+(beats|music|hip\s*hop)|"
    r"how[-\s]+to\s+(make\s+cardboard|revive\s+a\s+sharpie)|mini\s+working\s+atm|coin\s+bank\s+makin|"
    r"for\s+sale\s+at|lockup\s+torture|prank\s+on|type\s+beat|no\s+copyright\s+music)\b", re.I
)
GAMING_YT_WORDS = re.compile(
    r"\b(gta\s*[456v]|gta\s*vi|grand\s+theft\s+auto|minecraft|fortnite|roblox|pubg|bgmi|free\s*fire|"
    r"valorant|call\s+of\s+duty|gameplay|walkthrough|let'?s\s+play|speedrun|mod\s+showcase|gaming\s+setup)\b", re.I
)
GAMING_TOPIC_RE = re.compile(
    r"\b(game|gaming|gamer|gta|minecraft|fortnite|roblox|pubg|bgmi|free\s*fire|valorant|esports|"
    r"playstation|ps5|xbox|nintendo|steam|video\s*game|console)\b", re.I
)
MONUMENT_MISMATCH_RE = re.compile(r"\b(fort-top|fortress|mandir|temple|palace|qila|mosque|cathedral|monument|ashutosh-kaushik-history)\b", re.I)
HISTORY_TOPIC_RE = re.compile(r"\b(fort|temple|mandir|palace|qila|history|historical|ancient|mughal|king|empire|monument|heritage|architecture|religion)\b", re.I)
HINT = {}                  # v3.18: line -> script me aapka '/' ya '||' hint (sabse pakka nirdesh)
EXTRA_Q = {}               # v3.16: line -> Gemini / AI-plan ke aam search shabd (chaudi khoj ke liye)
USE = {}                   # v3.15: file/url -> kitni LINES pe laga (ek hi stock clip 8 baar nahi – max 2 line)
_LOCK = threading.Lock()
KEEP_SRC = ("aapka link", "aapki footage", "chehra", "map", "news card", "film trailer", "my_clips")

SPLIT_AT = re.compile(r"\s*(?:,|;|—|–| - | and then | but | because | which | while | so that | then )\s*", re.I)


# ------------------------------------------------------------------ 1) line -> hisse
def split_parts(eng, k=1, max_words=None):
    """Lambi line (13+ shabd) ya 2+ shot wali line -> 2 hisse (beech ke paas comma/conjunction pe).
    Return [part1] ya [part1, part2]."""
    eng = (eng or "").strip()
    words = eng.split()
    mw = max_words or ON["split_words"]
    if len(words) < 8 or (len(words) < mw and k < 2):
        return [eng] if eng else []
    mid = len(eng) / 2
    cuts = [m for m in SPLIT_AT.finditer(eng) if 0.25 * len(eng) < m.start() < 0.75 * len(eng)]
    if cuts:
        m = min(cuts, key=lambda m: abs(m.start() - mid))
        a, b = eng[:m.start()].strip(), eng[m.end():].strip()
    else:
        h = len(words) // 2
        a, b = " ".join(words[:h]), " ".join(words[h:])
    parts = [x for x in (a, b) if len(x.split()) >= 3]
    # dono hisson me kuch DIKHANE layak shabd hone chahiye – warna poori line ek hi (bematlab tukda nahi)
    if len(parts) < 2 or any(len(_kw(x).split()) < 2 for x in parts):
        return [eng]
    return parts


# ------------------------------------------------------------------ 2) search shabd
def _kw(text, main=""):
    try:
        from identity_lock import kw_show
        return kw_show(text, main)
    except Exception:
        return " ".join(re.findall(r"[A-Za-z]{3,}", text or "")[:6])


def line_queries(part, full, main="", film="", secondary=()):
    """Hisse ke shabd + poori line ka context. Mukhya naam (Yash) aage; line me doosra kirdaar (Ravana) ho to
    'Yash Ravana look' jaisa – SIRF 'Yash' kabhi nahi (wo generic photo laata hai)."""
    kp = _kw(part, main); kf = _kw(full, main)
    mn = (main or "").strip()
    pl = " " + (part or "").lower() + " "
    has_main = bool(mn) and (mn.lower().split()[0] in pl or bool(re.search(r" (he|his|him|he's) ", pl))
                             or (part == full and mn.lower().split()[0] in full.lower()))
    base = re.sub(r"\b" + re.escape(mn) + r"\b", "", kp, flags=re.I).strip() if mn else kp
    qs = []
    if has_main and base:
        qs.append(f"{mn} {base}")
    if kp: qs.append(kp)
    if film and base:
        fl = re.split(r"[:(]", film)[0].strip()
        qs.append(f"{fl} {base}" + (f" {mn}" if has_main and mn.lower() not in base.lower() else ""))
    for s in secondary or ():
        if s and s.lower() in (part or "").lower() and has_main:
            qs.append(f"{mn} {s} look"); break
    if kf and kf != kp: qs.append(kf)
    out = []
    for q in qs:
        ws = []
        for w in q.split():
            if w.lower() not in [x.lower() for x in ws]: ws.append(w)     # 'Ramayana Ravana Ramayana' -> ek baar
        q = " ".join(ws[:7]).strip()
        if q and len(q.split()) >= 1 and q.lower() != mn.lower() and q.lower() not in [o.lower() for o in out]:
            out.append(q)
    return out[:4]


# ------------------------------------------------------------------ 2b) AI "line brief" (ADD-ON, user 15 Nov)
BRIEF = {}               # line -> {"meaning": .., "video_q": [..], "image_q": [..], "parts": [{"text","q"}]}


def make_brief(lines, eng, keys, main="", film=""):
    """Poori script EK baar AI (Gemini; limit khatam -> Groq/OpenRouter backup) ko: har line ka MATLAB samjho
    (story + pichhli/agli line ke context me), chhota karo, phir us matlab se video/photo search shabd. Lambi line
    -> 2 hisse, har hisse ka apna search. Offline (koi AI nahi) -> BRIEF khaali, purane offline shabd chalte hain.
    Ye ADD-ON hai: purane queries hatate nahi, bas sabse aage judte hain."""
    BRIEF.clear()
    try:
        import ai
        key = (keys or {}).get("GEMINI") or ""
        if not key and not (ai.BACKUP["keys"].get("GROQ") or ai.BACKUP["keys"].get("OPENROUTER")):
            return {}
        rows = "\n".join(f"{k+1}. {l}" + (f"  [English: {e}]" if e else "") for k, (l, e) in
                         enumerate(zip(lines, list(eng) + [""] * len(lines))))
        prompt = ("You are a senior video editor choosing REAL footage for a Hindi YouTube Short.\n"
                  "FIRST read the WHOLE script and understand the story"
                  + (f" (main subject: {main}" + (f", film: {film}" if film else "") + ")" if main else "") + ".\n"
                  "Then for EACH line: read the FULL line (never just one keyword), understand what it means in the "
                  "story, and write what the viewer must SEE. Example: line 'Yash ka Ravan wala look' -> meaning "
                  "'Yash in his Ravana look from Ramayana, golden crown' -> video_q ['Yash Ravana look Ramayana', "
                  "'Ramayana teaser Yash Ravana'] – NOT just 'Yash'.\n"
                  "Rules: meaning <= 14 words, concrete and filmable. video_q = 2-3 short search queries (2-6 words) "
                  "for real VIDEO footage (trailer/teaser/BTS/news/stock). image_q = 1-2 photo queries. If a line is "
                  "long (two different visuals), give parts = exactly 2 items {text: that half of the line (English), "
                  "q: one search query for that half}; else parts = [].\n"
                  'Return ONLY JSON: {"lines": [{"meaning": "..", "video_q": [".."], "image_q": [".."], '
                  '"parts": [{"text": "..", "q": ".."}]}]}\n\nSCRIPT:\n' + rows)
        data = ai.ask_json(key, [prompt], temperature=0.2, timeout=90, budget=120)
        arr = (data or {}).get("lines") if isinstance(data, dict) else (data if isinstance(data, list) else None)
        if not isinstance(arr, list): return {}
        for k, x in enumerate(arr[:len(lines)]):
            if not isinstance(x, dict): continue
            clean = lambda v: [str(q).strip()[:80] for q in (v or []) if isinstance(q, str) and q.strip()][:3]
            parts = [p_ for p_ in (x.get("parts") or []) if isinstance(p_, dict) and p_.get("q")][:2]
            BRIEF[k] = {"meaning": str(x.get("meaning") or "")[:140], "video_q": clean(x.get("video_q")),
                        "image_q": clean(x.get("image_q")),
                        "parts": [{"text": str(p_.get("text") or "")[:160], "q": str(p_["q"])[:80]} for p_ in parts]
                        if len(parts) == 2 else []}
        if BRIEF:
            log(f"   🧠 line brief: AI ne {len(BRIEF)} lines ka poora matlab samajh ke search shabd banaye "
                f"(jaise line 1: {(BRIEF.get(0) or {}).get('meaning', '')[:60]})")
    except Exception as e:
        log(f"   (line brief skip: {str(e)[:100]})", show=False)
    return BRIEF


# ------------------------------------------------------------------ 3) candidates
GOOD_YT = re.compile(r"(official|trailer|teaser|glimpse|first look|promo|motion poster|song|full video|scene|clip|"
                     r"making|behind the scenes|bts|introduction|title reveal|announcement|interview|press meet)", re.I)
BAD_YT = re.compile(r"(reaction|react|review|explained|breakdown|analysis|spoof|parody|roast|fan ?made|status|"
                    r"whatsapp|#shorts|meme|edit\b|lyrical edit|ai generated)", re.I)


_STOP = {"the", "a", "an", "of", "and", "in", "on", "to", "for", "with", "is", "are", "at", "by", "from", "india",
         "indian", "video", "footage", "4k", "hd", "new", "best", "top", "how", "why", "what", "this", "that"}


def topic_title_ok(c, main="", qtoks=()):
    """v3.16: non-person topic ke liye YouTube video title ka milaan."""
    t = (c.get("title") or "").lower()
    views = int(c.get("view_count") or 0); dur = float(c.get("duration_seconds") or 0)
    if views and views < 2000: return False
    if dur and (dur < 8 or dur > 3 * 3600): return False
    mt = [w for w in re.findall(r"[a-z0-9]+", (main or "").lower()) if w not in _STOP and len(w) > 2]
    tt = set(re.findall(r"[a-z0-9]+", t))
    for nm in getattr(CTX, "names", []) or []:            # v3.17: line ka insaan (Colette Kress) title me ho
        nt = [w for w in re.findall(r"[a-z]+", nm.lower()) if len(w) > 2]
        if len(nt) >= 2 and all(w in tt for w in nt[:2]):
            return True
    if mt and all(w in tt for w in mt[:2]):
        return True
    q = [w for w in re.findall(r"[a-z0-9]+", " ".join(qtoks or c.get("_qtoks") or ()).lower()) if w not in _STOP and len(w) > 3]
    return len({w for w in q if w in tt}) >= 2


def yt_allowed(c, main="", film=""):
    """YouTube clip policy (purana niyam: doosre creator ki video nahi):
    official/trailer/teaser/song/making jaisa title + 10 lakh+ views ya bada channel, ya youtube_channels.txt wala
    channel. style.txt: youtube_kisi_bhi_channel = haan -> koi bhi (aapki zimmedari)."""
    t = c.get("title") or ""
    if ON["any_channel"]:
        return not BAD_YT.search(t)
    try:
        import yt_clips
        if main and c.get("channel") and yt_clips.chan_ok(c["channel"], main):
            return True
    except Exception:
        pass
    if getattr(CTX, "names", None) and not BAD_YT.search(t):
        # v3.17 (NVIDIA video: "CFO Colette Kress" line pe circuit board ki photo – Commons pe free photo nahi thi):
        # line ke insaan ka naam title me ho (interview / news) -> muqable me, chahe main lock kisi aur pe ho
        tt_ = set(re.findall(r"[a-z]+", t.lower()))
        for nm in CTX.names:
            nt = [w for w in re.findall(r"[a-z]+", nm.lower()) if len(w) > 2]
            if len(nt) >= 2 and all(w in tt_ for w in nt[:2]) and int(c.get("view_count") or 0) >= 2000:
                return True
    # v7.0: topic lock me bhi line/vishay se milti asli footage (news-free channels) muqable me – pehle lock
    # lagte hi sirf "official/trailer" bachta tha, isliye YouTube se video aati hi nahi thi
    if ON.get("topic_yt", True) and not BAD_YT.search(t):
        # v3.16 FIX (log 16 Nov "Chhath Puja": "YouTube: official video nahi mili" -> line 1 pe 0 visual, Pixabay pe
        # kuch nahi): 'official/trailer' wala niyam insaan/film ke liye tha. Tyohaar / ghatna / jagah / company /
        # science wali video me asli footage news / documentary / drone video me hoti hai. Ab: title me video ka
        # mukhya vishay (ya line ke 2 khaas shabd) ho + 5000+ views + shorts/reaction/meme nahi -> muqable me.
        # Phir bhi AI aankh (CLIP) score + Gemini jaanch ke baad hi lagti hai.
        if topic_title_ok(c, main):
            return True
    if BAD_YT.search(t) or not GOOD_YT.search(t):
        return False
    big = max(int(c.get("view_count") or 0), int(c.get("channel_followers") or 0)) >= 1_000_000
    named = any(x and x.lower().split()[0] in t.lower() for x in (main, re.split(r"[:(]", film or "")[0]))
    return big and named


def gather(i, parts_q, keys, main="", film="", existing=()):
    """Har query se candidates (video pehle). Return list of dicts (download nahi – sirf thumbnail)."""
    import sources
    seen = set(); out = []
    def add(c, q, prov):
        u = c.get("url") or c.get("path")
        if not u or u in seen: return
        _meta_txt = " ".join(str(c.get(k_) or "") for k_ in ("title", "credit", "tags", "channel"))
        if not film and MOVIE_WORDS.search(_meta_txt):
            return                       # v3.18: topic film nahi -> trailer / movie scene / gameplay clips nahi
        if GARBAGE_YT_WORDS.search(_meta_txt):
            return                       # v3.85: interview Q&A / exam PPT / coaching talking-head videos block
        if OFFTOPIC_YT_WORDS.search(_meta_txt):
            return                       # v4.23: block Dhar Mann skits, lo-fi music covers, DIY cardboard crafts
        _topic_ctx = f"{main} {q} " + " ".join(HINT.values())
        if GAMING_YT_WORDS.search(_meta_txt) and not GAMING_TOPIC_RE.search(_topic_ctx):
            return                       # v4.23: block GTA/Minecraft/gaming clips ONLY when script is NOT about gaming
        if MONUMENT_MISMATCH_RE.search(_meta_txt) and not HISTORY_TOPIC_RE.search(_topic_ctx):
            return                       # v4.25: block fort/temple stock photos on modern tech/gadget/home lines
        reused = False
        with sources._lock:
            if c.get("url") and c["url"] in sources._used:
                # v3.13: video kisi aur line pe lag chuki -> ALAG hissa chal sakta hai (thoda kam number);
                # photo dobara NAHI
                if c.get("kind") != "video": return
                reused = True
        seen.add(u); c = dict(c, _q=q, _src=prov, _reused=reused); out.append(c)
    pkey = (keys or {}).get("PIXABAY"); xkey = None  # v5.4: Pexels API closed
    sx = (keys or {}).get("SEARXNG"); smk = (keys or {}).get("SMITHSONIAN")
    # v7.0: har hisse (subject) ki query baari-baari se – pehle sirf pehle subject ki 3 query YouTube tak jaati thi
    _mx = max([len(qs) for qs in parts_q] or [0])
    allq = list(dict.fromkeys(qs[k] for k in range(_mx) for qs in parts_q if k < len(qs) and qs[k]))
    brave = False  # v5.4: Brave requires international card — disabled
    try:
        import youtube_sources as _ys
    except Exception:
        _ys = None
    try:
        import providers as pv
    except Exception:
        pv = None
    space = any(w in sources.SPACE_WORDS for w in re.findall(r"[a-z]+", " ".join(allq).lower()))
    want = ON["n"]

    def run(jobs):
        res = []
        if not jobs: return res
        with ThreadPoolExecutor(max_workers=4) as ex:
            futs = [(prov, q, ex.submit(fn)) for prov, q, fn in jobs]
            for prov, q, f in futs:
                try: res.append((prov, q, f.result(timeout=90) or []))
                except Exception as e: log(f"   (visual_pick {prov} skip: {str(e)[:80]})", show=False)
        return res

    # v3.15 PRIORITY: YouTube -> Brave -> SearXNG -> Internet Archive -> NASA -> Smithsonian -> Wikimedia -> (zaroorat
    # ho tab hi) Pixabay / Pexels. Google: authorized integration nahi -> skip.
    jobs = []
    for q in allq[:max(3, len(parts_q))]:
        if _ys:
            jobs.append(("youtube search", q, lambda q=q: [
                dict(x, kind="video", yt=x["video_id"], thumb=x.get("thumbnail"), credit=f"YouTube: {x['title'][:70]} – "
                     f"{x.get('channel','')} ({x['url']})") for x in _ys.ytdlp_search(q, 8)]))
        if brave: jobs.append(("brave video", q, lambda q=q: sources.brave_videos(q, n=10)))
        if sx and pv: jobs.append(("searxng video", q, lambda q=q: pv.searxng(q, sx, "videos", 8)))
    _ytk = (keys or {}).get("YOUTUBE") or (keys or {}).get("YOUTUBEAPI") or (keys or {}).get("YOUTUBEAPIKEY")
    if _ys and _ytk and not _ys.quota_out() and getattr(_ys, "_cc_calls", 0) < 5:  # v5.4: max 5 YT CC/video (quota safe!)
        _ys._cc_calls = getattr(_ys, "_cc_calls", 0) + 1
        for q in allq[:1]:
            jobs.append(("youtube cc", q, lambda q=q: [
                dict(kind="video", yt=x["video_id"], thumb=x.get("thumbnail"), title=x.get("title", ""),
                     channel=x.get("channel", ""), duration_seconds=x.get("duration_seconds") or 0,
                     youtube_license="creativeCommon", url=x["url"],
                     credit=f"YouTube (CC BY): {x.get('title', '')[:70]} – {x.get('channel', '')} ({x['url']})")
                for x in _ys.search_videos(q, _ytk, 6, license="creativeCommon")
                if 6 <= float(x.get("duration_seconds") or 0) <= 3600]))
    for q in allq[:max(2, len(parts_q))]:
        if pv: jobs.append(("archive video", q, lambda q=q: pv.archive_videos(q, 4)))
        if space: jobs.append(("nasa", q, lambda q=q: sources.nasa_videos(q)[:4] if hasattr(sources, "nasa_videos") else []))
        if smk and pv: jobs.append(("smithsonian", q, lambda q=q: pv.smithsonian_images(q, smk, 4)))
        if brave: jobs.append(("brave photo", q, lambda q=q: sources.brave_images(q, None, n=8)))
        if sx and pv: jobs.append(("searxng photo", q, lambda q=q: pv.searxng(q, sx, "images", 6)))
    jobs.append(("wikimedia", allq[0] if allq else "", lambda: [dict(c, thumb=c.get("thumb") or c.get("url"))
                                                              for c in sources.wikimedia(allq[0])[:4]] if allq else []))
    # v3.19 (user: "YouTube + Pixabay dono se, aur jahan se bhi sahi mile – sab automatic"):
    try:
        import smart_footage as _sf
    except Exception:
        _sf = None
    for q in allq[:2]:
        if _sf: jobs.append(("inaturalist", q, lambda q=q: _sf.inaturalist(q, 5)))          # jeev / paudhe
        if space: jobs.append(("nasa photo", q, lambda q=q: [dict(c, thumb=c.get("thumb") or (c.get("alts") or [c["url"]])[-1])
                                                            for c in sources.nasa(q)[:4]]))
    if SOCIAL["on"] and allq:                          # v3.67: Twitter/X + Pinterest ki asli clips bhi muqable me
        try:
            import social_visuals as _so
            for q in allq[:SOCIAL["queries"]]:
                for kd, nm in (("x", "twitter/x"), ("pin", "pinterest")):
                    if kd in SOCIAL["kinds"]:
                        jobs.append((nm, q, lambda q=q, kd=kd, nm=nm: [dict(c, src=f"{nm} (yt-dlp)")
                                                                      for c in _so.social_clips(q, (kd,), SOCIAL["per"])]))
        except Exception as e:
            log(f"   (social clips skip: {str(e)[:80]})", show=False)
    if ON.get("real_subject_first", True):            # v6.31: Priority 2 real subject photos (Wikipedia/Wikimedia/Pinterest HD)
        try:
            import web_sources as _ws_rs
            _rsubj = ""
            if getattr(CTX, "names", None):
                _rsubj = str(CTX.names[0]).strip()
            if not _rsubj:
                try:
                    import visual_brain as _vb_rs
                    _vp_l = _vb_rs.PLAN.get(i) or {}
                    _rsubj = str(_vp_l.get("person") or _vp_l.get("place") or _vp_l.get("org") or "").strip()
                except Exception:
                    _rsubj = ""
            if not _rsubj and main:
                _rsubj = str(main).strip()
            if _rsubj:
                jobs.append(("wikipedia real photo", _rsubj, lambda _s=_rsubj: _ws_rs.real_subject_images(_s, 5, keys)))
            if allq:
                jobs.append(("pinterest photo", allq[0], lambda _q=allq[0]: _ws_rs.pinterest_public_images(_q, 3)))
        except Exception as _rse:
            log(f"   ⚠️ real_subject_images skip (line {i+1}): {str(_rse)[:90]}", show=True)
    if allq and hasattr(sources, "wikimedia_videos"):
        jobs.append(("wikimedia video", allq[0], lambda: sources.wikimedia_videos(allq[0])[:3]))
    if pkey:                                          # Pixabay HAMESHA muqable me (pehle sirf kami pe)
        for q in allq[:max(2, len(parts_q))]:
            jobs.append(("pixabay video", q, lambda q=q: sources.pixabay_videos(q, pkey)[:4]))
        if allq: jobs.append(("pixabay photo", allq[0], lambda: [dict(c, thumb=c.get("thumb") or c.get("url"))
                                                                for c in sources.pixabay_images(allq[0], pkey, True)[:3]]))
    res = run(jobs)
    good = sum(1 for _, _, cs in res for c in cs if c.get("kind") == "video")
    if good < 8:                                      # kam mila -> baaki queries se bhi stock
        stock = []
        for q in allq[2:4]:
            if False and pkey: stock.append(("pixabay video", q, lambda q=q: sources.pixabay_videos(q, pkey)[:5]))  # v5.4.1: already searched above — no double Pixabay load
            if xkey: stock.append(("pexels video", q, lambda q=q: sources.pexels_videos(q, xkey)[:5]))
        res += run(stock)
    rows = [(prov, q, c) for prov, q, cs in res for c in cs]
    for c in existing:
        add(c, "", c.get("src") or "pehle mila")
    if TOPIC["lock"]:                                 # v3.15: mukhya insaan/film ki official videos bhi muqable me
        try:
            import subject_pool
            for v in subject_pool.POOL["vids"][:5]:
                add({"kind": "video", "yt": v["video_id"], "url": v["url"], "thumb": v["thumb"], "title": v["title"],
                     "channel": v.get("channel"), "duration_seconds": v["duration_seconds"],
                     "view_count": v["view_count"], "pool": True}, "", "subject pool")
        except Exception:
            pass
    for rnd in range(6):
        for prov, q, cs in res:
            if rnd < len(cs):
                c = cs[rnd]
                if c.get("kind") == "video" and c.get("yt") and not yt_allowed(dict(c, _qtoks=[q]), main, film):
                    continue
                if c.get("kind") == "video" and not c.get("yt") and prov in ("brave video", "searxng video"):
                    continue                          # non-YouTube page – yt-dlp se pakka nahi (chhodo)
                add(c, q, prov)
        if len(out) >= want + len(existing): break
    return out[:want + len(existing)], len(rows)


# ------------------------------------------------------------------ 4) score
def _frame_of(path, kind):
    from PIL import Image
    try:
        if kind == "image":
            return Image.open(path).convert("RGB")
        import subprocess, io
        from common import duration
        d = duration(path) or 3
        r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{d*0.45:.2f}", "-i", str(path), "-frames:v", "1",
                            "-vf", "scale=320:-2", "-f", "image2pipe", "-vcodec", "mjpeg", "-"], capture_output=True,
                           timeout=30, stdin=subprocess.DEVNULL)
        return Image.open(io.BytesIO(r.stdout)).convert("RGB") if r.stdout else None
    except Exception:
        return None


def _toks(t):
    return {w[:-1] if w.endswith("s") and len(w) > 4 else w for w in re.findall(r"[a-z0-9]{3,}", (t or "").lower())}


def text_score(c, texts):
    """CLIP na ho to: title/tags ka line ke shabdon se mel (0.15 .. 0.30 range – CLIP jaisa)."""
    have = _toks(" ".join(str(c.get(k) or "") for k in ("title", "tags", "credit", "channel", "src", "entity")))
    best = 0.0
    for t in texts:
        want = _toks(t)
        if want: best = max(best, len(want & have) / len(want))
    return 0.15 + 0.15 * best


def score(cands, texts):
    """Har candidate ko 0..~0.35 score (CLIP). Thumbnail nahi / CLIP nahi -> text_score."""
    import sources
    texts = [t for t in texts if t]
    ims, idx = [], []
    try:
        import aankh
        clip_ok = sources.AANKH["on"] and aankh.ready()
    except Exception:
        clip_ok = False
    if clip_ok:
        def load(c):
            if c.get("path") and Path(c["path"]).exists():
                return _frame_of(c["path"], c.get("kind", "video"))
            if c.get("thumb"):
                b = sources._thumb_bytes(c["thumb"])
                if b:
                    from PIL import Image
                    import io
                    try: return Image.open(io.BytesIO(b)).convert("RGB")
                    except Exception: return None
            return None
        with ThreadPoolExecutor(max_workers=8) as ex:
            got = list(ex.map(load, cands))
        for j, im in enumerate(got):
            if im is not None: ims.append(im); idx.append(j)
    sc = [None] * len(cands)
    if ims:
        import numpy as np
        try:
            best = None
            for t in texts[:4]:
                m, n = aankh.scores(ims, t)
                v = np.asarray(m, dtype=float) - np.maximum(0.0, np.asarray(n, dtype=float) - np.asarray(m, dtype=float))
                best = v if best is None else np.maximum(best, v)
            for k, j in enumerate(idx): sc[j] = float(best[k])
        except Exception as e:
            log(f"   (visual_pick CLIP skip: {str(e)[:80]})", show=False)
    if ims:                                           # v3.15: kachra / andhera pehchaano (CLIP + roshni)
        try:
            _junk_check(cands, idx, ims, sc, texts)
        except Exception as e:
            log(f"   (junk check skip: {str(e)[:80]})", show=False)
    for j, c in enumerate(cands):
        if sc[j] is None: sc[j] = text_score(c, texts)
        if c.get("_reused"): sc[j] -= 0.02                # doosri line pe lagi video – nayi ko pehle mauka
        c["_score"] = round(sc[j], 4)
        try:
            from providers import PRIORITY
            pb = PRIORITY.get(str(c.get("_src") or ""), 0.0)
        except Exception:
            pb = 0.0
        try:                                               # v3.19: NASA/news/science channel +, gaana/film channel -
            import smart_footage
            pb += smart_footage.channel_bonus(c)
        except Exception:
            pass
        if ON.get("real_subject_first", True) and not ON.get("generic_stock", False) and "pixabay" in str(c.get("_src") or "").lower() and not c.get("_real_subject"):
            pb -= 0.06   # v6.36: deprioritize generic Pixabay stock below real subject / YouTube / Wiki
        c["_final"] = round(sc[j] + pb + (ON["video_bonus"] if c.get("kind") == "video" else 0.0), 4)
    return cands


def is_stock(c):
    src = str(c.get("_src") or c.get("src") or "").lower()
    if c.get("hero") or c.get("entity") or c.get("pool") or c.get("yt") or "youtube" in src or "trailer" in src:
        return False
    if ON.get("real_subject_first", True) and (c.get("_real_subject") or "wikipedia" in src or "pinterest" in src):
        return False
    return any(k in src for k in STOCK_SRC) or not src


def _junk_check(cands, idx, ims, sc, texts):
    import numpy as np, aankh
    tl = " ".join(texts).lower()
    labels = [(k, d) for k, (d, words) in JUNK.items() if not any(w in tl for w in words)]
    for k, j in enumerate(idx):
        im = ims[k]
        try:
            _arr_g = np.asarray(im.convert("L").resize((64, 64)), dtype=np.float32)
            lum = float(_arr_g.mean())
            cstd = float(_arr_g.std())
        except Exception:
            lum, cstd = 128.0, 40.0
        _dark_ok = bool(re.search(r"\b(space|moon|lunar|planet|star|galaxy|nasa|isro|chandrayaan|orbit|rocket|night|universe|black hole|deep sea|cosmos|earth from space|asteroid|satellite|telescope)\b", " ".join(texts or []), re.I))
        if lum < (6 if _dark_ok else 28) or (lum < 22 and cstd < 14):
            cands[j]["_junk"] = f"andhera / dhundhla frame (roshni {lum:.0f}, contrast {cstd:.0f})"
    labels += list(getattr(CTX, "neg", []) or [])            # v3.17: brand ka galat matlab (Copilot -> hawai jahaz)
    _human_words = bool(re.search(
        r"(बुजुर्ग|डॉक्टर|मरीज|मरीज़|इंसान|आदमी|लोग|बच्च|महिला|औरत|युवा|छात्र|पुलिस|किसान|मजदूर|परिवार|व्यक्ति|शरीर|दिल|"
        r"\b(?:patient|doctor|cardiologist|elderly|senior|people|person|man|men|woman|women|human|child|student|crowd|family|worker|police|walker)\b)",
        tl, re.I
    ))
    anon = TOPIC["lock"] or (bool(getattr(CTX, "no_person", False)) and not _human_words)
    if not labels and not anon:
        return
    texts_l = [d for _, d in labels] + ([PERSON_LABEL] if anon else [])
    tv = aankh.text_vecs([f"a photo of {t}" for t in texts_l])
    iv = aankh.image_vecs(ims)
    sim = iv @ tv.T
    for k, j in enumerate(idx):
        c = cands[j]
        if c.get("_junk") or sc[j] is None: continue
        line = sc[j]
        for li, (name, d) in enumerate(labels):
            v = float(sim[k, li])
            if v > 0.22 and v > line + 0.005:
                c["_junk"] = f"{name} ({v:.3f} > line {line:.3f})"; break
        if not c.get("_junk") and anon and (is_stock(c) or (c.get("yt") and not TOPIC["lock"])) and not c.get("pool"):
            # v3.17 (Microsoft outage video: 3 alag anjaan aadmi ke close-up – line me koi insaan tha hi nahi)
            v = float(sim[k, len(labels)])
            if v > line - 0.005:
                c["_junk"] = (f"anjaan insaan ({v:.3f} vs line {line:.3f}) – " +
                              (f"video {TOPIC['main']} ke baare me hai" if TOPIC["lock"] else "line me koi insaan nahi"))


# ------------------------------------------------------------------ 5) download + pick
def materialize(c, i, verify_text, avoid=()):
    """Candidate -> local file item (ya None). YouTube: sirf 4-5 sec ka hissa (yt-dlp)."""
    import sources
    if c.get("path") and Path(c["path"]).exists():
        return c
    if c.get("yt"):
        try:
            import yt_clips
            if not yt_clips._ytdlp_ok(): return None
            with yt_clips._LOCK:
                if yt_clips._N["n"] >= yt_clips.ON["max_per_video"] or yt_clips._over_budget(): return None
                if yt_clips.USED_VIDS.get(c["yt"], 0) >= 2: return None
            dur = float(c.get("duration_seconds") or 0) or 60.0
            secs = yt_clips.ON["secs"] + 1.0
            try:                                   # v3.19: subtitle + AI aankh se SAHI hissa (warna purana random)
                import smart_footage
                starts = smart_footage.best_starts(c["yt"], dur, verify_text or c.get("_q") or "", secs)[:3]
            except Exception:
                starts = []
            if not starts:
                starts = [round(max(1.0, min(dur - secs - 1.0, dur * fr)), 1)
                          for fr in random.sample((0.18, 0.3, 0.42, 0.55, 0.68), 2)]
            for st in starts:
                key = (c["yt"], int(st // 10))
                with yt_clips._LOCK:
                    if key in yt_clips.USED: continue
                    yt_clips.USED.add(key)
                d = CACHE / "ytclips"; d.mkdir(parents=True, exist_ok=True)
                _yt_risk = yt_clips.is_copyright_risk(c.get("channel", ""), c.get("title", ""), is_film=bool(TOPIC.get("film")),
                                                      license_str=c.get("youtube_license", ""),
                                                      followers=c.get("channel_followers") or 0)
                if _yt_risk:
                    p = yt_clips._extract_screenshot(c["yt"], st, d / f"{c['yt']}_{int(st)}_ss")
                    _yt_kind = "image"
                else:
                    p = yt_clips._cut(c["yt"], st, secs, d / f"{c['yt']}_{int(st)}")
                    _yt_kind = "video"
                if not p: return None
                try:
                    import visual_quality_gate as _vqg
                    _qok, _qwhy = _vqg.check(p, _yt_kind)
                    if not _qok:
                        log(f"   🧹 vfilter skip YT ({_qwhy}): {c.get('title','')[:45]}", show=False)
                        continue
                except Exception:
                    pass
                if sources.verify(p, _yt_kind, verify_text, (c.get("_q") or "",), avoid, i) is False:
                    continue
                with yt_clips._LOCK:
                    yt_clips._N["n"] += 1; yt_clips.USED_VIDS[c["yt"]] = yt_clips.USED_VIDS.get(c["yt"], 0) + 1
                url = f"https://www.youtube.com/watch?v={c['yt']}&t={int(st)}"
                _mn = TOPIC.get("main") or ""
                return {"kind": _yt_kind, "path": p, "url": url,
                        "src": f"youtube screenshot (copyright-safe)" if _yt_risk else f"youtube ({c.get('_src')})",
                        "entity": _mn if (c.get("pool") or (_mn and _mn.lower() in (c.get("title") or "").lower())) else "",
                        "credit": f"YouTube: \"{(c.get('title') or '')[:70]}\" – {c.get('channel','')} ({url})",
                        "score": c.get("_score")}
        except Exception as e:
            log(f"   (YouTube clip skip: {str(e)[:100]})", show=False)
        return None
    try:
        import visual_quality_gate as _vqg
        _meta_blob = f"{c.get('title','')} {c.get('tags','')} {c.get('credit','')} {c.get('url','')}"
        if _vqg.is_junk_stock_meta(_meta_blob):
            log(f"   🧹 vfilter skip end-screen/spam stock: {str(c.get('tags') or c.get('title') or '')[:45]}", show=False)
            return None
    except Exception:
        pass
    with sources._lock:
        if c.get("url") in sources._used and not (c.get("_reused") and c.get("kind") == "video"): return None
        sources._used.add(c.get("url"))
    p = sources.download(c)
    if not p: return None
    try:
        import visual_quality_gate as _vqg
        _qok, _qwhy = _vqg.check(p, c["kind"])
        if not _qok:
            log(f"   🧹 vfilter skip ({_qwhy}): {str(c.get('_src') or '')}", show=False)
            return None
    except Exception:
        pass
    if sources.verify(p, c["kind"], verify_text, (c.get("_q") or "",), avoid, i) is False:
        return None
    return {"kind": c["kind"], "path": p, "url": c.get("url"), "credit": c.get("credit", ""), "query": c.get("_q"),
            "src": f"{c.get('_src')} ✓", "tags": c.get("tags", ""), "score": c.get("_score")}


def _quota():
    try:
        import youtube_sources
        return youtube_sources.quota_out()
    except Exception:
        return False


def _ok(c):
    if c.get("_junk"): return False
    _lim = 1 if c.get("kind") == "image" else 2       # v7.0: photo poori video me sirf 1 baar (repeat band)
    if not c.get("pool") and USE.get(str(c.get("url") or c.get("path")), 0) >= _lim: return False
    if TOPIC["lock"] and is_stock(c) and (c.get("_score") or 0) < ON["stock_min"]: return False
    return True


def improve(i, found, eng, line, keys, need, lock=None, film=None, shot=None):
    """found = sources.find_visuals ka (items, kw). Return naya (items, kw) – poori line + score + video pehle."""
    import sources
    items, kw = (found if isinstance(found, tuple) else (found or [], []))
    items = list(items or [])
    if not ON["on"] or not eng:
        return items, kw
    keep = [x for x in items if any(str(x.get("src", "")).startswith(k) for k in KEEP_SRC) or x.get("face") or x.get("whole")]
    if keep and (len(keep) >= need or any(x.get("face") or x.get("whole") for x in keep)):
        TRACE[i] = {"line": line, "eng": eng, "kept": [str(x.get("path")) for x in keep], "why": "aapki/official/map footage"}
        return items, kw
    main = (lock or {}).get("main_subject") or sources.MAIN.get("name") or ""
    sec = (lock or {}).get("secondary_subjects") or []
    flabel = (film or {}).get("label", "") if film else ""
    parts = split_parts(eng, need)
    br = BRIEF.get(i) or {}
    _vb_beats = []
    try:
        import visual_brain as _vb_p
        _vb_beats = [b for b in (_vb_p.beats_for(i) or []) if isinstance(b, dict) and (b.get("query") or b.get("subject"))]
    except Exception:
        _vb_beats = []
    if len(_vb_beats) >= 2 and need >= 2:
        # v3.84: Line ke har arth (meaning beat) ka alag visual search
        parts = [str(b.get("subject") or b.get("query") or eng) for b in _vb_beats[:min(3, max(2, need))]]
    elif br.get("parts") and need >= 2 and len(parts) < 2:        # AI ne line ko 2 matlab me toda
        parts = [p_["text"] or eng for p_ in br["parts"]]
    hq = (HINT.get(i) or "").strip()
    if hq:                                                         # v3.18: aapka hint -> wahi hisse, wahi pehli query
        # v7.0 MULTI-SUBJECT: "Narendra Modi, Parliament, Constitution" -> 3 alag subject, har ek ki ALAG khoj,
        # line me bolne ke kram se 3 alag shot (pehle sirf 2 aur wo bhi tab jab line lambi ho)
        hp = split_subjects(hq)
        if len(hp) >= 2:
            parts = hp[:4]
            need = max(need, len(parts))
        else:
            parts = [hq]
    pq = [line_queries(p, eng, main, flabel, sec) for p in parts]
    if hq:
        pq = [list(dict.fromkeys(hint_ladder(p) + qs))[:6] for p, qs in zip(parts, pq)]
    if not hq:
        for k_, qs_ in enumerate(pq):
            extra = []
            if len(_vb_beats) >= 2 and k_ < len(_vb_beats) and _vb_beats[k_].get("query"):
                extra.append(str(_vb_beats[k_]["query"]).strip())
            if br:
                if br.get("parts") and len(br["parts"]) == len(parts): extra.append(br["parts"][k_]["q"])
                extra += br.get("video_q", [])[:2] + br.get("image_q", [])[:1]
            if extra:
                pq[k_] = list(dict.fromkeys([q for q in extra if q] + qs_))[:6]
    try:                                                           # v3.17: brand ka sahi matlab + line ka sandarbh
        import brand_sense
        senses = brand_sense.detect(line, eng, SCRIPT["all"])
    except Exception:
        senses = []
    if senses:
        bq = brand_sense.queries(senses)
        pq = [list(dict.fromkeys(bq[:2] + [brand_sense.fix_query(q, senses) for q in qs]))[:7] for qs in pq]
        log(f"   🏷 line {i+1}: brand ka sahi matlab – {', '.join(senses)} (hawai jahaz / khel team / nazara NAHI)", show=False)
    CTX.neg = brand_sense.negatives(senses) if senses else []
    ent = sources.ENTITY.get(i) or {}
    names = [ent.get("label")] if str(ent.get("type", "")).lower() == "person" and ent.get("label") else []
    names += [n for n in re.findall(r"\b[A-Z][a-z]+ [A-Z][a-z]+\b", eng or "") if n not in names and n.lower() not in
              (main or "").lower()][:2]
    CTX.names = [n for n in names if n]
    CTX.no_person = not CTX.names and not (str((lock or {}).get("main_type")) == "person" and
                                           any(sc.get("uses_main") for sc in (lock or {}).get("scenes", [])[i:i + 1])) \
        and not re.search(PERSON_WORDS, f"{line} {eng}", re.I)
    if CTX.names and not senses:                                   # insaan ki line: naam wali query sabse pehle
        pq = [list(dict.fromkeys([CTX.names[0], f"{CTX.names[0]} interview"] + qs))[:7] for qs in pq]
    avoid = sources.AVOID.get(i, ())
    if senses:
        avoid = tuple(dict.fromkeys(tuple(avoid) + tuple(d for _, d in CTX.neg)))[:6]
    others = [x for x in items if x not in keep]
    cands, raw_n = gather(i, pq, keys, main, flabel, others)
    if sum(1 for c in cands if c.get("kind") == "video") < 3 and not TOPIC["lock"]:
        # v3.16 FIX (log 16 Nov: "line 1: 0 visual jaanche" – query "Chhath Puja sunset arghya" bahut khaas thi):
        # kam mile to CHAUDI khoj: (a) sirf mukhya vishay, (b) vishay hata ke line ka drishya (river sunset
        # devotees), (c) AI ke diye aam shabd. Phir bhi CLIP score se hi chunav – random nahi.
        broad = []
        if main: broad.append(main)
        for qs in pq:
            for q in qs[:2]:
                b = re.sub(re.escape(main), "", q, flags=re.I).strip() if main else ""
                if b and len(b.split()) >= 2: broad.append(b)
        broad += [q for q in (EXTRA_Q.get(i) or [])[:3] if isinstance(q, str)]
        broad = [q for q in dict.fromkeys(broad) if q and all(q not in qs for qs in pq)][:4]
        if broad:
            c2, r2 = gather(i, [broad], keys, main, flabel, ())
            seen_ = {str(c.get("url") or c.get("path")) for c in cands}
            add_ = [c for c in c2 if str(c.get("url") or c.get("path")) not in seen_]
            if add_:
                log(f"   🔎 line {i+1}: kam visual mile – chaudi khoj ({', '.join(broad[:3])}) se {len(add_)} aur", show=False)
            cands += add_; raw_n += r2
    full_kw = _kw(eng, main)
    texts_all = ([hq] if hq else []) + [full_kw] + [q for qs in pq for q in qs[:1]] + \
        ([br["meaning"]] if br.get("meaning") and not hq else [])
    score(cands, texts_all)
    # har hisse ke liye alag score (hissa + poori line)
    per_part = []
    for p, qs in zip(parts, pq):
        tx = ([p] if hq else []) + [_kw(p, main)] + qs[:1] + [full_kw] + ([br["meaning"]] if br.get("meaning") and not hq else [])
        pc = [dict(c) for c in cands]
        score(pc, tx)
        per_part.append(pc)
    # v4.13: deduplicate keep by both url and path so same Wikimedia photo never repeats back-to-back
    chosen, used = [], set()
    for _kx in keep:
        _ku = str(_kx.get("url") or "")
        _kp = str(_kx.get("path") or "")
        if (_ku and _ku in used) or (_kp and _kp in used):
            continue
        chosen.append(_kx)
        if _ku: used.add(_ku)
        if _kp: used.add(_kp)
    n_need = max(1, need - len(keep))
    slots = [min(len(parts) - 1, (s * len(parts)) // n_need) for s in range(n_need)]
    # v4.18 STRICT PERSON LOCK (zero-regression): When a real person is named on this line,
    # strongly prioritize verified/name-matched candidates (Wikimedia/exact-name) and penalize generic stock men.
    _named_person = ""
    try:
        import visual_brain as _vb_pl
        _named_person = str((_vb_pl.PLAN.get(i) or {}).get("person") or "").strip()
    except Exception:
        _named_person = ""
    _p_tokens = [t.lower() for t in re.findall(r"[A-Za-z]{3,}", _named_person) if t.lower() not in ("the", "and", "general", "minister", "president", "chief", "leader")]
    if _p_tokens:
        for _plist in per_part:
            for _c in _plist:
                _blob = " ".join(str(_c.get(k) or "") for k in ("title", "tags", "credit", "url", "_src", "_q")).lower()
                _src_l = str(_c.get("_src") or "").lower()
                _hits = sum(1 for _tk in _p_tokens if _tk in _blob)
                if _hits >= len(_p_tokens) or (_hits >= 1 and ("wikimedia" in _src_l or "wikipedia" in _src_l or _c.get("entity"))):
                    _c["_final"] = round((_c.get("_final") or 0.0) + 0.12, 4)
                    _c["_person_match"] = True
                elif is_stock(_c) and _hits == 0:
                    _c["_final"] = round((_c.get("_final") or 0.0) - 0.12, 4)
    trace_rows = []
    for s, pi in enumerate(slots):
        pc = sorted(per_part[pi], key=lambda c: -c["_final"])
        # v8.7: verified Wikipedia/Wikimedia portrait of the named person must NEVER be dropped as talking_head/religious_art
        def _ok_v87(c):
            try:
                import local_vision as _lv_m
                _mtxt = f"{c.get('url') or ''} {c.get('credit') or ''} {c.get('title') or ''}"
                _ltxt = f"{eng} {line}"
                _mm = _lv_m.metadata_mismatch(_mtxt, _ltxt)
                if _mm:
                    c["_why"] = _mm
                    return False
            except Exception:
                pass
            if _ok(c):
                return True
            src_l = str(c.get("src") or "").lower()
            why_l = str(c.get("_why") or "").lower()
            if ("wikipedia" in src_l or "wikimedia" in src_l):
                if any(k in why_l for k in ("talking_head", "religious_art")) and (c.get("entity") or c.get("title")):
                    return True
                # v8.9.5: If person's name tokens match Wikimedia URL/title (e.g. Captain_Vikram_Batra.jpg), NEVER drop as kamzor stock!
                _blob_u = (str(c.get("url") or "") + " " + str(c.get("title") or "")).lower()
                if any(len(tk) >= 4 and tk in _blob_u for tk in re.findall(r"[a-z]{4,}", f"{eng} {line}".lower())):
                    if not any(bad in why_l for bad in ("wrong_", "andhera", "blank", "watermark")):
                        return True
            return False
        pc = [c for c in pc if _ok_v87(c)]             # v8.7: verified person portraits safe
        vids = [c for c in pc if c.get("kind") == "video"]
        imgs = [c for c in pc if c.get("kind") != "video"]
        best_img = imgs[0]["_score"] if imgs else 0.0
        # VIDEO PEHLE: video tab tak jab tak wo seema se upar ho aur photo se bahut peeche na ho
        order = [c for c in vids if c["_score"] >= ON["min"] and c["_score"] + ON["video_bonus"] >= best_img] + \
                [c for c in imgs if c["_score"] >= ON["min"]]
        if not any(x.get("part") == pi for x in chosen[len(keep):]) and not order and not TOPIC["lock"]:
            # is hisse ke liye ek bhi achha nahi -> sabse kam-bura (sirf tab; warna achhi clip ka alag hissa chalega)
            order = [c for c in vids if c["_score"] < ON["min"]] + [c for c in imgs if c["_score"] < ON["min"]]
        # v3.80 AI VISION JUDGE: verify top 3 candidates with free Groq/Gemini vision before downloading
        try:                                       # v6.3: Director chalu -> wahi har clip jaanchta hai (Gemini quota double na ho)
            import director as _dvj
            _dir_on = bool(_dvj.STATE.get("on"))
        except Exception:
            _dir_on = False
        if order and len(order) >= 2 and not _dir_on:
            try:
                import vision_judge as _vj, visual_brain as _vb_vj
                _ms = (_vb_vj.PLAN.get(i) or {}).get("must_show") or _kw(parts[pi], main) or full_kw
                _em = _vb_vj.emotion_for(i)
                order = _vj.judge(order, sources._thumb_bytes, line or eng, _ms, avoid=avoid, emotion=_em, keys=keys)
            except Exception:
                pass
        got = None
        for c in order[:8]:
            u = str(c.get("path") or c.get("url"))
            if u in used: continue
            vt = _kw(parts[pi], main) or full_kw
            it = materialize(c, i, vt, avoid)
            if it and it.get("kind") == "image" and it.get("path"):
                try:                                   # v8.9: chhapa quote/text wali photo (Pinterest poster) -> reject
                    import v89_guard as _v89
                    if _v89.sw("quote_photo_reject"):
                        _th = _v89.text_heavy(str(it.get("path")), line or eng)
                        if _th[0]:
                            c["_junk"] = "quote/text photo (" + _th[2] + ")"
                            used.add(u)
                            log(f"   🚫 line {i+1}: quote/text wali photo hatayi – {_th[2]}", show=False)
                            continue
                except Exception:
                    pass
            if it:
                got = dict(it, part=pi, part_text=parts[pi][:120], score=c["_score"])
                used.add(u); used.add(str(it.get("path")))
                break
        if not got and TOPIC["lock"]:                  # v3.15: random nahi – mukhya insaan/film ki apni video ka naya hissa
            try:
                import subject_pool
                pit = subject_pool.next_clip(i, "", avoid)
                if pit: got = dict(pit, part=pi, part_text=parts[pi][:120], score=None)
            except Exception as e:
                log(f"   (subject pool clip skip: {str(e)[:80]})", show=False)
        if got:
            chosen.append(got)
            for k_ in {str(got.get("url") or ""), str(got.get("path") or "")} - {""}:
                USE[k_] = USE.get(k_, 0) + 1
        trace_rows.append({"slot": s, "part": parts[pi][:120], "queries": pq[pi],
                           "picked": (str(got.get("path")) if got else None),
                           "picked_kind": got.get("kind") if got else None,
                           "picked_score": got.get("score") if got else None})
    # pehle wale (sources) items jo chune nahi gaye – peeche (repeat se behtar)
    okp = {str(c.get("path")) for c in cands if c.get("path") and _ok(c)}
    for x in others:
        if str(x.get("path")) not in used and len(chosen) < need + 1 and str(x.get("path")) in okp:
            chosen.append(x); used.add(str(x.get("path")))
    if TOPIC["lock"] and len(chosen) < need:          # v3.15: kam pade to mukhya insaan/film ki aur video (naya hissa)
        try:
            import subject_pool
            for _ in range(need - len(chosen)):
                pit = subject_pool.next_clip(i, "", avoid)
                if not pit: break
                chosen.append(dict(pit, part=len(parts) - 1))
        except Exception:
            pass
    nj = [c for c in cands if c.get("_junk")]
    if nj:
        log(f"   🚫 line {i+1}: {len(nj)} visual hataye – " + "; ".join(f"{c.get('_src')}: {c['_junk']}" for c in nj[:3]))
    nv = sum(1 for x in chosen if x.get("kind") == "video")
    why_no_video = ""
    if not nv:                                        # v3.13 (Bug E): photo-only ki SAAF wajah
        vc = [c for c in cands if c.get("kind") == "video"]
        if not vc:
            prov = [n for n, ok in (("Brave", sources.BRAVE_KEYS), ("Pixabay", (keys or {}).get("PIXABAY")),
                                     ("Pexels", (keys or {}).get("PEXELS"))) if ok]
            why_no_video = f"koi video mili hi nahi (providers: {', '.join(prov) or 'koi key nahi'}; YouTube: " + \
                           ("aaj ki API limit khatam" if _quota() else
                            ("official video nahi mili" if TOPIC["lock"] else "title se milti video nahi mili")) + ")"
        else:
            bv = max(vc, key=lambda c: c["_score"])
            why_no_video = (f"{len(vc)} video mili par sabse achhi ka score {bv['_score']:.3f} (seema {ON['min']}) "
                            f"/ download ya 3-frame jaanch fail")
        log(f"   📷 line {i+1}: sirf photo – {why_no_video}")
    TRACE[i] = {"why_no_video": why_no_video, "brief": br or None,"line": line, "eng": eng, "parts": parts, "queries": pq, "raw_results": raw_n,
                "candidates": [{"src": c.get("_src"), "kind": c.get("kind"), "title": (c.get("title") or "")[:80],
                                "url": c.get("url") or str(c.get("path")), "score": c.get("_score"),
                                "final": c.get("_final"), "reject": c.get("_junk") or (None if _ok(c) else
                                "kamzor stock (topic lock)")} for c in sorted(cands, key=lambda c: -c["_final"])],
                "slots": trace_rows, "chosen": [str(x.get("path")) for x in chosen]}
    log(f"   🎯 line {i+1}: {len(parts)} hissa, {len(cands)} visual jaanche → {nv} video + "
        f"{len(chosen) - nv} photo chuni (query: {pq[0][0] if pq and pq[0] else '-'})", show=False)
    if TOPIC["lock"]:                                  # v3.15: chhaante hue kachre ko wapas mat lao
        return (chosen or [x for x in items if str(x.get("path")) in okp]), kw
    # v3.17: kachra (galat-matlab / anjaan insaan / slide) wapas mat lao – khaali line ko fallback (mukhya vishay /
    # kinetic card) sambhalega; galat visual se khaali behtar
    bad = {str(c.get("path")) for c in cands if c.get("path") and c.get("_junk")}
    return (chosen or [x for x in items if str(x.get("path")) not in bad]), kw
