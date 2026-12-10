"""v8.9 ZERO-API GUARD — Gemini / Groq / NVIDIA / Cloudflare sab ka quota khatam ho jaye tab bhi wahi sahi video.

Ye module sirf CPU + OpenCV + regex par chalta hai (koi API key, koi internet nahi). Baaki modules isse sirf
"poochhte" hain; kuch bhi toote to purana raasta chalta rahe (har function fail-safe).

Kya karta hai (style.txt switch ke saath, sab default = haan):
  1. hook_titles()        Hook title SIRF Line 1/2 ke subject se (ISRO jaisa aage ka shabd nahi), shabd par kata,
                          saal dobara nahi.                                               switch: hook_line1_only
  2. line_subjects()      Hindi/Hinglish/English line -> bolne ke kram me alag subjects (person/org/tech/place/
                          concept) — bina AI.                                              switch: zero_api_subjects
  3. fix_beats()          Har beat ka apna locked subject (Kalam + ISRO rocket = 2 alag beat), bare "India" beat
                          ko India Gate nahi.                                              switch: beat_subject_lock
  4. text_heavy()         Photo par pehle se chhapa bada quote/text (Pinterest quote poster) -> 0/10.
                                                                                           switch: quote_photo_reject
  5. meta_reject()        Galat desh landmark (Dubai/Burj Khalifa/New York/Eiffel/London...) + India Gate spam +
                          concept line par ret-phone / polaroid-earth / purani gali.      switch: wrong_country_strict
  6. label_ok()/name_*    Person ka naam SIRF uski verified photo par, aur ek naam ek hi baar. switch: person_label_lock
  7. min_shot()           Koi shot 1.4s se chhota nahi (flash cut band).                  switch: min_shot_14
  8. map_subject()/icon   Map ke upar line ke subject ka clean icon popup.                switch: map_subject_popup
  9. is_concept_beat()    Abstract/modern concept + asli footage < 6.5 -> seedha free AI image chain.
                                                                                           switch: concept_ai_first
"""
import math
import re
import threading
from pathlib import Path

try:
    from common import TOOL, log, read_style
except Exception:                                   # test / standalone
    TOOL = Path(__file__).resolve().parent.parent

    def log(*a, **k):
        pass

    def read_style(p):
        return {}

_ST = {"style": None}
_LOCK = threading.Lock()
_OFF = ("nahi", "no", "off", "0", "false", "band", "n")


# ----------------------------------------------------------------- switches
def _style():
    if _ST["style"] is None:
        try:
            _ST["style"] = dict(read_style(TOOL / "style.txt") or {})
        except Exception:
            _ST["style"] = {}
    return _ST["style"]


def sw(key, style=None, default="haan"):
    """style.txt switch (default haan). style dict mila to wahi, warna style.txt."""
    st = style if isinstance(style, dict) else _style()
    v = st.get(key, default) if st else default
    return str(v if v not in (None, "") else default).strip().lower() not in _OFF


def reset():
    """Nayi video shuru: naam registry + counters saaf."""
    with _LOCK:
        NAMES.clear()
        TEXTS.clear()
        PERSON_USE.clear()
    _ST["style"] = None


# ----------------------------------------------------------------- helpers
_DEV_DIG = str.maketrans("०१२३४५६७८९", "0123456789")
_YEAR = re.compile(r"(?<!\d)(1[5-9]\d\d|20\d\d)(?!\d)")
_TITLES = {"pm", "cm", "shri", "sri", "dr", "mr", "mrs", "ms", "president", "prime", "minister", "chief", "sir",
           "ji", "late", "former", "prof", "professor", "the", "of", "and", "प्रधानमंत्री", "राष्ट्रपति", "श्री", "डॉ",
           "पीएम", "सीएम", "जी", "मंत्री"}


def _low(s):
    return re.sub(r"\s+", " ", str(s or "").translate(_DEV_DIG)).strip().lower()


def name_tokens(s):
    """'PM MODI' / 'Narendra Modi प्रधानमंत्री' -> {'modi', 'narendra'} (pad/title hata ke)."""
    toks = set()
    for t in re.findall(r"[a-z0-9]+|[ऀ-ॿ]+", _low(s)):
        if len(t) >= 3 and t not in _TITLES:
            toks.add(t)
    # Hindi naam -> roman bhi (मोदी == modi)
    for t in list(toks):
        if re.match(r"[ऀ-ॿ]", t):
            r = _HI2EN_NAME.get(t)
            if r:
                toks.add(r)
    return toks


_HI2EN_NAME = {"मोदी": "modi", "नरेंद्र": "narendra", "कलाम": "kalam", "अब्दुल": "abdul", "टाटा": "tata",
               "रतन": "ratan", "अंबानी": "ambani", "मुकेश": "mukesh", "गांधी": "gandhi", "नेहरू": "nehru",
               "धोनी": "dhoni", "कोहली": "kohli", "सचिन": "sachin", "मस्क": "musk", "पिचाई": "pichai",
               "नडेला": "nadella", "नीलेकणी": "nilekani", "अडानी": "adani", "शाह": "shah", "योगी": "yogi"}


