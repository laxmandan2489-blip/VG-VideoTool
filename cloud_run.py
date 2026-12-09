"""v3.64 Cloud Runner for The Viral Gyaan VideoTool (Live Telegram Progress Card + Instant Drive & Telegram Delivery)."""
import datetime
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent
JOBS = ROOT / "temp" / "cloud_jobs"
JOBS.mkdir(parents=True, exist_ok=True)


def tg_send_text(token, chat_id, text):
    if not token or not chat_id:
        return None
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data={"chat_id": chat_id, "text": text[:4000]},
            timeout=30,
        )
        if r.ok:
            return r.json().get("result", {}).get("message_id")
    except Exception as e:
        print("TG text error:", e)
    return None


def tg_edit_text(token, chat_id, msg_id, text):
    if not (token and chat_id and msg_id):
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{token}/editMessageText",
            data={"chat_id": chat_id, "message_id": msg_id, "text": text[:4000]},
            timeout=20,
        )
    except Exception:
        pass


def _stage_from_line(line):
    lo = line.lower()
    if "2)" in line or "awaaz" in lo or "whisper" in lo or "voice" in lo:
        return "🎙️ आवाज़ और Whisper टाइमिंग बन रही है..."
    if "3)" in line or "visuals:" in lo or "footage" in lo or "dhoondh" in lo:
        if "visuals:" in lo:
            return f"🎬 फुटेज और AI विज़ुअल्स ढूँढ रहा है ({line.strip()[-18:]})..."
        return "🎬 स्क्रिप्ट के हिसाब से फुटेज और विज़ुअल्स ढूँढ रहा है..."
    if "4)" in line or "shot " in lo or "shots" in lo or "blender" in lo or "remotion" in lo:
        return "✂️ शॉट्स, कार्ड्स और इफेक्ट्स एडिट हो रहे हैं..."
    if "5)" in line or "captions" in lo or "sound" in lo or "music" in lo:
        return "🎵 कैप्शन, साउंड इफेक्ट्स और म्यूज़िक लग रहे हैं..."
    if "final video" in lo or "final_mux" in lo:
        return "🎞️ फाइनल 1080p HD वीडियो रेंडर हो रही है..."
    if "thumbnail" in lo or "upload kit" in lo:
        return "🖼️ थंबनेल और Upload Kit तैयार हो रही है..."
    return None


def _fmt_elapsed(sec):
    m, s = divmod(int(sec), 60)
    return f"{m}:{s:02d}"


def _make_tg_copy(video_path, max_mb=48.0, maxrate="3200k"):
    """Build a crisp 1080p Telegram copy under `max_mb` (Full HD master stays 100% uncompressed for YouTube/FB/IG!)."""
    vp = Path(video_path)
    out_tg = JOBS / "tg_preview.mp4"
    try:
        r = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(vp),
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
             "-maxrate", maxrate, "-bufsize", "5000k",
             "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out_tg)],
            capture_output=True, text=True, timeout=180,
        )
        if r.returncode == 0 and out_tg.exists() and out_tg.stat().st_size < max_mb * 1024 * 1024:
            return out_tg
    except Exception as e:
        print("TG compress error:", e)
    return None


_LAST_TG_DOC_FILE_ID = ""


def tg_send_document(token, chat_id, path, caption=""):
    """v4.02: report/log file Telegram par + file_id capture for /log command."""
    global _LAST_TG_DOC_FILE_ID
    p = Path(path) if path else None
    if not (token and chat_id and p and p.exists()) or p.stat().st_size > 45 * 1024 * 1024:
        return False
    try:
        mime = "text/plain" if p.suffix.lower() == ".txt" else "text/markdown"
        with open(p, "rb") as f:
            r = requests.post(f"https://api.telegram.org/bot{token}/sendDocument",
                              data={"chat_id": chat_id, "caption": caption[:950]},
                              files={"document": (p.name, f, mime)}, timeout=120)
        if r.ok:
            try:
                _LAST_TG_DOC_FILE_ID = str((r.json().get("result") or {}).get("document", {}).get("file_id") or "")
            except Exception:
                pass
        return r.ok
    except Exception as e:
        print("TG doc error:", e)
        return False


def register_run_log(tg_token, tg_chat, title, mode, status_str, elapsed_str, vrep_fid="", log_fid=""):
    """v4.02: Upload last_video_log.txt (350KB) & register with Worker so Telegram `/log` delivers exact downloadable files."""
    if not tg_token:
        return
    try:
        lf = ROOT / "log.txt"
        log_url = ""
        tail = ""
        quota = {}
        if lf.exists():
            raw = lf.read_text(encoding="utf-8", errors="ignore")
            try:                                                    # v8.1: kaunsi API ki limit khatam (worker pause ke liye)
                quota = {
                    "gemini": raw.count("Gemini busy") >= 4 or "RESOURCE_EXHAUSTED" in raw
                              or "Gemini vision judge ne jawab nahi diya" in raw,
                    "judge": "vision judge: roz ki free limit" in raw,
                    "ai_img": "Saari AI photo services band" in raw or "AI Visual Engine skip" in raw,
                }
            except Exception:
                quota = {}
            tail = "\n".join(raw.splitlines()[-25:])
            lp = JOBS / "last_video_log.txt"
            lp.write_text(raw[-350000:], encoding="utf-8")
            log_url, _ = public_link(lp)
        _url = os.environ.get("VG_WORKER_URL", "https://vg-bots.laxmandan2489.workers.dev").rstrip("/") + "/register-log"
        requests.post(
            _url,
            json={
                "_vg_register_log": True,
                "auth": tg_token[:16],
                "chat_id": tg_chat,
                "title": str(title or "")[:120],
                "mode": str(mode or "SHORT"),
                "status": str(status_str or "done"),
                "elapsed": str(elapsed_str or ""),
                "log_url": log_url or "",
                "log_file_id": str(log_fid or ""),
                "vrep_file_id": str(vrep_fid or ""),
                "tail": tail[-1800:],
                "ap_job": AP_JOB,
                "quota": quota,
            },
            timeout=20,
        )
    except Exception as e:
        print("register_run_log skip:", e)


AP_JOB = ""   # v7.11: Auto-Pilot job tag ("id|kind|mode") — worker ko wapas bhejte hain
TEST_RUN = {"on": False, "name": ""}   # v8.3: /test – video banegi, publish/approval nahi, sirf report
VEDIT = {"on": False, "pid": ""}       # v8.3: V-Editor se dobara bani video (85 wala gate nahi – aapne khud badla)


def _style_val(key, default=""):
    """style.txt se ek value (cloud_run ke liye)."""
    try:
        _st = ROOT / "style.txt"
        if _st.exists():
            for _ln in _st.read_text(encoding="utf-8", errors="ignore").splitlines():
                if "=" not in _ln or _ln.strip().startswith("#"):
                    continue
                k, v = _ln.split("=", 1)
                if k.strip().lower() == key:
                    return v.split("(")[0].split("#")[0].strip().lower()
    except Exception:
        pass
    return default


def _yes_st(key, default="haan"):
    return _style_val(key, default) not in ("nahi", "no", "false", "0", "off", "band")


def _veditor_pack(data, tg_token, tg_chat, video_mode, title, score, weak):
    """v8.3: project -> Telegram + Worker. Kabhi exception bahar nahi. Return edit url ya ''."""
    if not _yes_st("veditor", "haan") or not data:
        return ""
    try:
        sys.path.insert(0, str(ROOT / "app"))
        import veditor_pack
        _w = os.environ.get("VG_WORKER_URL", "https://vg-bots.laxmandan2489.workers.dev")
        pid, url = veditor_pack.build_and_register(data, tg_token, tg_chat, video_mode, title, score, weak, _w)
        return url or ""
    except Exception as e:
        print("veditor pack skip:", e)
        return ""


