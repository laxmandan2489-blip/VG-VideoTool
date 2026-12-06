"""v8.3 ENTITY RULES — bina AI (Gemini/GitHub Models band ho tab bhi) line me asli naam pehchaanna.

150-script jaanch (5 Dec) me mila: AI band hone par tool
  - 'Today Apple', 'But Steve Jobs' jaise naam bana leta tha (vaakya ka pehla shabd naam me chipak jaata tha)
  - ek-shabd wali company (Apple, Nvidia, ISRO, NASA, Reliance) pehchaanta hi nahi tha
  - jagah (Delhi, Panipat, Ladakh, Mars) kabhi 'place' nahi banti thi -> nakshe / asli jagah ki photo nahi
  - '2000 billion' ko saal samajh leta tha
Ye module sirf ek madadgaar hai: AI jawab de to AI ka jawab hi pehle (visual_brain me AI > rules).
"""
import re

STOP_START = {
    "today", "but", "in", "on", "at", "after", "before", "then", "when", "while", "his", "her", "their", "this",
    "these", "those", "that", "our", "one", "every", "recently", "according", "scientists", "people", "the", "a",
    "an", "and", "or", "so", "if", "now", "later", "first", "finally", "also", "even", "here", "there", "near",
    "from", "with", "without", "during", "since", "until", "till", "as", "by", "for", "of", "to", "why", "how",
    "what", "who", "where", "which", "yesterday", "tomorrow", "once", "suddenly", "meanwhile", "however",
    "because", "although", "though", "would", "you", "your", "we", "they", "he", "she", "it", "its", "my",
    "some", "many", "most", "all", "both", "each", "next", "last", "another", "no", "not", "only", "just",
    "is", "was", "were", "are", "be", "do", "did", "does", "have", "has", "had", "will", "can", "could",
    "should", "may", "might", "must", "dear", "friends", "hello", "namaste", "imagine", "look", "see", "think",
    "till", "until", "yes", "nobody", "everyone", "someone", "india's", "world's", "country's",
}
COMMON_CAPS = {
    "India", "Indian", "Hindi", "English", "YouTube", "Instagram", "Monday", "Tuesday", "Wednesday", "Thursday",
    "Friday", "Saturday", "Sunday", "January", "February", "March", "April", "May", "June", "July", "August",
    "September", "October", "November", "December", "Parliament", "Government", "Court", "Police", "God",
    "Rs", "OK", "TV", "AM", "PM", "AD", "BC", "CEO", "VS", "I", "Prime", "Minister", "President", "Chief",
    "Supreme", "High", "World", "Cup", "Final", "Today", "Earth", "Sun",
    # jaati / desh-vaachak (naam nahi)
    "Greek", "Greeks", "Rajput", "Rajputs", "Mughal", "Mughals", "Maratha", "Marathas", "British", "English",
    "Hindu", "Hindus", "Muslim", "Muslims", "Sikh", "Sikhs", "Christian", "Jain", "Buddhist", "Chinese",
    "American", "Americans", "Pakistani", "Russian", "Japanese", "German", "French", "Afghan", "Persian",
    "Portuguese", "Dutch", "European", "Asian", "African", "Arab", "Turkish", "Bengali", "Punjabi", "Gujarati",
    "Marathi", "Tamil", "Telugu", "Kannada", "Malayali", "Bihari", "Nepali", "Israeli", "Iranian", "Ukrainian",
}
ORGS = {
    "apple", "microsoft", "google", "alphabet", "nvidia", "amd", "intel", "tesla", "byd", "openai", "meta",
    "facebook", "yahoo", "myspace", "amazon", "netflix", "samsung", "xiaomi", "oppo", "vivo", "sony", "nokia",
    "ibm", "oracle", "spacex", "isro", "nasa", "drdo", "cbi", "ed", "rbi", "sebi", "lic", "sbi", "hdfc", "icici",
    "reliance", "jio", "airtel", "tata", "infosys", "wipro", "tcs", "adani", "mahindra", "bajaj", "maruti",
    "hyundai", "toyota", "honda", "ford", "bmw", "mercedes", "audi", "ferrari", "cred", "oyo", "nykaa", "zomato",
    "swiggy", "paytm", "flipkart", "ola", "uber", "byju's", "byjus", "patanjali", "amul", "parle", "britannia",
    "coca-cola", "pepsi", "mcdonald's", "kfc", "starbucks", "nike", "adidas", "puma", "un", "who", "unesco",
    "nato", "fifa", "icc", "bcci", "ipl", "army", "navy", "air force", "bollywood", "hollywood", "chatgpt",
    "whatsapp", "telegram", "twitter", "x", "tiktok", "snapchat", "linkedin", "zoom", "huawei", "alibaba",
    "tencent", "foxconn", "tsmc", "qualcomm", "arm", "boeing", "airbus", "indigo", "air india", "kingfisher",
    "vistara", "railways", "indian railways", "irctc", "doordarshan", "aaj tak", "ndtv",
    # v8.5: single-word brands, defence & tech subjects
    "byju", "zepto", "mcdonald", "mcdonalds", "starlink", "neuralink", "rafale", "brahmos", "tejas",
    "mirage", "ins vikrant", "ins arihant", "agni", "upi", "royal enfield", "lenskart", "boat", "haldiram",
    "dmart", "deepseek", "gemini", "sahara", "theranos", "walmart", "boston dynamics", "panchayat", "mirzapur",
    "baahubali", "dangal", "kalki", "pushpa", "kgf",
}
PLACES = {
    # desh
    "india", "pakistan", "china", "nepal", "bhutan", "bangladesh", "sri lanka", "myanmar", "afghanistan", "iran",
    "iraq", "israel", "palestine", "gaza", "ukraine", "russia", "america", "usa", "united states", "canada",
    "mexico", "brazil", "argentina", "uk", "britain", "england", "london", "france", "paris", "germany", "berlin",
    "italy", "rome", "spain", "japan", "tokyo", "korea", "north korea", "south korea", "australia", "new zealand",
    "south africa", "egypt", "saudi arabia", "dubai", "uae", "qatar", "turkey", "greece", "singapore",
    "malaysia", "indonesia", "thailand", "vietnam", "maldives", "switzerland", "netherlands", "sweden", "norway",
    "washington", "new york", "beijing", "moscow", "kabul", "islamabad", "lahore", "karachi", "dhaka",
    "kathmandu", "colombo", "hong kong", "taiwan", "west indies", "antarctica", "arctic", "sahara", "amazon rainforest",
    # rajya / shehar
    "delhi", "new delhi", "mumbai", "bombay", "kolkata", "calcutta", "chennai", "madras", "bengaluru", "bangalore",
    "hyderabad", "ahmedabad", "pune", "jaipur", "lucknow", "kanpur", "patna", "bhopal", "indore", "noida",
    "gurugram", "gurgaon", "chandigarh", "amritsar", "varanasi", "banaras", "kashi", "prayagraj", "allahabad",
    "agra", "mathura", "ayodhya", "surat", "vadodara", "nagpur", "ranchi", "raipur", "bhubaneswar", "guwahati",
    "shillong", "srinagar", "jammu", "leh", "ladakh", "kashmir", "punjab", "haryana", "rajasthan", "gujarat",
    "maharashtra", "goa", "kerala", "karnataka", "tamil nadu", "andhra pradesh", "telangana", "odisha", "orissa",
    "bihar", "jharkhand", "bengal", "west bengal", "assam", "manipur", "mizoram", "nagaland", "tripura",
    "meghalaya", "sikkim", "arunachal", "uttar pradesh", "madhya pradesh", "uttarakhand", "himachal", "shimla",
    "manali", "kochi", "mysore", "udaipur", "jodhpur", "jaisalmer", "bikaner", "ajmer", "pushkar", "dwarka",
    "somnath", "kutch", "rann of kutch", "thar", "thar desert", "sundarbans", "cherrapunji", "mawsynram",
    "siachen", "kargil", "galwan", "doklam", "andaman", "nicobar", "lakshadweep", "rameswaram", "kanyakumari",
    "madurai", "tirupati", "shirdi", "haridwar", "rishikesh", "kedarnath", "badrinath", "vadnagar", "chorwad",
    "mughalsarai", "burari", "porbandar", "sabarmati", "jallianwala bagh", "kurukshetra", "panipat", "plassey",
    "buxar", "haldighati", "tarain", "kalinga", "chittorgarh", "chittor", "pratapgad", "raigad", "golconda",
    "hampi", "vijayanagara", "pataliputra", "nalanda", "taxila", "harappa", "mohenjo-daro", "lothal",
    "bhangarh", "bhangarh fort", "kuldhara", "roopkund", "jatinga", "dumas", "dumas beach", "shaniwar wada",
    "red fort", "taj mahal", "qutub minar", "india gate", "gateway of india", "statue of unity", "konark",
    "khajuraho", "ellora", "ajanta", "sanchi",
    # nadi / pahaad / antariksh
    "ganga", "ganges", "yamuna", "indus", "sindhu", "brahmaputra", "narmada", "godavari", "krishna river",
    "kaveri", "luni", "banas", "nubra", "umiam", "himalaya", "himalayas", "everest", "mount everest", "k2",
    "aravalli", "western ghats", "moon", "the moon", "mars", "jupiter", "saturn", "venus", "mercury", "pluto",
    "milky way", "space", "bermuda triangle", "pacific", "atlantic", "indian ocean", "arabian sea",
    "bay of bengal", "dead sea", "red sea", "nile", "amazon river", "panama", "suez",
    # v8.5: landmarks & regions
    "area 51", "siachen glacier", "galwan valley", "longewala", "uri", "padmanabhaswamy", "lepaskhi",
    "lepakshi", "antwerp", "jamtara", "stonehenge", "kailash", "mount kailash", "mariana trench",
    "olympus mons", "hiroshima", "giza", "bangkok", "magnetic hill", "snake island", "north sentinel island",
}
EVENT_RE = re.compile(
    r"\b((?:First|Second|Third)\s+)?(Battle|Siege|War|Treaty|Revolution|Mutiny|Massacre)\s+of\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?"
    r"|\b[A-Z][A-Za-z]+-\d+\b"
    r"|\b(?:Apollo|Artemis|Gaganyaan|Mangalyaan|Chandrayaan|Aditya|Voyager|Starship|Falcon)\s?-?\d*\b"
    r"|\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?\s+(?:War|Cup|Olympics|Mission|Telescope|Empire|Raj|Movement|Revolution)\b"
    r"|\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?\s+(?:case|scam|blasts?|tragedy|massacre|attack|riots?)\b"
    r"|\b(?:World Cup|T20 World Cup|Olympics|Asia Cup|IPL)(?:\s+final)?\b")
