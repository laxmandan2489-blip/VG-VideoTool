"""v9.22 HERMES VISUAL BRIDGE (Video-First + Pinterest HD + Curated URLs).

Allows Hermes AI to supply per-line curated visual URLs or queries via:
  1. JSON block: [VG_HERMES_VISUALS]{"0": {"url": "..."}, ...}[/VG_HERMES_VISUALS]
     (or list format: [{"line": 1, "url": "..."}, ...] or ["https://...", ...])
  2. Inline tags: [VISUAL: https://...], [CLIP: https://...], [PINTEREST: https://...], [VIDEO: https://...]

Priority for every line:
  Real Video clip > Pinterest HD Image > Normal visual_pick > AI fallback.

style.txt switches:
  hermes_visual_bridge = haan (default) | nahi
  hermes_pinterest_first = haan (default) | nahi
"""
import json
import os
import re
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

from common import log

_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

_BLOCK_RE = re.compile(
    r"\[VG_HERMES_VISUALS\]\s*([\s\S]*?)\s*\[/VG_HERMES_VISUALS\]",
    re.I,
)

_INLINE_VISUAL_RE = re.compile(
    r"\[\s*(?:VISUAL|CLIP|PINTEREST|VIDEO)\s*:\s*([^\]]+)\]",
    re.I,
)


def bridge_enabled(style=None):
    v = str((style or {}).get("hermes_visual_bridge", "haan")).strip().lower()
    return v not in ("nahi", "no", "false", "0", "off")


def pinterest_first_enabled(style=None):
    v = str((style or {}).get("hermes_pinterest_first", "haan")).strip().lower()
    return v not in ("nahi", "no", "false", "0", "off")


def extract_hermes_visuals(raw_text):
    """Strip [VG_HERMES_VISUALS]...[/VG_HERMES_VISUALS] from raw script and return (clean_text, dict[int, dict])."""
    if not raw_text:
        return raw_text, {}
    visuals = {}

    def _absorb(m):
        payload = (m.group(1) or "").strip()
        if not payload:
            return ""
        try:
            data = json.loads(payload)
        except Exception as e:
            log(f"   ⚠️ [VG_HERMES_VISUALS] JSON parse skip: {str(e)[:80]}", show=False)
            return ""
        if isinstance(data, dict):
            for k, v in data.items():
                try:
                    idx = int(k)
                except Exception:
                    continue
                if isinstance(v, str) and v.strip():
                    visuals[idx] = {"url": v.strip()} if v.strip().startswith("http") else {"query": v.strip()}
                elif isinstance(v, dict):
                    visuals[idx] = dict(v)
        elif isinstance(data, list):
            for pos, item in enumerate(data):
                if isinstance(item, str) and item.strip():
                    s = item.strip()
                    visuals[pos] = {"url": s} if s.startswith("http") else {"query": s}
                elif isinstance(item, dict):
                    if "index" in item:
                        idx = int(item["index"])
                    elif "line" in item:
                        idx = max(0, int(item["line"]) - 1)
                    else:
                        idx = pos
                    visuals[idx] = dict(item)
        return ""

    clean = _BLOCK_RE.sub(_absorb, raw_text).strip()
    return clean, visuals


def extract_inline_visual_tags(line_text):
    """Extract [VISUAL|CLIP|PINTEREST|VIDEO: ...] tags from a line without converting them to AI:."""
    if not line_text:
        return line_text, []
    found = _INLINE_VISUAL_RE.findall(line_text)
    if not found:
        return line_text, []
    clean = _INLINE_VISUAL_RE.sub(" ", line_text)
    clean = re.sub(r"\s{2,}", " ", clean).strip()
    out = []
    for raw_val in found:
        val = str(raw_val or "").strip()
        if not val:
            continue
        if re.match(r"^https?://", val, re.I):
            out.append({"url": val})
        else:
            out.append({"query": val})
    return clean, out


def _resolve_pinterest_pin(url, timeout=12):
    """If url is a pinterest.com/pin/... page, extract HD video (.mp4) first, else HD i.pinimg.com image."""
    if not re.search(r"pinterest\.[a-z.]+/pin/", url, re.I):
        return url
    try:
        req = urllib.request.Request(url, headers={"User-Agent": _UA})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            html = resp.read(350_000).decode("utf-8", "ignore")
        for vpat in (
            r'(https://v\d*\.pinimg\.com/videos/[^"\'\s<>]+\.mp4)',
            r'<meta[^>]+property=["\']og:video(?::secure_url)?["\'][^>]+content=["\'](https://[^"\']+\.mp4[^"\']*)["\']',
        ):
            vm = re.search(vpat, html, re.I)
            if vm:
                return vm.group(1)
        for pat in (
            r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\'](https://i\.pinimg\.com/[^"\']+)["\']',
            r'<meta[^>]+content=["\'](https://i\.pinimg\.com/[^"\']+)["\'][^>]+property=["\']og:image["\']',
            r'(https://i\.pinimg\.com/originals/[^"\'\s<>]+)',
            r'(https://i\.pinimg\.com/736x/[^"\'\s<>]+)',
        ):
            m = re.search(pat, html, re.I)
            if m:
                return m.group(1)
    except Exception as e:
        log(f"   ⚠️ Pinterest pin resolve failed: {str(e)[:80]}", show=False)
    return url


