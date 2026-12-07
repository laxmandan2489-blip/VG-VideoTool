"""v8.4.1 Multi-desh world map — "भारत, पाकिस्तान, ईरान और अफ़ग़ानिस्तान" jaisi line par duniya ka naksha khulta hai,
har desh BOLTE hi chamakta hai aur pichhle desh se teer (arrow) uss tak jaata hai.

Kab chalta hai:
  - line me 3+ desh (Hindi ya English naam)            -> apne-aap (style: multi_desh_map = haan)
  - tag [route: India -> Pakistan -> Iran]  (2+ teer)   -> hamesha
Offline (repo ka world_map.json), koi internet nahi. Fail -> False (purana raasta).
"""
import math
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import places
from .bible import font_path

_EXTRA = {"भारत": "India", "हिंदुस्तान": "India", "हिन्दुस्तान": "India", "इंडिया": "India", "ईरान": "Iran",
          "फारस": "Iran", "अफगानिस्तान": "Afghanistan", "पाकिस्तान": "Pakistan", "चीन": "China", "नेपाल": "Nepal",
          "बांग्लादेश": "Bangladesh", "श्रीलंका": "Sri Lanka", "अमेरिका": "United States of America",
          "रूस": "Russia", "ब्रिटेन": "United Kingdom", "इंग्लैंड": "United Kingdom", "जापान": "Japan",
          "फ्रांस": "France", "जर्मनी": "Germany", "इराक": "Iraq", "सऊदी": "Saudi Arabia", "तुर्की": "Turkey",
          "मिस्र": "Egypt", "इजराइल": "Israel", "यूक्रेन": "Ukraine", "म्यांमार": "Myanmar", "भूटान": "Bhutan",
          "सिंगापुर": "Singapore", "लंदन": "United Kingdom", "दुबई": "United Arab Emirates",
          "स्विस": "Switzerland", "स्विट्जरलैंड": "Switzerland", "स्विटजरलैंड": "Switzerland",
          "ऑस्ट्रेलिया": "Australia", "आस्ट्रेलिया": "Australia", "दक्षिण अफ्रीका": "South Africa",
          "ताइवान": "Taiwan", "यूरोप": "France", "europe": "France", "अफ्रीका": "Kenya", "africa": "Kenya", "एशिया": "India", "asia": "India", "मिडिल ईस्ट": "Saudi Arabia", "middle east": "Saudi Arabia", "इंडोनेशिया": "Indonesia", "ग्रीस": "Greece", "कनाडा": "Canada", "ब्राजील": "Brazil"}
_HI_NAME = {"India": "भारत", "Pakistan": "पाकिस्तान", "Iran": "ईरान", "Afghanistan": "अफ़ग़ानिस्तान",
            "China": "चीन", "United Kingdom": "ब्रिटेन", "United States of America": "अमेरिका", "Russia": "रूस",
            "Singapore": "सिंगापुर", "United Arab Emirates": "दुबई / UAE", "Switzerland": "स्विट्ज़रलैंड",
            "Australia": "ऑस्ट्रेलिया", "South Africa": "दक्षिण अफ्रीका", "Taiwan": "ताइवान", "Japan": "जापान", "France": "फ़्रांस",
            "Indonesia": "इंडोनेशिया", "Sri Lanka": "श्रीलंका", "Greece": "ग्रीस", "Egypt": "मिस्र",
            "France": "फ्रांस", "Germany": "जर्मनी", "Bahrain": "बहरीन", "Maldives": "मालदीव", "Qatar": "कतर"}   # v8.9


def _nk(s):
    return (s or "").replace("़", "")          # nukta hatao: अफ़ग़ानिस्तान == अफगानिस्तान


def _small():
    """v8.9: world_map.json me polygon nahi (Singapore, Bahrain, Maldives...) -> lat/lon pin."""
    try:
        import v89_guard as _v89
        if _v89.sw("multi_route_small_pin"):
            return _v89
    except Exception:
        pass
    return None


def countries_in(text_hi="", text_en=""):
    """Bolne ke kram me desh (world_map naam). Duplicates nahi."""
    w = places.world()
    found = []
    hi = _nk(text_hi or "")
    keys = dict(_EXTRA)
    _sm = _small()
    if _sm is not None:                          # v8.9: यूएई / संयुक्त अरब अमीरात / सिंगापुर / बहरीन ...
        for k_, v_ in list(_sm.COUNTRY_ALIAS.items()) + list(_sm.SMALL_HI.items()):
            keys.setdefault(_nk(k_), v_)
    try:
        for k, v in places.COUNTRY_EXTRA_HI.items():
            if v:
                keys.setdefault(_nk(k), v)
    except Exception:
        pass
    for k, v in keys.items():
        for m in re.finditer(r"(?<![ऀ-ॿ])" + re.escape(_nk(k)) + r"(?![ऀ-ॿ])", hi):
            found.append((m.start(), v))
    en = text_en or ""
    for nm in w:
        for m in re.finditer(r"\b" + re.escape(nm) + r"\b", en, re.I):
            found.append((10000 + m.start(), nm))
    if _sm is not None:
        for rx_, nm_ in _sm.COUNTRY_ALIAS_EN.items():
            for m in re.finditer(rx_, en, re.I):
                found.append((10000 + m.start(), nm_))
    found.sort()
    out = []
    for _, nm in found:
        nm2 = places._world_name(nm) or nm
        if nm2 not in w and nm in w:
            nm2 = nm
        ok = nm2 in w or (_sm is not None and nm2 in _sm.SMALL_COUNTRIES)
        if ok and nm2 not in out:
            out.append(nm2)
    return out


