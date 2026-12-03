"""v6.7 VISUAL PLANNER – "🔎 Tool ki poori khoj" (GitHub Actions pe, aapke TOOL ke apne search engine se).

Auto video me jo engine chalta hai, wahi ab manual planner ke liye: har line ke har beat ke liye
  Pixabay video/photo, Wikimedia, NASA, Archive.org   (beat_search._cands_for – bina download)
  YouTube  (Creative Commons = asli clip;  baaki = copyright-safe screenshot, tile pe likha)
  X/Twitter + Pinterest video (social_visuals.find_pages + yt-dlp -J, sirf metadata/thumbnail)
  Pinterest photos
  🗺 cinematic map (jagah ka naam mila to)
Sab ke URL + thumbnail Worker ko bheje jaate hain (seekha/vplans/<id>_c<k>.json) -> phone pe planner me dikhte hain.
Render ke waqt vplan_runner wahi URL / wahi second kaat ke lagata hai.

Chalana: cloud_run.py "VPLAN_SEARCH: <batch_id>" pe -> python app/vplan_search.py <batch_id>
"""
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TOOL, log, read_keys  # noqa: E402

WORKER = os.environ.get("VG_WORKER_URL", "https://vg-bots.laxmandan2489.workers.dev").rstrip("/")
UA = {"User-Agent": "VG-VideoTool/6.7 (vplan-search)"}
GEAR = re.compile(r"\b(camera|lens|tripod|photographer|studio light|microphone|subscribe|logo|icon|vector|clipart|"
                  r"illustration|cartoon)\b", re.I)
MAP_WORDS = re.compile(r"\b(map|outline|location|border|satellite|aerial map)\b", re.I)


def _tg(text):
    tok, chat = (os.environ.get("TG_TOKEN") or "").strip(), (os.environ.get("TG_CHAT_ID") or "").strip()
    if not (tok and chat):
        return
    try:
        import requests
        requests.post(f"https://api.telegram.org/bot{tok}/sendMessage", data={"chat_id": chat, "text": text[:3900]},
                      timeout=20)
    except Exception:
        pass


def _post_worker(payload):
    tok = (os.environ.get("TG_TOKEN") or "").strip()
    if not tok:
        return False
    try:
        import requests
        payload = dict(payload, _vg_vplan_cands=True, auth=tok[:16])
        r = requests.post(WORKER + "/vplan-cands", json=payload, timeout=60)
        return r.ok
    except Exception as e:
        log(f"   ⚠️ worker ko khoj nahi bheji: {e}")
        return False


def _load_batch(batch):
    p = TOOL / "seekha" / "vplans" / f"{batch}.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    import vplan_runner
    return vplan_runner._load_batch(batch)


def _relax(q):
    w = [x for x in re.findall(r"[A-Za-z0-9]+", q or "") if len(x) > 1]
    out = [q]
    if len(w) > 3:
        out.append(" ".join(w[:3]))
    if len(w) > 2:
        out.append(" ".join(w[-2:]))
    return [x for x in dict.fromkeys(out) if x and x.strip()]


def _norm(c, src, beat):
    url = str(c.get("url") or "")
    thumb = str(c.get("thumb") or (url if c.get("kind") == "image" else "") or "")
    if not url.startswith("http") or not thumb.startswith("http"):
        return None
    meta = f"{c.get('title', '')} {c.get('tags', '')} {c.get('credit', '')}"
    if GEAR.search(meta) and not GEAR.search(beat):
        return None
    return {"type": "video" if c.get("kind") == "video" else "image", "url": url, "thumb": thumb, "src": src,
            "credit": str(c.get("credit") or "")[:160], "beat": beat[:60],
            "dur": round(float(c.get("duration") or c.get("duration_seconds") or 0), 1) or None}


def stock_for(beat):
    """beat_search ka asli engine (Pixabay / Wikimedia / NASA / Archive) – relax karte hue."""
    import beat_search
    out = []
    for q in _relax(beat):
        try:
            cs = beat_search._cands_for({"show": beat, "q": [q] + _relax(q)[1:2], "type": "footage"})
        except Exception:
            cs = []
        for c in cs:
            n = _norm(c, str(c.get("_src") or "stock").replace(" (beat)", ""), beat)
            if n:
                out.append(n)
        if sum(1 for x in out if x["type"] == "video") >= 3 and len(out) >= 5:
            break
    return out


