"""v4.29 VIRAL HOOK TITLE – video ke pehle ~2.6 sec ka animated hook title (Shorts 9:16 + Longs 16:9).

1) Agar Node.js 22+ aur HyperFrames install ho (aur Short ho) to HeyGen HyperFrames use hota hai.
2) Warna (jaise GitHub Actions Node v20 par) – 100% Python/Pillow + FFmpeg native transparent VP9 WebM
   hook title banta hai: category pill badge + kinetic slide-up bold headline + animated accent underline sweep!
Zero Node 22+ dependency, 100% free, har video me guaranteed chalta hai.
"""
import json, os, re, shutil, subprocess
from pathlib import Path
from common import log, TOOL, ASSETS

HF_DIR = TOOL / "hyperframes"
TPL = TOOL / "assets" / "hyperframes" / "hook"
STATE = {"ok": None, "why": ""}


def _npx():
    return "npx.cmd" if os.name == "nt" else "npx"


def available():
    """Return True if HeyGen HyperFrames (Node 22+) is ready."""
    if STATE["ok"] is not None:
        return STATE["ok"]
    STATE["ok"] = False
    node = shutil.which("node")
    if not node:
        STATE["why"] = "Node.js nahi mila (native Python hook use hoga)"
        return False
    try:
        v = subprocess.run([node, "--version"], capture_output=True, text=True, timeout=20).stdout.strip()
        if int(re.sub(r"[^\d.]", "", v).split(".")[0]) < 22:
            STATE["why"] = f"Node {v} purana – native Python hook use hoga"
            return False
    except Exception as e:
        STATE["why"] = f"node check fail: {e}"
        return False
    if not (HF_DIR / "node_modules" / "hyperframes").exists():
        STATE["why"] = "hyperframes install nahi – native Python hook use hoga"
        return False
    if not (TPL / "index.html").exists():
        STATE["why"] = "hook template nahi mila – native Python hook use hoga"
        return False
    STATE["ok"] = True
    return True


def _hex_rgb(hx, default=(250, 204, 21)):
    try:
        h = str(hx or "").strip().lstrip("#")
        if len(h) == 6:
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    except Exception:
        pass
    return default