_YEARISH = re.compile(r"\b(1\d\d\d|20\d\d)\b")
_NUM_UNIT_AFTER = re.compile(r"^\s*(?:billion|million|crore|lakh|thousand|hazaar|arab|dollars?|rupees?|km|kilomet|"
                             r"करोड़|लाख|हज़ार|हजार|अरब|डॉलर|रुपय|रुपये|किलो|%|प्रतिशत|percent|डिग्री|degrees?|"
                             r"runs?|रन|लोग|people|soldiers|troops|सैनिक|सैनिकों|जवान|पाकिस्तानी|भारतीय|विमान)", re.I)
_NUM_UNIT_BEFORE = re.compile(r"(?:mirage|मिराज|point|चोटी|agni|अग्नि|mig|सुखोई|rs\.?|₹|\$)\s*$", re.I)
KNOWN_SINGLE_PERSONS = {
    "ashoka", "chanakya", "akbar", "babur", "aurangzeb", "shivaji", "natwarlal", "veerappan",
    "carryminati", "mrbeast", "dhoni", "kohli", "sachin", "modi", "kalam", "hitler", "alexander",
    "einstein", "newton", "tesla", "aristotle", "napoleon", "cleopatra", "yash", "abhinandan",
}
NON_PERSONS = {
    "buddhism", "hinduism", "islam", "sikhism", "christianity", "jainism", "communism", "capitalism",
    "democracy", "monarchy", "republic", "constitution", "parliament", "supreme court", "high court",
}
_CAP_SEQ = re.compile(r"\b[A-Z][A-Za-z'’.-]*(?:\s+(?:of\s+|and\s+)?[A-Z][A-Za-z'’.-]*){0,3}")