def youtube_for(q, key, cc_only=False, limit=4):
    """Creative Commons = asli video clip; baaki = screenshot (Content ID se bachav)."""
    out = []
    if not key:
        return out
    try:
        import yt_clips
        seen = set()
        for lic in (("creativeCommon",) if cc_only else ("creativeCommon", "any")):
            r = yt_clips._api("search", {"part": "snippet", "q": q, "type": "video", "maxResults": limit,
                                         "videoLicense": lic, "safeSearch": "moderate"}, key) or {}
            for it in r.get("items") or []:
                vid = (it.get("id") or {}).get("videoId")
                sn = it.get("snippet") or {}
                if not vid or vid in seen:
                    continue
                seen.add(vid)
                ch, ti = sn.get("channelTitle", ""), sn.get("title", "")
                if GEAR.search(ti) and not GEAR.search(q):
                    continue
                risk = lic != "creativeCommon" and yt_clips.is_copyright_risk(ch, ti)
                out.append({"type": "image" if risk else "video", "yt": vid, "ss": 0,
                            "url": f"https://www.youtube.com/watch?v={vid}",
                            "thumb": f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg",
                            "src": "youtube screenshot" if risk else "youtube",
                            "credit": f"YouTube: {ti[:70]} – {ch[:40]}", "beat": q[:60], "title": ti[:90]})
            if len(out) >= limit:
                break
    except Exception as e:
        log(f"   (planner youtube skip: {str(e)[:80]})", show=False)
    return out


def _meta_page(page):
    """X / Pinterest post -> thumbnail + duration (bina download)."""
    try:
        import social_visuals as sv
        try:
            import cookie_jar
            ck = cookie_jar.for_url(page)
        except Exception:
            ck = []
        r = sv._ytdlp(ck + ["-J", "--no-playlist", page], 25)
        if r.returncode != 0 or not r.stdout.strip():
            return None
        j = json.loads(r.stdout)
        if j.get("_type") == "playlist" and j.get("entries"):
            j = next((e for e in j["entries"] if e), j)
        if "youtube" in str(j.get("extractor_key") or "").lower():
            return None
        th = j.get("thumbnail") or ""
        dur = float(j.get("duration") or 0)
        if not th or (dur and dur < 1.5):
            return None
        pl = "x" if ("x.com" in page or "twitter.com" in page) else "pinterest"
        return {"type": "video", "url": page, "page": page, "thumb": th, "src": pl, "dur": round(dur, 1) or None,
                "credit": f"{'Twitter/X' if pl == 'x' else 'Pinterest'}: {str(j.get('uploader') or '')[:40]} ({page})",
                "title": str(j.get("title") or j.get("description") or "")[:90]}
    except Exception:
        return None


def social_for(q, budget):
    out = []
    try:
        import social_visuals as sv
        pages = []
        for kd, n in (("x", 2), ("pin", 2)):
            if time.time() > budget:
                break
            try:
                pages += sv.find_pages(q, kd, limit=n)
            except Exception:
                pass
        for pg in pages:
            if time.time() > budget:
                break
            m = _meta_page(pg)
            if m:
                m["beat"] = q[:60]
                out.append(m)
        if time.time() < budget:
            for c in (sv.pinterest_images(q, limit=2) or []):
                n = _norm(c, "pinterest", q)
                if n:
                    out.append(n)
    except Exception as e:
        log(f"   (planner social skip: {str(e)[:80]})", show=False)
    return out


def map_for(text, beats):
    """Line me jagah ho to cinematic map ka sujhaav (tool ka apna satellite zoom engine)."""
    place = ""
    for b in beats:
        if MAP_WORDS.search(b):
            place = MAP_WORDS.sub(" ", b)
            place = re.sub(r"\s{2,}", " ", place).strip()
            break
    if not place:
        try:
            import director
            if director.GEO_RE.search(text or ""):
                caps = re.findall(r"\b[A-Za-z][a-z]{3,}\b", " ".join(beats))
                place = " ".join(caps[:2])
        except Exception:
            pass
    if not place:
        return []
    place = place.title()[:40]
    return [{"type": "map", "place": place, "style": "zoom", "src": "map",
             "thumb": "", "credit": "Map data: OpenStreetMap / satellite", "beat": f"map {place}"}]