# ----------------------------------------------------------------- 2) subject lexicon (zero API)
# (id, kind, regex (hi + hinglish + en), name, [queries], ai prompt, concept?)
# kind: person | org | tech | place | concept | object
_LEX = [
    # --- log
    ("modi", "person", r"मोदी|\bmodi\b", "Narendra Modi", ["Narendra Modi", "PM Narendra Modi speech"], "", False),
    ("kalam", "person", r"कलाम|\bkalam\b", "APJ Abdul Kalam", ["APJ Abdul Kalam", "Dr APJ Abdul Kalam portrait"], "", False),
    ("ratan_tata", "person", r"रतन\s*टाटा|ratan\s+tata", "Ratan Tata", ["Ratan Tata", "Ratan Tata portrait"], "", False),
    ("mukesh", "person", r"मुकेश\s*अंबानी|mukesh\s+ambani", "Mukesh Ambani", ["Mukesh Ambani"], "", False),
    ("gautam_adani", "person", r"गौतम\s*अडानी|gautam\s+adani", "Gautam Adani", ["Gautam Adani"], "", False),
    ("gandhi", "person", r"महात्मा\s*गांधी|गांधी\s*जी|mahatma\s+gandhi", "Mahatma Gandhi", ["Mahatma Gandhi"], "", False),
    ("nehru", "person", r"नेहरू|\bnehru\b", "Jawaharlal Nehru", ["Jawaharlal Nehru"], "", False),
    ("nilekani", "person", r"नीलेकणी|nilekani", "Nandan Nilekani", ["Nandan Nilekani"], "", False),
    ("pichai", "person", r"सुंदर\s*पिचाई|sundar\s+pichai", "Sundar Pichai", ["Sundar Pichai"], "", False),
    ("nadella", "person", r"सत्या\s*नडेला|satya\s+nadella", "Satya Nadella", ["Satya Nadella"], "", False),
    ("musk", "person", r"एलन\s*मस्क|elon\s+musk|\bmusk\b", "Elon Musk", ["Elon Musk"], "", False),
    ("dhoni", "person", r"धोनी|\bdhoni\b", "MS Dhoni", ["MS Dhoni"], "", False),
    ("kohli", "person", r"कोहली|\bkohli\b", "Virat Kohli", ["Virat Kohli"], "", False),
    ("sachin", "person", r"सचिन\s*तेंदुलकर|sachin\s+tendulkar", "Sachin Tendulkar", ["Sachin Tendulkar"], "", False),
    ("vikram_sarabhai", "person", r"विक्रम\s*साराभाई|vikram\s+sarabhai", "Vikram Sarabhai", ["Vikram Sarabhai"], "", False),
    # --- sanstha / brand (asli photo milti hai)
    ("isro", "org", r"इसरो|\bisro\b", "ISRO rocket launch",
     ["ISRO rocket launch", "ISRO PSLV launch Sriharikota", "ISRO GSLV rocket"],
     "ISRO PSLV rocket lifting off from Sriharikota launch pad, bright exhaust plume, documentary photo", False),
    ("chandrayaan", "tech", r"चंद्रयान|chandrayaan", "Chandrayaan mission",
     ["Chandrayaan 3 lander", "Chandrayaan launch"], "Chandrayaan lander on the lunar surface, documentary render", False),
    ("mangalyaan", "tech", r"मंगलयान|mangalyaan", "Mangalyaan Mars Orbiter",
     ["Mangalyaan Mars Orbiter Mission"], "Mars Orbiter spacecraft above red planet, documentary render", False),
    ("npci", "org", r"एनपीसीआई|\bnpci\b", "NPCI UPI", ["NPCI UPI logo", "UPI payment India"], "", True),
    ("jio", "org", r"जियो|\bjio\b", "Jio 4G network", ["Reliance Jio 4G tower", "Jio network India"],
     "telecom 4G tower over an Indian town at dusk, documentary photo", False),
    ("rbi", "org", r"आरबीआई|रिज़र्व\s*बैंक|रिजर्व\s*बैंक|\brbi\b", "Reserve Bank of India",
     ["Reserve Bank of India building Mumbai"], "", False),
    ("big_tech", "concept", r"बड़ी\s*टेक|बड़ी\s*बड़ी\s*टेक|बिग\s*टेक|टेक\s*कंपनि|big\s*tech|tech\s+giants?|tech\s+compan",
     "Big Tech companies", ["big tech company logos", "Google Microsoft Apple Amazon logos", "Silicon Valley tech campus"],
     "glass headquarters of global technology companies, Silicon Valley campus at golden hour, documentary photo", True),
    ("google_pay", "org", r"गूगल\s*पे|google\s*pay|gpay", "Google Pay UPI", ["Google Pay UPI payment phone"], "", True),
    ("phonepe", "org", r"फोनपे|फ़ोनपे|phonepe", "PhonePe UPI", ["PhonePe QR code shop India"], "", True),
    ("paytm", "org", r"पेटीएम|paytm", "Paytm", ["Paytm QR code shop India"], "", True),
    ("aadhaar", "tech", r"आधार\s*कार्ड|आधार|aadhaar|aadhar", "Aadhaar card", ["Aadhaar card India", "Aadhaar biometric scan"],
     "Indian citizen giving fingerprint biometric scan at a government centre, documentary photo", True),
    # --- tech / concept (abstract -> asli kam milti hai -> AI chain)
    ("shopkeeper_upi", "concept", r"(?:छोटे\s*)?दुकानदार|सब्ज़ी\s*वाल|सब्जी\s*वाल|चाय\s*वाल|ठेले|shopkeeper|street\s+vendor|kirana",
     "small Indian shopkeeper UPI QR payment",
     ["Indian shopkeeper UPI QR code payment", "street vendor India QR code scan", "kirana store India digital payment"],
     "small Indian kirana shopkeeper holding a printed UPI QR code while a customer scans it with a smartphone, "
     "warm street market light, documentary photo", True),
    ("upi", "concept", r"यूपीआई|यू\s*पी\s*आई|\bupi\b|डिजिटल\s*पेमेंट|डिजिटल\s*भुगतान|digital\s+payment|qr\s*code|क्यूआर",
     "UPI payment", ["UPI QR code payment smartphone India", "UPI payment scan India shop", "digital payment India phone"],
     "close-up of a smartphone scanning a UPI QR code at an Indian shop counter, crisp screen, documentary photo", True),
    ("data_center", "concept", r"डेटा\s*सेंटर|डाटा\s*सेंटर|data\s*cent(?:er|re)|सर्वर|server\s*room|\bservers?\b",
     "data center servers", ["data center server racks", "server room blue lights", "India data center"],
     "rows of glowing server racks inside a modern data centre, cool blue light, documentary photo", True),
    ("data", "concept", r"डेटा|डाटा|\bdata\b", "data network", ["data network visualization", "data center servers"],
     "abstract glowing fiber-optic data streams over a map of India, clean documentary render", True),
    ("digital_india", "concept", r"डिजिटल\s*इंडिया|digital\s+india", "Digital India",
     ["Digital India campaign", "India smartphone internet users"],
     "people in an Indian town using smartphones and digital services, documentary photo", True),
    ("future_india", "concept", r"फ्यूचरिस्टिक|futuristic|भविष्य\s*का\s*भारत|नया\s*भारत|new\s+india|smart\s*city|स्मार्ट\s*सिटी",
     "futuristic India", ["India smart city skyline", "GIFT City Gujarat", "Mumbai skyline night"],
     "futuristic Indian smart city skyline with metro and solar panels at dusk, GIFT City style, documentary render", True),
    ("internet_4g", "concept", r"4\s*जी|5\s*जी|4g|5g|इंटरनेट|internet|मोबाइल\s*टावर|टावर|tower|नेटवर्क|network",
     "4G internet tower", ["4G mobile tower India village", "telecom tower India", "India mobile internet"],
     "mobile 4G telecom tower standing over an Indian village at sunset, documentary photo", True),
    ("smartphone", "object", r"स्मार्टफोन|स्मार्ट\s*फोन|smartphone|मोबाइल\s*फोन|mobile\s+phone", "smartphone",
     ["Indian person using smartphone", "smartphone screen close up"], "", True),
    ("ai_tech", "concept", r"आर्टिफिशियल\s*इंटेलिजेंस|artificial\s+intelligence|\bai\b|एआई", "artificial intelligence",
     ["artificial intelligence computer chip", "AI data center GPU"],
     "glowing AI computer chip on a circuit board, documentary macro photo", True),
    ("semiconductor", "concept", r"सेमीकंडक्टर|सेमी\s*कंडक्टर|semiconductor|माइक्रोचिप|\bchips?\b|चिप",
     "semiconductor chip", ["semiconductor wafer factory", "microchip close up"],
     "semiconductor wafer and microchips in a clean-room factory, documentary photo", True),
    ("rocket", "object", r"रॉकेट|राकेट|rocket", "rocket launch", ["rocket launch India", "rocket lift off"],
     "rocket lifting off from launch pad, documentary photo", False),
    ("satellite", "object", r"सैटेलाइट|उपग्रह|satellite", "satellite in orbit",
     ["NASA satellite in orbit photo", "ISRO satellite", "satellite orbit earth"],
     "satellite orbiting Earth, documentary render", False),
    ("cash", "object", r"नकद|कैश|\bcash\b|नोट(?:ों)?\b|नोटबंदी|demoneti", "Indian rupee notes",
     ["Indian rupee currency notes", "cash payment India market"], "", False),
    ("bank", "object", r"बैंक(?!ग)|\bbank\b", "Indian bank", ["Indian bank branch", "bank ATM India"], "", False),
    ("village", "place", r"गांव|गाँव|ग्रामीण|village|rural", "Indian village", ["Indian village", "rural India village"], "", False),
    ("farmer", "object", r"किसान|farmer", "Indian farmer", ["Indian farmer field"], "", False),
    ("startup", "concept", r"स्टार्टअप|startup", "Indian startup office", ["Indian startup office team", "Bengaluru startup"],
     "young team working in a modern Bengaluru startup office, documentary photo", True),
    # --- v9.0 FAUJ / YUDDH (zero-API). Pehle army/war ka ek bhi shabd yahan nahi tha -> bina Gemini query =
    #     anuvaad ke pehle 40 akshar ("True story of the historic encount") -> Pixabay se library/fireworks/rocket.
    ("tank", "military", r"टैंक|टैंकों|\btanks?\b", "army tank",
     ["army tank desert", "main battle tank firing", "military tanks convoy"],
     "military battle tanks advancing across open terrain kicking up dust, documentary war photo", False),
    ("hunter_jet", "military", r"हंटर\s*विमान|हॉकर\s*हंटर|hawker\s+hunter|hunter\s+(?:jet|aircraft|plane)s?",
     "Hawker Hunter fighter jet", ["Hawker Hunter jet", "vintage fighter jet flying", "fighter jet airshow"],
     "vintage Hawker Hunter fighter jet flying low over desert, documentary photo", False),
    ("fighter_jet", "military", r"लड़ाकू\s*विमान|लड़ाकू\s*जहाज|फाइटर\s*जेट|वायुसेना|वायु\s*सेना|एयरबेस|एयर\s*फोर्स|"
     r"fighter\s*(?:jet|plane|aircraft)s?|air\s*force|airbase|air\s*strike|बमबारी|bombing",
     "fighter jet", ["fighter jet military", "air force fighter jet flying", "military aircraft runway"],
     "military fighter jet flying low over the battlefield, documentary photo", False),
    ("landmine", "military", r"माइंस|माइन्स|बारूदी\s*सुरंग|लैंडमाइन|land\s*mines?|anti[- ]tank\s+mines?",
     "anti-tank landmine", ["landmine warning sign", "anti tank mine", "minefield warning"],
     "anti-tank landmine half buried in sand, warning sign behind, documentary photo", False),
    ("radio", "military", r"रेडियो|वायरलेस|वॉकी\s*टॉकी|\bradio\b|wireless|walkie", "military radio",
     ["soldier military radio", "army radio communication", "vintage military radio"],
     "army soldier speaking into a field radio handset inside a sandbag bunker, documentary photo", False),
    ("jeep_gun", "military", r"जीप|रिकॉइललेस|रिकॉयललेस|\bjeeps?\b|recoilless", "military jeep",
     ["military jeep", "army jeep mounted gun", "military vehicle desert"],
     "olive-green military jeep with a mounted recoilless gun in the desert, documentary photo", False),
    ("artillery", "military", r"तोप|तोपें|तोपखान|आर्टिलरी|artillery|howitzer|cannon", "artillery gun",
     ["artillery gun firing", "howitzer army", "artillery smoke"],
     "army artillery gun firing with smoke and dust, documentary war photo", False),
    ("bunker", "military", r"बंकर|चौकी|मोर्चे?|पोस्ट\s*पर|bunker|outpost|trench|खाई", "army bunker post",
     ["army bunker sandbags", "military outpost border", "soldiers trench"],
     "soldiers in a sandbag bunker at a remote army border post, documentary photo", False),
    ("martyr", "military", r"शहीद|वीरगति|बलिदान|शहादत|martyr|memorial|स्मारक", "war memorial",
     ["war memorial wreath", "soldier memorial flowers", "army memorial salute"],
     "solemn war memorial with flower wreaths, upturned rifle and helmet, soft light, documentary photo", False),
    ("medal", "military", r"परमवीर\s*चक्र|महावीर\s*चक्र|वीर\s*चक्र|अशोक\s*चक्र|शौर्य\s*चक्र|गैलेंट्री|"
     r"param\s*vir|maha\s*vir\s+chakra|gallantry|military\s+medal", "gallantry medal",
     ["military medal", "gallantry medal ceremony", "medal of honor close up"],
     "military gallantry medal with ribbon on dark velvet, close-up, documentary photo", False),
    ("command_hq", "military", r"मुख्यालय|कमांडर|headquarters|commander", "army command post",
     ["military command center", "army officers map", "soldiers planning map"],
     "army officers studying a war map on a table inside a command tent, documentary photo", False),
    ("firing", "military", r"फायरिंग|फ़ायरिंग|गोलीबारी|गोलियां|गोलियाँ|धमाक|विस्फोट|firing|gunfire|explosion|shelling",
     "battle gunfire", ["soldiers firing rifles", "explosion battlefield", "war smoke fire"],
     "soldiers firing from cover at night with muzzle flashes, documentary war photo", False),
    ("soldiers", "military", r"सैनिक|सैनिकों|जवान|जवानों|फौज|फ़ौज|सेना|आर्मी|रेजिमेंट|ब्रिगेड|इन्फैंट्री|बटालियन|"
     r"\bsoldiers?\b|\barmy\b|\btroops?\b|regiment|brigade|infantry|battalion",
     "army soldiers", ["indian army soldiers", "army soldiers patrol", "soldiers with rifles"],
     "", False),
    ("war", "military", r"युद्ध|जंग|लड़ाई|हमला|हमले|आक्रमण|\bwar\b|battle|attack|invasion", "battlefield",
     ["war battlefield smoke", "soldiers battle", "army war"],
     "smoke-filled battlefield with soldiers advancing, documentary war photo", True),
]
_LEXC = [(i, k, re.compile(p, re.I), n, q, a, c) for i, k, p, n, q, a, c in _LEX]
# ek subject doosre ko "kha" jaata hai (dono ek hi beat ki baat)
_ABSORB = {"isro": ("rocket", "satellite"), "shopkeeper_upi": ("upi", "google_pay", "phonepe", "paytm", "npci", "cash"),
           "data_center": ("data",), "chandrayaan": ("rocket", "isro"), "mangalyaan": ("rocket", "isro"),
           "upi": ("google_pay", "phonepe", "paytm", "npci", "smartphone"), "digital_india": ("internet_4g",),
           "jio": ("internet_4g",), "semiconductor": ("ai_tech",),
           # v9.0 fauj: thos cheez (tank/jet/medal) aam shabd (war/firing/soldiers) ko kha jaati hai
           "tank": ("war", "firing"), "hunter_jet": ("fighter_jet", "war", "firing"), "fighter_jet": ("war", "firing"),
           "landmine": ("war",), "jeep_gun": ("firing", "war"), "artillery": ("firing", "war"),
           "martyr": ("war", "soldiers", "firing"), "medal": ("war", "soldiers", "martyr"),
           "bunker": ("war",), "firing": ("war",), "soldiers": ("war",), "radio": ("war",)}
_PLACES_HI = {"गुजरात": "Gujarat", "बेंगलुरु": "Bengaluru", "बेंगलुरू": "Bengaluru", "बैंगलोर": "Bengaluru",
              "बंगलौर": "Bengaluru", "दिल्ली": "Delhi", "मुंबई": "Mumbai", "कोलकाता": "Kolkata", "चेन्नई": "Chennai",
              "हैदराबाद": "Hyderabad", "पुणे": "Pune", "लद्दाख": "Ladakh", "कश्मीर": "Kashmir", "केरल": "Kerala",
              "राजस्थान": "Rajasthan", "पंजाब": "Punjab", "बिहार": "Bihar", "सिंगापुर": "Singapore", "फ्रांस": "France",
              "यूएई": "United Arab Emirates", "दुबई": "Dubai", "अमेरिका": "United States", "चीन": "China",
              "जापान": "Japan", "श्रीहरिकोटा": "Sriharikota"}
_PLACES_EN = ("gujarat", "bengaluru", "bangalore", "delhi", "mumbai", "kolkata", "chennai", "hyderabad", "pune",
              "ladakh", "kashmir", "kerala", "rajasthan", "punjab", "bihar", "singapore", "france", "uae", "dubai",
              "sriharikota", "japan", "china")
_COUNTRY_BARE = {"india", "bharat", "indian", "hindustan", "भारत", "इंडिया", "हिंदुस्तान", "देश", "country"}


# ----------------------------------------------------------------- v9.0 video-level context (zero API)
# Gemini poori script padh ke samajhta tha "ye 1962 ki barf wali jung hai". Bina API yahi kaam: poori script se
# domain (fauj?), jagah ka mausam (barf / registan) aur daur (1962 / 1971) nikaalo, aur har fauji query + AI prompt
# me jodo. Jis line me koi cheez na mile, wahan bhi topic ka visual (anuvaad ke 40 akshar nahi).
CTX = {"domain": "", "terrain": "", "era": "", "india": False}
_MIL_RX = re.compile(r"सैनिक|जवान|फौज|फ़ौज|सेना|आर्मी|रेजिमेंट|ब्रिगेड|युद्ध|जंग|टैंक|परमवीर|शहीद|मेजर|कैप्टन|"
                     r"लेफ्टिनेंट|कर्नल|सूबेदार|हवलदार|चौकी|बंकर|दुश्मन|\bsoldiers?\b|\barmy\b|\bwar\b|battle|"
                     r"regiment|\btanks?\b|military|troops", re.I)
