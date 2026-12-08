"""v9.8 SHORTS & SQUARE EXPLAINER PRESETS (Ghost Editor MIT + Square Explainer pattern).

Provides ready-to-use FFmpeg presets for talking-head / Shorts videos:
  - square_explainer: 9:16 matte black canvas with centered 1:1 stage + crisp border
  - kinetic_sub: high-contrast 9:16 punch zoom + clean subtitle safe area
  - caption_news: yellow-accent news header bar + 9:16 framing
  - paper_cut: warm archival border frame

style.txt toggle: ghost_shorts_presets = haan (default) | nahi
"""
import os
import subprocess

from common import log


def enabled(style=None):
    v = str((style or {}).get("ghost_shorts_presets", "haan")).strip().lower()
    return v not in ("nahi", "no", "false", "0", "off")


PRESETS = {
    "square_explainer": {
        "desc": "9:16 dark canvas with centered 1:1 square stage (Square Explainer style)",
        "vf": "scale=1020:1020:force_original_aspect_ratio=increase,crop=1020:1020,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=#0B0D12,format=yuv420p",
    },
    "kinetic_sub": {
        "desc": "Full 9:16 sharp punch framing for kinetic captions",
        "vf": "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,eq=contrast=1.05:saturation=1.08,format=yuv420p",
    },
    "caption_news": {
        "desc": "9:16 news package framing with dark top/bottom safe bars",
        "vf": "scale=1080:1480:force_original_aspect_ratio=increase,crop=1080:1480,pad=1080:1920:0:220:color=#111318,format=yuv420p",
    },
    "paper_cut": {
        "desc": "9:16 warm archival paper border framing",
        "vf": "scale=1000:1780:force_original_aspect_ratio=increase,crop=1000:1780,pad=1080:1920:40:70:color=#EFEAE0,format=yuv420p",
    },
}


def apply_shorts_preset(video_in, out_path, preset="square_explainer", srt_path=None, style=None):
    """Apply a named Ghost Editor / Square Explainer preset to a video using FFmpeg."""
    if not enabled(style) or not video_in or not os.path.exists(video_in):
        return None
    cfg = PRESETS.get(preset, PRESETS["square_explainer"])
    vf = cfg["vf"]
    if srt_path and os.path.exists(srt_path):
        esc = srt_path.replace("\\", "/").replace(":", "\\:")
        vf = vf + f",subtitles='{esc}':force_style='FontName=DejaVu Sans,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Alignment=2,MarginV=120'"

    cmd = [
        "ffmpeg", "-y", "-i", video_in,
        "-vf", vf,
        "-c:v", "libx264", "-preset", "fast", "-crf", "20",
        "-c:a", "aac", "-b:a", "192k",
        out_path,
    ]
    try:
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180)
        if res.returncode == 0 and os.path.exists(out_path) and os.path.getsize(out_path) > 5000:
            return out_path
        log(f"  shorts_presets ffmpeg failed rc={res.returncode}", show=True)
    except Exception as e:
        log(f"  shorts_presets error: {str(e)[:70]}", show=True)
    return None
