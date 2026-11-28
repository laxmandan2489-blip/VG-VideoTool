"""v4.37 AUTOMATIC HINDI COUNTDOWN ENGINE — Raw Viral Clip -> Frame-Synced Hindi Documentary Short!

100% FREE, Zero-Card, Copyright-Safe Pipeline:
  1. Downloads raw user-recorded viral clip (Reddit / X-Twitter / YouTube) via yt-dlp & MUTES original audio (zero music claims!).
  2. Extracts 6 evenly-spaced keyframes and uses Gemini Vision to write a 100% frame-synced Hindi Countdown script
     + 2-3 transparent PNG object popup cues (e.g., gold chain, pigeon, police badge, red highlight callout).
  3. Generates Locked "Charon" Hindi voiceover + subtle BGM + pop/whoosh SFX.
  4. Renders crisp floating PNG/editorial callout overlays directly over the moving viral video (Smart Frame Fit — zero crop/over-zoom!)
     + 0-3s 5-word Viral Hook Title + bold Hindi Countdown captions.
  5. Writes standard final MP4 + metadata/upload kit so Telegram auto-sends video + 1-tap Publish / 3/Day Auto-Schedule card.
"""
import base64
import json
import os
import re
import subprocess
import urllib.parse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from common import ASSETS, OUT, TOOL, WORK, duration, log, run, yes


def _download_viral_clip(url, out_mp4, keys=None, fallback_query=""):
    """v5.4.6: Download raw viral clip via yt-dlp using cookie_jar (YT_COOKIES/X_COOKIES/YTDLP_PROXY) + player_client fallback + Pixabay HD backup."""
    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    if out_mp4.exists() and out_mp4.stat().st_size > 20000:
        return _trim_55s(out_mp4)

    kind = "x" if any(d in str(url).lower() for d in ("x.com", "twitter.com")) else "youtube"
    cj_args = []
    try:
        import cookie_jar
        cj_args = list(cookie_jar.args(kind) or [])
    except Exception:
        cj_args = []

    attempts = [
        cj_args,
        cj_args + ["--extractor-args", "youtube:player_client=tv_embedded,android_vr,ios"],
        ["--extractor-args", "youtube:player_client=tv_embedded,ios"],
    ]
    last_err = ""
    for extra_args in attempts:
        cmd = [
            "yt-dlp", "--no-playlist", "--no-warnings", *extra_args,
            "-f", "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]/best",
            "--merge-output-format", "mp4",
            "-o", str(out_mp4),
            url,
        ]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if out_mp4.exists() and out_mp4.stat().st_size > 20000:
                return _trim_55s(out_mp4)
            for cand in out_mp4.parent.glob(out_mp4.stem + ".*"):
                if cand.stat().st_size > 20000:
                    run(["ffmpeg", "-y", "-v", "error", "-i", str(cand), "-c:v", "libx264", "-preset", "veryfast", "-an", str(out_mp4)])
                    if out_mp4.exists() and out_mp4.stat().st_size > 20000:
                        return _trim_55s(out_mp4)
            last_err = (r.stderr or r.stdout or "")[:200]
        except Exception as _e:
            last_err = str(_e)[:200]

    # Zero-crash backup: if YouTube cookies expired/bot-blocked, fetch real moving HD video from Pixabay!
    pkey = (keys or {}).get("PIXABAY") or os.environ.get("PIXABAY_KEY") or ""
    if pkey and fallback_query:
        try:
            import sources
            vids = sources.pixabay_videos(fallback_query, pkey) or sources.pixabay_videos("wildlife amazing nature", pkey)
            for v in vids[:3]:
                p = sources.download(v)
                if p and Path(p).exists() and Path(p).stat().st_size > 20000:
                    import shutil as _sh
                    _sh.copy2(p, out_mp4)
                    log(f"   ⚠️ YouTube bot-check aaya — Pixabay HD moving video backup use kiya ✓")
                    return _trim_55s(out_mp4)
        except Exception:
            pass
    raise RuntimeError(f"Viral clip download failed: {last_err}")


