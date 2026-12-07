"""v2.6: Auto script – script.txt me sirf  TOPIC: ...  likho, Gemini poori script likhega.

Script insaan jaisi: bolchaal ki Hindi, chhote vakya, tagda hook, sirf sach facts (Google search se check).
Likhne ke baad script.txt me hi save ho jaati hai (purana topic upar comment me), taaki aap padh/badal sako.
"""
import re, json, datetime
from common import log
from ai import ask, parse_json

STYLE_GUIDE = """You are the Hindi Shorts scriptwriter of "The Viral Gyaan" and you write STRICTLY in NITISH RAJPUT style.
Write a script about the TOPIC below.

NITISH RAJPUT STYLE (v8.3 — har Short isi tarah)
- Calm, confident, serious narrator — jaise koi investigator ek case samjha raha ho. Hyper "viral" awaaz nahi.
- Spoken Hindi in Devanagari, simple words, common English words OK (report, company, scientist).
- 14 to 18 lines, 6 to 12 words each (about 45-55 seconds). One fact or one image per line.
- Line 1 = HARD-FACT HOOK: exact date / place / number / name + what is at stake
  (e.g. "1999, डेट्रॉइट। रतन टाटा अपनी कार कंपनी बेचने पहुंचे।"). Never start with "दोस्तों", "क्या आप जानते हैं", "आज हम".
- Story moves by CAUSE -> EFFECT: ye hua -> iski wajah ye thi -> iska nateeja ye nikla. Har line chain ki ek kadi.
- 2-4 verified numbers / dates as digits (1999, 2.3 अरब डॉलर, 120 जवान).
- Second last line: the real reason / what it means / the lesson.
- Last line: calm follow line, e.g. "ऐसी ही सच्ची कहानियों के लिए फॉलो कीजिए।"
- NEVER hype: "और सुनो", "रुको ट्विस्ट है", "होश उड़ जाएंगे", "हैरान रह जाएंगे", "क्रेज़ी", "अद्भुत", "रोमांचक यात्रा",
  "आइए जानते हैं", "निष्कर्ष", no shuddh Hindi, no emojis, no hashtags inside lines, no repeated sentence patterns.

FACTS
- Every fact must be TRUE and checkable. Use Google Search. Prefer NASA, ISRO, WHO, journals, big news sites.
- If a number is uncertain, say it simply ("लगभग", "कुछ रिपोर्ट्स के मुताबिक") instead of inventing.

FOR EACH LINE also give "visual" (v8.3: har subject ke saath " / doosra raasta" bhi do, jaise "ratan tata / tata group logo"): ZERO-FILLER 1-TO-1 SUBJECT LOCK — NEVER use random tourist/filler landmarks (like "india gate" or "parliament") unless that exact place is spoken in the line! List EVERY concrete subject/person/place/object spoken in that line in exact order separated by " ; " (1 to 3 clean subjects max, 2-4 lowercase English words each — e.g. "narendra modi ; indian parliament ; constitution of india", or "isro rocket launch" if 1 subject).
AI IMAGE RULE (MAX 15-20% lines ONLY): If a line has NO accurate real footage possible (secret closed-door meetings, disguised/unfilmed actions, underground/inside mechanisms, pre-1850 history, or abstract/microscopic science), prefix "visual" with "AI: <12-18 vivid documentary words describing the FULL-LINE scene in English>" so the AI image explains the entire line accurately. NEVER use "AI:" for real people, famous buildings/forts/cities, real products/weapons/documents, or news events!

OPTIONAL "fx" for a line (max 4 in the whole script, only where it really helps the viewer):
  "map: <English city/state/country>"   ONLY exact country/state/city (NEVER continents like Africa/Asia); use First+Last Name for people in "visual"
  "label: <short English text>"   a date, time, name or number shown as a red tag (e.g. "30 October", "1:14 PM")
  "news: <short headline> | <source name>"   when the line cites a real report/study (source like NASA, WHO, BBC)
  "gola"   when the line points at something specific in the shot ("ye dekho", "yahi wo jagah")
Return ONLY this JSON (no other text):
{"title_hindi": ["short top line 1", "short top line 2"],
 "lines": [{"text": "...", "visual": "...", "fx": ""}],
 "yt_title": "Hindi title under 70 chars, curiosity, no clickbait lies",
 "yt_description": "3-4 natural Hindi lines about the video",
 "hashtags": ["#...", "#..."],
 "thumb_text": "2-4 word Hindi thumbnail text",
 "sources": ["source name – url", "..."]}
"""


def _local_ok():
    try:
        import local_brain
        return local_brain.enabled()
    except Exception:
        return False


