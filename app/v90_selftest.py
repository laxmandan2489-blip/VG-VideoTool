"""v9.0 self-test (bina API, bina internet):  python app/v90_selftest.py
Fauji script (Longewala / Rezang La) par offline queries, junk-photo block, AI prompt aur script-tag leak jaanch."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import v89_guard as g          # noqa: E402
import cloud_visuals as cv     # noqa: E402

OK = []


def check(name, cond, info=""):
    OK.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + (f"  ->  {info}" if info else ""))


LONGEWALA = [
    "1971 के भारत-पाक युद्ध में लोंगेवाला में हुए ऐतिहासिक मुकाबले की सच्ची कथा",
    "4 दिसंबर 1971 की रात पाकिस्तान ने राजस्थान के लोंगेवाला पोस्ट पर हमला कर दिया।",
    "लोंगेवाला की वह काली रात मेजर कुलदीप सिंह चांदपुरी के पास पंजाब रेजिमेंट के 120 जवान थे।",
    "रात करीब 12:30 बजे पाकिस्तानी टैंक पूरी रफ्तार से आगे बढ़े।",
    "जैसलमेर एयरबेस से उड़ान भरने वाले हंटर विमानों ने पाकिस्तानी टैंकों पर हमला किया।",
    "हैरानी की बात यह है कि इतनी बड़ी जंग में भारत के सिर्फ 2 जवान ही शहीद हुए।",
]
REZANG = [
    "1962 में 120 भारतीय सैनिकों ने हजारों फीट ऊँचाई पर इतिहास रच दिया।",
    "यह कहानी है लद्दाख की रेजांग ला चौकी पर लड़ी गई लड़ाई की।",
    "18 नवंबर 1962 को चीनी सेना ने इस चौकी पर हमला किया।",
    "उनके अदम्य साहस के लिए उन्हें मरणोपरांत परमवीर चक्र मिला।",
]


def beats_for(lines):
    bs = {i: [{"show": "x", "q": ["x"], "ai": "x", "real": False}] * 2 for i in range(len(lines))}
    g.fix_beats(bs, lines, [], None)
    return bs


ctx = g.video_context(LONGEWALA)
check("1 fauji video pehchana (desert, 1971)", ctx["domain"] == "military" and ctx["terrain"] == "desert"
      and ctx["era"] == "1971", ctx)
b = beats_for(LONGEWALA)
allq = [q for v in b.values() for x in v for q in x["q"]]
check("2 koi beat anuvaad-tukda nahi", "x" not in allq)
check("3 pehli line = jung (library nahi)", "battlefield" in b[0][0]["q"][0], b[0][0]["q"][:2])
check("4 tank line = tank desert", any("tank" in q for x in b[3] for q in x["q"]), b[3][0]["q"][:2])
check("5 hunter = Hawker Hunter", any("Hunter" in q for x in b[4] for q in x["q"]), b[4][0]["q"][:2])
check("6 shaheed = war memorial", any("memorial" in q for x in b[5] for q in x["q"]), b[5][0]["q"][:2])
check("7 'पंजाब रेजिमेंट' = Punjab ki photo nahi", not any("Punjab" in q for x in b[2] for q in x["q"]),
      b[2][0]["q"][:2])

ctx = g.video_context(REZANG)
check("8 Rezang La = barf (snow), 1962", ctx["terrain"] == "snow" and ctx["era"] == "1962", ctx)
b = beats_for(REZANG)
check("9 sainik + barf query", "snow" in b[0][0]["q"][0], b[0][0]["q"][:2])
check("10 'चीनी सेना' = China landmark nahi", not any("China" in q for x in b[2] for q in x["q"]), b[2][0]["q"][:2])
check("11 Param Vir Chakra = medal", any("medal" in q for x in b[3] for q in x["q"]), b[3][0]["q"][:2])
ai = b[0][0]["ai"]
check("12 AI prompt me vardi + barf + daur", all(w in ai for w in ("uniform", "snow", "196")), ai[:120])

g.video_context(LONGEWALA)
for meta, bad in (("pixabay.com/photos/ireland-library-books-dublin-7374959", True),
                  ("pixabay.com/photos/fireworks-night-celebration-festive-10444646", True),
                  ("pixabay.com/photos/reno-airshow-airplanes-air-show-175521", True),
                  ("pixabay.com/photos/golden-temple-amritsar-punjab-sikh-3141099", True),
                  ("pixabay.com/photos/soldier-gun-army-military-war-4168671", False)):
    r = g.meta_reject(meta, LONGEWALA[3])
    check(f"13 meta {meta.split('/')[-1][:30]} -> {'reject' if bad else 'ok'}", bool(r) == bad, r)

p = cv._doc_prompt("Indian army soldiers holding a snowy ridge in Ladakh, 1962", raw=True)
check("14 AI prompt: 'real Indian people' (gaon wale) ki jagah fauji vardi",
      "Indian Army soldiers in proper military uniforms" in p and "real Indian people" not in p, p[:140])

try:
    import make_video as mv
    t = Path(__file__).parent / "v90_test_script.txt"
    t.write_text("LONG\nLONG: 1971 के युद्ध की सच्ची कथा\n[AI: soldiers defending bunker at night] "
                 "पाकिस्तानी सैनिकों को अंदाजा नहीं था।\n", encoding="utf-8")
    lines, hints, _ti, _kw = mv.read_script(t)
    t.unlink()
    check("15 'LONG:' awaaz me nahi", lines[0].startswith("1971"), lines[0])
    check("16 [AI: ...] awaaz me nahi, hint bana", "[AI" not in lines[1] and hints[1].startswith("AI:"),
          f"{lines[1]} || {hints[1]}")
except Exception as e:
    check("15/16 read_script", False, str(e)[:120])

# ---------------- v9.1
g.video_context(LONGEWALA)
b = beats_for(LONGEWALA)
check("17 'पाकिस्तानी टैंक' = pakistan army tanks (Indian Army nahi)", "pakistan army tanks" in b[3][0]["q"][0], b[3][0]["q"][:2])
check("18 hamla wali line = AI drishya (dono fauj)", b[1][0].get("v89_scene") and "Pakistani" in b[1][0]["ai"]
      and "Indian Army" in b[1][0]["ai"], b[1][0]["ai"][:150])
h = g.news_headline("1971 में मानेकशॉ की रणनीति से भारत ने पाकिस्तान को हराया और बांग्लादेश बना।")
check("19 akhbaar headline chhoti, saal neeche", h == "मानेकशॉ की रणनीति से भारत ने पाकिस्तान को हराया", h)
d = g.news_deck("सरकार ने 8 नवंबर 2016 को 500 और 1000 के नोट बंद कर दिए।", g.news_headline("सरकार ने 8 नवंबर 2016 को 500 और 1000 के नोट बंद कर दिए।"))
check("20 deck = tareekh (script line dobara nahi)", d.startswith("8 नवंबर 2016"), d)
g.CTX.update(domain="", terrain="", era="", india=True)
subs = g.line_subjects("", "Tata Motors bought Jaguar Land Rover in 2008")
qs = [q for s_ in subs for q in s_["q"]]
check("21 company = logo, building nahi", any("logo" in q for q in qs) and not any("headquarters" in q for q in qs), qs[:4])
try:
    t = Path(__file__).parent / "v91_test_script.txt"
    t.write_text("SHORT\nपुतिन ने यूक्रेन पर हमला किया। || REAL: vladimir putin speech / vladimir putin ; ukraine war\n",
                 encoding="utf-8")
    mv.USER_REAL.clear()
    lines, hints, _ti, _kw = mv.read_script(t)
    t.unlink()
    check("22 '|| REAL:' hint padha gaya", hints[0].lower().startswith("real:"), hints[0])
except Exception as e:
    check("22 REAL hint", False, str(e)[:100])

# ---------------- v9.2
import director as _d92, web_sources as _ws92, subprocess as _sp92, tempfile as _tf92
check("23 khoj ki seedhi: longewala war memorial -> longewala", _d92._ladder("longewala war memorial")[-1] == "longewala",
      _d92._ladder("longewala war memorial"))
check("24 insaan ka naam kat-ta nahi", _d92._ladder("kuldip singh chandpuri") == ["kuldip singh chandpuri"])
check("25 'List of people from Punjab' = Chandpuri nahi", not _ws92._title_matches("List of people from Punjab, India",
                                                                                   "kuldip singh chandpuri"))
check("26 Kuldeep = Kuldip chalega", _ws92._title_matches("Kuldeep Singh Chandpuri", "kuldip singh chandpuri"))
_tmp = _tf92.mkdtemp()
_lv = f"{_tmp}/low.mp4"
_sp92.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=d=1:s=640x360:r=10", _lv])
check("27 360p video = low quality reject", bool(_d92._low_res({"kind": "video", "path": _lv, "src": "pixabay"})))
_hv = f"{_tmp}/hi.mp4"
_sp92.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=d=1:s=1280x720:r=10", _hv])
check("28 720p video = theek", not _d92._low_res({"kind": "video", "path": _hv, "src": "youtube"}))

print(f"\n{sum(OK)}/{len(OK)} PASS")
sys.exit(0 if all(OK) else 1)
