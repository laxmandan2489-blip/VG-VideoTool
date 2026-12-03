"""v6.0 TRUE HINDI COUNTDOWN ENGINE — Raw Viral Clip -> Authentic Hindi Countdown Short!

100% FREE, Zero-Card, Copyright-Safe Pipeline:
  1. Downloads raw viral clip (X/Twitter, Facebook, Instagram, Reddit, YouTube CC) via yt-dlp & MUTES original audio.
  2. Extracts 6 evenly-spaced keyframes and uses Gemini Vision (Groq/OpenRouter backup) for:
     - Clean-clip watermark/emoji detection (tighter crop if baked-in text/emojis exist)
     - Authentic Hindi Countdown witty desi-humor storytelling (Location -> Setup -> Twist -> Punchline; ZERO robotic frame narration)
     - Structured callouts: `target_circle`, `red_arrow`, `suspect_box`, or `comic_pop`
  3. Generates Locked "Charon" Hindi voiceover + subtle BGM + punchy whoosh/impact/ding SFX.
  4. Renders Authentic Hindi Countdown Look:
     - Pure Deep Black (#000000) studio canvas (ZERO cheap blurry bars!)
     - Rounded-corner video viewport with subtle rim border
     - Bottom-left Location + Date Lower-Third (Yellow Date Pill + Bold White Uppercase CITY, STATE + Orange/Yellow vertical bar)
     - Signature Red Hand-Drawn Arrow, Dashed Red Target Circle, SUSPECT Tracking Box, and Comic Impact Popups
     - 0-3s 3D cinema hook title + crisp 3-word Hindi Countdown captions
  5. Writes standard final MP4 + metadata/upload kit + VG_RESULT JSON for 1-tap Telegram Publish / Auto-Schedule.
"""
import base64
import json
import math
import os
import re
import subprocess
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from common import ASSETS, OUT, TOOL, WORK, duration, log, run, yes