_TERRAIN = [
    ("snow", re.compile(r"बर्फ|बर्फ़|हिमालय|लद्दाख|सियाचिन|ग्लेशियर|रेजांग|रेज़ांग|कारगिल|गलवान|तवांग|माइनस|"
                        r"\bsnow|ladakh|siachen|glacier|himalaya|rezang|kargil|galwan|tawang|high[- ]altitude", re.I)),
    ("desert", re.compile(r"रेगिस्तान|रेगिस्तानी|थार|राजस्थान|जैसलमेर|लोंगेवाला|बाड़मेर|रेत|\bdesert|thar\b|rajasthan|"
                          r"jaisalmer|longewala|barmer|\bsand\b", re.I)),
    ("jungle", re.compile(r"जंगल|घने\s*जंगल|\bjungle|rainforest", re.I)),
]
_INDIA_RX = re.compile(r"भारत|भारतीय|हिंदुस्तान|इंडिया|india|indian|bharat", re.I)
_TERRAIN_Q = {"snow": "snow mountains", "desert": "desert", "jungle": "jungle"}
_TERRAIN_AI = {
    "snow": "high-altitude Himalayan snow, white-and-grey snow camouflage parkas, frosted helmets, icy mountain ridge",
    "desert": "Thar desert sand dunes, desert khaki combat uniforms",
    "jungle": "dense green jungle, jungle camouflage uniforms",
}


def video_context(line_texts, eng=None):
    """Poori script -> CTX (domain / terrain / era / india). fix_beats har baar pehle ise chalata hai."""
    txt = " \n ".join(str(x or "") for x in list(line_texts or []) + list(eng or []))
    n = max(1, len([x for x in (line_texts or []) if str(x or "").strip()]))
    mil = sum(1 for x in (line_texts or []) if _MIL_RX.search(str(x or "")))
    CTX["domain"] = "military" if (mil >= 2 and mil >= n * 0.25) else ""
    cnt = {k: len(rx.findall(txt)) for k, rx in _TERRAIN}
    best = max(cnt.items(), key=lambda kv: kv[1]) if cnt else ("", 0)
    CTX["terrain"] = best[0] if best[1] >= 1 else ""
    yrs = [int(y) for y in _YEAR.findall(txt.translate(_DEV_DIG))]
    CTX["era"] = str(min(yrs)) if yrs and min(yrs) < 2000 else ""
    CTX["india"] = bool(_INDIA_RX.search(txt))
    return dict(CTX)


def _line_terrain(hi, en):
    t = f"{hi} {en}"
    for k, rx in _TERRAIN:
        if rx.search(t):
            return k
    return CTX.get("terrain") or ""


def military_ai(text_or_name, hi="", en=""):
    """Fauji AI prompt: vardi, helmet, hathiyar + mausam + daur. Positive-only (FLUX negative nahi samajhta)."""
    ter = _line_terrain(hi, en)
    era = CTX.get("era") or ""
    _sd = _side_of(hi, en)
    who = _sd[2].split(" in ")[0] if _sd else "army soldiers"
    era_s = ""
    if era and int(era) < 1990:
        era_s = f", authentic {era[:3]}0s-era military uniforms, steel helmets and vintage rifles"
    return (f"{text_or_name}, {who} in proper military combat uniform with helmets and rifles, disciplined "
            f"professional soldiers{era_s}, {_TERRAIN_AI.get(ter, 'rugged border terrain')}, documentary war photo")


# v9.1 PAKSH (kiski fauj): "पाकिस्तानी टैंक" par Indian Army nahi. (regex, stock naam, AI vardi)
_SIDES = [
    ("pakistan", r"पाकिस्तान|पाक\s*(?:सेना|फौज|फ़ौज|सैनिक|आर्मी)|\bpakistan", "pakistan army",
     "Pakistani Army soldiers in khaki-olive combat uniforms"),
    ("china", r"चीन|चीनी|\bchina\b|chinese|\bpla\b", "chinese army",
     "Chinese PLA soldiers in green padded winter uniforms with fur caps"),
    ("usa", r"अमेरिक|\bus\s+army|american|\busa\b|united states", "us army",
     "US Army soldiers in combat uniforms"),
    ("russia", r"रूस|रूसी|russia|russian|soviet|सोवियत", "russian army", "Russian Army soldiers in combat uniforms"),
    ("ukraine", r"यूक्रेन|ukrain", "ukraine army", "Ukrainian soldiers in combat uniforms"),
    ("israel", r"इज़राइल|इजराइल|israel", "israel army idf", "Israeli IDF soldiers in combat uniforms"),
    ("india", r"भारत|भारतीय|हिंदुस्तान|इंडियन|\bindia|indian", "indian army", "Indian Army soldiers in combat uniforms"),
]
_SIDES_C = [(k, re.compile(rx, re.I), q, a) for k, rx, q, a in _SIDES]
_ACTION_RX = re.compile(r"हमला|हमले|चढ़ाई|घेर|आगे\s*बढ़|पीछे\s*हट|टूट\s*पड़|बमबारी|गोलीबारी|फायरिंग|लड़\s*रहे|मुकाबला|"
                        r"घुसपैठ|कब्ज़ा|कब्जा|तबाह|धमाक|विस्फोट|डूब|जल\s*(?:गया|गई|उठ)|गिर\s*(?:गया|गई|पड़)|भाग\s*(?:गए|खड़े)|"
                        r"बचा(?:या|ने)|attack|advanc|invad|retreat|bomb|fir(?:ed|ing)|fight|clash|destroy|explod|sank|"
                        r"crash|burn|escap|rescu|captur", re.I)
_TIME_RX = [("night", re.compile(r"रात|अंधेर|आधी\s*रात|night|midnight|dark", re.I)),
            ("dawn", re.compile(r"सुबह|भोर|पहली\s*किरण|dawn|morning|sunrise", re.I))]


def sides_in(hi="", en=""):
    """Line me kaun-kaun si fauj/desh (bolne ke kram me)."""
    t = f"{hi} \n {en}"
    out = []
    for k, rx, q, a in _SIDES_C:
        m = rx.search(t)
        if m:
            out.append((m.start(), k, q, a))
    return [(k, q, a) for _p, k, q, a in sorted(out)]


def _side_of(hi, en):
    """Line ka mukhya paksh: videshi fauj ka zikr ho to wahi (bharat default)."""
    sd = sides_in(hi, en)
    if not sd:
        return ("india", "indian army", "Indian Army soldiers in combat uniforms") if CTX.get("india") else None
    for k, q, a in sd:          # 'पाकिस्तानी टैंक' / 'चीनी सेना' – adjective seedha fauj ke saath
        rx = dict((k_, r_) for k_, r_, _q, _a in _SIDES_C)[k]
        if re.search("(?:" + rx.pattern + ")" + r"\S*\s*(?:की\s*)?(?:\S+\s*)?(?:सेना|फौज|फ़ौज|सैनिक|टैंक|आर्मी|ब्रिगेड|विमान|जवान|army|soldiers|tanks?|troops|forces)",
                     f"{hi} {en}", re.I):
            return (k, q, a)
    return sd[0]


def scene_line(hi="", en="", subs=None):
    """Kya ye line ek DRISHYA hai (ghatna/takkar) jo stock me milna mushkil? -> AI pehle."""
    subs = subs if subs is not None else line_subjects(hi, en)
    if any(s_["kind"] in ("person", "org") for s_ in subs):
        return False
    t = f"{hi} {en}"
    two_sides = len({k for k, _q, _a in sides_in(hi, en)}) >= 2
    return bool(_ACTION_RX.search(t) and (two_sides or CTX.get("domain") == "military" or len(subs) >= 2))


def scene_prompt(hi="", en="", subs=None):
    """Poori line se ek saaf, ultra-realistic drishya (zero API). Paksh + cheezein + mausam + samay + daur."""
    subs = subs if subs is not None else line_subjects(hi, en)
    t = f"{hi} {en}"
    parts = []
    sd = sides_in(hi, en)
    if len(sd) == 1 and sd[0][0] != "india" and CTX.get("india") and CTX.get("domain") == "military":
        sd = sd + [("india", "indian army", "Indian Army soldiers in combat uniforms")]   # saamne bharat
    _post = any(s_["id"] == "bunker" for s_ in subs)
    objs = [s_ for s_ in subs if s_.get("kind") in ("military", "object", "tech", "concept")
            and s_["id"] not in ("war", "soldiers", "bunker", "firing")]
    obj_txt = ", ".join(dict.fromkeys(s_["name"] for s_ in objs[:2]))
    if len(sd) >= 2:
        att = _side_of(hi, en) or sd[0]
        oth = next((x for x in sd if x[0] != att[0]), sd[1])
        parts.append(f"{att[2]}{(' with ' + obj_txt) if obj_txt else ''} advancing toward the border")
        parts.append(f"{oth[2]} holding defensive positions behind sandbag bunkers{' of a small border post' if _post else ''}")
    elif sd and CTX.get("domain") == "military":
        parts.append(f"{sd[0][2]}{(' with ' + obj_txt) if obj_txt else ''} in action")
    elif obj_txt:
        parts.append(obj_txt)
    if en and not parts:
        parts.append(re.sub(r"\s+", " ", en).strip(" .")[:160])
    ter = _line_terrain(hi, en)
    if ter:
        parts.append(_TERRAIN_AI.get(ter, ""))
    for nm, rx in _TIME_RX:
        if rx.search(t):
            parts.append("at night, moonlight and muzzle flashes" if nm == "night" else "at first light of dawn")
            break
    era = CTX.get("era") or ""
    if era and int(era) < 1995:
        parts.append(f"authentic {era} era uniforms, weapons and vehicles")
    return ", ".join(p_ for p_ in parts if p_)


def _militarize(sub, hi, en):
    ter = _line_terrain(hi, en)
    tq = _TERRAIN_Q.get(ter, "")
    side = _side_of(hi, en)
    if sub["id"] == "soldiers":
        base = (side[1] + " soldiers") if side else "army soldiers"
        q = ([f"{base} {tq}", f"soldiers {tq}"] if tq else []) + [base, "army soldiers patrol"]
        sub["q"] = list(dict.fromkeys(x.strip() for x in q if x.strip()))[:4]
        sub["name"] = f"{base} {tq}".strip()
    elif tq and sub["id"] in ("tank", "bunker", "firing", "war", "jeep_gun", "artillery"):
        sub["q"] = list(dict.fromkeys([f"{sub['q'][0].split(' desert')[0]} {tq}"] + sub["q"]))[:4]
    if side and side[0] != "india" and sub["id"] in ("tank", "soldiers", "artillery", "fighter_jet", "war", "firing"):
        _era = CTX.get("era") or ""
        _w = {"tank": "tanks", "soldiers": "soldiers", "artillery": "artillery", "fighter_jet": "air force jet",
              "war": "war", "firing": "war"}[sub["id"]]
        sub["q"] = list(dict.fromkeys([f"{side[1]} {_w} {_era}".strip(),
                                       f"{side[1]} {_era}".strip()] + sub["q"]))[:4]
    sub["ai"] = military_ai(sub.get("ai") or sub["name"], hi, en)
    if side and side[0] != "india":
        sub["ai"] = sub["ai"].replace("Indian Army soldiers", side[2].split(" in ")[0])
    return sub


def domain_fallback(hi="", en=""):
    """Line me koi cheez nahi mili, par video fauj ki hai -> topic ka visual (zero API)."""
    if CTX.get("domain") != "military":
        return None
    t = f"{hi} {en}"
    pick = "soldiers"
    if re.search(r"रात|अंधेर|\bnight\b|dark", t, re.I):
        pick = "firing" if re.search(r"फायर|गोली|हमला|attack|fir", t, re.I) else "soldiers"
    for sid, kind, rx, name, qs, ai, conc in _LEXC:
        if sid == pick:
            sub = {"id": sid, "kind": kind, "name": name, "q": list(qs), "ai": ai or "", "concept": bool(conc),
                   "pos": 0, "word": ""}
            return _militarize(sub, hi, en)
    return None


