"""v8.3.2 Motion Graphics (Module 9) — animated chart / pie / trend line / timeline / quote card.

Script tags (line ke saath):
  [chart: India 85, China 120, USA 300 | crore]     -> bar chart (bars ugte hain, number ginti)
  [pie: Bharat 60, Baaki 40]                        -> donut chart (ghoomta hua bharta hai)
  [trend: 2019 10, 2020 25, 2021 60 | users]        -> line graph (rekha khinchti hai)
  [timeline: 1969 Apollo 11, 2008 Chandrayaan-1, 2023 Chandrayaan-3]
  [quote: Sapne wo nahi jo sote hue dekhe | APJ Abdul Kalam]
style.txt: mograph=haan (band = tag ignore, asli footage chalegi)
Sab offline (PIL + numpy), Hindi (Devanagari) ke liye Mukta font.
"""
import math
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_DIR = Path(__file__).resolve().parents[2] / "assets" / "fonts"
COLS = [(255, 204, 0), (0, 200, 255), (255, 80, 90), (90, 230, 140), (190, 120, 255), (255, 150, 50)]


def _font(size, kind="bold"):
    name = {"bold": "Mukta-ExtraBold.ttf", "head": "Anton-Regular.ttf", "serif": "DMSerifDisplay-Regular.ttf",
            "semi": "Poppins-SemiBold.ttf"}.get(kind, "Mukta-ExtraBold.ttf")
    for n in (name, "Mukta-ExtraBold.ttf", "Poppins-ExtraBold.ttf"):
        p = FONT_DIR / n
        if p.exists():
            try:
                return ImageFont.truetype(str(p), int(size))
            except Exception:
                pass
    return ImageFont.load_default()


def _has_dev(s):
    return bool(re.search(r"[ऀ-ॿ]", s or ""))


def _ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def _back(t):
    t = max(0.0, min(1.0, t)); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def _num(s):
    m = re.search(r"-?\d+(?:[.,]\d+)?", str(s or ""))
    if not m:
        return None
    try:
        return float(m.group(0).replace(",", ""))
    except Exception:
        return None


def parse_pairs(val):
    """'India 85, China 120 | crore' -> ([(label, value)], unit)."""
    body, _, unit = str(val or "").partition("|")
    out = []
    for part in re.split(r"[,;\n]+", body):
        part = part.strip()
        if not part:
            continue
        if "=" in part or ":" in part:
            a, b = re.split(r"[=:]", part, 1)
            v = _num(b); lab = a.strip()
        else:
            m = re.match(r"^(.*?)(-?\d[\d,]*(?:\.\d+)?)\s*([%a-zA-Zऀ-ॿ]*)\s*$", part)
            if m and m.group(1).strip():
                lab, v = m.group(1).strip(), _num(m.group(2))
            else:
                m2 = re.match(r"^(-?\d[\d,]*(?:\.\d+)?)\s+(.+)$", part)
                if not m2:
                    continue
                v, lab = _num(m2.group(1)), m2.group(2).strip()
        if v is not None and lab:
            out.append((lab[:22], v))
    return out[:8], unit.strip()[:16]


def parse_timeline(val):
    out = []
    for part in re.split(r"[,;\n]+", str(val or "")):
        m = re.match(r"^\s*(\d{3,4}(?:\s*(?:BC|AD|ई\.?पू\.?))?)\s*[-:–]?\s*(.+?)\s*$", part)
        if m:
            out.append((m.group(1).strip(), m.group(2).strip()[:34]))
    return out[:6]


def _fmt(v):
    if abs(v - round(v)) < 1e-6:
        v = int(round(v))
        return f"{v:,}"
    return f"{v:,.1f}"