def _load_font(size, prefer="bold", hindi=False):
    cands = []
    if hindi:
        cands += [
            ASSETS / "fonts" / "Mukta-ExtraBold.ttf",
            Path("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"),
            ASSETS / "fonts" / "Poppins-ExtraBold.ttf",
        ]
    elif prefer == "impact":
        cands += [
            ASSETS / "fonts" / "Anton-Regular.ttf",
            ASSETS / "fonts" / "BebasNeue-Regular.ttf",
            ASSETS / "fonts" / "Poppins-ExtraBold.ttf",
        ]
    else:
        cands += [
            ASSETS / "fonts" / "Poppins-ExtraBold.ttf",
            ASSETS / "fonts" / "Mukta-ExtraBold.ttf",
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ]
    cands.append(Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
    for fp in cands:
        if fp.exists():
            try:
                return ImageFont.truetype(str(fp), int(size))
            except Exception:
                pass
    return ImageFont.load_default()


LAST_DL = {"url": "", "title": "", "category": "", "fail_reason": "", "backup": False}
_REDDIT_SUBS = {
    "animals": ["AnimalsBeingGeniuses", "AnimalsBeingBros", "natureismetal"],
    "crime": ["IdiotsInCars", "ConvenientCop", "Dashcam"],
    "science": ["interestingasfuck", "oddlysatisfying", "BeAmazed"],
    "news": ["nextfuckinglevel", "HumansBeingBros", "AbruptChaos"],
    "history": ["Damnthatsinteresting", "BeAmazed"],
}


def _why_fail(kind, err):
    e = str(err or "").lower()
    if "sign in" in e or "bot" in e or "confirm you" in e:
        return f"{kind} ne GitHub server ko 'bot' samajh ke roka – {kind.upper()} cookies naye chahiye"
    if "login" in e or "cookies" in e or "authentication" in e or "nsfw" in e:
        return f"{kind} login maang raha hai – {('X_COOKIES' if kind == 'x' else 'YT_COOKIES')} secret purana/khaali hai"
    if "isn’t available" in e or "isn't available" in e or "not available" in e:
        return (f"{kind} ne kaha 'content available nahi' – ya video hat gayi, ya GitHub server ko roka "
                f"(zyada sambhav: {('X_COOKIES' if kind == 'x' else 'YT_COOKIES')} khaali/purani)")
    if "private" in e or "unavailable" in e or "removed" in e or "404" in e:
        return "video hata di gayi / private hai"
    if "no video" in e:
        return "is post me video nahi mili (shayad sirf photo/text)"
    return (str(err or "pata nahi")[:120]).strip()


def _reddit_posts(sub, why):
    """Reddit ki apni list, phir PullPush mirror. Har raaste ki wajah 'why' me."""
    import requests
    hdr = {"User-Agent": "Mozilla/5.0 (VG-VideoTool/6.3; personal tool)"}
    try:
        r = requests.get(f"https://www.reddit.com/r/{sub}/top.json", params={"t": "week", "limit": 40}, headers=hdr, timeout=12)
        if r.status_code == 200:
            posts = [c.get("data") or {} for c in ((r.json() or {}).get("data") or {}).get("children") or []]
            if posts:
                return posts
            why.append(f"reddit r/{sub}: 0 post")
        else:
            why.append(f"reddit r/{sub}: HTTP {r.status_code}")
    except Exception as e:
        why.append(f"reddit r/{sub}: {str(e)[:40]}")
    try:
        r = requests.get("https://api.pullpush.io/reddit/search/submission/",
                         params={"subreddit": sub, "size": 25, "sort": "desc"}, headers=hdr, timeout=12)
        posts = ((r.json() or {}).get("data") or []) if r.status_code == 200 else []
        if not posts:
            why.append(f"pullpush r/{sub}: {'0 post' if r.status_code == 200 else 'HTTP ' + str(r.status_code)}")
        return posts
    except Exception as e:
        why.append(f"pullpush r/{sub}: {str(e)[:40]}")
    return []


def _reddit_backup(out_mp4, category):
    """Same category ki Reddit video. Return path ya None. Title/link LAST_DL me."""
    subs = _REDDIT_SUBS.get(str(category or "").lower()) or _REDDIT_SUBS["news"]
    why = []
    tried = 0
    for sub in subs:
        for p in _reddit_posts(sub, why):
            rv = ((p or {}).get("media") or (p or {}).get("secure_media") or {}).get("reddit_video") or {}
            if p.get("over_18") or not p.get("is_video") or not rv.get("fallback_url"):
                continue
            if not (6 <= float(rv.get("duration") or 0) <= 90):
                continue
            tried += 1
            if tried > 4:
                break
            link = "https://www.reddit.com" + str(p.get("permalink") or "")
            try:
                subprocess.run(["yt-dlp", "--no-playlist", "--no-warnings", "-f", "bv*+ba/b", "-S", "res:1080,vcodec:h264",
                                "--merge-output-format", "mp4", "-o", str(out_mp4), link],
                               capture_output=True, text=True, timeout=90)
            except Exception:
                pass
            if not (out_mp4.exists() and out_mp4.stat().st_size > 20000):
                try:
                    run(["ffmpeg", "-y", "-v", "error", "-i", str(rv["fallback_url"]).split("?")[0], "-c:v", "libx264",
                         "-preset", "veryfast", "-an", str(out_mp4)])
                except Exception:
                    pass
            if out_mp4.exists() and out_mp4.stat().st_size > 20000:
                q_ok, q_why = _quality(out_mp4)
                if not q_ok:
                    why.append(f"r/{sub}: {q_why}")
                    out_mp4.unlink()
                    continue
                LAST_DL.update(url=link, title=str(p.get("title") or "")[:140], backup=True)
                log(f"   ↪️ Backup: same category ki Reddit clip li (r/{sub}) – script ISI clip ke frames se banegi")
                return _trim_55s(out_mp4)
            why.append(f"r/{sub}: download fail")
    log(f"   ↪️ Reddit backup nahi mila: {'; '.join(why[:6]) or 'koi video post nahi'}")
    return None


X_QUERIES = {
    "animals": '(wildlife hunting OR lion OR tiger OR leopard OR "dog saves" OR "stops thief" OR "animal rescue" OR "animal attack") -cute -funny -puppy -kitten',
    "crime": '("caught on camera" OR thief OR shoplifter OR "police chase" OR "car chase" OR burglary) -fight -brawl -slap -punch -assault -beating -violence -blood -prank -skit',
    "science": '("science experiment" OR engineering OR physics OR invention OR machine OR space) -meme',
    "news": '(shocking OR unbelievable OR insane OR "close call" OR "never seen") -funny -meme',
    "history": '("rare footage" OR "old footage" OR historic OR vintage OR archive)',
    "desi": '(india OR desi OR jugaad OR mumbai OR delhi) -meme -comedy',
}
VCM_BANNED_RE = re.compile(
    r"(cute\s*(dog|cat|puppy|kitten|pet|animal|moment)|funny\s*(dog|cat|animal|pet|fail|meme)|"
    r"adorable|wholesome\s*pet|laughing|try\s*not\s*to\s*laugh|comedy\s*skit|prank|"
    r"did\s*you\s*know|top\s*10|top\s*5|amazing\s*facts|facts?\s*about|unknown\s*facts|"
    r"explained\s*in\s*hindi|fact\s*video|shorts\s*facts|mind\s*blowing\s*facts|"
    r"\bfight\b|\bfighting\b|\bbrawl\b|\bslap\b|\bslapped\b|\bpunch\b|\bpunched\b|"
    r"\bbeating\b|\bbeaten\b|\bassault\b|\bviolence\b|\bviolent\b|\bharass|\bmolest|"
    r"\babuse\b|\bblood\b|\bgore\b|\bknife\b|\bstab|\bshoot|\bshooting\b|\bmurder\b|"
    r"\bkilled\b|\bknockout\b|\bko\b|street\s*fight|beach\s*fight|road\s*rage|"
    r"लड़ाई|मारपीट|बदतमीजी|धुलाई|थप्पड़|खून|चाकू|गोली)",
    re.I,
)
X_USED = None


def _x_used_file():
    d = Path(TOOL) / "clip_library"
    d.mkdir(parents=True, exist_ok=True)
    return d / "x_used.json"


def _x_used():
    global X_USED
    if X_USED is None:
        try:
            X_USED = set(json.loads(_x_used_file().read_text(encoding="utf-8")))
        except Exception:
            X_USED = set()
    return X_USED


def _x_mark(tid):
    u = _x_used()
    u.add(str(tid))
    try:
        _x_used_file().write_text(json.dumps(sorted(u)[-2000:]), encoding="utf-8")
    except Exception:
        pass


def _x_candidates(spec, days=30, min_faves=2000):
    """X search (gallery-dl + X_COOKIES) -> [{murl, tid, text, author, likes, views}] (zyada likes pehle).
    Galti pe RuntimeError (saaf wajah)."""
    import datetime as _dt
    import urllib.parse
    import cookie_jar
    ck = cookie_jar.path("x")
    if not ck:
        raise RuntimeError("X ke liye X_COOKIES GitHub secret chahiye (spare X account se cookies.txt)")
    body = spec.split(":", 1)[1].strip() if ":" in spec else spec
    if body.lower().startswith("q="):
        core = body[2:].strip() or "viral"
    else:
        core = X_QUERIES.get(body.lower(), X_QUERIES["news"])
    since = (_dt.datetime.utcnow() - _dt.timedelta(days=days)).strftime("%Y-%m-%d")
    q = f"{core} filter:native_video min_faves:{min_faves} -filter:replies since:{since}"
    url = "https://x.com/search?q=" + urllib.parse.quote(q) + "&f=top"
    log(f"   🐦 X search: {core[:60]} (top, {days} din, {min_faves}+ likes)")
    try:
        r = subprocess.run(["gallery-dl", "--cookies", str(ck), "-j", "--range", "1-60", url],
                           capture_output=True, text=True, timeout=150)
        msgs = json.loads(r.stdout or "[]")
    except Exception as e:
        raise RuntimeError(f"X search nahi chala (gallery-dl): {str(e)[:100]}")
    cands = []
    for m in msgs if isinstance(msgs, list) else []:
        if not (isinstance(m, list) and len(m) >= 3 and m[0] == 3):
            continue
        murl, md = m[1], (m[2] if isinstance(m[2], dict) else {})
        if str(md.get("extension") or "").lower() != "mp4" and ".mp4" not in str(murl):
            continue
        tid = str(md.get("tweet_id") or md.get("id") or "")
        if not tid or tid in _x_used():
            continue
        if md.get("width") and md.get("height") and min(int(md["width"]), int(md["height"])) < 460:
            continue                                   # low quality pehle hi chhod do
        au = md.get("author") or md.get("user") or {}
        au = au.get("name") if isinstance(au, dict) else str(au)
        likes = int(md.get("favorite_count") or 0)
        views = int(md.get("view_count") or md.get("views") or 0) or likes * 25
        _txt = str(md.get("content") or "")[:200]
        if VCM_BANNED_RE.search(_txt):
            continue                                   # v6.32: block cute/funny pet & already-made fact videos
        cands.append({"murl": murl, "tid": tid, "text": _txt,
                      "author": str(au or ""), "likes": likes, "views": views})
    if not cands:
        err = (r.stderr or "")[-160:].replace("\n", " ")
        raise RuntimeError("X pe nayi HD video nahi mili" + (f" ({err})" if err.strip() else "") +
                           " – X_COOKIES purani ho sakti hain ya query me kuch nahi aaya")
    cands.sort(key=lambda c: -c["views"])
    return cands


def _x_download(cands, out_mp4):
    why = []
    for c in cands[:6]:
        try:
            if out_mp4.exists():
                out_mp4.unlink()
            run(["ffmpeg", "-y", "-v", "error", "-i", c["murl"], "-t", "60", "-c:v", "libx264", "-preset", "veryfast",
                 "-crf", "18", "-an", str(out_mp4)])
        except Exception:
            why.append("download fail")
            continue
        d = float(duration(out_mp4) or 0) if out_mp4.exists() else 0
        _x_mark(c["tid"])                              # jaise bhi ho, dobara mat uthao
        if not (out_mp4.exists() and out_mp4.stat().st_size > 20000 and 6 <= d <= 90):
            why.append(f"{d:.0f}s (6-90s chahiye)")
            continue
        q_ok, q_why = _quality(out_mp4)
        if not q_ok:
            why.append(q_why)
            continue
        link = f"https://x.com/{c['author'] or 'i'}/status/{c['tid']}"
        LAST_DL.update(url=link, title=c["text"], backup=False, author=c["author"])
        log(f"   🐦 X clip: @{c['author']} ({c['likes']} likes, {d:.0f}s, {q_why}) – {c['text'][:60]}")
        return _trim_55s(out_mp4)
    raise RuntimeError("X ki top videos nahi chali: " + "; ".join(why[:5]))


def _x_search(spec, out_mp4):
    return _x_download(_x_candidates(spec), out_mp4)


def _download_viral_clip(url, out_mp4, keys=None, fallback_query="", reddit_backup=True):
    """v6.0: Download raw viral clip via yt-dlp using cookie_jar (YT_COOKIES/X_COOKIES/YTDLP_PROXY) + player_client fallback + Pixabay HD backup."""
    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    if out_mp4.exists() and out_mp4.stat().st_size > 20000:
        return _trim_55s(out_mp4)

    u_low = str(url).lower()
    if any(d in u_low for d in ("x.com", "twitter.com")):
        kind = "x"
    elif any(d in u_low for d in ("instagram.com", "instagr.am")):
        kind = "instagram"
    elif any(d in u_low for d in ("facebook.com", "fb.watch")):
        kind = "facebook"
    else:
        kind = "youtube"

    cj_args = []
    try:
        import cookie_jar
        cj_args = list(cookie_jar.args(kind) or [])
        log(f"   🍪 {kind} cookies: {'HAIN ✓' if '--cookies' in cj_args else 'NAHI (GitHub secret khaali)'}")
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
            # v6.3.4: pehle height<=1080 -> khadi (vertical) Shorts ki 1080x1920/720x1280 kat jaati, 480x854 aati thi.
            # Ab 'res' = chhoti side: 1080 tak ki sabse achhi, H.264 pehle
            "-f", "bv*+ba/b", "-S", "res:1080,vcodec:h264,ext:mp4:m4a",
            "--merge-output-format", "mp4",
            "-o", str(out_mp4),
            url,
        ]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if out_mp4.exists() and out_mp4.stat().st_size > 20000:
                q_ok, q_why = _quality(out_mp4)
                if not q_ok:
                    last_err = q_why
                    log(f"   ⚠️ {kind} clip reject: {q_why}")
                    out_mp4.unlink()
                    break
                return _trim_55s(out_mp4)
            for cand in out_mp4.parent.glob(out_mp4.stem + ".*"):
                if cand.stat().st_size > 20000:
                    run(["ffmpeg", "-y", "-v", "error", "-i", str(cand), "-c:v", "libx264", "-preset", "veryfast", "-an", str(out_mp4)])
                    if out_mp4.exists() and out_mp4.stat().st_size > 20000:
                        return _trim_55s(out_mp4)
            last_err = (r.stderr or r.stdout or "")[:200]
        except Exception as _e:
            last_err = str(_e)[:200]

    # v6.3: PEHLE yahan Pixabay ki KOI BHI video (jheel/pahad) lag jaati thi -> awaaz kuch, video kuch.
    # Ab: galat video KABHI nahi. Same category ki Reddit clip try (Reddit GitHub ko block nahi karta);
    # wo bhi na mile -> saaf wajah ke saath ruk jao (GitHub minute bhi bachenge).
    LAST_DL["fail_reason"] = _why_fail(kind, last_err)
    log(f"   ⚠️ {kind} clip download nahi hui: {LAST_DL['fail_reason']}")
    bk = _reddit_backup(out_mp4, LAST_DL.get("category") or "") if reddit_backup else None
    if bk:
        return bk
    raise RuntimeError(f"Clip download nahi hui – {LAST_DL['fail_reason']}. Galat video nahi banayi (pehle Pixabay ki koi bhi video lag jaati thi).")


