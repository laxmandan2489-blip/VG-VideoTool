"""v8.3 V-EDITOR PACK — video banne ke baad uska project Telegram/Worker par rakhna (cloud_run.py se).

Repo bhaari NAHI hota: saari files (awaaz, photo/clip, thumbnail) Telegram me (file_id), sirf chhota JSON
seekha/projects/<id>.json me (Worker likhta hai). Kuch bhi fail ho -> video waise hi aati hai, bas Edit button nahi.
"""
import json
import os
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

MAX_TG = 19 * 1024 * 1024          # bot getFile 20 MB tak hi wapas de sakta hai
TILE_W = 144


def _tg(token, method, data=None, files=None, timeout=60):
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/{method}", data=data, files=files, timeout=timeout)
        return r.json()
    except Exception as e:
        return {"ok": False, "description": str(e)}


def _upload(token, chat, path, name=None):
    """sendDocument (bina awaaz ke) -> (file_id, message_id)."""
    p = Path(path)
    if not p.exists() or p.stat().st_size < 500 or p.stat().st_size > MAX_TG:
        return "", None
    for _ in range(2):
        with open(p, "rb") as f:
            j = _tg(token, "sendDocument", {"chat_id": chat, "disable_notification": "true",
                                            "disable_content_type_detection": "true"},
                    {"document": (name or p.name, f)}, timeout=120)
        if j.get("ok"):
            res = j.get("result") or {}
            doc = res.get("document") or res.get("video") or res.get("audio") or {}
            return doc.get("file_id", ""), res.get("message_id")
        ra = ((j.get("parameters") or {}).get("retry_after"))
        time.sleep(min(10, int(ra or 2)))
    return "", None


def _frame(src, ss, out, w=TILE_W, portrait=True):
    h = int(w * (16 / 9 if portrait else 9 / 16)) // 2 * 2
    vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
    try:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{max(0.0, float(ss or 0)) + 0.3:.2f}", "-i", str(src),
                        "-frames:v", "1", "-vf", vf, "-q:v", "4", str(out)], timeout=40, capture_output=True)
    except Exception:
        pass
    if not Path(out).exists():
        try:
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-frames:v", "1", "-vf", vf, "-q:v", "4",
                            str(out)], timeout=40, capture_output=True)
        except Exception:
            pass
    return Path(out).exists()


def _sprite(tiles, out, cols=10):
    import cv2
    import numpy as np
    ims = [cv2.imread(str(t)) for t in tiles]
    ims = [im for im in ims if im is not None]
    if not ims:
        return False
    h, w = ims[0].shape[:2]
    rows = (len(tiles) + cols - 1) // cols
    can = np.zeros((rows * h, cols * w, 3), np.uint8)
    for k, t in enumerate(tiles):
        im = cv2.imread(str(t))
        if im is None:
            continue
        im = cv2.resize(im, (w, h))
        r, c = divmod(k, cols)
        can[r * h:(r + 1) * h, c * w:(c + 1) * w] = im
    return bool(cv2.imwrite(str(out), can, [cv2.IMWRITE_JPEG_QUALITY, 72]))