def split_multi_keys():
    """v7.11: GitHub secret me comma se kai keys (key1,key2,key3) -> KEY, KEY_2, KEY_3 ...
    Taaki har module ko ek saaf key mile aur quota khatam hone par agli key lage."""
    # v9.2: kisi bhi secret me "NAAM=key" (jaise CF_API_TOKEN = "cftoken, TOGETHER_API_KEY=abc") -> alag key.
    # Isse nayi key ke liye workflow (.yml) badalna nahi padta – bas purane secret me jod do.
    for name in ("GEMINI_KEY", "NVIDIA_API_KEY", "HF_TOKEN", "FAL_KEY", "CF_API_TOKEN", "GROQ_KEY",
                 "PEXELS_KEY", "PIXABAY_KEY", "OPENROUTER_KEY", "POLLINATIONS_API_KEY"):
        raw = (os.environ.get(name) or "").strip()
        if "=" not in raw:
            continue
        keep = []
        for part in re.split(r"[,|\n]+", raw):
            part = part.strip()
            m = re.match(r"^([A-Z][A-Z0-9_]{2,40})\s*=\s*(\S+)$", part)
            if m:
                if not (os.environ.get(m.group(1)) or "").strip():
                    os.environ[m.group(1)] = m.group(2)
                    print(f"🔑 {m.group(1)} mili ({name} secret ke andar se)")
            elif part:
                keep.append(part)
        os.environ[name] = ",".join(keep)
    # v9.2: Cloudflare token ke saath account id: "token@accountid" (doosre account ke liye zaroori)
    _cfp = [x.strip() for x in (os.environ.get("CF_API_TOKEN") or "").split(",") if x.strip()]
    if any("@" in x for x in _cfp):
        toks = []
        for i, x in enumerate(_cfp, start=1):
            tok, _, acc = x.partition("@")
            toks.append(tok.strip())
            if acc.strip():
                os.environ["CF_ACCOUNT_ID" if i == 1 else f"CF_ACCOUNT_ID_{i}"] = acc.strip()
        os.environ["CF_API_TOKEN"] = ",".join(toks)
    for name in ("GEMINI_KEY", "NVIDIA_API_KEY", "HF_TOKEN", "FAL_KEY", "CF_API_TOKEN", "GROQ_KEY",
                 "PEXELS_KEY", "PIXABAY_KEY", "OPENROUTER_KEY", "POLLINATIONS_API_KEY", "TOGETHER_API_KEY"):
        raw = (os.environ.get(name) or "").strip()
        if "," not in raw:
            continue
        parts = [x.strip() for x in raw.split(",") if x.strip()]
        if not parts:
            continue
        os.environ[name] = parts[0]
        for i, k in enumerate(parts[1:], start=2):
            if not (os.environ.get(f"{name}_{i}") or "").strip():
                os.environ[f"{name}_{i}"] = k
        print(f"🔑 {name}: {len(parts)} keys mili (rotation chalu)")


def tg_delete(token, chat_id, msg_id):
    if not (token and chat_id and msg_id):
        return
    try:
        requests.post(f"https://api.telegram.org/bot{token}/deleteMessage",
                      data={"chat_id": chat_id, "message_id": msg_id}, timeout=15)
    except Exception:
        pass


_LAST_TG_PHOTO_FILE_ID = ""


def tg_send_photo(token, chat_id, path, caption=""):
    """v4.03: Send Reel Cover / Designer IG Story photo to Telegram & capture highest-res file_id for Meta Media Bridge."""
    global _LAST_TG_PHOTO_FILE_ID
    _LAST_TG_PHOTO_FILE_ID = ""
    p = Path(path) if path else None
    if not (token and chat_id and p and p.exists()) or p.stat().st_size > 10 * 1024 * 1024:
        return False
    try:
        with open(p, "rb") as f:
            r = requests.post(
                f"https://api.telegram.org/bot{token}/sendPhoto",
                data={"chat_id": chat_id, "caption": caption[:950]},
                files={"photo": (p.name, f, "image/jpeg")},
                timeout=90,
            )
        if r.ok:
            try:
                photos = (r.json().get("result") or {}).get("photo") or []
                if photos:
                    _LAST_TG_PHOTO_FILE_ID = str(photos[-1].get("file_id") or "")
            except Exception:
                pass
        return r.ok
    except Exception as e:
        print("TG photo error:", e)
        return False


def tg_send_video(token, chat_id, video_path, caption=""):
    if not token or not chat_id:
        return False
    vp = Path(video_path)
    if not vp.exists():
        return False
    size_mb = vp.stat().st_size / (1024 * 1024)
    send_p = vp
    extra_note = ""
    _is_short_cap = "[SHORT]" in str(caption or "")
    if _is_short_cap and size_mb > 19.0:
        # Keep Telegram copy < 19 MB so Bot getFile emergency backup ALWAYS works, while Full HD Master uploads uncompressed!
        comp = _make_tg_copy(vp, max_mb=19.2, maxrate="2500k")
        if comp:
            send_p = comp
    elif size_mb > 48.0:
        comp = _make_tg_copy(vp, max_mb=48.5, maxrate="3200k")
        if comp:
            send_p = comp
            extra_note = f"\n(Telegram preview {comp.stat().st_size/(1024*1024):.1f} MB — Full {size_mb:.1f} MB HD Master auto-publish me jayega!)"
        else:
            return False
    try:
        with open(send_p, "rb") as f:
            r = requests.post(
                f"https://api.telegram.org/bot{token}/sendVideo",
                data={"chat_id": chat_id, "caption": (caption + extra_note)[:950], "supports_streaming": "true"},
                files={"video": (vp.name, f, "video/mp4")},
                timeout=300,
            )
        print("TG sendVideo status:", r.status_code)
        if r.ok:
            try:
                _res_v = (r.json() or {}).get("result") or {}
                _fid = ((_res_v.get("video") or _res_v.get("document") or {}).get("file_id") or "").strip()
                if _fid:
                    globals()["_LAST_TG_VIDEO_FILE_ID"] = _fid
            except Exception:
                pass
        return r.ok
    except Exception as e:
        print("TG video error:", e)
        return False


def _verify_direct_media_url(url, is_image=False):
    """v4.04: Verify uploaded URL actually serves raw MP4/JPEG bytes (rejects HTML challenge/block pages!)."""
    try:
        r = requests.get(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/128.0.0.0 Safari/537.36",
                "Range": "bytes=0-63",
            },
            timeout=12,
            stream=True,
            allow_redirects=True,
        )
        if not (200 <= r.status_code < 300):
            return False, f"HTTP {r.status_code}"
        ctype = (r.headers.get("Content-Type") or "").lower()
        if "text/html" in ctype or "application/xhtml" in ctype:
            return False, "HTML content-type"
        head = next(r.iter_content(chunk_size=64), b"") or b""
        r.close()
        low = head.lstrip().lower()
        if low.startswith((b"<!doctype", b"<html", b"<head", b"<?xml", b"{")):
            return False, "HTML/JSON body"
        if is_image:
            if head[:2] == b"\xff\xd8" or head[:4] == b"\x89PNG" or head[:4] == b"RIFF":
                return True, "valid image"
            return False, "non-image header"
        if b"ftyp" in head[:32] or head[:4] == b"\x1a\x45\xdf\xa3" or "video/" in ctype or "octet-stream" in ctype:
            return True, "valid MP4"
        return False, "unrecognized header"
    except Exception as e:
        return False, str(e)[:45]


