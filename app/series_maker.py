"""v6.5 CATEGORY-WISE PARTS SERIES ENGINE (5-6 min 16:9 Long Video – Hindi Countdown Style).

Reuses existing viral_clip_maker.py sourcing (_x_candidates, _x_download, _download_viral_clip,
_reddit_backup, _quality, _extract_keyframes, _vision_script_from_clip). NO new downloader.
Tracks used clip IDs in seekha/series_state.json + clip_library/x_used.json.
Stops cleanly with Hindi reason if < 5 clean clips pass quality gate.
Switch off via style.txt: series_mode = nahi
"""
import datetime
import json
import os
import re
import subprocess
import time
from pathlib import Path

from common import ASSETS, TOOL, log, run, yes

SERIES_CATALOG = {
    "chori_kaand": {
        "name": "Chori Kaand",
        "x_queries": ["caught stealing cctv karma", "thief caught on camera", "chor pakda gaya cctv"],
        "yt_queries": ["thief caught on cctv instant karma", "funny thief fail caught on camera"],
        "reddit_cat": "chor",
    },
    "police_kaand": {
        "name": "Police Kaand",
        "x_queries": ["police chase instant karma", "police caught thief cctv", "indian police viral video"],
        "yt_queries": ["police chase caught on camera", "instant karma police viral"],
        "reddit_cat": "chor",
    },
    "instant_karma": {
        "name": "Instant Karma",
        "x_queries": ["instant karma caught on camera", "instant regret cctv", "road rage instant karma"],
        "yt_queries": ["instant karma caught on camera", "instant regret viral clip"],
        "reddit_cat": "viral",
    },
    "shocking_moments": {
        "name": "Shocking Moments",
        "x_queries": ["shocking moment caught on camera", "unbelievable cctv footage", "lucky escape cctv"],
        "yt_queries": ["shocking moments caught on camera", "unbelievable cctv escape"],
        "reddit_cat": "viral",
    },
    "janwar_kaand": {
        "name": "Wildlife & Rescue Kaand",
        "x_queries": ["wildlife hunting caught on camera", "dog saves child OR stops thief cctv", "wild animal attack rescue caught on camera"],
        "yt_queries": ["wildlife hunting caught on camera shorts", "dog stops thief cctv rescue shorts"],
        "reddit_cat": "animals",
    },
    "science_kaand": {
        "name": "Science Kaand",
        "x_queries": ["science experiment caught on camera", "engineering machine physics viral", "rare natural phenomenon caught on camera"],
        "yt_queries": ["amazing science experiment caught on camera shorts", "rare physics phenomenon real footage shorts"],
        "reddit_cat": "science",
    },
    "history_kaand": {
        "name": "History Kaand",
        "x_queries": ["rare historical footage restored", "unseen vintage archive footage", "historic moment caught on camera"],
        "yt_queries": ["rare historical footage caught on camera shorts", "unseen vintage film archive shorts"],
        "reddit_cat": "history",
    },
}

BANNED_VIRAL_RE = re.compile(
    r"(cute\s*(dog|cat|puppy|kitten|pet|animal|moment)|funny\s*(dog|cat|animal|pet|fail|meme)|"
    r"adorable|wholesome\s*pet|laughing|try\s*not\s*to\s*laugh|comedy\s*skit|prank|"
    r"did\s*you\s*know|top\s*10|top\s*5|amazing\s*facts|facts?\s*about|unknown\s*facts|"
    r"explained\s*in\s*hindi|fact\s*video|shorts\s*facts|mind\s*blowing\s*facts)",
    re.I,
)


def _is_banned_clip_text(txt, strict=True):
    return bool(strict and BANNED_VIRAL_RE.search(txt or ""))