def _load_font(size, prefer_hi=False):
    from PIL import ImageFont
    cands = []
    if prefer_hi:
        cands += [
            ASSETS / "fonts" / "Mukta-ExtraBold.ttf",
            ASSETS / "fonts" / "NotoSansDevanagari-Bold.ttf",
            Path("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"),
        ]
    cands += [
        ASSETS / "fonts" / "Poppins-ExtraBold.ttf",
        ASSETS / "fonts" / "BebasNeue-Regular.ttf",
        ASSETS / "fonts" / "Mukta-ExtraBold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    ]
    for p in cands:
        try:
            if p.exists():
                return ImageFont.truetype(str(p), size)
        except Exception:
            pass
    return ImageFont.load_default()


def _wrap_lines(draw, text, font, max_w, max_lines=2):
    """v4.30: Strictly pixel-bounded word wrapping — NEVER overflows left/right edges!"""
    words = (text or "").split()
    if not words:
        return []
    lines, cur = [], ""
    for w in words:
        cand = (cur + " " + w).strip()
        bbox = draw.textbbox((0, 0), cand, font=font)
        if bbox[2] - bbox[0] <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
            if len(lines) >= max_lines:
                break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    # Clamp every final line strictly within max_w (word-safe trim if still wider)
    out = []
    for idx, ln in enumerate(lines[:max_lines]):
        if draw.textbbox((0, 0), ln, font=font)[2] <= max_w:
            out.append(ln)
            continue
        wds = ln.split()
        while len(wds) > 1 and draw.textbbox((0, 0), " ".join(wds), font=font)[2] > max_w:
            wds.pop()
        fitted = " ".join(wds)
        while len(fitted) > 4 and draw.textbbox((0, 0), fitted, font=font)[2] > max_w:
            fitted = fitted[:-1]
        out.append(fitted.strip())
    return [x for x in out if x]


def render_hook_native(line1, line2, out, hl="", W=1080, H=1920, badge="", accent="#FACC15", fps=30, dur=2.45):
    """v5.5 CINEMATIC 3D VIRAL HOOK TITLE:
    - ZERO cheap yellow pill badge & ZERO muddy grey box!
    - True 3D extruded bold typography (6-layer depth extrusion + ambient cinema bloom glow + specular light sweep).
    - Spring pop-in animation (1.22 -> 1.00) + smooth cinema fade-out.
    """
    from PIL import Image, ImageDraw, ImageFilter
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    is_short = H > W
    main_txt = (line2 or line1 or "").strip()
    if not main_txt:
        return None
    has_dev = bool(re.search(r"[\u0900-\u097F]", main_txt))
    acc_rgb = _hex_rgb(accent, (250, 204, 21))

    tmp_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dtmp = ImageDraw.Draw(tmp_img)
    max_tw = int(W * (0.86 if is_short else 0.70))
    disp_txt = main_txt.upper() if not has_dev else main_txt

    # Auto-fit bold cinema headline cleanly into 1-2 punchy lines
    base_sz = max(56, int(W * (0.072 if is_short else 0.044)))
    min_sz = max(38, int(W * (0.044 if is_short else 0.028)))
    f_main = _load_font(base_sz, prefer_hi=has_dev)
    wrapped = _wrap_lines(dtmp, disp_txt, f_main, max_tw, max_lines=2)
    for sz in range(base_sz, min_sz - 1, -4):
        f_try = _load_font(sz, prefer_hi=has_dev)
        w_try = _wrap_lines(dtmp, disp_txt, f_try, max_tw, max_lines=2)
        used_words = sum(len(x.split()) for x in w_try)
        max_lw = max((dtmp.textbbox((0, 0), x, font=f_try)[2] for x in w_try), default=0)
        f_main, wrapped = f_try, w_try
        if used_words >= len(disp_txt.split()) and max_lw <= max_tw:
            break
    if not wrapped:
        return None

    # Pre-render the 3D extruded typography + cinema bloom onto a crisp transparent master plate
    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    base_y = int(H * (0.14 if is_short else 0.12))
    line_sizes = []
    for ln in wrapped:
        lb = dtmp.textbbox((0, 0), ln, font=f_main)
        line_sizes.append((lb[2] - lb[0], lb[3] - lb[1]))
    line_gap = int((line_sizes[0][1] if line_sizes else 64) * 1.24)
    total_h = len(wrapped) * line_gap

    # Soft cinema top gradient scrim (invisible edges — NO ugly rectangle box!)
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dg = ImageDraw.Draw(grad)
    g_top = max(0, base_y - int(H * 0.08))
    g_bot = min(H, base_y + total_h + int(H * 0.10))
    for yy in range(g_top, g_bot, 3):
        rel = (yy - g_top) / max(1, (g_bot - g_top))
        # Bell curve alpha: darkest right behind text, fades smoothly to 0 at top & bottom
        al = int(145 * (1.0 - abs(rel - 0.48) * 1.95))
        if al > 0:
            dg.rectangle((0, yy, W, min(H, yy + 3)), fill=(6, 10, 18, min(150, al)))
    plate = Image.alpha_composite(plate, grad)

    # Ambient golden/crimson glow behind the punch line
    glow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dgl = ImageDraw.Draw(glow_layer)
    for li, ln in enumerate(wrapped):
        lw, lh = line_sizes[li]
        tx = (W - lw) // 2
        ty = base_y + li * line_gap
        is_punch = (li == len(wrapped) - 1)
        gcol = (acc_rgb[0], acc_rgb[1], acc_rgb[2], 130) if is_punch else (255, 255, 255, 65)
        dgl.text((tx, ty), ln, font=f_main, fill=gcol)
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=16))
    plate = Image.alpha_composite(plate, glow_layer)

    # True 3D multi-layer extrusion + crisp outline + metallic top face
    txt_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dt = ImageDraw.Draw(txt_layer)
    depth = 7 if is_short else 5
    for li, ln in enumerate(wrapped):
        lw, lh = line_sizes[li]
        tx = (W - lw) // 2
        ty = base_y + li * line_gap
        is_punch = (li == len(wrapped) - 1)
        # Soft deep drop shadow
        dt.text((tx + depth + 4, ty + depth + 6), ln, font=f_main, fill=(0, 0, 0, 195))
        # 3D extruded bevel stack
        for step in range(depth, 0, -1):
            sh = (120, 72, 6, 255) if is_punch else (22, 30, 48, 255)
            dt.text((tx + step, ty + step), ln, font=f_main, fill=sh)
        # Crisp dark rim + bright main face (Line 1 pure crisp white, Line 2 glowing cinema gold)
        face_col = (acc_rgb[0], acc_rgb[1], acc_rgb[2], 255) if is_punch else (255, 255, 255, 255)
        dt.text((tx, ty), ln, font=f_main, fill=face_col, stroke_width=3, stroke_fill=(8, 12, 22, 255))

    plate = Image.alpha_composite(plate, txt_layer)

    total_frames = max(24, int(round(dur * fps)))
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgba",
        "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
        "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-auto-alt-ref", "0",
        "-deadline", "realtime", "-cpu-used", "6", "-crf", "26", "-b:v", "0",
        str(out),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def _ease_out(x):
        x = max(0.0, min(1.0, x))
        return 1.0 - (1.0 - x) ** 3

    try:
        for fi in range(total_frames):
            t = fi / float(fps)
            p_in = _ease_out(t / 0.24)
            a_out = 1.0 - _ease_out((t - (dur - 0.38)) / 0.38) if t > (dur - 0.38) else 1.0
            ga = max(0.0, min(1.0, p_in * a_out))
            frame = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            if ga > 0.01:
                # 3D spring scale-in (1.18 -> 1.00) + subtle slide up
                sc = 1.0 + 0.18 * (1.0 - p_in)
                dy = int((1.0 - p_in) * 28)
                if abs(sc - 1.0) > 0.005:
                    nw, nh = int(W * sc), int(H * sc)
                    cur = plate.resize((nw, nh), Image.BILINEAR)
                    cx0 = (nw - W) // 2
                    cy0 = max(0, min(nh - H, int((nh - H) * 0.22)))
                    cur = cur.crop((cx0, cy0, cx0 + W, cy0 + H))
                else:
                    cur = plate.copy()
                if ga < 0.99:
                    r_, g_, b_, al_ = cur.split()
                    al_ = al_.point(lambda v: int(v * ga))
                    cur = Image.merge("RGBA", (r_, g_, b_, al_))
                frame.alpha_composite(cur, (0, dy))
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        proc.wait(timeout=180)
    except Exception as e:
        try: proc.kill()
        except Exception: pass
        log(f"   (3D hook render skip: {str(e)[:100]})", show=False)
        return None
    if out.exists() and out.stat().st_size > 2000:
        log(f"   ✨ 3D Cinematic Hook Title ready ({W}x{H}) ✓")
        return out
    return None


