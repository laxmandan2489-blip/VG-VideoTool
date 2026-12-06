"""v8.0 Editor Brain — canvas: textures, text, shapes, easing (sab procedural, koi template nahi).

Sab kuch numpy/OpenCV/PIL se banta hai. Har 'look' ke rang, font, kagaz, rekha ka kaanpna — seed se
badalte hain, isliye do videos me ek jaisa drawing nahi banta.
"""
import math
import random
from pathlib import Path

import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT_DIRS = [Path(__file__).resolve().parents[3] / "assets" / "fonts"]

try:
    from PIL import features as _pf
    RAQM = bool(_pf.check("raqm"))
except Exception:
    RAQM = False


# ------------------------------------------------------------------ easing
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in_out(x):
    x = clamp(x)
    return 4 * x * x * x if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def ease_back(x, s=1.70158):
    x = clamp(x) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def prog(t, start, length):
    """0..1 progress of an animation that starts at `start` and runs `length` seconds."""
    if length <= 0:
        return 1.0 if t >= start else 0.0
    return clamp((t - start) / length)


# ------------------------------------------------------------------ colours
def hex2bgr(h):
    h = h.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (b, g, r)


def hex2rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# ------------------------------------------------------------------ fonts
_FONT_CACHE = {}


def font(name, size):
    key = (name, int(size))
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    f = None
    for d in FONT_DIRS:
        p = d / name
        if p.exists():
            try:
                f = ImageFont.truetype(str(p), int(size),
                                       layout_engine=ImageFont.Layout.RAQM if RAQM else ImageFont.Layout.BASIC)
            except Exception:
                try:
                    f = ImageFont.truetype(str(p), int(size))
                except Exception:
                    f = None
        if f:
            break
    if f is None:
        try:
            f = ImageFont.truetype("DejaVuSans-Bold.ttf", int(size))
        except Exception:
            f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


def has_devanagari(s):
    return any("ऀ" <= ch <= "ॿ" for ch in str(s or ""))


def safe_text(s):
    """Hindi text sirf tab jab shaping (raqm) ho — warna maatra tooti dikhti. Tab English/Hinglish hi."""
    s = str(s or "").strip()
    if has_devanagari(s) and not RAQM:
        return ""
    return s


# ------------------------------------------------------------------ RGBA layers (numpy, premultiplied nahi)
def pil_rgba_to_np(im):
    a = np.asarray(im.convert("RGBA"))
    return a[:, :, [2, 1, 0, 3]].copy()          # BGRA


def over(dst, src, x, y, alpha=1.0):
    """src (BGRA uint8) ko dst (BGR uint8) par x,y par chipkao. In-place. Bahar ka hissa kaat do."""
    if src is None or alpha <= 0.003:
        return dst
    H, W = dst.shape[:2]
    h, w = src.shape[:2]
    x, y = int(round(x)), int(round(y))
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return dst
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    a = (s[:, :, 3:4].astype(np.float32) / 255.0) * float(alpha)
    d = dst[y0:y1, x0:x1].astype(np.float32)
    dst[y0:y1, x0:x1] = (d * (1 - a) + s[:, :, :3].astype(np.float32) * a).astype(np.uint8)
    return dst


def scale_rgba(src, f):
    if abs(f - 1.0) < 0.004:
        return src
    h, w = src.shape[:2]
    nw, nh = max(1, int(w * f)), max(1, int(h * f))
    return cv2.resize(src, (nw, nh), interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_LINEAR)