def _trim_55s(mp4_path):
    """v5.4.5: Cap raw clip to first 55s BEFORE keyframe extraction so 4-min YT CC clips match 45-55s Short commentary!"""
    try:
        _raw_dur = float(duration(mp4_path) or 0)
        if _raw_dur > 58.0:
            _trim = mp4_path.with_name(mp4_path.stem + "_55s.mp4")
            run(["ffmpeg", "-y", "-v", "error", "-i", str(mp4_path), "-t", "55", "-c", "copy", str(_trim)])
            if _trim.exists() and _trim.stat().st_size > 20000:
                _trim.replace(mp4_path)
    except Exception:
        pass
    return mp4_path


def _extract_keyframes(mp4_path, kf_dir, count=6):
    kf_dir = Path(kf_dir)
    kf_dir.mkdir(parents=True, exist_ok=True)
    d = max(2.0, float(duration(mp4_path) or 15.0))
    frames = []
    for idx in range(count):
        ts = max(0.2, min(d - 0.2, d * (idx + 0.5) / count))
        fp = kf_dir / f"kf_{idx:02d}.jpg"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(mp4_path),
             "-frames:v", "1", "-vf", "scale=512:-2", "-q:v", "4", str(fp)],
            capture_output=True, timeout=20,
        )
        if fp.exists() and fp.stat().st_size > 2000:
            frames.append(fp)
    return frames


