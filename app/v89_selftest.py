"""v8.9 OFFLINE SELF-TEST — koi API key / internet nahi. Chalao:  python app/v89_selftest.py [out_folder]

Brief ki 9 asli galtiyan + zero-API niyam ek sample script par jaanchta hai aur map / route / popup ke
sample MP4 + frame PNG bana deta hai (out_folder, default: ./v89_test_out). Exit code 0 = sab PASS.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("VG_LOCAL_CACHE", str(HERE.parent / ".v89_cache"))

import v89_guard as G                     # noqa: E402

SCRIPT = [
    "साल 2016 में भारत ने यूपीआई लॉन्च किया और आज पूरी दुनिया हैरान है।",
    "PM मोदी ने कहा था कि छोटे दुकानदार भी डिजिटल पेमेंट लेंगे।",
    "बेंगलुरु की टीम ने बड़ी टेक कंपनियों को टक्कर दी।",
    "आज भारत, सिंगापुर, फ्रांस और यूएई में यूपीआई चलता है।",
    "डॉ एपीजे अब्दुल कलाम का सपना था कि इसरो के रॉकेट दुनिया को रास्ता दिखाएं।",
    "भारत का डेटा सेंटर अब फ्यूचरिस्टिक बन रहा है।",
    "गुजरात के गांव-गांव तक 4जी इंटरनेट पहुंच गया।",
]
RESULTS = []


def check(name, ok, info=""):
    RESULTS.append((name, bool(ok), info))
    print(("PASS " if ok else "FAIL ") + name + (f"  ->  {info}" if info else ""))


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    G.reset()
    from translit import word as tw

    # 1) hook title
    t1, t2, yr = G.hook_titles(SCRIPT, ["ISRO SPACE HISTORY"], tw)
    check("1 hook Line-1 subject (ISRO nahi)", "ISRO" not in (t1 + t2).upper() and "UPI" in (t1 + t2).upper(), f"{t1!r} / {t2!r}")
    check("1 hook shabd par kata, t1<=28", len(t1) <= 28 and not t2.endswith((" ne", " ki", " ka", " me", " aur")), t2)
    check("1 hook saal ek hi baar (t1 me nahi)", yr == "2016" and "2016" not in t1, f"year={yr}")

    # 2/3) naam lock
    G.reset()
    stock_sadhu = {"kind": "image", "path": "x.jpg", "src": "pixabay photo", "title": "old sadhu baba portrait"}
    modi_wiki = {"kind": "image", "path": "y.jpg", "src": "wikimedia photo", "entity": "Narendra Modi"}
    check("3 'PM MODI' stock sadhu par NAHI", not G.label_ok("PM MODI", stock_sadhu, ""))
    check("3 'PM MODI' Modi ki verified photo par HAAN", G.label_ok("PM MODI", modi_wiki, ""))
    G.mark_name("Narendra Modi प्रधानमंत्री")
    check("2 'NARENDRA MODI' dobara nahi", not G.label_ok("NARENDRA MODI", modi_wiki, ""))
    check("2 text_behind default band", not G.sw("allow_text_behind", {}, "nahi"))

    # 5) quote photo
    try:
        from PIL import Image, ImageDraw, ImageFont
        import numpy as np
        rng = np.random.default_rng(3)
        base = np.clip(rng.normal(120, 40, (720, 720, 3)).cumsum(0) / 40 + 60, 0, 255).astype("uint8")
        img = Image.fromarray(base).filter(__import__("PIL.ImageFilter", fromlist=["x"]).GaussianBlur(3))
        clean = img.copy()
        d = ImageDraw.Draw(img)
        fnt = ImageFont.truetype(str(HERE.parent / "assets" / "fonts" / "Poppins-SemiBold.ttf"), 46)
        for k, t in enumerate(["All birds find shelter", "during a rain. But Eagle", "avoids rain by flying",
                               "above the clouds."]):
            d.text((40, 330 + k * 60), t, font=fnt, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
        img.save(out / "quote_poster_test.jpg")
        check("5 quote-text photo -> reject", G.text_heavy(img)[0], G.text_heavy(img)[2])
        check("5 saaf photo -> rakho", not G.text_heavy(clean)[0], G.text_heavy(clean)[2])
    except Exception as e:
        check("5 quote detector chala", False, str(e))

    # 6/8/10) beat subject lock (zero-API fallback: har beat me poori English line)
    eng = ["", "", "", "", "Dr APJ Abdul Kalam dreamed that ISRO rockets show the world the way.", "", ""]
    beats = {i: [{"show": eng[i] or "India", "q": [eng[i][:40] or "India"], "ai": "", "phrase": "", "real": False}] * 3
             for i in range(len(SCRIPT))}
    beats[4] = [{"show": "APJ Abdul Kalam", "q": ["APJ Abdul Kalam"], "type": "person", "who": "APJ Abdul Kalam", "real": True}
                for _ in range(3)]       # API ne teeno beat Kalam ko de diye (asli bug)
    spans = [(0, 4.2, 3)] * len(SCRIPT)
    G.fix_beats(beats, SCRIPT, eng, spans, main="India")
    shows4 = [b["show"] for b in beats[4]]
    check("6 Line 5: Kalam + ISRO rocket dono", any("Kalam" in s for s in shows4) and any("ISRO" in s for s in shows4), str(shows4))
    check("6 Line 5: Kalam max 2 beat", sum("Kalam" in s for s in shows4) <= 2)
    shows2 = [b["show"] for b in beats[1]]
    check("6 Line 2: Modi + dukaandar UPI", any("Modi" in s for s in shows2) and any("shopkeeper" in s for s in shows2), str(shows2))
    check("8a bare 'India' beat -> asli subject (India Gate nahi)",
          all(b["show"].lower() not in ("india", "bharat") for i in beats for b in beats[i]),
          str([beats[i][0]["show"] for i in beats]))
    check("8c concept beat (UPI) -> AI chain eligible", G.is_concept_beat(beats[0][0], SCRIPT[0]), beats[0][0]["show"])
    check("6 affinity: Kalam photo ISRO beat par -3",
          G.beat_affinity({"entity": "APJ Abdul Kalam", "src": "wikimedia"}, beats[4],
                          next(j for j, b in enumerate(beats[4]) if "ISRO" in b["show"])) <= -3.0)
    try:
        import visual_sanity as vs
        check("8a place_queries('India') India Gate nahi", "India Gate New Delhi" not in vs.place_queries("India"))
    except Exception as e:
        check("8a visual_sanity", False, str(e))

    # 8b) galat desh / spam / concept junk
    cases = [("Dubai Burj Khalifa skyline night", SCRIPT[5], True), ("India Gate New Delhi", SCRIPT[2], True),
             ("woman holding phone sand beach sunset", SCRIPT[0], True), ("polaroid photo of planet earth globe", SCRIPT[2], True),
             ("Rama Store old street", "भारत दुनिया को रास्ता दिखा रहा है", True),
             ("UPI QR code payment shop India", SCRIPT[0], False), ("Burj Khalifa Dubai", "दुबई की बुर्ज खलीफा", False)]
    for meta, line, want in cases:
        r = G.meta_reject(meta, line)
        check(f"8b meta '{meta[:28]}' -> {'reject' if want else 'ok'}", bool(r) == want, r)

    # 11) min shot 1.4s
    pts, items, k = G.min_shot([0.0, 0.7, 1.5, 3.6], [{"path": "a", "entity": "A"}, {"path": "b", "entity": "A"},
                                                       {"path": "c", "entity": "B"}], 1.4)
    segs = [round(pts[q + 1] - pts[q], 2) for q in range(len(pts) - 1)]
    check("11 har shot >= 1.4s (alag subject bacha)", min(segs) >= 1.4 and "B" in [x["entity"] for x in items[:k]], str(segs))

    # 7) multi route (Singapore pin) + route map HUD
    from cine import multi_route as mr
    cn = mr.countries_in(SCRIPT[3], "")
    check("7a 4 desh mile (Singapore + UAE bhi)", cn == ["India", "Singapore", "France", "United Arab Emirates"], str(cn))
    style = {"quality": "tez"}
    W, H = 540, 960
    p = out / "multi_route_test.mp4"
    ok = mr.render(cn, 2.4, p, W, H, style, fps=30)
    check("7a multi_route MP4 bana", ok and p.exists() and p.stat().st_size > 10000, str(p))
    from cine import route_map as rm
    p2 = out / "route_map_test.mp4"
    ok2 = rm.render_route("New Delhi -> Singapore, Singapore | UPI ADOPTION", 2.4, p2, W, H, style, fps=30)
    check("7b route_map MP4 bana", bool(ok2) and p2.exists(), str(p2))
    if p2.exists():
        png = out / "route_map_frame.png"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-sseof", "-0.2", "-i", str(p2), "-frames:v", "1", str(png)])
        try:
            from PIL import Image
            import numpy as np
            a = np.asarray(Image.open(png).convert("RGB")).astype(int)
            cap = a[int(H * 0.70):, :, :]
            # HUD box ki chamakdaar (cyan) border = ek lambi seedhi line; caption zone me aisi koi row nahi honi chahiye
            cyan = (cap[..., 0] < 90) & (cap[..., 1] > 170) & (cap[..., 2] > 200)
            worst = float(cyan.mean(axis=1).max()) if cyan.size else 0.0
            check("7b HUD caption zone (H*0.70+) se bahar", worst < 0.4, f"max cyan row fill in caption zone {worst:.2f}")
            land = a[: int(H * 0.70)].std()
            check("7b route map kala screen nahi (zameen dikhti)", land > 8, f"std {land:.1f}")
        except Exception as e:
            check("7b HUD frame check", False, str(e))

    # 9) map subject popup
    lab, ic = G.map_subject(SCRIPT[6])
    check("9 Gujarat + 4G line -> popup subject", lab.startswith("INTERNET"), f"{lab} / {ic}")
    icon = G.make_icon(ic, out / "map_icon_tower.png")
    check("9 icon bana", icon is not None and Path(icon).exists())
    try:
        from cine import map_fly
        p3 = out / "map_popup_test.mp4"
        ok3 = map_fly.render_fly_to([{"name": "Gujarat", "label": "GUJARAT", "sub": lab, "cutout": str(icon)}],
                                    2.4, p3, W, H, style, fps=30, india_mode=True)
        check("9 map + subject popup MP4 bana", bool(ok3) and p3.exists(), str(p3))
        if p3.exists():
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-sseof", "-0.3", "-i", str(p3), "-frames:v", "1",
                            str(out / "map_popup_frame.png")])
    except Exception as e:
        check("9 map_fly", False, str(e)[:120])

    n_fail = sum(1 for _, ok, _ in RESULTS if not ok)
    (out / "v89_selftest.json").write_text(json.dumps([{"test": n, "pass": ok, "info": i} for n, ok, i in RESULTS],
                                                      ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{len(RESULTS) - n_fail}/{len(RESULTS)} PASS")
    return 0 if n_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "v89_test_out"))