def _mark_local(data):
    """Local brain ne likhi ho to nishaan (facts check karne ki yaad)."""
    try:
        import local_brain
        if local_brain.ST.get("calls"):
            data["_local"] = True
            log("   🧠 Ye script LOCAL BRAIN ne likhi (Gemini nahi mila) – publish se pehle facts zaroor dekh lena", show=True)
    except Exception:
        pass
    return data


def write_script(topic, key, out_path):
    """Returns dict (script data) or None. Also rewrites out_path (script.txt)."""
    if not key and not _local_ok():                 # v8.3: key nahi to bhi LOCAL BRAIN likh sakta hai
        log("   TOPIC ke liye Gemini key chahiye (api keys.txt me GEMINI=...)")
        return None
    log(f"0) Gemini script likh raha hai: {topic}")
    prompt = STYLE_GUIDE + f"\nTOPIC: {topic}\n"
    data = parse_json(ask(key, [prompt], search=True, temperature=0.8, timeout=120))
    if not (isinstance(data, dict) and data.get("lines")):
        log("   (Google search ke saath nahi hua, bina search try kar raha hoon)", show=False)
        data = parse_json(ask(key, [prompt], json_mode=True, temperature=0.8, timeout=120))
    if not (isinstance(data, dict) and data.get("lines")):
        log("   Gemini script nahi likh paya (limit/internet). Thodi der baad try karo.")
        return None
    lines = []
    for l in data["lines"]:
        t = (l.get("text") if isinstance(l, dict) else str(l)) or ""
        t = re.sub(r"\s+", " ", t).strip()
        if not t: continue
        v = (l.get("visual") if isinstance(l, dict) else "") or ""
        f_ = str((l.get("fx") if isinstance(l, dict) else "") or "").strip().strip("[]")
        if f_ and re.match(r"^(map|label|news|gola|bubble|list)\b", f_, re.I):
            t += f" [{f_}]"                              # v2.15: pro effect marker
        lines.append(t + (f" || {v.strip()}" if v.strip() else ""))
    title = data.get("title_hindi") or []
    if isinstance(title, str): title = [title]
    body = [f"# TOPIC (pehle): {topic}",
            f"# Gemini ne likha – {datetime.datetime.now():%d %b %Y %H:%M}. Kuch badalna ho to yahin badlo.",
            "# '||' ke baad wale English shabd = us line pe kya footage dikhe.", ""]
    if title:
        body.append("TITLE: " + " | ".join(x.strip() for x in title[:2] if x.strip()))
    body += lines
    srcs = data.get("sources") or []
    if srcs:
        body += ["", "# FACT CHECK – ye sources dekh lo:"] + [f"# - {s}" for s in srcs]
    out_path.write_text("\n".join(body) + "\n", encoding="utf-8")
    log(f"   script ready: {len(lines)} lines ✓  (script.txt me save)")
    data["_topic"] = topic
    return _mark_local(data)


def read_topic(path):
    """script.txt me 'TOPIC:' line ho to topic lauta do."""
    try:
        for ln in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            s = ln.strip()
            if s.upper().startswith("TOPIC:"):
                return s.split(":", 1)[1].strip() or None
    except Exception:
        pass
    return None


LONG_INVESTIGATIVE_FRAMEWORKS = [
    {
        "id": "mystery_dossier",
        "name": "Mystery Dossier & Evidence Unfold",
        "beats": "Cold-open shocking incident -> Unanswered question -> 3 verified evidence layers -> Turning point -> Impact on common Indian viewer",
    },
    {
        "id": "timeline_forensics",
        "name": "Date-by-Date Timeline Forensics",
        "beats": "Exact date & location hook -> How it started -> 3 chronological turning points with dates -> Hidden systemic flaw -> Present status",
    },
    {
        "id": "follow_the_money",
        "name": "Follow The Money & Power Breakdown",
        "beats": "Eye-opening rupee/dollar figure hook -> Who benefited -> How the mechanism worked step-by-step -> Real-world fallout -> Takeaway",
    },
    {
        "id": "geopolitics_chessboard",
        "name": "Geopolitics & Strategic Chessboard",
        "beats": "Map/border tension hook -> Historical root -> 3 competing sides/options -> India's strategic stake -> Future outlook",
    },
    {
        "id": "myth_vs_reality",
        "name": "Viral Claim vs Official Data Investigation",
        "beats": "What everyone believes hook -> First crack in the narrative -> Official reports/journals check -> What actually happened -> Key lesson",
    },
]


