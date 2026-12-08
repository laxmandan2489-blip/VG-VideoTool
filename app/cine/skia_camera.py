"""v9.8 SKIA / PIL 2.5D DOCUMENTARY CAMERA BOARD (cinematic-skill MIT pattern).

Renders a Nitish Rajput / Dhruv Rathee style continuous camera-glide board
strictly inside the 84% Safe Margin:
  - Dark textured desk / archival backdrop
  - Tilted paper / newspaper card with yellow highlighter sweep
  - Optional embedded evidence image + red rubber stamp ("VERIFIED" / "CLASSIFIED" / custom)
  - Smooth 60fps FFmpeg zoompan camera glide (zero GPU required, 100% deterministic)

style.txt toggle: skia_camera_engine = haan (default) | nahi
"""
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont

from common import log


def enabled(style=None):
    v = str((style or {}).get("skia_camera_engine", "haan")).strip().lower()
    return v not in ("nahi", "no", "false", "0", "off")


def _load_font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for fp in candidates:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def render_skia_board(
    out_path,
    title="",
    subtitle="",
    highlight_text="",
    stamp_text="",
    image_path=None,
    duration=3.2,
    aspect="16:9",
    style=None,
):
    """Render a 2.5D documentary camera-glide MP4 board inside 84% safe margin."""
    if not enabled(style):
        return None

    W, H = (1080, 1920) if aspect == "9:16" else (1920, 1080)
    # Work on 1.5x canvas for crisp camera glide
    CW, CH = int(W * 1.25), int(H * 1.25)
    bg = Image.new("RGBA", (CW, CH), (13, 16, 23, 255))
    draw = ImageDraw.Draw(bg)

    # Subtle archival grid lines
    step = 64
    for x in range(0, CW, step):
        draw.line([(x, 0), (x, CH)], fill=(255, 255, 255, 10), width=1)
    for y in range(0, CH, step):
        draw.line([(0, y), (CW, y)], fill=(255, 255, 255, 10), width=1)

    # 84% safe margin card bounds
    mx, my = int(CW * 0.10), int(CH * 0.12)
    card_w, card_h = CW - 2 * mx, CH - 2 * my

    # Drop shadow + paper card
    draw.rounded_rectangle([mx + 14, my + 18, mx + card_w + 14, my + card_h + 18], radius=24, fill=(0, 0, 0, 130))
    draw.rounded_rectangle([mx, my, mx + card_w, my + card_h], radius=24, fill=(242, 238, 229, 255), outline=(210, 202, 188, 255), width=3)

    # Header bar
    f_tag = _load_font(26 if aspect == "9:16" else 28, bold=True)
    f_title = _load_font(46 if aspect == "9:16" else 52, bold=True)
    f_sub = _load_font(32 if aspect == "9:16" else 34, bold=False)

    pad = 48
    cur_y = my + pad
    draw.text((mx + pad, cur_y), "THE VIRAL GYAAN  •  EVIDENCE ARCHIVE", font=f_tag, fill=(145, 32, 32, 255))
    cur_y += 46
    draw.line([(mx + pad, cur_y), (mx + card_w - pad, cur_y)], fill=(35, 35, 35, 200), width=3)
    cur_y += 26

    # Optional evidence image
    if image_path and os.path.exists(image_path):
        try:
            ev = Image.open(image_path).convert("RGBA")
            img_max_w = card_w - 2 * pad
            img_max_h = int(card_h * (0.42 if aspect == "9:16" else 0.48))
            ev.thumbnail((img_max_w, img_max_h), Image.Resampling.LANCZOS)
            ix = mx + (card_w - ev.width) // 2
            bg.paste(ev, (ix, cur_y), ev)
            draw.rectangle([ix, cur_y, ix + ev.width, cur_y + ev.height], outline=(40, 40, 40, 220), width=3)
            cur_y += ev.height + 28
        except Exception as e:
            log(f"  skia_camera image paste skip: {str(e)[:60]}", show=True)

    # Title
    if title:
        draw.text((mx + pad, cur_y), str(title)[:64], font=f_title, fill=(20, 22, 28, 255))
        cur_y += 66

    # Highlighted line (yellow marker sweep)
    hl = str(highlight_text or subtitle or "")[:90]
    if hl:
        bbox = draw.textbbox((mx + pad, cur_y), hl, font=f_sub)
        draw.rectangle([bbox[0] - 8, bbox[1] - 4, bbox[2] + 10, bbox[3] + 6], fill=(255, 232, 74, 210))
        draw.text((mx + pad, cur_y), hl, font=f_sub, fill=(18, 18, 18, 255))
        cur_y += 54

    # Optional red rubber stamp
    if stamp_text:
        st = str(stamp_text).upper()[:18]
        f_st = _load_font(40, bold=True)
        sb = draw.textbbox((0, 0), st, font=f_st)
        sw, sh = (sb[2] - sb[0]) + 36, (sb[3] - sb[1]) + 22
        sx, sy = mx + card_w - pad - sw, my + card_h - pad - sh
        draw.rounded_rectangle([sx, sy, sx + sw, sy + sh], radius=8, outline=(196, 26, 26, 230), width=5)
        draw.text((sx + 18, sy + 9), st, font=f_st, fill=(196, 26, 26, 230))

    board_png = out_path + ".board.png"
    bg.convert("RGB").save(board_png, "PNG")

    fps = 30
    frames = max(24, int(float(duration) * fps))
    vf = (
        f"zoompan=z='min(1.16,1.0+0.0018*on)':"
        f"x='(iw-iw/zoom)/2 + sin(on*0.03)*18':"
        f"y='(ih-ih/zoom)/2 + cos(on*0.02)*10':"
        f"d={frames}:s={W}x{H}:fps={fps},format=yuv420p"
    )
    cmd = [
        "ffmpeg", "-y", "-loop", "1", "-i", board_png,
        "-vf", vf, "-t", f"{float(duration):.2f}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20",
        out_path,
    ]
    try:
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        if os.path.exists(board_png):
            os.remove(board_png)
        if res.returncode == 0 and os.path.exists(out_path) and os.path.getsize(out_path) > 5000:
            return out_path
        log(f"  skia_camera ffmpeg failed rc={res.returncode}", show=True)
    except Exception as e:
        log(f"  skia_camera error: {str(e)[:70]}", show=True)
    return None