def _vision_script_from_clip(frames, title_hint, category_hint, keys):
    """Ask Gemini Vision to watch the actual keyframes and write a 100% frame-synced Hindi Countdown script + PNG popup cues."""
    import requests
    gkey = (keys or {}).get("GEMINI") or os.environ.get("GEMINI_KEY") or ""
    prompt = (
        "You are the lead Hindi scriptwriter for 'Hindi Countdown' & 'The Viral Gyaan' (10M+ subs style).\n"
        "Look closely at these 6 chronological frames from a real viral video clip.\n"
        f"Context hint: {title_hint or 'viral real-life incident'} | Category: {category_hint or 'general'}.\n"
        "Write a thrilling, 100% accurate, frame-synced 40-50 second Hindi YouTube Short commentary script.\n"
        "STRICT RULES:\n"
        "1. Write 7 to 9 punchy Hindi (Devanagari) lines that describe EXACTLY what happens in these frames (start with a 2-second scroll-stopper hook like 'ज़रा ध्यान से देखिए...' or 'कैमरे में कैद हुआ यह चौंकाने वाला नज़ारा!').\n"
        "2. End with a short 1-line CTA ('ऐसे ही चौंकाने वाले असली वीडियो देखने के लिए अभी सब्सक्राइब करें!').\n"
        "3. Pick 2 to 3 concrete visual objects mentioned in the script (e.g., gold chain, pigeon, thief, police badge, camera, wild animal) for floating PNG cutout popups over the moving video.\n"
        "4. Return STRICT JSON ONLY (no markdown):\n"
        '{"title": "3-5 word Hindi hook title", "category": "animals|crime|science|news|history", '
        '"lines": ["line 1...", "line 2..."], '
        '"popups": [{"time_pct": 0.24, "label": "SHORT LABEL", "search": "2-3 English noun words"}, {"time_pct": 0.56, "label": "SHORT LABEL", "search": "2-3 English noun words"}]}'
    )
    if gkey and frames:
        parts = [{"text": prompt}]
        for fp in frames[:6]:
            b64 = base64.b64encode(fp.read_bytes()).decode("ascii")
            parts.append({"inline_data": {"mime_type": "image/jpeg", "data": b64}})
        for mdl in ("gemini-2.5-flash", "gemini-2.5-flash-lite"):
            try:
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{mdl}:generateContent",
                    params={"key": gkey},
                    json={"contents": [{"parts": parts}], "generationConfig": {"temperature": 0.4, "responseMimeType": "application/json"}},
                    timeout=55,
                )
                if r.status_code == 200:
                    raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                    data = json.loads(re.sub(r"^```[a-zA-Z]*|```$", "", raw.strip()).strip())
                    if isinstance(data, dict) and isinstance(data.get("lines"), list) and len(data["lines"]) >= 4:
                        return data
            except Exception as e:
                log(f"   (vision script {mdl} skip: {str(e)[:70]})", show=False)

    # Safe text fallback via app/ai.py if Vision unavailable
    try:
        import ai
        data = ai.ask_json(gkey, [prompt + f"\n(No images attached — base script on: {title_hint})"], temperature=0.4)
        if isinstance(data, dict) and isinstance(data.get("lines"), list) and len(data["lines"]) >= 4:
            return data
    except Exception:
        pass
    # v5.4.5: Free Groq / OpenRouter Vision backup before generic fallback!
    try:
        import free_ai as _fai
        _bk = {k: v for k, v in (keys or {}).items() if k in ("GROQ", "OPENROUTER") and v}
        if _bk and frames:
            _imgs = [Path(fp).read_bytes() for fp in frames[:3] if Path(fp).exists()]
            if _imgs:
                _ftxt, _fwho = _fai.ask_vision(_bk, prompt + "\nReply with valid JSON only.", _imgs)
                if _ftxt:
                    _fm = re.search(r"\{[\s\S]*\}", _ftxt)
                    if _fm:
                        _fd = json.loads(_fm.group(0))
                        if isinstance(_fd.get("lines"), list) and len(_fd["lines"]) >= 4:
                            log(f"   ✓ Viral Clip Vision script via {_fwho} backup", show=False)
                            return _fd
    except Exception as _fve:
        log(f"   (viral_clip Groq vision backup skip: {_fve})", show=False)

    return {
        "title": (title_hint or "असली वायरल नज़ारा")[:32],
        "category": category_hint or "general",
        "lines": [
            "ज़रा इस असली वीडियो को ध्यान से देखिए, जो कैमरे में कैद हुआ उसने सबको हैरान कर दिया!",
            "शुरुआत में सब कुछ बिल्कुल सामान्य लग रहा था, लेकिन अगले ही पल पूरा नज़ारा बदल गया।",
            "लोगों को अपनी आंखों पर यकीन नहीं हुआ जब उन्होंने यह चौंकाने वाला मोड़ देखा।",
            "सोशल मीडिया पर यह असली क्लिप तेजी से वायरल हो गई और लाखों लोगों ने इसे शेयर किया।",
            "ऐसे ही चौंकाने वाले असली वीडियो देखने के लिए अभी सब्सक्राइब करें!",
        ],
        "popups": [],
    }