def _yt_short_clip_download(query, out_mp4, used, strict=True, max_dur=115, timeout_s=90):
    """v6.32: Fast, hang-proof YouTube short-clip fetcher (<=115s only, no 1-hour .part downloads)."""
    import sys as _sys
    import cookie_jar
    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    ck = list(cookie_jar.args("youtube") or [])
    log(f"   🔎 Series YT short search: {query[:55]} (max {max_dur}s)")
    try:
        r = subprocess.run(
            [_sys.executable, "-m", "yt_dlp", "--no-warnings", "--flat-playlist", "-J"] + ck + [f"ytsearch6:{query}"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=35, stdin=subprocess.DEVNULL,
        )
        entries = (json.loads(r.stdout or "{}").get("entries") or []) if r.returncode == 0 else []
    except Exception as e:
        log(f"   ⚠️ Series YT search skip ({query[:35]}): {str(e)[:80]}", show=True)
        return None
    for e in entries:
        vid = str(e.get("id") or "").strip()
        title = str(e.get("title") or "").strip()
        dur = float(e.get("duration") or 0)
        url = f"https://www.youtube.com/watch?v={vid}" if vid else ""
        if not vid or url in used:
            continue
        if dur and (dur < 8 or dur > max_dur):
            continue
        if _is_banned_clip_text(title, strict=strict):
            log(f"   🚫 Series YT skip (cute/fact filter): {title[:55]}", show=True)
            continue
        try:
            if out_mp4.exists():
                out_mp4.unlink()
            dr = subprocess.run(
                [_sys.executable, "-m", "yt_dlp", "--no-warnings", "--no-playlist", "--no-part",
                 "-f", "best[ext=mp4][height<=1080]/best[height<=1080]/best",
                 "--max-filesize", "45M", "--download-sections", "*0-55",
                 "--merge-output-format", "mp4", "-o", str(out_mp4)] + ck + [url],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout_s, stdin=subprocess.DEVNULL,
            )
            if dr.returncode == 0 and out_mp4.exists() and out_mp4.stat().st_size > 20000:
                return {"url": url, "title": title, "uploader": str(e.get("uploader") or e.get("channel") or "youtube_creator")}
        except Exception as de:
            log(f"   ⚠️ Series YT download timeout/fail ({vid}): {str(de)[:80]}", show=True)
            out_mp4.unlink(missing_ok=True)
    return None

STATE_PATH = TOOL / "seekha" / "series_state.json"


def load_series_state():
    """Load seekha/series_state.json -> {series_key: {part, used, last}}."""
    if STATE_PATH.exists():
        try:
            d = json.loads(STATE_PATH.read_text(encoding="utf-8"))
            if isinstance(d, dict):
                return d
        except Exception as e:
            log(f"   ⚠️ series_state.json read error: {e}")
    return {}


def save_series_state(state):
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _next_part(state, series_key):
    cur = state.get(series_key) or {}
    return int(cur.get("part") or 0) + 1


def _used_ids(state, series_key):
    used = set()
    for _k, v in (state or {}).items():
        if isinstance(v, dict):
            for cid in (v.get("used") or []):
                used.add(str(cid))
    try:
        import viral_clip_maker as vcm
        used |= set(vcm._x_used())
    except Exception:
        pass
    return used


def collect_series_clips(series_key, target_count, work, keys, state, style=None):
    """Collect 6-8 clean quality-passed clips using viral_clip_maker (X -> YouTube CC -> Reddit backup)."""
    import viral_clip_maker as vcm
    cfg = SERIES_CATALOG.get(series_key) or SERIES_CATALOG["chori_kaand"]
    used = _used_ids(state, series_key)
    clips_dir = Path(work) / "series_clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    collected = []
    reasons = []

    _strict = yes((style or {}).get("viral_strict_filter", "haan"))
    # 1) Gather X candidates (v6.32 FIX: pass "q=" prefix + read "tid" key + strict cute/fact filter)
    x_pool = []
    for q in cfg["x_queries"]:
        try:
            _xq = q if str(q).lower().startswith("q=") else f"q={q}"
            cands = vcm._x_candidates(_xq, days=30, min_faves=1500)
            for c in cands or []:
                cid = str(c.get("tid") or c.get("id") or c.get("url") or "")
                txt = str(c.get("text") or c.get("title") or "")
                if _is_banned_clip_text(txt, strict=_strict):
                    continue
                if cid and cid not in used and all(str(x.get("tid") or x.get("id") or "") != cid for x in x_pool):
                    x_pool.append(c)
        except Exception as e:
            log(f"   ⚠️ Series X search skip ({q[:35]}): {str(e)[:80]}", show=True)
            reasons.append(f"X search ({q}): {str(e)[:60]}")
        if len(x_pool) >= target_count + 4:
            break

    # Download & quality-check X candidates
    for c in x_pool:
        if len(collected) >= target_count:
            break
        cid = str(c.get("tid") or c.get("id") or c.get("url") or "")
        out_mp4 = clips_dir / f"clip_{len(collected)+1:02d}.mp4"
        try:
            ok_url = vcm._x_download([c], out_mp4)
            if ok_url and out_mp4.exists():
                q_ok, q_why = vcm._quality(out_mp4)
                if q_ok:
                    used.add(cid)
                    creator = c.get("author") or c.get("user") or ""
                    collected.append({
                        "id": cid,
                        "path": out_mp4,
                        "url": ok_url,
                        "creator": (f"@{creator.lstrip('@')}" if creator else "@unknown"),
                        "title_hint": str(c.get("title") or cfg["name"])[:120],
                        "source": "X",
                    })
                else:
                    reasons.append(f"X clip reject: {q_why}")
                    out_mp4.unlink(missing_ok=True)
        except Exception as e:
            reasons.append(f"X download fail: {str(e)[:60]}")

    # 2) Fill remaining from YouTube short clips (v6.32: <=115s + strict 90s timeout — zero 22-min .part hangs!)
    for yq in cfg["yt_queries"]:
        if len(collected) >= target_count:
            break
        out_mp4 = clips_dir / f"clip_{len(collected)+1:02d}.mp4"
        try:
            meta_yt = _yt_short_clip_download(yq, out_mp4, used, strict=_strict)
            if meta_yt and out_mp4.exists():
                q_ok, q_why = vcm._quality(out_mp4)
                src_url = meta_yt["url"]
                if q_ok and src_url not in used:
                    used.add(src_url)
                    collected.append({
                        "id": src_url,
                        "path": out_mp4,
                        "url": src_url,
                        "creator": "@" + str(meta_yt.get("uploader") or "youtube_creator").replace(" ", ""),
                        "title_hint": meta_yt.get("title") or yq,
                        "source": "YouTube",
                    })
                    log(f"   ✅ Series YT clip #{len(collected)}: {(meta_yt.get('title') or yq)[:55]}", show=True)
                else:
                    reasons.append(f"YT reject: {q_why}")
                    out_mp4.unlink(missing_ok=True)
        except Exception as e:
            log(f"   ⚠️ Series YT fail ({yq[:35]}): {str(e)[:80]}", show=True)
            reasons.append(f"YT fail: {str(e)[:60]}")

    # 3) Reddit backup if still short of target
    tries = 0
    while len(collected) < target_count and tries < 4:
        tries += 1
        out_mp4 = clips_dir / f"clip_{len(collected)+1:02d}.mp4"
        try:
            r_url = vcm._reddit_backup(out_mp4, cfg["reddit_cat"])
            if r_url and out_mp4.exists() and r_url not in used:
                q_ok, q_why = vcm._quality(out_mp4)
                if q_ok:
                    used.add(r_url)
                    collected.append({
                        "id": r_url,
                        "path": out_mp4,
                        "url": r_url,
                        "creator": "@reddit_clip",
                        "title_hint": cfg["name"],
                        "source": "Reddit",
                    })
                else:
                    reasons.append(f"Reddit reject: {q_why}")
                    out_mp4.unlink(missing_ok=True)
            else:
                break
        except Exception as e:
            reasons.append(f"Reddit fail: {str(e)[:60]}")
            break

    return collected, reasons


def _make_card_mp4(title, subtitle, dur, out_mp4, W=1280, H=720, bg_rgb=(16, 16, 20), accent=(230, 30, 30)):
    """Generate crisp torn-paper / countdown reveal card MP4 (16:9, 30fps, silent stereo AAC)."""
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (W, H), bg_rgb)
    d = ImageDraw.Draw(img, "RGBA")
    f_big_p = ASSETS / "fonts" / "Anton-Regular.ttf"
    f_hi_p = ASSETS / "fonts" / "Mukta-ExtraBold.ttf"
    f_big = ImageFont.truetype(str(f_big_p), 96) if f_big_p.exists() else ImageFont.load_default()
    f_sub = ImageFont.truetype(str(f_hi_p), 52) if f_hi_p.exists() else ImageFont.load_default()
    bb = d.textbbox((0, 0), title, font=f_big)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.rounded_rectangle(((W - tw) // 2 - 36, H // 2 - th - 20, (W + tw) // 2 + 36, H // 2 + 12), radius=10, fill=(242, 238, 228, 250))
    d.text(((W - tw) // 2, H // 2 - th - 12), title, font=f_big, fill=(18, 18, 18, 255))
    if subtitle:
        bb2 = d.textbbox((0, 0), subtitle, font=f_sub)
        tw2 = bb2[2] - bb2[0]
        d.rounded_rectangle(((W - tw2) // 2 - 26, H // 2 + 34, (W + tw2) // 2 + 26, H // 2 + 108), radius=10, fill=accent + (250,))
        d.text(((W - tw2) // 2, H // 2 + 40), subtitle, font=f_sub, fill=(255, 255, 255, 255))
    png = Path(out_mp4).with_suffix(".png")
    img.save(png)
    run([
        "ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", f"{dur:.2f}", "-i", str(png),
        "-f", "lavfi", "-t", f"{dur:.2f}", "-i", "anullsrc=r=44100:cl=stereo",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-r", "30", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-shortest", str(out_mp4)
    ])
    return Path(out_mp4)


def _format_clip_16x9_rounded(in_mp4, out_mp4, rank_num, loc_text, dur_max=48.0, W=1280, H=720):
    """Fit vertical or horizontal clip onto PURE BLACK 16:9 canvas with rounded corners (NO blur bars!) + #N badge."""
    from PIL import Image, ImageDraw, ImageFont
    # Probe clip aspect ratio
    pr = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height", "-of", "csv=p=0", str(in_mp4)
    ]).decode().strip().split(",")
    cw, ch = int(pr[0]), int(pr[1])
    if ch > cw:
        # Vertical 9:16 clip centered on pure black 16:9 canvas (NO blur bars!)
        vh = H - 48
        vw = min(int(W * 0.44), int(vh * cw / max(1, ch)))
        vw -= vw % 2; vh -= vh % 2
    else:
        vw = int(W * 0.78); vh = min(H - 64, int(vw * ch / max(1, cw)))
        vw -= vw % 2; vh -= vh % 2
    vx, vy = (W - vw) // 2, (H - vh) // 2
    # Build rounded-corner black overlay mask + #N badge + orange-bar location tag
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(ov, "RGBA")
    d.rounded_rectangle((vx, vy, vx + vw, vy + vh), radius=32, fill=(0, 0, 0, 0))
    # Top-right countdown badge
    f_num_p = ASSETS / "fonts" / "Anton-Regular.ttf"
    f_num = ImageFont.truetype(str(f_num_p), 56) if f_num_p.exists() else ImageFont.load_default()
    badge_col = (255, 190, 20, 250) if rank_num == 1 else (225, 30, 30, 245)
    txt_col = (15, 15, 15, 255) if rank_num == 1 else (255, 255, 255, 255)
    d.rounded_rectangle((W - 138, 28, W - 28, 114), radius=12, fill=badge_col)
    d.text((W - 110, 36), f"#{rank_num}", font=f_num, fill=txt_col)
    # Bottom-left orange-bar location lower-third
    if loc_text:
        f_loc = ImageFont.truetype(str(f_num_p), 30) if f_num_p.exists() else ImageFont.load_default()
        bx, by = 28, H - 96
        d.rectangle((bx, by, bx + 10, by + 64), fill=(255, 107, 0, 255))
        d.rectangle((bx + 10, by, bx + 260, by + 64), fill=(248, 248, 248, 242))
        d.text((bx + 22, by + 14), loc_text.upper()[:18], font=f_loc, fill=(18, 18, 18, 255))
    ov_png = Path(out_mp4).with_suffix(".ov.png")
    ov.save(ov_png)
    fc = (
        f"[0:v]scale={vw}:{vh}:force_original_aspect_ratio=increase,crop={vw}:{vh},"
        f"pad={W}:{H}:{vx}:{vy}:color=black,fps=30[base];"
        f"[base][1:v]overlay=0:0:shortest=1[vout]"
    )
    run([
        "ffmpeg", "-y", "-v", "error", "-t", f"{dur_max:.2f}", "-i", str(in_mp4), "-i", str(ov_png),
        "-filter_complex", fc, "-map", "[vout]", "-map", "0:a?",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k", str(out_mp4)
    ])
    return Path(out_mp4)


def run_series_pipeline(series_key, style, keys, work):
    """End-to-end 5-6 min 16:9 Category-wise Parts Series builder."""
    t_start = time.time()
    style = style or {}
    if not yes(style.get("series_mode", "haan")):
        raise RuntimeError("Series mode style.txt me BAND hai (series_mode = nahi).")
    skey = (series_key or "chori_kaand").strip().lower().replace(" ", "_")
    if skey not in SERIES_CATALOG:
        skey = "chori_kaand"
    cfg = SERIES_CATALOG[skey]
    state = load_series_state()
    part_num = _next_part(state, skey)
    target = int(style.get("series_clips", 6) or 6)
    target = max(5, min(8, target))
    log(f"🎬 SERIES START: {cfg['name']} — Part {part_num} (lakshya: {target} clips)")

    clips, reasons = collect_series_clips(skey, target, work, keys, state, style=style)
    log(f"   ⏱ Clip khoj time: {time.time() - t_start:.1f}s | Mili: {len(clips)} saaf clips")
    if len(clips) < 5:
        wajah = "; ".join(reasons[:4]) or "kam quality / cookies missing"
        raise RuntimeError(f"Series ruki: sirf {len(clips)} saaf clips mili (kam se kam 5 chahiye). Wajah: {wajah}")

    # Analyze each clip via existing viral_clip_maker vision script (frames dekh ke)
    import viral_clip_maker as vcm
    segments = []
    credits_lines = []
    top_hook_words = cfg["name"]
    total_n = len(clips)

    # 1) Hook (10-12s teaser from #1 best clip)
    hook_mp4 = Path(work) / "seg_00_hook.mp4"
    _format_clip_16x9_rounded(clips[0]["path"], hook_mp4, 1, "DEKHIYE AAGE...", dur_max=11.0)
    segments.append(hook_mp4)

    # 2) Title Card ("Chori Kaand – Part N")
    title_mp4 = Path(work) / "seg_01_title.mp4"
    _make_card_mp4(cfg["name"].upper(), f"PART {part_num}", 3.0, title_mp4)
    segments.append(title_mp4)

    # 3) Countdown #N down to #1
    for idx, cl in enumerate(clips):
        rank = total_n - idx
        kf_dir = Path(work) / f"kf_{rank:02d}"
        kf_dir.mkdir(parents=True, exist_ok=True)
        loc_txt = ""
        try:
            frames = vcm._extract_keyframes(cl["path"], kf_dir, count=4)
            vdata = vcm._vision_script_from_clip(frames, cl["title_hint"], skey, keys) or {}
            loc_txt = str(vdata.get("location") or "").strip()
            if rank == 1 and vdata.get("hook"):
                top_hook_words = " ".join(str(vdata["hook"]).split()[:6])
        except Exception as e:
            log(f"   ⚠️ Clip #{rank} vision script skip: {str(e)[:80]}")

        # 0.5s Number Reveal card
        rev_mp4 = Path(work) / f"seg_rev_{rank:02d}.mp4"
        _make_card_mp4(f"NUMBER {rank}", cfg["name"].upper(), 0.5, rev_mp4)
        segments.append(rev_mp4)

        # Formatted 16:9 rounded clip (35-48s)
        seg_mp4 = Path(work) / f"seg_clip_{rank:02d}.mp4"
        _format_clip_16x9_rounded(cl["path"], seg_mp4, rank, loc_txt or cl["source"], dur_max=45.0)
        segments.append(seg_mp4)
        credits_lines.append(f"#{rank} {cl['creator']} — {cl['url']}")

    # 4) End Teaser ("Part N+1 me..." + Subscribe)
    end_mp4 = Path(work) / "seg_99_end.mp4"
    _make_card_mp4(f"PART {part_num + 1} ME...", "SUBSCRIBE KAREIN • THE VIRAL GYAAN", 4.5, end_mp4)
    segments.append(end_mp4)

    # Join all segments cleanly with non-repeating transitions via cine.transitions
    out_dir = TOOL / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
    out_mp4 = out_dir / f"{ts}_{skey}_Part_{part_num}.mp4"
    lst = Path(work) / "series_concat.txt"
    lst.write_text("\n".join(f"file '{p.resolve()}'" for p in segments) + "\n", encoding="utf-8")
    run([
        "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", str(out_mp4)
    ])

    # Update series_state.json so clips NEVER repeat across parts
    entry = state.get(skey) or {"part": 0, "used": [], "last": ""}
    entry["part"] = part_num
    entry["used"] = list(dict.fromkeys((entry.get("used") or []) + [c["id"] for c in clips]))[-500:]
    entry["last"] = datetime.datetime.now().strftime("%Y-%m-%d")
    state[skey] = entry
    save_series_state(state)

    yt_title = f"{cfg['name']} Part {part_num} | {top_hook_words}"[:95]
    yt_desc = (
        f"{cfg['name']} — Part {part_num} (The Viral Gyaan)\n\n"
        "🎬 All Clips & Creator Credits:\n" + "\n".join(credits_lines)
    )
    # Write cloud result.json so cloud_run.py sends video + credits + thumbnail
    res_p = os.environ.get("VG_RESULT_JSON")
    if res_p:
        Path(res_p).write_text(json.dumps({
            "video": str(out_mp4),
            "category": skey,
            "series_part": part_num,
            "series_credits": credits_lines,
            "meta": {
                "yt_title": yt_title,
                "yt_description": yt_desc,
                "hashtags": ["#TheViralGyaan", f"#{cfg['name'].replace(' ', '')}", f"#Part{part_num}"],
            },
        }, ensure_ascii=False, indent=2), encoding="utf-8")

    elapsed_min = (time.time() - t_start) / 60.0
    log(f"✅ SERIES DONE: {yt_title} | Render time: {elapsed_min:.1f} min (target <= 20 min)")
    return out_mp4
