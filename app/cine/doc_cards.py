"""v3.20 DOCUMENTARY & EXPLAINER MOTION-GRAPHICS CARDS (PIL + NumPy -> FFmpeg pipe).

After Effects / Documentary / Dhruv Rathee-style animated scenes rendered at native
1080x1920 30fps without requiring Node.js or external renderers:

  1. render_news_highlight  : Dark grunge canvas + crisp newspaper/fact card + animated yellow
                              marker highlighter sweep (left-to-right ease-out).
  2. render_polaroid_archival: Blueprint/vintage textured backdrop + tilted Polaroid archival
                              photo + masking tape + soft shadow + ease-out slide-in.
  3. render_stat_pro        : Rolling number counter + glowing neon accent + up/down trend
                              chevrons + optional red STAMP SLAM with micro camera shake.
  4. render_data_table      : Dark comparison table with staggered rows & yellow row highlight.
"""
import math
import random
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .bible import font_path
from .cards import NUM_RE, _fit_font, latin

STAMP_WORDS = {
    "SCAM", "DANGER", "ALERT", "BANNED", "ILLEGAL", "FAKE", "SHOCKING",
    "WARNING", "CRISIS", "REJECT", "INVALID", "ARRESTED", "GUILTY", "BIGGEST",
}


def _ease_out(t):
    t = max(0.0, min(1.0, float(t)))
    return 1.0 - (1.0 - t) ** 3