def clip_filter(cands, word):
    """v6.8 AI AANKH: thumbnail me sach me `word` hai? Nahi to bahar. Bolta hua aadmi / text screen bhi bahar.
    Return (kept, rejected_count, used_clip)."""
    real = [c for c in cands if c.get("type") in ("video", "image") and c.get("thumb")]
    other = [c for c in cands if c not in real]
    if len(real) < 1:
        return cands, 0, False
    try:
        import aankh
        import sources
        if not aankh.ready():
            return cands, 0, False
        with ThreadPoolExecutor(max_workers=6) as ex:
            ims = list(ex.map(lambda c: sources._thumb_bytes(c["thumb"]), real))
        idx = [k for k, b in enumerate(ims) if b]
        if not idx:
            return cands, 0, False
        sim, neg = aankh.scores_batch([ims[k] for k in idx], [word])
        best = float(sim[:, 0].max())
        kept, rej = [], len(real) - len(idx)          # thumbnail hi na khule = bahar
        for j, k in enumerate(idx):
            sc, ng = float(sim[j, 0]), float(neg[j])
            if sc >= max(0.205, best - 0.05) and sc > ng - 0.005:
                kept.append(dict(real[k], clip=round(sc, 3)))
            else:
                rej += 1
        kept.sort(key=lambda c: -c["clip"])
        return other + kept, rej, True
    except Exception as e:
        log(f"   (aankh filter skip: {str(e)[:80]})", show=False)
        return cands, 0, False


def _srcs(cs):
    from collections import Counter
    c = Counter(str(x.get("src") or x.get("type")) for x in cs)
    return ", ".join(f"{k} {v}" for k, v in c.most_common(5))


def search_word(w, line, ykey, deadline, specific=""):
    """Ek shabd (jaise 'airport' / 'Assam') ki saadi khoj + AI aankh se chhaant."""
    en, kind = str(w.get("en") or "").strip(), str(w.get("kind") or "thing")
    if not en or en == "number counter":
        return [], {"word": w.get("hi") or en, "q": en, "found": 0, "kept": 0, "rej": 0, "src": "number – ✨ Explainer lo", "clip": False}
    cands = []
    if kind == "place":
        cands.append({"type": "map", "place": en, "style": "zoom", "src": "map", "credit": "Map data: OpenStreetMap / satellite"})
        try:
            import sources
            for c in (sources.wikimedia(en) or [])[:4]:
                n = _norm(c, "wikimedia photo", en)
                if n:
                    cands.append(n)
        except Exception:
            pass
        cands += stock_for(f"{en} landscape")
    elif kind == "person":
        try:
            import sources
            for c in (sources.wikimedia(en) or [])[:4]:
                n = _norm(c, "wikimedia photo", en)
                if n:
                    cands.append(n)
        except Exception:
            pass
        if time.time() < deadline:
            cands += youtube_for(en, ykey, limit=3)
    else:
        cands += stock_for(en)
        named = bool(re.search(r"\d|[A-Z]", w.get("hi") or "")) or bool(re.search(r"\d", en))
        if time.time() < deadline:
            cands += youtube_for(en, ykey, cc_only=not named, limit=3)
    if specific and time.time() < deadline - 40:          # asli khabar wala footage: "Silchar airport" (YouTube/X/Pinterest)
        cands += youtube_for(specific, ykey, limit=2)
        cands += social_for(specific, min(deadline - 40, time.time() + 45))
    found = len(cands)
    kept, rej, used = clip_filter(cands, en)
    for c in kept:
        c["word"] = en
    vids = [c for c in kept if c["type"] == "video"]
    rest = [c for c in kept if c["type"] != "video"]
    maps = [c for c in rest if c["type"] == "map"]
    out = maps + vids[:6] + [c for c in rest if c["type"] != "map"][:4]
    return out, {"word": w.get("hi") or en, "q": en + (f" + {specific}" if specific else ""), "found": found,
                 "kept": len(out), "rej": rej, "src": _srcs(out), "clip": used}


def search_line_words(line, ykey, deadline):
    words = [w for w in (line.get("words") or []) if isinstance(w, dict) and w.get("en")][:4]
    if not words:
        return None
    places = [w["en"] for w in words if w.get("kind") == "place"]
    things = [w["en"] for w in words if w.get("kind") in ("thing", "action")]
    specific = f"{places[0]} {things[0]}" if places and things else ""
    cands, diag = [], []
    for k, w in enumerate(words):
        sp = specific if (specific and w.get("en") == things[0]) else ""
        cs, dg = search_word(w, line, ykey, deadline, specific=sp)
        cands += cs
        diag.append(dg)
    seen, uniq = set(), []
    for c in cands:
        key = str(c.get("yt") or c.get("url") or ("map:" + c.get("place", ""))).split("?")[0]
        if key in seen:
            continue
        seen.add(key)
        uniq.append(c)
    return uniq[:30], diag