def _is_valid_video(path):
    if not os.path.exists(path) or os.path.getsize(path) < 35_000:
        return False
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(path)],
            capture_output=True, text=True, timeout=10,
        )
        return r.returncode == 0 and "video" in (r.stdout or "").lower()
    except Exception:
        return os.path.getsize(path) > 60_000


def _is_valid_image(path):
    if not os.path.exists(path) or os.path.getsize(path) < 12_000:
        return False
    try:
        from PIL import Image
        with Image.open(path) as im:
            w, h = im.size
            im.verify()
        return w >= 200 and h >= 200
    except Exception:
        return False


def _download_file(url, dest_base, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": _UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        ctype = (resp.headers.get("Content-Type") or "").lower()
        if "text/html" in ctype:
            return None, "html"
        data = resp.read(45_000_000)
    if not data:
        return None, "empty"
    ext = ".jpg"
    kind = "image"
    low_u = url.lower().split("?", 1)[0]
    if "video/" in ctype or low_u.endswith((".mp4", ".mov", ".webm", ".mkv")):
        ext = ".mp4" if not low_u.endswith(".webm") else ".webm"
        kind = "video"
    elif "png" in ctype or low_u.endswith(".png"):
        ext = ".png"
    elif "webp" in ctype or low_u.endswith(".webp"):
        ext = ".webp"
    out = Path(f"{dest_base}{ext}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    if kind == "video" and _is_valid_video(out):
        return out, "video"
    if kind == "image" and _is_valid_image(out):
        return out, "image"
    try:
        out.unlink(missing_ok=True)
    except Exception:
        pass
    return None, "invalid"


def _download_yt_clip(url, dest_base):
    out_mp4 = Path(f"{dest_base}.mp4")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    _extra = []
    try:
        import cookie_jar as _cj
        _extra = list(_cj.yt_args(url) or [])
    except Exception:
        _extra = ["--extractor-args", "youtube:player_client=tv,mweb,web"]
    fmts = [
        "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]/best",
        "best[ext=mp4]/best",
    ]
    for _fmt in fmts:
        cmd = [
            "yt-dlp", "--no-playlist", "--quiet", "--no-warnings",
            *_extra,
            "-f", _fmt,
            "--merge-output-format", "mp4",
            "--download-sections", "*0-12",
            "-o", str(out_mp4),
            url,
        ]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
            if r.returncode == 0 and _is_valid_video(out_mp4):
                return out_mp4
        except Exception:
            pass
    return None


def fetch_hermes_visual(spec, line_idx, work_dir, style=None):
    """Download & validate Hermes-curated video/Pinterest/image URL for line_idx."""
    if not bridge_enabled(style) or not spec:
        return None
    url = str(spec.get("url") or "").strip()
    if not url:
        return None

    media_dir = Path(work_dir) / "hermes_media"
    media_dir.mkdir(parents=True, exist_ok=True)
    dest_base = media_dir / f"line_{line_idx:03d}"

    # 1. Video platforms (YouTube / Shorts / Vimeo / etc.) via yt-dlp
    if re.search(r"(youtube\.com|youtu\.be|vimeo\.com|pexels\.com/video|pixabay\.com/videos|x\.com/[^/]+/status|twitter\.com/[^/]+/status)", url, re.I):
        vid = _download_yt_clip(url, dest_base)
        if vid:
            return {
                "kind": "video",
                "path": str(vid),
                "credit": "Hermes Curated Video",
                "src": "hermes_curated_video",
                "score": 0.99,
                "_hermes_locked": True,
            }

    # 2. Pinterest pin page -> resolve to HD i.pinimg.com image
    resolved = _resolve_pinterest_pin(url)
    path, kind = _download_file(resolved, dest_base)
    if path and kind in ("video", "image"):
        src = "hermes_pinterest" if "pinimg.com" in resolved or "pinterest" in url.lower() else f"hermes_curated_{kind}"
        return {
            "kind": kind,
            "path": str(path),
            "credit": "Pinterest HD (Hermes)" if "pinterest" in src else "Hermes Curated",
            "src": src,
            "score": 0.99 if kind == "video" else 0.96,
            "_hermes_locked": True,
        }
    return None


def pinterest_fallback_search(query, line_idx, work_dir, style=None):
    """Fallback to HD Pinterest public image when no video was found for a line."""
    if not pinterest_first_enabled(style) or not query:
        return None
    try:
        import web_sources
        cands = web_sources.pinterest_public_images(str(query)[:80], n=5) or []
    except Exception:
        return None
    media_dir = Path(work_dir) / "hermes_media"
    media_dir.mkdir(parents=True, exist_ok=True)
    for idx, c in enumerate(cands[:4]):
        u = str(c.get("url") or "").strip()
        if not u.startswith("http"):
            continue
        path, kind = _download_file(u, media_dir / f"pin_{line_idx:03d}_{idx}")
        if path and kind == "image":
            return {
                "kind": "image",
                "path": str(path),
                "credit": c.get("credit") or f"Pinterest – {str(query)[:40]}",
                "src": "pinterest_hd_fallback",
                "score": 0.88,
                "_real_subject": True,
            }
    return None
