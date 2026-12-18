"""v9.26 12-MOVE DOCUMENTARY IMAGE-ONLY CAMERA ENGINE (add-only).

Applies 12 genuinely distinct Nitish Rajput / Dhruv Rathee / MagnatesMedia / Vox
style camera movements STRICTLY to still images & AI images (never real video clips):
  1. dolly_in_focus   - Full-screen push-in with opening Gaussian focus pull
  2. dolly_out_reveal - Close detail pulls back to reveal full frame
  3. crash_punch_zoom - Fast impact zoom-hit for shock/stat lines
  4. slow_tilt_up     - Vertical cinematic reveal (buildings/leaders)
  5. diagonal_drift   - Corner-to-corner smooth documentary glide
  6. handheld_drift   - Subtle natural camera breathing micro-drift
  7. orbit_3d_swing   - True 3D perspective Y-rotation swing around center
  8. z_push_depth     - Deep Z-axis forward zoom-push with gentle blur settle
  9. focus_rack       - Depth focus rack pulling center subject sharp
 10. polaroid_drop    - Archival Polaroid drops onto blurred dark backdrop
 11. evidence_spot    - Darkened spotlight sweep with yellow highlight band
 12. split_wipe_in    - Clean vertical reveal wipe with subtle accent line

Zero adjacent repeats (strictly cycles through non-repeating preset order).
Works 100% on CPU (OpenCV + NumPy + PIL piped to FFmpeg; zero GPU required).

style.txt toggles:
  ae_3d_camera = haan (default) | nahi
  ae_3d_focus_pull = haan (default) | nahi
  ae_3d_vignette = haan (default) | nahi
"""
import math
import subprocess
from pathlib import Path

from PIL import Image

from common import log

CAMERA_PRESETS = (
    "dolly_in_focus",
    "dolly_out_reveal",
    "crash_punch_zoom",
    "slow_tilt_up",
    "diagonal_drift",
    "handheld_drift",
    "orbit_3d_swing",
    "z_push_depth",
    "focus_rack",
    "polaroid_drop",
    "evidence_spot",
    "split_wipe_in",
)


def enabled(style=None):
    """Return True unless ae_3d_camera is explicitly disabled in style.txt."""
    v = str((style or {}).get("ae_3d_camera", "haan")).strip().lower()
    return v not in ("nahi", "no", "false", "0", "off")


def _ease_out_cubic(t):
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _ease_in_out_cubic(t):
    t = max(0.0, min(1.0, t))
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def _ease_out_expo(t):
    t = max(0.0, min(1.0, t))
    return 1.0 if t >= 1.0 else 1.0 - (2.0 ** (-10.0 * t))


