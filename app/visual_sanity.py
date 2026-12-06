"""v8.4.1 Visual sanity — "naam mila par matlab galat" wali photo rokna + jagah ke naam ki sahi khoj.

Problem (Kohinoor video): "Punjab" -> 'Kingfisher in Ludhiana', "Tower of London" -> 'Ravens, Tower of London',
"khadaan" -> 'dogs digging', "gayab" -> 'pencil shavings'. Title me jagah/shabd tha isliye pass ho gayi.
1) mismatch(meta, context): photo ke title/tags me jaanwar/khana/khilona/kachra ho aur line/beat me us type ki
   koi baat na ho -> True (photo hatao).
2) place_queries(subject): akela jagah ka naam (rajya/desh/shehar) -> pehchaan wali khoj (Punjab -> Golden Temple).
Switch: visual_sanity=haan (env VG_VISUAL_SANITY=0 se band).
"""
import os
import re

_CATS = {
    "animal": r"\b(bird|birds|kingfisher|raven|ravens|crow|crows|pigeon|parrot|sparrow|eagle|owl|duck|dog|dogs|puppy|"
              r"cat|cats|kitten|cow|cows|goat|sheep|monkey|squirrel|rabbit|insect|butterfly|bee|spider|fish|snake|"
              r"lizard|frog|deer|bear|wildlife|animal|animals|pet|pets|munin|jubilee raven)\b",
    "food": r"\b(food|cake|pizza|burger|fruit|vegetable|salad|dessert|cookie|coffee|tea cup|breakfast|meal|recipe)\b",
    "junk": r"\b(pencil|shavings?|sharpener|trash|garbage|rubbish|toy|toys|lego|doll|crayon|stationery|eraser)\b",
}
_CTX = {
    "animal": r"(bird|kingfisher|raven|crow|pigeon|parrot|eagle|owl|dog|puppy|cat|cow|goat|sheep|monkey|animal|"
              r"wildlife|pet|insect|snake|fish|horse|elephant|tiger|lion|चिड़िया|पक्षी|कौआ|कौवा|कुत्ता|बिल्ली|गाय|"
              r"बकरी|बंदर|जानवर|पशु|सांप|साँप|मछली|घोड़ा|हाथी|बाघ|शेर)",
    "food": r"(food|cake|pizza|fruit|recipe|meal|खाना|भोजन|फल|मिठाई|रोटी|चाय|कॉफी)",
    "junk": r"(pencil|toy|trash|garbage|पेंसिल|खिलौना|कचरा|कूड़ा)",
}

# akela jagah ka naam -> pehchaan (landmark) wali khoj
_LANDMARK = {
    "punjab": ["Golden Temple Amritsar", "Punjab India fields", "Punjab map"],
    "delhi": ["Red Fort Delhi", "India Gate New Delhi", "Delhi aerial"],
    "new delhi": ["India Gate New Delhi", "Rashtrapati Bhavan", "New Delhi aerial"],
    "mumbai": ["Gateway of India Mumbai", "Mumbai skyline"],
    "kolkata": ["Victoria Memorial Kolkata", "Howrah Bridge"],
    "chennai": ["Chennai Marina beach", "Kapaleeshwarar Temple"],
    "hyderabad": ["Charminar Hyderabad", "Golconda Fort"],
    "golconda": ["Golconda Fort", "Golconda Fort Hyderabad"],
    "agra": ["Taj Mahal Agra"], "jaipur": ["Hawa Mahal Jaipur", "Amber Fort Jaipur"],
    "rajasthan": ["Amber Fort Jaipur", "Thar desert Rajasthan"], "gujarat": ["Statue of Unity", "Rann of Kutch"],
    "kashmir": ["Dal Lake Srinagar", "Kashmir valley"], "ladakh": ["Pangong Lake Ladakh", "Leh Ladakh mountains"],
    "kerala": ["Kerala backwaters"], "goa": ["Goa beach church"], "varanasi": ["Varanasi ghats Ganga"],
    "amritsar": ["Golden Temple Amritsar"], "lahore": ["Badshahi Mosque Lahore", "Lahore Fort"],
    "india": ["India Gate New Delhi", "Taj Mahal"], "bharat": ["India Gate New Delhi", "Taj Mahal"],
    "pakistan": ["Badshahi Mosque Lahore", "Faisal Mosque Islamabad"],
    "afghanistan": ["Kabul city Afghanistan", "Hindu Kush mountains"], "iran": ["Persepolis Iran", "Tehran Azadi Tower"],
    "persia": ["Persepolis Iran"], "tehran": ["Azadi Tower Tehran"], "china": ["Great Wall of China"],
    "england": ["Big Ben London", "Tower Bridge London"], "britain": ["Big Ben London", "Buckingham Palace"],
    "united kingdom": ["Big Ben London", "Buckingham Palace"], "uk": ["Big Ben London"],
    "london": ["Tower Bridge London", "Big Ben London"], "tower of london": ["Tower of London fortress", "Tower of London White Tower"],
    "usa": ["Statue of Liberty", "US Capitol"], "america": ["Statue of Liberty", "US Capitol"],
    "russia": ["Kremlin Moscow Red Square"], "japan": ["Mount Fuji", "Tokyo skyline"], "france": ["Eiffel Tower Paris"],
    "egypt": ["Pyramids of Giza"], "dubai": ["Burj Khalifa Dubai"], "moscow": ["Kremlin Moscow"],
    "paris": ["Eiffel Tower Paris"], "tokyo": ["Tokyo skyline"], "sriharikota": ["Satish Dhawan Space Centre launch pad"],
}


def on():
    return os.environ.get("VG_VISUAL_SANITY", "1") != "0"


def mismatch(meta, context):
    """True = photo ka matlab line se nahi milta (jaanwar/khana/kachra jab line me iski baat nahi)."""
    if not on():
        return False
    m = str(meta or "").lower()
    c = str(context or "").lower()
    if not m:
        return False
    for k, pat in _CATS.items():
        if re.search(pat, m, re.I) and not re.search(_CTX[k], c, re.I):
            return True
    return False


def place_queries(subject):
    """Akela jagah ka naam -> behtar queries (list) ; jagah nahi -> []."""
    if not on():
        return []
    s = re.sub(r"\s+", " ", str(subject or "").strip().lower())
    s = re.sub(r"^(the )", "", s)
    if s in ("india", "bharat", "hindustan", "indian") and os.environ.get("VG_INDIA_GATE_SPAM", "0") != "1":
        try:                                       # v8.9: har anjaan line par India Gate / random gali nahi
            import v89_guard as _v89
            if _v89.sw("india_gate_spam_band"):
                return []
        except Exception:
            return []
    if s in _LANDMARK:
        return list(_LANDMARK[s])
    try:
        from cine import places
        p = places.resolve(s)
        if p and str(p.get("name") or "").strip().lower() == s and p.get("kind") in ("state", "country", "city", "district"):
            nm = p.get("name")
            return [f"{nm} landmark", f"{nm} famous monument", f"{nm} aerial view"]
    except Exception:
        pass
    return []