def search_line(line, ykey, deadline):
    beats = [b for b in (line.get("beats") or []) if str(b).strip()][:3] or [line.get("text", "")[:40]]
    cands = []
    cands += map_for(line.get("text", ""), beats)
    for b in beats:
        cands += stock_for(b)
    if time.time() < deadline:
        cands += youtube_for(beats[0], ykey)
    if time.time() < deadline - 60:
        cands += social_for(beats[0], min(deadline - 60, time.time() + 70))
    seen, uniq = set(), []
    for c in cands:
        k = c.get("yt") or c.get("url") or ("map:" + c.get("place", ""))
        k = str(k).split("?")[0]
        if k in seen:
            continue
        seen.add(k)
        uniq.append(c)
    order = {"map": 0, "video": 1, "image": 2}
    uniq.sort(key=lambda c: (order.get(c["type"], 3), 0 if c["src"] in ("youtube", "x", "pinterest") else 1))
    return uniq[:24]


def main(batch):
    t0 = time.time()
    keys = read_keys()
    ykey = keys.get("YOUTUBE") or keys.get("YOUTUBEAPI") or keys.get("YOUTUBEAPIKEY") or os.environ.get("YOUTUBE_KEY")
    try:
        import ai
        ai.BACKUP["keys"] = {k: keys[k] for k in ("GROQ", "OPENROUTER") if keys.get(k)}
    except Exception:
        pass
    try:                                   # v7.0 BUG FIX: Pixabay key planner ki khoj tak pahunchti hi nahi thi
        import beat_search                 # ("runway" / "airplane" jaise aam shabd pe bhi 0 visual)
        beat_search._KEYS.clear()
        beat_search._KEYS.update({k: v for k, v in (keys or {}).items() if v})
        if not beat_search._KEYS.get("PIXABAY") and os.environ.get("PIXABAY_KEY"):
            beat_search._KEYS["PIXABAY"] = os.environ["PIXABAY_KEY"].strip()
    except Exception as _bk:
        log(f"   (planner pixabay key set skip: {_bk})", show=False)
    data = _load_batch(batch)
    scripts = (data or {}).get("scripts") or []
    if not scripts:
        _tg(f"❌ Visual Planner khoj: batch {batch} nahi mila (pehle Save dabao)")
        return 1
    n_lines = sum(len(s.get("lines") or []) for s in scripts)
    _tg(f"🔎 Visual Planner: {len(scripts)} script, {n_lines} lines – tool ki poori khoj shuru "
        f"(YouTube / X / Pinterest / Pixabay / Wikimedia / NASA / Archive / map)...")
    budget = float(os.environ.get("VG_VPLAN_SEARCH_MIN", "14")) * 60
    tot = {"video": 0, "image": 0, "map": 0, "youtube": 0, "x": 0, "pinterest": 0}
    for k, sc in enumerate(scripts):
        lines = sc.get("lines") or []
        left = max(120.0, (t0 + budget - time.time()) / max(1, len(scripts) - k))
        deadline = time.time() + left

        def job(li):
            r = search_line_words(li, ykey, deadline)      # v6.8: shabd-wise (saadi) khoj + AI aankh
            if r is not None:
                return r
            return search_line(li, ykey, deadline), []
        with ThreadPoolExecutor(max_workers=3) as ex:
            res2 = list(ex.map(job, lines))
        res = [r[0] for r in res2]
        diags = [r[1] for r in res2]
        for cs in res:
            for c in cs:
                tot[c["type"]] = tot.get(c["type"], 0) + 1
                if c["src"] in ("youtube", "x", "pinterest"):
                    tot[c["src"]] += 1
        ok = _post_worker({"batch_id": batch, "k": k, "lines": [{"cands": cs, "diag": dg} for cs, dg in zip(res, diags)]})
        log(f"   🔎 script {k + 1}/{len(scripts)}: {sum(len(c) for c in res)} visual ({'bheja ✓' if ok else 'bhejna FAIL'})")
    _post_worker({"batch_id": batch, "done": True, "n": len(scripts), "stats": tot})
    _tg(f"✅ Khoj poori ({round((time.time() - t0) / 60, 1)} min): {tot['video']} video "
        f"(YouTube {tot['youtube']}, X {tot['x']}, Pinterest {tot['pinterest']}), {tot['image']} photo, {tot['map']} map.\n"
        "Planner wala page dobara kholo / refresh karo – har line pe naye visuals aa gaye hain.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ""))
