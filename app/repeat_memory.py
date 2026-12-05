"""v6.6 CROSS-VIDEO REPEAT MEMORY – pichhli videos me jo stock clip / photo lag chuki, wo agli videos me
dobara pehle na aaye (Pexels/Pixabay pe "airplane" search karo to har baar wahi top clip aati thi).

File: clip_library/used_history.json (GitHub Actions cache me bachti hai – make_video.yml ka "Clip library" step).
Har video ke baad record() -> aakhri 40 videos ke URL + photo ka dHash.
Band karna ho: style.txt me  repeat_memory = nahi
"""
import json
import threading
import time
from pathlib import Path

from common import TOOL, log

FILE = TOOL / "clip_library" / "used_history.json"
KEEP_VIDEOS = 40
_S = {"rows": None, "urls": None, "hashes": None}
_L = threading.Lock()


def _key(it):
    u = str((it or {}).get("url") or (it or {}).get("src_url") or "").strip().lower()
    if not u:
        return ""
    u = u.split("#")[0]
    for cut in ("&t=", "?t="):
        if "youtube.com" in u and cut in u:
            u = u.split(cut)[0]
    return u


def load():
    with _L:
        if _S["rows"] is None:
            try:
                _S["rows"] = json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else []
            except Exception:
                _S["rows"] = []
            _S["urls"] = {u for r in _S["rows"] for u in r.get("urls", [])}
            _S["hashes"] = [h for r in _S["rows"] for h in r.get("hashes", [])]
        return _S["rows"]


def recent(it):
    """True = ye clip pichhli 40 videos me lag chuki hai."""
    load()
    k = _key(it)
    return bool(k) and k in (_S["urls"] or set())


def recent_hash(h, thr=6):
    load()
    if h is None:
        return False
    return any(bin(int(h) ^ int(x)).count("1") <= thr for x in (_S["hashes"] or []))


def record(items, title=""):
    """Video bante hi: is video me lagi asli (stock/YouTube/library) clips yaad rakho."""
    load()
    urls, hashes = [], []
    for it in items or []:
        if not isinstance(it, dict):
            continue
        src = str(it.get("src", "")).lower()
        if any(x in src for x in ("kinetic", "card", "map", "explainer", "chehra", "aapki", "aapka chuna")):
            continue
        k = _key(it)
        if k:
            urls.append(k)
        if it.get("kind") == "image" and "flux" not in src:
            try:
                from PIL import Image
                from unique_guard import _dhash
                hashes.append(int(_dhash(Image.open(it["path"]).convert("RGB"))))
            except Exception:
                pass
    if not urls and not hashes:
        return 0
    with _L:
        rows = (_S["rows"] or []) + [{"t": int(time.time()), "title": str(title)[:60],
                                       "urls": list(dict.fromkeys(urls))[:120], "hashes": hashes[:60]}]
        rows = rows[-KEEP_VIDEOS:]
        _S["rows"] = rows
        _S["urls"] = {u for r in rows for u in r.get("urls", [])}
        _S["hashes"] = [h for r in rows for h in r.get("hashes", [])]
        try:
            FILE.parent.mkdir(parents=True, exist_ok=True)
            FILE.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        except Exception as e:
            log(f"   (repeat memory save fail: {e})", show=False)
    return len(urls)
