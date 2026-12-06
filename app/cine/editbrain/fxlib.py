"""v8.3.2 FX library (Module 6 + 9 ka offline hissa) — har frame par lagne wale effects (BGR uint8).

Har effect: fn(fr, t, dur, ctx) -> fr. ctx = {"W","H","seed","box","focus"} (+ cache). Sab numpy/cv2, internet nahi.
Naam (V-Editor / spec["fx"]):
  vhs, crt, halftone, glow, halation, god_rays, dust, tilt_shift, focus_pull, magnifier, neon_edge,
  light_sweep, film_burnish(off), shake_hand, shake_impact, rgb_split, lens_flare, letterbox, bloom_pulse
Galti ho to frame waisa hi lautta hai (video kabhi nahi rukti).
"""
import math

import cv2
import numpy as np

from . import motion as MO

FX_ALL = ("vhs", "crt", "halftone", "glow", "halation", "god_rays", "dust", "tilt_shift", "focus_pull", "magnifier",
          "neon_edge", "light_sweep", "shake_hand", "shake_impact", "rgb_split", "lens_flare", "letterbox", "bloom_pulse")

# category -> jo effects suit karte hain (auto chunav)
BY_CAT = {
    "science": ("glow", "god_rays", "light_sweep", "lens_flare", "focus_pull", "dust"),
    "space": ("glow", "god_rays", "lens_flare", "light_sweep", "dust"),
    "technology": ("crt", "rgb_split", "neon_edge", "light_sweep", "glow"),
    "tech": ("crt", "rgb_split", "neon_edge", "light_sweep", "glow"),
    "history": ("halation", "dust", "vhs", "focus_pull", "letterbox"),
    "legends": ("halation", "dust", "god_rays", "letterbox", "focus_pull"),
    "crime": ("vhs", "rgb_split", "shake_hand", "tilt_shift", "letterbox"),
    "mystery": ("vhs", "halation", "dust", "focus_pull", "letterbox"),
    "army": ("shake_impact", "letterbox", "halation", "dust", "focus_pull"),
    "business": ("light_sweep", "glow", "tilt_shift", "focus_pull", "halftone"),
    "sports": ("shake_impact", "bloom_pulse", "light_sweep", "rgb_split", "glow"),
    "news": ("halftone", "focus_pull", "tilt_shift", "light_sweep"),
}
DEFAULT = ("glow", "focus_pull", "light_sweep", "dust", "halation", "letterbox")


def auto_pick(cat, rng, move=""):
    pool = list(BY_CAT.get(str(cat or "").lower(), DEFAULT))
    if move in ("text_behind", "cutout_pop", "compare", "collage"):
        pool = [p for p in pool if p not in ("magnifier", "tilt_shift", "focus_pull")] or pool
    return rng.choice(pool)


def _p(t, a, d):
    return max(0.0, min(1.0, (t - a) / max(1e-6, d)))