def line_subjects(hi="", en="", max_n=3):
    """Line -> [{'id','kind','name','q','ai','concept','pos','word'}] bolne ke kram me (zero API).
    Hindi lexicon + English entity_rules dono. Duplicates / ek-doosre me ghule subject ek."""
    txt_hi = str(hi or "")
    txt_en = str(en or "")
    both = f"{txt_hi} \n {txt_en}"
    found = {}
    for sid, kind, rx, name, qs, ai, conc in _LEXC:
        m = rx.search(both)
        if m:
            found[sid] = {"id": sid, "kind": kind, "name": name, "q": list(qs), "ai": ai or "", "concept": bool(conc),
                          "pos": m.start(), "word": m.group(0)}
    for big, smalls in _ABSORB.items():
        if big in found:
            for s_ in smalls:
                if s_ in found:
                    found[big]["pos"] = min(found[big]["pos"], found[s_]["pos"])
                    found.pop(s_, None)
    # jagah (Hindi + English)
    for hk, en_nm in _PLACES_HI.items():
        p = txt_hi.find(hk)
        if p >= 0 and en_nm.lower() not in {f["name"].lower() for f in found.values()}:
            found["pl_" + en_nm] = {"id": "pl_" + en_nm, "kind": "place", "name": en_nm,
                                    "q": [f"{en_nm} landmark", f"{en_nm} aerial view"], "ai": "", "concept": False,
                                    "pos": p, "word": hk}
    low_en = txt_en.lower()
    for pe in _PLACES_EN:
        m = re.search(r"\b" + re.escape(pe) + r"\b", low_en)
        if m:
            nm = {"bangalore": "Bengaluru", "uae": "United Arab Emirates"}.get(pe, pe.title())
            if not any(f["name"].lower() == nm.lower() for f in found.values()):
                found["pl_" + nm] = {"id": "pl_" + nm, "kind": "place", "name": nm, "q": [f"{nm} landmark"],
                                     "ai": "", "concept": False, "pos": 5000 + m.start(), "word": pe}
    # Hindi line ke andar likhe English naam (Steve Jobs, Apple) bhi
    runs = re.findall(r"[A-Za-z][A-Za-z0-9.'&+-]*(?:\s+[A-Za-z0-9][A-Za-z0-9.'&+-]*)*", txt_hi)
    if runs and not txt_en:
        txt_en = " , ".join(r_[:1].upper() + r_[1:] for r_ in runs if len(r_) >= 2)
        low_en = txt_en.lower()
    _PROD_RX = re.compile(r"\b(iphone|ipad|macbook|galaxy|pixel|oneplus|redmi|xiaomi|vivo|oppo|realme|nothing\s+phone|"
                          r"playstation|xbox|tesla\s+model|rafale|brahmos|tejas|boeing|airbus)\b", re.I)
    for r_ in runs or []:                            # v9.1: Hindi line me likha product naam poora (iPhone 16 Pro)
        r_ = r_.strip(" .,'")
        if _PROD_RX.search(r_) and len(r_) >= 4:
            found["pr_" + r_.lower()] = {"id": "pr_" + r_.lower(), "kind": "object", "name": r_,
                                         "q": [r_, f"{r_} hands on", f"{r_} official"], "ai": "", "concept": False,
                                         "pos": txt_hi.find(r_), "word": r_}
    # English capitalised naam (offline entity rules) – jo lexicon me nahi
    if txt_en:
        try:
            import entity_rules as _er
            ents = _er.entities(txt_en)
            known = " ".join(f["name"].lower() + " " + f["word"].lower() for f in found.values())
            for kind_, key_ in (("person", "person"), ("org", "org"), ("place", "place"), ("concept", "event")):
                for nm in ents.get(key_) or []:
                    nl = nm.lower()
                    if nl in _COUNTRY_BARE or nl in known or any(t in known for t in name_tokens(nm)):
                        continue
                    pos = low_en.find(nl)
                    _bld = re.search(r"बिल्डिंग|इमारत|मुख्यालय|दफ्तर|ऑफिस|फैक्ट्री|building|headquarter|office|factory",
                                     both, re.I)
                    _prod = re.search(r"\b(iphone|ipad|macbook|galaxy|pixel|oneplus|redmi|xiaomi|vivo|oppo|realme|"
                                      r"nothing\s+phone|playstation|xbox|tesla\s+model|rafale|brahmos|tejas|boeing|"
                                      r"airbus)\b|\b(?:pro|ultra|max|plus|mini|lite|fold|flip)\b|[a-z]\d{2,}", nm, re.I)
                    if _prod:
                        kind_ = "object"                # v9.1: product / model -> asli product photo/video
                    if kind_ == "person" and re.search(r"\b(motors?|rover|ltd|limited|inc|corp|group|industries|bank|"
                                                       r"airlines?|airways|technologies|tech|labs|systems|pharma|"
                                                       r"steel|power|energy|electric|company|co)\b", nm, re.I):
                        kind_ = "org"                   # 'Jaguar Land Rover' insaan nahi, company
                    _old_era = bool(re.search(r"(?<!\d)1[0-8]\d\d(?!\d)", both.translate(_DEV_DIG))) or \
                        bool(CTX.get("era") and int(CTX["era"]) < 1900)
                    if kind_ == "object" and any(nm.lower() in f["name"].lower() or f["name"].lower() in nm.lower()
                                                 for f in found.values() if f.get("kind") == "object"):
                        continue
                    _qq = ([nm, f"{nm} hands on", f"{nm} official"] if kind_ == "object" else
                           [f"{nm} portrait painting", nm] if (kind_ == "person" and _old_era) else
                           [f"{nm} speech", nm, f"{nm} portrait"] if kind_ == "person" else
                           [f"{nm} logo", f"{nm} brand"] + ([f"{nm} headquarters building"] if _bld else [])
                           if kind_ == "org" else [nm])
                    found["er_" + nl] = {"id": "er_" + nl, "kind": kind_, "name": nm,
                                         "q": _qq,
                                         "ai": "", "concept": False, "pos": 5000 + max(0, pos), "word": nm}
        except Exception:
            pass
    for f_ in found.values():                       # v9.0: fauji subject = mausam/daur ke saath query + AI prompt
        if f_.get("kind") == "military":
            _militarize(f_, txt_hi, txt_en)
    for k_ in [k_ for k_, f_ in found.items() if re.search(r"viral\s*gyaan|वायरल\s*ज्ञान", f_.get("name", ""), re.I)]:
        found.pop(k_, None)                         # v9.0: apne channel ka naam subject nahi
    if CTX.get("domain") == "military":
        has_mil = any(f_.get("kind") == "military" for f_ in found.values())
        for k_, f_ in list(found.items()):
            if f_.get("kind") != "place":
                continue
            # 'पंजाब रेजिमेंट' / 'चीनी सेना' / 'Pakistani army' = fauj ki pehchaan, jagah ki photo nahi (naksha alag)
            if has_mil:
                found.pop(k_, None)
                continue
            tq = _TERRAIN_Q.get(_line_terrain(txt_hi, txt_en), "")
            f_["q"] = list(dict.fromkeys([f"{f_['name']} {tq}".strip(), f"{f_['name']} army", f_["name"]]))[:3]
    out = sorted(found.values(), key=lambda f: f["pos"])
    if len(out) > max_n:          # jagah (map/popup sambhalta hai) se pehle asli subject bachao, phir bolne ka kram
        keep = sorted(out, key=lambda f: (f["kind"] == "place", f["pos"]))[:max_n]
        out = sorted(keep, key=lambda f: f["pos"])
    return out[:max_n]


def subject_of_text(txt):
    """Kisi beat / candidate ke text me kaun-se lexicon subject (id set)."""
    s = str(txt or "")
    return {sid for sid, _k, rx, _n, _q, _a, _c in _LEXC if rx.search(s)}


# ----------------------------------------------------------------- 1) hook title
_HOOK_STOP_END = {"ka", "ki", "ke", "ne", "me", "mein", "se", "ko", "par", "aur", "ya", "jo", "ki", "kya", "toh", "to",
                  "bhi", "hi", "ek", "is", "us", "in", "un", "the", "a", "an", "of", "and", "to", "in", "for", "with",
                  "का", "की", "के", "ने", "में", "से", "को", "पर", "और", "या", "जो", "तो", "भी", "ही", "एक", "इस",
                  "उस", "इन", "उन", "साल", "saal"}


def _clean_words(text):
    return [w for w in re.sub(r"[।,!?\"'“”‘’:;()\[\]|]", " ", str(text or "")).split() if w]


_CLAUSE = {"और", "लेकिन", "मगर", "कि", "क्योंकि", "जब", "जबकि", "बल्कि", "but", "and", "because", "when",
           "while", "lekin", "magar", "kyunki", "jabki"}


_FILLER = re.compile(r"(जानते|पता\s*है|सोचिए|सोचो|कल्पना|सुनिए|दोस्तों|यकीन|believe|imagine|know)", re.I)


def _phrase(words, max_w=5, max_c=34, keep_year=True, tw=None):
    """Raw (Devanagari) shabd -> pehla upvaakya, max_w shabd / max_c akshar, shabd par kata, connector se khatam nahi."""
    tw = tw or (lambda w: w)
    ws = [w for w in words if keep_year or not _YEAR.fullmatch(w.translate(_DEV_DIG))]
    for q in range(2, min(6, len(ws) - 3)):              # "क्या आप जानते हैं कि ..." -> asli baat 'कि' ke baad
        if ws[q].lower() in _CLAUSE and _FILLER.search(" ".join(ws[:q])):
            ws = ws[q + 1:]
            break
    for q in range(3, len(ws)):                          # pehla upvaakya (और / कि / लेकिन) – wahin pe kaato
        if ws[q].lower() in _CLAUSE:
            ws = ws[:q]
            break
    if len(ws) > max_w:                                  # lamba vaakya: "1976 में" hatao (saal caption me hai) – poora vaakya bache
        ws2, skip = [], False
        for w in ws:
            if _YEAR.fullmatch(w.translate(_DEV_DIG)):
                skip = True
                continue
            if skip and w.lower() in ("में", "mein", "me", "की", "के", "का", "से", "तक", "in"):
                skip = False
                continue
            skip = False
            ws2.append(w)
        ws = ws2
    while len(ws) > 1 and (ws[0].lower() in _HOOK_STOP_END or tw(ws[0]).lower() in _HOOK_STOP_END):
        ws = ws[1:]
    cut = ws[:max_w]
    while cut and len(" ".join(tw(w) for w in cut)) > max_c:
        cut = cut[:-1]
    while len(cut) > 1 and (cut[-1].lower() in _HOOK_STOP_END or tw(cut[-1]).lower() in _HOOK_STOP_END):
        cut = cut[:-1]
    return " ".join(tw(w) for w in cut)


def _fit(s, n):
    """n akshar ke andar SHABD par kaato (aadha shabd nahi)."""
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    if len(s) <= n:
        return s
    out = ""
    for w in s.split():
        if len((out + " " + w).strip()) > n:
            break
        out = (out + " " + w).strip()
    return out or s[:n]


def hook_titles(lines, title=None, tw=None, badge="VIRAL FACT"):
    """Returns (t1, t2, year_in_hook). t1 <= 28 akshar, t2 <= 66 akshar, dono shabd par kate.
    Title tabhi jab wo Line 1/2 ke subject se mile (warna 'ISRO SPACE HISTORY' jaisa galat title nahi)."""
    tw = tw or (lambda w: w)
    l1 = str(lines[0] if lines else "")
    l2 = str(lines[1] if len(lines) > 1 else "")
    subs = line_subjects(l1) or line_subjects(l2)
    year = ""
    m = _YEAR.search(l1.translate(_DEV_DIG))
    if m:
        year = m.group(1)
    # title Line 1/2 se milta hai?
    t_ok = False
    if title:
        # sirf headline (title[0]) jaanchi jaati hai – wahi hook ke upar dikhti hai
        t0_ = title[0] if isinstance(title, (list, tuple)) else str(title)
        l12 = l1 + " " + l2
        t_sub = subject_of_text(t0_)
        l_sub = subject_of_text(l12)
        if t_sub - l_sub:
            t_ok = False                                  # title me aisa subject (ISRO) jo Line 1/2 me nahi
        else:
            generic = {"bhaarat", "bharat", "india", "duniya", "desh", "kahani", "story", "history", "itihaas", "sach"}
            ttl = {tw(x).lower() for x in _clean_words(t0_) if len(x) >= 3} - generic
            tl = {tw(x).lower() for x in _clean_words(l12)}
            t_ok = bool(t_sub & l_sub) or bool(name_tokens(t0_) & name_tokens(l12) - generic and ttl & tl)
    if title and t_ok:
        t0 = title[0] if isinstance(title, (list, tuple)) else str(title)
        t1 = _fit(" ".join(tw(x) for x in _clean_words(t0)), 28)
        raw2 = title[1] if isinstance(title, (list, tuple)) and len(title) > 1 else l1
        t2 = _fit(_phrase(_clean_words(raw2), 12, 64, tw=tw), 66)
    else:
        if subs:
            names = []
            for s_ in subs[:2]:
                nm = s_["name"] if s_["kind"] in ("person", "org", "place") else _short_concept(s_)
                if nm and nm.lower() not in {n.lower() for n in names}:
                    names.append(nm)
            t1 = _fit(" • ".join(names), 28) or badge
        else:
            t1 = badge
        t2 = _fit(_phrase(_clean_words(l1), 12, 64, tw=tw), 66)
    # saal t1 me nahi (wo t2 / caption me bola ja raha) – dobara saal nahi
    t1 = re.sub(r"\s*\b(1[5-9]\d\d|20\d\d)\b\s*", " ", t1).strip(" •-") or badge
    return t1, t2, year