def rotate_rgba(src, deg):
    if abs(deg) < 0.05:
        return src
    h, w = src.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), deg, 1.0)
    c, s = abs(M[0, 0]), abs(M[0, 1])
    nw, nh = int(h * s + w * c) + 2, int(h * c + w * s) + 2
    M[0, 2] += nw / 2 - w / 2
    M[1, 2] += nh / 2 - h / 2
    return cv2.warpAffine(src, M, (nw, nh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                          borderValue=(0, 0, 0, 0))


def shadow_of(src, blur=18, strength=0.55):
    a = src[:, :, 3].astype(np.float32) * strength
    pad = blur * 2
    big = np.zeros((a.shape[0] + pad * 2, a.shape[1] + pad * 2), np.float32)
    big[pad:pad + a.shape[0], pad:pad + a.shape[1]] = a
    big = cv2.GaussianBlur(big, (0, 0), blur)
    out = np.zeros((big.shape[0], big.shape[1], 4), np.uint8)
    out[:, :, 3] = np.clip(big, 0, 255).astype(np.uint8)
    return out, pad


# ------------------------------------------------------------------ procedural textures (worlds)
def _noise(h, w, scale, rng):
    sh, sw = max(2, h // scale), max(2, w // scale)
    n = rng.random((sh, sw)).astype(np.float32)
    return cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC)


def texture(world, W, H, seed=0, tint=None):
    """Background 'duniya' — har seed par alag. BGR uint8."""
    rng = np.random.default_rng(seed)
    if world == "paper":
        base = np.array(hex2bgr(tint or "#d9ccb0"), np.float32)
        n = _noise(H, W, 6, rng) * 0.5 + _noise(H, W, 40, rng) * 0.5
        img = base[None, None, :] * (0.86 + 0.20 * n[:, :, None])
        fib = (rng.random((H, W)) > 0.996).astype(np.float32)
        fib = cv2.GaussianBlur(fib, (0, 0), 1.2) * 60
        img -= fib[:, :, None]
        stains = _noise(H, W, 160, rng)
        img *= (0.92 + 0.10 * stains[:, :, None])
    elif world == "desk":
        base = np.array(hex2bgr(tint or "#6b4428"), np.float32)
        y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
        x = np.linspace(0, 1, W, dtype=np.float32)[None, :]
        warp = _noise(H, W, 90, rng) * 6
        grain = np.sin((x * 3 + y * 38 + warp) * math.pi * 2) * 0.5 + 0.5
        fine = _noise(H, W, 3, rng)
        img = base[None, None, :] * (0.72 + 0.22 * grain[:, :, None] + 0.12 * fine[:, :, None])
        light = 1.0 - 0.35 * ((x - 0.3) ** 2 + (y - 0.2) ** 2)
        img *= light[:, :, None]
    elif world == "chalk":
        base = np.array(hex2bgr(tint or "#23302a"), np.float32)
        n = _noise(H, W, 30, rng)
        img = base[None, None, :] * (0.85 + 0.3 * n[:, :, None])
        dust = cv2.GaussianBlur((rng.random((H, W)) > 0.985).astype(np.float32), (0, 0), 3) * 70
        smear = _noise(H, W, 220, rng) * 22
        img += (dust + smear)[:, :, None]
    elif world == "news":
        base = np.array(hex2bgr(tint or "#cfcac0"), np.float32)
        img = np.ones((H, W, 3), np.float32) * base
        # dhundhli 'akhbaar' lines — koi asli shabd nahi (nakli khabar kabhi nahi)
        step = max(10, H // 90)
        for yy in range(int(H * 0.03), H, step):
            if rng.random() < 0.12:
                continue
            x0 = int(rng.integers(0, W // 8)); x1 = int(W - rng.integers(0, W // 5))
            cv2.line(img, (x0, yy), (x1, yy), (120, 120, 120), max(1, step // 5))
        img = cv2.GaussianBlur(img, (0, 0), 2.2)
        img *= (0.9 + 0.12 * _noise(H, W, 120, rng))[:, :, None]
    elif world == "blueprint":
        base = np.array(hex2bgr(tint or "#173a63"), np.float32)
        img = np.ones((H, W, 3), np.float32) * base
        step = max(24, W // 18)
        for xx in range(0, W, step):
            cv2.line(img, (xx, 0), (xx, H), (base * 1.35).tolist(), 1)
        for yy in range(0, H, step):
            cv2.line(img, (0, yy), (W, yy), (base * 1.35).tolist(), 1)
        img *= (0.9 + 0.15 * _noise(H, W, 100, rng))[:, :, None]
    elif world == "studio":
        c1 = np.array(hex2bgr(tint or "#d9a21b"), np.float32)
        c2 = c1 * 0.35
        y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        x = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]
        r = np.sqrt((x - 0.5) ** 2 + (y - 0.35) ** 2)
        img = c1 * (1 - np.clip(r * 1.3, 0, 1)) + c2 * np.clip(r * 1.3, 0, 1)
        img = img * (0.9 + 0.2 * _noise(H, W, 70, rng)[:, :, None])
    else:  # "dark" — Nitish jaisa andhera grunge
        base = np.array(hex2bgr(tint or "#1b1714"), np.float32)
        n = _noise(H, W, 50, rng) * 0.6 + _noise(H, W, 8, rng) * 0.4
        img = base[None, None, :] * (0.7 + 0.8 * n[:, :, None])
        warm = _noise(H, W, 260, rng)[:, :, None]
        img += np.array([4, 10, 22], np.float32)[None, None, :] * warm
    return np.clip(img, 0, 255).astype(np.uint8)


def vignette_mask(W, H, strength=0.45):
    y = np.linspace(-1, 1, H, dtype=np.float32)[:, None]
    x = np.linspace(-1, 1, W, dtype=np.float32)[None, :]
    r = np.sqrt(x * x * 0.8 + y * y)
    m = 1.0 - strength * np.clip((r - 0.55) / 0.85, 0, 1) ** 1.6
    return m[:, :, None]


def grain_frames(W, H, n=4, amount=7, seed=0):
    rng = np.random.default_rng(seed + 7)
    out = []
    for _ in range(n):
        g = rng.normal(0, amount, (H // 2, W // 2)).astype(np.float32)
        g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
        out.append(g[:, :, None])
    return out


# ------------------------------------------------------------------ text / tags (RGBA)
def text_layer(txt, font_name, size, fill="#ffffff", stroke=0, stroke_fill="#000000", pad=6):
    f = font(font_name, size)
    d0 = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    try:
        bb = d0.textbbox((0, 0), txt, font=f, stroke_width=stroke)
    except Exception:
        bb = (0, 0, len(txt) * size // 2, size)
    w, h = bb[2] - bb[0] + pad * 2, bb[3] - bb[1] + pad * 2
    im = Image.new("RGBA", (max(4, w), max(4, h)), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.text((pad - bb[0], pad - bb[1]), txt, font=f, fill=hex2rgb(fill) + (255,),
            stroke_width=stroke, stroke_fill=hex2rgb(stroke_fill) + (255,))
    return pil_rgba_to_np(im)


def torn_edge_poly(w, h, rng, jag=7):
    pts = []
    for x in range(0, w + 1, max(6, w // 40)):
        pts.append((x, rng.uniform(0, jag)))
    for y in range(0, h + 1, max(6, h // 12)):
        pts.append((w - rng.uniform(0, jag), y))
    for x in range(w, -1, -max(6, w // 40)):
        pts.append((x, h - rng.uniform(0, jag)))
    for y in range(h, -1, -max(6, h // 12)):
        pts.append((rng.uniform(0, jag), y))
    return pts


def tag(txt, style, font_name, size, colors, seed=0):
    """Naam / label patti. style: clean | tape | torn | pill | box | stamp. Rang look se. BGRA."""
    txt = safe_text(txt)
    if not txt:
        return None
    if style == "clean":
        # v8.5: Clean floating stylish typography + soft drop shadow + thin gold hairline (NO loud box/label!)
        f = font(font_name, int(size * 1.12))
        d0 = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
        try:
            bb = d0.textbbox((0, 0), txt, font=f)
        except Exception:
            bb = (0, 0, len(txt) * size // 2, size)
        pad = max(18, int(size * 0.45))
        w = max(8, (bb[2] - bb[0]) + pad * 2)
        h = max(8, (bb[3] - bb[1]) + pad * 2 + 10)
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((pad - bb[0], pad - bb[1] + 4), txt, font=f, fill=(0, 0, 0, 215))
        sh = sh.filter(ImageFilter.GaussianBlur(max(6, size // 6)))
        fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        dr = ImageDraw.Draw(fg)
        dr.text((pad - bb[0], pad - bb[1]), txt, font=f, fill=(250, 246, 238, 255))
        lw = max(24, int((bb[2] - bb[0]) * 0.42))
        cx = w // 2
        ly = h - pad + 4
        dr.line([(cx - lw // 2, ly), (cx + lw // 2, ly)], fill=(230, 190, 100, 230), width=max(2, size // 26))
        out_im = Image.alpha_composite(sh, fg)
        return pil_rgba_to_np(out_im)
    rng = random.Random(seed)
    bg, fg, acc = colors
    t = text_layer(txt, font_name, size, fill=fg if style not in ("stamp",) else acc)
    th, tw = t.shape[:2]
    padx, pady = int(size * 0.55), int(size * 0.32)
    W, H = tw + padx * 2, th + pady * 2
    im = Image.new("RGBA", (W + 20, H + 20), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    ox, oy = 10, 10
    if style == "tape":
        dr.rectangle([ox, oy, ox + W, oy + H], fill=hex2rgb(bg) + (235,))
        for k in range(0, W, 9):                         # tape ke kinare zig-zag
            dr.polygon([(ox + k, oy), (ox + k + 4, oy - 4), (ox + k + 9, oy)], fill=hex2rgb(bg) + (235,))
            dr.polygon([(ox + k, oy + H), (ox + k + 4, oy + H + 4), (ox + k + 9, oy + H)], fill=hex2rgb(bg) + (235,))
    elif style == "torn":
        pts = [(ox + x, oy + y) for x, y in torn_edge_poly(W, H, rng, jag=max(4, size // 7))]
        dr.polygon(pts, fill=hex2rgb(bg) + (250,))
    elif style == "pill":
        dr.rounded_rectangle([ox, oy, ox + W, oy + H], radius=H // 2, fill=hex2rgb(bg) + (245,))
    elif style == "stamp":
        dr.rounded_rectangle([ox, oy, ox + W, oy + H], radius=6, outline=hex2rgb(acc) + (240,), width=max(3, size // 9))
    else:  # box
        dr.rectangle([ox, oy, ox + W, oy + H], fill=hex2rgb(bg) + (245,))
        dr.rectangle([ox, oy + H - max(3, size // 10), ox + W, oy + H], fill=hex2rgb(acc) + (255,))
    base = pil_rgba_to_np(im)
    over_rgba(base, t, ox + padx, oy + pady)
    ang = rng.uniform(-4, 4) if style in ("tape", "torn", "stamp") else 0
    return rotate_rgba(base, ang)


def over_rgba(dst, src, x, y):
    """RGBA par RGBA (dono BGRA)."""
    H, W = dst.shape[:2]
    h, w = src.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return dst
    s = src[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    d = dst[y0:y1, x0:x1].astype(np.float32)
    sa = s[:, :, 3:4] / 255.0
    da = d[:, :, 3:4] / 255.0
    oa = sa + da * (1 - sa)
    oc = (s[:, :, :3] * sa + d[:, :, :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    dst[y0:y1, x0:x1, :3] = oc.astype(np.uint8)
    dst[y0:y1, x0:x1, 3:4] = (oa * 255).astype(np.uint8)
    return dst


# ------------------------------------------------------------------ marks (hand-drawn, har baar alag)
def rough_ellipse_pts(cx, cy, rx, ry, rng, turns=1.12, n=90, wob=0.06):
    pts = []
    ph = rng.uniform(0, math.pi * 2)
    for k in range(n + 1):
        a = ph + (k / n) * math.pi * 2 * turns
        jit = 1 + wob * math.sin(a * 3 + ph) + rng.uniform(-wob, wob) * 0.4
        pts.append((cx + math.cos(a) * rx * jit, cy + math.sin(a) * ry * jit))
    return pts


def draw_partial(frame, pts, p, color_bgr, thick):
    """pts ki rekha ka p (0..1) hissa — 'haath se banta' gola/rekha."""
    if p <= 0 or len(pts) < 2:
        return frame
    k = max(2, int(len(pts) * clamp(p)))
    arr = np.array(pts[:k], np.int32).reshape(-1, 1, 2)
    cv2.polylines(frame, [arr], False, color_bgr, thick, lineType=cv2.LINE_AA)
    return frame


def arrow_pts(x0, y0, x1, y1, rng, curve=0.25, n=40):
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = x1 - x0, y1 - y0
    nx, ny = -dy, dx
    c = curve * rng.choice([-1, 1])
    cx, cy = mx + nx * c, my + ny * c
    pts = []
    for k in range(n + 1):
        u = k / n
        x = (1 - u) ** 2 * x0 + 2 * (1 - u) * u * cx + u * u * x1
        y = (1 - u) ** 2 * y0 + 2 * (1 - u) * u * cy + u * u * y1
        pts.append((x, y))
    return pts


def arrow_head(frame, pts, color_bgr, size, thick):
    if len(pts) < 3:
        return
    (x0, y0), (x1, y1) = pts[-3], pts[-1]
    a = math.atan2(y1 - y0, x1 - x0)
    for s in (2.6, -2.6):
        xa = x1 - size * math.cos(a + s * 0.17)
        ya = y1 - size * math.sin(a + s * 0.17)
        cv2.line(frame, (int(x1), int(y1)), (int(xa), int(ya)), color_bgr, thick, cv2.LINE_AA)


def highlight_bar(frame, x0, y0, x1, y1, p, color_bgr, alpha=0.42):
    """Highlighter jaisa peela patta jo baayein se daayein chalta hai."""
    if p <= 0:
        return frame
    xe = int(x0 + (x1 - x0) * clamp(p))
    x0, y0, x1, y1 = int(x0), int(y0), int(xe), int(y1)
    H, W = frame.shape[:2]
    x0, x1 = max(0, x0), min(W, x1)
    y0, y1 = max(0, y0), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return frame
    roi = frame[y0:y1, x0:x1].astype(np.float32)
    col = np.array(color_bgr, np.float32)[None, None, :]
    frame[y0:y1, x0:x1] = (roi * (1 - alpha) + roi * col / 255.0 * alpha * 1.0 + col * alpha * 0.25).clip(0, 255).astype(np.uint8)
    return frame


def marker_stroke(w, h, color_bgr, seed=0):
    """v8.3.2: ASLI marker / highlighter ka stroke (BGRA): halka tirchha, kinare khurdure, ink ki dhaariyaan,
    shuru-aakhir me zyada syahi. Ek baar banao, phir progressively (baayein -> daayein) dikhao."""
    rng = np.random.default_rng(int(seed) + 77)
    w, h = max(8, int(w)), max(6, int(h))
    pad = h
    Wc, Hc = w + pad * 2, h * 3
    a = np.zeros((Hc, Wc), np.float32)
    ys = Hc / 2 + np.cumsum(rng.normal(0, h * 0.02, Wc))            # haath ki halki lehar
    ys -= np.linspace(0, h * 0.35, Wc) * rng.choice([-1, 1])        # halka tirchha
    thick = h * (0.85 + 0.15 * np.sin(np.linspace(0, rng.uniform(2, 5), Wc)))
    xx = np.arange(Wc)
    for x in range(pad // 2, Wc - pad // 2):
        t0 = int(ys[x] - thick[x] / 2); t1 = int(ys[x] + thick[x] / 2)
        a[max(0, t0):min(Hc, t1), x] = 1.0
    # kinare khurdure
    edge = cv2.GaussianBlur((rng.random((Hc, Wc)) > 0.5).astype(np.float32), (0, 0), 1.2)
    a = a * (0.88 + 0.12 * edge)
    # ink ki dhaariyaan (lambi, halki)
    streak = rng.normal(1.0, 0.09, (Hc, 1)).astype(np.float32)
    streak = cv2.GaussianBlur(np.repeat(streak, Wc, 1), (0, 0), sigmaX=6, sigmaY=0.6)
    a *= np.clip(streak, 0.72, 1.12)
    # shuru / aakhir me syahi zyada (pen ruka)
    end = np.ones(Wc, np.float32)
    k = max(3, pad)
    end[:k * 2] += np.linspace(0.18, 0, k * 2)
    end[-k * 2:] += np.linspace(0, 0.18, k * 2)
    a *= end[None, :]
    # gol siraa
    a[:, :pad // 2] = 0; a[:, Wc - pad // 2:] = 0
    a = cv2.GaussianBlur(a, (0, 0), 0.9)
    out = np.zeros((Hc, Wc, 4), np.uint8)
    out[:, :, 0], out[:, :, 1], out[:, :, 2] = color_bgr[0], color_bgr[1], color_bgr[2]
    out[:, :, 3] = np.clip(a * 235, 0, 255).astype(np.uint8)
    return out


def marker_reveal(layer, p):
    """layer ka baayein se p hissa (baaki transparent) – stroke khinchta hua."""
    if layer is None or p <= 0:
        return None
    out = layer.copy()
    x = int(out.shape[1] * clamp(p))
    out[:, x:, 3] = 0
    return out


def torn_mask(W, H, p, seed, direction="up"):
    """Kagaz phatne wala reveal mask (1 = naya dikhe). Kinara har seed par alag."""
    rng = np.random.default_rng(seed)
    m = np.zeros((H, W), np.float32)
    if direction in ("up", "down"):
        xs = np.arange(W)
        base = (np.cumsum(rng.normal(0, 3.2, W)) * 0.9)
        base = cv2.GaussianBlur(base.reshape(1, -1).astype(np.float32), (0, 0), 3).ravel()
        edge = H * (1 - ease_in_out(p)) + base
        if direction == "down":
            edge = H - edge
        yy = np.arange(H)[:, None]
        m = (yy > edge[None, :]).astype(np.float32) if direction == "up" else (yy < edge[None, :]).astype(np.float32)
    else:
        base = cv2.GaussianBlur((np.cumsum(rng.normal(0, 3.2, H)) * 0.9).reshape(-1, 1).astype(np.float32), (0, 0), 3).ravel()
        edge = W * ease_in_out(p) + base
        xx = np.arange(W)[None, :]
        m = (xx < edge[:, None]).astype(np.float32)
    return cv2.GaussianBlur(m, (0, 0), 1.2)