# ------------------------------------------------------------------ effects
def vhs(fr, t, dur, c):
    H, W = fr.shape[:2]
    out = fr.copy()
    k = max(2, W // 300)
    out[:, k:, 2] = fr[:, :-k, 2]                 # laal thoda khiska
    out[:, :-k, 0] = fr[:, k:, 0]
    rng = np.random.default_rng(int(t * 30) + c["seed"])
    if rng.random() < 0.35:                       # tracking band
        y = int(rng.uniform(0.1, 0.9) * H); h = max(4, H // 60)
        sh = int(rng.uniform(-0.03, 0.03) * W)
        out[y:y + h] = np.roll(out[y:y + h], sh, axis=1)
    lines = (np.arange(H) % 3 == 0)[:, None, None]
    out = np.where(lines, (out * 0.88).astype(np.uint8), out)
    out = cv2.GaussianBlur(out, (3, 1), 0)
    return cv2.addWeighted(out, 0.92, np.full_like(out, (40, 20, 30)), 0.08, 0)


def crt(fr, t, dur, c):
    H, W = fr.shape[:2]
    if "crt_m" not in c:
        y = (np.arange(H) % 4 < 2).astype(np.float32) * 0.18 + 0.82
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = ((xx / W - .5) ** 2 + (yy / H - .5) ** 2)
        c["crt_m"] = (y[:, None] * np.clip(1.15 - r * 1.3, 0.4, 1))[..., None]
    out = (fr.astype(np.float32) * c["crt_m"])
    out = out + (math.sin(t * 60) * 3)
    return np.clip(out, 0, 255).astype(np.uint8)


def halftone(fr, t, dur, c):
    H, W = fr.shape[:2]
    step = max(6, W // 120)
    g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
    small = cv2.resize(g, (W // step, H // step), interpolation=cv2.INTER_AREA)
    dots = np.full((H, W), 245, np.uint8)
    for yi in range(small.shape[0]):
        for xi in range(small.shape[1]):
            r = int((1 - small[yi, xi] / 255.0) * step * 0.62)
            if r > 0:
                cv2.circle(dots, (xi * step + step // 2, yi * step + step // 2), r, 20, -1, cv2.LINE_AA)
    col = cv2.cvtColor(dots, cv2.COLOR_GRAY2BGR)
    p = _p(t, c.get("focus", 0.3), 0.5) * 0.55
    return cv2.addWeighted(fr, 1 - p, col, p, 0) if p > 0 else fr


def glow(fr, t, dur, c, amt=0.55):
    H, W = fr.shape[:2]
    hi = cv2.threshold(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), 170, 255, cv2.THRESH_TOZERO)[1]
    m = cv2.GaussianBlur(cv2.merge([hi, hi, hi]), (0, 0), W / 60)
    b = cv2.GaussianBlur(fr, (0, 0), W / 60)
    add = (b.astype(np.float32) * (m.astype(np.float32) / 255.0)) * amt
    return np.clip(fr.astype(np.float32) + add, 0, 255).astype(np.uint8)


def bloom_pulse(fr, t, dur, c):
    k = 0.3 + 0.5 * max(0.0, math.sin(t * math.pi * 2 / 0.9)) ** 4
    return glow(fr, t, dur, c, k)


def halation(fr, t, dur, c):
    H, W = fr.shape[:2]
    g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
    hi = cv2.threshold(g, 200, 255, cv2.THRESH_TOZERO)[1]
    b = cv2.GaussianBlur(hi, (0, 0), W / 90).astype(np.float32) / 255.0
    red = np.stack([b * 20, b * 45, b * 140], axis=2)
    return np.clip(fr.astype(np.float32) + red, 0, 255).astype(np.uint8)


def god_rays(fr, t, dur, c):
    H, W = fr.shape[:2]
    if "gr" not in c:
        rng = np.random.default_rng(c["seed"])
        cx, cy = W * rng.uniform(0.2, 0.8), -H * 0.1
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        ang = np.arctan2(yy - cy, xx - cx)
        c["gr_ang"] = ang
        c["gr_fall"] = np.clip(1 - (yy / H) * 0.9, 0, 1)
        c["gr"] = True
    rays = (np.sin(c["gr_ang"] * 38 + t * 0.6) * 0.5 + 0.5) ** 6 * c["gr_fall"]
    rays = cv2.GaussianBlur(rays.astype(np.float32), (0, 0), W / 70)
    p = 0.55 + 0.45 * MO.get("cubic")(_p(t, 0, 0.8))
    add = rays[..., None] * np.array([150, 200, 235], np.float32) * 0.22 * p
    return np.clip(fr.astype(np.float32) + add, 0, 255).astype(np.uint8)


def dust(fr, t, dur, c):
    H, W = fr.shape[:2]
    if "dust" not in c:
        rng = np.random.default_rng(c["seed"] + 3)
        n = 70
        c["dust"] = (rng.uniform(0, W, n), rng.uniform(0, H, n), rng.uniform(1, 3.2, n) * W / 1080,
                     rng.uniform(-8, 8, n), rng.uniform(-22, -6, n), rng.uniform(0.25, 0.8, n))
    xs, ys, rs, vx, vy, al = c["dust"]
    lay = np.zeros((H, W), np.uint8)
    for x, y, r, a, b, a2 in zip(xs, ys, rs, vx, vy, al):
        px = int((x + a * t * 3) % W); py = int((y + b * t * 3) % H)
        cv2.circle(lay, (px, py), max(1, int(r)), int(255 * a2), -1, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 1.2)
    m = (lay.astype(np.float32) / 255.0)[..., None]
    return np.clip(fr.astype(np.float32) * (1 - m * 0.4) + 235 * m * 0.4, 0, 255).astype(np.uint8)


def tilt_shift(fr, t, dur, c):
    H, W = fr.shape[:2]
    if "ts" not in c:
        by = c.get("box")
        cy = ((by[1] + by[3]) / 2) / H if by is not None else 0.5
        yy = np.linspace(0, 1, H, dtype=np.float32)
        c["ts"] = np.clip(np.abs(yy - cy) / 0.22 - 0.6, 0, 1)[:, None, None]
    b = cv2.GaussianBlur(fr, (0, 0), W / 140)
    out = fr.astype(np.float32) * (1 - c["ts"]) + b.astype(np.float32) * c["ts"]
    hsv = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.25, 0, 255)
    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)


def focus_pull(fr, t, dur, c):
    """shuru dhundhla -> focus moment par saaf (rack focus)."""
    f = c.get("focus", dur * 0.3)
    p = 1 - MO.get("cubic")(_p(t, max(0.0, f - 0.45), 0.6))
    if p <= 0.02:
        return fr
    s = 1 + p * fr.shape[1] / 90
    return cv2.GaussianBlur(fr, (0, 0), s)


def magnifier(fr, t, dur, c):
    box = c.get("box")
    if box is None:
        return fr
    H, W = fr.shape[:2]
    p = MO.get("back")(_p(t, c.get("focus", 0.3), 0.4))
    if p <= 0:
        return fr
    cx, cy = int((box[0] + box[2]) / 2), int((box[1] + box[3]) / 2)
    R = int(min(W, H) * 0.17 * min(1.0, p))
    if R < 8:
        return fr
    x0, y0 = max(0, cx - R // 2), max(0, cy - R // 2)
    crop = fr[y0:y0 + R, x0:x0 + R]
    if crop.size == 0:
        return fr
    zoom = cv2.resize(crop, (2 * R, 2 * R))
    mask = np.zeros((2 * R, 2 * R), np.uint8); cv2.circle(mask, (R, R), R - 2, 255, -1, cv2.LINE_AA)
    out = fr.copy()
    X0, Y0 = max(0, cx - R), max(0, cy - R)
    X1, Y1 = min(W, X0 + 2 * R), min(H, Y0 + 2 * R)
    zz = zoom[:Y1 - Y0, :X1 - X0]; mm = (mask[:Y1 - Y0, :X1 - X0].astype(np.float32) / 255)[..., None]
    out[Y0:Y1, X0:X1] = (zz * mm + out[Y0:Y1, X0:X1] * (1 - mm)).astype(np.uint8)
    cv2.circle(out, (X0 + R, Y0 + R), R, (255, 255, 255), max(3, W // 300), cv2.LINE_AA)
    return out


def neon_edge(fr, t, dur, c):
    e = cv2.Canny(cv2.GaussianBlur(fr, (5, 5), 0), 60, 140)
    e = cv2.dilate(e, np.ones((2, 2), np.uint8))
    g = cv2.GaussianBlur(e, (0, 0), 4)
    col = np.zeros_like(fr); col[..., 0] = np.maximum(e, g); col[..., 1] = (np.maximum(e, g) * 0.75).astype(np.uint8)
    p = 0.35 + 0.15 * math.sin(t * 4)
    return cv2.add((fr * 0.85).astype(np.uint8), (col * p).astype(np.uint8))


def light_sweep(fr, t, dur, c):
    H, W = fr.shape[:2]
    f = c.get("focus", dur * 0.3)
    p = _p(t, f, 0.7)
    if p <= 0 or p >= 1:
        return fr
    yy, xx = np.mgrid[0:H:4, 0:W:4].astype(np.float32)
    pos = -0.3 + p * 1.6
    d = (xx / W + yy / H * 0.35) - pos
    m = np.exp(-(d / 0.06) ** 2).astype(np.float32)
    m = cv2.resize(m, (W, H))[..., None]
    return np.clip(fr.astype(np.float32) + m * 110, 0, 255).astype(np.uint8)


def _shake(fr, t, amp, freq, seed):
    H, W = fr.shape[:2]
    dx, dy = MO.wiggle(t, seed, 1.0, freq)
    dx, dy = dx * amp * W, dy * amp * H * 0.8
    r = MO.wiggle(t + 3.1, seed + 2, amp * 40, freq * 0.7)[0]
    M = cv2.getRotationMatrix2D((W / 2, H / 2), r, 1.0 + amp * 1.6)
    M[0, 2] += dx; M[1, 2] += dy
    return cv2.warpAffine(fr, M, (W, H), borderMode=cv2.BORDER_REFLECT)


def shake_hand(fr, t, dur, c):
    return _shake(fr, t, 0.006, 1.3, c["seed"])


def shake_impact(fr, t, dur, c):
    f = c.get("focus", dur * 0.3)
    k = math.exp(-max(0.0, t - f) * 7) if t >= f else 0.0
    return _shake(fr, t, 0.03 * k, 14, c["seed"]) if k > 0.03 else fr


def rgb_split(fr, t, dur, c):
    H, W = fr.shape[:2]
    f = c.get("focus", dur * 0.3)
    k = int(W * 0.012 * (math.exp(-abs(t - f) * 8)) + W * 0.002)
    if k < 1:
        return fr
    out = fr.copy()
    out[:, k:, 2] = fr[:, :-k, 2]; out[:, :-k, 0] = fr[:, k:, 0]
    return out


def lens_flare(fr, t, dur, c):
    H, W = fr.shape[:2]
    p = t / max(1e-6, dur)
    cx, cy = W * (0.15 + 0.7 * p), H * 0.22
    lay = np.zeros((H // 2, W // 2, 3), np.float32)
    for k, (r, col, a) in enumerate(((0.10, (255, 230, 200), .9), (0.04, (255, 180, 120), .5), (0.07, (200, 255, 180), .25))):
        ox = cx + (W / 2 - cx) * k * 0.9; oy = cy + (H / 2 - cy) * k * 0.9
        cv2.circle(lay, (int(ox / 2), int(oy / 2)), int(W * r / 2), tuple(c_ * a for c_ in col), -1, cv2.LINE_AA)
    cv2.line(lay, (0, int(cy / 2)), (W // 2, int(cy / 2)), (255, 210, 170), 2, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), W / 80)
    lay = cv2.resize(lay, (W, H))
    return np.clip(fr.astype(np.float32) + lay * 0.55, 0, 255).astype(np.uint8)


def letterbox(fr, t, dur, c):
    H, W = fr.shape[:2]
    p = MO.get("cubic")(_p(t, 0, 0.5))
    bh = int(H * (0.07 if H > W else 0.11) * p)
    if bh > 0:
        fr = fr.copy(); fr[:bh] = 0; fr[H - bh:] = 0
    return fr


FX = {n: globals()[n] for n in FX_ALL}


def apply(name, fr, t, dur, ctx):
    fn = FX.get(str(name or ""))
    if not fn:
        return fr
    try:
        out = fn(fr, t, dur, ctx)
        return out if out is not None and out.shape == fr.shape else fr
    except Exception:
        return fr
