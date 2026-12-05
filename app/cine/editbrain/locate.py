"""v8.0 Editor Brain — photo ke ANDAR dekho: subject kahan hai?

Ab tak tool photo par andha zoom karta tha (aadha chehra / khaali deewar). Ab:
  1) insaan -> chehra dhoondho (YuNet, warna OpenCV Haar) -> sir+kandhe ka dabba
  2) cheez/jagah -> CLIP (AI aankh, pehle se tool me) se photo ke tukde jaancho: kaunsa tukda subject se milta hai
  3) kuch na mile -> 'dhyan kheenchne wala hissa' (saliency: kinare/rang ka ghanapan)
Sab muft, sab laptop/cloud CPU pe. Kuch bhi fail ho to beech ka hissa.
"""
import re
import threading

import numpy as np
import cv2

_CACHE = {}
_LOCK = threading.Lock()
_HAAR = {}

PERSON_WORDS = re.compile(r"\b(portrait|man|woman|person|leader|minister|actor|actress|ceo|founder|businessman|"
                          r"politician|president|prime|soldier|officer|player|cricketer|singer|scientist|people|"
                          r"face|smiling|speech|speaking|boy|girl|king|queen|emperor|army|police|doctor)\b", re.I)


def looks_like_person(subject, who=""):
    return bool(who) or bool(PERSON_WORDS.search(str(subject or "")))


def _faces(img):
    try:
        import face_check as fc
        if fc.ready():
            fs = fc._faces(img)
            if fs is not None and len(fs):
                return [(int(f[0]), int(f[1]), int(f[2]), int(f[3])) for f in fs]
    except Exception:
        pass
    try:
        if "c" not in _HAAR:
            _HAAR["c"] = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        s = 640 / max(g.shape)
        gs = cv2.resize(g, None, fx=s, fy=s) if s < 1 else g
        rs = _HAAR["c"].detectMultiScale(gs, 1.12, 5, minSize=(int(min(gs.shape) * 0.07),) * 2)
        f = 1 / s if s < 1 else 1
        return [(int(x * f), int(y * f), int(w * f), int(h * f)) for (x, y, w, h) in rs]
    except Exception:
        return []


def _saliency_box(img):
    h, w = img.shape[:2]
    s = 320 / max(h, w)
    sm = cv2.resize(img, (max(8, int(w * s)), max(8, int(h * s))))
    lab = cv2.cvtColor(sm, cv2.COLOR_BGR2LAB).astype(np.float32)
    mean = lab.reshape(-1, 3).mean(0)
    col = np.linalg.norm(lab - mean, axis=2)
    gx = cv2.Sobel(lab[:, :, 0], cv2.CV_32F, 1, 0); gy = cv2.Sobel(lab[:, :, 0], cv2.CV_32F, 0, 1)
    edge = cv2.GaussianBlur(np.sqrt(gx * gx + gy * gy), (0, 0), 6)
    sal = cv2.GaussianBlur(col, (0, 0), 8) / (col.max() + 1e-6) + edge / (edge.max() + 1e-6)
    yy, xx = np.mgrid[0:sal.shape[0], 0:sal.shape[1]]
    cyw = 1 - 0.5 * (((yy / sal.shape[0]) - 0.5) ** 2 + ((xx / sal.shape[1]) - 0.5) ** 2)
    sal = sal * cyw
    thr = np.quantile(sal, 0.85)
    m = (sal >= thr).astype(np.uint8)
    n, lab_, stats, _ = cv2.connectedComponentsWithStats(m)
    if n <= 1:
        return (w * 0.25, h * 0.25, w * 0.75, h * 0.75)
    k = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    x, y, bw, bh = stats[k, 0], stats[k, 1], stats[k, 2], stats[k, 3]
    pad = 0.12
    x0 = max(0, x - bw * pad); y0 = max(0, y - bh * pad)
    x1 = min(sal.shape[1], x + bw * (1 + pad)); y1 = min(sal.shape[0], y + bh * (1 + pad))
    return (x0 / s, y0 / s, x1 / s, y1 / s)


def _clip_box(img, subject):
    try:
        import aankh
        if not aankh.STATE.get("ok"):
            return None
        from PIL import Image
        h, w = img.shape[:2]
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        boxes, crops = [], []
        for sc in (0.42, 0.58, 0.75):
            bw, bh = int(w * sc), int(h * sc)
            nx, ny = 3, 3
            for iy in range(ny):
                for ix in range(nx):
                    x0 = int((w - bw) * ix / (nx - 1)); y0 = int((h - bh) * iy / (ny - 1))
                    boxes.append((x0, y0, x0 + bw, y0 + bh))
                    crops.append(Image.fromarray(rgb[y0:y0 + bh, x0:x0 + bw]).resize((224, 224)))
        crops.append(Image.fromarray(rgb).resize((224, 224)))
        sim, _neg = aankh.scores_batch(crops, [str(subject)[:70]])   # aankh khud "a photo of" jodta hai
        sc_ = np.asarray(sim)[:, 0]
        full = float(sc_[-1])
        k = int(np.argmax(sc_[:-1]))
        if float(sc_[k]) - full < 0.006:
            return None
        return boxes[k]
    except Exception:
        return None


def locate(img, subject="", who="", key=None):
    """img: BGR numpy. Returns dict(box=(x0,y0,x1,y1), kind='face'|'clip'|'saliency'|'center', faces=[...])."""
    k = key or (id(img), subject)
    with _LOCK:
        if k in _CACHE:
            return _CACHE[k]
    h, w = img.shape[:2]
    res = None
    faces = _faces(img)
    if faces and (looks_like_person(subject, who) or len(faces) == 1):
        x, y, fw, fh = max(faces, key=lambda f: f[2] * f[3])
        cx = x + fw / 2
        bw, bh = fw * 2.7, fh * 3.3
        x0 = max(0, cx - bw / 2); y0 = max(0, y - fh * 0.75)
        res = {"box": (x0, y0, min(w, x0 + bw), min(h, y0 + bh)), "kind": "face", "face": (x, y, fw, fh),
               "faces": faces}
    if res is None and subject:
        b = _clip_box(img, subject)
        if b:
            res = {"box": b, "kind": "clip", "faces": faces}
    if res is None:
        try:
            res = {"box": _saliency_box(img), "kind": "saliency", "faces": faces}
        except Exception:
            res = {"box": (w * 0.2, h * 0.2, w * 0.8, h * 0.8), "kind": "center", "faces": faces}
    x0, y0, x1, y1 = res["box"]
    if (x1 - x0) < w * 0.08 or (y1 - y0) < h * 0.08:          # bahut chhota -> thoda bada
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        res["box"] = (max(0, cx - w * 0.12), max(0, cy - h * 0.12), min(w, cx + w * 0.12), min(h, cy + h * 0.12))
    with _LOCK:
        _CACHE[k] = res
    return res