def _short_concept(s_):
    return {"upi": "UPI", "shopkeeper_upi": "UPI", "data_center": "DATA CENTER", "big_tech": "BIG TECH",
            "digital_india": "DIGITAL INDIA", "future_india": "NEW INDIA", "internet_4g": "4G INTERNET",
            "ai_tech": "AI", "semiconductor": "CHIPS", "data": "DATA", "startup": "STARTUP"}.get(s_["id"], s_["name"])


# ----------------------------------------------------------------- 3) per-beat subject lock
def _beat_txt(b):
    return " ".join([str(b.get("show") or ""), str(b.get("who") or "")] + [str(q) for q in (b.get("q") or [])])


def _beat_hits(b, subs):
    t = _beat_txt(b).lower()
    hit = set()
    ids = subject_of_text(t)
    for k, s_ in enumerate(subs):
        if s_["id"] in ids:
            hit.add(k); continue
        toks = name_tokens(s_["name"])
        if toks and len([x for x in toks if x in t]) >= max(1, min(2, len(toks)) - (1 if s_["kind"] == "person" else 0)):
            hit.add(k)
    return hit


def _is_bare_country(b, main=""):
    q0 = _low((b.get("q") or [""])[0] if b.get("q") else b.get("show"))
    sh = _low(b.get("show"))
    m = _low(main)
    bare = lambda x: x in _COUNTRY_BARE or re.fullmatch(r"(india|bharat)( (map|flag|landmark|aerial view|country))?", x or "")
    return bool(bare(q0) or bare(sh) or (m and m in _COUNTRY_BARE and (q0 == m or sh == m)))


def beat_from_subject(s_, phrase=""):
    person = s_["kind"] == "person"
    ai = s_.get("ai") or (f"{s_['name']}, clean documentary photo, realistic, no text" if not person else "")
    return {"show": s_["name"], "q": list(dict.fromkeys(s_["q"]))[:4], "ai": ai, "phrase": phrase or s_.get("word", ""),
            "real": person or s_["kind"] in ("org", "place"), "type": "person" if person else "footage",
            "place": s_["name"] if s_["kind"] == "place" else "", "who": s_["name"] if person else "",
            "v89_subject": s_["id"], "v89_kind": s_["kind"], "v89_concept": bool(s_.get("concept"))}


def _mark_scene(bs, hi, en, subs, style=None):
    """v9.1: drishya wali line (do fauj / ghatna) -> beat ko 'AI pehle' + poori line se bana prompt. Max 2 beat,
    dono ek hi drishya ke (ek look) – wide, phir kareeb se."""
    if not sw("scene_ai_first", style) or not scene_line(hi, en, subs):
        return
    pr = scene_prompt(hi, en, subs)
    if not pr:
        return
    for j, b in enumerate(bs):
        if not isinstance(b, dict) or b.get("type") in ("person", "map", "explain") or b.get("who"):
            continue
        b["v89_concept"] = True
        b["v89_scene"] = True
        b["ai"] = f"{('wide establishing view', 'closer view of the same scene', 'another angle of the same scene')[j % 3]}, {pr}"