def _quality(mp4_path):
    """v6.3.5: (ok, kaaran). Chhoti side >= 480 px (480p bhi chalega) aur blur/dhundhli nahi (OpenCV Laplacian).
    HD mile to wahi pehle (yt-dlp best chunta hai) – par 480p saaf ho to reject nahi."""
    try:
        pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                             "-of", "csv=p=0", str(mp4_path)], capture_output=True, text=True, timeout=20)
        w, h = [int(x) for x in (pr.stdout.strip().split("\n")[0] or "0,0").split(",")[:2]]
    except Exception:
        return True, "size pata nahi"
    if min(w, h) < 460:
        return False, f"bahut low quality {w}x{h} (kam se kam 480p chahiye)"
    try:
        import cv2
        d = max(2.0, float(duration(mp4_path) or 10))
        vals = []
        for frac in (0.25, 0.5, 0.75):
            fp = Path(mp4_path).with_name(f"_q{int(frac * 100)}.jpg")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{d * frac:.2f}", "-i", str(mp4_path), "-frames:v", "1",
                            "-vf", "scale='if(gt(iw,ih),-2,720)':'if(gt(iw,ih),720,-2)'", str(fp)],
                           capture_output=True, timeout=20)
            im = cv2.imread(str(fp), cv2.IMREAD_GRAYSCALE)
            if im is not None:
                vals.append(float(cv2.Laplacian(im, cv2.CV_64F).var()))
        if vals:
            vals.sort()
            med = vals[len(vals) // 2]
            if med < 25:
                return False, f"dhundhli/blur video (sharpness {med:.0f})"
    except Exception:
        pass
    return True, f"{w}x{h}{' HD' if min(w, h) >= 700 else ' saaf'}"


def _trim_55s(mp4_path):
    """Cap raw clip to first 55s BEFORE keyframe extraction so long clips match 45-55s Short commentary."""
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
        if fp.exists() and fp.stat().st_size > 800:
            frames.append(fp)
    if len(frames) < 3:                                # v6.3.3: tez seek fail -> dheema par pakka tareeka
        frames = []
        for idx in range(count):
            ts = max(0.2, min(d - 0.2, d * (idx + 0.5) / count))
            fp = kf_dir / f"kf2_{idx:02d}.jpg"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp4_path), "-ss", f"{ts:.2f}", "-frames:v", "1",
                            "-vf", "scale=512:-2", "-q:v", "4", str(fp)], capture_output=True, timeout=60)
            if fp.exists() and fp.stat().st_size > 800:
                frames.append(fp)
    log(f"   🖼 Clip se {len(frames)} frame nikale (script inhi ko dekh ke)")
    return frames


def _parse_script_json(txt):
    """Model ka jawab -> {"lines": [...], ...} (markdown/extra text ke saath bhi)."""
    if not txt:
        return None
    t = re.sub(r"```(?:json)?", "", str(txt))
    m = re.search(r"\{[\s\S]*\}", t)
    if not m:
        return None
    for cand in (m.group(0), re.sub(r",\s*([}\]])", r"\1", m.group(0))):
        try:
            d = json.loads(cand)
        except Exception:
            continue
        if isinstance(d, dict):
            if not isinstance(d.get("lines"), list):
                for k in ("script", "script_lines", "hindi_lines"):
                    if isinstance(d.get(k), list):
                        d["lines"] = d[k]
                        break
            if isinstance(d.get("lines"), list) and len([x for x in d["lines"] if str(x).strip()]) >= 4:
                d["lines"] = [x if isinstance(x, str) else str((x or {}).get("text") or x) for x in d["lines"]]
                return d
    return None


