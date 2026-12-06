"""v8.5 FLY-TO CINEMATIC MAP + CUTOUT POPUP ENGINE (Dhruv Rathee / Nitish Rajput style).

Supports:
  1) World Multi-Country Fly-To (2 to 15 countries): camera smoothly flies from country to country,
     highlights each country in cohesive warm-gold/terracotta, draws a thin curved flight arc, and
     optionally pops up a subject/person/animal cutout image directly above that country!
  2) India Multi-State / Multi-City Fly-To (e.g., Jaipur -> Delhi -> Madhya Pradesh) using official
     India boundaries (full J&K + Ladakh) with 3D-style shadow, pinpoint stem, and clean no-box text.

style.txt switch: fly_to_map = haan (default haan; nahi = purana static multi_route)
100% offline (PIL + NumPy + OpenCV -> FFmpeg), zero paid APIs.
"""
import math
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import places
from .bible import font_path


def _merc(lat):
    lat = max(-78.0, min(78.0, float(lat)))
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


def _ease_inout(t):
    t = max(0.0, min(1.0, float(t)))
    return 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def _ease_back(t):
    t = max(0.0, min(1.0, float(t)))
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * (t - 1.0) ** 3 + c1 * (t - 1.0) ** 2


def _rings_xy(rings):
    out = []
    for r in rings:
        a = np.array(r, dtype=np.float64)
        if len(a) < 3 or a[:, 0].max() - a[:, 0].min() > 180:
            continue
        y = np.degrees(np.log(np.tan(math.pi / 4 + np.radians(np.clip(a[:, 1], -78, 78)) / 2)))
        out.append(np.stack([a[:, 0], y], axis=1))
    return out


def _load_font(size, bold=True):
    root = Path(__file__).resolve().parents[2] / "assets" / "fonts"
    cands = (
        [root / "Poppins-ExtraBold.ttf", root / "Mukta-ExtraBold.ttf"]
        if bold else [root / "Poppins-SemiBold.ttf", root / "Mukta-ExtraBold.ttf"]
    )
    for p in cands:
        if p.exists():
            try:
                return ImageFont.truetype(str(p), max(10, int(size)))
            except Exception:
                pass
    try:
        return ImageFont.truetype(font_path("bold" if bold else "regular"), max(10, int(size)))
    except Exception:
        return ImageFont.load_default()


def _make_cutout_disc(img_path, size=170):
    """Turns any real photo into a clean Dhruv/Nitish-style circular/framed cutout with crisp ivory rim."""
    try:
        src = Image.open(str(img_path)).convert("RGB")
        w, h = src.size
        s = min(w, h)
        # Bias slightly upward to keep faces centered
        left = (w - s) // 2
        top = max(0, int((h - s) * 0.25))
        src = src.crop((left, top, left + s, top + s)).resize((size - 16, size - 16), Image.LANCZOS)
        out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(out)
        d.ellipse([2, 2, size - 2, size - 2], fill=(246, 241, 230, 255))
        mask = Image.new("L", (size - 16, size - 16), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, size - 16, size - 16], fill=255)
        out.paste(src, (8, 8), mask)
        return out
    except Exception:
        return None


def _draw_clean_text(im, text, font, cx, y, fill=(248, 244, 236), alpha=1.0):
    if not text or alpha <= 0.02:
        return
    d0 = ImageDraw.Draw(im)
    tw = d0.textlength(text, font=font)
    x0 = max(18, min(im.width - tw - 18, cx - tw / 2))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((x0, y + 4), text, font=font, fill=(0, 0, 0, int(205 * alpha)))
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    im.paste(sh, (0, 0), sh)
    fg = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(fg).text((x0, y), text, font=font, fill=fill + (int(255 * alpha),))
    im.paste(fg, (0, 0), fg)