def _norm(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def is_year_token(text, start, end):
    """'2000 billion' / '1500 करोड़' / 'Mirage 2000' / '2000 सैनिकों' saal nahi hai."""
    if _NUM_UNIT_BEFORE.search(text[max(0, start - 16):start]):
        return False
    return not _NUM_UNIT_AFTER.match(text[end:end + 22])


def year_in(text):
    t = str(text or "").translate(str.maketrans("०१२३४५६७८९", "0123456789"))
    for m in _YEARISH.finditer(t):
        if is_year_token(t, m.start(), m.end()):
            return m.group(1)
    return ""


def _strip_start(words):
    while words and words[0].lower().strip("'’") in STOP_START:
        words = words[1:]
    return words


def entities(eng):
    """English line -> {'person': [...], 'org': [...], 'place': [...], 'event': [...]} (bina AI)."""
    e = _norm(eng)
    out = {"person": [], "org": [], "place": [], "event": []}
    if not e:
        return out
    low = " " + e.lower() + " "
    for m in EVENT_RE.finditer(e):
        ev = _norm(m.group(0))
        ev_w = _strip_start(ev.split())
        ev = " ".join(ev_w)
        if ev and ev not in out["event"]:
            out["event"].append(ev)
    # multi-word known places/orgs first (lambe pehle)
    for nm in sorted(PLACES, key=len, reverse=True):
        if " " in nm and f" {nm} " in low.replace(",", " ").replace(".", " "):
            out["place"].append(nm.title())
            low = low.replace(nm, " ")
    for nm in sorted(ORGS, key=len, reverse=True):
        if " " in nm and f" {nm} " in low:
            out["org"].append(nm.title())
            low = low.replace(nm, " ")
    ev_txt = " ".join(out["event"]).lower()
    for m in _CAP_SEQ.finditer(e):
        raw_chunk = m.group(0).replace("’", "'")
        # v8.5: split "Taj Mahal and Red Fort" / "Karnataka and Tamil Nadu" so places don't become a person!
        sub_chunks = [c.strip() for c in re.split(r"\s+(?:and|or|versus|vs\.?)\s+", raw_chunk, flags=re.I) if c.strip()]
        for sub_idx, sc in enumerate(sub_chunks):
            words = _strip_start(sc.split())
            words = [w.strip(".,!?;:'\"") for w in words]
            words = [w for w in words if w]
            if not words:
                continue
            name = " ".join(words)
            if name.lower() in ev_txt or any(name.lower() in x.lower() for v in out.values() for x in v):
                continue
            key = name.lower()
            if key.endswith("'s"):
                key = key[:-2]; name = name[:-2]
            if key in NON_PERSONS:
                continue
            first = name.split()[0]
            if len(name.split()) == 1 and (first in COMMON_CAPS or first.lower() in STOP_START):
                continue
            if key in PLACES:
                out["place"].append(name)
            elif key in ORGS or (name.isupper() and 2 <= len(name) <= 6):
                out["org"].append(name)
            elif key in KNOWN_SINGLE_PERSONS:
                out["person"].append(name)
            elif any(w.lower() in ("company", "group", "motors", "industries", "corporation", "ltd", "limited", "bank",
                                    "university", "institute") for w in name.split()[1:]):
                out["org"].append(name)
            elif len(name.split()) >= 2:
                if all(w in COMMON_CAPS for w in name.split()):
                    continue
                if any(w.lower() in ("fort", "temple", "lake", "hill", "valley", "glacier", "island", "river",
                                     "desert", "mountain", "trench", "palace", "mahal", "garden", "bagh") for w in name.split()):
                    out["place"].append(name)
                else:
                    out["person"].append(name)
            else:
                pos = m.start()
                if (pos > 0 and not re.search(r"[.!?]\s*$", e[:pos])) or sub_idx > 0:
                    out["person"].append(name)
    for k in out:
        seen, keep = set(), []
        for x in out[k]:
            if x.lower() not in seen:
                seen.add(x.lower()); keep.append(x)
        out[k] = keep[:3]
    return out


def has_versus(text):
    return bool(re.search(r"(बनाम|\bvs\.?\b|\bversus\b|मुकाबल|तुलना)", str(text or ""), re.I))