def public_link(video_path):
    """v4.04: Verified Full-HD Direct MP4/JPG hosting (up to 1 GB / 200 MB Long Videos — qu.ax removed!).
    Order: litterbox (1GB/72h) -> catbox.moe (200MB/permanent) -> uguu.se (128MB/24h) -> tmpfiles (512MB/1h)."""
    if (os.environ.get("VG_PUBLIC_LINK") or "haan").strip().lower() in ("nahi", "no", "0", "off"):
        return None, "band hai"
    vp = Path(video_path)
    if not vp.exists():
        return None, "file nahi"
    errs = []
    size_mb = vp.stat().st_size / (1024 * 1024)
    _ext = (vp.suffix or ".mp4").lower()
    _is_img = _ext in (".jpg", ".jpeg", ".png", ".webp")
    _is_txt = _ext in (".txt", ".md", ".log")
    _mime = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp",
             ".txt": "text/plain", ".md": "text/markdown"}.get(_ext, "video/mp4")
    _up_name = f"VG_media_{time.strftime('%Y%m%d_%H%M%S')}{_ext}"
    _ua = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/128.0.0.0 Safari/537.36"}

    # v9.11: Permanent hosts FIRST (catbox 200MB permanent + 0x0.st 30-365d) so 30-day scheduled videos never expire!
    hosts = [
        ("catbox", "https://catbox.moe/user/api.php",
         {"reqtype": "fileupload"}, "fileToUpload", 200, 120, 2, "permanent CDN (30+ din safe)"),
        ("0x0", "https://0x0.st",
         {}, "file", 512, 90, 1, "30+ din CDN"),
        ("litterbox", "https://litterbox.catbox.moe/resources/internals/api.php",
         {"reqtype": "fileupload", "time": "72h"}, "fileToUpload", 1000, 90, 2, "72 ghante"),
        ("uguu", "https://uguu.se/upload",
         {}, "files[]", 128, 60, 1, "24 ghante"),
        ("tmpfiles", "https://tmpfiles.org/api/v1/upload",
         {}, "file", 512, 60, 1, "1 ghanta (⚠️ turant publish karein)"),
    ]

    for name, url, data, field, max_mb, tout, retries, ttl_lbl in hosts:
        if size_mb > max_mb:
            errs.append(f"{name}: file badi ({size_mb:.0f}MB)")
            continue
        for attempt in range(retries):
            try:
                with open(vp, "rb") as f:
                    r = requests.post(url, data=data, files={field: (_up_name, f, _mime)}, headers=_ua, timeout=tout)
                if r.ok:
                    link = ""
                    if name == "uguu":
                        j = r.json() or {}
                        arr = j.get("files") or []
                        link = str((arr[0].get("url") if arr and isinstance(arr[0], dict) else "") or "").strip()
                    elif name == "tmpfiles":
                        j = r.json() or {}
                        raw_l = str(((j.get("data") or {}).get("url")) or "").strip()
                        if raw_l.startswith("http"):
                            link = raw_l.replace("http://tmpfiles.org/", "https://tmpfiles.org/").replace("tmpfiles.org/", "tmpfiles.org/dl/")
                    else:
                        cand = (r.text or "").strip()
                        if cand.startswith("http") and " " not in cand and len(cand) < 220:
                            link = cand
                    if link.startswith("http"):
                        if _is_txt:
                            return link, ttl_lbl
                        vok, vwhy = _verify_direct_media_url(link, is_image=_is_img)
                        if vok:
                            return link, ttl_lbl
                        errs.append(f"{name}: verify fail ({vwhy})")
                        break
                errs.append(f"{name}: HTTP {r.status_code}")
            except Exception as e:
                errs.append(f"{name}: {str(e)[:55]}")
            if attempt + 1 < retries:
                time.sleep(3)
    return None, "; ".join(errs)[:180]


def _prepare_rclone():
    conf = (os.environ.get("RCLONE_CONF") or "").strip()
    if not conf:
        return None, "RCLONE_CONF secret khali hai"
    idx = conf.find("[gdrive]")
    if idx != -1:
        conf = conf[idx:]
    rclone_cfg = Path.home() / ".config" / "rclone" / "rclone.conf"
    rclone_cfg.parent.mkdir(parents=True, exist_ok=True)
    rclone_cfg.write_text(conf.strip() + "\n", encoding="utf-8")
    return rclone_cfg, None


def upload_video_first(video_path):
    """STEP 1 (INSTANT): Upload ONLY the master MP4 to Google Drive first & return (url_or_path, err_msg)."""
    cfg, err = _prepare_rclone()
    if err:
        return None, err
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    remote_dir = f"gdrive:VG Videos/{today}"
    remote_file = f"{remote_dir}/{Path(video_path).name}"
    try:
        cp = subprocess.run(["rclone", "copy", str(video_path), remote_dir], capture_output=True, text=True, timeout=300)
        if cp.returncode != 0:
            return None, (cp.stderr or cp.stdout or "rclone copy failed").strip()[-220:]
        lk = subprocess.run(["rclone", "link", remote_file], capture_output=True, text=True, timeout=60)
        url = (lk.stdout or "").strip()
        return (url if url.startswith("http") else f"VG Videos/{today}/{Path(video_path).name}"), None
    except Exception as e:
        return None, str(e)[:200]


def upload_extras_background(video_path):
    """STEP 3 (AFTER USER ALREADY HAS VIDEO): Upload thumbnails, UPLOAD.txt, EDL, and _EDIT_KIT/ to Drive."""
    cfg, err = _prepare_rclone()
    if err:
        return
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    remote_dir = f"gdrive:VG Videos/{today}"
    stem = Path(video_path).stem
    for ext_f in Path(video_path).parent.glob(f"{stem}*"):
        try:
            if ext_f.is_file() and ext_f != Path(video_path):
                subprocess.run(["rclone", "copy", str(ext_f), remote_dir], check=False, timeout=120)
            elif ext_f.is_dir() and ext_f.name.endswith("_EDIT_KIT"):
                subprocess.run(["rclone", "copy", str(ext_f), f"{remote_dir}/{ext_f.name}"], check=False, timeout=300)
        except Exception as e:
            print("Extra upload skip:", e)


def auto_setup():
    """v3.68: Deno (YouTube ke liye) + naya yt-dlp KHUD – workflow file badalne ki zaroorat nahi."""
    import shutil
    bindir = str(Path(sys.executable).parent)
    if bindir not in os.environ.get("PATH", ""):
        os.environ["PATH"] = bindir + os.pathsep + os.environ.get("PATH", "")
    if shutil.which("deno"):
        print("auto_setup: deno mila ✓")
        return
    try:
        r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "deno", "yt-dlp[default]"],
                           capture_output=True, text=True, timeout=240)
        print("auto_setup:", "deno + yt-dlp lag gaye ✓" if r.returncode == 0 else r.stderr[-200:])
    except Exception as e:
        print("auto_setup skip:", e)