def _font(sz):
    for k in ("Mukta-ExtraBold.ttf",):
        p = Path(__file__).resolve().parents[2] / "assets" / "fonts" / k
        if p.exists():
            return ImageFont.truetype(str(p), int(sz))
    try:
        return ImageFont.truetype(font_path("bold"), int(sz))
    except Exception:
        return ImageFont.load_default()


def _merc(lat):
    lat = max(-80.0, min(80.0, lat))
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


def _ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


class MultiRoute:
    def __init__(self, names, W, H, dur, times=None, acc=(255, 196, 0)):
        self.W, self.H, self.dur = W, H, max(2.5, dur)
        w = dict(places.world())
        _sm = _small()
        if _sm is not None:                       # v8.9: chhota desh = chhota gol pin (SINGAPORE gayab nahi)
            for nm_ in names:
                if nm_ not in w and nm_ in _sm.SMALL_COUNTRIES:
                    la_, lo_ = _sm.SMALL_COUNTRIES[nm_]
                    w[nm_] = {"rings": [_sm.small_ring(la_, lo_)]}
        self.names = [n for n in names if n in w][:10]
        self.acc = tuple(acc)
        self.rings = {}
        allpts = []
        for nm, c in w.items():
            rr = []
            for r in c.get("rings") or []:
                a = np.array(r, dtype=np.float64)
                if len(a) < 3 or a[:, 0].max() - a[:, 0].min() > 180:
                    continue
                rr.append(np.stack([a[:, 0], [_merc(v) for v in a[:, 1]]], 1))
            self.rings[nm] = rr
        for nm in self.names:
            for a in self.rings.get(nm) or []:
                allpts.append(a)
        a = np.concatenate(allpts)
        x0, y0 = a.min(0); x1, y1 = a.max(0)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        span = max((x1 - x0) / (W * 0.80), (y1 - y0) / (H * 0.42))
        self.k = 1.0 / max(span, 1e-6)
        self.cx, self.cy = cx, cy
        # centroid per desh (sabse bada ring ka beech)
        self.cent = {}
        for nm in self.names:
            big = max(self.rings[nm], key=lambda r: len(r))
            self.cent[nm] = (float(big[:, 0].mean()), float(big[:, 1].mean()))
        n = len(self.names)
        if times and len(times) == n and all(t is not None for t in times):
            self.t = [max(0.2, min(self.dur - 0.6, float(t))) for t in times]
        else:
            self.t = [0.35 + k * (self.dur * 0.78 - 0.35) / max(1, n - 1) for k in range(n)]
        self.bg = self._bg()

    def _P(self, x, y, z):
        return (self.W / 2 + (x - self.cx) * self.k * z, self.H * 0.47 - (y - self.cy) * self.k * z)

    def _bg(self):
        yy = np.linspace(0, 1, self.H)[:, None]; xx = np.linspace(0, 1, self.W)[None, :]
        r = np.sqrt((xx - 0.5) ** 2 * 1.4 + (yy - 0.45) ** 2)
        k = np.clip(1.1 - r * 1.3, 0, 1)[..., None]
        img = np.array([8, 12, 22], float) * (1 - k) + np.array([22, 34, 56], float) * k
        return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")

    def frame(self, i, fps):
        t = i / fps
        z = 1.0 + 0.06 * (t / self.dur)
        im = self.bg.copy()
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for nm, rr in self.rings.items():                     # duniya – halki
            if nm in self.names:
                continue
            for r in rr:
                pts = [self._P(x, y, z) for x, y in r[:: max(1, len(r) // 160)]]
                if len(pts) >= 3:
                    d.polygon(pts, fill=(38, 50, 72, 255), outline=(70, 90, 120, 255))
        glow = Image.new("RGBA", im.size, (0, 0, 0, 0))
        g = ImageDraw.Draw(glow)
        _PAL = [(212, 168, 83), (195, 92, 68), (180, 145, 95), (210, 120, 75), (150, 175, 195), (225, 185, 110)]
        for k, nm in enumerate(self.names):                   # chune desh – har desh ka alag rang
            p = _ease((t - self.t[k]) / 0.35)
            _ac = _PAL[k % len(_PAL)]
            for r in self.rings[nm]:
                pts = [self._P(x, y, z) for x, y in r[:: max(1, len(r) // 300)]]
                if len(pts) < 3:
                    continue
                base = (60, 76, 104)
                col = tuple(int(base[c] + (_ac[c] - base[c]) * p) for c in range(3))
                d.polygon(pts, fill=col + (255,), outline=(20, 24, 34, 255))
                if p > 0:
                    g.line(pts + [pts[0]], fill=_ac + (int(200 * p),), width=max(4, self.W // 160))
        glow = glow.filter(ImageFilter.GaussianBlur(self.W / 90))
        im.paste(glow, (0, 0), glow)
        im.paste(lay, (0, 0), lay)
        d2 = ImageDraw.Draw(im, "RGBA")
        lw = max(5, self.W // 150)
        for k in range(1, len(self.names)):                   # teer: pichhle desh -> agla (bolte waqt)
            a, b = self.cent[self.names[k - 1]], self.cent[self.names[k]]
            ax, ay = self._P(*a, z); bx, by = self._P(*b, z)
            t0 = self.t[k] - 0.55
            p = _ease((t - t0) / 0.55)
            if p <= 0:
                continue
            mx, my = (ax + bx) / 2, (ay + by) / 2
            dist = math.hypot(bx - ax, by - ay)
            cx, cy = mx, my - max(40, dist * 0.35)
            pts = []
            for s in np.linspace(0, p, 40):
                pts.append(((1 - s) ** 2 * ax + 2 * (1 - s) * s * cx + s ** 2 * bx,
                            (1 - s) ** 2 * ay + 2 * (1 - s) * s * cy + s ** 2 * by))
            d2.line(pts, fill=(255, 255, 255, 255), width=lw, joint="curve")
            if len(pts) >= 2:
                (x1, y1), (x2, y2) = pts[-2], pts[-1]
                ang = math.atan2(y2 - y1, x2 - x1); L = lw * 4.2
                d2.polygon([(x2, y2), (x2 - L * math.cos(ang - 0.45), y2 - L * math.sin(ang - 0.45)),
                            (x2 - L * math.cos(ang + 0.45), y2 - L * math.sin(ang + 0.45))], fill=(255, 255, 255, 255))
        f = _font(self.W * 0.044)
        for k, nm in enumerate(self.names):                   # naam (Hindi), desh ke upar
            p = _ease((t - self.t[k]) / 0.3)
            if p <= 0:
                continue
            x, y = self._P(*self.cent[nm], z)
            txt = _HI_NAME.get(nm, nm)
            tw = d2.textlength(txt, font=f)
            _up = (k % 2 == 0)
            yy = (y - f.size * (1.85 + (k % 3) * 0.35) - (1 - p) * 20) if _up else (y + f.size * (0.75 + (k % 3) * 0.35) + (1 - p) * 20)
            d2.rounded_rectangle([x - tw / 2 - 16, yy - 6, x + tw / 2 + 16, yy + f.size * 1.25], radius=12,
                                 fill=(0, 0, 0, int(170 * p)))
            d2.text((x - tw / 2, yy), txt, font=f, fill=(255, 255, 255, int(255 * p)))
            r = max(8, self.W // 90) * (0.6 + 0.4 * p)
            d2.ellipse([x - r, y - r, x + r, y + r], fill=self.acc + (255,), outline=(255, 255, 255, 255), width=3)
        a0 = _ease(t / 0.4)
        im = Image.blend(Image.new("RGB", im.size, (0, 0, 0)), im, a0) if a0 < 1 else im
        return im


def word_times(sent, names, st):
    """Har desh ka naam line me kab bola (line ke shuru se sec)."""
    out = []
    words = (sent or {}).get("words") or []
    for nm in names:
        keys = [_nk(k) for k, v in _EXTRA.items() if v == nm] + [nm.lower()]
        _sm = _small()
        if _sm is not None:                       # v8.9: यूएई / सिंगापुर bhi time par chamke
            keys += [_nk(k) for k, v in list(_sm.COUNTRY_ALIAS.items()) + list(_sm.SMALL_HI.items()) if v == nm]
        hit = None
        for wd in words:
            wt = _nk(str(wd.get("w") or wd.get("word") or "").strip(",.।!? ").lower())
            if wt and any(k and (k == wt or (len(k) >= 3 and k in wt)) for k in keys):
                hit = float(wd.get("start") or 0) - float(st)
                break
        out.append(hit)
    return out


def render(names, dur, out, W, H, style, fps=30, times=None, acc=None):
    try:
        if str((style or {}).get("multi_desh_map", "haan")).strip().lower() in ("nahi", "no", "off", "0", "band"):
            return False
        mr = MultiRoute(names, W, H, dur, times, acc or (255, 196, 0))
        if len(mr.names) < 2:
            return False
        import fx
        n = max(2, int(round(dur * fps)))
        fx._pipe_frames(lambda i: mr.frame(i, fps), n, W, H, out, style, fps)
        return Path(out).exists()
    except Exception:
        return False
