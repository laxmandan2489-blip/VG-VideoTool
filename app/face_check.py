"""v6.3 ASLI CHEHRA CHECK (free, OpenCV YuNet + SFace) – "Samay Raina ki jagah koi aur" jaisi galti rokne ke liye.

Kaam:
  1) Wikipedia se us insaan ki asli photo (reference) -> uska chehra-vector
  2) Candidate frame me chehre dhoondho -> har chehre ka vector -> reference se milao (cosine)
  3) Frame me chehre hain par koi bhi match nahi -> "galat insaan" (director use reject karta hai)
     Frame me chehra hi nahi (B-roll, haath, building) -> koi faisla nahi (None)
Sab fail-safe: model download / opencv / Wikipedia kuch bhi na mile -> None (purana tareeka chalta hai).
style.txt: chehra_check = nahi -> band.
"""
import threading
from pathlib import Path

from common import log

MODELS = {
    "det": ("face_detection_yunet_2023mar.onnx", [
        "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx",
        "https://huggingface.co/opencv/face_detection_yunet/resolve/main/face_detection_yunet_2023mar.onnx",
    ]),
    "rec": ("face_recognition_sface_2021dec.onnx", [
        "https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx",
        "https://huggingface.co/opencv/face_recognition_sface/resolve/main/face_recognition_sface_2021dec.onnx",
    ]),
}
MATCH = 0.363          # SFace cosine: OpenCV ka sujhaya hua "same insaan" threshold
NO_MATCH = 0.25        # isse kam = pakka alag insaan
_ST = {"ok": None, "det": None, "rec": None, "why": ""}
_REF = {}
_LOCK = threading.Lock()


def _dir():
    try:
        from common import TOOL
        d = Path(TOOL) / "temp" / "face_models"
    except Exception:
        d = Path("/tmp/face_models")
    d.mkdir(parents=True, exist_ok=True)
    return d


def _get_model(name, urls):
    import requests
    p = _dir() / name
    if p.exists() and p.stat().st_size > 100_000:
        return p
    for u in urls:
        try:
            r = requests.get(u, timeout=60, allow_redirects=True, headers={"User-Agent": "VG-VideoTool/6.3"})
            if r.status_code == 200 and len(r.content) > 100_000 and not r.content[:200].startswith(b"version https://git-lfs"):
                p.write_bytes(r.content)
                return p
        except Exception:
            continue
    return None


def ready():
    with _LOCK:
        if _ST["ok"] is not None:
            return _ST["ok"]
        try:
            import cv2
            det = _get_model(*MODELS["det"])
            rec = _get_model(*MODELS["rec"])
            if not det or not rec:
                _ST.update(ok=False, why="face model download nahi hua")
                return False
            _ST["det"] = cv2.FaceDetectorYN.create(str(det), "", (320, 320), 0.8, 0.3, 5000)
            _ST["rec"] = cv2.FaceRecognizerSF.create(str(rec), "")
            _ST["ok"] = True
        except Exception as e:
            _ST.update(ok=False, why=str(e)[:80])
        if not _ST["ok"]:
            log(f"   (chehra check band: {_ST['why']})", show=False)
        return _ST["ok"]


def _bgr(pil_im):
    import numpy as np
    a = np.asarray(pil_im.convert("RGB"))
    return a[:, :, ::-1].copy()


def _faces(img):
    det = _ST["det"]
    h, w = img.shape[:2]
    with _LOCK:
        det.setInputSize((w, h))
        _, faces = det.detect(img)
    if faces is None:
        return []
    return [f for f in faces if f[2] * f[3] >= (min(w, h) * 0.06) ** 2]   # bahut chhote (bheed) chehre nahi


def _feat(img, face):
    rec = _ST["rec"]
    with _LOCK:
        al = rec.alignCrop(img, face)
        return rec.feature(al)


def _match(f1, f2):
    import cv2
    with _LOCK:
        return float(_ST["rec"].match(f1, f2, cv2.FaceRecognizerSF_FR_COSINE))


def reference(name):
    """Wikipedia ki photo se reference chehra (cache)."""
    key = str(name or "").strip().lower()
    if not key:
        return None
    if key in _REF:
        return _REF[key]
    _REF[key] = None
    if not ready():
        return None
    try:
        import io
        import urllib.parse
        import requests
        from PIL import Image
        hdr = {"User-Agent": "VG-VideoTool/6.3 (face check)"}
        u = "https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(str(name).strip().replace(" ", "_"))
        d = requests.get(u, timeout=8, headers=hdr).json()
        src = ((d.get("thumbnail") or {}).get("source") or (d.get("originalimage") or {}).get("source"))
        if not src:
            return None
        im = Image.open(io.BytesIO(requests.get(src, timeout=15, headers=hdr).content)).convert("RGB")
        if max(im.size) < 400:
            im = im.resize((im.width * 2, im.height * 2))
        img = _bgr(im)
        fs = _faces(img)
        if len(fs) != 1:                      # group photo / chehra nahi -> bharosemand reference nahi
            return None
        _REF[key] = _feat(img, fs[0])
    except Exception as e:
        log(f"   (chehra reference skip {name}: {str(e)[:60]})", show=False)
    return _REF[key]


def check(pil_im, name):
    """True = sahi insaan dikh raha, False = chehre hain par ye insaan nahi, None = pata nahi / chehra nahi."""
    try:
        ref = reference(name)
        if ref is None:
            return None
        img = _bgr(pil_im)
        fs = _faces(img)
        if not fs:
            return None
        best = max(_match(ref, _feat(img, f)) for f in fs[:6])
        if best >= MATCH:
            return True
        if best < NO_MATCH:
            return False
        return None
    except Exception:
        return None
