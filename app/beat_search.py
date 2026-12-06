"""v6.3 BEAT SEARCH – har beat ki apni query se ASLI video/photo (AI kam, asli zyada).

Director ka matching (planner, judge, PASS=7) bilkul waisa hi hai. Ye module sirf JUDGE ke saamne
zyada ASLI candidates rakhta hai:
  - pehle ek line ki saari beats ek hi dher (pool) se chunti thi -> beat 2/3 ki apni cheez kabhi khoji hi nahi jaati thi
  - ab har beat ki q[0] (exact) + q[1] (aasaan) se alag khoj, topic ke hisaab se sahi free source:
      toofan/baadh/bhukamp/space  -> NASA (public domain) + Wikimedia (NOAA ki public photos bhi yahin)
      purana itihaas / yudh / archive -> Archive.org (newsreel) + Wikimedia
      asli insaan (person beat)    -> Wikimedia photo (chehra baad me face_check se milta hai)
      baaki                        -> Pixabay video/photo + Wikimedia
  - thumbnails CLIP se chhaant ke har beat ke sirf ~3 sabse achhe download (samay + disk bachao)
Sab fail-safe: kuch bhi toote to khaali list -> purana tareeka chalta rahega.
style.txt: asli_khoj = nahi  -> band.
"""
import re
import time
from concurrent.futures import ThreadPoolExecutor

from common import log

DISASTER_RE = re.compile(r"\b(hurricane|cyclone|typhoon|storm|tornado|flood|flooding|tsunami|earthquake|volcano|eruption|"
                         r"wildfire|lightning|thunder|satellite|space|planet|orbit|rocket|astronaut|galaxy|moon|sun|solar|"
                         r"earth from space|ocean surface|sea surface|clouds? swirl|weather)\b", re.I)
ARCHIVE_RE = re.compile(r"\b(world war|ww1|ww2|wwii|war|soldiers?|army|troops|19[0-8]\d|1[6-8]\d\d|vintage|historic|"
                        r"ancient|newsreel|independence|colonial|british raj|freedom fighter|empire|medieval|archive)\b", re.I)

STATS = {"beats": 0, "found": 0, "dl": 0, "secs": 0}


def _txt(b):
    return " ".join([str(b.get("show") or "")] + [str(q) for q in (b.get("q") or [])])


def _cands_for(b):
    """Ek beat ke liye (metadata) candidates – bina download."""
    import sources
    try:
        import providers
    except Exception:
        providers = None
    q = [x for x in (b.get("q") or []) if isinstance(x, str) and x.strip()][:3] or [str(b.get("show") or "")[:40]]
    try:                                    # v8.4.1: akela jagah ka naam (Punjab) -> pehchaan wali khoj (Golden Temple)
        import visual_sanity as _vs
        _pq = _vs.place_queries(q[0]) or _vs.place_queries(str(b.get("show") or ""))
        if _pq:
            q = list(dict.fromkeys(_pq[:2] + q))[:3]
    except Exception:
        pass
    typ = str(b.get("type") or "footage")
    t = _txt(b)
    pkey = _KEYS.get("PIXABAY")
    out = []

    def add(lst, src, n):
        for c in (lst or [])[:n]:
            if c and c.get("url"):
                out.append(dict(c, _src=src, _q=q[0]))

    if typ == "person" and b.get("who"):
        add(sources.wikimedia(str(b["who"])), "wikimedia photo", 3)
    if DISASTER_RE.search(t):
        add(sources.nasa_videos(q[0]), "nasa video", 2)
        add(sources.wikimedia_videos(q[0]), "wikimedia video", 2)
        add(sources.nasa(q[0]), "nasa photo", 2)
    if typ == "archive" or ARCHIVE_RE.search(t):
        if providers is not None:
            try:
                add(providers.archive_videos(q[0], n=3), "archive.org video", 3)
            except Exception:
                pass
        add(sources.wikimedia(q[0]), "wikimedia photo", 3)
    if pkey:
        add(sources.pixabay_videos(q[0], pkey), "pixabay video", 4)
        if len(q) > 1:
            add(sources.pixabay_videos(q[1], pkey), "pixabay video", 3)
        add(sources.pixabay_images(q[0], pkey, True), "pixabay photo", 2)
    if not any(c["_src"].startswith("wikimedia") for c in out):
        add(sources.wikimedia(q[0]), "wikimedia photo", 2)
    seen, uniq = set(), []
    for c in out:
        u = str(c.get("url")).split("?")[0]
        if u in seen:
            continue
        seen.add(u)
        uniq.append(c)
    return uniq