def _cf_vision(prompt, frames, keys, why):
    """Cloudflare Workers AI vision (native /ai/run). dict ya None."""
    import requests
    tok = ((keys or {}).get("CF_API_TOKEN") or os.environ.get("CF_API_TOKEN") or os.environ.get("CLOUDFLARE_API_TOKEN") or "").strip()
    if not tok:
        why.append("Cloudflare token nahi")
        return None
    acc = ((keys or {}).get("CF_ACCOUNT_ID") or os.environ.get("CF_ACCOUNT_ID") or os.environ.get("CLOUDFLARE_ACCOUNT_ID")
           or "79108b20de09ead3bfff43e738f1b8b9").strip()
    content = [{"type": "text", "text": prompt}] + [
        {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(Path(f).read_bytes()).decode()}}
        for f in frames]
    for mdl in ("@cf/meta/llama-4-scout-17b-16e-instruct", "@cf/mistralai/mistral-small-3.1-24b-instruct"):
        for attempt in range(3):
            try:
                r = requests.post(f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/{mdl}",
                                  headers={"Authorization": f"Bearer {tok}"}, timeout=120,
                                  json={"messages": [{"role": "user", "content": content}],
                                        "max_tokens": 1500, "temperature": 0.4})
                if r.status_code == 429 and attempt < 2 and "4006" not in r.text:
                    time.sleep(6 + attempt * 8)                 # thodi der busy -> ruk ke dobara
                    continue
                if r.status_code != 200:
                    code = re.search(r'"code":\s*(\d+)', r.text or "")
                    why.append(f"CF {mdl.split('/')[-1][:18]}: HTTP {r.status_code}"
                               + (" (roz ki free limit khatam)" if "4006" in (r.text or "") else (f" code {code.group(1)}" if code else "")))
                    break
                res = (r.json() or {}).get("result") or {}
                txt = res.get("response") if isinstance(res, dict) else ""
                if isinstance(txt, dict):
                    txt = json.dumps(txt)
                d = _parse_script_json(txt)
                if d:
                    return d
                why.append(f"CF {mdl.split('/')[-1][:18]}: JSON nahi")
                break
            except Exception as e:
                why.append(f"CF {mdl.split('/')[-1][:18]}: {str(e)[:50]}")
                break
    return None


def _vision_script_from_clip(frames, title_hint, category_hint, keys):
    """v6.0: True Hindi Countdown Vision Director — witty desi-humor storytelling + location/date + red target callouts + watermark check."""
    import requests
    gkey = (keys or {}).get("GEMINI") or os.environ.get("GEMINI_KEY") or ""
    prompt = (
        f"You are the lead writer & editor for 'Hindi Countdown' (Caught On Camera / Kya Chor Banega Re Tu style).\n"
        f"Clip Title Hint: {title_hint or 'viral moment'} | Category: {category_hint or 'viral'}\n"
        f"IMPORTANT: The FRAMES are the truth. If the title hint does not match what the frames show, IGNORE the title "
        f"completely and write only about what the frames show.\n"
        f"Watch these 6 frames carefully and write an ADDICTIVE 35-48 second Hindi Countdown Short (9 to 12 punchy spoken Hindi lines, 7-11 words per line).\n"
        f"STRICT STORYTELLING RULES (HINDI COUNTDOWN SIGNATURE):\n"
        f"1. STRUCTURE: Location/Hook (Line 1-2) -> Real Setup (Line 3-5) -> Unexpected Twist / Climax (Line 6-9) -> Witty Desi-Humor Punchline + Question to viewers (Line 10-12).\n"
        f"2. BANNED FOREVER: NEVER say 'पहले फ्रेम में', 'दूसरे सेकंड में', 'तीसरे फ्रेम में', 'कैमरा ज़ूम करता है', or describe frame numbers!\n"
        f"3. 100% ACCURACY: Describe ONLY what is genuinely happening in these frames. NEVER invent fake objects, fake names, or fake locations. If exact city is unknown, use a short honest label like 'CAUGHT ON CCTV' or 'VIRAL FOOTAGE'.\n"
        f"4. Write natural conversational Hindi with crisp desi wit (English digits like 2026, 30, 90% — NEVER Devanagari digits).\n"
        f"5. Choose 2 punchy visual callouts for the key moments using ONLY these types:\n"
        f"   - 'target_circle': red dashed target circle around key action\n"
        f"   - 'red_arrow': bold red hand-drawn arrow pointing at the surprise\n"
        f"   - 'suspect_box': red CCTV corner tracking box with short uppercase English label (e.g. 'SUSPECT', 'CAUGHT!', 'LOOK HERE')\n"
        f"   - 'comic_pop': sudden comic impact word (e.g. 'SHOCKING!', 'OOPS!', 'WAIT!', 'TWIST!')\n"
        f"6. Inspect the frames for baked-in text/emojis/watermarks OR if this clip is ALREADY a narrated/captioned fact/explainer video (not raw footage) and set `has_baked_text_or_emojis` to true if so.\n"
        f'Return ONLY valid JSON: {{"title": "<4-5 word punchy Hindi/English hook>", "location": "<SHORT UPPERCASE LOCATION e.g. FLORIDA, USA or CAUGHT ON CCTV>", "date_label": "<SHORT YEAR/DATE e.g. 2026 or VIRAL CLIP>", "has_baked_text_or_emojis": false, "lines": ["line 1...", ...], "callouts": [{{"time_pct": 0.32, "type": "target_circle", "label": "LOOK HERE", "pos": "center"}}, {{"time_pct": 0.65, "type": "comic_pop", "label": "TWIST!", "pos": "right"}}]}}'
    )
    why = []                                           # v6.3.3: har fail ki wajah log me
    if not frames:
        why.append("clip se frame nahi nikle")
    if not gkey:
        why.append("Gemini key nahi")
    if gkey and frames:
        # v6.3.4: model naam hardcode nahi (gemini-2.5-flash "naye users ke liye band" -> 404). ai.py khud chalu model chunta hai
        try:
            import ai as _ai
            parts = [prompt] + [{"jpg": Path(fp).read_bytes()} for fp in frames[:6]]
            raw = _ai._ask_gemini(gkey, parts, True, False, 0.4, 60, 3, 150)
            if raw:
                data = _parse_script_json(raw)
                if data:
                    log("   ✓ Clip dekh ke script: Gemini")
                    return data
                why.append("Gemini: JSON adhoora")
            else:
                why.append("Gemini: jawab nahi" + (" (aaj ki limit khatam)" if getattr(_ai, "QUOTA", {}).get("out") else "") +
                           f" [models: {', '.join(_ai.models(gkey)[:3]) or 'koi nahi'}]")
        except Exception as e:
            why.append(f"Gemini: {str(e)[:60]}")

    # v6.3: bina frame dekhe sirf title se script KABHI nahi (isi se "hair studio" ki awaaz + jheel ki video bani thi)

    try:
        import free_ai as _fai
        _bk = {k: v for k, v in (keys or {}).items() if k in ("GROQ", "OPENROUTER") and v}
        if not _bk:
            why.append("Groq/OpenRouter key nahi")
        if _bk and frames:
            _imgs = [Path(fp).read_bytes() for fp in frames[:3] if Path(fp).exists()]
            if _imgs:
                _ftxt, _fwho = _fai.ask_vision(_bk, prompt + "\nReply with valid JSON only. No markdown.", _imgs, 0.4, 90)
                _fd = _parse_script_json(_ftxt) if _ftxt else None
                if _fd:
                    log(f"   ✓ Clip dekh ke script: {_fwho} (backup)")
                    return _fd
                why.append(f"{_fwho or 'Groq/OpenRouter'}: " + ("JSON adhoora" if _ftxt else
                           f"jawab nahi (models: {', '.join(sum([_fai.models(k, v)[:2] for k, v in _bk.items()], []))[:80] or 'koi nahi'})"))
    except Exception as _fve:
        why.append(f"Groq/OpenRouter: {str(_fve)[:60]}")

    # v6.3.3: teesra raasta – Cloudflare Workers AI vision (usi CF_API_TOKEN se, free neurons)
    if frames:
        cf = _cf_vision(prompt + "\nReply with valid JSON only.", frames[:4], keys, why)
        if cf:
            log("   ✓ Clip dekh ke script: Cloudflare vision (backup)")
            return cf
    log(f"   ⚠️ Clip-vision ki wajah: {' | '.join(why)[:400]}")

    # v6.3: clip dekhe bina ratti-ratai generic lines wali video nahi – saaf wajah ke saath ruko
    raise RuntimeError("Clip dekh ke script nahi ban payi – " + (" | ".join(why)[:260] or "sab vision band") +
                       ". Galat/generic video nahi banayi.")


