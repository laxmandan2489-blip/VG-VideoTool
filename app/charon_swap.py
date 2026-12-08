"""v9.5 (switch: charon_voice_swap = haan):
Kisi bhi video (e.g. Colab GPU se bani video) ki purani awaaz hata kar
100% Locked Gemini Charon Human Voice lagata hai (script se).
"""
import os
import re
import subprocess
from pathlib import Path

from common import log, read_style
ROOT = Path(__file__).resolve().parent.parent
import voice as _voice


def _probe_dur(path):
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
            text=True, timeout=20
        ).strip()
        return float(out)
    except Exception:
        return 0.0


def swap_video_voice_charon(video_path, script_text, keys, work_dir=None, style=None):
    """Replace video audio track with locked Gemini Charon human voice generated from script_text."""
    style = style or (read_style(ROOT / 'style.txt') if (ROOT / 'style.txt').exists() else {})
    if str(style.get("charon_voice_swap", "haan")).strip().lower() in ("nahi", "no", "false", "0", "off"):
        log("charon_voice_swap = nahi (skipped)", show=True)
        return None

    vpath = Path(video_path)
    if not vpath.exists():
        log(f"charon_swap: video nahi mila -> {vpath}", show=True)
        return None

    gem_key = (keys or {}).get("GEMINI") or os.environ.get("GEMINI_API_KEY", "")
    if not gem_key:
        log("charon_swap: GEMINI_API_KEY missing — Charon voice nahi ban sakti", show=True)
        return None

    # Clean script lines (strip any || hints or [map: ...] tags)
    lines = []
    for raw in str(script_text or "").splitlines():
        s = re.sub(r"\[map:[^\]]+\]", "", raw, flags=re.I)
        if "||" in s:
            s = s.split("||", 1)[0]
        s = s.strip()
        if s:
            lines.append(s)
    if not lines:
        log("charon_swap: script khali hai", show=True)
        return None

    work = Path(work_dir) if work_dir else (ROOT / "work" / "charon_swap")
    work.mkdir(parents=True, exist_ok=True)

    log(f"🎙️ Charon Voice Swap shuru ({len(lines)} lines)...", show=True)
    res = _voice.gemini_voice_checked(lines, dict(style, gemini_awaaz="charon"), work, gem_key)
    if not res:
        log("charon_swap: Gemini Charon voice generate nahi ho payi", show=True)
        return None

    wav_path = Path(res[0])
    v_dur = _probe_dur(vpath)
    a_dur = _probe_dur(wav_path)
    out_mp4 = work / f"{vpath.stem}_CHARON.mp4"

    # Match video speed gently (within 0.78x..1.28x) so video & Charon voice end together cleanly
    vf = []
    if v_dur > 1.0 and a_dur > 1.0:
        ratio = max(0.78, min(1.28, a_dur / v_dur))
        vf.append(f"setpts={ratio:.4f}*PTS")

    cmd = ["ffmpeg", "-y", "-i", str(vpath), "-i", str(wav_path)]
    if vf:
        cmd += ["-vf", ",".join(vf), "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p"]
    else:
        cmd += ["-c:v", "copy"]
    cmd += ["-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out_mp4)]

    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=True, timeout=180)
    except Exception as e:
        log(f"charon_swap ffmpeg error: {e}", show=True)
        return None

    if out_mp4.exists() and out_mp4.stat().st_size > 10000:
        log(f"✅ Charon Voice Swap complete -> {out_mp4.name}", show=True)
        return out_mp4
    return None