def _rank(cands, b):
    """Thumbnail + CLIP se chhaant (sirf order ke liye – asli faisla director ka judge karega)."""
    try:
        import aankh
        import sources
        if not aankh.ready():
            return cands
        texts = [str(b.get("show") or "")] + [str(x) for x in (b.get("q") or [])][:2]
        texts = [x for x in texts if x.strip()] or ["scene"]
        scored = []
        for c in cands:
            th = c.get("thumb") or (c.get("url") if c.get("kind") == "image" else None)
            im = sources._thumb_bytes(th) if th else None
            if not im:
                scored.append((0.20, c))
                continue
            sim, neg = aankh.scores_batch([im], texts)
            v = float(max(sim[0]))
            if float(neg[0]) > v + 0.02:
                v -= 0.05                       # text/logo/talking-head jaisa -> neeche
            scored.append((v, c))
        scored.sort(key=lambda x: -x[0])
        return [c for _, c in scored]
    except Exception:
        return cands


def _materialize(c):
    import sources
    try:
        with sources._lock:
            if c.get("url") in sources._used:
                return None
        try:
            import visual_quality_gate as vqg
            if vqg.is_junk_stock_meta(f"{c.get('title', '')} {c.get('tags', '')} {c.get('credit', '')}"):
                return None
        except Exception:
            vqg = None
        p = sources.download(c)
        if not p:
            return None
        if vqg is not None:
            try:
                ok, _why = vqg.check(p, c["kind"])
                if not ok:
                    return None
            except Exception:
                pass
        with sources._lock:
            sources._used.add(c.get("url"))
        return {"kind": c["kind"], "path": p, "url": c.get("url"), "credit": c.get("credit", ""),
                "src": f"{c['_src']} (beat)", "query": c.get("_q"), "tags": c.get("tags", "")}
    except Exception as e:
        log(f"   (beat khoj download skip: {str(e)[:80]})", show=False)
        return None


_KEYS = {}


def search_all(beats_by_line, keys, have_urls=(), per_beat=3, max_dl=60, budget_s=240, threads=6):
    """beats_by_line = {line_i: [beat, ...]} -> {line_i: [item, ...]} (sirf naye, download ho chuke)."""
    t0 = time.time()
    _KEYS.clear()
    _KEYS.update({k: v for k, v in (keys or {}).items() if v})
    have = {str(u).split("?")[0] for u in have_urls if u}
    jobs = [(i, j, b) for i, bs in beats_by_line.items() for j, b in enumerate(bs or [])
            if isinstance(b, dict) and str(b.get("type") or "footage") not in ("map", "explain")]
    STATS.update(beats=len(jobs), found=0, dl=0)
    if not jobs:
        return {}

    def meta(job):
        i, j, b = job
        if time.time() - t0 > budget_s * 0.45:
            return i, j, b, []
        try:
            cs = [c for c in _cands_for(b) if str(c.get("url")).split("?")[0] not in have]
            try:                            # v8.4.1: 'Kingfisher in Ludhiana' jaisi photo (jaanwar/kachra) jab line me baat nahi
                import visual_sanity as _vs
                _ctx = _txt(b) + " " + str(b.get("line") or "")
                cs = [c for c in cs if not _vs.mismatch(f"{c.get('title', '')} {c.get('tags', '')} {c.get('credit', '')} "
                                                        f"{c.get('url', '')}", _ctx)]
            except Exception:
                pass
            try:                            # v8.9: galat desh (Dubai/Burj Khalifa) / India Gate spam / ret-phone metadata se hi
                import v89_guard as _v89
                _ctx2 = _txt(b) + " " + str(b.get("line") or "")
                cs = [c for c in cs if not _v89.meta_reject(f"{c.get('title', '')} {c.get('tags', '')} {c.get('credit', '')} "
                                                            f"{c.get('url', '')}", _ctx2)]
            except Exception:
                pass
            return i, j, b, _rank(cs, b)
        except Exception:
            return i, j, b, []

    with ThreadPoolExecutor(max_workers=threads) as ex:
        metas = list(ex.map(meta, jobs))
    picks = []
    taken = set()
    for i, j, b, cs in metas:
        STATS["found"] += len(cs)
        vids = [c for c in cs if c.get("kind") == "video"]
        imgs = [c for c in cs if c.get("kind") == "image"]
        if str(b.get("type")) == "person":                              # asli insaan: uski asli photo pehle
            imgs = [c for c in imgs if c.get("_src", "").startswith("wikimedia")] + \
                   [c for c in imgs if not c.get("_src", "").startswith("wikimedia")]
            chosen = (imgs[:2] + vids[:1])[:per_beat]
        else:
            chosen = (vids[:max(1, per_beat - 1)] + imgs[:1])[:per_beat]   # video pehle, ek asli photo backup
        if len(chosen) < per_beat:
            chosen += [c for c in vids[len(chosen):] + imgs[1:] if c not in chosen][:per_beat - len(chosen)]
        for c in chosen:
            u = str(c.get("url")).split("?")[0]
            if u in taken:
                continue
            taken.add(u)
            picks.append((i, c))
    picks = picks[:max_dl]
    out = {}

    def dl(x):
        i, c = x
        if time.time() - t0 > budget_s:
            return i, None
        return i, _materialize(c)

    with ThreadPoolExecutor(max_workers=threads) as ex:
        for i, it in ex.map(dl, picks):
            if it:
                out.setdefault(i, []).append(it)
                STATS["dl"] += 1
    STATS["secs"] = round(time.time() - t0)
    return out