def _pick_next_long_framework(history_path=None):
    """Rotate across all 5 Nitish/Dhruv documentary frameworks without repeating the last used one."""
    from pathlib import Path as _Path
    hp = _Path(history_path) if history_path else (_Path(__file__).resolve().parent.parent / "seekha" / "long_script_angles.json")
    used = []
    try:
        if hp.exists():
            used = json.loads(hp.read_text(encoding="utf-8")).get("recent", [])
    except Exception:
        used = []
    last_id = used[-1] if used else ""
    recent_set = set(used[-4:])
    chosen = None
    for fw in LONG_INVESTIGATIVE_FRAMEWORKS:
        if fw["id"] not in recent_set:
            chosen = fw
            break
    if not chosen:
        for fw in LONG_INVESTIGATIVE_FRAMEWORKS:
            if fw["id"] != last_id:
                chosen = fw
                break
    chosen = chosen or LONG_INVESTIGATIVE_FRAMEWORKS[0]
    try:
        hp.parent.mkdir(parents=True, exist_ok=True)
        used = (used + [chosen["id"]])[-20:]
        hp.write_text(json.dumps({"recent": used, "last_updated": datetime.datetime.now().isoformat()}, indent=2), encoding="utf-8")
    except Exception:
        pass
    return chosen


def write_long_investigative_script(topic, key, out_path, history_path=None):
    """v6.5: Generate a fresh 5-6 min Nitish Rajput / Dhruv Rathee style Hindi investigative Long script."""
    if not key and not _local_ok():                 # v8.3: key nahi to bhi LOCAL BRAIN likh sakta hai
        log("   LONG_DOC ke liye Gemini key chahiye (api keys.txt me GEMINI=...)")
        return None
    fw = _pick_next_long_framework(history_path=history_path)
    log(f"0) Long investigative script [{fw['id']}]: {topic}")
    long_prompt = f"""You are India's #1 investigative Hindi documentary scriptwriter (Nitish Rajput / Dhruv Rathee standard).
Write a 5 to 6 minute (45 to 58 punchy spoken Hindi lines) documentary script on the TOPIC below.

REQUIRED STORY FRAMEWORK FOR THIS VIDEO (DO NOT USE GENERIC TEMPLATES):
- Angle: {fw['name']} ({fw['id']})
- Structure: {fw['beats']}

STRICT RULES:
- Natural spoken Hindi in Devanagari (conversational, zero robotic shuddh Hindi, zero "दोस्तों/आइए जानते हैं").
- Line 1-4 = High-tension 25-second Hook (exact date/place/fact, curiosity gap, rapid cuts).
- Every single number, date, and claim MUST be real and verified via Google Search — never invent statistics.
- For each line provide "visual" ("subject1 / backup1 ; subject2 / backup2" in 2-4 lowercase English words, OR "AI: <12-18 vivid English words explaining the full-line scene>" ONLY when real camera footage cannot exist) and optional "fx" (map:/label:/news:/gola).
Return ONLY valid JSON:
{{"title_hindi": ["top line 1", "top line 2"],
  "framework": "{fw['id']}",
  "lines": [{{"text": "...", "visual": "...", "fx": ""}}],
  "yt_title": "Compelling Hindi title under 70 chars",
  "yt_description": "4-5 natural Hindi lines summarizing the documentary",
  "hashtags": ["#TheViralGyaan", "#HindiDocumentary"],
  "thumb_text": "2-4 word Hindi thumbnail hook",
  "sources": ["source name - url"]}}

TOPIC: {topic}
"""
    data = parse_json(ask(key, [long_prompt], search=True, temperature=0.75, timeout=150))
    if not (isinstance(data, dict) and data.get("lines")):
        data = parse_json(ask(key, [long_prompt], json_mode=True, temperature=0.75, timeout=150))
    if not (isinstance(data, dict) and data.get("lines")):
        log("   Long investigative script nahi ban payi (Gemini limit/internet).")
        return None
    lines = []
    for l in data["lines"]:
        t = (l.get("text") if isinstance(l, dict) else str(l)) or ""
        t = re.sub(r"\s+", " ", t).strip()
        if not t:
            continue
        v = (l.get("visual") if isinstance(l, dict) else "") or ""
        f_ = str((l.get("fx") if isinstance(l, dict) else "") or "").strip().strip("[]")
        if f_ and re.match(r"^(map|label|news|gola|bubble|list)\b", f_, re.I):
            t += f" [{f_}]"
        lines.append(t + (f" || {v.strip()}" if v.strip() else ""))
    title = data.get("title_hindi") or []
    if isinstance(title, str):
        title = [title]
    body = [
        f"# LONG_DOC ({fw['id']}): {topic}",
        f"# Gemini investigative script - {datetime.datetime.now():%d %b %Y %H:%M}",
        "",
    ]
    if title:
        body.append("TITLE: " + " | ".join(x.strip() for x in title[:2] if x.strip()))
    body += lines
    srcs = data.get("sources") or []
    if srcs:
        body += ["", "# FACT CHECK SOURCES:"] + [f"# - {s}" for s in srcs]
    out_path.write_text("\n".join(body) + "\n", encoding="utf-8")
    log(f"   long script ready [{fw['id']}]: {len(lines)} lines ✓")
    data["_topic"] = topic
    data["_framework"] = fw["id"]
    return _mark_local(data)