def _bg(W, H, seed=0):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx / W) - 0.5) ** 2 * 1.2 + ((yy / H) - 0.42) ** 2)
    base = np.array([18, 20, 28], np.float32) * (1.25 - r * 0.9)[..., None]
    base += np.array([10, 6, 0], np.float32) * (yy / H)[..., None]
    rng = np.random.default_rng(seed)
    base += rng.normal(0, 2.5, (H, W, 1))
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(im, "RGBA")
    step = max(40, W // 18)
    for x in range(0, W, step):
        d.line([(x, 0), (x, H)], fill=(255, 255, 255, 8))
    for y in range(0, H, step):
        d.line([(0, y), (W, y)], fill=(255, 255, 255, 8))
    return im


def _title(d, W, H, text, t, acc):
    if not text:
        return
    f = _font(W * (0.062 if H > W else 0.044))
    a = _ease(t / 0.35)
    tw = d.textlength(text, font=f)
    x = (W - tw) / 2; y = H * (0.12 if H > W else 0.08) + (1 - a) * 30
    d.text((x + 3, y + 3), text, font=f, fill=(0, 0, 0, int(160 * a)))
    d.text((x, y), text, font=f, fill=(255, 255, 255, int(255 * a)))
    d.rectangle([W / 2 - W * 0.08 * a, y + f.size * 1.25, W / 2 + W * 0.08 * a, y + f.size * 1.25 + max(4, H // 300)],
                fill=acc + (255,))


class Chart:
    def __init__(self, kind, val, W, H, dur, title="", acc=(255, 204, 0)):
        self.kind, self.W, self.H, self.dur = kind, W, H, max(2.0, dur)
        self.title = title[:40]
        self.acc = tuple(acc)
        self.bg = _bg(W, H, len(str(val)))
        if kind == "timeline":
            self.items = parse_timeline(val)
            self.unit = ""
        elif kind == "quote":
            q, _, who = str(val or "").partition("|")
            self.q, self.who = q.strip().strip('"“”'), who.strip()
            self.items = [1]
        else:
            self.items, self.unit = parse_pairs(val)
        self.ok = len(self.items) >= (1 if kind == "quote" else 2)

    def frame(self, i, fps):
        t = i / fps
        im = self.bg.copy()
        d = ImageDraw.Draw(im, "RGBA")
        getattr(self, "_" + self.kind)(d, im, t)
        return im

    # ---- bar
    def _chart(self, d, im, t):
        W, H = self.W, self.H
        _title(d, W, H, self.title, t, self.acc)
        n = len(self.items); mx = max(v for _, v in self.items) or 1
        top, bot = H * (0.28 if H > W else 0.24), H * (0.80 if H > W else 0.84)
        left, right = W * 0.10, W * 0.90
        gap = (right - left) / n; bw = gap * 0.62
        fv = _font(W * (0.05 if H > W else 0.032)); fl = _font(W * (0.038 if H > W else 0.024))
        d.line([(left - 10, bot), (right + 10, bot)], fill=(255, 255, 255, 120), width=max(2, W // 400))
        for k, (lab, v) in enumerate(self.items):
            p = _back((t - 0.25 - k * 0.18) / 0.8)
            p = max(0.0, p)
            h = (bot - top) * (v / mx) * p
            x0 = left + gap * k + (gap - bw) / 2
            col = self.acc if v == mx else COLS[(k + 1) % len(COLS)]
            d.rounded_rectangle([x0, bot - h, x0 + bw, bot], radius=int(bw * 0.12), fill=col + (235,))
            d.rectangle([x0, bot - h, x0 + bw * 0.18, bot], fill=(255, 255, 255, 40))
            if p > 0.05:
                _cv = v * min(1.0, p)
                txt = _fmt(round(_cv) if abs(v - round(v)) < 1e-6 else _cv) + (" " + self.unit if self.unit and k == n - 1 else "")
                tw = d.textlength(txt, font=fv)
                d.text((x0 + bw / 2 - tw / 2, bot - h - fv.size * 1.35), txt, font=fv, fill=(255, 255, 255, 255))
            lw = d.textlength(lab, font=fl)
            la = _ease((t - 0.1 - k * 0.12) / 0.4)
            d.text((x0 + bw / 2 - lw / 2, bot + fl.size * 0.35), lab, font=fl, fill=(220, 225, 235, int(255 * la)))

    # ---- donut
    def _pie(self, d, im, t):
        W, H = self.W, self.H
        _title(d, W, H, self.title, t, self.acc)
        tot = sum(max(0.0, v) for _, v in self.items) or 1
        cx, cy = W / 2, H * (0.47 if H > W else 0.52)
        R = min(W, H) * (0.32 if H > W else 0.30)
        p = _ease((t - 0.2) / 1.2)
        a0 = -90.0
        for k, (lab, v) in enumerate(self.items):
            sweep = 360 * (v / tot) * p
            col = COLS[k % len(COLS)]
            d.pieslice([cx - R, cy - R, cx + R, cy + R], a0, a0 + sweep, fill=col + (240,))
            a0 += 360 * (v / tot) * p
        r2 = R * 0.58
        d.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], fill=(20, 22, 30, 255))
        big = max(self.items, key=lambda x: x[1])
        fb = _font(R * 0.42)
        txt = f"{int(round(100 * big[1] / tot * p))}%"
        tw = d.textlength(txt, font=fb)
        d.text((cx - tw / 2, cy - fb.size * 0.7), txt, font=fb, fill=self.acc + (255,))
        fl = _font(W * (0.036 if H > W else 0.022))
        ly = cy + R + fl.size * 0.8
        for k, (lab, v) in enumerate(self.items):
            a = _ease((t - 0.6 - k * 0.15) / 0.4)
            if a <= 0:
                continue
            txt = f"{lab}  {int(round(100 * v / tot))}%"
            row = ly + k * fl.size * 1.35
            tw = d.textlength(txt, font=fl)
            x = cx - tw / 2
            d.rounded_rectangle([x - fl.size * 1.1, row + fl.size * 0.25, x - fl.size * 0.4, row + fl.size * 0.95],
                                radius=4, fill=COLS[k % len(COLS)] + (int(255 * a),))
            d.text((x, row), txt, font=fl, fill=(235, 238, 245, int(255 * a)))

    # ---- line
    def _trend(self, d, im, t):
        W, H = self.W, self.H
        _title(d, W, H, self.title, t, self.acc)
        vals = [v for _, v in self.items]; mn, mx = min(vals + [0]), max(vals) or 1
        top, bot = H * (0.30 if H > W else 0.25), H * (0.76 if H > W else 0.82)
        left, right = W * 0.12, W * 0.88
        n = len(self.items)
        pts = [(left + (right - left) * k / max(1, n - 1), bot - (bot - top) * (v - mn) / max(1e-6, mx - mn))
               for k, (_, v) in enumerate(self.items)]
        for g in range(5):
            y = top + (bot - top) * g / 4
            d.line([(left, y), (right, y)], fill=(255, 255, 255, 18), width=1)
        p = _ease((t - 0.25) / 1.3) * (n - 1)
        k = int(p); fr = p - k
        path = pts[:k + 1]
        if k + 1 < n:
            a, b = pts[k], pts[k + 1]
            path = path + [(a[0] + (b[0] - a[0]) * fr, a[1] + (b[1] - a[1]) * fr)]
        if len(path) > 1:
            poly = path + [(path[-1][0], bot), (path[0][0], bot)]
            fill = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(fill).polygon(poly, fill=self.acc + (55,))
            im.paste(fill, (0, 0), fill)
            d.line(path, fill=self.acc + (255,), width=max(5, W // 140), joint="curve")
            hx, hy = path[-1]
            r = max(8, W // 90)
            d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=(255, 255, 255, 255), outline=self.acc + (255,), width=4)
        fl = _font(W * (0.034 if H > W else 0.022)); fv = _font(W * (0.042 if H > W else 0.028))
        for j, ((lab, v), (x, y)) in enumerate(zip(self.items, pts)):
            if j <= p + 0.05:
                txt = _fmt(v) + (" " + self.unit if self.unit and j == n - 1 else "")
                tw = d.textlength(txt, font=fv)
                d.text((x - tw / 2, y - fv.size * 1.6), txt, font=fv, fill=(255, 255, 255, 255))
            lw = d.textlength(lab, font=fl)
            d.text((x - lw / 2, bot + fl.size * 0.4), lab, font=fl, fill=(200, 205, 215, 230))

    # ---- timeline
    def _timeline(self, d, im, t):
        W, H = self.W, self.H
        _title(d, W, H, self.title, t, self.acc)
        n = len(self.items)
        vert = H > W
        fy = _font(W * (0.07 if vert else 0.04), "head"); fl = _font(W * (0.04 if vert else 0.024))
        p = _ease((t - 0.2) / (self.dur * 0.75))
        if vert:
            x = W * 0.22; y0, y1 = H * 0.25, H * 0.85
            d.line([(x, y0), (x, y0 + (y1 - y0) * p)], fill=(255, 255, 255, 150), width=max(4, W // 200))
            for k, (yr, ev) in enumerate(self.items):
                y = y0 + (y1 - y0) * (k + 0.5) / n
                a = _ease((p - (k + 0.3) / n) * n * 1.5)
                if a <= 0:
                    continue
                r = W * 0.022 * _back(a)
                d.ellipse([x - r, y - r, x + r, y + r], fill=self.acc + (255,), outline=(255, 255, 255, 255), width=3)
                d.text((x + W * 0.06 - (1 - a) * 30, y - fy.size * 0.9), yr, font=fy, fill=self.acc + (int(255 * a),))
                d.text((x + W * 0.06 - (1 - a) * 30, y + fy.size * 0.15), ev, font=fl, fill=(235, 238, 245, int(255 * a)))
        else:
            y = H * 0.55; x0, x1 = W * 0.08, W * 0.92
            d.line([(x0, y), (x0 + (x1 - x0) * p, y)], fill=(255, 255, 255, 150), width=max(4, H // 200))
            for k, (yr, ev) in enumerate(self.items):
                x = x0 + (x1 - x0) * (k + 0.5) / n
                a = _ease((p - (k + 0.3) / n) * n * 1.5)
                if a <= 0:
                    continue
                r = H * 0.022 * _back(a)
                d.ellipse([x - r, y - r, x + r, y + r], fill=self.acc + (255,), outline=(255, 255, 255, 255), width=3)
                tw = d.textlength(yr, font=fy)
                up = (k % 2 == 0)
                d.text((x - tw / 2, y - (fy.size * 1.9 if up else -fy.size * 0.6)), yr, font=fy, fill=self.acc + (int(255 * a),))
                lw = d.textlength(ev, font=fl)
                d.text((x - lw / 2, y + (-fy.size * 0.85 if up else fy.size * 1.75)), ev, font=fl, fill=(235, 238, 245, int(255 * a)))

    # ---- quote
    def _quote(self, d, im, t):
        W, H = self.W, self.H
        fq = _font(W * (0.064 if H > W else 0.042), "bold" if _has_dev(self.q) else "serif")
        words = self.q.split()
        lines, cur = [], ""
        maxw = W * 0.78
        for w in words:
            tst = (cur + " " + w).strip()
            if d.textlength(tst, font=fq) > maxw and cur:
                lines.append(cur); cur = w
            else:
                cur = tst
        if cur:
            lines.append(cur)
        lines = lines[:6]
        lh = fq.size * 1.35
        y0 = H * 0.5 - lh * len(lines) / 2
        fm = _font(W * 0.32, "serif")
        a0 = _ease(t / 0.4)
        d.text((W * 0.08, y0 - fm.size * 0.75), "“", font=fm, fill=self.acc + (int(140 * a0),))
        nw = sum(len(l.split()) for l in lines)
        shown = int(nw * _ease((t - 0.2) / max(0.8, self.dur * 0.55))) + 1
        c = 0
        for k, ln in enumerate(lines):
            ws = ln.split(); vis = []
            for w in ws:
                if c < shown:
                    vis.append(w)
                c += 1
            if vis:
                txt = " ".join(vis)
                d.text((W * 0.11 + 2, y0 + k * lh + 2), txt, font=fq, fill=(0, 0, 0, 150))
                d.text((W * 0.11, y0 + k * lh), txt, font=fq, fill=(250, 250, 252, 255))
        if self.who:
            a = _ease((t - self.dur * 0.55) / 0.4)
            if a > 0:
                fw = _font(W * (0.04 if H > W else 0.026))
                yy = y0 + len(lines) * lh + fw.size * 0.8
                d.rectangle([W * 0.11, yy + fw.size * 0.55, W * 0.11 + W * 0.06 * a, yy + fw.size * 0.55 + 4], fill=self.acc + (255,))
                d.text((W * 0.11 + W * 0.08, yy), self.who, font=fw, fill=self.acc + (int(255 * a),))


KINDS = {"chart": "chart", "bar": "chart", "graph": "chart", "pie": "pie", "donut": "pie", "trend": "trend",
         "line": "trend", "timeline": "timeline", "quote": "quote", "kathan": "quote"}


def render(kind, val, dur, out, W, H, style, fps=30, title="", acc=None):
    """True/False. Kuch galat ho to False (asli footage chalegi)."""
    try:
        if str((style or {}).get("mograph", "haan")).strip().lower() in ("nahi", "no", "off", "0", "band"):
            return False
        kind = KINDS.get(str(kind).lower(), str(kind).lower())
        if kind not in ("chart", "pie", "trend", "timeline", "quote"):
            return False
        c = Chart(kind, val, W, H, dur, title, acc or (255, 204, 0))
        if not c.ok:
            return False
        import fx
        n = max(2, int(round(dur * fps)))
        fx._pipe_frames(lambda i: c.frame(i, fps), n, W, H, out, style, fps)
        return Path(out).exists()
    except Exception:
        return False