def _ease_back(t):
    """Subtle spring overshoot (After Effects style) without cartoonish bounce."""
    t = max(0.0, min(1.0, float(t)))
    c1 = 1.35
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def _grunge_bg(W, H, pal, seed=0, grid=False):
    """Dark textured documentary background with vignette, film grain, and optional blueprint grid."""
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    x = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    c1 = np.array(pal.get("bg1", (14, 18, 26)), dtype=np.float32) * 0.78
    c2 = np.array(pal.get("bg2", (26, 36, 52)), dtype=np.float32) * 0.85
    r = np.sqrt((x - 0.5) ** 2 * 1.45 + (y - 0.45) ** 2 * 1.25)
    k = np.clip(1.0 - r * 1.35, 0.0, 1.0)[..., None]
    img = c1 * (1.0 - k) + c2 * k

    # Soft vignette darkening at edges
    vig = np.clip(1.0 - (r ** 2) * 0.55, 0.45, 1.0)[..., None]
    img *= vig

    # Subtle paper/film grain
    rng = np.random.default_rng(seed)
    img += rng.normal(0, 4.2, (H, W, 1)).astype(np.float32)
    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")

    if grid:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        step = max(48, W // 18)
        for gx in range(0, W, step):
            d.line([(gx, 0), (gx, H)], fill=(140, 185, 230, 18), width=1)
        for gy in range(0, H, step):
            d.line([(0, gy), (W, gy)], fill=(140, 185, 230, 18), width=1)
        # Stronger major grid lines every 4 cells
        for gx in range(0, W, step * 4):
            d.line([(gx, 0), (gx, H)], fill=(140, 185, 230, 32), width=2)
        for gy in range(0, H, step * 4):
            d.line([(0, gy), (W, gy)], fill=(140, 185, 230, 32), width=2)
        base = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
    return base


def _wrap_text(text, font, max_w):
    words = (text or "").split()
    if not words:
        return []
    lines, cur = [], words[0]
    for w in words[1:]:
        test = cur + " " + w
        if font.getlength(test) <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def _draw_shadow_box(canvas, box, radius=20, fill=(248, 245, 238, 255), shadow_alpha=115, blur=22):
    W, H = canvas.size
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    x0, y0, x1, y1 = box
    sd.rounded_rectangle((x0 + 8, y0 + 18, x1 + 8, y1 + 18), radius=radius, fill=(0, 0, 0, shadow_alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    canvas.alpha_composite(sh)
    cd = ImageDraw.Draw(canvas)
    cd.rounded_rectangle(box, radius=radius, fill=fill)


# ------------------------------------------------------------------ 1. News / Fact Highlighter Card
class NewsHighlightCard:
    """v4.13 Realistic 2-Column Broadsheet Newspaper Clipping (Nitish Rajput / Dhruv Rathee style)."""

    def __init__(self, source, headline, highlight_phrase, W, H, pal, dur, date_str=""):
        self.W, self.H, self.pal, self.dur = W, H, pal, max(0.8, dur)
        self.source = latin(source or "THE DAILY CHRONICLE").upper()
        self.headline = latin(headline or "").strip()
        self.hl = latin(highlight_phrase or "").strip()
        self.date_str = latin(date_str or "SPECIAL INVESTIGATION EDITION").upper()
        self.bg = _grunge_bg(W, H, pal, seed=len(self.headline) * 13 + 7, grid=True).filter(ImageFilter.GaussianBlur(3))
        self.f_mast = _fit_font("serif", self.source, W * 0.72, int(W * 0.052))
        self.f_meta = _fit_font("bold", self.date_str + "  |  PAGE A1", W * 0.76, int(W * 0.022))
        self.f_head = _fit_font("bold", "W" * 18, W * 0.76, int(W * 0.048))
        self.f_sub = _fit_font("serif", "SPECIAL REPORT & PUBLIC RECORD ARCHIVE", W * 0.76, int(W * 0.023))
        self.f_body = _fit_font("serif", "W" * 34, W * 0.36, int(W * 0.020))
        self.lines = _wrap_text(self.headline, self.f_head, int(W * 0.72))[:4]
        # Build topic-contextual surrounding newsprint columns (no blank space, no repetitive dots)
        _kw = " ".join(re.findall(r"[A-Za-z0-9]{3,}", self.headline)[:5]) or "the latest development"
        _src_lbl = self.source.title()
        self.col_left = _wrap_text(
            f"NEW DELHI — Official records and independent analysts reviewing {_kw} confirmed new details "
            f"earlier this week. According to documents cited by {_src_lbl}, timelines and public filings "
            f"point to major shifts across the sector as observers track the unfolding story closely.",
            self.f_body, int(W * 0.34),
        )[:6]
        self.col_right = _wrap_text(
            f"Further verification from industry trackers highlights how {_kw} drew widespread attention "
            f"nationwide. Experts quoted in the briefing noted that verified numbers and archival reports "
            f"remain central to understanding the full impact on audiences and stakeholders alike.",
            self.f_body, int(W * 0.34),
        )[:6]
        self.top_ticker = f"VOL. XLII  •  {self.date_str[:28]}  •  NATIONAL EDITION  •  P. 01"
        # Pick which line gets the yellow marker sweep
        self.hl_idx = -1
        if self.hl:
            hll = self.hl.lower()
            for idx, ln in enumerate(self.lines):
                if any(tok in ln.lower() for tok in hll.split() if len(tok) > 2):
                    self.hl_idx = idx
                    break
        if self.hl_idx < 0 and self.lines:
            self.hl_idx = min(1, len(self.lines) - 1)
        # Pre-generate warm realistic newsprint paper texture once
        self._paper_tex = self._make_paper_base()

    def _make_paper_base(self):
        W, H = self.W, self.H
        card_w = int(W * 0.88)
        card_h = int(H * (0.58 if H > W else 0.76))
        rng = np.random.default_rng(abs(hash(self.headline)) % 100000 + 413)
        # Warm aged newsprint cream with organic subtle paper grain
        base_rgb = np.zeros((card_h, card_w, 3), dtype=np.float32)
        base_rgb[:, :, 0] = 242.0
        base_rgb[:, :, 1] = 236.0
        base_rgb[:, :, 2] = 223.0
        grain = rng.normal(0.0, 4.2, (card_h, card_w, 1)).astype(np.float32)
        # Soft horizontal paper crease near middle
        yy = np.linspace(-1.0, 1.0, card_h, dtype=np.float32)[:, None]
        crease = -7.0 * np.exp(-((yy - 0.04) / 0.018) ** 2)
        # Gentle edge ageing vignette
        xx = np.linspace(-1.0, 1.0, card_w, dtype=np.float32)[None, :]
        edge = -10.0 * (xx ** 4 + yy ** 4) * 0.5
        arr = np.clip(base_rgb + grain + crease[:, :, None] + edge[:, :, None], 190, 252).astype(np.uint8)
        return Image.fromarray(arr, "RGB").convert("RGBA")

    def frame(self, i, fps=30):
        t = i / fps
        W, H = self.W, self.H
        base = self.bg.copy().convert("RGBA")

        enter = _ease_back(t / 0.48)
        y_slide = int((1.0 - _ease_out(t / 0.45)) * (H * 0.07))
        paper = self._paper_tex.copy()
        card_w, card_h = paper.size
        cx, cy = W // 2, int(H * 0.47) + y_slide
        x0, y0 = cx - card_w // 2, cy - card_h // 2

        d = ImageDraw.Draw(paper)
        pad = int(card_w * 0.055)
        ink_dark = (22, 22, 26, 255)
        ink_dim = (88, 84, 78, 220)
        ink_faint = (120, 115, 106, 195)
        rule_col = (46, 44, 42, 230)

        # Top crimson news strip + classic double masthead border
        d.rectangle((0, 0, card_w, 10), fill=(178, 28, 28, 255))
        y = 22
        # Centered newspaper masthead
        mw = int(self.f_mast.getlength(self.source))
        d.text(((card_w - mw) // 2, y), self.source, font=self.f_mast, fill=ink_dark)
        y += self.f_mast.size + 10
        d.line([(pad, y), (card_w - pad, y)], fill=rule_col, width=3)
        d.line([(pad, y + 5), (card_w - pad, y + 5)], fill=rule_col, width=1)
        y += 12
        # Edition/date ticker line
        tw_m = int(self.f_meta.getlength(self.top_ticker))
        d.text((max(pad, (card_w - tw_m) // 2), y), self.top_ticker, font=self.f_meta, fill=ink_dim)
        y += self.f_meta.size + 8
        d.line([(pad, y), (card_w - pad, y)], fill=(150, 145, 136, 220), width=1)
        y += 14

        # Subtle dimmed lead-in kicker above main headline
        d.text((pad, y), "SPECIAL REPORT  •  VERIFIED ARCHIVE", font=self.f_sub, fill=(168, 32, 32, 230))
        y += self.f_sub.size + 12

        # Main Headline + Animated Yellow Highlighter Sweep
        hl_prog = _ease_out((t - 0.50) / 0.65)
        line_h = int(self.f_head.size * 1.32)
        for idx, ln in enumerate(self.lines):
            if idx == self.hl_idx and hl_prog > 0.01:
                tw = int(self.f_head.getlength(ln))
                hx0 = pad - 8
                hx1 = hx0 + int((tw + 16) * hl_prog)
                hy0 = y - 3
                hy1 = y + self.f_head.size + 8
                d.rounded_rectangle((hx0, hy0, max(hx0 + 4, hx1), hy1), radius=6, fill=(255, 224, 48, 230))
            d.text((pad, y), ln, font=self.f_head, fill=ink_dark)
            y += line_h

        y += 10
        d.line([(pad, y), (card_w - pad, y)], fill=(165, 158, 148, 220), width=2)
        y += 14

        # Realistic 2-Column Newsprint Article Body (fills remaining broadsheet cleanly)
        mid_x = card_w // 2
        col_gap = int(card_w * 0.03)
        col1_x = pad
        col2_x = mid_x + col_gap // 2
        body_lh = int(self.f_body.size * 1.38)
        max_body_y = card_h - pad
        # Vertical column divider rule
        d.line([(mid_x, y), (mid_x, max(y + 10, max_body_y - 6))], fill=(180, 174, 162, 190), width=1)

        cy1 = y
        for bl in self.col_left:
            if cy1 + body_lh > max_body_y:
                break
            d.text((col1_x, cy1), bl, font=self.f_body, fill=ink_faint)
            cy1 += body_lh

        cy2 = y
        for bl in self.col_right:
            if cy2 + body_lh > max_body_y:
                break
            d.text((col2_x, cy2), bl, font=self.f_body, fill=ink_faint)
            cy2 += body_lh

        # Composite shadow + realistic newspaper clipping onto dark grunge backdrop
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        _draw_shadow_box(layer, (x0, y0, x0 + card_w, y0 + card_h), radius=6, fill=(238, 232, 218, 255), shadow_alpha=145, blur=26)
        layer.alpha_composite(paper, (x0, y0))

        sc = (0.91 + 0.09 * min(1.03, enter)) * (1.0 + 0.03 * (t / self.dur))
        if abs(sc - 1.0) > 0.002:
            nw, nh = max(2, int(W * sc)), max(2, int(H * sc))
            scaled = layer.resize((nw, nh), Image.Resampling.BILINEAR)
            ox, oy = (W - nw) // 2, (H - nh) // 2
            base.alpha_composite(scaled, (ox, oy))
        else:
            base.alpha_composite(layer)

        try:
            _ang = 1.8 - 1.2 * min(1.0, t / max(0.8, self.dur * 0.7))
            _rot = base.rotate(_ang, resample=Image.BICUBIC, expand=False)
            _z = 1.04
            _zw, _zh = int(W * _z), int(H * _z)
            _rot = _rot.resize((_zw, _zh), Image.BILINEAR)
            _x0, _y0 = (_zw - W) // 2, (_zh - H) // 2
            return _rot.crop((_x0, _y0, _x0 + W, _y0 + H)).convert("RGB")
        except Exception:
            return base.convert("RGB")


# ------------------------------------------------------------------ 2. Polaroid Archival Card
class PolaroidArchivalCard:
    def __init__(self, img_path, caption, W, H, pal, dur, angle=-2.6):
        self.W, self.H, self.pal, self.dur = W, H, pal, max(0.8, dur)
        self.angle = angle
        self.caption = latin(caption or "").strip()[:56]
        self.bg = _grunge_bg(W, H, pal, seed=len(str(img_path)) * 11, grid=True)
        self.photo = Image.open(img_path).convert("RGB")
        self.f_cap = _fit_font("serif", self.caption or "ARCHIVE", W * 0.72, int(W * 0.036))

        # Pre-render the Polaroid card once for fast frame compositing
        pw = int(W * 0.80)
        pad = int(W * 0.032)
        bot_pad = int(W * 0.12)
        img_w = pw - 2 * pad
        ar = self.photo.height / max(1, self.photo.width)
        img_h = int(min(H * 0.44, max(W * 0.45, img_w * ar)))
        ph = pad + img_h + bot_pad

        # Center-crop photo cleanly to (img_w, img_h)
        scale = max(img_w / self.photo.width, img_h / self.photo.height)
        rw, rh = max(img_w, int(self.photo.width * scale)), max(img_h, int(self.photo.height * scale))
        crop_p = self.photo.resize((rw, rh), Image.Resampling.LANCZOS)
        left, top = (rw - img_w) // 2, (rh - img_h) // 2
        crop_p = crop_p.crop((left, top, left + img_w, top + img_h))

        # Build Polaroid frame + masking tape
        canvas_pad = 90
        card = Image.new("RGBA", (pw + canvas_pad * 2, ph + canvas_pad * 2), (0, 0, 0, 0))
        # Shadow
        sh = Image.new("RGBA", card.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle(
            (canvas_pad + 10, canvas_pad + 20, canvas_pad + pw + 10, canvas_pad + ph + 20),
            radius=10, fill=(0, 0, 0, 140),
        )
        sh = sh.filter(ImageFilter.GaussianBlur(22))
        card.alpha_composite(sh)

        # Cream archival paper border
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle(
            (canvas_pad, canvas_pad, canvas_pad + pw, canvas_pad + ph),
            radius=8, fill=(246, 242, 232, 255),
        )
        card.paste(crop_p, (canvas_pad + pad, canvas_pad + pad))

        # Masking tape strip on top-center
        tape_w, tape_h = int(pw * 0.28), int(W * 0.048)
        tx0 = canvas_pad + pw // 2 - tape_w // 2
        ty0 = canvas_pad - tape_h // 2 + 6
        cd.polygon(
            [(tx0 + 6, ty0), (tx0 + tape_w, ty0 + 3), (tx0 + tape_w - 5, ty0 + tape_h), (tx0, ty0 + tape_h - 3)],
            fill=(232, 212, 162, 195),
        )

        # Caption in bottom Polaroid margin
        if self.caption:
            tw = cd.textlength(self.caption, font=self.f_cap)
            cd.text(
                (canvas_pad + pw / 2 - tw / 2, canvas_pad + pad + img_h + (bot_pad - self.f_cap.size) / 2),
                self.caption, font=self.f_cap, fill=(45, 42, 38, 240),
            )

        self.card_rgba = card.rotate(self.angle, resample=Image.Resampling.BICUBIC, expand=True)

    def frame(self, i, fps=30):
        t = i / fps
        W, H = self.W, self.H
        base = self.bg.copy().convert("RGBA")

        p = _ease_out(t / 0.55)
        drift_sc = 1.0 + 0.045 * (t / self.dur)
        y_off = int((1.0 - p) * H * 0.14)
        cw, ch = self.card_rgba.size
        nw, nh = max(2, int(cw * drift_sc)), max(2, int(ch * drift_sc))
        c_img = self.card_rgba.resize((nw, nh), Image.Resampling.BILINEAR)

        ox = (W - nw) // 2
        oy = int(H * 0.45) - nh // 2 + y_off
        base.alpha_composite(c_img, (ox, oy))
        return base.convert("RGB")


# ------------------------------------------------------------------ 3. Pro Stat Counter + Stamp Slam
class StatCounterProCard:
    def __init__(self, value, label, W, H, pal, dur, sub="", stamp="", trend="", bg_path=None):
        self.W, self.H, self.pal, self.dur = W, H, pal, max(0.8, dur)
        _raw_v = re.sub(r"\s*(?:प्रतिशत|प्रतीशत|percent|per\s*cent|pratisht|pratishat)\b", "%", str(value or ""), flags=re.I)
        _raw_v = re.sub(r"\s+%", "%", _raw_v).strip()
        self.value = latin(_raw_v).upper()
        self.value = re.sub(r"\s*(?:PRATISHT|PRATISHAT|PERCENT)\b", "%", self.value).replace(" %", "%")
        self.label = latin(label or "").upper()
        # v6.12 FIX: ₹ symbol serif font me '8' ban jaata tha ("₹50,000" -> "850,000"); Rs. har font me saaf dikhta hai
        _sub_clean = str(sub or "").replace("₹", "Rs. ")
        self.sub = latin(_sub_clean).replace("₹", "Rs. ")
        self.stamp = latin(stamp or "").upper()
        self.trend = (trend or "").lower()  # "up" | "down" | ""
        _bg_img = None
        if bg_path and Path(str(bg_path)).exists():
            try:
                _im = Image.open(bg_path).convert("RGB")
                _r = max(W / max(1, _im.width), H / max(1, _im.height))
                _nw, _nh = max(W, int(_im.width * _r)), max(H, int(_im.height * _r))
                _im = _im.resize((_nw, _nh), Image.Resampling.LANCZOS)
                _im = _im.crop(((_nw - W) // 2, (_nh - H) // 2, (_nw - W) // 2 + W, (_nh - H) // 2 + H))
                _im = _im.filter(ImageFilter.GaussianBlur(4))
                _ov = Image.new("RGBA", (W, H), (6, 10, 18, 155))
                _bg_img = Image.alpha_composite(_im.convert("RGBA"), _ov).convert("RGB")
            except Exception as _bge:
                log(f"   ⚠️ stat card bg_path skip: {_bge}", show=True)
        self.bg = _bg_img if _bg_img is not None else _grunge_bg(W, H, pal, seed=len(self.value) * 19 + 3, grid=True)
        self.f_num = _fit_font("head", self.value or "0", W * 0.80, int(W * 0.24))
        self.f_lab = _fit_font("bold", self.label or "DATA", W * 0.84, int(W * 0.068))
        self.f_sub = _fit_font("serif", self.sub, W * 0.82, int(W * 0.045)) if self.sub else None
        self.f_st = _fit_font("impact", self.stamp or "ALERT", W * 0.58, int(W * 0.11)) if self.stamp else None

    def _count(self, p):
        def rep(mo):
            s = mo.group(1)
            v = float(s.replace(",", ""))
            dec = len(s.split(".")[1]) if "." in s else 0
            cur = v * p
            return f"{cur:,.{dec}f}" if "," in s else f"{cur:.{dec}f}"
        return NUM_RE.sub(rep, self.value)

    def frame(self, i, fps=30):
        t = i / fps
        W, H = self.W, self.H
        base = self.bg.copy().convert("RGBA")

        # Micro camera shake right after stamp slam (t in 0.65..0.88)
        sx, sy = 0, 0
        if self.stamp and 0.65 <= t <= 0.88:
            decay = 1.0 - (t - 0.65) / 0.23
            sx = int(14 * decay * math.sin(t * 95))
            sy = int(10 * decay * math.cos(t * 110))

        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        cy = int(H * 0.42)

        # Accent color by trend
        if self.trend == "down":
            acc = (64, 232, 130)
        elif self.trend == "up":
            acc = (255, 84, 74)
        else:
            acc = tuple(self.pal.get("accent", (255, 212, 0)))

        # Rolling counter
        p = _ease_out((t - 0.08) / 0.85)
        val = self._count(p) if p < 0.999 else self.value
        tw = d.textlength(val, font=self.f_num)
        tx, ty = W / 2 - tw / 2, cy - self.f_num.size * 0.55

        # Neon glow behind number
        gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(gl).text((tx, ty), val, font=self.f_num, fill=acc + (175,))
        gl = gl.filter(ImageFilter.GaussianBlur(max(8, self.f_num.size // 10)))
        layer.alpha_composite(gl)
        d.text((tx + 5, ty + 6), val, font=self.f_num, fill=(0, 0, 0, 150))
        d.text((tx, ty), val, font=self.f_num, fill=acc + (255,))

        # Animated trend chevrons next to number
        if self.trend in ("up", "down") and t > 0.35:
            cx_a = int(tx + tw + W * 0.045)
            bob = int(8 * math.sin(t * 7))
            for k in range(2):
                ay = int(cy - 18 + k * 28 + (bob if self.trend == "down" else -bob))
                pts = ([(cx_a - 18, ay - 8), (cx_a, ay + 10), (cx_a + 18, ay - 8)]
                       if self.trend == "down"
                       else [(cx_a - 18, ay + 10), (cx_a, ay - 8), (cx_a + 18, ay + 10)])
                d.line(pts, fill=acc + (235,), width=7, joint="curve")

        # Label pill below number
        la = _ease_out((t - 0.30) / 0.35)
        if la > 0.02 and self.label:
            lw = d.textlength(self.label, font=self.f_lab)
            ly = int(cy + self.f_num.size * 0.62 + (1.0 - la) * 26)
            d.rounded_rectangle(
                (W / 2 - lw / 2 - 26, ly - 10, W / 2 + lw / 2 + 26, ly + self.f_lab.size + 14),
                radius=14, fill=(255, 255, 255, int(24 * la)), outline=acc + (int(120 * la),), width=2,
            )
            d.text((W / 2 - lw / 2, ly), self.label, font=self.f_lab, fill=(255, 255, 255, int(255 * la)))
            if self.f_sub:
                sub_lines = _wrap_text(self.sub, self.f_sub, int(W * 0.84))[:2]
                for si, sl in enumerate(sub_lines):
                    sw = d.textlength(sl, font=self.f_sub)
                    d.text((W / 2 - sw / 2, ly + self.f_lab.size + 30 + si * int(self.f_sub.size * 1.32)), sl,
                           font=self.f_sub, fill=(215, 220, 230, int(230 * la)))

        # Slanted red STAMP SLAM (Dhruv Rathee SCAM / DANGER style)
        if self.stamp and self.f_st and t >= 0.55:
            sp = _ease_out((t - 0.55) / 0.14)
            st_sc = 1.65 - 0.65 * sp
            stw = int(self.f_st.getlength(self.stamp)) + 64
            sth = int(self.f_st.size * 1.45)
            st_im = Image.new("RGBA", (stw, sth), (0, 0, 0, 0))
            sd = ImageDraw.Draw(st_im)
            red = (225, 42, 42, int(245 * sp))
            sd.rounded_rectangle((4, 4, stw - 4, sth - 4), radius=12, fill=(180, 20, 20, int(65 * sp)), outline=red, width=8)
            sd.text((32, int(sth * 0.15)), self.stamp, font=self.f_st, fill=red)
            st_im = st_im.rotate(11, resample=Image.Resampling.BICUBIC, expand=True)
            sw2, sh2 = max(2, int(st_im.width * st_sc)), max(2, int(st_im.height * st_sc))
            st_im = st_im.resize((sw2, sh2), Image.Resampling.BILINEAR)
            layer.alpha_composite(st_im, (W // 2 - sw2 // 2, int(H * 0.22) - sh2 // 2))

        base.alpha_composite(layer, (sx, sy))
        return base.convert("RGB")


# ------------------------------------------------------------------ 4. Comparison Data Table Card
class DataTableCard:
    def __init__(self, title, rows, highlight_row, W, H, pal, dur):
        self.W, self.H, self.pal, self.dur = W, H, pal, max(0.8, dur)
        self.title = latin(title or "COMPARISON").upper()
        self.rows = [(latin(str(a)), latin(str(b))) for a, b in (rows or [])[:6]]
        self.hl_row = highlight_row
        self.bg = _grunge_bg(W, H, pal, seed=len(self.title) * 23, grid=True)
        self.f_t = _fit_font("bold", self.title, W * 0.82, int(W * 0.06))
        self.f_r = _fit_font("bold", "W" * 20, W * 0.78, int(W * 0.042))

    def frame(self, i, fps=30):
        t = i / fps
        W, H = self.W, self.H
        base = self.bg.copy().convert("RGBA")
        d = ImageDraw.Draw(base)

        tw = d.textlength(self.title, font=self.f_t)
        y_top = int(H * 0.25)
        d.text((W / 2 - tw / 2, y_top), self.title, font=self.f_t, fill=(255, 224, 64, 255))

        row_h = int(H * 0.068)
        margin_x = int(W * 0.08)
        y = y_top + self.f_t.size + 42
        for idx, (c1, c2) in enumerate(self.rows):
            rp = _ease_out((t - 0.12 * idx) / 0.32)
            if rp <= 0.01:
                continue
            dx = int((1.0 - rp) * 40)
            box = (margin_x + dx, y, W - margin_x + dx, y + row_h - 10)
            is_hl = (idx == self.hl_row)
            hl_p = _ease_out((t - 0.55) / 0.45) if is_hl else 0.0
            d.rounded_rectangle(box, radius=12, fill=(28, 34, 46, int(220 * rp)), outline=(255, 255, 255, 30), width=1)
            if is_hl and hl_p > 0.01:
                hx1 = box[0] + int((box[2] - box[0]) * hl_p)
                d.rounded_rectangle((box[0], box[1], max(box[0] + 8, hx1), box[3]), radius=12, fill=(255, 220, 48, 240))
            txt_col = (20, 22, 28, int(255 * rp)) if (is_hl and hl_p > 0.35) else (240, 242, 248, int(255 * rp))
            d.text((box[0] + 24, y + (row_h - 10 - self.f_r.size) // 2 - 2), c1, font=self.f_r, fill=txt_col)
            w2 = d.textlength(c2, font=self.f_r)
            d.text((box[2] - w2 - 24, y + (row_h - 10 - self.f_r.size) // 2 - 2), c2, font=self.f_r, fill=txt_col)
            y += row_h
        return base.convert("RGB")


# ------------------------------------------------------------------ Public Render Helpers
def _dc_font(name, size):
    from common import ASSETS
    for p in (
        ASSETS / "fonts" / name,
        Path("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"),
        ASSETS / "fonts" / "Mukta-ExtraBold.ttf",
        ASSETS / "fonts" / "Poppins-ExtraBold.ttf",
    ):
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                pass
    return ImageFont.load_default()



_DEV_RUN_RE = re.compile(r"([\u0900-\u097F]+(?:\s+[\u0900-\u097F]+)*)")


def _draw_mixed_text(draw, xy, text, f_hi, f_en, fill):
    """v4.14: Render mixed Devanagari + English/Digits seamlessly with ZERO □□□□□ missing-glyph boxes."""
    x, y = xy
    parts = _DEV_RUN_RE.split(str(text or ""))
    for part in parts:
        if not part:
            continue
        is_dev = bool(re.search(r"[\u0900-\u097F]", part))
        fnt = f_hi if is_dev else f_en
        # Slight vertical baseline alignment for English font next to Devanagari
        dy = 0 if is_dev else max(0, int((getattr(f_hi, "size", 32) - getattr(f_en, "size", 32)) * 0.25))
        draw.text((x, y + dy), part, fill=fill, font=fnt)
        try:
            x += int(draw.textlength(part, font=fnt))
        except Exception:
            x += int(fnt.getlength(part))
    return x


def _wrap_mixed(text, f_hi, f_en, max_w):
    """Word-wrap mixed Devanagari + English text accurately."""
    words = str(text or "").split()
    lines, cur = [], ""
    def _wlen(s):
        tot = 0
        for part in _DEV_RUN_RE.split(s):
            if not part: continue
            fnt = f_hi if re.search(r"[\u0900-\u097F]", part) else f_en
            tot += fnt.getlength(part)
        return tot
    for w in words:
        cand = (cur + " " + w).strip() if cur else w
        if _wlen(cand) <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _dc_persp(src_pts, dst_pts):
    m = []
    for s, d in zip(src_pts, dst_pts):
        m.append([d[0], d[1], 1, 0, 0, 0, -s[0] * d[0], -s[0] * d[1]])
        m.append([0, 0, 0, d[0], d[1], 1, -s[1] * d[0], -s[1] * d[1]])
    return np.linalg.solve(np.array(m, dtype=np.float64), np.array([c for pt in src_pts for c in pt], dtype=np.float64)).tolist()



def _apply_torn_paper_edges(rgba_img, seed=0):
    """v6.0 Nitish Rajput style: organic jagged torn-paper top & bottom edges with subtle warm inner fiber shadow."""
    w, h = rgba_img.size
    rng = np.random.default_rng(int(seed) % 100000 + 601)
    xs = np.linspace(0, w - 1, 72)
    top_y = 14.0 + np.cumsum(rng.normal(0.0, 4.2, len(xs)))
    top_y = np.clip(top_y - top_y.min() + 10.0, 6.0, 34.0)
    bot_y = (h - 14.0) + np.cumsum(rng.normal(0.0, 4.2, len(xs)))
    bot_y = np.clip(bot_y - (bot_y.max() - (h - 10.0)), h - 34.0, h - 6.0)
    poly = [(float(x), float(y)) for x, y in zip(xs, top_y)]
    poly += [(float(x), float(y)) for x, y in zip(xs[::-1], bot_y[::-1])]
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(poly, fill=255)
    out = rgba_img.convert("RGBA")
    out.putalpha(mask)
    return out


def _draw_hand_red_circle(draw, box, prog, color=(212, 26, 26, 240), width=7):
    """v6.0 Nitish Rajput style: animated hand-drawn red marker oval sweeping smoothly around key proof line."""
    prog = max(0.0, min(1.0, float(prog)))
    if prog <= 0.02:
        return
    x0, y0, x1, y1 = box
    # v8.3.2: aapki pasand – GOLA NAHI, asli marker underline (haath se, halka tirchha, do baar ki syahi)
    if True:
        r = color[:3]
        L = x0 + (x1 - x0) * prog
        yb = y1 - max(6, width)
        for k, (dy, a_, w_) in enumerate(((0, color[3] if len(color) > 3 else 235, width), (width * 0.55, 150, max(2, width // 2)))):
            pts = []
            n = max(6, int(50 * prog))
            for q in range(n + 1):
                xx = x0 + (L - x0) * q / max(1, n)
                yy = yb + dy - (xx - x0) / max(1.0, (x1 - x0)) * width * 0.9 + math.sin(q * 0.9 + k) * width * 0.18
                pts.append((xx, yy))
            if len(pts) >= 2:
                draw.line(pts, fill=(*r, int(a_)), width=int(w_), joint="curve")
        return
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    rx, ry = max(24.0, (x1 - x0) * 0.52), max(18.0, (y1 - y0) * 0.58)
    n_pts = max(8, int(68 * prog))
    pts = []
    for k in range(n_pts):
        u = k / 67.0
        ang = -math.pi * 0.55 + u * (2.0 * math.pi * 1.08)
        wobble = 1.0 + 0.032 * math.sin(ang * 3.0 + 0.7) + 0.018 * math.cos(ang * 5.0)
        pts.append((cx + rx * wobble * math.cos(ang), cy + ry * wobble * math.sin(ang)))
    if len(pts) >= 2:
        draw.line(pts, fill=color, width=width, joint="curve")


class RealisticNewsProofCard:
    """v3.93 3 Realistic Documentary News Proof Styles (auto-rotated by category/headline):
      - broadsheet : Aged newsprint + halftone photo + warm amber multiply highlighter + macro DOF + dust motes
      - portal     : Modern Dark Digital News Portal (BBC/Reuters dark glass browser article)
      - broadcast  : 3D Paper-Cutout Headline Clipping + Breaking Broadcast Lower-Third Glass Bar
    """
    def __init__(self, source, headline, highlight_phrase, W, H, pal, dur, date_str="", variant="broadsheet", brief=""):
        self.W, self.H, self.pal, self.dur = W, H, pal, max(1.0, dur)
        self.brief = (brief or "").strip()[:260]           # v8.3.2: portal me neeche ka khaali hissa
        self.source = (source or "VERIFIED ARCHIVE").strip()[:36].upper()
        self.headline = (headline or "Verified Documentary Record").strip()[:120]
        self.highlight = (highlight_phrase or self.headline).strip()[:160]
        self.date_str = (date_str or "DOCUMENTARY RECORD").strip()[:32].upper()
        self.variant = variant
        self.rng = np.random.default_rng(abs(hash(self.headline + variant)) % 10000)

        self.f_serif = _dc_font("DMSerifDisplay-Regular.ttf", max(28, int(W * 0.058)))
        self.f_sans = _dc_font("Poppins-ExtraBold.ttf", max(24, int(W * 0.044)))
        self.f_sm = _dc_font("Poppins-SemiBold.ttf", max(14, int(W * 0.024)))
        self.f_hi = _dc_font("NotoSansDevanagari-Bold.ttf", max(24, int(W * 0.040)))
        self.f_hi_lg = _dc_font("NotoSansDevanagari-Bold.ttf", max(30, int(W * 0.052)))
        self.motes = [(self.rng.uniform(0, W), self.rng.uniform(0, H), self.rng.uniform(1.5, 3.8),
                       self.rng.uniform(-10, 10), self.rng.uniform(-16, -4)) for _ in range(24)]

        if variant in ("broadsheet", "broadcast"):
            self._prep_broadsheet()

    def _prep_broadsheet(self):
        PW, PH = 960, 1280
        self.PW, self.PH = PW, PH
        yy, _ = np.mgrid[0:PH, 0:PW].astype(np.float32)
        p = np.zeros((PH, PW, 3), dtype=np.float32)
        p[..., 0] = 238 - 10 * (yy / PH)
        p[..., 1] = 231 - 12 * (yy / PH)
        p[..., 2] = 214 - 15 * (yy / PH)
        p = np.clip(p + self.rng.normal(0, 4.2, (PH, PW, 1)), 0, 255).astype(np.uint8)
        page = Image.fromarray(p, "RGB")
        d = ImageDraw.Draw(page, "RGBA")
        f_m = _dc_font("DMSerifDisplay-Regular.ttf", 48)
        f_s = _dc_font("Poppins-SemiBold.ttf", 17)
        f_sub = _dc_font("DMSerifDisplay-Regular.ttf", 22)
        f_body = _dc_font("Poppins-SemiBold.ttf", 14)

        # Classic Double-Rule Newspaper Masthead
        d.line([(55, 58), (PW - 55, 58)], fill=(25, 22, 20, 235), width=4)
        d.line([(55, 65), (PW - 55, 65)], fill=(25, 22, 20, 210), width=1)
        d.text((PW // 2, 108), self.source[:28], fill=(20, 18, 16, 245), font=f_m, anchor="mm")
        d.text((62, 148), self.date_str, fill=(65, 60, 54, 215), font=f_s)
        d.text((PW - 62, 148), "VOL. XLIV  •  NATIONAL & WORLD EDITION  •  P. 01", fill=(65, 60, 54, 215), font=f_s, anchor="ra")
        d.line([(55, 178), (PW - 55, 178)], fill=(25, 22, 20, 225), width=2)

        # TOP 2-COLUMN DISTINCT SURROUNDING NEWS STORIES (NO repeated placeholder lines!)
        d.line([(PW // 2, 194), (PW // 2, 386)], fill=(140, 132, 120, 185), width=1)
        d.text((62, 196), "GLOBAL MARKETS REACT TO POLICY SHIFT", fill=(48, 44, 40, 205), font=f_sub)
        top_left = _wrap_text(
            "NEW DELHI — Trade analysts and regional desks monitored diplomatic cables throughout the "
            "morning session as parliamentary committees reviewed freshly released briefs and archival filings.",
            f_body, 400,
        )[:5]
        for idx, tl in enumerate(top_left):
            d.text((62, 230 + idx * 26), tl, fill=(75, 70, 64, 175), font=f_body)

        d.text((PW // 2 + 24, 196), "REGIONAL SUMMIT AGENDA FINALIZED", fill=(48, 44, 40, 205), font=f_sub)
        top_right = _wrap_text(
            "GENEVA — Senior envoys confirmed bilateral talks will focus on border stability, energy "
            "corridors, and joint verification mechanisms scheduled for review later this quarter.",
            f_body, 400,
        )[:5]
        for idx, tr in enumerate(top_right):
            d.text((PW // 2 + 24, 230 + idx * 26), tr, fill=(75, 70, 64, 175), font=f_body)

        d.line([(55, 396), (PW - 55, 396)], fill=(30, 28, 25, 210), width=2)
        d.text((62, 420), f"SPECIAL INVESTIGATION  •  {self.source[:22]}", fill=(165, 28, 24, 240), font=f_s)

        # BOTTOM 2-COLUMN DISTINCT NEWSPRINT ARTICLES (zero repeated lines!)
        d.line([(55, 785), (PW - 55, 785)], fill=(30, 28, 25, 200), width=2)
        d.line([(PW // 2, 800), (PW // 2, 1210)], fill=(140, 132, 120, 185), width=1)
        d.text((62, 804), "PUBLIC ARCHIVES & OFFICIAL TIMELINE", fill=(48, 44, 40, 205), font=f_sub)
        bot_left = _wrap_text(
            "Declassified memos and contemporary press dispatches offer a detailed chronology of events "
            "leading up to the decisive announcement. Independent historians cross-checked parliamentary "
            "transcripts alongside broadcast recordings preserved in national libraries.",
            f_body, 400,
        )[:11]
        for idx, bl in enumerate(bot_left):
            d.text((62, 840 + idx * 28), bl, fill=(75, 70, 64, 175), font=f_body)

        d.text((PW // 2 + 24, 804), "EXPERTS WEIGH LONG-TERM IMPACT", fill=(48, 44, 40, 205), font=f_sub)
        bot_right = _wrap_text(
            "Observers note that decisions made during moments of intense pressure frequently reshape "
            "alliances for decades. Editorial boards across major capitals published follow-up analyses "
            "examining how institutional accountability and public scrutiny evolved in the aftermath.",
            f_body, 400,
        )[:11]
        for idx, br in enumerate(bot_right):
            d.text((PW // 2 + 24, 840 + idx * 28), br, fill=(75, 70, 64, 175), font=f_body)

        self.page_base = page
        self.f_pg_hi = _dc_font("NotoSansDevanagari-Bold.ttf", 40)
        self.f_pg_en = _dc_font("Poppins-ExtraBold.ttf", 38)
        self.f_art_hi = _dc_font("NotoSansDevanagari-Bold.ttf", 30)
        self.f_art_en = _dc_font("Poppins-SemiBold.ttf", 28)
        # v4.34: Support BOTH Bold Headline AND real 2-3 line highlighted article paragraph (zero blank space!)
        self.hl_lines = _wrap_mixed(self.headline, self.f_pg_hi, self.f_pg_en, PW - 140)[:2]
        _art_src = self.highlight if (self.highlight and self.highlight.lower() != self.headline.lower() and len(self.highlight) >= 18) else ""
        self.art_lines = _wrap_mixed(_art_src, self.f_art_hi, self.f_art_en, PW - 140)[:3] if _art_src else []

    def frame(self, i, fps):
        W, H = self.W, self.H
        t = min(1.0, max(0.0, i / max(1.0, self.dur * fps - 1.0)))
        ent = _ease_out(min(1.0, t / 0.24))
        hl = _ease_out(max(0.0, min(1.0, (t - 0.22) / 0.42)))

        if self.variant == "broadsheet":
            pg = self.page_base.copy()
            # v4.34: Draw Bold Headline + Real Article Paragraph below it (yellow highlighter sweeps the key fact!)
            if self.art_lines:
                if hl > 0.01:
                    arr = np.asarray(pg, dtype=np.float32)
                    art_y0 = 472 + len(self.hl_lines) * 66 + 18
                    for li, ln in enumerate(self.art_lines):
                        y0 = art_y0 + li * 56
                        xe = int(62 + (self.PW - 124) * min(1.0, max(0.0, hl * len(self.art_lines) - li)))
                        if xe > 68:
                            arr[y0:y0 + 48, 62:xe, 0] *= 0.99
                            arr[y0:y0 + 48, 62:xe, 1] *= 0.85
                            arr[y0:y0 + 48, 62:xe, 2] *= 0.34
                    pg = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
                dp = ImageDraw.Draw(pg, "RGBA")
                for li, ln in enumerate(self.hl_lines):
                    _draw_mixed_text(dp, (74, 466 + li * 66), ln, self.f_pg_hi, self.f_pg_en, fill=(14, 12, 10, 255))
                art_y0 = 472 + len(self.hl_lines) * 66 + 24
                for li, ln in enumerate(self.art_lines):
                    _draw_mixed_text(dp, (74, art_y0 + li * 56), ln, self.f_art_hi, self.f_art_en, fill=(22, 20, 18, 250))
            else:
                if hl > 0.01:
                    arr = np.asarray(pg, dtype=np.float32)
                    for li, ln in enumerate(self.hl_lines):
                        y0 = 490 + li * 82
                        xe = int(62 + (self.PW - 124) * min(1.0, max(0.0, hl * len(self.hl_lines) - li)))
                        if xe > 68:
                            arr[y0:y0 + 68, 62:xe, 0] *= 0.99
                            arr[y0:y0 + 68, 62:xe, 1] *= 0.84
                            arr[y0:y0 + 68, 62:xe, 2] *= 0.36
                    pg = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
                dp = ImageDraw.Draw(pg, "RGBA")
                for li, ln in enumerate(self.hl_lines):
                    _draw_mixed_text(dp, (74, 500 + li * 82), ln, self.f_pg_hi, self.f_pg_en, fill=(18, 16, 14, 252))

            # v4.32: Crisp fixed-frame broadsheet (no over-zoom or heavy edge slide!)
            tilt = -0.015 + 0.03 * (3 * t * t - 2 * t * t * t)
            z = 0.88 + 0.05 * ent + 0.02 * t
            pws = W * 0.92 * z; phs = pws * (self.PH / self.PW)
            cx, cy = W * 0.50, H * 0.50 + (1 - ent) * 42 - t * 6
            dst = [
                (cx - pws * (0.5 - tilt * 0.6), cy - phs * 0.5 - tilt * 38),
                (cx + pws * (0.5 - tilt * 0.6), cy - phs * 0.5 + tilt * 38),
                (cx + pws * (0.5 + tilt * 0.6), cy + phs * 0.5 - tilt * 26),
                (cx - pws * (0.5 + tilt * 0.6), cy + phs * 0.5 + tilt * 26),
            ]
            # v6.0 Nitish Rajput signature: animated hand-drawn red circle around highlighted proof line + torn paper edges
            red_p = _ease_out(max(0.0, min(1.0, (t - 0.46) / 0.36)))
            if red_p > 0.02:
                dp_r = ImageDraw.Draw(pg, "RGBA")
                if self.art_lines:
                    ry0 = 472 + len(self.hl_lines) * 66 + 10
                    ry1 = ry0 + len(self.art_lines) * 56 + 12
                else:
                    ry0 = 482
                    ry1 = ry0 + max(1, len(self.hl_lines)) * 82 + 12
                _draw_hand_red_circle(dp_r, (58, ry0, self.PW - 58, ry1), red_p, color=(214, 28, 28, 238), width=8)
            pg_torn = _apply_torn_paper_edges(pg, seed=len(self.headline) * 37)
            warped = pg_torn.transform((W, H), Image.PERSPECTIVE, _dc_persp([(0, 0), (self.PW, 0), (self.PW, self.PH), (0, self.PH)], dst), Image.BICUBIC)
            comp = Image.alpha_composite(Image.new("RGBA", (W, H), (12, 14, 20, 255)), warped)
            # Clean Nitish Rajput SOURCE citation pill (bottom-right, strictly above subtitle safe zone)
            d_src = ImageDraw.Draw(comp, "RGBA")
            _src_txt = f"SOURCE: {self.source[:26]}"
            _sw = int(self.f_sm.getlength(_src_txt)) + 32
            _sy = int(H * (0.76 if H > W else 0.87))
            _sx = W - _sw - int(W * 0.05)
            d_src.rounded_rectangle((_sx, _sy, _sx + _sw, _sy + self.f_sm.size + 18), radius=8, fill=(10, 14, 22, 225), outline=(250, 204, 21, 210), width=2)
            d_src.text((_sx + 16, _sy + 8), _src_txt, font=self.f_sm, fill=(245, 245, 248, 245))
            # Macro Depth-of-Field blur at top & bottom edges
            blurred = comp.filter(ImageFilter.GaussianBlur(5.0))
            dof_y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
            sharp = np.repeat(np.clip(1.0 - np.maximum(0.0, np.abs(dof_y - 0.50) - 0.16) / 0.24, 0.0, 1.0), W, axis=1)
            out_arr = np.asarray(comp.convert("RGB"), dtype=np.float32) * sharp[..., None] + np.asarray(blurred.convert("RGB"), dtype=np.float32) * (1.0 - sharp[..., None])
            frame = Image.fromarray(np.clip(out_arr, 0, 255).astype(np.uint8), "RGB")
            df = ImageDraw.Draw(frame, "RGBA")
            for mx, my, mr, vx, vy in self.motes:
                px = (mx + vx * t * self.dur) % W; py = (my + vy * t * self.dur) % H
                df.ellipse([px - mr, py - mr, px + mr, py + mr], fill=(255, 225, 175, 42))
            return frame

        if self.variant == "portal":
            # Style 2 (v4.30): Modern Dark Digital News Portal with 2-3 surrounding stories + highlighted lead story
            frame = Image.new("RGBA", (W, H), (10, 14, 22, 255))
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            cw = int(W * 0.90); ch = int(H * 0.68 if H > W else H * 0.78)
            cx0 = (W - cw) // 2; cy0 = int((H - ch) * 0.44 + (1 - ent) * 70 - t * 12)
            d.rounded_rectangle([cx0, cy0, cx0 + cw, cy0 + ch], radius=22,
                                fill=(16, 22, 34, 248), outline=(85, 110, 145, 125), width=2)
            d.rounded_rectangle([cx0, cy0, cx0 + cw, cy0 + 58], radius=22, fill=(24, 32, 48, 255))
            for ki, kc in enumerate(((235, 75, 68), (240, 185, 65), (75, 200, 115))):
                d.ellipse([cx0 + 22 + ki * 22, cy0 + 21, cx0 + 36 + ki * 22, cy0 + 35], fill=(*kc, 255))
            _src_clean = self.source.rsplit(" ", 1)[0] if len(self.source) > 22 else self.source
            d.text((cx0 + 102, cy0 + 18), f"DAILY BRIEF  •  NATIONAL & POLICY DESK", fill=(160, 178, 200, 215), font=self.f_sm)

            # Top muted surrounding ticker story (gives authentic multi-story news portal look)
            ty_top = cy0 + 74
            d.rounded_rectangle([cx0 + 24, ty_top, cx0 + cw - 24, ty_top + 66], radius=10, fill=(255, 255, 255, 10))
            d.text((cx0 + 40, ty_top + 12), "ALSO TODAY  •  MARKETS & INFRASTRUCTURE", fill=(130, 148, 172, 180), font=self.f_sm)
            d.text((cx0 + 40, ty_top + 38), "Regional transit networks update quarterly schedules across major hubs.", fill=(165, 178, 198, 150), font=self.f_sm)

            # Highlighted Main Lead Story Box
            my0 = ty_top + 84
            d.rectangle([cx0 + 28, my0, cx0 + 236, my0 + 36], fill=(205, 36, 36, 255))
            d.text((cx0 + 132, my0 + 18), "KEY REPORT", fill=(255, 255, 255, 255), font=self.f_sm, anchor="mm")
            d.text((cx0 + 252, my0 + 8), _src_clean, fill=(245, 204, 95, 235), font=self.f_sm)
            lines = _wrap_mixed(self.headline, self.f_hi, self.f_sans, cw - 72)[:4]
            ly_end = my0 + 56
            for li, ln in enumerate(lines):
                ly = my0 + 54 + li * int(self.f_hi.size * 1.44)
                ly_end = ly + int(self.f_hi.size * 1.44)
                if hl > 0.01:
                    hw = int((cw - 64) * min(1.0, max(0.0, hl * len(lines) - li)))
                    if hw > 8:
                        d.rounded_rectangle([cx0 + 26, ly - 6, cx0 + 26 + hw, ly + int(self.f_hi.size * 1.18)], radius=8, fill=(250, 204, 21, 72))
                        d.rectangle([cx0 + 26, ly + int(self.f_hi.size * 1.14), cx0 + 26 + hw, ly + int(self.f_hi.size * 1.20)], fill=(250, 204, 21, 240))
                _draw_mixed_text(d, (cx0 + 34, ly), ln, self.f_hi, self.f_sans, fill=(250, 246, 234, 255))

            # v8.3.2: headline ke neeche khaali jagah nahi – chhota saar + 2-3 aur khabrein
            yb_ = ly_end + 18
            _brief = self.brief or self.highlight
            if _brief and _brief != self.headline:
                for wl in _wrap_mixed(_brief, self.f_hi, self.f_sm, cw - 80)[:3]:
                    _draw_mixed_text(d, (cx0 + 36, yb_), wl, self.f_hi, self.f_sm, fill=(190, 202, 220, 215))
                    yb_ += int(self.f_hi.size * 1.35)
                yb_ += 10
            _pool = ["Experts say more details will be released in the coming days.",
                     "Officials confirmed the timeline in a written statement.",
                     "Archive records and earlier reports support the same sequence of events.",
                     "Analysts compare the numbers with figures from previous years.",
                     "Follow-up coverage tracks what changes on the ground next."]
            _rng = np.random.default_rng(len(self.headline) * 13)
            _more = list(_rng.choice(_pool, size=3, replace=False))
            d.line([(cx0 + 28, yb_), (cx0 + cw - 28, yb_)], fill=(95, 115, 145, 90), width=1)
            yb_ += 14
            d.text((cx0 + 36, yb_), "RELATED", fill=(140, 175, 215, 200), font=self.f_sm)
            yb_ += int(self.f_sm.size * 1.7)
            for mtxt in _more:
                if yb_ + 40 > cy0 + ch - 220:
                    break
                d.ellipse([cx0 + 38, yb_ + 9, cx0 + 46, yb_ + 17], fill=(250, 204, 21, 200))
                for wi, wl in enumerate(_wrap_text(mtxt, self.f_sm, cw - 110)[:2]):
                    d.text((cx0 + 58, yb_ + wi * 26), wl, fill=(170, 184, 204, 185), font=self.f_sm)
                yb_ += 26 * min(2, len(_wrap_text(mtxt, self.f_sm, cw - 110))) + 14
            ly_end = max(ly_end, yb_)
            # Bottom 2 surrounding news cards (never an empty box!)
            by_grid = max(ly_end + 24, cy0 + ch - 210)
            if by_grid + 110 < cy0 + ch - 20:
                col_w = (cw - 64) // 2
                cards_bg = [
                    ("PUBLIC POLICY", "Parliamentary review panels issue new guidelines on consumer rights."),
                    ("SPECIAL DESK", "Data analysts compare annual trends across key national sectors."),
                ]
                for ci, (ctag, ctxt) in enumerate(cards_bg):
                    bx = cx0 + 24 + ci * (col_w + 16)
                    d.rounded_rectangle([bx, by_grid, bx + col_w, by_grid + 126], radius=12,
                                        fill=(255, 255, 255, 11), outline=(95, 115, 145, 70), width=1)
                    d.text((bx + 16, by_grid + 14), ctag, fill=(140, 175, 215, 195), font=self.f_sm)
                    for wi, wl in enumerate(_wrap_text(ctxt, self.f_sm, col_w - 32)[:3]):
                        d.text((bx + 16, by_grid + 44 + wi * 26), wl, fill=(175, 188, 206, 165), font=self.f_sm)

            d.rounded_rectangle([cx0 + 24, cy0 + ch - 62, cx0 + cw - 24, cy0 + ch - 16], radius=10, fill=(255, 255, 255, 14))
            d.text((cx0 + 42, cy0 + ch - 48), f"{self.date_str}  •  VERIFIED ARCHIVE", fill=(140, 195, 255, 230), font=self.f_sm)
            return Image.alpha_composite(frame, ov).convert("RGB")

        # Style 3 (v4.30): Full Multi-Column Broadsheet Front-Page (never a bare single-headline box!)
        pg = self.page_base.copy()
        if hl > 0.01:
            arr = np.asarray(pg, dtype=np.float32)
            for li, ln in enumerate(self.hl_lines):
                y0 = 490 + li * 82
                xe = int(62 + (self.PW - 124) * min(1.0, max(0.0, hl * len(self.hl_lines) - li)))
                if xe > 68:
                    arr[y0:y0 + 68, 62:xe, 0] *= 0.99
                    arr[y0:y0 + 68, 62:xe, 1] *= 0.85
                    arr[y0:y0 + 68, 62:xe, 2] *= 0.34
            pg = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        dp = ImageDraw.Draw(pg, "RGBA")
        for li, ln in enumerate(self.hl_lines):
            _draw_mixed_text(dp, (74, 500 + li * 82), ln, self.f_pg_hi, self.f_pg_en, fill=(18, 16, 14, 252))
        red_p = _ease_out(max(0.0, min(1.0, (t - 0.46) / 0.36)))
        if red_p > 0.02:
            dp_r2 = ImageDraw.Draw(pg, "RGBA")
            _ry1 = 490 + max(1, len(self.hl_lines)) * 82 + 10
            _draw_hand_red_circle(dp_r2, (58, 482, self.PW - 58, _ry1), red_p, color=(214, 28, 28, 238), width=8)
        pg_torn2 = _apply_torn_paper_edges(pg, seed=len(self.headline) * 53 + 7)
        z = 0.88 + 0.05 * ent + 0.02 * t
        pws = int(W * 0.92 * z); phs = int(pws * (self.PH / self.PW))
        scaled = pg_torn2.resize((max(10, pws), max(10, phs)), Image.LANCZOS)
        frame = Image.new("RGBA", (W, H), (12, 14, 20, 255))
        px0 = (W - pws) // 2
        py0 = int((H - phs) // 2 + (1 - ent) * 36 - t * 6)
        frame.alpha_composite(scaled, (px0, py0))
        d_src2 = ImageDraw.Draw(frame, "RGBA")
        _src_txt2 = f"SOURCE: {self.source[:26]}"
        _sw2 = int(self.f_sm.getlength(_src_txt2)) + 32
        _sy2 = int(H * (0.76 if H > W else 0.87))
        _sx2 = W - _sw2 - int(W * 0.05)
        d_src2.rounded_rectangle((_sx2, _sy2, _sx2 + _sw2, _sy2 + self.f_sm.size + 18), radius=8, fill=(10, 14, 22, 225), outline=(250, 204, 21, 210), width=2)
        d_src2.text((_sx2 + 16, _sy2 + 8), _src_txt2, font=self.f_sm, fill=(245, 245, 248, 245))
        return frame.convert("RGB")


class ComparisonVSCard:
    """v3.93 3 Cinematic Comparison & Scale Styles: split_vs | towers."""
    def __init__(self, left_title, left_val, right_title, right_val, W, H, dur, sub="", variant="split_vs"):
        self.W, self.H, self.dur = W, H, max(1.2, dur)
        self.lt, self.lv = str(left_title or "A")[:28], str(left_val or "1x")[:18]
        self.rt, self.rv = str(right_title or "B")[:28], str(right_val or "2x")[:18]
        self.sub = str(sub or "")[:55]
        self.variant = variant
        self.f_big = _dc_font("Anton-Regular.ttf", max(42, int(W * 0.085)))
        self.f_med = _dc_font("Poppins-ExtraBold.ttf", max(20, int(W * 0.038)))
        self.f_sm = _dc_font("Poppins-SemiBold.ttf", max(16, int(W * 0.026)))
        self.f_hi = _dc_font("NotoSansDevanagari-Bold.ttf", max(22, int(W * 0.036)))

    def frame(self, i, fps):
        W, H = self.W, self.H
        t = min(1.0, max(0.0, i / max(1.0, self.dur * fps - 1.0)))
        c1 = _ease_out(min(1.0, t / 0.26))
        c2 = _ease_out(max(0.0, min(1.0, (t - 0.16) / 0.28)))
        bp = _ease_out(max(0.0, min(1.0, (t - 0.26) / 0.42)))
        frame = Image.new("RGBA", (W, H), (10, 14, 22, 255))
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        if self.variant == "towers":
            base_y = int(H * 0.74)
            d.line([(int(W * 0.08), base_y), (int(W * 0.92), base_y)], fill=(255, 255, 255, 80), width=3)
            h1 = int(H * 0.22 * bp); h2 = int(H * 0.44 * bp)
            if h1 > 10:
                d.rounded_rectangle([int(W * 0.16), base_y - h1, int(W * 0.42), base_y], radius=14, fill=(65, 155, 235, 240))
                d.text((int(W * 0.29), base_y - h1 - 46), self.lv, fill=(155, 215, 255, 255), font=self.f_big, anchor="mm")
            if h2 > 10:
                d.rounded_rectangle([int(W * 0.58), base_y - h2, int(W * 0.84), base_y], radius=14, fill=(235, 155, 45, 245))
                d.text((int(W * 0.71), base_y - h2 - 46), self.rv, fill=(255, 215, 110, 255), font=self.f_big, anchor="mm")
            d.text((int(W * 0.29), base_y + 42), self.lt[:16], fill=(195, 210, 228, 240), font=self.f_med, anchor="mm")
            d.text((int(W * 0.71), base_y + 42), self.rt[:16], fill=(255, 225, 150, 245), font=self.f_med, anchor="mm")
            if self.sub:
                d.text((W // 2, int(H * 0.85)), self.sub, fill=(245, 248, 252, 235), font=self.f_hi, anchor="mm")
            return Image.alpha_composite(frame, ov).convert("RGB")

        # Default: Split-Screen Glass Clash (VS)
        pad = int(W * 0.065)
        y1 = int(H * 0.18 + (1 - c1) * 55); ch = int(H * 0.25)
        d.rounded_rectangle([pad, y1, W - pad, y1 + ch], radius=22,
                            fill=(18, 28, 44, int(235 * c1)), outline=(95, 175, 255, int(160 * c1)), width=2)
        d.text((pad + 34, y1 + 30), self.lt, fill=(125, 195, 255, 240), font=self.f_sm)
        d.text((pad + 34, y1 + 70), self.lv, fill=(250, 252, 255, 255), font=self.f_big)
        bw1 = int((W - pad * 2 - 68) * 0.42 * bp)
        d.rounded_rectangle([pad + 34, y1 + ch - 64, W - pad - 34, y1 + ch - 34], radius=12, fill=(255, 255, 255, 22))
        if bw1 > 10:
            d.rounded_rectangle([pad + 34, y1 + ch - 64, pad + 34 + bw1, y1 + ch - 34], radius=12, fill=(70, 170, 255, 245))

        vs_y = int(H * 0.48)
        d.ellipse([W // 2 - 42, vs_y - 42, W // 2 + 42, vs_y + 42], fill=(16, 20, 30, 250), outline=(235, 185, 95, 240), width=3)
        d.text((W // 2, vs_y + 2), "VS", fill=(248, 210, 125, 255), font=self.f_med, anchor="mm")

        y2 = int(H * 0.54 + (1 - c2) * 55)
        d.rounded_rectangle([pad, y2, W - pad, y2 + ch], radius=22,
                            fill=(36, 20, 24, int(235 * c2)), outline=(245, 115, 90, int(160 * c2)), width=2)
        d.text((pad + 34, y2 + 30), self.rt, fill=(250, 155, 130, 240), font=self.f_sm)
        d.text((pad + 34, y2 + 70), self.rv, fill=(255, 245, 240, 255), font=self.f_big)
        bw2 = int((W - pad * 2 - 68) * 0.86 * bp)
        d.rounded_rectangle([pad + 34, y2 + ch - 64, W - pad - 34, y2 + ch - 34], radius=12, fill=(255, 255, 255, 22))
        if bw2 > 10:
            d.rounded_rectangle([pad + 34, y2 + ch - 64, pad + 34 + bw2, y2 + ch - 34], radius=12, fill=(235, 88, 65, 245))
        return Image.alpha_composite(frame, ov).convert("RGB")


def render_news_highlight(source, headline, highlight_phrase, dur, out, W, H, style, pal, date_str="", fps=30):
    """v3.93: Auto-rotates across 3 Realistic News Proof Styles (Broadsheet Macro DOF | Dark News Portal | 3D Cutout Broadcast)."""
    import fx
    cat = str((style or {}).get("category") or "").strip().lower()
    seed = abs(hash((headline or "") + (source or "") + cat)) % 3
    # v8.3.2: aapki pasand – sirf Broadsheet (asli akhbaar) aur Portal (dark news site)
    variant = ("portal", "broadsheet")[seed % 2] if cat in ("news", "business", "technology") else ("broadsheet", "portal")[seed % 2]
    c = RealisticNewsProofCard(source, headline, highlight_phrase, W, H, pal, dur, date_str, variant=variant)
    n = max(2, int(round(dur * fps)))
    return fx._pipe_frames(lambda i: c.frame(i, fps), n, W, H, out, style, fps)


def render_vs_card(left_title, left_val, right_title, right_val, dur, out, W, H, style, pal, sub="", variant="split_vs", fps=30):
    """v3.93: Cinematic VS Comparison / Stat Towers card."""
    import fx
    c = ComparisonVSCard(left_title, left_val, right_title, right_val, W, H, dur, sub=sub, variant=variant)
    n = max(2, int(round(dur * fps)))
    return fx._pipe_frames(lambda i: c.frame(i, fps), n, W, H, out, style, fps)


def render_polaroid_archival(img_path, caption, dur, out, W, H, style, pal, angle=-2.6, fps=30):
    import fx
    c = PolaroidArchivalCard(img_path, caption, W, H, pal, dur, angle)
    n = max(2, int(round(dur * fps)))
    return fx._pipe_frames(lambda i: c.frame(i, fps), n, W, H, out, style, fps)


def render_stat_pro(value, label, dur, out, W, H, style, pal, sub="", stamp="", trend="", fps=30, bg_path=None):
    import fx
    _use_bg = str((style or {}).get("stat_photo_bg", "haan")).strip().lower() not in ("nahi", "no", "off", "0", "false")
    c = StatCounterProCard(value, label, W, H, pal, dur, sub, stamp, trend, bg_path=(bg_path if _use_bg else None))
    n = max(2, int(round(dur * fps)))
    return fx._pipe_frames(lambda i: c.frame(i, fps), n, W, H, out, style, fps)


def render_data_table(title, rows, highlight_row, dur, out, W, H, style, pal, fps=30):
    import fx
    c = DataTableCard(title, rows, highlight_row, W, H, pal, dur)
    n = max(2, int(round(dur * fps)))
    return fx._pipe_frames(lambda i: c.frame(i, fps), n, W, H, out, style, fps)


# ------------------------------------------------------------------ 5. 2.5D Cutout Parallax Card (Ref Video 1 & 2)
class CutoutParallaxCard:
    """3-layer 2.5D depth parallax: dark grunge/grid bg -> glowing radar ring & big text -> subject cutout/spotlight."""
    def __init__(self, img_path, bg_word, W, H, pal, dur):
        self.W, self.H, self.pal, self.dur = W, H, pal, max(0.8, dur)
        self.bg_word = latin(bg_word or "").upper()[:14]
        self.bg = _grunge_bg(W, H, pal, seed=len(str(img_path)) * 17, grid=True)
        self.f_bg = _fit_font("head", self.bg_word or "FACT", W * 0.90, int(W * 0.24))

        raw = Image.open(img_path).convert("RGBA")
        # Try rembg automatic background cutout if installed; otherwise crisp elliptical vignette portrait/subject mask
        cut = None
        try:
            from rembg import remove
            cut = remove(raw)
        except Exception:
            cut = None

        if cut is None:
            # Clean rounded-spotlight subject card so it looks sharp even without rembg
            sw = int(W * 0.84)
            ar = raw.height / max(1, raw.width)
            sh = int(min(H * 0.56, max(W * 0.72, sw * ar)))
            sc = max(sw / raw.width, sh / raw.height)
            rw, rh = max(sw, int(raw.width * sc)), max(sh, int(raw.height * sc))
            resized = raw.resize((rw, rh), Image.Resampling.LANCZOS)
            l0, t0 = (rw - sw) // 2, (rh - sh) // 2
            resized = resized.crop((l0, t0, l0 + sw, t0 + sh))
            mask = Image.new("L", (sw, sh), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, sw, sh), radius=34, fill=255)
            resized.putalpha(mask)
            cut = resized
        else:
            sc = min((W * 0.86) / max(1, cut.width), (H * 0.62) / max(1, cut.height))
            cut = cut.resize((max(2, int(cut.width * sc)), max(2, int(cut.height * sc))), Image.Resampling.LANCZOS)
        self.fg = cut

    def frame(self, i, fps=30):
        t = i / fps
        W, H = self.W, self.H
        p = _ease_out(t / 0.55)
        prog = t / self.dur

        # Layer 1: Background zooms slowly (1.0 -> 1.04)
        bg_sc = 1.0 + 0.04 * prog
        bw, bh = int(W * bg_sc), int(H * bg_sc)
        base = self.bg.resize((bw, bh), Image.Resampling.BILINEAR).crop(
            ((bw - W) // 2, (bh - H) // 2, (bw - W) // 2 + W, (bh - H) // 2 + H)
        ).convert("RGBA")

        # Layer 2: Glowing radar ring + bold background text behind subject
        mid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        md = ImageDraw.Draw(mid)
        acc = tuple(self.pal.get("accent", (80, 195, 255)))
        cy = int(H * 0.46)
        R = int(W * (0.34 + 0.03 * math.sin(t * 2.5)))
        md.ellipse((W // 2 - R, cy - R, W // 2 + R, cy + R), outline=acc + (135,), width=6)
        md.ellipse((W // 2 - R - 26, cy - R - 26, W // 2 + R + 26, cy + R + 26), outline=acc + (55,), width=3)
        if self.bg_word:
            tw = md.textlength(self.bg_word, font=self.f_bg)
            md.text((W / 2 - tw / 2, int(H * 0.19)), self.bg_word, font=self.f_bg, fill=(255, 255, 255, int(65 * p)))
        base.alpha_composite(mid)

        # Layer 3: Foreground subject zooms slightly faster (2.5D parallax!) + soft shadow
        fg_sc = (0.92 + 0.08 * p) * (1.0 + 0.075 * prog)
        fw, fh = max(2, int(self.fg.width * fg_sc)), max(2, int(self.fg.height * fg_sc))
        fg_s = self.fg.resize((fw, fh), Image.Resampling.BILINEAR)
        ox = (W - fw) // 2
        oy = int(H * 0.48) - fh // 2 + int((1.0 - p) * H * 0.06)
        base.alpha_composite(fg_s, (ox, oy))
        return base.convert("RGB")


# ------------------------------------------------------------------ 6. Chart + Animated Red Circle (Ref Video 3)
class ChartCalloutCard:
    """Dhruv Rathee-style animated line chart with a glowing red hand-drawn circle on the key point."""
    def __init__(self, title, points, callout_idx, callout_label, W, H, pal, dur):
        self.W, self.H, self.pal, self.dur = W, H, pal, max(0.8, dur)
        self.title = latin(title or "TREND ANALYSIS").upper()
        self.points = points or [40, 62, 55, 88, 30, 74, 92]
        self.c_idx = max(0, min(len(self.points) - 1, callout_idx))
        self.c_label = latin(callout_label or "KEY DROP").upper()
        self.bg = _grunge_bg(W, H, pal, seed=len(self.title) * 31, grid=True)
        self.f_t = _fit_font("bold", self.title, W * 0.82, int(W * 0.056))
        self.f_c = _fit_font("bold", self.c_label, W * 0.48, int(W * 0.044))

    def frame(self, i, fps=30):
        t = i / fps
        W, H = self.W, self.H
        base = self.bg.copy().convert("RGBA")
        d = ImageDraw.Draw(base)

        # White/cream chart card
        cw, ch = int(W * 0.86), int(H * 0.34)
        x0, y0 = (W - cw) // 2, int(H * 0.30)
        x1, y1 = x0 + cw, y0 + ch
        _draw_shadow_box(base, (x0, y0, x1, y1), radius=20, fill=(248, 249, 252, 255))
        d = ImageDraw.Draw(base)

        tw = d.textlength(self.title, font=self.f_t)
        d.text((W / 2 - tw / 2, y0 - self.f_t.size - 28), self.title, font=self.f_t, fill=(255, 224, 64, 255))

        # Plot coordinates
        pad = 54
        lo, hi = min(self.points), max(self.points)
        span = max(1e-5, hi - lo)
        coords = []
        for idx, val in enumerate(self.points):
            px = x0 + pad + (cw - 2 * pad) * (idx / max(1, len(self.points) - 1))
            py = y1 - pad - (ch - 2 * pad) * ((val - lo) / span)
            coords.append((px, py))

        # Draw subtle chart grid lines
        for k in range(4):
            gy = int(y0 + pad + (ch - 2 * pad) * k / 3)
            d.line([(x0 + pad, gy), (x1 - pad, gy)], fill=(215, 222, 232, 255), width=2)

        # Animate blue line left-to-right
        lp = _ease_out(t / 0.85)
        n_segs = len(coords) - 1
        cur_f = lp * n_segs
        draw_pts = [coords[0]]
        for s in range(n_segs):
            if cur_f >= s + 1:
                draw_pts.append(coords[s + 1])
            elif cur_f > s:
                frac = cur_f - s
                nx = coords[s][0] + (coords[s + 1][0] - coords[s][0]) * frac
                ny = coords[s][1] + (coords[s + 1][1] - coords[s][1]) * frac
                draw_pts.append((nx, ny))
                break
        if len(draw_pts) >= 2:
            d.line(draw_pts, fill=(32, 128, 218, 255), width=7, joint="curve")

        # Animate glowing red hand-drawn circle around callout point
        if t > 0.70:
            cp = _ease_out((t - 0.70) / 0.50)
            cx, cy = coords[self.c_idx]
            rx, ry = 54, 68
            d.arc((cx - rx, cy - ry, cx + rx, cy + ry), start=-90, end=-90 + 355 * cp, fill=(225, 32, 32, 245), width=9)
            if cp > 0.5:
                lw = d.textlength(self.c_label, font=self.f_c)
                ly = y1 + 32
                d.rounded_rectangle((W / 2 - lw / 2 - 22, ly - 8, W / 2 + lw / 2 + 22, ly + self.f_c.size + 12),
                                    radius=12, fill=(225, 32, 32, 235))
                d.text((W / 2 - lw / 2, ly), self.c_label, font=self.f_c, fill=(255, 255, 255, 255))
        return base.convert("RGB")


# ------------------------------------------------------------------ 7. Documentary Timeline Card
class TimelineCard:
    """v6.0 Nitish Rajput Horizontal Documentary Timeline Scrubber (works cleanly on BOTH 16:9 Longs & 9:16 Shorts)."""
    def __init__(self, title, milestones, active_idx, W, H, pal, dur):
        self.W, self.H, self.pal, self.dur = W, H, pal, max(0.8, dur)
        self.title = latin(title or "TIMELINE").upper()
        self.milestones = [(latin(str(y))[:14], str(lbl or "").strip()[:54]) for y, lbl in (milestones or [])[:4]]
        if not self.milestones:
            self.milestones = [("PAST", "Background"), ("NOW", "Key Event")]
        self.active = max(0, min(len(self.milestones) - 1, active_idx))
        self.bg = _grunge_bg(W, H, pal, seed=len(self.title) * 41, grid=True)
        is_short = H > W
        self.f_t = _fit_font("bold", self.title, W * 0.84, int(W * (0.048 if is_short else 0.036)))
        self.f_big_yr = _dc_font("Anton-Regular.ttf", max(54, int(W * (0.14 if is_short else 0.095))))
        self.f_yr = _dc_font("Poppins-ExtraBold.ttf", max(22, int(W * (0.036 if is_short else 0.024))))
        self.f_hi = _dc_font("NotoSansDevanagari-Bold.ttf", max(24, int(W * (0.038 if is_short else 0.026))))
        self.f_en = _dc_font("Poppins-SemiBold.ttf", max(22, int(W * (0.034 if is_short else 0.024))))

    def frame(self, i, fps=30):
        t = i / fps
        W, H = self.W, self.H
        is_short = H > W
        base = self.bg.copy().convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # Header kicker
        tw = d.textlength(self.title, font=self.f_t)
        y_head = int(H * (0.16 if is_short else 0.12))
        d.rounded_rectangle((W // 2 - tw // 2 - 26, y_head - 10, W // 2 + tw // 2 + 26, y_head + self.f_t.size + 12),
                            radius=10, fill=(250, 204, 21, 28), outline=(250, 204, 21, 165), width=2)
        d.text((W / 2 - tw / 2, y_head), self.title, font=self.f_t, fill=(250, 204, 21, 255))

        # Active Milestone Hero Spotlight Card (center-upper, clear of captions!)
        act_yr, act_lbl = self.milestones[self.active]
        ent = _ease_out(t / 0.45)
        cw = int(W * (0.86 if is_short else 0.68))
        ch = int(H * (0.24 if is_short else 0.34))
        cx0 = (W - cw) // 2
        cy0 = int(H * (0.27 if is_short else 0.24) + (1.0 - ent) * 28)
        d.rounded_rectangle((cx0, cy0, cx0 + cw, cy0 + ch), radius=20,
                            fill=(16, 22, 34, int(238 * ent)), outline=(250, 204, 21, int(190 * ent)), width=3)
        d.text((W // 2, cy0 + int(ch * 0.34)), act_yr, font=self.f_big_yr, fill=(250, 204, 21, int(255 * ent)), anchor="mm")
        if act_lbl:
            lines = _wrap_mixed(act_lbl, self.f_hi, self.f_en, cw - 64)[:2]
            for li, ln in enumerate(lines):
                # Center-align mixed line
                l_w = sum((self.f_hi if re.search(r"[\u0900-\u097F]", pt) else self.f_en).getlength(pt) for pt in _DEV_RUN_RE.split(ln) if pt)
                _draw_mixed_text(d, (int(W / 2 - l_w / 2), cy0 + int(ch * 0.60) + li * int(self.f_hi.size * 1.35)),
                                 ln, self.f_hi, self.f_en, fill=(242, 245, 252, int(248 * ent)))

        # Signature Nitish Rajput Horizontal Timeline Scrubber Rail (strictly above bottom 26% subtitle safe zone!)
        rail_y = int(H * (0.64 if is_short else 0.75))
        x_l, x_r = int(W * 0.09), int(W * 0.91)
        lp = _ease_out(t / 0.65)
        # Subtle ruler ticks
        for tx in range(x_l, x_r + 1, max(18, (x_r - x_l) // 36)):
            th_t = 14 if ((tx - x_l) % 4 == 0) else 7
            d.line([(tx, rail_y - th_t), (tx, rail_y + th_t)], fill=(150, 170, 200, 65), width=2)
        # Base rail + animated golden progress bar up to active node
        d.line([(x_l, rail_y), (x_r, rail_y)], fill=(120, 145, 180, 150), width=5)
        n = max(1, len(self.milestones))
        act_x = x_l + int((x_r - x_l) * (self.active / max(1, n - 1))) if n > 1 else (x_l + x_r) // 2
        cur_x = x_l + int((act_x - x_l) * lp)
        d.line([(x_l, rail_y), (cur_x, rail_y)], fill=(250, 204, 21, 245), width=7)

        for idx, (yr, _lbl) in enumerate(self.milestones):
            mp = _ease_out((t - 0.10 * idx) / 0.32)
            if mp <= 0.02:
                continue
            nx = x_l + int((x_r - x_l) * (idx / max(1, n - 1))) if n > 1 else (x_l + x_r) // 2
            is_act = (idx == self.active)
            if is_act:
                d.ellipse((nx - 26, rail_y - 26, nx + 26, rail_y + 26), fill=(250, 204, 21, int(75 * mp)))
                d.ellipse((nx - 15, rail_y - 15, nx + 15, rail_y + 15), fill=(250, 204, 21, int(255 * mp)), outline=(255, 255, 255, 240), width=3)
            else:
                d.ellipse((nx - 10, rail_y - 10, nx + 10, rail_y + 10), fill=(165, 188, 218, int(220 * mp)), outline=(255, 255, 255, 180), width=2)
            yr_col = (250, 204, 21, int(255 * mp)) if is_act else (195, 210, 230, int(215 * mp))
            d.text((nx, rail_y + 38), yr, font=self.f_yr, fill=yr_col, anchor="mm")

        base.alpha_composite(ov)
        return base.convert("RGB")


def render_cutout_parallax(img_path, bg_word, dur, out, W, H, style, pal, fps=30):
    import fx
    c = CutoutParallaxCard(img_path, bg_word, W, H, pal, dur)
    return fx._pipe_frames(lambda i: c.frame(i, fps), max(2, int(round(dur * fps))), W, H, out, style, fps)


def render_chart_callout(title, points, callout_idx, callout_label, dur, out, W, H, style, pal, fps=30):
    import fx
    c = ChartCalloutCard(title, points, callout_idx, callout_label, W, H, pal, dur)
    return fx._pipe_frames(lambda i: c.frame(i, fps), max(2, int(round(dur * fps))), W, H, out, style, fps)


def render_timeline(title, milestones, active_idx, dur, out, W, H, style, pal, fps=30):
    import fx
    c = TimelineCard(title, milestones, active_idx, W, H, pal, dur)
    return fx._pipe_frames(lambda i: c.frame(i, fps), max(2, int(round(dur * fps))), W, H, out, style, fps)


# =========================================================================
# v4.28: VIRAL SOCIAL TWEET / POST PROOF CARD WITH ANIMATED YELLOW HIGHLIGHTER
# =========================================================================
def render_tweet_card(author, handle, body_text, highlight_phrase, dur, out, W, H, style, pal, fps=30):
    """Render a crisp white social-media post/tweet proof card with animated yellow highlighter sweep."""
    from PIL import Image, ImageDraw
    import subprocess
    author = str(author or "Verified Source").strip()[:38]
    handle = str(handle or "@verified").strip()[:32]
    if handle and not handle.startswith("@"):
        handle = "@" + handle
    body_text = str(body_text or "").strip()[:220]
    hi_phrase = str(highlight_phrase or "").strip()
    dur = max(2.2, min(7.0, float(dur or 3.5)))
    total_frames = max(20, int(round(dur * fps)))

    bg_base = _grunge_bg(W, H, pal or {}, seed=abs(hash(body_text)) % 97, grid=True).convert("RGBA")
    cw = int(W * (0.86 if W < H else 0.62))
    ch = int(H * (0.34 if W < H else 0.44))
    cx0 = (W - cw) // 2
    cy0 = (H - ch) // 2 - (int(H * 0.04) if W < H else 0)

    f_auth = _dc_font("bold", max(26, int(cw * 0.042)))
    f_hnd = _dc_font("reg", max(20, int(cw * 0.031)))
    f_body_en = _dc_font("reg", max(26, int(cw * 0.040)))
    f_body_hi = _dc_font("hi", max(26, int(cw * 0.040)))

    pad_x = int(cw * 0.065)
    pad_y = int(ch * 0.11)
    av_r = max(28, int(cw * 0.048))
    wrapped = _wrap_mixed(body_text, f_body_hi, f_body_en, cw - pad_x * 2)[:5]
    line_h = int(max(26, int(cw * 0.040)) * 1.42)

    # Pre-render static card base
    card_bg = bg_base.copy()
    _draw_shadow_box(card_bg, (cx0, cy0, cx0 + cw, cy0 + ch), radius=26, fill=(252, 252, 250, 255), shadow_alpha=145, blur=28)
    d0 = ImageDraw.Draw(card_bg)
    # Avatar circle with initial
    ax = cx0 + pad_x + av_r
    ay = cy0 + pad_y + av_r
    d0.ellipse((ax - av_r, ay - av_r, ax + av_r, ay + av_r), fill=(26, 115, 232, 255))
    init_ch = (author[0].upper() if author else "V")
    d0.text((ax - av_r // 3, ay - av_r // 2), init_ch, font=f_auth, fill=(255, 255, 255, 255))
    # Author + Verified blue check + handle
    tx = ax + av_r + 18
    d0.text((tx, cy0 + pad_y + 2), author, font=f_auth, fill=(18, 22, 28, 255))
    d0.text((tx, cy0 + pad_y + int(av_r * 1.05)), handle, font=f_hnd, fill=(100, 112, 128, 255))
    # Subtle divider
    div_y = cy0 + pad_y + av_r * 2 + 18
    d0.line((cx0 + pad_x, div_y, cx0 + cw - pad_x, div_y), fill=(228, 232, 238, 255), width=2)

    body_y0 = div_y + 20
    # Determine which line gets the yellow highlighter sweep
    hi_line_idx = 0
    if hi_phrase:
        for idx_l, ln_t in enumerate(wrapped):
            if hi_phrase.lower()[:12] in ln_t.lower():
                hi_line_idx = idx_l
                break

    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for f_idx in range(total_frames):
            t_norm = f_idx / max(1, total_frames - 1)
            # Highlighter sweeps smoothly from 15% to 55% of clip duration
            hl_p = max(0.0, min(1.0, (t_norm - 0.15) / 0.40))
            hl_e = _ease_out(hl_p)
            frame = card_bg.copy()
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dov = ImageDraw.Draw(ov)
            if wrapped and hl_e > 0.01:
                hy = body_y0 + hi_line_idx * line_h - 4
                hw = int((cw - pad_x * 2) * 0.92 * hl_e)
                dov.rounded_rectangle((cx0 + pad_x - 6, hy, cx0 + pad_x - 6 + hw, hy + line_h - 6), radius=8, fill=(255, 225, 53, 165))
            frame = Image.alpha_composite(frame, ov)
            df = ImageDraw.Draw(frame)
            for idx_l, ln_t in enumerate(wrapped):
                _draw_mixed_text(df, (cx0 + pad_x, body_y0 + idx_l * line_h), ln_t, f_body_hi, f_body_en, (22, 26, 32, 255))
            # Gentle documentary zoom-in (1.00 -> 1.045)
            sc = 1.0 + 0.045 * t_norm
            nw, nh = int(W * sc), int(H * sc)
            rgb = frame.convert("RGB").resize((nw, nh), Image.BILINEAR)
            lx = (nw - W) // 2; ly = (nh - H) // 2
            rgb = rgb.crop((lx, ly, lx + W, ly + H))
            proc.stdin.write(rgb.tobytes())
        proc.stdin.close()
        proc.wait(timeout=60)
    except Exception:
        try: proc.kill()
        except Exception: pass
        return None
    return str(out) if out.exists() and out.stat().st_size > 4000 else None


# =========================================================================
# v4.29: VIRAL GIANT YEAR REVEAL + OPTIONAL RED ARCHIVAL STAMP (Shorts & Longs)
# =========================================================================
def render_year_reveal(year_str, subtitle, dur, out, W, H, style, pal, stamp="", fps=30):
    """Render a giant bold animated year slam (e.g. 1972, 1975, 2015) with timeline ticks & optional red stamp."""
    from PIL import Image, ImageDraw
    import subprocess
    year_str = str(year_str or "").strip()[:10]
    subtitle = str(subtitle or "").strip()[:90]
    stamp = str(stamp or "").strip().upper()[:18]
    if not year_str:
        return None
    dur = max(1.8, min(6.0, float(dur or 2.8)))
    total_frames = max(18, int(round(dur * fps)))
    is_short = H > W

    bg_base = _grunge_bg(W, H, pal or {}, seed=abs(hash(year_str + subtitle)) % 97, grid=True).convert("RGBA")
    # Pre-draw subtle horizontal documentary timeline ruler ticks
    d_bg = ImageDraw.Draw(bg_base)
    ty_top = int(H * (0.31 if is_short else 0.25))
    ty_bot = int(H * (0.64 if is_short else 0.72))
    d_bg.line((int(W * 0.08), ty_top, int(W * 0.92), ty_top), fill=(255, 255, 255, 42), width=2)
    d_bg.line((int(W * 0.08), ty_bot, int(W * 0.92), ty_bot), fill=(255, 255, 255, 42), width=2)
    step = max(24, W // 28)
    for tx in range(int(W * 0.08), int(W * 0.92), step):
        th = 16 if ((tx // step) % 5 == 0) else 8
        d_bg.line((tx, ty_top - th, tx, ty_top), fill=(250, 204, 21, 90), width=2)
        d_bg.line((tx, ty_bot, tx, ty_bot + th), fill=(250, 204, 21, 90), width=2)

    f_year = _dc_font("bold", max(110, int(W * (0.23 if is_short else 0.145))))
    f_sub_en = _dc_font("bold", max(28, int(W * (0.040 if is_short else 0.025))))
    f_sub_hi = _dc_font("hi", max(28, int(W * (0.040 if is_short else 0.025))))
    f_stamp = _dc_font("bold", max(32, int(W * (0.046 if is_short else 0.028))))
    sub_lines = _wrap_mixed(subtitle, f_sub_hi, f_sub_en, int(W * (0.82 if is_short else 0.66)))[:2] if subtitle else []

    # Pre-render giant year text layer for clean scale slam
    yb = ImageDraw.Draw(bg_base).textbbox((0, 0), year_str, font=f_year)
    yw, yh = yb[2] - yb[0], yb[3] - yb[1]
    pad = 40
    yr_img = Image.new("RGBA", (yw + pad * 2, yh + pad * 2), (0, 0, 0, 0))
    dy = ImageDraw.Draw(yr_img)
    dy.text((pad - yb[0] + 6, pad - yb[1] + 8), year_str, font=f_year, fill=(0, 0, 0, 185))
    dy.text((pad - yb[0], pad - yb[1]), year_str, font=f_year, fill=(250, 204, 21, 255), stroke_width=4, stroke_fill=(20, 16, 10, 220))

    # Optional tilted red archival stamp layer
    st_img = None
    if stamp:
        sb = ImageDraw.Draw(bg_base).textbbox((0, 0), stamp, font=f_stamp)
        sw, sh = (sb[2] - sb[0]) + 44, (sb[3] - sb[1]) + 26
        raw_st = Image.new("RGBA", (sw + 20, sh + 20), (0, 0, 0, 0))
        ds = ImageDraw.Draw(raw_st)
        ds.rounded_rectangle((10, 10, 10 + sw, 10 + sh), radius=10, outline=(239, 68, 68, 240), width=6, fill=(239, 68, 68, 36))
        ds.text((10 + 22 - sb[0], 10 + 13 - sb[1]), stamp, font=f_stamp, fill=(248, 82, 82, 248))
        st_img = raw_st.rotate(10, expand=True, resample=Image.BICUBIC)

    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for fi in range(total_frames):
            t_norm = fi / max(1, total_frames - 1)
            t_sec = fi / float(fps)
            frame = bg_base.copy()

            # Giant year slam-in (1.35x -> 1.00x in 0.35s)
            p_yr = _ease_back(min(1.0, t_sec / 0.36))
            sc_yr = 1.35 - 0.35 * min(1.06, p_yr)
            nw_y = max(8, int(yr_img.width * sc_yr))
            nh_y = max(8, int(yr_img.height * sc_yr))
            y_res = yr_img.resize((nw_y, nh_y), Image.BILINEAR)
            yx = (W - nw_y) // 2
            yy = int(H * (0.43 if is_short else 0.42)) - nh_y // 2
            frame.alpha_composite(y_res, (max(0, yx), max(0, yy)))

            # Subtitle fade-in (0.22s - 0.55s)
            sub_a = int(255 * _ease_out(max(0.0, min(1.0, (t_sec - 0.22) / 0.32))))
            if sub_lines and sub_a > 5:
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                do = ImageDraw.Draw(ov)
                sy0 = int(H * (0.55 if is_short else 0.59))
                lh = int(max(28, int(W * (0.040 if is_short else 0.025))) * 1.38)
                for idx_s, ln_s in enumerate(sub_lines):
                    lb = do.textbbox((0, 0), ln_s, font=f_sub_hi if any("\u0900" <= c <= "\u097F" for c in ln_s) else f_sub_en)
                    lx = (W - (lb[2] - lb[0])) // 2
                    _draw_mixed_text(do, (max(24, lx), sy0 + idx_s * lh), ln_s, f_sub_hi, f_sub_en, (242, 244, 248, sub_a))
                frame = Image.alpha_composite(frame, ov)

            # Red archival stamp slam at t=0.52s
            if st_img is not None and t_sec >= 0.50:
                sp = _ease_out(min(1.0, (t_sec - 0.50) / 0.22))
                sc_s = 1.45 - 0.45 * sp
                nsw, nsh = max(8, int(st_img.width * sc_s)), max(8, int(st_img.height * sc_s))
                s_res = st_img.resize((nsw, nsh), Image.BILINEAR)
                sx = int(W * (0.64 if is_short else 0.66)) - nsw // 2
                sy = int(H * (0.34 if is_short else 0.30)) - nsh // 2
                frame.alpha_composite(s_res, (max(0, min(W - nsw, sx)), max(0, min(H - nsh, sy))))

            # Subtle documentary drift zoom (1.00 -> 1.04)
            zsc = 1.0 + 0.04 * t_norm
            zw, zh = int(W * zsc), int(H * zsc)
            rgb = frame.convert("RGB").resize((zw, zh), Image.BILINEAR)
            cx, cy = (zw - W) // 2, (zh - H) // 2
            rgb = rgb.crop((cx, cy, cx + W, cy + H))
            proc.stdin.write(rgb.tobytes())
        proc.stdin.close()
        proc.wait(timeout=60)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass
        return None
    return out if (out.exists() and out.stat().st_size > 8000) else None


# ==============================================================================
# v4.30: KINETIC FULL-FORM / TERM CALLOUT CARD (e.g. RAC -> Reservation Against Cancellation)
# ==============================================================================
def render_fullform_card(acronym, full_form, context, dur, out, W, H, style, pal, fps=30):
    """Render a crisp, high-impact animated Full-Form / Term Callout card (Shorts 9:16 & Longs 16:9)."""
    import fx
    is_short = H > W
    acr = str(acronym or "INFO").strip().upper()[:14]
    ff = str(full_form or "").strip()
    ctx = str(context or "").strip()
    if not ff:
        return None

    has_dev_ff = bool(re.search(r"[\u0900-\u097F]", ff))
    f_badge = _dc_font("Poppins-ExtraBold.ttf", max(24, int(W * (0.028 if is_short else 0.017))))
    f_acr = _dc_font("Poppins-ExtraBold.ttf", max(74, int(W * (0.125 if is_short else 0.075))))
    f_ff_hi = _dc_font("NotoSansDevanagari-Bold.ttf", max(44, int(W * (0.052 if is_short else 0.034))))
    f_ff_en = _dc_font("Poppins-ExtraBold.ttf", max(44, int(W * (0.054 if is_short else 0.035))))
    f_ctx_hi = _dc_font("NotoSansDevanagari-Bold.ttf", max(28, int(W * (0.032 if is_short else 0.020))))
    f_ctx_en = _dc_font("Poppins-SemiBold.ttf", max(26, int(W * (0.030 if is_short else 0.019))))

    # Shrink acronym if too wide
    while f_acr.size > 46 and ImageDraw.Draw(Image.new("RGBA", (10, 10))).textlength(acr, font=f_acr) > W * 0.72:
        f_acr = _dc_font("Poppins-ExtraBold.ttf", f_acr.size - 8)

    max_cw = int(W * (0.82 if is_short else 0.68))
    ff_lines = _wrap_mixed(ff, f_ff_hi, f_ff_en, max_cw)[:3]
    ctx_lines = _wrap_mixed(ctx, f_ctx_hi, f_ctx_en, max_cw)[:2] if ctx else []

    bg = _grunge_bg(W, H, pal, seed=abs(hash(acr + ff)) % 997, grid=True)
    acc = tuple(pal.get("accent", (250, 204, 21)))
    if len(acc) < 3:
        acc = (250, 204, 21)

    n = max(2, int(round(dur * fps)))

    def _frame(i):
        t = min(1.0, max(0.0, i / max(1.0, n - 1)))
        ent = _ease_back(min(1.0, t / 0.22))
        ent2 = _ease_out(max(0.0, min(1.0, (t - 0.16) / 0.24)))
        hl = _ease_out(max(0.0, min(1.0, (t - 0.28) / 0.40)))

        base = bg.copy().convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # Clean center editorial card
        cw = int(W * (0.88 if is_short else 0.74))
        ch = int(H * (0.46 if is_short else 0.60))
        cx0 = (W - cw) // 2
        cy0 = int(H * (0.23 if is_short else 0.18) + (1.0 - min(1.0, ent)) * 55)

        d.rounded_rectangle([cx0 + 10, cy0 + 14, cx0 + cw + 10, cy0 + ch + 14], radius=26, fill=(0, 0, 0, 145))
        d.rounded_rectangle([cx0, cy0, cx0 + cw, cy0 + ch], radius=26,
                            fill=(14, 20, 32, 245), outline=(*acc[:3], 170), width=3)

        # Top "FULL FORM" pill badge
        pill = "FULL FORM"
        pw = int(d.textlength(pill, font=f_badge)) + 44
        ph = int(f_badge.size * 1.55)
        px0 = (W - pw) // 2
        py0 = cy0 + 34
        d.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=ph // 2, fill=(*acc[:3], 255))
        d.text((W // 2, py0 + ph // 2), pill, font=f_badge, fill=(14, 18, 26, 255), anchor="mm")

        # Giant Acronym slam
        ay = py0 + ph + int(f_acr.size * 0.72)
        d.text((W // 2 + 4, ay + 5), acr, font=f_acr, fill=(0, 0, 0, 185), anchor="mm")
        d.text((W // 2, ay), acr, font=f_acr, fill=(255, 255, 255, 255), anchor="mm")

        # Animated accent divider bar
        div_y = ay + int(f_acr.size * 0.56)
        div_w = int((cw * 0.68) * ent2)
        if div_w > 6:
            d.rounded_rectangle([W // 2 - div_w // 2, div_y, W // 2 + div_w // 2, div_y + 7],
                                radius=4, fill=(*acc[:3], 245))

        # Full Form lines with animated yellow highlighter sweep
        fy0 = div_y + 34
        lh = int((f_ff_hi.size if has_dev_ff else f_ff_en.size) * 1.40)
        for li, ln in enumerate(ff_lines):
            ly = fy0 + li * lh
            lw = _mixed_width(ln, f_ff_hi, f_ff_en) if "_mixed_width" in globals() else d.textlength(ln, font=f_ff_hi if has_dev_ff else f_ff_en)
            lx = int((W - lw) // 2)
            if hl > 0.01:
                hw = int((lw + 24) * min(1.0, max(0.0, hl * len(ff_lines) - li)))
                if hw > 6:
                    d.rounded_rectangle([lx - 12, ly - 6, lx - 12 + hw, ly + int(lh * 0.82)],
                                        radius=8, fill=(250, 204, 21, 68))
            _draw_mixed_text(d, (lx, ly), ln, f_ff_hi, f_ff_en, fill=(252, 248, 236, int(255 * ent2)))

        # Optional short context line at bottom of card
        if ctx_lines and ent2 > 0.2:
            cy_ctx = fy0 + len(ff_lines) * lh + 24
            for ci, cln in enumerate(ctx_lines):
                clw = d.textlength(cln, font=f_ctx_hi if re.search(r"[\u0900-\u097F]", cln) else f_ctx_en)
                _draw_mixed_text(d, (int((W - clw) // 2), cy_ctx + ci * int(f_ctx_hi.size * 1.35)),
                                 cln, f_ctx_hi, f_ctx_en, fill=(175, 194, 218, int(220 * ent2)))

        return Image.alpha_composite(base, ov).convert("RGB")

    return fx._pipe_frames(_frame, n, W, H, out, style, fps)


# ==================== v9.3 NITISH LONG & VIRAL SHORTS PACK (ADD-ONLY) ====================
def render_nitish_flowchart(title, options, dur, out, W, H, style, pal, fps=30):
    """v9.3 (switch: nitish_long_pack): Nitish Rajput Option 1/2/3 branching flowchart with yellow dashed arrows."""
    if str(style.get("nitish_long_pack", "haan")).strip().lower() in ("nahi", "no", "false", "0", "off"):
        return None
    opts = list(options or [])[:3]
    if not opts:
        return None
    n = max(1, int(round(dur * fps)))
    bg = _grunge_bg(W, H, pal, seed=931, grid=True)
    f_title = _dc_font("bold", int(H * 0.044))
    f_opt_h = _dc_font("bold", int(H * 0.028))
    f_opt_b = _dc_font("hi_bold", int(H * 0.028))
    f_opt_en = _dc_font("bold", int(H * 0.026))

    def _frame(i):
        t = i / float(fps)
        base = bg.copy().convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        ep0 = _ease_out(min(1.0, t / 0.45))

        # Top main box
        tw_box = int(W * 0.46)
        th_box = int(H * 0.16)
        tx0 = (W - tw_box) // 2
        ty0 = int(H * 0.10 - (1.0 - ep0) * 30)
        d.rounded_rectangle([tx0, ty0, tx0 + tw_box, ty0 + th_box], radius=16,
                            fill=(15, 22, 36, int(235 * ep0)), outline=(245, 184, 46, int(235 * ep0)), width=3)
        t_clean = str(title or "OPTIONS")[:34]
        tw = d.textlength(t_clean, font=f_title)
        _draw_mixed_text(d, (int((W - tw) // 2), ty0 + (th_box - f_title.size) // 2), t_clean,
                         f_title, f_title, fill=(248, 250, 252, int(255 * ep0)))

        # Branching cards
        k = len(opts)
        gap = int(W * 0.03)
        cw = int((W * 0.88 - gap * (k - 1)) / k)
        ch = int(H * 0.34)
        cy0 = int(H * 0.46)
        start_x = int(W * 0.06)
        for oi, otxt in enumerate(opts):
            delay = 0.35 + oi * 0.38
            ep = _ease_back(min(1.0, max(0.0, (t - delay) / 0.45)))
            if ep <= 0.02:
                continue
            cx0 = start_x + oi * (cw + gap)
            cx_mid = cx0 + cw // 2
            # Yellow dashed connector from top box bottom to option top
            sy = ty0 + th_box + 8
            ey = cy0 - 12
            steps = 10
            for si in range(steps):
                if si % 2 == 0:
                    p0 = si / float(steps)
                    p1 = min(1.0, (si + 0.65) / float(steps))
                    ax0 = int((W // 2) + (cx_mid - W // 2) * p0)
                    ay0 = int(sy + (ey - sy) * p0)
                    ax1 = int((W // 2) + (cx_mid - W // 2) * p1)
                    ay1 = int(sy + (ey - sy) * p1)
                    d.line([(ax0, ay0), (ax1, ay1)], fill=(250, 204, 21, int(235 * ep)), width=4)
            # Option box
            y_shift = int((1.0 - ep) * 40)
            d.rounded_rectangle([cx0, cy0 + y_shift, cx0 + cw, cy0 + ch + y_shift], radius=14,
                                fill=(18, 25, 38, int(230 * ep)), outline=(245, 184, 46, int(210 * ep)), width=2)
            hdr = f"OPTION NO. {oi + 1}"
            d.text((cx0 + 18, cy0 + y_shift + 16), hdr, font=f_opt_h, fill=(245, 184, 46, int(255 * ep)))
            lines = _wrap_mixed(str(otxt), f_opt_b, f_opt_en, cw - 36)[:4]
            for li, ln in enumerate(lines):
                _draw_mixed_text(d, (cx0 + 18, cy0 + y_shift + 62 + li * int(f_opt_b.size * 1.4)),
                                 ln, f_opt_b, f_opt_en, fill=(241, 245, 249, int(245 * ep)))
        return Image.alpha_composite(base, ov).convert("RGB")

    import fx as _fx_v96
    return _fx_v96._pipe_frames(_frame, n, W, H, out, style, fps)


def render_entity_chain(nodes, dur, out, W, H, style, pal, fps=30):
    """v9.3 (switch: nitish_long_pack): Connected documentary entity nodes (e.g. COURT -> GOVT -> PERSON)."""
    if str(style.get("nitish_long_pack", "haan")).strip().lower() in ("nahi", "no", "false", "0", "off"):
        return None
    items = [str(x).strip() for x in (nodes or []) if str(x).strip()][:4]
    if len(items) < 2:
        return None
    n = max(1, int(round(dur * fps)))
    bg = _grunge_bg(W, H, pal, seed=932, grid=True)
    f_node = _dc_font("bold", int(H * 0.032))
    f_hi = _dc_font("hi_bold", int(H * 0.032))

    def _frame(i):
        t = i / float(fps)
        base = bg.copy().convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        k = len(items)
        cy = H // 2
        margin = int(W * 0.14)
        xs = [int(margin + idx * (W - 2 * margin) / max(1, k - 1)) for idx in range(k)]
        rad = int(min(W, H) * 0.105)
        for idx, name in enumerate(items):
            ep = _ease_back(min(1.0, max(0.0, (t - idx * 0.35) / 0.45)))
            if ep <= 0.02:
                continue
            cx = xs[idx]
            if idx > 0:
                px = xs[idx - 1]
                for step in range(8):
                    if step % 2 == 0:
                        x0 = int(px + rad + 10 + (cx - px - 2 * rad - 20) * (step / 8.0))
                        x1 = int(px + rad + 10 + (cx - px - 2 * rad - 20) * ((step + 0.6) / 8.0))
                        d.line([(x0, cy), (x1, cy)], fill=(245, 184, 46, int(235 * ep)), width=4)
            r_cur = max(10, int(rad * ep))
            d.ellipse([cx - r_cur, cy - r_cur, cx + r_cur, cy + r_cur],
                      fill=(16, 24, 38, int(240 * ep)), outline=(245, 184, 46, int(245 * ep)), width=4)
            nw = d.textlength(name[:22], font=f_node)
            _draw_mixed_text(d, (int(cx - nw / 2), cy + r_cur + 18), name[:22],
                             f_hi, f_node, fill=(248, 250, 252, int(255 * ep)))
        return Image.alpha_composite(base, ov).convert("RGB")

    import fx as _fx_v96
    return _fx_v96._pipe_frames(_frame, n, W, H, out, style, fps)


def render_before_after_circle(title, left_date, left_val, right_date, right_val, dur, out, W, H, style, pal, fps=30):
    """v9.3 (switch: nitish_long_pack): Before/After metric comparison with animated hand-drawn red oval circle."""
    if str(style.get("nitish_long_pack", "haan")).strip().lower() in ("nahi", "no", "false", "0", "off"):
        return None
    n = max(1, int(round(dur * fps)))
    bg = _grunge_bg(W, H, pal, seed=933, grid=True)
    f_t = _dc_font("bold", int(H * 0.042))
    f_dt = _dc_font("bold", int(H * 0.032))
    f_val = _dc_font("bold", int(H * 0.072))

    def _frame(i):
        t = i / float(fps)
        base = bg.copy().convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        tw = d.textlength(str(title)[:34], font=f_t)
        d.rounded_rectangle([(W - tw) // 2 - 22, int(H * 0.11), (W + tw) // 2 + 22, int(H * 0.11) + f_t.size + 22],
                            radius=10, fill=(245, 184, 46, 240))
        d.text(((W - tw) // 2, int(H * 0.11) + 10), str(title)[:34], font=f_t, fill=(11, 15, 23, 255))

        ep_l = _ease_out(min(1.0, t / 0.45))
        ep_r = _ease_out(min(1.0, max(0.0, (t - 0.55) / 0.45)))
        lx, rx, cy = int(W * 0.28), int(W * 0.72), int(H * 0.50)

        d.text((lx - int(d.textlength(str(left_date), font=f_dt) / 2), cy - 90), str(left_date), font=f_dt, fill=(203, 213, 225, int(255 * ep_l)))
        d.text((lx - int(d.textlength(str(left_val), font=f_val) / 2), cy - 20), str(left_val), font=f_val, fill=(74, 222, 128, int(255 * ep_l)))

        if ep_r > 0.02:
            d.text((rx - int(d.textlength(str(right_date), font=f_dt) / 2), cy - 90), str(right_date), font=f_dt, fill=(203, 213, 225, int(255 * ep_r)))
            rv_w = int(d.textlength(str(right_val), font=f_val))
            d.text((rx - rv_w // 2, cy - 20), str(right_val), font=f_val, fill=(248, 250, 252, int(255 * ep_r)))
            circ_p = min(1.0, max(0.0, (t - 1.05) / 0.55))
            if circ_p > 0.02:
                _draw_hand_red_circle(d, [rx - rv_w // 2 - 28, cy - 36, rx + rv_w // 2 + 28, cy + f_val.size + 18], circ_p)

        return Image.alpha_composite(base, ov).convert("RGB")

    import fx as _fx_v96
    return _fx_v96._pipe_frames(_frame, n, W, H, out, style, fps)


def render_shorts_stamp_counter(headline, start_val, end_val, unit, stamp_text, dur, out, W, H, style, pal, fps=30):
    """v9.3 (switch: viral_shorts_pack): Viral Shorts rolling number counter + red rubber stamp slam."""
    if str(style.get("viral_shorts_pack", "haan")).strip().lower() in ("nahi", "no", "false", "0", "off"):
        return None
    n = max(1, int(round(dur * fps)))
    bg = _grunge_bg(W, H, pal, seed=934, grid=True)
    f_h = _dc_font("hi_bold", int(min(W, H) * 0.055))
    f_he = _dc_font("bold", int(min(W, H) * 0.055))
    f_num = _dc_font("bold", int(min(W, H) * 0.145))
    f_st = _dc_font("bold", int(min(W, H) * 0.075))

    def _frame(i):
        t = i / float(fps)
        base = bg.copy().convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # Headline
        hl_lines = _wrap_mixed(str(headline), f_h, f_he, int(W * 0.86))[:2]
        for li, ln in enumerate(hl_lines):
            lw = d.textlength(ln, font=f_h)
            _draw_mixed_text(d, (int((W - lw) // 2), int(H * 0.18) + li * int(f_h.size * 1.35)),
                             ln, f_h, f_he, fill=(241, 245, 249, 255))

        # Rolling number
        cp = _ease_out(min(1.0, t / 0.95))
        cur = start_val + (end_val - start_val) * cp
        num_str = f"{int(round(cur))}{unit}" if float(end_val).is_integer() else f"{cur:.1f}{unit}"
        nw = d.textlength(num_str, font=f_num)
        d.text((int((W - nw) // 2), int(H * 0.42)), num_str, font=f_num, fill=(245, 184, 46, 255))

        # Red rubber stamp slam
        if stamp_text and t >= 0.85:
            sp = _ease_back(min(1.0, (t - 0.85) / 0.35))
            st_lbl = str(stamp_text).upper()[:16]
            sw = int(d.textlength(st_lbl, font=f_st)) + 54
            sh = f_st.size + 34
            st_img = Image.new("RGBA", (sw + 20, sh + 20), (0, 0, 0, 0))
            sd = ImageDraw.Draw(st_img)
            sd.rounded_rectangle([10, 10, sw + 10, sh + 10], radius=10, fill=(220, 38, 38, 35), outline=(220, 38, 38, 240), width=6)
            sd.text((36, 22), st_lbl, font=f_st, fill=(220, 38, 38, 245))
            rot = st_img.rotate(12, expand=True, resample=Image.Resampling.BICUBIC)
            sc = 1.35 - 0.35 * sp
            rw, rh = max(10, int(rot.width * sc)), max(10, int(rot.height * sc))
            rot = rot.resize((rw, rh), Image.Resampling.BILINEAR)
            ov.alpha_composite(rot, ((W - rw) // 2, int(H * 0.64)))

        return Image.alpha_composite(base, ov).convert("RGB")

    import fx as _fx_v96
    return _fx_v96._pipe_frames(_frame, n, W, H, out, style, fps)


# ==================== v9.4 PHASE-2 NITISH TIMELINE & DARK ROUTE MAP (ADD-ONLY) ====================
def render_scrolling_timeline_bar(active_year, subtitle, dur, out, W, H, style, pal, bg_path=None, fps=30):
    """v9.4 (switch: nitish_long_pack): Nitish Rajput scrolling bottom date timeline bar over dark editorial frame."""
    if str(style.get("nitish_long_pack", "haan")).strip().lower() in ("nahi", "no", "false", "0", "off"):
        return None
    try:
        yr_num = int(re.findall(r"\d{4}", str(active_year))[0])
    except Exception:
        yr_num = 2024
    n = max(1, int(round(dur * fps)))
    bg = _grunge_bg(W, H, pal, seed=941, grid=True)
    if bg_path and Path(str(bg_path)).exists():
        try:
            im = Image.open(bg_path).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
            bg = Image.blend(im, bg.convert("RGB"), 0.58)
        except Exception:
            pass
    f_yr = _dc_font("bold", int(H * 0.046))
    f_tk = _dc_font("bold", int(H * 0.024))
    f_sub = _dc_font("hi_bold", int(H * 0.042))
    f_sub_en = _dc_font("bold", int(H * 0.038))

    def _frame(i):
        t = i / float(fps)
        p = min(1.0, t / max(0.2, dur))
        base = bg.copy().convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # Headline/subtitle in center-top
        if subtitle:
            lines = _wrap_mixed(str(subtitle)[:90], f_sub, f_sub_en, int(W * 0.82))[:2]
            for li, ln in enumerate(lines):
                lw = d.textlength(ln, font=f_sub)
                _draw_mixed_text(d, (int((W - lw) // 2), int(H * 0.34) + li * int(f_sub.size * 1.4)),
                                 ln, f_sub, f_sub_en, fill=(248, 250, 252, 250))

        # Nitish Rajput bottom scrolling timeline strip
        bar_y = int(H * 0.82)
        d.rectangle([0, bar_y - 44, W, H], fill=(8, 12, 20, 210))
        d.line([(0, bar_y), (W, bar_y)], fill=(148, 163, 184, 200), width=3)

        # Smooth scroll offset
        scroll_px = int((1.0 - _ease_out(min(1.0, p * 1.6))) * 220)
        spacing = int(W * 0.22)
        cx = W // 2
        for delta in range(-3, 4):
            tx = cx + delta * spacing + scroll_px
            if -80 <= tx <= W + 80:
                d.line([(tx, bar_y - 12), (tx, bar_y + 12)], fill=(203, 213, 225, 220), width=3)
                yl = str(yr_num + delta)
                yw = d.textlength(yl, font=f_tk)
                d.text((int(tx - yw / 2), bar_y + 18), yl, font=f_tk, fill=(203, 213, 225, 220))

        # Active glowing marker + crimson date pill
        d.ellipse([cx - 11, bar_y - 11, cx + 11, bar_y + 11], fill=(248, 250, 252, 255), outline=(220, 38, 38, 255), width=4)
        lbl = str(active_year)[:14]
        lw = int(d.textlength(lbl, font=f_yr))
        d.rounded_rectangle([cx - lw // 2 - 24, bar_y - 98, cx + lw // 2 + 24, bar_y - 26],
                            radius=10, fill=(185, 28, 28, 245), outline=(248, 250, 252, 200), width=2)
        d.text((cx - lw // 2, bar_y - 88), lbl, font=f_yr, fill=(255, 255, 255, 255))
        return Image.alpha_composite(base, ov).convert("RGB")

    import fx as _fx_v96
    return _fx_v96._pipe_frames(_frame, n, W, H, out, style, fps)


def render_dark_route_zoom(origin, dest, dist_label, dur, out, W, H, style, pal, fps=30):
    """v9.4 (switch: nitish_long_pack): Dark satellite-style route map with animated red dashed route + radar pins."""
    if str(style.get("nitish_long_pack", "haan")).strip().lower() in ("nahi", "no", "false", "0", "off"):
        return None
    n = max(1, int(round(dur * fps)))
    bg = _grunge_bg(W, H, pal, seed=942, grid=True)
    f_pin = _dc_font("bold", int(H * 0.032))
    f_dist = _dc_font("bold", int(H * 0.044))

    def _frame(i):
        t = i / float(fps)
        p = min(1.0, t / max(0.3, dur * 0.72))
        base = bg.copy().convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # Subtle dark satellite grid & contour rings
        for r in range(120, max(W, H), 140):
            d.ellipse([W // 2 - r, H // 2 - r // 2, W // 2 + r, H // 2 + r // 2], outline=(45, 58, 78, 70), width=2)

        x0, y0 = int(W * 0.22), int(H * 0.62)
        x1, y1 = int(W * 0.78), int(H * 0.34)

        # Animated red dashed route line
        prog = _ease_out(p)
        steps = 22
        for s in range(int(steps * prog)):
            if s % 2 == 0:
                a0, a1 = s / float(steps), min(1.0, (s + 0.65) / float(steps))
                px0, py0 = int(x0 + (x1 - x0) * a0), int(y0 + (y1 - y0) * a0)
                px1, py1 = int(x0 + (x1 - x0) * a1), int(y0 + (y1 - y0) * a1)
                d.line([(px0, py0), (px1, py1)], fill=(239, 68, 68, 245), width=6)

        # Origin & Destination glowing radar pins
        pulse = 1.0 + 0.25 * math.sin(t * 7.0)
        for px, py, name, show_p in [(x0, y0, str(origin)[:20], 1.0), (x1, y1, str(dest)[:20], max(0.0, (prog - 0.75) / 0.25))]:
            if show_p <= 0.02:
                continue
            pr = int(28 * pulse)
            d.ellipse([px - pr, py - pr, px + pr, py + pr], outline=(239, 68, 68, int(140 * show_p)), width=3)
            d.ellipse([px - 11, py - 11, px + 11, py + 11], fill=(239, 68, 68, int(255 * show_p)), outline=(255, 255, 255, 255), width=3)
            nw = int(d.textlength(name, font=f_pin))
            d.rounded_rectangle([px - nw // 2 - 16, py - 62, px + nw // 2 + 16, py - 20],
                                radius=8, fill=(11, 15, 23, int(230 * show_p)), outline=(245, 184, 46, int(220 * show_p)), width=2)
            d.text((px - nw // 2, py - 54), name, font=f_pin, fill=(248, 250, 252, int(255 * show_p)))

        # Center distance callout
        if dist_label and prog > 0.45:
            dp = _ease_out((prog - 0.45) / 0.35)
            mx, my = (x0 + x1) // 2, (y0 + y1) // 2 - 36
            dl = str(dist_label)[:18]
            dw = int(d.textlength(dl, font=f_dist))
            d.rounded_rectangle([mx - dw // 2 - 20, my - 12, mx + dw // 2 + 20, my + f_dist.size + 14],
                                radius=10, fill=(245, 184, 46, int(245 * dp)))
            d.text((mx - dw // 2, my - 4), dl, font=f_dist, fill=(11, 15, 23, int(255 * dp)))

        return Image.alpha_composite(base, ov).convert("RGB")

    import fx as _fx_v96
    return _fx_v96._pipe_frames(_frame, n, W, H, out, style, fps)
