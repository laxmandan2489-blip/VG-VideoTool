"""v8.0 Editor Brain — Pixabay se GREEN SCREEN cheezein (dhuaan, dhamaka, aag, dhool, chingari, kagaz)
khud dhoondho, hara rang hatao, aur jhatke wale shabd pe scene me lagao.

- Aapki PIXABAY key se (pehle se lagi hai). Download ek baar -> clip_library/gsfx/ (GitHub cache me bachta hai).
- Har download jaancha jata hai: sach me hara background hai? beech me koi cheez hai? warna phenk do.
- Har impact ke 3-4 alag clip rakhte hain -> har video me alag.
"""
import json
import random
import subprocess
import threading
from pathlib import Path

import numpy as np
import cv2

QUERIES = {
    "smoke": ["smoke green screen", "black smoke green screen", "smoke effect green screen"],
    "explosion": ["explosion green screen", "blast green screen", "explosion effect green screen"],
    "fire": ["fire green screen", "flames green screen"],
    "dust": ["dust particles green screen", "dust explosion green screen"],
    "sparks": ["sparks green screen", "electric sparks green screen"],
    "paper": ["paper falling green screen", "money falling green screen", "papers flying green screen"],
}
_LOCK = threading.Lock()


def _dir(tool_root):
    d = Path(tool_root) / "clip_library" / "gsfx"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _index(tool_root):
    p = _dir(tool_root) / "index.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_index(tool_root, idx):
    try:
        (_dir(tool_root) / "index.json").write_text(json.dumps(idx, indent=1), encoding="utf-8")
    except Exception:
        pass


def green_mask(bgr):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    g = ((h >= 35) & (h <= 88) & (s >= 70) & (v >= 45)).astype(np.float32)
    b, gg, r = bgr[:, :, 0].astype(np.int16), bgr[:, :, 1].astype(np.int16), bgr[:, :, 2].astype(np.int16)
    g = np.maximum(g, ((gg - np.maximum(r, b)) > 45).astype(np.float32))
    return g


def key_frame(bgr):
    """Returns BGRA with green removed + despill."""
    m = green_mask(bgr)
    m = cv2.GaussianBlur(m, (0, 0), 1.4)
    a = np.clip((1.0 - m) * 1.15 - 0.08, 0, 1)
    out = np.empty((bgr.shape[0], bgr.shape[1], 4), np.uint8)
    b, g, r = bgr[:, :, 0], bgr[:, :, 1], bgr[:, :, 2]
    g2 = np.minimum(g, np.maximum(r, b))                     # despill
    out[:, :, 0], out[:, :, 1], out[:, :, 2] = b, g2, r
    out[:, :, 3] = (a * 255).astype(np.uint8)
    return out


def _probe_frame(path, t=0.4, w=320):
    try:
        r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{t:.2f}", "-i", str(path), "-frames:v", "1",
                            "-vf", f"scale={w}:-2", "-f", "image2pipe", "-vcodec", "png", "-"],
                           capture_output=True, timeout=30)
        if not r.stdout:
            return None
        return cv2.imdecode(np.frombuffer(r.stdout, np.uint8), cv2.IMREAD_COLOR)
    except Exception:
        return None


def _valid(path, dur):
    f0 = _probe_frame(path, 0.1)
    fm = _probe_frame(path, max(0.3, dur * 0.45))
    if f0 is None or fm is None:
        return False
    g0 = green_mask(f0).mean()
    gm = green_mask(fm).mean()
    obj = 1.0 - gm
    return g0 > 0.30 and 0.03 < obj < 0.85


def ensure(tool_root, impact, pixabay_key, log=None, want=3):
    """Is impact ke liye kam se kam 2-3 jaanche hue clip cache me ho. Returns list of paths."""
    log = log or (lambda m, show=True: print(m))
    if impact not in QUERIES:
        return []
    with _LOCK:
        idx = _index(tool_root)
        have = [p for p in idx.get(impact, []) if Path(p["path"]).exists()]
        if len(have) >= 2 or not pixabay_key:
            return [p["path"] for p in have]
        try:
            import requests
        except Exception:
            return [p["path"] for p in have]
        seen = {p.get("id") for p in have}
        for q in QUERIES[impact]:
            if len(have) >= want:
                break
            try:
                r = requests.get("https://pixabay.com/api/videos/", timeout=20,
                                 params={"key": pixabay_key, "q": q, "per_page": 12, "safesearch": "true"})
                hits = (r.json() or {}).get("hits") or []
            except Exception as e:
                log(f"   (green screen search fail '{q}': {str(e)[:60]})", show=True)
                continue
            for hit in hits:
                if len(have) >= want:
                    break
                hid = hit.get("id")
                dur = float(hit.get("duration") or 0)
                if hid in seen or not (1.5 <= dur <= 25):
                    continue
                vids = hit.get("videos") or {}
                url = (vids.get("medium") or {}).get("url") or (vids.get("small") or {}).get("url")
                if not url:
                    continue
                out = _dir(tool_root) / f"{impact}_{hid}.mp4"
                try:
                    vr = requests.get(url, timeout=60)
                    if vr.status_code != 200 or len(vr.content) < 30000:
                        continue
                    out.write_bytes(vr.content)
                except Exception:
                    continue
                if _valid(out, dur):
                    have.append({"id": hid, "path": str(out), "dur": dur, "q": q})
                    seen.add(hid)
                    log(f"   🟩 green screen mila: {impact} ({q}) #{hid}", show=False)
                else:
                    try:
                        out.unlink()
                    except Exception:
                        pass
        idx[impact] = have
        _save_index(tool_root, idx)
        return [p["path"] for p in have]


class Overlay:
    """Ek green-screen clip ko frame-by-frame (keyed BGRA) padho — memory kam."""

    def __init__(self, path, w, h, fps=30, start=0.0):
        self.w, self.h = int(w) // 2 * 2, int(h) // 2 * 2
        self.p = subprocess.Popen(
            ["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{start:.2f}", "-i", str(path),
             "-vf", f"scale={self.w}:{self.h}:force_original_aspect_ratio=increase,crop={self.w}:{self.h},fps={fps}",
             "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.n = self.w * self.h * 3
        self.done = False

    def next(self):
        if self.done:
            return None
        buf = self.p.stdout.read(self.n)
        if not buf or len(buf) < self.n:
            self.done = True
            self.close()
            return None
        fr = np.frombuffer(buf, np.uint8).reshape(self.h, self.w, 3)
        return key_frame(fr)

    def close(self):
        try:
            self.p.stdout.close()
            self.p.kill()
        except Exception:
            pass


def pick(paths, seed):
    if not paths:
        return None
    return random.Random(seed).choice(paths)
