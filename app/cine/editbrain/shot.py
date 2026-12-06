"""v8.0 Editor Brain — ek shot ko frame-by-frame EDIT karke banao.

Har move = camera + parat (layers) + shabd pe hone wali harkat. Move ke saare 'number' (kitna zoom, kis kone se,
kitna tirchha, kis rang ka gola, label kahan) seed + photo ke andar ka subject tay karte hain — fixed layout nahi.

Moves: focus_push, spotlight, mark, cutout_pop, print, collage, compare, year, counter
v8.3 (After Effects / CapCut jaise): text_behind (bada shabd insaan ke PEECHHE), freeze_frame (video ruki + safed
outline + flash), speed_ramp (tez -> bolte shabd pe slow-mo), camera motion blur, jhatke pe chromatic glitch
Accents (kisi bhi move par): naam ka label, saal, ginti, green-screen dhuaan/dhamaka, jhatka (shake)
Entry: drop / slide / tear / flash / whip / none
"""
import math
import random
import subprocess
from pathlib import Path

import numpy as np
import cv2

from . import canvas as C
from . import locate as L
from . import looks as LK


_REMBG = {}
import threading as _th
_RB_LOCK = _th.Lock()


# ------------------------------------------------------------------ source helpers
def imread(path, max_side):
    data = np.fromfile(str(path), np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if img is None:
        from PIL import Image
        img = cv2.cvtColor(np.asarray(Image.open(path).convert("RGB")), cv2.COLOR_RGB2BGR)
    h, w = img.shape[:2]
    s = max_side / max(h, w)
    if s < 1:
        img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    return img


def _dur(path):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                           capture_output=True, text=True, timeout=20)
        return float(r.stdout.strip() or 0)
    except Exception:
        return 0.0