def _make_popup_badge_png(search_q, label_txt, out_png, keys=None):
    """Fetch clean real photo/illustration from Pixabay/Wikimedia and turn it into a crisp transparent circular
    Hindi-Countdown-style floating PNG callout badge with glowing gold ring + label + red arrow!"""
    import requests
    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    img_obj = None
    px_key = (keys or {}).get("PIXABAY") or os.environ.get("PIXABAY_KEY") or ""
    if px_key and search_q:
        try:
            r = requests.get(
                "https://pixabay.com/api/",
                params={"key": px_key, "q": search_q[:60], "image_type": "all", "per_page": 5, "safesearch": "true"},
                timeout=12,
            )
            if r.status_code == 200:
                hits = r.json().get("hits") or []
                for h in hits:
                    u = h.get("webformatURL") or h.get("previewURL")
                    if u:
                        ir = requests.get(u, timeout=12)
                        if ir.status_code == 200 and len(ir.content) > 4000:
                            import io
                            img_obj = Image.open(io.BytesIO(ir.content)).convert("RGBA")
                            break
        except Exception:
            pass

    BW, BH = 340, 390
    canvas = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    cx, cy, rad = BW // 2, 162, 128

    # Soft drop shadow behind floating circular cutout
    sh = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.ellipse([cx - rad - 6, cy - rad + 8, cx + rad + 6, cy + rad + 20], fill=(0, 0, 0, 165))
    sh = sh.filter(ImageFilter.GaussianBlur(12))
    canvas = Image.alpha_composite(canvas, sh)
    d = ImageDraw.Draw(canvas)

    # Outer glowing gold documentary ring
    d.ellipse([cx - rad - 8, cy - rad - 8, cx + rad + 8, cy + rad + 8], fill=(250, 204, 21, 255))
    d.ellipse([cx - rad - 2, cy - rad - 2, cx + rad + 2, cy + rad + 2], fill=(16, 22, 34, 255))

    if img_obj is not None:
        iw, ih = img_obj.size
        side = min(iw, ih)
        crop = img_obj.crop(((iw - side) // 2, (ih - side) // 2, (iw + side) // 2, (ih + side) // 2)).resize((rad * 2, rad * 2), Image.LANCZOS)
        mask = Image.new("L", (rad * 2, rad * 2), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, rad * 2, rad * 2], fill=255)
        canvas.paste(crop, (cx - rad, cy - rad), mask)
    else:
        d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(24, 34, 52, 245))
        d.ellipse([cx - 56, cy - 56, cx + 56, cy + 56], outline=(239, 68, 68, 255), width=10)

    # Label pill underneath the floating circular PNG
    lbl = str(label_txt or search_q or "HIGHLIGHT").strip().upper()[:18]
    font_p = ASSETS / "fonts" / "Poppins-ExtraBold.ttf"
    try:
        fnt = ImageFont.truetype(str(font_p), 26) if font_p.exists() else ImageFont.load_default()
    except Exception:
        fnt = ImageFont.load_default()
    tw = int(d.textlength(lbl, font=fnt))
    pw = min(BW - 16, tw + 36)
    px0 = (BW - pw) // 2
    py0 = cy + rad + 16
    d.rounded_rectangle([px0, py0, px0 + pw, py0 + 48], radius=24, fill=(239, 68, 68, 250), outline=(255, 255, 255, 230), width=2)
    d.text((BW // 2, py0 + 24), lbl, font=fnt, fill=(255, 255, 255, 255), anchor="mm")

    canvas.save(out_png, format="PNG")
    return out_png


def run_viral_clip_pipeline(clip_url, title_hint, category_hint, style, keys, work):
    """End-to-end Hindi Countdown Short builder: returns final MP4 path + writes upload kit."""
    import voice, render, hf_hook, meta

    W, H = 1080, 1920
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    log(f"🔥 Hindi Countdown Mode shuru! Clip: {clip_url[:70]}")

    # 1. Download raw viral clip (muted for 100% copyright safety)
    raw_clip = _download_viral_clip(clip_url, work / "viral_raw.mp4", keys=keys, fallback_query=(title_hint or category_hint or "amazing moment"))
    clip_dur = max(3.0, float(duration(raw_clip) or 15.0))
    log(f"   ✓ Raw viral clip ready ({clip_dur:.1f}s, original audio muted)")

    # 2. Extract 6 keyframes + Gemini Vision frame-synced Hindi script + PNG popup cues
    kfs = _extract_keyframes(raw_clip, work / "kfs", count=6)
    plan_data = _vision_script_from_clip(kfs, title_hint, category_hint, keys)
    lines = [str(x).strip() for x in (plan_data.get("lines") or []) if str(x).strip()]
    hook_title = str(plan_data.get("title") or title_hint or "असली वायरल नज़ारा").strip()
    popups = plan_data.get("popups") or []
    log(f"   ✓ Frame-synced Hindi script ready ({len(lines)} lines, {len(popups)} PNG popups)")

    # 3. Generate Locked Charon Voiceover
    voice.reset_tts_lock()
    res = voice.gemini_voice_checked(lines, style, work, keys.get("GEMINI", ""))
    if not res:
        res = voice.ai_voice(lines, style, work)
    wav, sents = res
    total = float(duration(wav) or 45.0) + 0.5

    # 4. Build floating PNG cutout badges + SFX cues
    popup_files = []
    sfx_events = [(0.08, "sfx", ("whoosh", 0.42))]
    for pi, pop in enumerate(popups[:3]):
        try:
            tpct = max(0.18, min(0.82, float(pop.get("time_pct") or (0.25 + pi * 0.25))))
            t_start = round(total * tpct, 2)
            t_end = round(min(total - 1.2, t_start + 3.2), 2)
            png_p = _make_popup_badge_png(pop.get("search", ""), pop.get("label", ""), work / f"popup_{pi}.png", keys=keys)
            pos_x = "W-w-36" if (pi % 2 == 0) else "36"
            pos_y = "240"
            popup_files.append((png_p, t_start, t_end, pos_x, pos_y))
            sfx_events.append((t_start, "sfx", ("ding", 0.40)))
        except Exception as _pe:
            log(f"   (popup {pi} skip: {_pe})", show=False)

    # 5. Prepare 0-3s 5-Word Viral Hook Title + Captions + Audio Mix
    ass = work / "captions.ass"
    hfh = work / "hook_hf.webm"
    hook_ok = False
    try:
        from translit import word as _tw
        _t2 = " ".join(_tw(w) for w in hook_title.split()[:5])
        if hf_hook.render_hook("VIRAL CLIP", _t2, hfh, W=W, H=H, badge="VIRAL CLIP", accent="#FACC15"):
            hook_ok = True
    except Exception:
        pass

    render.write_ass(sents, ass, style, total, [], None, [], endscreen=False, extra=[])
    from common import copy_font
    copy_font(render.FONT, work / "fonts" / render.FONT.name)
    for _fn in ("Poppins-ExtraBold.ttf", "Mukta-ExtraBold.ttf", "BebasNeue-Regular.ttf", "Poppins-SemiBold.ttf"):
        if (ASSETS / "fonts" / _fn).exists():
            copy_font(ASSETS / "fonts" / _fn, work / "fonts" / _fn)

    audio_mix = work / "mix.wav"
    render.mix_audio(wav, sents, [], [], style, audio_mix, total, extra=sfx_events)

    # 6. Composite Moving Viral Video (Smart Frame Fit + Muted Original Audio) + PNG Popups + Hook + Captions
    cw, ch = render._dims(raw_clip)
    ar = (cw / ch) if (cw and ch) else 1.77
    if ar >= 1.15:
        bh = min(H, int(W / ar * 1.10) // 2 * 2)
        y_off = max(0, int((H - bh) / 2 - H * 0.05))
        base_f = (
            f"[0:v]setpts=PTS-STARTPTS,fps={render.FPS},split[bg0][fg0];"
            f"[bg0]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=24,eq=brightness=-0.14[bg];"
            f"[fg0]scale={W}:{bh}:force_original_aspect_ratio=increase,crop={W}:{bh}[fg];"
            f"[bg][fg]overlay=(W-w)/2:{y_off},eq=contrast=1.06:saturation=1.08,vignette=angle=PI/5[v0]"
        )
    else:
        base_f = (
            f"[0:v]setpts=PTS-STARTPTS,fps={render.FPS},scale={W}:{H}:force_original_aspect_ratio=increase,"
            f"crop={W}:{H},eq=contrast=1.06:saturation=1.08,vignette=angle=PI/5[v0]"
        )

    inputs = ["-stream_loop", "-1", "-i", str(raw_clip), "-i", str(audio_mix)]
    fc_parts = [base_f]
    cur_v = "v0"
    in_idx = 2

    if hook_ok and hfh.exists():
        inputs += ["-c:v", "libvpx-vp9", "-i", str(hfh)]
        fc_parts.append(f"[{cur_v}][{in_idx}:v]overlay=0:0:eof_action=pass[vhk]")
        cur_v = "vhk"
        in_idx += 1

    for pi, (png_p, ts, te, px, py) in enumerate(popup_files):
        inputs += ["-loop", "1", "-i", str(png_p)]
        nxt = f"vp{pi}"
        fc_parts.append(
            f"[{in_idx}:v]format=rgba,fade=t=in:st={ts:.2f}:d=0.22:alpha=1,fade=t=out:st={max(ts+0.3, te-0.25):.2f}:d=0.22:alpha=1[pop{pi}];"
            f"[{cur_v}][pop{pi}]overlay={px}:{py}:enable='between(t,{ts:.2f},{te:.2f})':shortest=1[{nxt}]"
        )
        cur_v = nxt
        in_idx += 1

    ass_esc = str(ass).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    fonts_esc = str(work / "fonts").replace("\\", "/").replace(":", "\\:")
    fc_parts.append(f"[{cur_v}]subtitles='{ass_esc}':fontsdir='{fonts_esc}'[vout]")

    OUT.mkdir(parents=True, exist_ok=True)
    safe_slug = re.sub(r"[^\w\u0900-\u097F]+", "_", hook_title).strip("_")[:36] or "viral_countdown"
    out_mp4 = OUT / f"{safe_slug}_SHORT.mp4"
    cmd = (
        ["ffmpeg", "-y", "-v", "error"]
        + inputs
        + ["-filter_complex", ";".join(fc_parts), "-map", "[vout]", "-map", "1:a",
           "-t", f"{total:.2f}", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-c:a", "aac", "-b:a", "192k", "-shortest"]
        + render.enc_args(style)
        + [str(out_mp4)]
    )
    run(cmd)
    log(f"✅ Hindi Countdown Short ready: {out_mp4.name} ({total:.1f}s) ✓")

    # Write upload kit metadata + Reel Cover/Story so Telegram auto-sends 1-tap Publish / Auto-Schedule card!
    try:
        md = None
        try:
            md = meta.make_meta(lines, hook_title, keys.get("GEMINI"), style)
        except Exception:
            pass
        if not isinstance(md, dict):
            md = {
                "titles": [hook_title],
                "title": hook_title,
                "description": "\n".join(lines[:3]) + "\n\n#shorts #viral #hindicountdown #theviralgyaan",
                "tags": ["shorts", "viral", "hindi facts", "hindi countdown", "the viral gyaan"],
            }
        tsrc = [(str(raw_clip), "video")]
        meta.upload_kit(
            out_mp4, md, [f"Source clip: {clip_url}"], style, work,
            ai_voice=True, frame_src=out_mp4, chapters=[],
            srcs=tsrc, key=keys.get("GEMINI"), topic=hook_title,
        )
        try:
            meta.make_reel_cover_and_story(
                out_mp4, md, out_mp4.with_suffix(""), work,
                srcs=tsrc, category=(category_hint or "viral"),
            )
        except Exception as _se:
            log(f"   (reel cover/story skip: {_se})", show=False)
        try:
            meta.to_drive(out_mp4, style)
        except Exception:
            pass
    except Exception as _me:
        log(f"   (upload_kit note: {_me})", show=False)
    # v5.4.2: Write VG_RESULT JSON for cloud_run.py (1-tap Publish Card gets Viral Title + Reel Cover + IG Story!)
    try:
        _res_p = os.environ.get("VG_RESULT")
        if _res_p:
            _rc_p = out_mp4.with_suffix("")
            _rc_jpg = Path(f"{_rc_p}_reel_cover.jpg")
            _st_jpg = Path(f"{_rc_p}_ig_story.jpg")
            Path(_res_p).write_text(json.dumps({
                "video": str(out_mp4),
                "meta": md if isinstance(locals().get("md"), dict) else {"titles": [hook_title], "title": hook_title},
                "category": category_hint or "viral",
                "reel_cover": str(_rc_jpg) if _rc_jpg.exists() else "",
                "ig_story": str(_st_jpg) if _st_jpg.exists() else "",
            }, ensure_ascii=False), encoding="utf-8")
    except Exception as _re_e:
        log(f"   (VG_RESULT write note: {_re_e})", show=False)
    return out_mp4