def _bg_canvas(W, H):
    yy = np.linspace(-1, 1, H)[:, None]
    xx = np.linspace(-1, 1, W)[None, :]
    k = np.clip(1.0 - np.sqrt(xx * xx * 1.1 + yy * yy * 0.9) * 0.85, 0, 1)[..., None]
    arr = np.array([8, 10, 15], np.float32) * (1 - k) + np.array([22, 30, 42], np.float32) * k
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def render_fly_to(stops, dur, out, W, H, style=None, fps=30, india_mode=False):
    """
    stops: list of dicts [{"name": "India"|"Jaipur", "label": "INDIA", "sub": "75 YRS", "cutout": "/path/img.jpg"}]
    Supports 2 to 15 stops across World countries OR India states/cities!
    Returns Path(out) on success, else None.
    """
    if not stops or len(stops) < 1:
        return None
    stops = list(stops)[:15]
    try:
        if india_mode:
            ind = places.india()
            rings = {k: _rings_xy(v["rings"]) for k, v in ind["states"].items() if v.get("rings")}
            base_scale = W / 36.0
        else:
            w_data = places.world()
            rings = {nm: _rings_xy(c["rings"]) for nm, c in w_data.items() if c.get("rings")}
            base_scale = W / 88.0

        resolved = []
        for st in stops:
            nm = str(st.get("name") or "").strip()
            cx, cy, key_nm = None, None, nm
            if india_mode:
                pl = places.find(nm) if hasattr(places, "find") else None
                if pl and pl.get("lonlat"):
                    cx, cy = float(pl["lonlat"][0]), _merc(float(pl["lonlat"][1]))
                    key_nm = pl.get("state") or nm
                elif nm in rings and rings[nm]:
                    big = max(rings[nm], key=len)
                    cx, cy = float(big[:, 0].mean()), float(big[:, 1].mean())
            else:
                wn = places._world_name(nm) if hasattr(places, "_world_name") else nm
                if wn in rings and rings[wn]:
                    big = max(rings[wn], key=len)
                    cx, cy = float(big[:, 0].mean()), float(big[:, 1].mean())
                    key_nm = wn
            if cx is None:
                continue
            badge = _make_cutout_disc(st.get("cutout"), int(W * 0.30)) if st.get("cutout") else None
            resolved.append({
                "key": key_nm, "xy": (cx, cy),
                "label": str(st.get("label") or nm).upper()[:24],
                "sub": str(st.get("sub") or "").upper()[:32],
                "badge": badge,
            })

        if not resolved:
            return None

        dur = max(1.8, float(dur))
        n_frames = max(2, int(round(dur * fps)))
        n_stops = len(resolved)
        seg_dur = dur / n_stops
        fly_dur = min(0.65, seg_dur * 0.32)
        bg = _bg_canvas(W, H)
        f_title = _load_font(W * 0.058, bold=True)
        f_sub = _load_font(W * 0.028, bold=False)

        from render import enc_args
        out = Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"
        ] + list(enc_args(style or {})) + [str(out)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

        try:
            for i in range(n_frames):
                t = i / fps
                idx = min(n_stops - 1, int(t / seg_dur))
                lt = t - idx * seg_dur
                cur = resolved[idx]
                if idx > 0 and lt < fly_dur:
                    p_fly = _ease_inout(lt / max(1e-4, fly_dur))
                    prev = resolved[idx - 1]
                    cam_x = prev["xy"][0] + (cur["xy"][0] - prev["xy"][0]) * p_fly
                    cam_y = prev["xy"][1] + (cur["xy"][1] - prev["xy"][1]) * p_fly
                else:
                    cam_x, cam_y = cur["xy"]

                tilt = 0.84
                def P(arr):
                    px = W * 0.5 + (arr[:, 0] - cam_x) * base_scale
                    py = H * 0.56 - (arr[:, 1] - cam_y) * base_scale * tilt
                    return list(zip(px.tolist(), py.tolist()))

                def P1(x, y):
                    return (W * 0.5 + (x - cam_x) * base_scale, H * 0.56 - (y - cam_y) * base_scale * tilt)

                im = bg.copy()
                lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                d = ImageDraw.Draw(lay)
                for nm, rr in rings.items():
                    is_act = (nm == cur["key"])
                    col = (198, 148, 66, 255) if is_act else (30, 38, 50, 255)
                    out_c = (250, 224, 165, 240) if is_act else (58, 70, 88, 175)
                    for r in rr:
                        pts = P(r[::max(1, len(r) // 130)])
                        if len(pts) >= 3:
                            d.polygon(pts, fill=col, outline=out_c)
                im.paste(lay, (0, 0), lay)

                # Draw thin flight arc from previous stop to current stop
                if idx > 0:
                    ax, ay = P1(*resolved[idx - 1]["xy"])
                    bx, by = P1(*cur["xy"])
                    p_arc = _ease_inout(min(1.0, lt / max(1e-4, fly_dur)))
                    mx, my = (ax + bx) / 2, (ay + by) / 2
                    qx, qy = mx, my - max(30, math.hypot(bx - ax, by - ay) * 0.35)
                    arc_pts = [((1 - s) ** 2 * ax + 2 * (1 - s) * s * qx + s ** 2 * bx,
                                (1 - s) ** 2 * ay + 2 * (1 - s) * s * qy + s ** 2 * by)
                               for s in np.linspace(0, p_arc, 32)]
                    ov_a = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    ImageDraw.Draw(ov_a).line(arc_pts, fill=(240, 210, 140, 230), width=max(2, W // 240), joint="curve")
                    im.paste(ov_a, (0, 0), ov_a)

                # Pop-up cutout + clean no-box typography
                pop_t = max(0.0, lt - (fly_dur * 0.55 if idx > 0 else 0.08))
                pop_p = _ease_back(min(1.0, pop_t / max(0.25, seg_dur * 0.30)))
                if pop_p > 0.05:
                    px, py = P1(*cur["xy"])
                    if cur["badge"] is not None:
                        sc = max(0.15, min(1.08, pop_p))
                        bw = max(16, int(cur["badge"].width * sc))
                        bh = max(16, int(cur["badge"].height * sc))
                        bi = cur["badge"].resize((bw, bh), Image.LANCZOS)
                        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                        ImageDraw.Draw(sh).ellipse([px - bw * 0.32, py - 10, px + bw * 0.32, py + 10],
                                                   fill=(0, 0, 0, int(155 * min(1.0, pop_p))))
                        sh = sh.filter(ImageFilter.GaussianBlur(8))
                        im.paste(sh, (0, 0), sh)
                        im.paste(bi, (int(px - bw / 2), int(py - bh - 16)), bi)
                    else:
                        ov_p = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                        ImageDraw.Draw(ov_p).ellipse([px - 7, py - 7, px + 7, py + 7],
                                                     fill=(245, 215, 130, 255), outline=(255, 255, 255, 255), width=2)
                        im.paste(ov_p, (0, 0), ov_p)

                    a_txt = min(1.0, pop_p)
                    _draw_clean_text(im, cur["label"], f_title, px, py + 20, fill=(250, 246, 238), alpha=a_txt)
                    if cur["sub"]:
                        _draw_clean_text(im, cur["sub"], f_sub, px, py + 24 + f_title.size, fill=(235, 195, 105), alpha=a_txt)

                proc.stdin.write(im.tobytes())
        finally:
            try:
                proc.stdin.close()
            except Exception:
                pass
            proc.wait()

        return out if out.exists() and out.stat().st_size > 2000 else None
    except Exception as e:
        from common import log
        log(f"   ⚠️ map_fly skip: {str(e)[:90]}", show=True)
        return None