def fix_beats(beats_by_line, line_texts, eng=None, spans=None, main="", fixed=(), style=None, min_shot=1.4):
    """Har line: (a) 2+ subject ho to har subject ka kam se kam 1 apna beat, (b) ek insaan ki >2 beat nahi jab
    doosra subject bhi ho, (c) bare 'India' beat -> line ka asli subject / concept. In-place + returns count."""
    if not sw("beat_subject_lock", style):
        return 0
    changed = 0
    eng = eng or []
    try:
        video_context(line_texts, eng)
    except Exception:
        pass
    for i, bs in list(beats_by_line.items()):
        try:
            if not isinstance(bs, list) or not bs:
                continue
            hi = str(line_texts[i] if i < len(line_texts) else "")
            en = str(eng[i] if i < len(eng) else "")
            subs = line_subjects(hi, en)
            if not subs:
                _df = domain_fallback(hi, en) if sw("domain_fallback", style) else None
                if _df and all(isinstance(b, dict) and not b.get("v89_subject") and not b.get("real")
                               and b.get("type") not in ("map", "explain", "person", "archive") for b in bs):
                    for j in range(len(bs)):          # v9.0: anuvaad ke 40 akshar ki jagah topic ka visual
                        nb = beat_from_subject(_df)
                        if j:
                            nb["ai"] = f"{('close-up detail', 'wide shot', 'another angle')[j % 3]}, {nb['ai']}"
                            nb["q"] = nb["q"][j % len(nb["q"]):] + nb["q"][:j % len(nb["q"])]
                        bs[j] = nb
                    changed += 1
                continue
            k = len(bs)
            # (c) bare country / main=India beat
            for j, b in enumerate(bs):
                if isinstance(b, dict) and _is_bare_country(b, main):
                    hits_all = set().union(*[_beat_hits(x, subs) for x in bs if isinstance(x, dict)])
                    pick = next((s_ for n_, s_ in enumerate(subs) if n_ not in hits_all), subs[j % len(subs)])
                    bs[j] = beat_from_subject(pick)
                    changed += 1
            if len(subs) < 2:
                # zero-API fallback beats (sab ek jaise, show = poori English line) -> subject beat
                if all(isinstance(b, dict) and not _beat_hits(b, subs) and not b.get("v89_subject") for b in bs) \
                        and not any(isinstance(b, dict) and b.get("type") in ("map", "explain") for b in bs):
                    if not any(isinstance(b, dict) and b.get("real") and b.get("type") == "person" for b in bs):
                        for j in range(k):
                            nb = beat_from_subject(subs[0])
                            if j:
                                nb["ai"] = f"{('close-up detail', 'wide shot', 'another angle')[j % 3]}, {nb['ai']}" if nb["ai"] else ""
                            bs[j] = nb
                        changed += 1
                _mark_scene(bs, hi, en, subs, style)
                continue
            # (a) multi-subject: kaun-sa subject kis beat me
            hits = [(_beat_hits(b, subs) if isinstance(b, dict) else set()) for b in bs]
            covered = set().union(*hits) if hits else set()
            missing = [n_ for n_ in range(len(subs)) if n_ not in covered]
            # line kitne beat sambhal sakti hai (har shot >= min_shot)
            dur = None
            try:
                if spans and i < len(spans):
                    dur = float(spans[i][1]) - float(spans[i][0])
            except Exception:
                dur = None
            max_k = max(1, int(dur // min_shot)) if dur else max(k, len(subs))
            while missing and k < min(len(subs), max_k):
                bs.append(beat_from_subject(subs[missing.pop(0)]))
                hits.append({len(subs) + 99})
                k += 1
                changed += 1
            # duplicate-subject beats ko missing subjects do (beat 0 waisa hi rehta hai)
            seen = set()
            for j in range(k):
                hj = hits[j] if j < len(hits) else set()
                prim = min(hj) if hj else None
                if prim is not None and prim in seen and missing:
                    bs[j] = beat_from_subject(subs[missing.pop(0)])
                    changed += 1
                    hits[j] = set()
                elif prim is None and missing and j > 0:
                    bs[j] = beat_from_subject(subs[missing.pop(0)])
                    changed += 1
                if prim is not None:
                    seen.add(prim)
            # (b) ek insaan max 2 beat jab doosra subject bhi ho
            per = {}
            for j, b in enumerate(bs):
                h = _beat_hits(b, subs) if isinstance(b, dict) else set()
                for n_ in h:
                    if subs[n_]["kind"] == "person":
                        per.setdefault(n_, []).append(j)
            others = [n_ for n_ in range(len(subs)) if subs[n_]["kind"] != "person"] or \
                     [n_ for n_ in range(len(subs))]
            for n_, js in per.items():
                if len(js) > 2:
                    alt = [o for o in others if o != n_]
                    for c_, j in enumerate(js[2:]):
                        if alt:
                            bs[j] = beat_from_subject(subs[alt[c_ % len(alt)]])
                            changed += 1
            # bolne ke kram me (subject ka shabd jab aaye)
            def _pos(b):
                sid = b.get("v89_subject") if isinstance(b, dict) else None
                for s_ in subs:
                    if s_["id"] == sid:
                        return s_["pos"]
                h = _beat_hits(b, subs) if isinstance(b, dict) else set()
                return min((subs[n_]["pos"] for n_ in h), default=10 ** 6)
            if CTX.get("domain") == "military" and sw("domain_fallback", style):
                # v9.0: bacha hua bina-subject beat (show = poori anuvaad line) -> line ka pehla fauji subject
                _mil = [s_ for s_ in subs if s_.get("kind") == "military"] or [domain_fallback(hi, en)]
                for j, b in enumerate(bs):
                    if _mil[0] and isinstance(b, dict) and not b.get("v89_subject") and not b.get("real") \
                            and b.get("type") not in ("map", "explain", "person", "archive") and not _beat_hits(b, subs):
                        nb = beat_from_subject(_mil[j % len(_mil)])
                        nb["ai"] = f"{('wide shot', 'close-up detail', 'another angle')[j % 3]}, {nb['ai']}"
                        bs[j] = nb
                        changed += 1
            if any(isinstance(b, dict) and b.get("v89_subject") for b in bs):
                order = sorted(range(len(bs)), key=lambda j_: (_pos(bs[j_]), j_))
                if order != list(range(len(bs))):
                    bs[:] = [bs[j_] for j_ in order]
            _mark_scene(bs, hi, en, subs, style)
            beats_by_line[i] = bs
        except Exception as e:
            log(f"   (v8.9 beat lock line {i + 1} skip: {str(e)[:80]})", show=False)
    if changed:
        log(f"   🔒 v8.9 beat subject lock: {changed} beat sahi subject par lagaye (zero-API)", show=False)
    return changed


def beat_affinity(it, beats, j):
    """Candidate kis beat ka hai? +1.2 = isi beat ka subject, -3.0 = kisi DOOSRE beat ka (Kalam ki photo ISRO beat
    par nahi). 0 = pata nahi."""
    try:
        if not beats or j >= len(beats):
            return 0.0
        blob = " ".join(str(it.get(k_) or "") for k_ in ("entity", "title", "tags", "credit", "_q", "q", "src", "url",
                                                          "label", "vwhy")).lower()
        ids = subject_of_text(blob)
        tokb = name_tokens(blob)

        def _match(b):
            sid = b.get("v89_subject")
            if sid and sid in ids:
                return True
            who = str(b.get("who") or "")
            if who and name_tokens(who) & tokb:
                return True
            return False
        mine = _match(beats[j])
        other = any(_match(b) for n_, b in enumerate(beats) if n_ != j and isinstance(b, dict)
                    and (b.get("v89_subject") or b.get("who")))
        if mine:
            return 1.2
        if other:
            return -3.0
    except Exception:
        pass
    return 0.0


_REENACT_RX = re.compile(
    r"(वर्दी\s*पहनी|पेड़ों\s*के\s*नीचे\s*छुपा|गहरे\s*गड्ढ|परमाणु\s*बम\s*फिट|चकमा\s*देने|"
    r"underground\s+shaft|nuclear\s+device\s+assembly|secretly\s+assembled|camouflag)",
    re.I,
)


def is_concept_beat(b, line=""):
    if not isinstance(b, dict):
        return False
    if b.get("v89_concept"):
        return True
    if b.get("type") == "person":
        return False
    if _REENACT_RX.search(str(line or "") + " " + _beat_txt(b)):
        return True
    return any(s_["concept"] for s_ in line_subjects(_beat_txt(b))) or \
        (not b.get("who") and any(s_["concept"] for s_ in line_subjects(line)) and len(line_subjects(line)) == 1)


# ----------------------------------------------------------------- 4) quote / text-heavy photo
_TEXT_OK_CTX = re.compile(r"(अखबार|अख़बार|हेडलाइन|खबर|ख़बर|रिपोर्ट|दस्तावेज|दस्तावेज़|ट्वीट|पोस्टर|बोर्ड|लिखा|नारा|"
                          r"newspaper|headline|report|document|tweet|poster|banner|sign|quote|letter|text)", re.I)


def text_heavy(img, line="", strict=False):
    """Photo par bada chhapa text/quote? Returns (bool, score_0_1, why). PIL.Image / np.ndarray / path chalega.
    OpenCV: MSER akshar + gradient-close text bands. Imaarat ki khidkiyan (ek jaisi chaukor) alag pehchaani jaati hain."""
    try:
        import cv2
        import numpy as np
        if isinstance(img, (str, Path)):
            arr = cv2.imread(str(img))
            if arr is None:
                return False, 0.0, "read fail"
            g = cv2.cvtColor(arr, cv2.COLOR_BGR2GRAY)
        else:
            a = np.asarray(img.convert("RGB") if hasattr(img, "convert") else img)
            g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY) if a.ndim == 3 else a
        h0, w0 = g.shape[:2]
        if w0 < 32 or h0 < 32:
            return False, 0.0, "tiny"
        W = 480
        g = cv2.resize(g, (W, max(32, int(h0 * W / w0))), interpolation=cv2.INTER_AREA)
        H = g.shape[0]
        # A) akshar / shabd jaise MSER blobs (stroke wale text me poora shabd ek blob) – nested duplicate hata ke
        boxes_all = []
        try:                                         # (1) MSER (dono rang)
            mser = cv2.MSER_create(delta=3, max_variation=0.5)
            mser.setMinArea(14); mser.setMaxArea(int(W * H * 0.02))
        except Exception:
            mser = cv2.MSER_create()
        if strict:                                   # MSER sirf strict me (ghaas/bajri jaisi texture me jhootha text)
            _r, bxs = mser.detectRegions(g)
            boxes_all.extend([tuple(int(v) for v in bx) for bx in (bxs if bxs is not None else [])])
        # (2) chhapa text aksar shuddh safed / kaala / peela -> seedhe connected components
        masks = [(g >= 228), (g <= 28)]
        if not isinstance(img, (str, Path)):
            pass
        try:
            col = cv2.resize(arr if isinstance(img, (str, Path)) else
                             cv2.cvtColor(np.asarray(img.convert("RGB") if hasattr(img, "convert") else img), cv2.COLOR_RGB2BGR),
                             (W, H), interpolation=cv2.INTER_AREA)
            hsv = cv2.cvtColor(col, cv2.COLOR_BGR2HSV)
            masks.append((hsv[..., 0] >= 18) & (hsv[..., 0] <= 34) & (hsv[..., 1] >= 150) & (hsv[..., 2] >= 200))
        except Exception:
            pass
        masks += [(g >= 215), (g <= 45)]            # JPEG / chhoti photo me patla stroke dhundhla ho jaata hai
        _k2 = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
        for mk in masks:
            mk8 = mk.astype(np.uint8) * 255
            if cv2.countNonZero(mk8) > W * H * 0.6:
                continue
            mk8 = cv2.morphologyEx(mk8, cv2.MORPH_CLOSE, _k2)
            n_, _lab, st_, _c = cv2.connectedComponentsWithStats(mk8, connectivity=8)
            for (x, y, w, h, ar) in st_[1:]:
                if ar >= 10 and ar <= 0.85 * w * h:   # bhara chaukor (patch) nahi, akshar
                    if 7 <= h <= H * 0.12 and float(g[y:y + h, x:x + w].std()) < 30.0:
                        continue                         # sapaat andhere/ujaale ka noise-daana (akshar ke charon or contrast hota hai)
                    boxes_all.append((int(x), int(y), int(w), int(h)))
        seen_b, chars = set(), []
        for (x, y, w, h) in boxes_all:
            if not (7 <= h <= H * 0.12 and 2 <= w <= W * 0.6 and 0.10 <= w / max(1, h) <= 10.0):
                continue
            key = (x // 4, y // 4, w // 4, h // 4)
            if key in seen_b:
                continue
            seen_b.add(key)
            chars.append((x, y, w, h))
        # B) blobs -> lines (vertical band overlap + paas-paas; tukde-tukde akshar bhi ek line me)
        chars.sort(key=lambda c: (c[0], -c[3]))
        lines_ = []          # [x0, x1, top, bot, n, cover]
        for (x, y, w, h) in chars:
            best = None
            for L in lines_:
                band = L[3] - L[2]
                ov = min(y + h, L[3]) - max(y, L[2])
                gap = x - L[1]
                if ov >= 0.5 * min(h, band) and 0.3 * band <= h <= 1.6 * band and -0.5 * band <= gap <= 1.8 * band:
                    best = L
                    break
            if best is None:
                lines_.append([x, x + w, y, y + h, 1, float(w), [w]])
            else:
                best[6].append(w)
                if x + w > best[1]:
                    best[5] += min(w, x + w - best[1])
                best[1] = max(best[1], x + w); best[4] += 1
                if h >= 0.8 * (best[3] - best[2]):          # sirf poore akshar se band badhe
                    best[2] = min(best[2], y); best[3] = max(best[3], y + h)
        def _cv(ws):
            m_ = sum(ws) / max(1, len(ws))
            return (sum((v - m_) ** 2 for v in ws) / max(1, len(ws))) ** 0.5 / max(1.0, m_)
        # khidkiyan / server rack / tiles = ek jaisi chaukor; akshar = alag-alag chaudai (i, m, w)
        lines_ = [[x0, x1, (t + b_) / 2.0, float(b_ - t), n, cv] for x0, x1, t, b_, n, cv, ws in lines_ if _cv(ws) >= 0.16]
        good = []
        for x0, x1, cy, hh, n, cover in lines_:
            wl = x1 - x0
            if n < 3 or wl < W * 0.22 or wl / max(1.0, hh) < 4.0:
                continue
            if cover / max(1.0, wl) < 0.40:              # shabd ghane hon (khidki/railing ke beech khaali)
                continue
            good.append((x0, cy, wl, hh, n))
        # ek hi line do baar (andar + bahar ki MSER / ulta rang) -> ek
        good.sort(key=lambda g_: g_[1])
        merged = []
        for g_ in good:
            if merged and abs(g_[1] - merged[-1][1]) < 0.5 * g_[3]:
                if g_[2] > merged[-1][2]:
                    merged[-1] = g_
                continue
            merged.append(g_)
        # C) chhapa text = ek ke neeche ek line (barabar doori, barabar size) – quote poster ki pehchaan
        best_run, run = [], []
        for g_ in merged:
            if run:
                p_ = run[-1]
                dy = g_[1] - p_[1]
                if 0.6 * min(p_[3], g_[3]) <= dy <= 1.8 * (p_[3] + g_[3]) / 2.0 and 0.5 <= g_[3] / p_[3] <= 2.0:
                    run.append(g_)
                else:
                    run = [g_]
            else:
                run = [g_]
            if len(run) > len(best_run):
                best_run = list(run)
        n_lines = len(best_run)
        area = sum(wl * hh * 1.25 for x0, cy, wl, hh, n in best_run) / float(W * H)
        score = min(1.0, n_lines / 5.0 * 0.6 + min(1.0, area / 0.10) * 0.4)
        thr = 2 if strict else 3
        def _aligned(run_, tol):
            if len(run_) < 2:
                return False
            lefts = sorted(r_[0] for r_ in run_)
            cents = sorted(r_[0] + r_[2] / 2.0 for r_ in run_)
            need = max(2, int(math.ceil(len(run_) * 0.6)))

            def _best(vals):
                return max(sum(1 for v in vals if abs(v - c) <= tol * W) for c in vals)
            return _best(lefts) >= need or _best(cents) >= need
        heavy = (n_lines >= thr and area >= (0.02 if strict else 0.025) and _aligned(best_run, 0.10)) or \
                (n_lines >= 2 and area >= 0.05 and all(r_[4] >= 10 for r_ in best_run) and _aligned(best_run, 0.06))
        if heavy and line and _TEXT_OK_CTX.search(str(line)) and not strict:
            return False, round(score, 3), f"text ok for line ({n_lines} lines)"
        return bool(heavy), round(score, 3), f"{n_lines} text lines, {area * 100:.1f}% area"
    except Exception as e:
        return False, 0.0, f"err {str(e)[:40]}"


# ----------------------------------------------------------------- 5) galat desh / spam / concept junk
_FOREIGN = {
    # pehchaan (metadata me) : jis shabd se line me iski baat maani jaye
    "dubai": r"dubai|दुबई|uae|यूएई|emirates|अमीरात",
    "burj khalifa": r"burj|बुर्ज|dubai|दुबई",
    "abu dhabi": r"abu dhabi|अबू धाबी|uae|यूएई",
    "new york": r"new york|न्यूयॉर्क|न्यू यॉर्क|america|अमेरिका|usa",
    "manhattan": r"new york|न्यूयॉर्क|america|अमेरिका|manhattan",
    "times square": r"new york|न्यूयॉर्क|times square",
    "statue of liberty": r"liberty|america|अमेरिका|usa|new york",
    "eiffel": r"eiffel|एफिल|paris|पेरिस|france|फ्रांस",
    "paris": r"paris|पेरिस|france|फ्रांस",
    "london": r"london|लंदन|britain|ब्रिटेन|england|इंग्लैंड|uk\b",
    "big ben": r"london|लंदन|britain|ब्रिटेन|england",
    "germany": r"german|जर्मन",
    "berlin": r"berlin|बर्लिन|german|जर्मन",
    "thailand": r"thai|थाई",
    "bangkok": r"bangkok|बैंकॉक|thai|थाई",
    "singapore": r"singapore|सिंगापुर",
    "marina bay": r"singapore|सिंगापुर",
    "shanghai": r"shanghai|शंघाई|china|चीन",
    "hong kong": r"hong kong|हांगकांग|china|चीन",
    "tokyo": r"tokyo|टोक्यो|japan|जापान",
    "las vegas": r"vegas|america|अमेरिका",
    "san francisco": r"san francisco|silicon valley|america|अमेरिका|big tech|टेक",
    "chicago": r"chicago|america|अमेरिका",
    "toronto": r"toronto|canada|कनाडा",
    "sydney": r"sydney|australia|ऑस्ट्रेलिया",
    "moscow": r"moscow|मॉस्को|russia|रूस",
    "doha": r"doha|qatar|कतर",
    "riyadh": r"riyadh|saudi|सऊदी",
}
_INDIA_CTX = re.compile(r"(भारत|इंडिया|हिंदुस्तान|देश|india|bharat|indian|भारतीय|गुजरात|दिल्ली|मुंबई|बेंगलुरु|यूपीआई|"
                        r"upi|इसरो|isro|मोदी|modi|रुपये|₹|गांव|गाँव|दुकानदार)", re.I)
_CONCEPT_JUNK = [
    # (photo me ye ho, line me iska zikr na ho, line concept/modern ho) -> reject
    (r"\b(sand|desert|dune|dunes|beach|seashore|shore)\b", r"(रेत|रेगिस्तान|बीच|समुद्र|तट|sand|desert|beach|sea)"),
    (r"\b(polaroid|instant photo|globe|planet earth|earth from space|world globe)\b",
     r"(पृथ्वी|धरती|ग्लोब|अंतरिक्ष|planet|earth|globe|space|polaroid)"),
    (r"\b(old street|alley|bazaar street|street scene|store ?front|rama store|old shop|vintage shop|old town)\b",
     r"(गली|पुरान|बाज़ार|बाजार|old|street|history|इतिहास)"),
    (r"\b(sunset|sunrise)\b.*\b(phone|smartphone|mobile)\b|\b(phone|smartphone|mobile)\b.*\b(sunset|sunrise)\b",
     r"(सूर्यास्त|सूरज|sunset|sunrise|शाम)"),
]
_LANDMARK_SPAM = {"india gate": r"(इंडिया\s*गेट|india\s*gate|दिल्ली|delhi|शहीद|martyr|war memorial|राजपथ|कर्तव्य)",
                  "taj mahal": r"(ताज|taj|आगरा|agra|मुगल|mughal|शाहजहां|shah\s*jahan)",
                  "gateway of india": r"(गेटवे|gateway|मुंबई|mumbai)"}
_MODERN_LINE = re.compile(r"(यूपीआई|upi|डिजिटल|digital|टेक|tech|डेटा|data|इंटरनेट|internet|4जी|5जी|4g|5g|ऐप|app|"
                          r"फ्यूचर|futur|स्मार्ट|smart|ऑनलाइन|online|पेमेंट|payment|कंपनी|compan|ai\b|एआई|स्टार्टअप|startup|"
                          r"रास्ता\s*दिखा|दुनिया\s*को)", re.I)


_JUNK_MIL = ("library", "books", "fireworks", "firework", "flower", "flowers", "robot", "airshow", "air-show", "air show",
             "reno", "red-baron", "aerobatic", "space-shuttle", "astronomy", "astrophotography", "galaxy",
             "festival", "festive", "celebration", "bonfire", "campfire", "tourism", "tourist", "wedding", "fashion",
             "reenactment", "toy", "lego", "airsoft", "paintball", "costume", "halloween", "ireland", "dublin",
             "remembrance-day", "poppy", "ww1", "ww2", "world-war", "nazi", "wehrmacht", "golden-temple", "sikh",
             "woman-robot", "rocket-launch")


_GLOBAL_JUNK_META = (
    "girl-india", "woman-robot", "rickshaw", "city-traffic", "traffic-jam",
    "doktorkleinmusic", "ipomoea", "list of people", "list of ",
    "astrophotography", "astro-", "wedding", "fashion", "makeup",
    "red-baron", "reno-airshow", "ireland-library", "golden-temple",
)
_FOREIGN_MIL_META = (
    "u.s. air force", "us air force", "u.s. army", "us army", "airman 1st class",
    "russian ministry", "russian army", "ukrainian", "pentagon", "uss-",
)
_FOREIGN_MIL_LINE = re.compile(r"(america|usa|u\.s\.|अमेरिका|russia|रूस|ukraine|यूक्रेन)", re.I)


def subject_meta_reject(it, line_text, beats=None, style=None):
    """v9.17: Har category me off-topic / wrong-subject metadata reject (add-only)."""
    if not sw("strict_subject_meta", style, "haan") or not isinstance(it, dict):
        return ""
    meta = " ".join(str(it.get(k_) or "") for k_ in ("entity", "title", "tags", "credit", "url", "_q", "q", "label")).strip()
    l = str(line_text or "")
    if not meta or not l:
        return ""
    mr = meta_reject(meta, l, style)
    if mr:
        return mr
    m = _low(meta)
    ll = l.lower()
    for w in _GLOBAL_JUNK_META:
        if w in m and w.replace("-", " ") not in ll and w not in ll:
            return f"offtopic_meta({w})"
    if (CTX.get("domain") == "military" or _INDIA_CTX.search(l) or re.search(r"(पाकिस्तान|pakistan|सेना|सैनिक|टैंक|युद्ध|जंग|army|tank|war)", l, re.I)) and not _FOREIGN_MIL_LINE.search(l):
        for w in _FOREIGN_MIL_META:
            if w in m:
                return f"foreign_mil({w})"
    src = str(it.get("src") or "").lower()
    if any(k in src for k in ("wikimedia", "wikipedia", "real photo", "entity")) and "cloud flux" not in src:
        try:
            m_ids = subject_of_text(meta)
            l_ids = subject_of_text(l)
            b_ids = set()
            for b in (beats or []):
                if isinstance(b, dict):
                    if b.get("v89_subject"):
                        b_ids.add(b["v89_subject"])
                    b_ids |= subject_of_text(_beat_txt(b))
            allowed = l_ids | b_ids
            if m_ids and not (m_ids & allowed):
                return "wrong_subject(" + ",".join(sorted(m_ids)[:2]) + ")"
        except Exception:
            pass
    return ""


def meta_reject(meta_text, line_text, style=None):
    """'' = theek; warna wajah. Candidate metadata (title/tags/url/credit) vs line (Hindi + English)."""
    if not sw("wrong_country_strict", style):
        return ""
    m = _low(meta_text)
    l = str(line_text or "")
    ll = l.lower()
    if not m or not l:
        return ""
    india_line = bool(_INDIA_CTX.search(l))
    if CTX.get("domain") == "military" and sw("military_junk_block", style):
        # v9.0: fauji video – Pixabay ke 'ireland-library-books', 'fireworks', 'reno-airshow', 'red-baron',
        # 'space-shuttle', 'golden-temple', 'jaisalmer-fort-tourism' jaise photo (line me zikr na ho to) reject
        for w in _JUNK_MIL:
            if re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", m) and w.replace("-", " ") not in ll and w not in ll:
                return f"military_junk({w})"
    for k, ctx in _FOREIGN.items():
        if re.search(r"\b" + re.escape(k) + r"\b", m) and not re.search(ctx, ll, re.I):
            if india_line or k in ("burj khalifa", "dubai", "eiffel", "new york", "london", "germany", "thailand"):
                return f"wrong_country({k})"
    for k, ctx in _LANDMARK_SPAM.items():
        if k in m and not re.search(ctx, ll, re.I):
            return f"landmark_spam({k})"
    if _MODERN_LINE.search(l):
        for pat, ctx in _CONCEPT_JUNK:
            if re.search(pat, m) and not re.search(ctx, ll, re.I):
                return "concept_junk(" + re.search(pat, m).group(0)[:20] + ")"
    return ""


# ----------------------------------------------------------------- 6) naam / label lock
NAMES = []          # [(token_set, text)] jo naam screen par aa chuke
TEXTS = []
PERSON_USE = {}


def mark_name(txt):
    t = name_tokens(txt)
    if t:
        with _LOCK:
            NAMES.append((t, str(txt)))


def name_seen(txt):
    t = name_tokens(txt)
    if not t:
        return False
    with _LOCK:
        return any(t & nt for nt, _ in NAMES)


def looks_person(label, who=""):
    lab = str(label or "")
    if not lab:
        return False
    if any(s_["kind"] == "person" for s_ in line_subjects(lab, lab)):
        return True
    if who and name_tokens(who) & name_tokens(lab):
        return True
    try:
        import entity_rules as _er
        e = _er.entities(lab.title())
        return bool(e.get("person"))
    except Exception:
        return False


def verified_person_shot(it, label):
    """Kya ye shot sach me usi insaan ki verified photo hai? (entity / wiki / face / hero + naam milta ho)"""
    if not isinstance(it, dict):
        return False
    lt = name_tokens(label)
    ent = str(it.get("entity") or it.get("who") or "")
    src = str(it.get("src") or "").lower() + " " + str(it.get("credit") or "").lower()
    if ent and lt & name_tokens(ent):
        return True
    if (it.get("hero") or it.get("_real_subject") or it.get("_person_match") or "wiki" in src) and \
            lt & name_tokens(" ".join(str(it.get(k) or "") for k in ("title", "credit", "url", "path", "vwhy", "_q"))):
        return True
    return False


def label_ok(label, it, who="", style=None):
    """Label (e.g. 'PM MODI') is shot par lag sakta hai?  False = mat lagao."""
    if not label:
        return False
    if sw("person_label_lock", style):
        if looks_person(label, who) and not verified_person_shot(it, label):
            return False
    if sw("ek_naam_ek_baar", style) and name_seen(label):
        return False
    return True


# ----------------------------------------------------------------- 7) min shot / timing
def min_shot(pts, items, min_dur=1.4, style=None):
    """pts (k+1 cut times) me koi tukda min_dur se chhota ho to pados se jodo. Duplicate-subject wala item pehle
    hatta hai (alag subject bacha rahe). Returns (pts, items, k)."""
    try:
        if not sw("min_shot_14", style) or not pts or len(pts) < 3:
            return pts, items, max(1, len(pts) - 1)
        pts = list(pts); items = list(items or [])
        def _key(x):
            if not isinstance(x, dict):
                return None
            if x.get("v89_subject") or x.get("entity"):
                return x.get("v89_subject") or x.get("entity")
            if x.get("part") is not None:
                return ("part", x.get("part"))
            return str(x.get("path"))
        guard = 0
        while len(pts) > 2 and guard < 20:
            guard += 1
            segs = [pts[q + 1] - pts[q] for q in range(len(pts) - 1)]
            short = [q for q, s in enumerate(segs) if s < min_dur - 1e-6]
            if not short:
                break
            q = min(short, key=lambda x: segs[x])
            # q ko pados (q-1 ya q+1) se jodo – jo item duplicate ho wahi hate
            k = len(segs)
            cands = []
            if q > 0:
                cands.append(("left", q))       # boundary pts[q] hatao -> item q hata
            if q < k - 1:
                cands.append(("right", q + 1))  # boundary pts[q+1] hatao -> item q+1 hata
            def _cost(c):
                _, b = c
                drop = b if b < len(items) else None
                if drop is None:
                    return 0
                kd = _key(items[drop])
                rest = [_key(items[z]) for z in range(min(len(items), k)) if z != drop]
                return 0 if kd in rest else 1
            side, b = min(cands, key=lambda c: (_cost(c), segs[c[1] - 1] + segs[c[1]]))
            del pts[b]
            if b < len(items):
                del items[b]
        return pts, items, len(pts) - 1
    except Exception:
        return pts, items, max(1, len(pts) - 1)


# ----------------------------------------------------------------- 8) map subject popup
_MAP_SUB = [
    (r"यूपीआई|upi|डिजिटल\s*पेमेंट|digital\s+payment|क्यूआर|qr", "DIGITAL PAYMENT • UPI", "upi"),
    (r"4\s*जी|5\s*जी|4g|5g|इंटरनेट|internet|टावर|tower|नेटवर्क|network", "INTERNET • 4G/5G", "tower"),
    (r"डेटा|डाटा|data|सर्वर|server", "DATA HUB", "data"),
    (r"इसरो|isro|चंद्रयान|chandrayaan|गगनयान|gaganyaan", "ISRO • SPACE", "rocket"),
    (r"मोदी|modi", "NARENDRA MODI", "person"),
    (r"राफेल|rafale|सेना|army|फौज", "DEFENCE", "shield"),
    (r"स्टार्टअप|startup|आईटी|\bit\b|टेक|tech", "TECH HUB", "chip"),
    (r"किसान|farmer|खेती|फसल", "FARMERS", "leaf"),
]


def map_subject(line):
    """Line -> (label, icon_kind) ya ('', '')."""
    s = str(line or "")
    for rx, lab, ic in _MAP_SUB:
        if re.search(rx, s, re.I):
            return lab, ic
    return "", ""


def make_icon(kind, out, size=360, acc=(250, 204, 21)):
    """Offline clean icon badge (PIL) – map popup ke liye. Returns path ya None."""
    try:
        from PIL import Image, ImageDraw
        S = size
        im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([4, 4, S - 4, S - 4], fill=(14, 20, 34, 255), outline=acc + (255,), width=max(4, S // 40))
        c = S / 2
        w = max(6, S // 28)
        A = acc + (255,)
        Wt = (240, 244, 250, 255)
        if kind == "tower":
            d.line([(c, S * 0.24), (c - S * 0.16, S * 0.76)], fill=Wt, width=w)
            d.line([(c, S * 0.24), (c + S * 0.16, S * 0.76)], fill=Wt, width=w)
            for yy in (0.44, 0.60):
                d.line([(c - S * 0.16 * (yy - 0.24) / 0.52, S * yy), (c + S * 0.16 * (yy - 0.24) / 0.52, S * yy)], fill=Wt, width=w // 2)
            for r in (0.10, 0.17):
                d.arc([c - S * r, S * 0.24 - S * r, c + S * r, S * 0.24 + S * r], 200, 340, fill=A, width=w // 2 + 1)
        elif kind == "upi":
            d.rounded_rectangle([c - S * 0.15, S * 0.20, c + S * 0.15, S * 0.80], radius=S // 20, outline=Wt, width=w)
            q = S * 0.05
            for gx in range(3):
                for gy in range(3):
                    if (gx + gy) % 2 == 0 or (gx, gy) == (1, 1):
                        x0 = c - S * 0.09 + gx * q * 1.25; y0 = S * 0.34 + gy * q * 1.25
                        d.rectangle([x0, y0, x0 + q, y0 + q], fill=A)
            d.ellipse([c - S * 0.025, S * 0.71, c + S * 0.025, S * 0.76], fill=Wt)
        elif kind == "data":
            for k_ in range(3):
                y0 = S * (0.27 + k_ * 0.16)
                d.rounded_rectangle([c - S * 0.22, y0, c + S * 0.22, y0 + S * 0.12], radius=S // 40, outline=Wt, width=w // 2 + 1)
                d.ellipse([c + S * 0.13, y0 + S * 0.04, c + S * 0.17, y0 + S * 0.08], fill=A)
        elif kind == "rocket":
            d.polygon([(c, S * 0.18), (c + S * 0.09, S * 0.36), (c + S * 0.09, S * 0.64), (c - S * 0.09, S * 0.64),
                       (c - S * 0.09, S * 0.36)], fill=Wt)
            d.polygon([(c - S * 0.09, S * 0.54), (c - S * 0.18, S * 0.70), (c - S * 0.09, S * 0.66)], fill=A)
            d.polygon([(c + S * 0.09, S * 0.54), (c + S * 0.18, S * 0.70), (c + S * 0.09, S * 0.66)], fill=A)
            d.polygon([(c - S * 0.06, S * 0.66), (c, S * 0.84), (c + S * 0.06, S * 0.66)], fill=(255, 140, 40, 255))
        elif kind == "shield":
            d.polygon([(c, S * 0.20), (c + S * 0.22, S * 0.30), (c + S * 0.18, S * 0.60), (c, S * 0.80),
                       (c - S * 0.18, S * 0.60), (c - S * 0.22, S * 0.30)], outline=Wt, width=w)
            d.line([(c, S * 0.32), (c, S * 0.66)], fill=A, width=w)
        elif kind == "chip":
            d.rounded_rectangle([c - S * 0.16, c - S * 0.16, c + S * 0.16, c + S * 0.16], radius=S // 30, outline=Wt, width=w)
            d.rectangle([c - S * 0.07, c - S * 0.07, c + S * 0.07, c + S * 0.07], fill=A)
            for k_ in range(-2, 3):
                o = k_ * S * 0.06
                for (x0, y0, x1, y1) in ((c + o, c - S * 0.16, c + o, c - S * 0.24), (c + o, c + S * 0.16, c + o, c + S * 0.24),
                                         (c - S * 0.16, c + o, c - S * 0.24, c + o), (c + S * 0.16, c + o, c + S * 0.24, c + o)):
                    d.line([(x0, y0), (x1, y1)], fill=Wt, width=w // 2 + 1)
        elif kind == "leaf":
            d.ellipse([c - S * 0.12, S * 0.24, c + S * 0.12, S * 0.70], outline=Wt, width=w)
            d.line([(c, S * 0.30), (c, S * 0.80)], fill=A, width=w)
        else:   # person
            d.ellipse([c - S * 0.10, S * 0.22, c + S * 0.10, S * 0.42], fill=Wt)
            d.pieslice([c - S * 0.22, S * 0.46, c + S * 0.22, S * 0.90], 180, 360, fill=Wt)
        out = Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        im.save(out)
        return out
    except Exception:
        return None


# ----------------------------------------------------------------- 9) multi_route chhote desh (pin)
SMALL_COUNTRIES = {   # world_map.json me polygon nahi -> lat/lon pin
    "Singapore": (1.35, 103.82), "Bahrain": (26.07, 50.56), "Maldives": (3.20, 73.22), "Hong Kong": (22.32, 114.17),
    "Mauritius": (-20.35, 57.55), "Malta": (35.94, 14.38), "Monaco": (43.74, 7.42), "Qatar": (25.35, 51.18),
    "Luxembourg": (49.81, 6.13), "Seychelles": (-4.68, 55.49), "Vatican City": (41.90, 12.45),
}
SMALL_HI = {"सिंगापुर": "Singapore", "बहरीन": "Bahrain", "मालदीव": "Maldives", "हांगकांग": "Hong Kong",
            "मॉरीशस": "Mauritius", "कतर": "Qatar", "क़तर": "Qatar", "माल्टा": "Malta"}
COUNTRY_ALIAS = {"यूएई": "United Arab Emirates", "यू.ए.ई": "United Arab Emirates", "संयुक्त अरब अमीरात": "United Arab Emirates",
                 "अमीरात": "United Arab Emirates", "फ्रान्स": "France", "फ़्रांस": "France", "यूके": "United Kingdom",
                 "यूएसए": "United States of America", "ओमान": "Oman", "भूटान": "Bhutan", "नेपाल": "Nepal"}
COUNTRY_ALIAS_EN = {r"\buae\b": "United Arab Emirates", r"\busa\b": "United States of America", r"\bu\.?s\.?\b": "United States of America",
                    r"\buk\b": "United Kingdom", r"\bbharat\b": "India", r"\bsingapore\b": "Singapore",
                    r"\bdubai\b": "United Arab Emirates", r"\bhong kong\b": "Hong Kong", r"\bmaldives\b": "Maldives",
                    r"\bqatar\b": "Qatar", r"\bbahrain\b": "Bahrain", r"\bmauritius\b": "Mauritius"}


def small_ring(lat, lon, r=0.9, n=14):
    """Chhote desh ke liye chhota gol 'polygon' (lon, lat) – naksha usse pin jaisa dikhata hai."""
    return [[lon + r * math.cos(2 * math.pi * k / n), lat + r * 0.85 * math.sin(2 * math.pi * k / n)] for k in range(n)]


_MAP_REAL_SUB = [
    (r"मोदी|नरेन्द्र\s*मोदी|नरेंद्र\s*मोदी|narendra\s*modi|\bmodi\b", "Narendra Modi", "NARENDRA MODI"),
    (r"पुतिन|व्लादिमीर\s*पुतिन|putin|vladimir\s*putin", "Vladimir Putin", "VLADIMIR PUTIN"),
    (r"ट्रंप|डोनाल्ड\s*ट्रंप|trump|donald\s*trump", "Donald Trump", "DONALD TRUMP"),
    (r"वाजपेयी|अटल\s*बिहारी|vajpayee|atal\s*bihari", "Atal Bihari Vajpayee", "ATAL BIHARI VAJPAYEE"),
    (r"कलाम|अब्दुल\s*कलाम|kalam|abdul\s*kalam", "A. P. J. Abdul Kalam", "DR. APJ ABDUL KALAM"),
    (r"रतन\s*टाटा|ratan\s*tata", "Ratan Tata", "RATAN TATA"),
    (r"एलन\s*मस्क|elon\s*musk", "Elon Musk", "ELON MUSK"),
    (r"जासूसी\s*सैटेलाइट|spy\s*satellite|सैटेलाइट|satellite", "Reconnaissance satellite", "SPY SATELLITE"),
    (r"राफेल|rafale", "Dassault Rafale", "RAFALE JET"),
    (r"अग्नि\s*मिसाइल|agni\s*missile|मिसाइल|missile", "Agni missile", "MISSILE"),
    (r"इसरो|isro|चंद्रयान|chandrayaan", "ISRO PSLV rocket", "ISRO • SPACE"),
]


def map_real_subject(line):
    """v8.9.6: Line -> (search_query, short_label) for REAL cutout photo on map (no cartoon diagram)."""
    s = str(line or "")
    for rx, q, lab in _MAP_REAL_SUB:
        if re.search(rx, s, re.I):
            return q, lab
    return "", ""


# ----------------------------------------------------------------- v9.1 akhbaar ki headline (zero API)
_HL_FILL = re.compile(r"^(?:लेकिन|और|फिर|तब|तो|अब|दरअसल|असल\s*में|सोचिए|यह|ये|इस|उस|वो|वह|हैरानी\s*की\s*बात\s*(?:यह|ये)\s*है\s*कि|"
                      r"क्या\s*आप\s*जानते\s*हैं\s*(?:कि)?|आपको\s*जानकर\s*हैरानी\s*होगी\s*कि)\s+")
_HL_TAIL = re.compile(r"\s+(?:था|थी|थे|है|हैं|हो\s*गया|हो\s*गई|हो\s*गए|कर\s*दिया|कर\s*दी|कर\s*दिए|"
                      r"रहा|रही|रहे|हुआ|हुई|हुए)$")
_HL_MONTHS = ("जनवरी", "फरवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "सितम्बर", "अक्टूबर",
              "नवंबर", "नवम्बर", "दिसंबर", "दिसम्बर")


def news_headline(hi="", tag_head="", max_w=12):
    """Bola hua lamba vaakya -> akhbaar jaisi chhoti headline. Tag me likhi headline ho to wahi (chhoti).
    Saal/tareekh headline se hat kar neeche deck me jaati hai, kriya (हराया / बंद) bachi rehti hai."""
    t = str(tag_head or "").strip() or str(hi or "")
    t = re.sub(r"\[[^\]]*\]|\|\|.*$", "", t).strip(" ।.!?|")
    for _ in range(3):
        t2 = _HL_FILL.sub("", t)
        if t2 == t:
            break
        t = t2
    if not tag_head:
        t = re.sub(r"\d{1,2}\s+(?:" + "|".join(_HL_MONTHS) + r")(?:\s+(?:1[5-9]\d\d|20\d\d))?\s*(?:की\s+रात\s+)?(?:में|को)?\s*", "", t)
        t = re.sub(r"(?:साल\s+)?(?<!\d)(?:1[5-9]\d\d|20\d\d)(?!\d)\s*(?:में|को|के\s+दौरान)\s*", "", t).strip()
        t = re.sub(r"\s+(?:ही|भी|तो|इतनी|इतना|इतने|बेहद|काफी|करीब)(?=\s)", "", " " + t + " ").strip()
    w = t.split()
    if len(w) > 9:
        m = [k for k, x in enumerate(w) if x in ("और", "लेकिन", "जबकि", "क्योंकि", "ताकि") and k >= 5]
        if m:
            w = w[:m[0]]
    for _ in range(2):
        t = _HL_TAIL.sub("", " ".join(w)).strip(); w = t.split()
    if len(w) > max_w:
        w = w[:max_w]
    return " ".join(w).strip(" ,।")


def news_deck(hi="", headline=""):
    """Headline ke neeche chhoti alag line (script ki line dobara nahi): saal • jagah • ank."""
    s = str(hi or "").translate(_DEV_DIG)
    bits = []
    dm = re.search(r"\d{1,2}\s+(?:" + "|".join(_HL_MONTHS) + r")(?:\s+(?:1[5-9]\d\d|20\d\d))?", s)
    y = _YEAR.search(s)
    if dm:
        bits.append(dm.group(0) if (not y or y.group(0) in dm.group(0)) else f"{dm.group(0)} {y.group(0)}")
        s = s.replace(dm.group(0), " ")
    elif y:
        bits.append(y.group(0))
    for hk, en_nm in _PLACES_HI.items():
        if hk in s and hk not in str(headline or ""):
            bits.append(hk)
            break
    nums = [n for n in re.findall(r"\b\d[\d,]*\b", s) if not _YEAR.fullmatch(n) and n not in str(headline or "")]
    if nums:
        bits.append(f"{nums[0]} का आँकड़ा")
    return " • ".join(bits) or "विशेष रिपोर्ट"