def build_and_register(data, token, chat, mode, title, score=None, weak_lines=None, worker_url="", log=print):
    """make_video ka result (data) -> project -> Worker. Return (pid, edit_url) ya ("", "")."""
    t0 = time.time()
    vc = data.get("voice_cache") or {}
    sents = []
    try:
        sents = json.loads(Path(vc.get("sents") or "").read_text(encoding="utf-8"))
    except Exception:
        pass
    if not sents or not token or not chat:
        return "", ""
    portrait = str(mode).upper() != "LONG"
    tmp = Path(tempfile.mkdtemp(prefix="vedit_"))
    msg_ids = []
    # 1) awaaz (opus – chhoti) – re-render me wahi awaaz, wahi timing
    voice_fid = ""
    try:
        mp3 = tmp / "voice.mp3"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(vc.get("wav")), "-c:a", "libmp3lame", "-b:a", "96k", str(mp3)],
                       timeout=120, capture_output=True)
        voice_fid, mid = _upload(token, chat, mp3, "voice.mp3")
        if mid:
            msg_ids.append(mid)
    except Exception as e:
        log(f"   (veditor voice skip: {e})")
    if not voice_fid:
        log("   ⚠️ V-Editor: awaaz upload nahi hui – Edit button nahi lagega")
        return "", ""
    items_all = data.get("items") or {}
    lm = ((data.get("editbrain") or {}).get("line_moves") or {})
    ls_ = ((data.get("editbrain") or {}).get("line_specs") or {})
    lines, jobs, tiles = [], [], []
    total = 0.0
    for i, s in enumerate(sents):
        st = float(s.get("start") or 0)
        en = float(sents[i + 1].get("start") or st) if i + 1 < len(sents) else float(s.get("end") or st + 3)
        total = max(total, en)
        its = []
        for k, it in enumerate((items_all.get(str(i)) or [])[:3]):
            if it.get("kind") not in ("video", "image"):
                continue
            d = {"type": it["kind"], "src": str(it.get("src") or "")[:40], "credit": str(it.get("credit") or "")[:160]}
            if it.get("ss") not in (None, ""):
                try:
                    d["ss"] = round(float(it["ss"]), 2)
                except Exception:
                    pass
            u = str(it.get("url") or "")
            if u.startswith("http"):
                d["url"] = u
            if it.get("yt"):
                d["yt"] = str(it["yt"])[:15]
            pth = it.get("path")
            if pth and Path(str(pth)).exists():
                jobs.append((i, len(its), pth))
                tile = tmp / f"t{len(tiles):03d}.jpg"
                if _frame(pth, d.get("ss"), tile, portrait=portrait):
                    d["tile"] = len(tiles)
                    tiles.append(tile)
            its.append(d)
        _sp = ls_.get(str(i)) or {}
        lines.append({"text": str(s.get("script") or s.get("text") or "").strip(), "start": round(st, 2),
                      "end": round(en, 2), "items": its, "move": "", "auto_move": str(lm.get(str(i)) or ""),
                      "auto_label": str(_sp.get("label") or ""), "auto_year": str(_sp.get("year") or ""), "shot": {}})
    # 2) har visual ki asli file (re-render me bina khoj ke wahi) – 4 ek saath
    def up(job):
        i, k, pth = job
        return i, k, _upload(token, chat, pth)
    with ThreadPoolExecutor(max_workers=4) as ex:
        for i, k, (fid, mid) in ex.map(up, jobs):
            if fid:
                lines[i]["items"][k]["tg_file_id"] = fid
            if mid:
                msg_ids.append(mid)
    # 3) thumbnails ek hi sprite me
    sprite_fid = ""
    sp = tmp / "sprite.jpg"
    if tiles and _sprite(tiles, sp):
        sprite_fid, mid = _upload(token, chat, sp, "sprite.jpg")
        if mid:
            msg_ids.append(mid)
    # 4) chat saaf (files Telegram par rehti hain, message nahi)
    for k in range(0, len(msg_ids), 90):
        _tg(token, "deleteMessages", {"chat_id": chat, "message_ids": json.dumps(msg_ids[k:k + 90])}, timeout=30)
    eb = data.get("editbrain") or {}
    look = eb.get("look") or {}
    proj = {
        "v": 1, "ts": int(time.time()), "mode": "LONG" if not portrait else "SHORT",
        "title": str(title or "")[:120], "category": str(data.get("category") or "")[:30],
        "voice_fid": voice_fid, "duration": round(total, 2),
        "look": look, "caption": {"font": look.get("cap_font", ""), "color": look.get("cap_color", "")},
        "sprite_fid": sprite_fid, "sprite": {"cols": 10, "tw": TILE_W, "th": int(TILE_W * (16 / 9 if portrait else 9 / 16)) // 2 * 2,
                                             "n": len(tiles)},
        "score": score, "weak_lines": list(weak_lines or [])[:20], "lines": lines,
        "sfx_auto": [x for x in (data.get("sfx") or []) if isinstance(x, dict)][:150], "sfx_edit": None,
        "audio_add": [], "music_volume": str(data.get("music_awaaz") or ""),
    }
    pid, url = "", ""
    try:
        r = requests.post((worker_url or "").rstrip("/") + "/veditor-register",
                          json={"_vg_veditor_register": True, "auth": token[:16], "chat_id": chat, "project": proj},
                          timeout=40)
        j = r.json() if r.ok else {}
        pid, url = str(j.get("pid") or ""), str(j.get("url") or "")
    except Exception as e:
        log(f"   (veditor register fail: {e})")
    log(f"   ✏️ V-Editor project: {pid or 'nahi bana'} ({len(lines)} lines, {len(jobs)} files, "
        f"{time.time() - t0:.0f}s)")
    return pid, url