class VideoSrc:
    """Video ko 'cover' size pe frame-by-frame padho (loop agar chhota)."""

    def __init__(self, path, w, h, fps, dur, start=None, wm_crop=False, speed=1.0):
        total = _dur(path)
        speed = max(0.25, min(4.0, float(speed or 1.0)))
        if start is None:
            start = 0.0 if total <= dur + 0.5 else random.uniform(0, max(0.0, total - dur - 0.3))
        need = dur * speed
        loop = ["-stream_loop", "-1"] if total and total < start + need + 0.2 else []
        pre = "crop=iw*0.84:ih*0.84:iw*0.08:ih*0.08," if wm_crop else ""      # v8.3.2: kone ke logo
        spd = f",setpts=PTS/{speed:.3f}" if abs(speed - 1.0) > 0.01 else ""     # v8.3.2: V-Editor speed
        self.w, self.h = int(w) // 2 * 2, int(h) // 2 * 2
        self.p = subprocess.Popen(
            ["ffmpeg", "-nostdin", "-v", "error"] + loop + ["-ss", f"{start:.2f}", "-i", str(path), "-t", f"{need + 0.3:.3f}",
             "-vf", f"{pre}scale={self.w}:{self.h}:force_original_aspect_ratio=increase,crop={self.w}:{self.h}{spd},fps={fps}",
             "-an", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.n = self.w * self.h * 3
        self.last = None

    def next(self):
        buf = self.p.stdout.read(self.n)
        if buf and len(buf) == self.n:
            self.last = np.frombuffer(buf, np.uint8).reshape(self.h, self.w, 3).copy()
        return self.last

    def close(self):
        try:
            self.p.stdout.close(); self.p.kill()
        except Exception:
            pass


# ------------------------------------------------------------------ camera
def cam_matrix(cx, cy, s, W, H):
    return np.float32([[s, 0, W / 2 - s * cx], [0, s, H / 2 - s * cy]])


def clamp_cam(cx, cy, s, sw, sh, W, H):
    hw, hh = W / (2 * s), H / (2 * s)
    cx = min(max(cx, hw), sw - hw) if sw > 2 * hw else sw / 2
    cy = min(max(cy, hh), sh - hh) if sh > 2 * hh else sh / 2
    return cx, cy


def warp(src, M, W, H):
    return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)


def proj_box(box, M):
    x0, y0, x1, y1 = box
    a, b = M[0, 0], M[0, 2]
    c, d = M[1, 1], M[1, 2]
    return (x0 * a + b, y0 * c + d, x1 * a + b, y1 * c + d)


# ------------------------------------------------------------------ grade
_LUTS = {}


def _lut(name):
    if name in _LUTS:
        return _LUTS[name]
    x = np.arange(256, dtype=np.float32) / 255.0
    if name == "warm_doc":
        b, g, r = x ** 1.08 * 0.94, x ** 1.02, np.clip(x ** 0.96 * 1.04, 0, 1)
    elif name == "teal_orange":
        b = np.clip(0.06 + x * 0.98 - 0.08 * x * x, 0, 1); g = x ** 1.0; r = np.clip(x ** 0.92 * 1.03, 0, 1)
    elif name == "faded_film":
        b = 0.07 + x * 0.86; g = 0.06 + x * 0.88; r = 0.08 + x * 0.88
    elif name == "punchy":
        s = 1 / (1 + np.exp(-(x - 0.5) * 7.0)); s = (s - s.min()) / (s.max() - s.min())
        b = g = r = 0.75 * s + 0.25 * x
    elif name == "cold_doc":
        b = np.clip(x ** 0.95 * 1.04, 0, 1); g = x ** 1.0; r = x ** 1.07 * 0.95
    else:
        b = g = r = x
    lut = np.stack([b, g, r], -1)
    lut = (np.clip(lut, 0, 1) * 255).astype(np.uint8).reshape(256, 1, 3)
    _LUTS[name] = lut
    return lut


def saturate(img, k):
    g = cv2.cvtColor(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    return cv2.addWeighted(img, k, g, 1 - k, 0)


def grade(img, name, accent_mask=None):
    if name == "bw_accent":
        g = cv2.cvtColor(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
        g = cv2.LUT(g, _lut("punchy"))
        if accent_mask is None:
            return cv2.addWeighted(g, 0.9, img, 0.1, 0)
        m = accent_mask
        return (img.astype(np.float32) * m + g.astype(np.float32) * (1 - m)).astype(np.uint8)
    out = cv2.LUT(img, _lut(name))
    if name in ("faded_film", "cold_doc"):
        out = saturate(out, 0.78)
    elif name == "punchy":
        out = saturate(out, 1.18)
    elif name == "teal_orange":
        out = saturate(out, 1.08)
    return out


def ellipse_mask(W, H, box, feather=0.35):
    sw, sh = max(8, W // 4), max(8, H // 4)
    m = np.zeros((sh, sw), np.float32)
    x0, y0, x1, y1 = [v / 4 for v in box]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ax, ay = max(4, (x1 - x0) * 0.62), max(4, (y1 - y0) * 0.62)
    cv2.ellipse(m, (int(cx), int(cy)), (int(ax), int(ay)), 0, 0, 360, 1.0, -1)
    m = cv2.GaussianBlur(m, (0, 0), max(2, min(sw, sh) * feather * 0.25))
    return cv2.resize(m, (W, H))[:, :, None]


# ------------------------------------------------------------------ the renderer
class Shot:
    def __init__(self, spec, W, H, fps, dur, look, out, enc_args, extra_vf="", log=None, tool_root=None,
                 pixabay_key=""):
        self.sp = spec
        self.W, self.H, self.fps, self.dur = W, H, fps, dur
        self.look = look
        self.out = out
        self.enc = enc_args
        self.extra_vf = extra_vf
        self.log = log or (lambda m, show=True: print(m))
        self.tool_root = tool_root
        self.pkey = pixabay_key
        self.rng = random.Random(int(spec.get("seed", 1)))
        self.portrait = H > W
        bg, fg, acc = LK.palette(look.get("palette"))
        self.colors = (bg, fg, acc)
        self.acc_bgr = C.hex2bgr(acc)
        self.bg_bgr = C.hex2bgr(bg)
        self.safe_bottom = H * (0.66 if self.portrait else 0.72)      # caption zone se upar hi likhna
        self.n = max(2, int(round(dur * fps)))
        self.focus = float(spec.get("focus_t") if spec.get("focus_t") is not None else min(0.35, dur * 0.18))
        self.focus = min(max(0.08, self.focus), max(0.12, dur * 0.32))
        self.grain = C.grain_frames(W, H, 3, look.get("grain", 6), seed=int(spec.get("seed", 1)))
        self.vig = C.vignette_mask(W, H, look.get("vignette", 0.4))
        self.world = None

    # ---------------- layers
    def world_bg(self):
        if self.world is None:
            self.world = C.texture(self.look.get("world", "dark"), self.W, self.H,
                                   seed=int(self.look.get("seed", 1)) + 11, tint=self.look.get("tint"))
        return self.world

    def label_layer(self, text, size=None):
        size = size or int(self.W * (0.068 if self.portrait else 0.04))
        cols = self.colors
        tc = str(self.sp.get("tag_color") or "")
        if tc.startswith("#") and len(tc) in (4, 7):          # v8.3.2: V-Editor se label ka rang (patti = bg)
            bg_, fg_, acc_ = self.colors
            dark = sum(int(tc[i:i + 2], 16) for i in (1, 3, 5)) < 380 if len(tc) == 7 else False
            cols = (tc, "#ffffff" if dark else "#111111", tc)
        return C.tag(text, self.sp.get("tag_style") or self.look.get("tag_style", "box"),
                     self.sp.get("tag_font") or self.look.get("tag_font", "ArchivoBlack-Regular.ttf"),
                     size, cols, seed=int(self.sp.get("seed", 1)) + 3)

    def big_text(self, text, size, fill="#ffffff"):
        text = C.safe_text(text)
        if not text:
            return None
        return C.text_layer(text, self.look.get("big_font", "Anton-Regular.ttf"), size, fill=fill,
                            stroke=max(2, size // 22), stroke_fill="#000000")

    # ---------------- main
    def render(self):
        sp = self.sp
        move = sp.get("move", "focus_push")
        kind = sp.get("kind", "image")
        W, H = self.W, self.H
        self.vsrc = None
        if kind == "video":
            _mv0 = sp.get("move")
            _sd = self.dur
            if _mv0 == "speed_ramp":                       # pehle 2x tez (zyada footage chahiye), phir 0.5x
                _sd = self.focus * 2 + max(0.0, self.dur - self.focus) * 0.5 + 0.4
            elif _mv0 == "freeze_frame":
                _sd = self.focus + 0.5
            self.vsrc = VideoSrc(sp["path"], int(W * 1.18), int(H * 1.18), self.fps, _sd, sp.get("ss"),
                                 wm_crop=bool(sp.get("wm_crop")), speed=float(sp.get("speed") or 1.0))
            first = self.vsrc.next()
            if first is None:
                raise RuntimeError("video frame nahi mila")
            self.src = first
        else:
            self.src = imread(sp["path"], int(max(W, H) * 2.0))
        sh, sw = self.src.shape[:2]
        loc = L.locate(self.src, sp.get("subject", ""), sp.get("who", ""), key=(sp["path"], sp.get("subject", "")))
        self.box = loc["box"]
        self.loc_kind = loc["kind"]
        self.s_cov = min(W / sw, H / sh) if str(sp.get("fit_mode") or "") == "fit" else max(W / sw, H / sh)  # v8.9.2: V-Editor Fit/Fill
        self._setup_move(move)
        self.ov = None
        imp = sp.get("impact")
        if imp and imp != "none" and sp.get("gs_path"):
            try:
                from . import gsfx
                ow = int(W * (0.9 if imp == "explosion" else 1.0)); oh = int(H * (0.6 if imp == "explosion" else 1.0))
                self.ov = (gsfx.Overlay(sp["gs_path"], ow, oh, self.fps), ow, oh)
            except Exception as e:
                self.log(f"   (green screen overlay skip: {str(e)[:60]})", show=True)
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
               "-r", str(self.fps), "-i", "-"]
        vf = "setsar=1" + (self.extra_vf or "")
        cmd += ["-vf", vf, "-an", "-frames:v", str(self.n)] + list(self.enc) + [str(self.out)]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            for i in range(self.n):
                t = i / self.fps
                if self.vsrc is not None and i > 0:
                    self._advance(i, t)
                frame = self.frame(t, i)
                p.stdin.write(np.ascontiguousarray(frame).tobytes())
            p.stdin.close()
            err = p.stderr.read().decode("utf-8", "ignore")
            rc = p.wait(timeout=120)
            if rc != 0:
                raise RuntimeError(f"ffmpeg encode fail: {err[-200:]}")
        finally:
            if self.vsrc is not None:
                self.vsrc.close()
            if self.ov:
                self.ov[0].close()
        return str(self.out)

    # ---------------- move setup (sab 'number' yahan seed + subject se)
    def _setup_move(self, move):
        W, H = self.W, self.H
        sh, sw = self.src.shape[:2]
        x0, y0, x1, y1 = self.box
        bw, bh = max(8, x1 - x0), max(8, y1 - y0)
        bcx, bcy = (x0 + x1) / 2, (y0 + y1) / 2
        r = self.rng
        self.move = move
        s0 = self.s_cov * r.uniform(1.0, 1.06)
        s_fit = min(W * r.uniform(0.55, 0.78) / bw, H * r.uniform(0.38, 0.55) / bh)
        s1 = min(max(s_fit, s0 * 1.12), self.s_cov * r.uniform(1.7, 2.4))
        start_c = (sw / 2 * 0.5 + bcx * 0.5, sh / 2 * 0.6 + bcy * 0.4)
        if move in ("mark", "counter", "year", "spotlight"):
            s1 = min(s1, s0 * r.uniform(1.10, 1.30))
        if r.random() < 0.3 and move in ("focus_push",):                    # kabhi ulta: paas se door (reveal)
            self.cam_a, self.cam_b = ((bcx, bcy), s1), (start_c, s0)
        else:
            self.cam_a, self.cam_b = (start_c, s0), ((bcx, bcy), s1)
        self.move_len = r.uniform(0.55, 0.95)
        self.move_start = max(0.0, self.focus - r.uniform(0.05, 0.25))
        self.drift = r.uniform(0.02, 0.06) * r.choice([-1, 1])
        # v8.3.2: easing graph (look se, ya V-Editor keyframe se) + V-Editor ke keyframe
        from . import motion as _MO
        sp_ = self.sp
        self.ease_fn = _MO.get(sp_.get("kf_ease") or self.look.get("ease") or r.choice(["cubic", "quart", "expo", "ease"]))
        if sp_.get("kf_no_zoom"):
            self.cam_a = self.cam_b = ((bcx, bcy), s0)
            self.drift = 0.0
        if sp_.get("kf_zoom_from") not in (None, "") or sp_.get("kf_zoom_to") not in (None, ""):
            try:
                zf = float(sp_.get("kf_zoom_from") or 1.0); zt = float(sp_.get("kf_zoom_to") or zf)
                px = float(sp_.get("kf_pan_x") if sp_.get("kf_pan_x") not in (None, "") else 0.5)
                py = float(sp_.get("kf_pan_y") if sp_.get("kf_pan_y") not in (None, "") else 0.5)
                c_ = (sw * max(0.0, min(1.0, px)), sh * max(0.0, min(1.0, py)))
                self.cam_a, self.cam_b = (c_, self.s_cov * max(1.0, zf)), (c_, self.s_cov * max(1.0, zt))
                self.move_start, self.move_len, self.drift = 0.0, max(0.4, self.dur * 0.95), 0.0
            except Exception:
                pass
        # print / collage / compare ka geometry
        self.tilt = r.uniform(-1, 1) * float(self.look.get("tilt", 3.0))
        self.entry = self.sp.get("entry") or self.look.get("entry", "drop")
        if move in ("print", "collage", "compare"):
            self._prep_prints()
        if move == "cutout_pop":
            self._prep_cutout()
        if move == "text_behind":
            try:                                              # v8.9: text_behind HAR jagah default band (allow_text_behind)
                import v89_guard as _v89
                if not _v89.sw("allow_text_behind", None, "nahi"):
                    self.move = move = "focus_push"
            except Exception:
                self.move = move = "focus_push"
        if move == "text_behind":
            if self.vsrc is not None or not self._big_word():
                self.move = "focus_push"
            else:
                self.move_len = r.uniform(0.9, 1.4)          # dheema push – shabd padhne ka samay
                (ca, sa), (cb, sb) = self.cam_a, self.cam_b   # kam zoom: peechhe ki jagah dikhe (shabd wahin)
                self.cam_b = (cb, min(sb, sa * 1.07))
                self._prep_cutout()
                if self.move == "text_behind" and self.cut is None:
                    self.move = "focus_push"
        if move in ("freeze_frame", "speed_ramp") and self.vsrc is None:
            self.move = "focus_push"
        if self.move == "freeze_frame":
            self.move_start = self.focus
            self.move_len = 0.45
            self._fcut = None
            self._frozen = False
        if self.move == "speed_ramp":
            self.move_start = self.focus
            self.move_len = r.uniform(0.6, 0.9)

    # ---------------- prints (photo ko chhapa hua kagaz banao)
    def _print_card(self, img, max_w, max_h, border=0.035):
        h, w = img.shape[:2]
        s = min(max_w / w, max_h / h)
        im = cv2.resize(img, (max(2, int(w * s)), max(2, int(h * s))), interpolation=cv2.INTER_AREA)
        pad = int(max(im.shape[:2]) * border)
        card = np.full((im.shape[0] + pad * 2, im.shape[1] + pad * 2, 4), 255, np.uint8)
        card[:, :, :3] = (238, 240, 242)
        card[pad:pad + im.shape[0], pad:pad + im.shape[1], :3] = im
        return card, pad, s

    def _prep_prints(self):
        W, H = self.W, self.H
        r = self.rng
        mw = W * (0.86 if self.portrait else 0.62)
        mh = (self.safe_bottom - H * 0.08) * (0.92 if self.portrait else 0.9)
        self.print_geom = {"mw": mw, "mh": mh}
        self.stack = []
        if self.move == "collage":
            items = self.sp.get("stack") or []
            total = int(self.sp.get("stack_total") or (len(items) + 1))
            pos = self._collage_layout(total)
            self.collage_pos = pos
            for k, it in enumerate(items[-(len(pos) - 1):]):
                try:
                    img = imread(it, 1400)
                    px, py, pw, ang = pos[k]
                    card, _, _ = self._print_card(img, pw, H * (0.36 if self.portrait else 0.55))
                    card = C.rotate_rgba(card, ang)
                    self.stack.append((card, px, py))
                except Exception:
                    continue
        if self.move == "compare" and self.sp.get("stack"):
            try:
                self.other = imread(self.sp["stack"][-1], 1600)
            except Exception:
                self.other = None

    def _collage_layout(self, total):
        """Line ke saare subjects ek hi canvas par — jagah seed se (har line/video alag)."""
        W, H = self.W, self.H
        r = random.Random(int(self.sp.get("line_seed", self.sp.get("seed", 1))))
        top, bot = H * 0.08, self.safe_bottom
        n = max(2, min(5, total))
        cols = 2 if (self.portrait or n <= 4) else 3
        rows = math.ceil(n / cols)
        cw, ch = W / cols, (bot - top) / rows
        cells = [(c, rr) for rr in range(rows) for c in range(cols)]
        r.shuffle(cells)
        out = []
        for k in range(n):
            c, rr = cells[k % len(cells)]
            pw = cw * r.uniform(0.80, 0.95)
            px = c * cw + cw / 2 + r.uniform(-0.06, 0.06) * cw
            py = top + rr * ch + ch / 2 + r.uniform(-0.06, 0.06) * ch
            out.append((px, py, pw, r.uniform(-7, 7)))
        return out

    # ---------------- cutout (insaan ko photo se alag)
    def _cut_mask(self, img):
        """rembg se insaan/subject ka mask (img ke size ka) ya None."""
        from rembg import remove, new_session
        from PIL import Image
        sh, sw = img.shape[:2]
        s = 900 / max(sh, sw)
        small = cv2.resize(img, (int(sw * s), int(sh * s))) if s < 1 else img
        pil = Image.fromarray(cv2.cvtColor(small, cv2.COLOR_BGR2RGB))
        names = (["u2net_human_seg", "u2net"] if L.looks_like_person(self.sp.get("subject"), self.sp.get("who"))
                 else ["u2net"])
        for nm in names:
            with _RB_LOCK:
                if nm not in _REMBG:
                    _REMBG[nm] = new_session(nm)
                al = np.asarray(remove(pil, session=_REMBG[nm]))[:, :, 3]
            frac = (al > 128).mean()
            if 0.03 <= frac <= 0.85:
                return cv2.resize(al, (sw, sh), interpolation=cv2.INTER_LINEAR)
        return None

    def _big_word(self):
        w = str(self.sp.get("big_word") or self.sp.get("label") or self.sp.get("year") or "").strip()
        return C.safe_text(w)[:16] if w else ""

    # ---------------- v8.3: video ko aage badhao (freeze / speed ramp / normal)
    def _advance(self, i, t):
        mv = self.move
        if mv == "freeze_frame" and t >= self.focus:
            if not self._frozen:
                self._frozen = True
                try:                                     # ruki hui tasveer me subject dobara dhoondho + mask
                    loc = L.locate(self.src, self.sp.get("subject", ""), self.sp.get("who", ""),
                                   key=(self.sp["path"], "freeze", i))
                    self.box = loc["box"]
                    x0, y0, x1, y1 = self.box
                    self.cam_b = (((x0 + x1) / 2, (y0 + y1) / 2), self.cam_b[1])
                    self._fcut = self._cut_mask(self.src)
                except Exception as e:
                    self.log(f"   (freeze cutout skip: {str(e)[:60]})", show=False)
                    self._fcut = None
            return
        if mv == "speed_ramp":
            if t < self.focus:
                a = self.vsrc.next(); b = self.vsrc.next()
                if a is not None and b is not None:
                    self.src = cv2.addWeighted(a, 0.5, b, 0.5, 0)      # 2x tez + asli motion blur
                elif b is not None or a is not None:
                    self.src = b if b is not None else a
            elif i % 2 == 0:
                fr = self.vsrc.next()
                if fr is not None:
                    self.src = fr
            return
        fr = self.vsrc.next()
        if fr is not None:
            self.src = fr

    def _prep_cutout(self):
        self.cut = None
        try:
            from rembg import remove, new_session
            from PIL import Image
            sh, sw = self.src.shape[:2]
            s = 900 / max(sh, sw)
            small = cv2.resize(self.src, (int(sw * s), int(sh * s))) if s < 1 else self.src
            pil = Image.fromarray(cv2.cvtColor(small, cv2.COLOR_BGR2RGB))
            names = (["u2net_human_seg", "u2net"] if L.looks_like_person(self.sp.get("subject"), self.sp.get("who"))
                     else ["u2net"])
            a = None
            for nm in names:
                with _RB_LOCK:                           # ek hi baar model load (shots ek saath bante hain)
                    if nm not in _REMBG:
                        _REMBG[nm] = new_session(nm)
                    al = np.asarray(remove(pil, session=_REMBG[nm]))[:, :, 3]
                frac = (al > 128).mean()
                if 0.03 <= frac <= 0.85:
                    a = al
                    break
            if a is None:
                raise RuntimeError("cutout saaf nahi")
            self.cut = cv2.resize(a, (sw, sh), interpolation=cv2.INTER_LINEAR)
            self.blur = cv2.GaussianBlur(self.src, (0, 0), max(6, self.src.shape[1] / 90))
        except Exception as e:
            self.log(f"   (cutout skip -> spotlight: {str(e)[:60]})", show=False)
            self.move = "spotlight"
            self.cut = None

    # ---------------- per-frame
    def camera(self, t):
        (ca, sa), (cb, sb) = self.cam_a, self.cam_b
        p = getattr(self, "ease_fn", C.ease_in_out)(C.prog(t, self.move_start, self.move_len))
        cx = ca[0] + (cb[0] - ca[0]) * p
        cy = ca[1] + (cb[1] - ca[1]) * p
        s = sa + (sb - sa) * p
        s *= 1 + self.drift * (t / max(self.dur, 0.5))
        sh, sw = self.src.shape[:2]
        s = max(s, self.s_cov)
        cx, cy = clamp_cam(cx, cy, s, sw, sh, self.W, self.H)
        return cam_matrix(cx, cy, s, self.W, self.H)

    def frame(self, t, i):
        W, H = self.W, self.H
        mv = self.move
        accent_mask = None
        if mv in ("print", "collage", "compare"):
            fr = self._frame_print(t) if mv == "print" else (self._frame_collage(t) if mv == "collage" else self._frame_compare(t))
            sbox = getattr(self, "_last_box", None)
        else:
            M = self.camera(t)
            fr = warp(self.src, M, W, H)
            sbox = proj_box(self.box, M)
            fr = self._motion_blur(fr, M)
            if mv == "text_behind" and getattr(self, "cut", None) is not None:
                fr = self._text_behind_frame(t, M, fr, sbox)
            elif mv == "freeze_frame":
                fr = self._freeze_frame(t, M, fr)
            elif mv == "cutout_pop" and self.cut is not None:
                fr = self._cutout_frame(t, M, fr)
            elif mv == "spotlight":
                p = C.ease_out(C.prog(t, self.focus, 0.45))
                if p > 0:
                    m = ellipse_mask(W, H, sbox)
                    dark = (saturate(fr, 0.15).astype(np.float32) * 0.42)
                    fr = (fr.astype(np.float32) * (1 - (1 - m) * p) + dark * (1 - m) * p).astype(np.uint8)
            if self.look.get("grade") == "bw_accent":
                accent_mask = ellipse_mask(W, H, sbox, 0.5)
        fr = grade(fr, self.look.get("grade", "warm_doc"), accent_mask)
        if self.sp.get("fx"):                         # v8.3.2 FX library (label/tag se PEHLE – text saaf rahe)
            from . import fxlib as _FXL
            if not hasattr(self, "_fxc"):
                self._fxc = {"W": W, "H": H, "seed": int(self.sp.get("seed") or 0) % 100000, "focus": self.focus,
                             "box": sbox}
            self._fxc["box"] = sbox
            fr = _FXL.apply(self.sp["fx"], fr, t, self.dur, self._fxc)
        fr = self._accents(fr, t, sbox)
        fr = self._impact(fr, t, sbox)
        fr = self._entry(fr, t)
        if not hasattr(self, "_vig_u8"):
            self._vig_u8 = np.repeat((self.vig * 255).astype(np.uint8), 3, axis=2)
            self._grain_i16 = [g.astype(np.int16)[:, :, 0] for g in self.grain]
        fr = cv2.multiply(fr, self._vig_u8, scale=1 / 255.0)
        g = self._grain_i16[i % len(self._grain_i16)]
        f = fr.astype(np.int16) + g[:, :, None]
        return np.clip(f, 0, 255).astype(np.uint8)

    # ---------------- v8.3 pro moves
    def _motion_blur(self, fr, M):
        """Camera tez chale to pichhle frame se halka mel = asli camera jaisa motion blur (After Effects jaisa)."""
        prev = getattr(self, "_mb_prev", None)
        self._mb_prev = (M.copy(), fr)
        if prev is None or str(self.sp.get("motion_blur", "1")) == "0":
            return fr
        pm, pf = prev
        d = abs(float(M[0, 2] - pm[0, 2])) + abs(float(M[1, 2] - pm[1, 2])) + abs(float(M[0, 0] - pm[0, 0])) * self.W
        if d < self.W * 0.004:
            return fr
        k = min(0.45, d / (self.W * 0.04))
        return cv2.addWeighted(fr, 1 - k, pf, k, 0)

    def _text_behind_frame(self, t, M, fr, sbox):
        W, H = self.W, self.H
        p = C.ease_back(C.prog(t, self.focus, 0.5))
        if p <= 0:
            return fr
        if not hasattr(self, "_tb_lay"):
            word = self._big_word().upper()
            size = int(W * (0.24 if self.portrait else 0.15))
            lay = C.text_layer(word, self.look.get("big_font", "Anton-Regular.ttf"), size, fill="#ffffff",
                               stroke=0)
            if lay is not None and lay.shape[1] > W * 0.94:
                lay = C.scale_rgba(lay, W * 0.94 / lay.shape[1])
            self._tb_lay = lay
            self._tb_col = np.array(self.acc_bgr, np.float32)
        lay = self._tb_lay
        if lay is None:
            return fr
        a = warp(self.cut, M, W, H).astype(np.float32) / 255.0
        if not hasattr(self, "_tb_y"):
            # shabd wahan jahan peechhe ki jagah sabse zyada khaali ho (insaan ke sir ke aas-paas) – warna aage
            lh, lw = lay.shape[0], lay.shape[1]
            xa, xb = int(max(0, W / 2 - lw / 2)), int(min(W, W / 2 + lw / 2))
            best = None
            for y in np.linspace(H * 0.06, max(H * 0.06, self.safe_bottom - lh), 14):
                cov = float(a[int(y):int(y) + lh, xa:xb].mean()) if lh > 0 else 1.0
                # thoda insaan ke peechhe (0.15-0.5 dhaka) sabse sundar; bilkul dhaka (>0.6) nahi
                score = abs(cov - 0.3) + (1.0 if cov > 0.6 else 0.0) + (y / H) * 0.15
                if best is None or score < best[0]:
                    best = (score, y, cov)
            self._tb_y = best[1] if best else H * 0.1
            self._tb_front = (best is None) or best[2] > 0.6
        ty = self._tb_y
        sc = max(0.05, min(1.0, 0.85 + 0.15 * p))
        v = C.scale_rgba(lay, sc)
        base = fr.copy()
        C.over(base, v, W / 2 - v.shape[1] / 2, ty + (1 - min(1.0, p)) * H * 0.04, min(1.0, max(0.0, p)))
        if self._tb_front:
            return base
        a3 = a[:, :, None]
        return np.clip(base.astype(np.float32) * (1 - a3) + fr.astype(np.float32) * a3, 0, 255).astype(np.uint8)

    def _freeze_frame(self, t, M, fr):
        if t < self.focus:
            return fr
        W, H = self.W, self.H
        p = C.ease_out(C.prog(t, self.focus, 0.35))
        fl = 1 - C.prog(t, self.focus, 0.16)              # shutter flash
        cut = getattr(self, "_fcut", None)
        out = fr.astype(np.float32)
        if cut is not None:
            a = warp(cut, M, W, H).astype(np.float32) / 255.0
            g = saturate(fr, 0.1).astype(np.float32) * 0.55
            a3 = a[:, :, None]
            out = out * (a3 + (1 - a3) * (1 - p)) + g * (1 - a3) * p
            if not hasattr(self, "_fk"):
                self._fk = np.ones((max(3, W // 180) * 2 + 1,) * 2, np.uint8)
            m8 = (a > 0.5).astype(np.uint8)
            ring = (cv2.dilate(m8, self._fk) - m8).astype(np.float32)[:, :, None] * p
            out = out * (1 - ring) + 255.0 * ring
        if fl > 0:
            out = out * (1 - 0.7 * fl) + 255.0 * 0.7 * fl
        return np.clip(out, 0, 255).astype(np.uint8)

    def _chroma(self, fr, t):
        """Jhatke wale shabd pe RGB split + glitch line (CapCut 'impact' jaisa)."""
        p = C.prog(t, self.focus, 0.28)
        if not (0 < p < 1):
            return fr
        k = int((1 - p) * self.W * 0.012) + 1
        b, g, r = cv2.split(fr)
        b = np.roll(b, -k, axis=1); r = np.roll(r, k, axis=1)
        out = cv2.merge([b, g, r])
        if p < 0.5:
            rr = random.Random(int(self.sp.get("seed", 1)) + int(t * 100))
            for _ in range(3):
                y = rr.randrange(0, self.H - 8); h = rr.randrange(4, max(5, self.H // 40))
                out[y:y + h] = np.roll(out[y:y + h], rr.randrange(-k * 4, k * 4 + 1), axis=1)
        return out

    def _cutout_frame(self, t, M, fr):
        W, H = self.W, self.H
        p = C.ease_out(C.prog(t, self.focus - 0.1, 0.5))
        bg = warp(self.blur, M, W, H)
        bg = (bg.astype(np.float32) * (1 - 0.45 * p)).astype(np.uint8)
        base = cv2.addWeighted(fr, 1 - p, bg, p, 0)
        a = warp(self.cut, M, W, H).astype(np.float32) / 255.0
        sc = 1 + 0.07 * C.ease_back(C.prog(t, self.focus - 0.1, 0.55))
        if sc > 1.001:
            Mz = cv2.getRotationMatrix2D((W / 2, H * 0.62), 0, sc)
            Mz[1, 2] -= H * 0.015 * p
            person = cv2.warpAffine(fr, Mz, (W, H), borderMode=cv2.BORDER_REFLECT101)
            a = cv2.warpAffine(a, Mz, (W, H))
        else:
            person = fr
        if p > 0:
            sh_ = cv2.GaussianBlur(a, (0, 0), 14)
            shifted = np.zeros_like(sh_)
            dx, dy = int(W * 0.012), int(H * 0.012)
            shifted[dy:, dx:] = sh_[:-dy or None, :-dx or None]
            base = (base.astype(np.float32) * (1 - 0.55 * p * shifted[:, :, None])).astype(np.uint8)
            rim = cv2.GaussianBlur(a, (0, 0), 3) - cv2.GaussianBlur(a, (0, 0), 1.2)
            rim = np.clip(rim * 2.5, 0, 1)[:, :, None] * p * 0.8
        a3 = a[:, :, None]
        out = base.astype(np.float32) * (1 - a3) + person.astype(np.float32) * a3
        if p > 0:
            out = out * (1 - rim) + np.array(self.acc_bgr, np.float32)[None, None, :] * rim
        return np.clip(out, 0, 255).astype(np.uint8)

    def _place_card(self, canvas, card, cx, cy, scale=1.0, alpha=1.0, shadow=True):
        c = C.scale_rgba(card, scale)
        x, y = cx - c.shape[1] / 2, cy - c.shape[0] / 2
        if shadow:
            if not hasattr(self, "_shd_cache"):
                self._shd_cache = {}
            k = id(card)
            if k not in self._shd_cache:                 # parchhai ek hi baar (har frame blur mehenga tha)
                self._shd_cache[k] = C.shadow_of(card, blur=max(6, int(self.W * 0.012)), strength=0.6)
            shd0, pad0 = self._shd_cache[k]
            shd = C.scale_rgba(shd0, scale)
            pad = pad0 * scale
            C.over(canvas, shd, x - pad + self.W * 0.01, y - pad + self.H * 0.012, alpha)
        C.over(canvas, c, x, y, alpha)
        return (x, y, x + c.shape[1], y + c.shape[0])

    def _frame_print(self, t):
        W, H = self.W, self.H
        g = self.print_geom
        canvas = self.world_bg().copy()
        img = self.src if self.vsrc is None else self.src
        if not hasattr(self, "_card") or self.vsrc is not None:
            card, pad, s = self._print_card(img, g["mw"], g["mh"])
            self._card_rot = C.rotate_rgba(card, self.tilt)
            self._card_meta = (pad, s, card.shape[1], card.shape[0])
            self._card = True
        cx = W / 2 + self.rng.uniform(-0.01, 0.01) * W if not hasattr(self, "_pcx") else self._pcx
        self._pcx = cx
        cy = H * 0.08 + (self.safe_bottom - H * 0.08) / 2
        e = C.prog(t, 0, 0.45)
        sc = 1.0 + 0.10 * (1 - C.ease_out(e)) if self.entry in ("drop", "none", "flash") else 1.0
        dx = (1 - C.ease_out(e)) * W * (1.1 if self.entry in ("slide", "whip") else 0)
        drift = 1 + 0.035 * (t / max(self.dur, 0.5))
        bb = self._place_card(canvas, self._card_rot, cx + dx, cy, sc * drift, 1.0)
        pad, s, cw, ch = self._card_meta
        k = sc * drift
        ccx, ccy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
        ox, oy = ccx - cw * k / 2, ccy - ch * k / 2
        x0, y0, x1, y1 = self.box
        self._last_box = (ox + (pad + x0 * s) * k, oy + (pad + y0 * s) * k,
                          ox + (pad + x1 * s) * k, oy + (pad + y1 * s) * k)
        if self.look.get("world") in ("paper", "desk", "news") and e >= 1:
            self._tape(canvas, bb)
        return canvas

    def _tape(self, canvas, bb):
        if not hasattr(self, "_tapes"):
            r = random.Random(int(self.sp.get("seed", 1)) + 5)
            col = C.hex2bgr(r.choice(["#e8d9a0", "#f2efe6", "#d6c27a"]))
            self._tapes = []
            for (fx, fy) in r.sample([(0, 0), (1, 0), (0, 1), (1, 1)], 2):
                w, h = int(self.W * 0.16), int(self.W * 0.045)
                im = np.zeros((h, w, 4), np.uint8)
                im[:, :, :3] = col
                im[:, :, 3] = 170
                self._tapes.append((C.rotate_rgba(im, r.uniform(25, 50) * (1 if fx == fy else -1)), fx, fy))
        for im, fx, fy in self._tapes:
            x = bb[0] if fx == 0 else bb[2]
            y = bb[1] if fy == 0 else bb[3]
            C.over(canvas, im, x - im.shape[1] / 2, y - im.shape[0] / 2, 1.0)

    def _frame_collage(self, t):
        W, H = self.W, self.H
        canvas = self.world_bg().copy()
        drift = 1 + 0.025 * (t / max(self.dur, 0.5))
        for card, px, py in self.stack:
            self._place_card(canvas, card, px, py, drift * 0.98, 1.0)
        k = min(len(self.stack), len(self.collage_pos) - 1)
        px, py, pw, ang = self.collage_pos[k]
        if not hasattr(self, "_ccard"):
            card, pad, s = self._print_card(self.src, pw, H * (0.36 if self.portrait else 0.55))
            self._ccard = C.rotate_rgba(card, ang)
            self._cmeta = (pad, s)
        e = C.ease_back(C.prog(t, 0.0, 0.5))
        sc = (1.25 - 0.25 * e) * drift
        alpha = C.clamp(C.prog(t, 0, 0.15) * 1.0)
        bb = self._place_card(canvas, self._ccard, px, py - (1 - e) * H * 0.04, sc, alpha)
        self._last_box = bb
        return canvas

    def _frame_compare(self, t):
        W, H = self.W, self.H
        other = getattr(self, "other", None)
        canvas = self.world_bg().copy()
        if other is None:
            return self._frame_print(t)
        if self.portrait:
            ra = (0, 0, W, H * 0.5); rb = (0, H * 0.5, W, H)
        else:
            ra = (0, 0, W * 0.5, H); rb = (W * 0.5, 0, W, H)

        def fill(img, rect, z):
            x0, y0, x1, y1 = [int(v) for v in rect]
            rw, rh = x1 - x0, y1 - y0
            h, w = img.shape[:2]
            s = max(rw / w, rh / h) * z
            M = cam_matrix(w / 2, h / 2, s, rw, rh)
            return warp(img, M, rw, rh), (x0, y0)
        za = 1.0 + 0.04 * (t / max(self.dur, 0.5))
        a, (ax, ay) = fill(other, ra, za)
        canvas[ay:ay + a.shape[0], ax:ax + a.shape[1]] = a
        e = C.ease_out(C.prog(t, 0.0, 0.45))
        b, (bx, by) = fill(self.src, rb, 1.06 - 0.04 * e)
        off = int((1 - e) * (H * 0.5 if self.portrait else W * 0.5))
        if self.portrait:
            y = by + off
            hh = min(b.shape[0], H - y)
            if hh > 0:
                canvas[y:y + hh, bx:bx + b.shape[1]] = b[:hh]
            cv2.line(canvas, (0, int(H * 0.5)), (W, int(H * 0.5)), self.acc_bgr, max(4, W // 160), cv2.LINE_AA)
        else:
            x = bx + off
            ww = min(b.shape[1], W - x)
            if ww > 0:
                canvas[by:by + b.shape[0], x:x + ww] = b[:, :ww]
            cv2.line(canvas, (int(W * 0.5), 0), (int(W * 0.5), H), self.acc_bgr, max(4, W // 160), cv2.LINE_AA)
        if self.sp.get("vs"):
            p = C.ease_back(C.prog(t, self.focus, 0.4))
            if p > 0:
                if not hasattr(self, "_vs"):
                    self._vs = self.big_text("VS", int(W * (0.12 if self.portrait else 0.07)), "#ffffff")
                if self._vs is not None:
                    v = C.scale_rgba(self._vs, max(0.05, p))
                    cv2.circle(canvas, (W // 2, H // 2), int(max(v.shape[:2]) * 0.62), self.acc_bgr, -1, cv2.LINE_AA)
                    C.over(canvas, v, W / 2 - v.shape[1] / 2, H / 2 - v.shape[0] / 2)
        self._last_box = rb
        return canvas

    # ---------------- accents: label / mark / year / counter
    def _accents(self, fr, t, sbox):
        W, H = self.W, self.H
        sp = self.sp
        mv = self.move
        # v8.8: khali pahaad/space par hawa me peela marker BAND (sirf jab label/year text ho)
        if (mv == "mark" or sp.get("mark")) and (sp.get("label") or sp.get("year")):
            p = C.prog(t, self.focus, 0.55)
            if p > 0 and sbox:
                self._draw_mark(fr, sbox, p)
        lab = sp.get("label")
        if lab and not (sp.get("year") and str(lab).strip() == str(sp.get("year")).strip()):
            p = C.ease_out(C.prog(t, self.focus + 0.12, 0.35))
            if p > 0:
                if not hasattr(self, "_lab"):
                    self._lab = self.label_layer(lab)
                if self._lab is not None:
                    lw, lh = self._lab.shape[1], self._lab.shape[0]
                    if not hasattr(self, "_lab_xy"):
                        # v8.3.2 FIX: jagah EK BAAR tay (pehle har frame random -> label zigzag hilta tha)
                        x0, y0, x1, y1 = sbox or (W * 0.2, H * 0.2, W * 0.8, H * 0.5)
                        off = self.rng_fixed("lab_dx", -0.06, 0.06) * W
                        lx = min(max(W * 0.04, (x0 + x1) / 2 - lw / 2 + off), W * 0.96 - lw)
                        ly = y1 + H * 0.015
                        if ly + lh > self.safe_bottom:
                            ly = max(H * 0.06, y0 - lh - H * 0.015)
                        if ly + lh > self.safe_bottom:
                            ly = self.safe_bottom - lh
                        top_busy = self.sp.get("year") or self.sp.get("number")
                        if top_busy and ly < H * 0.30:          # saal / ginti upar hai -> label neeche
                            ly = min(self.safe_bottom - lh, H * 0.62)
                        self._lab_xy = (lx, ly, -W * 0.12 if (x0 + x1) / 2 > W / 2 else W * 0.12)
                    lx, ly, dx = self._lab_xy
                    # v8.5: V-Editor direct on-canvas drag position override (text_x, text_y in 0..1)
                    if sp.get("text_x") is not None:
                        lx = min(max(W * 0.02, float(sp["text_x"]) * W - lw / 2), W * 0.98 - lw)
                    if sp.get("text_y") is not None:
                        ly = min(max(H * 0.04, float(sp["text_y"]) * H - lh / 2), H * 0.85 - lh)
                    C.over(fr, self._lab, lx + (1 - p) * dx, ly, p)
        yr = sp.get("year")
        if yr and mv in ("year",) or (yr and sp.get("show_year")):
            p = C.prog(t, self.focus, 0.35)
            if p > 0:
                if not hasattr(self, "_yr"):
                    self._yr = self.big_text(str(yr), int(W * (0.22 if self.portrait else 0.13)), "#ffffff")
                if self._yr is not None:
                    sc = 1.0 + 0.6 * (1 - C.ease_out(p))
                    y = self.rng_fixed("yr_y", H * 0.17, H * 0.25)   # v8.3.2: hook title (upar) se takkar nahi
                    v = C.scale_rgba(self._yr, sc)
                    C.over(fr, v, W / 2 - v.shape[1] / 2, y + self._yr.shape[0] / 2 - v.shape[0] / 2, C.clamp(p * 3))
                    if p >= 1:
                        uy = int(y + self._yr.shape[0] * 0.98)
                        ul = C.prog(t, self.focus + 0.35, 0.3)
                        w2 = int(self._yr.shape[1] * 0.42 * ul)
                        cv2.line(fr, (W // 2 - w2, uy), (W // 2 + w2, uy), self.acc_bgr, max(4, W // 140), cv2.LINE_AA)
        num = sp.get("number")
        if num and (mv == "counter" or sp.get("show_number")):
            p = C.prog(t, self.focus, min(0.75, max(0.32, self.dur * 0.42)))
            if p > 0:
                v0, v1 = float(num.get("from") or 0), float(num.get("to") or 0)
                v = v0 + (v1 - v0) * C.ease_out(p)
                dec = 1 if (abs(v1) < 100 and abs(v1 - int(v1)) > 0.01) else 0
                txt = f"{num.get('prefix', '')}{v:,.{dec}f}" + (f" {num.get('unit')}" if num.get("unit") and num.get("unit") != "%" else (num.get("unit") or ""))
                lay = C.text_layer(txt, self.look.get("big_font", "Anton-Regular.ttf"),
                                   int(W * (0.13 if self.portrait else 0.1)), fill="#ffffff", stroke=max(3, W // 200),
                                   stroke_fill="#000000")
                y = self.rng_fixed("num_y", H * 0.18, H * 0.30)
                bgp = 0.62 * C.clamp(p * 4)
                x0 = int(W / 2 - lay.shape[1] / 2 - W * 0.03); x1 = int(W / 2 + lay.shape[1] / 2 + W * 0.03)
                y0 = int(y - H * 0.01); y1 = int(y + lay.shape[0] + H * 0.01)
                roi = fr[max(0, y0):y1, max(0, x0):x1]
                if roi.size:
                    fr[max(0, y0):y1, max(0, x0):x1] = (roi * (1 - bgp)).astype(np.uint8)
                    cv2.rectangle(fr, (x0, y1 - max(4, H // 300)), (x1, y1), self.acc_bgr, -1)
                C.over(fr, lay, W / 2 - lay.shape[1] / 2, y, C.clamp(p * 4))
        return fr

    def rng_fixed(self, key, lo, hi):
        if not hasattr(self, "_fixed"):
            self._fixed = {}
        if key not in self._fixed:
            self._fixed[key] = self.rng.uniform(lo, hi)
        return self._fixed[key]

    def _draw_mark(self, fr, sbox, p):
        style = self.sp.get("mark_style") or self.look.get("mark", "circle")
        x0, y0, x1, y1 = sbox
        th = max(4, int(self.W / 150))
        if not hasattr(self, "_mark_pts"):
            r = random.Random(int(self.sp.get("seed", 1)) + 9)
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            rx, ry = (x1 - x0) * 0.58, (y1 - y0) * 0.58
            rx, ry = max(rx, self.W * 0.08), max(ry, self.W * 0.08)
            self._mark_pts = C.rough_ellipse_pts(cx, cy, rx, ry, r)
            self._mark_box = (x0, y0, x1, y1)
        if style in ("marker", "underline", "circle", "ring") and str(self.sp.get("mark_style") or "") not in ("circle_force",):
            # v8.3.2: asli marker stroke subject ke neeche (ek hi baar, khinchta hua)
            bw = max(self.W * 0.18, min(self.W * 0.8, (x1 - x0) * 0.92))
            if not hasattr(self, "_mk_lay") or abs(self._mk_lay_w - bw) > self.W * 0.08:
                self._mk_lay = C.marker_stroke(bw, max(12, self.H * 0.022), self.acc_bgr, self.sp.get("seed", 1))
                self._mk_lay_w = bw
            lay = C.marker_reveal(self._mk_lay, C.ease_out(p))
            if lay is not None:
                lx = (x0 + x1) / 2 - lay.shape[1] / 2
                ly = min(y1 + self.H * 0.004, self.safe_bottom - lay.shape[0] * 0.7) - lay.shape[0] / 2
                C.over(fr, lay, lx, ly, 0.92)
            return
        if style == "circle":
            C.draw_partial(fr, self._mark_pts, C.ease_out(p), self.acc_bgr, th)
        elif style == "ring":
            pp = C.ease_out(p)
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            rr = int(max(x1 - x0, y1 - y0) * 0.6 * (1.4 - 0.4 * pp))
            ov = fr.copy()
            cv2.circle(ov, (int(cx), int(cy)), rr, self.acc_bgr, th * 2, cv2.LINE_AA)
            cv2.addWeighted(ov, 0.85 * pp, fr, 1 - 0.85 * pp, 0, fr)
        elif style == "brackets":
            pp = C.ease_out(p)
            L_ = int(min(x1 - x0, y1 - y0) * 0.22 * pp) + 2
            for (cx, cy, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
                cv2.line(fr, (int(cx), int(cy)), (int(cx + sx * L_), int(cy)), self.acc_bgr, th, cv2.LINE_AA)
                cv2.line(fr, (int(cx), int(cy)), (int(cx), int(cy + sy * L_)), self.acc_bgr, th, cv2.LINE_AA)
        else:  # underline / highlighter
            yb = min(y1 + self.H * 0.01, self.safe_bottom)
            C.highlight_bar(fr, x0, yb - self.H * 0.018, x1, yb, C.ease_out(p), self.acc_bgr, 0.75)

    # ---------------- impact: green screen + jhatka
    def _impact(self, fr, t, sbox):
        if self.ov is None:
            return fr
        ov, ow, oh = self.ov
        if t < self.focus:
            return fr
        lay = ov.next()
        if lay is None:
            return fr
        fade = 1.0 - C.prog(t, self.focus + 1.5, 0.35)
        if fade <= 0:
            return fr
        if oh < self.H:
            x0, y0, x1, y1 = sbox or (0, 0, self.W, self.H)
            cx, cy = (x0 + x1) / 2, min((y0 + y1) / 2, self.safe_bottom - oh * 0.3)
            C.over(fr, lay, cx - ow / 2, cy - oh / 2, fade)
        else:
            C.over(fr, lay, 0, 0, fade)
        return fr

    def _shake(self, fr, t):
        p = C.prog(t, self.focus, 0.28)
        if 0 < p < 1:
            amp = (1 - p) * self.W * 0.012
            dx = int(math.sin(t * 90) * amp); dy = int(math.cos(t * 70) * amp)
            M = np.float32([[1.02, 0, dx - self.W * 0.01], [0, 1.02, dy - self.H * 0.01]])
            fr = cv2.warpAffine(fr, M, (self.W, self.H), borderMode=cv2.BORDER_REFLECT101)
        return fr

    # ---------------- entry
    def _entry(self, fr, t):
        if self.sp.get("shake"):
            fr = self._shake(fr, t)
            if str(self.sp.get("glitch", "1")) != "0":
                fr = self._chroma(fr, t)
        if self.sp.get("no_entry"):
            return fr
        e = self.entry
        W, H = self.W, self.H
        if e == "flash":
            p = 1 - C.prog(t, 0, 0.2)
            if p > 0:
                col = np.array(C.hex2bgr(self.colors[0] if self.rng_fixed("fl", 0, 1) > 0.5 else "#ffffff"), np.float32)
                fr = (fr.astype(np.float32) * (1 - p * 0.85) + col * p * 0.85).astype(np.uint8)
        elif e == "tear":
            p = C.prog(t, 0, 0.42)
            if p < 1:
                m = C.torn_mask(W, H, p, int(self.sp.get("seed", 1)), self.rng_fixed_choice("tdir", ["up", "down", "side"]))
                paper = self.world_bg() if self.look.get("world") in ("paper", "news") else C.texture("paper", W, H, 3)
                fr = (fr.astype(np.float32) * m[:, :, None] + paper.astype(np.float32) * (1 - m[:, :, None])).astype(np.uint8)
        elif e == "whip" and self.move not in ("print", "collage", "compare"):
            p = C.prog(t, 0, 0.22)
            if p < 1:
                k = int((1 - p) * W * 0.08) * 2 + 1
                fr = cv2.blur(fr, (k, 1))
        elif e == "drop" and self.move not in ("print", "collage"):
            p = C.prog(t, 0, 0.14)
            if p < 1:
                fr = (fr.astype(np.float32) * (0.25 + 0.75 * p)).astype(np.uint8)
        elif e in ("zoom_punch", "spin", "blur_in", "slide_up", "glitch_in", "iris", "luma_fade", "push_left"):
            fr = self._entry_v2(fr, t, e)                 # v8.3.2: transitions library (code se, file nahi)
        return fr

    def _entry_v2(self, fr, t, e):
        W, H = self.W, self.H
        D = {"zoom_punch": 0.22, "spin": 0.32, "blur_in": 0.3, "slide_up": 0.28, "glitch_in": 0.25, "iris": 0.35,
             "luma_fade": 0.3, "push_left": 0.26}[e]
        p = C.prog(t, 0, D)
        if p >= 1:
            return fr
        from . import motion as _MO
        q = _MO.get("expo")(p)
        try:
            if e == "zoom_punch":
                s = 1.35 - 0.35 * q
                M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, s)
                fr = cv2.warpAffine(fr, M, (W, H), borderMode=cv2.BORDER_REFLECT)
                k = int((1 - q) * 12) * 2 + 1
                if k > 1:
                    fr = cv2.GaussianBlur(fr, (k, k), 0)
            elif e == "spin":
                M = cv2.getRotationMatrix2D((W / 2, H / 2), (1 - _MO.get("back")(p)) * 18, 1.0 + (1 - q) * 0.25)
                fr = cv2.warpAffine(fr, M, (W, H), borderMode=cv2.BORDER_REFLECT)
            elif e == "blur_in":
                s_ = (1 - q) * W / 50
                if s_ > 0.3:
                    fr = cv2.GaussianBlur(fr, (0, 0), s_)
            elif e == "slide_up":
                dy = int((1 - q) * H)
                if dy > 0:
                    out = np.zeros_like(fr); out[dy:] = fr[:H - dy]; fr = out
            elif e == "push_left":
                dx = int((1 - q) * W)
                if dx > 0:
                    out = np.zeros_like(fr); out[:, dx:] = fr[:, :W - dx]; fr = out
            elif e == "glitch_in":
                rng = np.random.default_rng(int(t * 1000) + 7)
                out = fr.copy()
                for _ in range(int((1 - p) * 10) + 1):
                    y = int(rng.uniform(0, H)); h = int(rng.uniform(0.01, 0.06) * H)
                    out[y:y + h] = np.roll(out[y:y + h], int(rng.uniform(-0.12, 0.12) * W), axis=1)
                k = max(1, int((1 - p) * W * 0.02))
                out[:, k:, 2] = fr[:, :-k, 2]
                fr = out
            elif e == "iris":
                m = np.zeros((H, W), np.uint8)
                cv2.circle(m, (W // 2, H // 2), int(q * math.hypot(W, H) / 2) + 1, 255, -1, cv2.LINE_AA)
                m = cv2.GaussianBlur(m, (0, 0), 6).astype(np.float32)[..., None] / 255
                fr = (fr * m).astype(np.uint8)
            elif e == "luma_fade":
                g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
                m = np.clip((q * 1.4 - (1 - g)) / 0.4, 0, 1)[..., None]
                fr = (fr * m).astype(np.uint8)
        except Exception:
            pass
        return fr

    def rng_fixed_choice(self, key, opts):
        if not hasattr(self, "_fixed"):
            self._fixed = {}
        if key not in self._fixed:
            self._fixed[key] = self.rng.choice(opts)
        return self._fixed[key]