def _fit_cover_cv(img_path, tw, th, cv2, np):
    """Load image via PIL (handles WebP/RGBA/EXIF) and center-cover crop to tw x th BGR."""
    im = Image.open(str(img_path)).convert("RGB")
    scale = max(tw / max(1, im.width), th / max(1, im.height))
    nw, nh = max(tw, int(im.width * scale)), max(th, int(im.height * scale))
    im = im.resize((nw, nh), Image.LANCZOS)
    x0 = max(0, (nw - tw) // 2)
    y0 = max(0, (nh - th) // 2)
    im = im.crop((x0, y0, x0 + tw, y0 + th))
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)


def _crop_zoom(src_bgr, W, H, z, cx, cy, cv2):
    ih, iw = src_bgr.shape[:2]
    cw = max(80, min(iw, int(W / max(0.5, z))))
    ch = max(80, min(ih, int(H / max(0.5, z))))
    x0 = max(0, min(iw - cw, int(cx * iw - cw / 2.0)))
    y0 = max(0, min(ih - ch, int(cy * ih - ch / 2.0)))
    return cv2.resize(src_bgr[y0:y0 + ch, x0:x0 + cw], (W, H), interpolation=cv2.INTER_LINEAR)


def _warp_3d(src_bgr, W, H, rx_deg, ry_deg, rz_deg, tz, cv2, np, focal=1100.0):
    base = cv2.resize(src_bgr, (W, H), interpolation=cv2.INTER_LINEAR)
    rx, ry, rz = map(math.radians, (rx_deg, ry_deg, rz_deg))
    Rx = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]], dtype=np.float64)
    Ry = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]], dtype=np.float64)
    Rz = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]], dtype=np.float64)
    R = Rz @ Ry @ Rx
    hw, hh = W / 2.0, H / 2.0
    pts = np.array([[-hw, -hh, 0], [hw, -hh, 0], [hw, hh, 0], [-hw, hh, 0]], dtype=np.float64)
    dst = []
    for p in pts:
        q = R @ p
        z = max(120.0, focal + tz + q[2])
        dst.append([focal * q[0] / z + hw, focal * q[1] / z + hh])
    src = np.array([[0, 0], [W, 0], [W, H], [0, H]], dtype=np.float32)
    M = cv2.getPerspectiveTransform(src, np.array(dst, dtype=np.float32))
    return cv2.warpPerspective(base, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def _render_frame(preset, t, src_bgr, bg_blur, W, H, cv2, np, focus_pull=True):
    e = _ease_out_cubic(t)
    ei = _ease_in_out_cubic(t)

    if preset == "dolly_in_focus":
        fr = _crop_zoom(src_bgr, W, H, 0.90 + 0.32 * e, 0.5, 0.5, cv2)
        if focus_pull and t < 0.22:
            k = int(1 + 12 * (1.0 - t / 0.22)) | 1
            fr = cv2.GaussianBlur(fr, (k, k), 0)
        return fr
    if preset == "dolly_out_reveal":
        return _crop_zoom(src_bgr, W, H, 1.36 - 0.40 * e, 0.51, 0.47, cv2)
    if preset == "crash_punch_zoom":
        ep = _ease_out_expo(min(1.0, t / 0.30))
        fr = _crop_zoom(src_bgr, W, H, 0.90 + 0.38 * ep + 0.04 * t, 0.5, 0.49, cv2)
        if focus_pull and t < 0.12:
            fr = cv2.GaussianBlur(fr, (11, 1), 0)
        return fr
    if preset == "slow_tilt_up":
        return _crop_zoom(src_bgr, W, H, 1.12, 0.5, 0.64 - 0.28 * ei, cv2)
    if preset == "diagonal_drift":
        return _crop_zoom(src_bgr, W, H, 1.12 + 0.05 * t, 0.40 + 0.20 * ei, 0.40 + 0.18 * ei, cv2)
    if preset == "handheld_drift":
        ang = t * 2.0 * math.pi
        cx = 0.5 + 0.025 * math.sin(ang * 1.4) + 0.010 * math.cos(ang * 2.7)
        cy = 0.5 + 0.020 * math.cos(ang * 1.1) + 0.008 * math.sin(ang * 2.3)
        return _crop_zoom(src_bgr, W, H, 1.07 + 0.05 * t, cx, cy, cv2)
    if preset == "orbit_3d_swing":
        ry = -16.0 + 32.0 * ei
        rx = 4.5 * math.sin(t * math.pi)
        return _warp_3d(src_bgr, W, H, rx, ry, 0.0, -100.0 + 35.0 * math.sin(t * math.pi), cv2, np)
    if preset == "z_push_depth":
        fr = _crop_zoom(src_bgr, W, H, 0.88 + 0.40 * (t ** 1.35), 0.5, 0.5, cv2)
        if focus_pull and t < 0.18:
            k = int(1 + 9 * (1.0 - t / 0.18)) | 1
            fr = cv2.GaussianBlur(fr, (k, k), 0)
        return fr
    if preset == "focus_rack":
        base = _crop_zoom(src_bgr, W, H, 1.0 + 0.08 * t, 0.5, 0.5, cv2)
        blurred = cv2.GaussianBlur(base, (23, 23), 0)
        yy, xx = np.ogrid[:H, :W]
        dist = np.sqrt(((xx - W / 2.0) / (W * 0.34)) ** 2 + ((yy - H / 2.0) / (H * 0.40)) ** 2)
        mask = np.clip(1.0 - dist, 0.0, 1.0)[:, :, None]
        if t < 0.38:
            return (base * (1.0 - mask * 0.72) + blurred * (mask * 0.72)).astype(np.uint8)
        b = _ease_out_cubic(min(1.0, (t - 0.38) / 0.32))
        fr = (blurred * (1.0 - mask * b) + base * (mask * b)).astype(np.uint8)
        return (fr * 0.86 + base * 0.14).astype(np.uint8)
    if preset == "polaroid_drop":
        ang = -16.0 * (1.0 - e) - 3.5 * e
        sc = 1.18 - 0.34 * e
        pw = max(60, int(W * 0.62 * sc))
        ph = max(60, int(H * 0.68 * sc))
        card = np.full((ph + 48, pw + 28, 3), 244, dtype=np.uint8)
        card[14:14 + ph, 14:14 + pw] = cv2.resize(src_bgr, (pw, ph))
        ch, cw = card.shape[:2]
        M = cv2.getRotationMatrix2D((cw / 2.0, ch / 2.0), ang, 1.0)
        M[0, 2] += (W - cw) / 2.0
        M[1, 2] += (H - ch) / 2.0 - 110.0 * (1.0 - e)
        rot = cv2.warpAffine(card, M, (W, H), borderValue=(0, 0, 0))
        mask = (cv2.warpAffine(np.full((ch, cw), 255, dtype=np.uint8), M, (W, H), borderValue=0) > 127)[:, :, None]
        return np.where(mask, rot, bg_blur)
    if preset == "evidence_spot":
        base = _crop_zoom(src_bgr, W, H, 1.03 + 0.06 * t, 0.5, 0.5, cv2)
        dark = (base * 0.28).astype(np.uint8)
        yy, _ = np.ogrid[:H, :W]
        sy = int(H * (0.30 + 0.20 * e))
        band = np.clip(1.0 - np.abs(yy - sy) / max(60.0, H * 0.18), 0.0, 1.0)[:, :, None]
        return (dark * (1.0 - band) + base * band).astype(np.uint8)
    # split_wipe_in
    base = _crop_zoom(src_bgr, W, H, 1.04 + 0.06 * t, 0.5, 0.5, cv2)
    split_x = int(W * _ease_out_cubic(min(1.0, t / 0.42)))
    fr = bg_blur.copy()
    if split_x > 0:
        fr[:, :split_x] = base[:, :split_x]
    if 2 < split_x < W - 2:
        cv2.line(fr, (split_x, 0), (split_x, H), (55, 224, 255), 4)
    return fr


def render_ae_3d_shot(
    image_path,
    out_path,
    dur,
    W,
    H,
    style=None,
    shot_idx=0,
    fps=30,
    grade_vf_fn=None,
    enc_args_fn=None,
    run_fn=None,
):
    """Render a single still/AI image with one of 12 non-repeating documentary camera moves.

    Returns out_path on success, or None (after logging the real reason) so the
    caller can fall back cleanly.
    """
    style = style or {}
    if not enabled(style):
        return None
    img_p = Path(str(image_path))
    if not img_p.exists():
        log(f"  ae_3d_camera skip: missing image {img_p.name}", show=True)
        return None

    out_p = Path(str(out_path))
    try:
        import cv2
        import numpy as np

        frames = max(12, int(round(float(dur) * fps)))
        preset = CAMERA_PRESETS[int(shot_idx) % len(CAMERA_PRESETS)]
        focus_pull = str(style.get("ae_3d_focus_pull", "haan")).strip().lower() not in ("nahi", "no", "false", "0", "off")
        vig_on = str(style.get("ae_3d_vignette", "haan")).strip().lower() not in ("nahi", "no", "false", "0", "off")

        # Overscan source for crisp zooms/pans without soft upscaling
        src_bgr = _fit_cover_cv(img_p, int(W * 1.28), int(H * 1.28), cv2, np)
        bg_small = cv2.resize(src_bgr, (W, H), interpolation=cv2.INTER_AREA)
        bg_blur = (cv2.GaussianBlur(bg_small, (35, 35), 0) * 0.30).astype(np.uint8)

        g_vf = grade_vf_fn(style) if callable(grade_vf_fn) else ""
        vf_parts = ["setsar=1"]
        if vig_on:
            vf_parts.append("vignette=angle=PI/5")
        vf = ",".join(vf_parts) + g_vf

        enc = list(enc_args_fn(style)) if callable(enc_args_fn) else [
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p"
        ]
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps),
            "-i", "-",
            "-vf", vf,
            "-t", f"{float(dur):.3f}",
            "-frames:v", str(frames),
            "-an",
        ] + enc + [str(out_p)]

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        for fi in range(frames):
            t_norm = fi / max(1, frames - 1)
            fr = _render_frame(preset, t_norm, src_bgr, bg_blur, W, H, cv2, np, focus_pull=focus_pull)
            proc.stdin.write(fr.tobytes())
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="ignore")
        rc = proc.wait(timeout=180)
        if rc == 0 and out_p.exists() and out_p.stat().st_size > 8000:
            return str(out_p)
        log(f"  ae_3d_camera ffmpeg rc={rc} ({preset}, {img_p.name}): {err[:120]}", show=True)
    except Exception as e:
        log(f"  ae_3d_camera fallback ({img_p.name}): {str(e)[:120]}", show=True)
    return None