def _make_rounded_frame_overlay(W, H, vx, vy, vw, vh, radius, out_png):
    """v6.0: Pure #000000 black canvas mask with rounded-corner transparent viewport + subtle crisp border (Hindi Countdown signature)."""
    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    # Start with solid pure black RGBA canvas, then punch out rounded viewport with alpha=0
    mask_l = Image.new("L", (W, H), 255)
    dm = ImageDraw.Draw(mask_l)
    dm.rounded_rectangle((vx, vy, vx + vw, vy + vh), radius=radius, fill=0)
    black = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    black.putalpha(mask_l)

    # Crisp subtle rim highlight around the rounded viewport
    border = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    db = ImageDraw.Draw(border)
    db.rounded_rectangle((vx, vy, vx + vw, vy + vh), radius=radius, outline=(255, 255, 255, 42), width=3)
    comp = Image.alpha_composite(black, border)
    comp.save(out_png, "PNG")
    return out_png


def _make_location_date_tag(location_txt, date_txt, out_png):
    """v6.0: Exact Hindi Countdown Bottom-Left Lower-Third (Yellow Date Pill + Bold White Uppercase LOCATION + Orange/Yellow Vertical Bar)."""
    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    loc = re.sub(r"\s+", " ", str(location_txt or "CAUGHT ON CAMERA")).strip().upper()[:26]
    dt = re.sub(r"\s+", " ", str(date_txt or "VIRAL CLIP")).strip().upper()[:18]
    if not loc:
        loc = "CAUGHT ON CAMERA"
    if not dt:
        dt = "VIRAL CLIP"

    f_date = _load_font(28, prefer="bold", hindi=bool(re.search(r"[\u0900-\u097F]", dt)))
    f_loc = _load_font(44, prefer="bold", hindi=bool(re.search(r"[\u0900-\u097F]", loc)))

    tmp = Image.new("RGBA", (960, 180), (0, 0, 0, 0))
    d0 = ImageDraw.Draw(tmp)
    bd = d0.textbbox((0, 0), dt, font=f_date)
    dw, dh = bd[2] - bd[0], bd[3] - bd[1]
    bl = d0.textbbox((0, 0), loc, font=f_loc)
    lw, lh = bl[2] - bl[0], bl[3] - bl[1]

    pill_w = dw + 34
    pill_h = max(42, dh + 16)
    total_w = min(920, max(pill_w, lw) + 74)
    total_h = pill_h + lh + 38

    img = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Subtle dark gradient backing for instant readability on bright clips
    d.rounded_rectangle((0, 0, total_w, total_h), radius=14, fill=(6, 8, 12, 165))
    # Signature vertical orange-yellow accent bar on left
    d.rounded_rectangle((12, 12, 22, total_h - 12), radius=5, fill=(245, 158, 11, 255))
    d.rounded_rectangle((12, 12, 22, total_h // 2), radius=5, fill=(250, 204, 21, 255))

    # Top yellow rounded date pill with bold black text
    px0, py0 = 36, 12
    d.rounded_rectangle((px0, py0, px0 + pill_w, py0 + pill_h), radius=8, fill=(250, 204, 21, 255))
    d.text((px0 + 17, py0 + (pill_h - dh) // 2 - 3), dt, font=f_date, fill=(14, 14, 16, 255))

    # Bottom bold white uppercase LOCATION with drop shadow
    ly = py0 + pill_h + 10
    d.text((px0 + 3, ly + 3), loc, font=f_loc, fill=(0, 0, 0, 220))
    d.text((px0, ly), loc, font=f_loc, fill=(255, 255, 255, 255))
    img.save(out_png, "PNG")
    return out_png


def _make_hc_callout_png(ctype, label_txt, out_png):
    """v6.0: Authentic Hindi Countdown Red Target Circle / Hand-Drawn Red Arrow / SUSPECT CCTV Box / Comic Impact Popup."""
    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    ctype = str(ctype or "target_circle").strip().lower()
    lbl = re.sub(r"\s+", " ", str(label_txt or "")).strip().upper()[:20]
    has_hi = bool(re.search(r"[\u0900-\u097F]", lbl))

    if ctype == "suspect_box":
        W_p, H_p = 420, 380
        img = Image.new("RGBA", (W_p, H_p), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        red = (239, 44, 44, 250)
        # Solid red top pill label ("SUSPECT" / "CAUGHT!")
        txt = lbl or "SUSPECT"
        f = _load_font(34, prefer="bold", hindi=has_hi)
        bb = d.textbbox((0, 0), txt, font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        pw = min(W_p - 40, tw + 46)
        px0 = (W_p - pw) // 2
        d.rounded_rectangle((px0, 8, px0 + pw, 62), radius=8, fill=red)
        d.text((W_p // 2, 35), txt, font=f, fill=(255, 255, 255, 255), anchor="mm")
        # CCTV red corner brackets
        bx0, by0, bx1, by1 = 36, 76, W_p - 36, H_p - 26
        clen = 64
        w = 9
        # Subtle red tint interior
        d.rectangle((bx0, by0, bx1, by1), fill=(239, 44, 44, 24), outline=(239, 44, 44, 95), width=2)
        for (x0, y0, dx, dy) in (
            (bx0, by0, clen, clen),
            (bx1, by0, -clen, clen),
            (bx0, by1, clen, -clen),
            (bx1, by1, -clen, -clen),
        ):
            d.line([(x0, y0), (x0 + dx, y0)], fill=red, width=w)
            d.line([(x0, y0), (x0, y0 + dy)], fill=red, width=w)
        img.save(out_png, "PNG")
        return out_png

    if ctype == "red_arrow":
        W_p, H_p = 440, 260
        img = Image.new("RGBA", (W_p, H_p), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        # Curved hand-drawn crimson arrow with dark outline shadow
        pts = [(48, 54), (115, 42), (195, 58), (268, 108), (326, 178)]
        d.line([(x + 4, y + 5) for x, y in pts], fill=(0, 0, 0, 175), width=18, joint="curve")
        d.line(pts, fill=(239, 38, 38, 255), width=14, joint="curve")
        # Arrowhead polygon at (345, 205)
        head = [(348, 210), (274, 186), (318, 166), (336, 120)]
        d.polygon([(x + 4, y + 5) for x, y in head], fill=(0, 0, 0, 175))
        d.polygon(head, fill=(239, 38, 38, 255))
        if lbl:
            f = _load_font(34, prefer="bold", hindi=has_hi)
            bb = d.textbbox((0, 0), lbl, font=f)
            tw = bb[2] - bb[0]
            d.rounded_rectangle((18, 14, min(W_p - 18, 54 + tw), 70), radius=10, fill=(220, 32, 32, 235))
            d.text((36, 22), lbl, font=f, fill=(255, 255, 255, 255))
        img.save(out_png, "PNG")
        return out_png

    if ctype == "comic_pop":
        W_p, H_p = 480, 220
        img = Image.new("RGBA", (W_p, H_p), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        txt = lbl or "TWIST!"
        # Spiky comic starburst polygon behind punchy word
        cx, cy = W_p // 2, H_p // 2
        spikes = []
        n_pts = 16
        for k in range(n_pts):
            ang = 2 * math.pi * k / n_pts
            rx = 215 if k % 2 == 0 else 148
            ry = 94 if k % 2 == 0 else 64
            spikes.append((cx + rx * math.cos(ang), cy + ry * math.sin(ang)))
        d.polygon([(x + 5, y + 6) for x, y in spikes], fill=(0, 0, 0, 175))
        d.polygon(spikes, fill=(250, 204, 21, 252), outline=(220, 32, 32, 255))
        f = _load_font(56, prefer="impact", hindi=has_hi)
        d.text((cx + 4, cy + 4), txt, font=f, fill=(0, 0, 0, 225), anchor="mm")
        d.text((cx, cy), txt, font=f, fill=(220, 28, 28, 255), anchor="mm")
        img = img.rotate(-6, resample=Image.Resampling.BICUBIC, expand=True)
        img.save(out_png, "PNG")
        return out_png

    # Default: 'target_circle' — Hindi Countdown Dashed Red Target Ring + Crosshairs + Crisp Label
    W_p, H_p = 420, 420
    img = Image.new("RGBA", (W_p, H_p), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = W_p // 2, H_p // 2
    r_out = 152
    r_in = 128
    # Soft red outer glow
    glow = Image.new("RGBA", (W_p, H_p), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((cx - r_out, cy - r_out, cx + r_out, cy + r_out), outline=(239, 44, 44, 155), width=14)
    glow = glow.filter(ImageFilter.GaussianBlur(8))
    img = Image.alpha_composite(img, glow)
    d = ImageDraw.Draw(img)
    # 12 dashed red arc segments
    for k in range(12):
        st = k * 30 + 4
        en = st + 18
        d.arc((cx - r_out, cy - r_out, cx + r_out, cy + r_out), start=st, end=en, fill=(239, 38, 38, 255), width=11)
    # Inner thin solid red circle + 4 reticle ticks
    d.ellipse((cx - r_in, cy - r_in, cx + r_in, cy + r_in), outline=(255, 82, 82, 195), width=3)
    for ang_deg in (0, 90, 180, 270):
        rad = math.radians(ang_deg)
        x1, y1 = cx + (r_in - 18) * math.cos(rad), cy + (r_in - 18) * math.sin(rad)
        x2, y2 = cx + (r_out + 18) * math.cos(rad), cy + (r_out + 18) * math.sin(rad)
        d.line([(x1, y1), (x2, y2)], fill=(239, 38, 38, 255), width=6)
    if lbl:
        f = _load_font(30, prefer="bold", hindi=has_hi)
        bb = d.textbbox((0, 0), lbl, font=f)
        tw = bb[2] - bb[0]
        pw = min(W_p - 24, tw + 38)
        px0 = (W_p - pw) // 2
        d.rounded_rectangle((px0, H_p - 58, px0 + pw, H_p - 8), radius=10, fill=(220, 32, 32, 240))
        d.text((W_p // 2, H_p - 33), lbl, font=f, fill=(255, 255, 255, 255), anchor="mm")
    img.save(out_png, "PNG")
    return out_png


def _make_popup_badge_png(search_q, label_txt, out_png, keys=None):
    """Backwards-compatible helper (routes to Hindi Countdown target_circle callout)."""
    return _make_hc_callout_png("target_circle", label_txt or search_q, out_png)


def run_viral_clip_pipeline(clip_url, title_hint, category_hint, style, keys, work):
    """End-to-end Authentic Hindi Countdown Short builder: returns final MP4 path + writes upload kit."""
    import voice, render, hf_hook, meta

    W, H = 1080, 1920
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    log(f"🔥 Hindi Countdown Mode v6.0 shuru! Clip: {clip_url[:70]}")

    # 1. Download raw viral clip (muted for 100% copyright safety)
    LAST_DL.update(url=clip_url, title=title_hint or "", category=category_hint or "", fail_reason="", backup=False, note="", author="")
    out_raw = work / "viral_raw.mp4"
    out_raw.parent.mkdir(parents=True, exist_ok=True)
    if str(clip_url).lower().startswith("xsearch:"):   # v6.3.2: X/Twitter se khud dhoondho
        raw_clip = _x_search(clip_url, out_raw)
        clip_url, title_hint = LAST_DL["url"], LAST_DL.get("title") or title_hint
    elif (style or {}).get("vc_x_also"):
        # v6.3.3: YouTube + X dono me se jiske views zyada, wo pehle; fail ho to doosra (phir Reddit)
        yt_views = int((style or {}).get("vc_yt_views") or 0)
        xc, x_err = [], ""
        try:
            xc = _x_candidates(str(style.get("vc_x_also")))
        except Exception as e:
            x_err = str(e)[:120]
        x_best = xc[0]["views"] if xc else -1
        log(f"   ⚖️ YouTube ({yt_views:,} views) vs X ({'~' + format(x_best, ',') + ' views' if xc else 'nahi: ' + x_err})")
        _yt_link = clip_url
        order = ["x", "yt"] if xc and x_best > yt_views else ["yt", "x"]
        raw_clip, errs = None, []
        for src in order:
            try:
                if src == "x" and xc:
                    raw_clip = _x_download(xc, out_raw)
                    clip_url, title_hint = LAST_DL["url"], LAST_DL.get("title") or title_hint
                elif src == "yt":
                    raw_clip = _download_viral_clip(clip_url, out_raw, keys=keys, fallback_query="",
                                                    reddit_backup=False)
                if raw_clip:
                    break
            except Exception as e:
                errs.append(f"{src}: {str(e)[:110]}")
        if not raw_clip:
            raw_clip = _reddit_backup(out_raw, category_hint or "")
        if not raw_clip:
            raise RuntimeError("Na YouTube, na X, na Reddit se saaf clip mili – " + " | ".join(errs)[:300])
        _used = "X" if "x.com/" in str(LAST_DL.get("url")) else ("Reddit" if LAST_DL.get("backup") else "YouTube")
        if _used != "YouTube":
            _r = ("X pe zyada views the" if (_used == "X" and order[0] == "x") else
                  ("YouTube wali nahi chali: " + (errs[0].split(": ", 1)[-1] if errs else "")))
            LAST_DL["note"] = f"Bot ne pehle jo YouTube link bataya tha ({_yt_link[:60]}) wo NAHI lagi – {_used} clip li ({_r[:90]})"
            log("   ↪️ " + LAST_DL["note"])
    else:
        raw_clip = _download_viral_clip(clip_url, out_raw, keys=keys,
                                        fallback_query=(title_hint or category_hint or "amazing moment"))
    if LAST_DL.get("backup"):                       # v6.3: backup clip aayi -> uska apna title/link
        if not LAST_DL.get("note"):
            LAST_DL["note"] = f"Pehla link ({str(clip_url)[:60]}) nahi chala ({LAST_DL.get('fail_reason', '')[:80]}) – Reddit clip li"
        clip_url, title_hint = LAST_DL["url"], LAST_DL.get("title") or ""
    clip_dur = max(3.0, float(duration(raw_clip) or 15.0))
    log(f"   ✓ Raw viral clip ready ({clip_dur:.1f}s, original audio muted)")

    # 2. Extract 6 keyframes + Gemini Vision Hindi Countdown script + Location/Date + Callouts + Clean-Clip check
    kfs = _extract_keyframes(raw_clip, work / "kfs", count=6)
    plan_data = _vision_script_from_clip(kfs, title_hint, category_hint, keys)
    lines = [str(x).strip() for x in (plan_data.get("lines") or []) if str(x).strip()]
    hook_title = str(plan_data.get("title") or title_hint or "असली वायरल नज़ारा").strip()
    loc_label = str(plan_data.get("location") or "CAUGHT ON CAMERA").strip()
    date_label = str(plan_data.get("date_label") or "VIRAL CLIP").strip()
    has_baked = bool(plan_data.get("has_baked_text_or_emojis", False))
    callouts = plan_data.get("callouts") or plan_data.get("popups") or []
    log(f"   ✓ Hindi Countdown script ready ({len(lines)} lines, loc='{loc_label}', {len(callouts)} callouts)")

    # 3. Generate Locked Charon Voiceover
    voice.reset_tts_lock()
    res = voice.gemini_voice_checked(lines, style, work, keys.get("GEMINI", ""))
    if not res:
        res = voice.ai_voice(lines, style, work)
    wav, sents = res
    total = float(duration(wav) or 45.0) + 0.5

    # 4. Build Hindi Countdown Signature Overlays:
    #    (a) Rounded-Corner Black Frame Mask
    #    (b) Bottom-Left Location + Date Lower-Third
    #    (c) Red Target Circle / Hand-Drawn Arrow / SUSPECT Box / Comic Popups + SFX
    cw, ch = render._dims(raw_clip)
    ar = (cw / ch) if (cw and ch) else 1.77
    if ar >= 1.15:
        # Landscape / 4:3 viral clip inside sleek rounded-corner pure-black viewport
        vw = W - 64  # 1016px wide (32px crisp black margins)
        vh = min(1160, max(640, int(vw / ar * 1.08) // 2 * 2))
        vx = (W - vw) // 2
        vy = int((H - vh) * 0.44)
        crop_filter = f"scale={vw}:{vh}:force_original_aspect_ratio=increase:flags=lanczos,crop={vw}:{vh}"
    else:
        # Vertical clip: auto-strip 16% top/bottom if baked-in emojis/watermarks detected, else 12%
        trim_f = 0.16 if has_baked else 0.12
        keep_f = max(0.64, 1.0 - 2.0 * trim_f)
        vw = W - 48  # 1032px wide
        vh = 1480
        vx = (W - vw) // 2
        vy = 180
        crop_filter = (
            f"crop=iw:ih*{keep_f:.2f}:0:ih*{trim_f:.2f},"
            f"scale={vw}:{vh}:force_original_aspect_ratio=increase:flags=lanczos,crop={vw}:{vh}"
        )

    frame_mask_png = _make_rounded_frame_overlay(W, H, vx, vy, vw, vh, radius=36, out_png=work / "hc_frame_mask.png")
    loc_tag_png = _make_location_date_tag(loc_label, date_label, out_png=work / "hc_loc_tag.png")

    popup_files = []
    sfx_events = [("whoosh", 0.08, 0.45), ("whoosh", 1.15, 0.30)]
    pos_map = {
        "left": (f"{vx + 45}", f"{vy + max(80, vh // 2 - 200)}"),
        "right": (f"{vx + vw - 470}", f"{vy + max(80, vh // 2 - 200)}"),
        "top": ("(W-w)/2", f"{vy + 60}"),
        "center": ("(W-w)/2", f"{vy + max(60, (vh - 420) // 2)}"),
    }
    _vc_clean = yes((style or {}).get("viral_clip_clean", "haan"))   # v6.11: default haan = bina sticker/emoji popups
    for pi, pop in enumerate([] if _vc_clean else callouts[:2]):
        try:
            tpct = max(0.20, min(0.82, float(pop.get("time_pct") or (0.32 + pi * 0.32))))
            t_start = round(total * tpct, 2)
            t_end = round(min(total - 1.2, t_start + 3.0), 2)
            ctype = str(pop.get("type") or ("target_circle" if pi == 0 else "comic_pop")).strip().lower()
            lbl = str(pop.get("label") or pop.get("search") or "").strip()
            png_p = _make_hc_callout_png(ctype, lbl, work / f"hc_callout_{pi}.png")
            pos_k = str(pop.get("pos") or ("center" if pi == 0 else "right")).strip().lower()
            pos_x, pos_y = pos_map.get(pos_k, pos_map["center"])
            popup_files.append((png_p, t_start, t_end, pos_x, pos_y))
            sfx_events.append(("impact" if ctype in ("comic_pop", "suspect_box") else "ding", t_start, 0.44))
        except Exception as _pe:
            log(f"   (callout {pi} skip: {_pe})", show=False)

    # 5. Prepare 0-2.8s 3D Cinema Hook Title + Captions + Audio Mix
    ass = work / "captions.ass"
    hfh = work / "hook_hf.webm"
    hook_ok = False
    try:
        from translit import word as _tw
        _t2 = " ".join(_tw(w) for w in hook_title.split()[:5])
        if hf_hook.render_hook("CAUGHT ON CAMERA", _t2, hfh, W=W, H=H, badge="CAUGHT ON CAMERA", accent="#FACC15"):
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

    # 6. Composite Pure-Black Canvas + Rounded-Corner Moving Clip + Location/Date Lower-Third + Red Target Overlays + Hook + Captions
    base_f = (
        f"color=c=black:s={W}x{H}:r={render.FPS}[canvas];"
        f"[0:v]setpts=PTS-STARTPTS,fps={render.FPS},{crop_filter},"
        f"eq=contrast=1.07:saturation=1.08[clip_v];"
        f"[canvas][clip_v]overlay={vx}:{vy}:shortest=1[v_raw];"
        f"[v_raw][2:v]overlay=0:0:shortest=1[v0]"
    )

    inputs = [
        "-stream_loop", "-1", "-i", str(raw_clip),
        "-i", str(audio_mix),
        "-loop", "1", "-i", str(frame_mask_png),
        "-loop", "1", "-i", str(loc_tag_png),
    ]
    fc_parts = [base_f]
    # Location + Date Lower-Third: fades in cleanly at t=1.1s, stays till t=6.8s, positioned right above captions!
    loc_y = min(H - 520, vy + vh - 165) if vh >= 900 else min(H - 520, vy + vh + 24)
    loc_end = round(min(total - 1.5, 6.8), 2)
    fc_parts.append(
        f"[3:v]format=rgba,fade=t=in:st=1.10:d=0.28:alpha=1,fade=t=out:st={max(2.0, loc_end - 0.35):.2f}:d=0.30:alpha=1[loctag];"
        f"[v0][loctag]overlay={vx + 22}:{loc_y}:enable='between(t,1.10,{loc_end:.2f})':shortest=1[v1]"
    )
    cur_v = "v1"
    in_idx = 4

    if hook_ok and hfh.exists():
        inputs += ["-c:v", "libvpx-vp9", "-i", str(hfh)]
        fc_parts.append(f"[{cur_v}][{in_idx}:v]overlay=0:0:eof_action=pass[vhk]")
        cur_v = "vhk"
        in_idx += 1

    for pi, (png_p, ts, te, px, py) in enumerate(popup_files):
        inputs += ["-loop", "1", "-i", str(png_p)]
        nxt = f"vp{pi}"
        fc_parts.append(
            f"[{in_idx}:v]format=rgba,fade=t=in:st={ts:.2f}:d=0.18:alpha=1,fade=t=out:st={max(ts + 0.3, te - 0.22):.2f}:d=0.20:alpha=1[pop{pi}];"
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
    log(f"✅ Hindi Countdown Short v6.0 ready: {out_mp4.name} ({total:.1f}s) ✓")

    # Write upload kit metadata + Reel Cover/Story so Telegram auto-sends 1-tap Publish / Auto-Schedule card!
    _vc_credits = [f"Source clip: {clip_url}" + (f" (credit: @{LAST_DL['author']})" if LAST_DL.get("author") else "")]
    _vc_kit = None
    md = None
    if yes((style or {}).get("viral_clip_meta", "haan")):
        # v6.8: Auto Fact videos jaisa poora Gemini SEO metadata + Thumbnail + Reel Cover + IG Story
        _vc_style = dict(style or {})
        _vc_style["viral_clip"] = True
        try:
            md = meta.make_meta(keys.get("GEMINI"), lines or [hook_title], None, _vc_style, _vc_credits)
        except Exception as _mme:
            log(f"   ⚠️ viral_clip meta.make_meta fail: {_mme}", show=True)
        if not isinstance(md, dict):
            md = {}
        _fb_title = str(md.get("yt_title") or hook_title or (lines[0] if lines else "असली वायरल नज़ारा")).strip()[:95]
        _fb_desc = str(md.get("yt_description") or "\n".join(lines[:3]) or _fb_title).strip()
        _raw_tags = md.get("hashtags") or []
        if isinstance(_raw_tags, str):
            _raw_tags = _raw_tags.split()
        _all_tags = []
        for _t in list(_raw_tags) + ["#shorts", "#viral", "#hindicountdown", "#TheViralGyaan"]:
            _t = "#" + str(_t).lstrip("#").replace(" ", "")
            if len(_t) > 1 and _t.lower() not in [x.lower() for x in _all_tags]:
                _all_tags.append(_t)
        _all_tags = _all_tags[:12]
        _fb_thumb = str(md.get("thumb_text") or " ".join(_fb_title.split()[:4]) or "असली सच").strip()
        _fb_story = str(md.get("story_hook") or f"क्या आपने देखा? {_fb_title[:48]}?").strip()[:90]
        _fb_ig = str(md.get("ig_caption") or _fb_desc).strip()
        _ig_tags = " ".join(_all_tags[:10])
        if _ig_tags and "#" not in _fb_ig:
            _fb_ig = f"{_fb_ig}\n\n{_ig_tags}".strip()
        md.update({
            "yt_title": _fb_title,
            "yt_description": _fb_desc,
            "hashtags": _all_tags,
            "thumb_text": _fb_thumb,
            "story_hook": _fb_story,
            "ig_caption": _fb_ig,
            "titles": [_fb_title],
            "title": _fb_title,
            "description": f"{_fb_desc}\n\n{_ig_tags}".strip(),
            "tags": [t.lstrip("#") for t in _all_tags],
        })
        tsrc = [(str(raw_clip), "video")]
        try:
            _vc_kit = meta.upload_kit(
                out_mp4, md, _vc_credits, _vc_style, work,
                ai_voice=True, frame_src=out_mp4, chapters=[],
                srcs=tsrc, key=keys.get("GEMINI"), topic=hook_title,
            )
        except Exception as _uke:
            log(f"   ⚠️ viral_clip upload_kit fail: {_uke}", show=True)
        try:
            meta.make_reel_cover_and_story(
                out_mp4, md, out_mp4.with_suffix(""), work,
                srcs=tsrc, category=(category_hint or "viral"),
            )
        except Exception as _se:
            log(f"   ⚠️ viral_clip reel cover/story fail: {_se}", show=True)
        try:
            meta.to_drive(out_mp4, _vc_style)
        except Exception as _de:
            log(f"   (viral_clip drive skip: {_de})", show=False)
    else:
        try:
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
            _vc_kit = meta.upload_kit(
                out_mp4, md, _vc_credits, style, work,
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

    try:
        _res_p = os.environ.get("VG_RESULT")
        if _res_p:
            _rc_p = out_mp4.with_suffix("")
            _rc_jpg = Path(f"{_rc_p}_reel_cover.jpg")
            _st_jpg = Path(f"{_rc_p}_ig_story.jpg")
            _vc_thumbs = [f"{_rc_p}{x}" for x in ("_thumbnail_short.jpg", "_thumbnail_ai_short.jpg",
                                                   "_thumbnail_16x9.jpg", "_thumbnail_ai_16x9.jpg")
                          if Path(f"{_rc_p}{x}").exists()]
            Path(_res_p).write_text(json.dumps({
                "video": str(out_mp4),
                "upload": str(_vc_kit) if _vc_kit else None,
                "thumbs": _vc_thumbs,
                "meta": md if isinstance(locals().get("md"), dict) else {"yt_title": hook_title, "titles": [hook_title], "title": hook_title},
                "category": category_hint or "viral",
                "source_url": clip_url,
                "source_note": LAST_DL.get("note") or "",
                "reel_cover": str(_rc_jpg) if _rc_jpg.exists() else "",
                "ig_story": str(_st_jpg) if _st_jpg.exists() else "",
            }, ensure_ascii=False), encoding="utf-8")
    except Exception as _re_e:
        log(f"   ⚠️ viral_clip VG_RESULT write fail: {_re_e}", show=True)
    return out_mp4