def render_hook(line1, line2, out, hl="", timeout=300, W=1080, H=1920, badge="", accent="#FACC15"):
    """Return out (transparent .webm) ya None.
    v4.29: HyperFrames available ho (Shorts + Node 22+) to wahi; warna guaranteed Python-native VP9 WebM!"""
    out = Path(out)
    tc = lambda t: " ".join(w if any(c.isupper() for c in w) else w[:1].upper() + w[1:] for w in (t or "").split())
    vars_ = {"line1": tc(line1)[:28], "line2": tc(line2)[:70], "hl": hl or ""}

    if H > W and available():
        stamp = out.with_suffix(".vars.json")
        try:
            if out.exists() and out.stat().st_size > 5000 and stamp.exists() and \
                    json.loads(stamp.read_text(encoding="utf-8")) == vars_:
                log("   ✨ HyperFrames hook: pichhla wahi title dobara use ✓", show=False)
                return out
        except Exception:
            pass
        n = 0
        while (out.parent / f"hf_hook_{n}").exists() and n < 50:
            n += 1
        proj = out.parent / f"hf_hook_{n}"
        try:
            for old_ in out.parent.glob("hf_hook*"):
                if old_.is_dir():
                    shutil.rmtree(old_, ignore_errors=True)
            shutil.copytree(TPL, proj, dirs_exist_ok=True)
            vf = proj / "vars.json"
            vf.write_text(json.dumps(vars_, ensure_ascii=False), encoding="utf-8")
            env = dict(os.environ, HYPERFRAMES_NO_UPDATE_CHECK="1", HYPERFRAMES_NO_AUTO_INSTALL="1")
            cmd = [_npx(), "--no-install", "hyperframes", "render", str(proj), "--format", "webm", "-o", str(out),
                   "--quality", "draft", "--fps", "30", "--workers", "1", "--variables-file", str(vf), "--quiet"]
            r = subprocess.run(cmd, cwd=str(HF_DIR), capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=timeout, env=env, stdin=subprocess.DEVNULL,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if r.returncode == 0 and out.exists() and out.stat().st_size > 5000:
                log("   ✨ HyperFrames hook title ban gaya ✓")
                try:
                    stamp.write_text(json.dumps(vars_, ensure_ascii=False), encoding="utf-8")
                except Exception:
                    pass
                return out
            log(f"   (HyperFrames hook fail, native fallback: {(r.stderr or r.stdout or '')[-120:]})", show=False)
        except Exception as e:
            log(f"   (HyperFrames hook error, native fallback: {str(e)[:120]})", show=False)

    return render_hook_native(line1, line2, out, hl=hl, W=W, H=H, badge=badge, accent=accent)