def main():
    t0 = time.time()
    auto_setup()
    script_text = (os.environ.get("INPUT_SCRIPT") or "").strip()
    video_mode = (os.environ.get("INPUT_MODE") or "SHORT").strip().upper()
    tg_token = (os.environ.get("TG_TOKEN") or "").strip()
    tg_chat = (os.environ.get("TG_CHAT_ID") or "").strip()

    if not script_text:
        print("ERROR: Script khali hai!")
        sys.exit(1)

    # v7.11: Auto-Pilot tag (script ka hissa nahi — bola nahi jayega)
    global AP_JOB
    _ap_lines = [l for l in script_text.splitlines() if l.strip().upper().startswith("AP_JOB:")]
    if _ap_lines:
        AP_JOB = _ap_lines[-1].split(":", 1)[1].strip()
        script_text = "\n".join(l for l in script_text.splitlines() if not l.strip().upper().startswith("AP_JOB:")).strip()
        print(f"🤖 Auto-Pilot job: {AP_JOB}")
    split_multi_keys()

    # v8.3 TEST MODE: "VG_TEST_SCRIPT: 3" -> app/test_scripts.json ki script #3 (publish nahi, sirf report)
    _tl = [l for l in script_text.splitlines() if l.strip().upper().startswith("VG_TEST_SCRIPT:")]
    if _tl:
        try:
            _k = int(re.sub(r"\D", "", _tl[-1].split(":", 1)[1]) or 0)
            _ts = json.loads((ROOT / "app" / "test_scripts.json").read_text(encoding="utf-8"))
            _sc = _ts[_k % len(_ts)]
            TEST_RUN.update(on=True, name=f"#{_k + 1} {_sc.get('cat', '')}")
            script_text = "\n".join(_sc["lines"])
            print(f"🧪 TEST MODE: script {TEST_RUN['name']} ({len(_sc['lines'])} lines)")
        except Exception as _te:
            print("test script load fail:", _te)
    if re.search(r"(?im)^\s*VEDIT_ID\s*:", script_text):
        VEDIT.update(on=True, pid=re.search(r"(?im)^\s*VEDIT_ID\s*:\s*(\S+)", script_text).group(1))

    # v3.79: "meri awaaz" – worker script ke upar VOICE_FILE_ID line jodta hai -> Telegram se recording
    voice_path = None
    _lines0 = script_text.splitlines()
    if _lines0 and _lines0[0].strip().upper().startswith("VOICE_FILE_ID:"):
        _vid = _lines0[0].split(":", 1)[1].strip()
        script_text = "\n".join(_lines0[1:]).strip()
        try:
            info = requests.get(f"https://api.telegram.org/bot{tg_token}/getFile", params={"file_id": _vid}, timeout=30).json()
            fp = (info.get("result") or {}).get("file_path") or ""
            if fp:
                ext = Path(fp).suffix or ".ogg"
                vp_ = JOBS / f"meri_awaaz{ext}"
                rr = requests.get(f"https://api.telegram.org/file/bot{tg_token}/{fp}", timeout=120)
                if rr.ok and len(rr.content) > 2000:
                    vp_.write_bytes(rr.content); voice_path = vp_
        except Exception as e:
            print("voice download error:", e)
        if not voice_path:
            tg_send_text(tg_token, tg_chat, "⚠️ Aapki awaaz download nahi hui – AI awaaz se bana raha hoon.")

    if video_mode == "LONG" and not script_text.upper().startswith("LONG"):
        script_text = "LONG\n" + script_text

    # v6.25: Agar GitHub Secret COMFYUI_URL khaali ho to Worker / seekha/comfy_url.json se live URL lao
    if not (os.environ.get("COMFYUI_URL") or "").strip():
        _cu = ""
        try:
            _wurl = os.environ.get("VG_WORKER_URL", "https://vg-bots.laxmandan2489.workers.dev").rstrip("/") + "/vg-comfy"
            _cr = requests.get(_wurl, headers={"X-VG-Auth": tg_token}, timeout=8)
            if _cr.ok:
                _cu = str((_cr.json() or {}).get("url") or "").strip()
        except Exception:
            _cu = ""
        if not _cu:
            try:
                _cf_file = ROOT / "seekha" / "comfy_url.json"
                if _cf_file.exists():
                    _cu = str(json.loads(_cf_file.read_text(encoding="utf-8")).get("url") or "").strip()
            except Exception:
                _cu = ""
        if _cu.startswith("http"):
            os.environ["COMFYUI_URL"] = _cu
            print(f"[v6.25] Live COMFYUI_URL mila: {_cu}")

    keys_lines = []
    for env_k, file_k in [
        ("GEMINI_KEY", "GEMINI_API_KEY"),
        ("PIXABAY_KEY", "PIXABAY_API_KEY"),
        ("PEXELS_KEY", "PEXELS_API_KEY"),
        ("YOUTUBE_KEY", "YOUTUBE_API_KEY"),
        ("GROQ_KEY", "GROQ_API_KEY"),
        ("OPENROUTER_KEY", "OPENROUTER_API_KEY"),   # v3.66: Gemini limit khatam -> free backup AI
        ("HF_TOKEN", "HF_TOKEN"),                   # v6.24: HuggingFace Free FLUX
        ("POLLINATIONS_API_KEY", "POLLINATIONS_API_KEY"),   # v6.24: Pollinations Free Key
        ("COMFYUI_URL", "COMFYUI_URL"),             # v6.24: Free GPU ComfyUI Tunnel
        ("NVIDIA_API_KEY", "NVIDIA_API_KEY"),       # v6.24: NVIDIA NIM Free API
        ("FAL_KEY", "FAL_KEY"),                     # v6.24: Fal.ai Free Starter Credits
        ("BRAVE_KEY", "BRAVE_API_KEY"),             # v3.66: optional extra video/photo search
    ]:
        if os.environ.get(env_k):
            keys_lines.append(f"{file_k}={os.environ[env_k].strip()}")
    if tg_token:
        keys_lines.append(f"TELEGRAM_BOT_TOKEN={tg_token}")
    if tg_chat:
        keys_lines.append(f"TELEGRAM_CHAT_ID={tg_chat}")
    (ROOT / "api keys.txt").write_text("\n".join(keys_lines) + "\n", encoding="utf-8")

    # v3.67: "SYSTEM JAANCH KARO" -> video nahi, sirf cloud ki har cheez test karke Telegram report
    _first = script_text.strip().splitlines()[0].strip().upper() if script_text.strip() else ""
    if _first.startswith(("SYSTEM JAANCH", "YTDLP JAANCH", "SYSTEM CHECK")):
        sid = tg_send_text(tg_token, tg_chat, "🩺 SYSTEM JAANCH shuru – 1-3 minute (video nahi banegi)...")
        try:
            sys.path.insert(0, str(ROOT / "app"))
            import net_check
            msg, _rows = net_check.run(full=True)
        except Exception as e:
            msg = f"🩺 SYSTEM JAANCH fail: {e}"
        print(msg)
        tg_edit_text(tg_token, tg_chat, sid, msg[:4000]) if sid else tg_send_text(tg_token, tg_chat, msg)
        sys.exit(0)


    sp = JOBS / "script_cloud.txt"
    res = JOBS / "result_cloud.json"
    sp.write_text(script_text + "\n", encoding="utf-8")
    try: res.unlink()                                 # v3.74: pichhli video ka result galti se na uthe
    except Exception: pass

    first_line = next((l.strip() for l in script_text.splitlines() if l.strip() and l.strip().upper() not in ("LONG", "SHORT")), "Cloud Video")[:55]
    if VEDIT["on"]:
        first_line = f"✏️ V-Editor render ({VEDIT['pid']})"

    # v3.64: Create ONE live-updating Telegram progress card for THIS video!
    status_id = tg_send_text(
        tg_token, tg_chat,
        f"🎬 [{video_mode}] {first_line}\n⏳ क्लाउड सर्वर तैयार हो गया — काम शुरू हो रहा है..."
    )

    env = dict(os.environ)
    env["VG_SCRIPT"] = str(sp)
    env["VG_RESULT"] = str(res)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    # v3.86 SPEED: GPU-less cloud runner par blender_doc_stage=nahi (fast 2.5D parallax, 8-12 min bachat, 0% visual loss)
    _sty = {"remotion_beats": "haan", "blender_doc_stage": "nahi", "ek_saath_shots": "2", "edit_kit": "nahi",
            "director": "haan", "quality_loop": "nahi", "check_bot": "nahi",   # v5.0: Hybrid Director, ek hi try
            "fact_check": "nahi", "line_brief": "nahi"}   # v5.1: Gemini ki free limit visual jaanch ke liye bachao
    if voice_path:                                    # v3.79: aapki recording -> voice = meri (Whisper se timing)
        _sty["voice"] = "meri"; env["VG_VOICE"] = str(voice_path)
    env["VG_STYLE_JSON"] = json.dumps(_sty)
    env.setdefault("VG_VISUAL_THREADS", "5")   # v3.78: cloud pe 5 lines ek saath (RAM 7 GB pe pehle 2 hi chalti thi)
    # v3.77: quality loop ko kitna samay mil sakta hai (GitHub job limit se pehle video bhejni hai)
    _hl = float(os.environ.get("VG_HARD_LIMIT_MIN", "46"))
    # v3.86 SPEED: Shorts budget 15 min (Long 35 min) taaki 40-min hang na ho; 80+ score pe Round 1 me turant deliver!
    _cap_min = 35.0 if video_mode == "LONG" else 15.0
    env.setdefault("VG_TIME_BUDGET_MIN", str(min(_cap_min, max(12.0, _hl - 6 - (time.time() - t0) / 60))))

    proc = subprocess.Popen(
        [sys.executable, "-u", str(ROOT / "app" / "make_video.py")],
        cwd=str(ROOT), env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
        start_new_session=(os.name != "nt"),         # v3.74: bache hue Chrome/ffmpeg ko poore group ke saath band kar sakein
    )
    last_stage = "⏳ स्क्रिप्ट पढ़ी जा रही है..."
    last_edit = 0.0
    # v3.73 WATCHDOG: atke / bahut der chale to KHUD Telegram par batao + log bhejo (raat ko bhi pata chale)
    import collections, threading
    W = {"last_out": time.time(), "tail": collections.deque(maxlen=40), "killed": "", "warned": False,
         "stage": last_stage}
    STALL_WARN = float(os.environ.get("VG_STALL_WARN_MIN", "10")) * 60
    STALL_KILL = float(os.environ.get("VG_STALL_KILL_MIN", "22")) * 60
    HARD_LIMIT = float(os.environ.get("VG_HARD_LIMIT_MIN", "46")) * 60   # GitHub job 55 min pe chupchaap katta hai

    def _kill_all():
        """v3.74: make_video + uske bache hue bachche (Chrome thumbnail, ffmpeg, yt-dlp) sab band."""
        try:
            if hasattr(os, "killpg"):
                import signal
                os.killpg(proc.pid, signal.SIGKILL)
        except Exception:
            pass
        try:
            proc.kill()
        except Exception:
            pass

    def _video_ready():
        try:
            if res.exists():
                d_ = json.loads(res.read_text(encoding="utf-8"))
                v_ = d_.get("video")
                return bool(v_ and Path(v_).exists())
        except Exception:
            return False
        return False

    def watchdog():
        last_beat = time.time()
        while proc.poll() is None:
            time.sleep(max(1.0, min(20.0, STALL_WARN / 3)))
            now_ = time.time()
            idle = now_ - W["last_out"]; el = now_ - t0
            if idle >= STALL_WARN and not W["warned"]:
                W["warned"] = True
                tg_send_text(tg_token, tg_chat,
                             f"⚠️ [{video_mode}] {first_line}\n{int(idle // 60)} minute se koi progress nahi.\n"
                             f"Kahan atka: {W['stage']}\nAakhri lines:\n" + "".join(list(W["tail"])[-8:])[-1500:] +
                             f"\n(Agar {int(STALL_KILL // 60)} min tak aise raha to main khud band karke log bhejunga.)")
            if idle < min(60.0, STALL_WARN / 2) and W["warned"]:      # nayi hal-chal aayi -> agli baar phir chetavni
                W["warned"] = False
            reason = ""
            if _video_ready() and idle >= 60:                # v3.74: video ban chuki, program band nahi ho raha -> aage badho
                W["done_but_stuck"] = True
                _kill_all(); return
            if idle >= STALL_KILL:
                reason = f"{int(idle // 60)} minute se atki hui thi ({W['stage']})"
            elif el >= HARD_LIMIT:
                reason = f"{int(el // 60)} minute ho gaye – GitHub 55 min pe chupchaap kaat deta, isliye pehle hi roki"
            if reason:
                W["killed"] = reason
                _kill_all()
                return
            if now_ - last_beat >= 150:                    # har 2.5 min: card par 'zinda hai' + samay
                last_beat = now_
                tg_edit_text(tg_token, tg_chat, status_id,
                             f"🎬 [{video_mode}] {first_line}\n{W['stage']}\n⏱ समय: {_fmt_elapsed(el)}"
                             f" | आखिरी हलचल: {int(idle)} सेकंड पहले")

    threading.Thread(target=watchdog, daemon=True).start()

    def _lines():
        try:
            for ln in proc.stdout:
                yield ln
        except Exception:
            return

    import queue
    LQ = queue.Queue()

    def _reader():                                   # v3.74: padhna alag thread me – EOF ka intezaar main kaam na roke
        for ln in _lines():
            LQ.put(ln)
        LQ.put(None)

    threading.Thread(target=_reader, daemon=True).start()

    def _stream():
        exited_at = None
        while True:
            # v3.82 BIG FIX: check proc.poll() on EVERY loop (even when zombie Chrome spams DBus errors non-stop!)
            if proc.poll() is not None:
                exited_at = exited_at or time.time()
                if time.time() - exited_at > 3.0:
                    print("cloud_run: make_video khatam – zombie Chrome/child band kar raha hoon")
                    _kill_all()
                    return
            try:
                ln = LQ.get(timeout=1.5)
            except queue.Empty:
                continue
            if ln is None:
                return
            yield ln

    for raw_line in _stream():
        sys.stdout.write(raw_line)
        sys.stdout.flush()
        W["last_out"] = time.time(); W["tail"].append(raw_line[:300])
        st = _stage_from_line(raw_line)
        if st: W["stage"] = st
        now = time.time()
        if st and (st != last_stage or (now - last_edit) >= 18):
            last_stage = st
            if (now - last_edit) >= 8:
                tg_edit_text(
                    tg_token, tg_chat, status_id,
                    f"🎬 [{video_mode}] {first_line}\n{last_stage}\n⏱ समय: {_fmt_elapsed(now - t0)}"
                )
                last_edit = now
    rc = proc.wait()
    _kill_all()                                       # v3.74: Chrome jaise bache process bhi band (disk/RAM free)
    if W.get("done_but_stuck") and _video_ready():
        rc = 0
    print("make_video.py exit code:", rc)

    out_mp4 = None
    vrep_md = None; vrep_sum = None; review_sc = None; dir_rep = {}; dir_script = None
    vid_meta = {}; reel_cover_p = None; ig_story_p = None; vid_cat = "general"
    if res.exists():
        try:
            data = json.loads(res.read_text(encoding="utf-8"))
            cand = data.get("video") or data.get("out") or data.get("path")
            vrep_md = data.get("visual_report"); vrep_sum = data.get("visual_summary")
            review_sc = (data.get("review") or {}).get("score")
            dir_rep = data.get("director") or {}
            dir_script = data.get("director_script")
            vid_meta = data.get("meta") or {}
            reel_cover_p = data.get("reel_cover")
            ig_story_p = data.get("ig_story")
            vid_cat = data.get("category") or "general"
            if data.get("source_url"):                 # v6.3.6: viral clip asal me kahan se aayi (YouTube/X/Reddit)
                first_line = ("🎬 Asli clip: " + str(data["source_url"])[:120] +
                              (f"\n↪️ {data['source_note']}" if data.get("source_note") else ""))
            if data.get("series_credits"):             # v6.5: Series per-clip @creator + source URLs
                _sc_lines = []
                for _ci in data["series_credits"][:12]:
                    _num = _ci.get("rank") or ""
                    _cr = _ci.get("creator") or "@creator"
                    _su = _ci.get("url") or ""
                    _sc_lines.append(f"#{_num} {_cr} — {_su}".strip())
                if _sc_lines:
                    _cred_blk = "\n\n📌 Clip Credits:\n" + "\n".join(_sc_lines)
                    vid_meta["description"] = (vid_meta.get("description") or "") + _cred_blk
                    first_line = f"📺 {data.get('series_title') or 'Series Part'} ({len(_sc_lines)} clips + credits)"
            if cand and Path(cand).exists():
                out_mp4 = Path(cand)
        except Exception as e:
            print("result parse err:", e)

    if not out_mp4 and (ROOT / "output").exists():
        mp4s = sorted([p for p in (ROOT / "output").glob("*.mp4") if p.stat().st_mtime >= t0 - 5],   # v3.74: purani nahi
                      key=lambda p: p.stat().st_mtime, reverse=True)
        if mp4s:
            out_mp4 = mp4s[0]

    if out_mp4 and out_mp4.exists():
        art = ROOT / "cloud_output.mp4"
        art.write_bytes(out_mp4.read_bytes())
        size_mb = out_mp4.stat().st_size / (1024 * 1024)

        tg_edit_text(
            tg_token, tg_chat, status_id,
            f"🎬 [{video_mode}] {first_line}\n☁️ वीडियो बन गई ({size_mb:.1f} MB)! Telegram और Direct Download लिंक भेज रहा हूँ...\n⏱ समय: {_fmt_elapsed(time.time() - t0)}"
        )

        # v3.86 INSTANT DELIVERY: Playable Telegram video PEHLE (5 sec me!), phir turant fast download link!
        _use_drive = os.environ.get("VG_ENABLE_DRIVE", "0").strip().lower() in ("1", "true", "haan", "yes")
        drive_info, drive_err = upload_video_first(out_mp4) if _use_drive else (None, "khali")
        _gh_srv = os.environ.get("GITHUB_SERVER_URL", "https://github.com").rstrip("/")
        _gh_repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
        _gh_rid = os.environ.get("GITHUB_RUN_ID", "").strip()
        _gh_url = f"{_gh_srv}/{_gh_repo}/actions/runs/{_gh_rid}" if (_gh_repo and _gh_rid) else ""
        cap = f"✅ Cloud Video Ready ({size_mb:.1f} MB • {_fmt_elapsed(time.time() - t0)})\n{first_line}"
        if dir_rep.get("score") is None and dir_rep.get("judge") in ("clip", "none", ""):
            cap += f"\n⚠️ Visual score: AI aankh nahi chali (sirf CLIP) — {dir_rep.get('beats', 0)} shot"
            cap += f"\n🎞 {dir_rep.get('video_shots', 0)} asli video + {dir_rep.get('ai_shots', 0)} AI shot"
            if dir_rep.get("ai_fail"):
                cap += f"\n⚠️ {dir_rep['ai_fail']} AI photo nahi bani – " + (str(dir_rep.get("ai_why") or "wajah log me"))[:160]
        elif dir_rep.get("score") is not None:          # v5.0: asli score – AI Vision ne har shot dekh ke diya
            _ds = float(dir_rep["score"])
            _jw = str(dir_rep.get("judge") or "")
            _jt = ("⚠️ sirf CLIP andaza – AI aankh nahi chali, score bharosemand nahi" if _jw in ("clip", "none", "")
                   else f"jaancha: {_jw}")
            cap += (f"\n🎯 Visual match: {_ds:.0f}/100" + (" ✅" if _ds >= 80 else " ⚠️") + f" ({_jt}, {dir_rep.get('beats')} shot)"
                    f"\n🎞 {dir_rep.get('video_shots', 0)} asli video + {dir_rep.get('ai_shots', 0)} AI shot")
            if dir_rep.get("ai_fail"):
                cap += f"\n⚠️ {dir_rep['ai_fail']} AI photo nahi bani – " + (str(dir_rep.get("ai_why") or "wajah log me"))[:160]
            if dir_rep.get("weak_lines"):
                cap += f"\n🔎 kamzor lines: {', '.join(str(x) for x in dir_rep['weak_lines'][:8])}"
        elif review_sc is not None:
            cap += f"\n🎯 Visual score: {review_sc}/100" + (" ✅" if float(review_sc) >= 80 else " (80 se kam – report dekho)")
        if isinstance(dir_rep.get("fix"), dict) and dir_rep["fix"].get("before") is not None:   # v8.2
            _fx = dir_rep["fix"]
            cap += (f"\n🔧 Sudhar: {_fx.get('before')} -> {_fx.get('after')} ({_fx.get('ai', 0)} AI behtar, "
                    f"{_fx.get('drop', 0)} galat shot hataye, {_fx.get('card', 0)} card)")
        if drive_info:
            cap += f"\n📁 Drive HD: {drive_info}"
        if _gh_url:
            cap += f"\n⬇️ Direct HD: {_gh_url}"

        # v8.3 V-EDITOR: har video ka project (Edit button) – gate se pehle, taaki Draft me bhi Edit mile
        _edit_url = ""
        try:
            _data_v = json.loads(res.read_text(encoding="utf-8")) if res.exists() else {}
        except Exception:
            _data_v = {}
        _sc_v = dir_rep.get("score") if dir_rep.get("score") is not None else review_sc
        try:
            _sc_v = int(round(float(_sc_v))) if _sc_v is not None else None
        except Exception:
            _sc_v = None
        if not str(first_line).startswith(("🎬 Asli clip", "📺")):   # viral clip / series alag engine hai
            _edit_url = _veditor_pack(_data_v, tg_token, tg_chat, video_mode, vid_meta.get("yt_title") or first_line,
                                      _sc_v, dir_rep.get("weak_lines") or [])
        if _edit_url:
            cap += f"\n✏️ Edit (photo/clip/effect/caption badlo): {_edit_url}"
        if VEDIT["on"]:
            cap = "✏️ V-Editor se dobara bani (aapke badlav laage)\n" + cap
        if TEST_RUN["on"]:
            cap = f"🧪 TEST {TEST_RUN['name']} — publish nahi hogi\n" + cap

        # v7.8 STRICT 85+ PRE-TELEGRAM GATE (style.txt: strict_85_gate = haan, min_publish_score = 85)
        _strict85 = True
        _min_sc = 85
        try:
            _st_p = ROOT / "style.txt"
            if _st_p.exists():
                for _ln in _st_p.read_text(encoding="utf-8", errors="ignore").splitlines():
                    if "=" not in _ln or _ln.strip().startswith("#"): continue
                    _sk, _sv = _ln.split("=", 1)
                    _sk = _sk.strip().lower()
                    _sv = _sv.split("(")[0].split("#")[0].strip().lower()
                    if _sk == "strict_85_gate":
                        _strict85 = _sv not in ("nahi", "no", "false", "0", "off")
                    elif _sk == "min_publish_score" and _sv.isdigit():
                        _min_sc = int(_sv)
        except Exception as _ste:
            print(f"⚠️ style.txt strict_85_gate read skip: {_ste}")

        _pre_vscore = None
        _pre_qc_ok = True
        _pre_qc_probs = []
        try:
            if dir_rep.get("score") is not None:
                _pre_vscore = int(round(float(dir_rep["score"])))
            elif review_sc is not None:
                _pre_vscore = int(round(float(review_sc)))
            _vp_pre = Path(str(vid_path)) if "vid_path" in locals() and vid_path else out_mp4
            _vs_pre = _vp_pre.with_name(_vp_pre.stem + "_visual_script.md")
            if _pre_vscore is None and _vs_pre.exists():
                _m_pre = re.search(r"Visual Script\s*[–-]\s*(\d{1,3})/100", _vs_pre.read_text(encoding="utf-8", errors="ignore"))
                if _m_pre:
                    _pre_vscore = int(_m_pre.group(1))
            _qc_pre = _vp_pre.with_name(_vp_pre.stem + "_QC.json")
            if _qc_pre.exists():
                _qd_pre = json.loads(_qc_pre.read_text(encoding="utf-8", errors="ignore"))
                _pre_qc_probs = list(_qd_pre.get("problems") or [])
                _pre_qc_ok = len(_pre_qc_probs) == 0
        except Exception as _pqe:
            print(f"⚠️ v7.8 pre-gate score read skip: {_pqe}")

        _ap_fact_noscore = bool(AP_JOB) and "|viral|" not in f"{AP_JOB}|" and _pre_vscore is None
        _gate_fail = _strict85 and ((not _pre_qc_ok) or _ap_fact_noscore or (_pre_vscore is not None and _pre_vscore < _min_sc))
        if VEDIT["on"] and _gate_fail:
            print("✏️ V-Editor video: 85 wala gate nahi (aapne khud badlav kiye) – normal bhej raha hoon")
            _gate_fail = False
        if TEST_RUN["on"]:                              # v8.3: test – hamesha bhejo, kabhi publish nahi
            tg_send_video(tg_token, tg_chat, out_mp4, caption=cap)
            _t_rep = (f"🧪 TEST {TEST_RUN['name']} report\n🎯 score: {_pre_vscore if _pre_vscore is not None else '—'}"
                      f" | QC: {'saaf' if _pre_qc_ok else ', '.join(str(x) for x in _pre_qc_probs[:2])}\n"
                      f"🔎 kamzor lines: {', '.join(str(x) for x in (dir_rep.get('weak_lines') or [])[:10]) or '—'}\n"
                      f"🎞 {dir_rep.get('video_shots', 0)} asli video + {dir_rep.get('ai_shots', 0)} AI shot"
                      + (f" | ⚠️ {dir_rep['ai_fail']} AI photo fail" if dir_rep.get("ai_fail") else "")
                      + f"\n⏱ {_fmt_elapsed(time.time() - t0)}")
            tg_send_text(tg_token, tg_chat, _t_rep)
            if vrep_md:
                try:
                    tg_send_document(tg_token, tg_chat, vrep_md, "🧾 Visual Report (test)")
                except Exception:
                    pass
            tg_edit_text(tg_token, tg_chat, status_id, f"🧪 [{video_mode}] TEST {TEST_RUN['name']} poora ✓")
            try:
                _q_url = os.environ.get("VG_WORKER_URL", "https://vg-bots.laxmandan2489.workers.dev").rstrip("/") + "/queue-next"
                requests.post(_q_url, json={"_vg_queue_next": True, "auth": tg_token[:16], "chat_id": tg_chat}, timeout=20)
            except Exception:
                pass
            register_run_log(tg_token, tg_chat, first_line, video_mode, "test", _fmt_elapsed(time.time() - t0))
            sys.exit(0)
        if _gate_fail:
            _why_rj = (f"QC Fail ({', '.join(str(x) for x in _pre_qc_probs[:2])})" if not _pre_qc_ok
                       else ("Score nahi mila (85+ pakka nahi)" if _pre_vscore is None else f"Score {_pre_vscore}/100 (< {_min_sc})"))
            # v8.3 DRAFT: video phenki nahi jaati – aapko dikhti hai (publish NAHI hogi), Edit se sudhaar sakte ho
            _draft = _yes_st("draft_mode", "haan") and (not AP_JOB or _yes_st("draft_autopilot", "haan"))
            if _draft:
                print(f"📝 v8.3 DRAFT ({_why_rj}) — video aapko bhej raha hoon (publish nahi hogi).")
                _dcap = (f"📝 DRAFT — {_why_rj}\nYe video publish list me NAHI jaayegi. "
                         + ("Edit button se kamzor shot badlo, phir dobara render karo.\n" if _edit_url else "\n")
                         + ("🤖 Auto-Pilot ki video\n" if AP_JOB else "") + cap)
                try:
                    tg_send_video(tg_token, tg_chat, out_mp4, caption=_dcap[:1020])
                    if len(_dcap) > 1020:
                        tg_send_text(tg_token, tg_chat, _dcap[1000:3900])
                except Exception as _de:
                    print("draft send fail:", _de)
                tg_edit_text(tg_token, tg_chat, status_id, f"📝 [{video_mode}] {first_line}\nDraft bhej di ({_why_rj}).")
                # v8.5: < 85% Draft video par bhi manual Publish Card (style.txt: draft_publish_button = haan)
                if _yes_st("draft_publish_button", "haan") and tg_token:
                    try:
                        _d_tg_fid = str(globals().get("_LAST_TG_VIDEO_FILE_ID") or "").strip()
                        _d_dl, _ = public_link(out_mp4)
                        _d_cov_u, _d_cov_f = "", ""
                        _d_th_k = "16x9" if video_mode == "LONG" else "short"
                        _d_th_p = out_mp4.parent / f"{out_mp4.stem}_thumbnail_{_d_th_k}.jpg"
                        if _d_th_p.exists():
                            _d_cov_u, _ = public_link(_d_th_p)
                        _d_title = (vid_meta.get("yt_title") or first_line).strip()
                        _d_desc = (vid_meta.get("yt_description") or _d_title).strip()
                        _d_htags = vid_meta.get("hashtags") or ["#shorts", "#TheViralGyaan"]
                        _d_ig = (vid_meta.get("ig_caption") or f"{_d_desc}\n\n{' '.join(_d_htags)}").strip()
                        if _d_dl or _d_tg_fid:
                            _pub_u2 = os.environ.get("VG_WORKER_URL", "https://vg-bots.laxmandan2489.workers.dev").rstrip("/") + "/register-publish"
                            requests.post(
                                _pub_u2,
                                json={
                                    "_vg_register_publish": True,
                                    "auth": tg_token[:16],
                                    "chat_id": tg_chat,
                                    "video_url": _d_dl or "",
                                    "tg_file_id": _d_tg_fid,
                                    "cover_url": _d_cov_u or "",
                                    "cover_tg_file_id": _d_cov_f,
                                    "title": _d_title,
                                    "description": _d_desc + "\n\n" + " ".join(_d_htags),
                                    "ig_caption": _d_ig,
                                    "tags": ", ".join(str(t).lstrip("#") for t in _d_htags),
                                    "mode": video_mode,
                                    "category": vid_cat,
                                    "vscore": _pre_vscore,
                                    "qc_ok": _pre_qc_ok,
                                    "qc_problems": _pre_qc_probs[:5],
                                    "is_draft": True,
                                    "draft_reason": _why_rj,
                                    "ap_job": AP_JOB,
                                },
                                timeout=25,
                            )
                    except Exception as _dpe:
                        print("v8.5 draft publish card skip:", _dpe)
            else:
                print(f"🚫 v7.8 Pre-Telegram Gate REJECT ({_why_rj}) — discarding video without sending to user.")
                try:
                    out_mp4.unlink(missing_ok=True)
                    art.unlink(missing_ok=True)
                except Exception:
                    pass
                if AP_JOB:
                    tg_delete(tg_token, tg_chat, status_id)   # v7.11: Auto-Pilot ki 85 se kam video ka koi message nahi
                else:
                    tg_edit_text(
                        tg_token, tg_chat, status_id,
                        f"🚫 [{video_mode}] {first_line}\n{_why_rj} — वीडियो डिस्कार्ड कर दी (Telegram पर नहीं भेजी)।"
                    )
            try:
                _pub_url = os.environ.get("VG_WORKER_URL", "https://vg-bots.laxmandan2489.workers.dev").rstrip("/") + "/register-publish"
                if tg_token:
                    requests.post(
                        _pub_url,
                        json={
                            "_vg_register_publish": True,
                            "auth": tg_token[:16],
                            "chat_id": tg_chat,
                            "title": (vid_meta.get("yt_title") or first_line).strip(),
                            "mode": video_mode,
                            "category": vid_cat,
                            "vscore": _pre_vscore,
                            "qc_ok": _pre_qc_ok,
                            "qc_problems": _pre_qc_probs[:5],
                            "rejected_silent": True,
                            "ap_job": AP_JOB,
                        },
                        timeout=25,
                    )
            except Exception as _rje:
                print("v7.8 reject notify skip:", _rje)
            try:                                          # v7.11: queue me agla render turant
                _q_url = os.environ.get("VG_WORKER_URL", "https://vg-bots.laxmandan2489.workers.dev").rstrip("/") + "/queue-next"
                if tg_token:
                    requests.post(_q_url, json={"_vg_queue_next": True, "auth": tg_token[:16], "chat_id": tg_chat}, timeout=20)
            except Exception as _qe2:
                print("queue-next skip:", _qe2)
            register_run_log(tg_token, tg_chat, first_line, video_mode, f"rejected_lt_{_min_sc}", _fmt_elapsed(time.time() - t0))
            sys.exit(0)

        sent_vid = tg_send_video(tg_token, tg_chat, out_mp4, caption=cap)
        dl_link, dl_err = public_link(out_mp4)
        if dl_link:
            tg_send_text(tg_token, tg_chat, f"⬇️ Direct Download Link ({dl_err} chalega):\n{dl_link}\n{first_line}")
        else:
            print("public link fail:", dl_err)
            if size_mb > 19.0:
                time.sleep(3)
                dl_link, dl_err = public_link(out_mp4)
            if not dl_link and size_mb > 19.0:
                tg_send_text(tg_token, tg_chat, f"⚠️ Direct link fail ({dl_err}) — {size_mb:.1f}MB video Telegram 20MB limit se auto-publish nahi hogi. Phone se catbox.moe link /publish me daalein.")
            if not sent_vid and not dl_link:
                tg_send_text(tg_token, tg_chat, cap + "\n(Telegram upload fail — upar GitHub Actions se download kar lo)")

        tg_edit_text(
            tg_token, tg_chat, status_id,
            f"✅ [{video_mode}] {first_line}\nपूरा हो गया! ({size_mb:.1f} MB • {_fmt_elapsed(time.time() - t0)})"
            + (f"\n⬇️ {dl_link}" if dl_link else "")
        )

        # v5.2: VISUAL SCRIPT – tool ne har line kaise samjhi, har beat me kya dikhaya, kitne number (Gemini ko de sakte ho)
        if dir_script and Path(dir_script).exists():
            try:
                tg_send_document(tg_token, tg_chat, dir_script,
                                 "🎬 Visual Script – har line ka matlab, har beat me kya dikhana tha, kya laga, kitne number. "
                                 "Kuch badalna ho to yahi file Gemini ko de do.")
            except Exception as _e:
                print("visual script send skip:", _e)

        # v3.66: Visual Report (har line: kya samjha, kya chuna, kyun, kya reject) – Telegram par file
        if vrep_md:
            try:
                _s = vrep_sum or {}
                _cap = (f"🧾 Visual Report: {_s.get('category', '?')} | asli/achha match {_s.get('real_or_good_pct', '?')}% | "
                        f"AI photo {_s.get('ai_shots', 0)}" + (f" | ⚠️ {_s['fact_flags']} fact flag" if _s.get("fact_flags") else ""))
                _y = _s.get("youtube") or {}; _so = _s.get("social") or {}
                if _y or _so:
                    _cap += (f"\n🎞 YouTube clip {_y.get('clips', 0)}" + (f" (block {_y['blocked']})" if _y.get("blocked") else "")
                             + f" | X {_so.get('x', 0)} | Pinterest {_so.get('pinterest', 0)}")
                    if _y.get("blocked") and not _y.get("clips"):
                        _cap += "\n🍪 YouTube cookies purani ho gayi ya nahi lagi – nayi cookies.txt file Telegram bot ko bhejo"
                    elif _y.get("why") and not _y.get("clips"):
                        _cap += f"\n⚠️ {_y['why'][:120]}"
                tg_send_document(tg_token, tg_chat, vrep_md, _cap)
                _vrep_fid = str(globals().get("_LAST_TG_DOC_FILE_ID") or "")
            except Exception as _e:
                print("visual report send skip:", _e)

        # STEP 3: Upload _EDIT_KIT & thumbnails only if VG_ENABLE_DRIVE=1
        if _use_drive:
            upload_extras_background(out_mp4)
        # v3.93 POST-APPROVAL AUTO-PUBLISH PACK: Cover Photo + Designer IG Story + Viral Caption + Approval Buttons
        try:
            cover_url = None
            story_url = None
            cover_tg_fid = ""
            story_tg_fid = ""
            _yt_th_kind = "16x9" if video_mode == "LONG" else "short"
            _yt_th_p = out_mp4.parent / f"{out_mp4.stem}_thumbnail_{_yt_th_kind}.jpg"
            if _yt_th_p.exists():
                tg_send_photo(tg_token, tg_chat, _yt_th_p, f"🖼️ YouTube Thumbnail ({_yt_th_kind}) — Template Style")
                cover_tg_fid = str(globals().get("_LAST_TG_PHOTO_FILE_ID") or "")
                cover_url, _ = public_link(_yt_th_p)
            if reel_cover_p and Path(reel_cover_p).exists():
                tg_send_photo(tg_token, tg_chat, reel_cover_p, "🖼️ Reel Cover Photo (IG Grid Center-Safe)")
                if not cover_tg_fid:
                    cover_tg_fid = str(globals().get("_LAST_TG_PHOTO_FILE_ID") or "")
                    cover_url, _ = public_link(reel_cover_p)
            if ig_story_p and Path(ig_story_p).exists():
                tg_send_photo(tg_token, tg_chat, ig_story_p, "✨ Designer Instagram Story (Curiosity Hook)")
                story_tg_fid = str(globals().get("_LAST_TG_PHOTO_FILE_ID") or "")
                story_url, _ = public_link(ig_story_p)
            _title = (vid_meta.get("yt_title") or first_line).strip()
            _desc = (vid_meta.get("yt_description") or _title).strip()
            _htags = vid_meta.get("hashtags") or ["#shorts", "#TheViralGyaan"]
            _tags_csv = ", ".join(str(t).lstrip("#") for t in _htags)
            _ig_cap = (vid_meta.get("ig_caption") or f"{_desc}\n\n{' '.join(_htags)}").strip()
            if _ig_cap:
                tg_send_text(tg_token, tg_chat, f"📋 Viral IG/FB Caption (1-Tap Copy):\n\n{_ig_cap}")
            _tg_vid_fid = str(globals().get("_LAST_TG_VIDEO_FILE_ID") or "").strip()
            if (dl_link or _tg_vid_fid) and tg_token:
                # v6.32: Read real Visual Score (0-100) + Final QC cleanliness for 80+ Auto-Publish Gate
                _vscore = None
                _qc_ok = True
                _qc_probs = []
                try:
                    _vp_base = Path(str(vid_path)) if "vid_path" in locals() and vid_path else None
                    if _vp_base:
                        _vs_md = _vp_base.with_name(_vp_base.stem + "_visual_script.md")
                        if _vs_md.exists():
                            _m_sc = re.search(r"Visual Script\s*[–-]\s*(\d{1,3})/100", _vs_md.read_text(encoding="utf-8", errors="ignore"))
                            if _m_sc:
                                _vscore = int(_m_sc.group(1))
                        _qc_j = _vp_base.with_name(_vp_base.stem + "_QC.json")
                        if _qc_j.exists():
                            _qd = json.loads(_qc_j.read_text(encoding="utf-8", errors="ignore"))
                            _qc_probs = list(_qd.get("problems") or [])
                            _qc_ok = len(_qc_probs) == 0
                except Exception as _qce:
                    print(f"⚠️ v6.32 score/QC read skip: {str(_qce)[:80]}")
                _pub_url = os.environ.get("VG_WORKER_URL", "https://vg-bots.laxmandan2489.workers.dev").rstrip("/") + "/register-publish"
                requests.post(
                    _pub_url,
                    json={
                        "_vg_register_publish": True,
                        "auth": tg_token[:16],
                        "chat_id": tg_chat,
                        "video_url": dl_link or "",
                        "tg_file_id": _tg_vid_fid,
                        "cover_url": cover_url or "",
                        "story_url": story_url or "",
                        "cover_tg_file_id": cover_tg_fid,
                        "story_tg_file_id": story_tg_fid,
                        "title": _title,
                        "description": _desc + "\n\n" + " ".join(_htags),
                        "ig_caption": _ig_cap,
                        "tags": _tags_csv,
                        "mode": video_mode,
                        "category": vid_cat,
                        "vscore": _vscore if _vscore is not None else locals().get("_pre_vscore"),
                        "qc_ok": _qc_ok,
                        "qc_problems": _qc_probs[:5],
                        "ap_job": AP_JOB,
                        "script_sample": (script_text or "")[:1800],      # v8.2: 85+ wali script ka tareeka yaad
                    },
                    timeout=25,
                )
        except Exception as _pe:
            print("publish register skip:", _pe)

        # v3.86 AUTO-QUEUE: trigger next queued script (if any) via Cloudflare Worker
        try:
            _q_url = os.environ.get("VG_WORKER_URL", "https://vg-bots.laxmandan2489.workers.dev").rstrip("/") + "/queue-next"
            if tg_token:
                requests.post(_q_url, json={"_vg_queue_next": True, "auth": tg_token[:16], "chat_id": tg_chat}, timeout=20)
        except Exception as _qe:
            print("queue-next skip:", _qe)
        try:
            import shutil as _sh_cl
            for _rel in ("temp/shots", "temp/cache", "temp/work"):
                _d = ROOT / _rel
                if _d.exists(): _sh_cl.rmtree(_d, ignore_errors=True)
        except Exception:
            pass
        register_run_log(
            tg_token, tg_chat, first_line, video_mode, "success",
            _fmt_elapsed(time.time() - t0),
            vrep_fid=locals().get("_vrep_fid", ""),
        )
        tg_edit_text(
            tg_token, tg_chat, status_id,
            f"✅ [{video_mode}] {first_line}\nसब कुछ पूरा हो गया! ({size_mb:.1f} MB • {_fmt_elapsed(time.time() - t0)})"
            + (f"\n⬇️ {dl_link}" if dl_link else "") + ("\n📁 Drive पर भी सेव ✓" if drive_info else "")
        )
        sys.exit(0)
    else:
        log_file = ROOT / "log.txt"
        tail = "\n".join(log_file.read_text(encoding="utf-8", errors="ignore").splitlines()[-25:]) if log_file.exists() else "No log.txt"
        why = W.get("killed") or f"program band ho gaya (rc={rc})"
        try: (JOBS / "tg_notified").write_text("1")      # workflow ka 'fail' step dobara message na bheje
        except Exception: pass
        tg_edit_text(tg_token, tg_chat, status_id, f"❌ [{video_mode}] {first_line}\nवीडियो नहीं बन पाई – {why}")
        tg_send_text(tg_token, tg_chat, f"❌ Cloud video nahi ban payi – {why}\nAakhri stage: {W.get('stage')}\n"
                                         f"Last log:\n{tail}"[:3900])
        if log_file.exists():                          # v3.73: poori log file – seedha Claude/Gemini ko forward karo
            try:
                lp = JOBS / "log_for_fix.txt"
                lp.write_text(log_file.read_text(encoding="utf-8", errors="ignore")[-400000:], encoding="utf-8")
                tg_send_document(tg_token, tg_chat, lp, "📋 Poori log file – ye file Claude/Gemini ko bhej do, wo wajah pakad lenge.")
                _fail_log_fid = str(globals().get("_LAST_TG_DOC_FILE_ID") or "")
            except Exception as e:
                print("log send skip:", e)
        register_run_log(
            tg_token, tg_chat, first_line, video_mode, f"failed ({why})",
            _fmt_elapsed(time.time() - t0),
            log_fid=locals().get("_fail_log_fid", ""),
        )
        sys.exit(rc or 1)


if __name__ == "__main__":
    main()
