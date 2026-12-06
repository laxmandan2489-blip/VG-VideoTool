"""v8.3 V-EDITOR RUNNER — bani hui video ko phone se edit karke dobara banana (V-Plan ki jagah).

Kaise chalta hai:
  1) Har video banne ke baad cloud_run.py uska PROJECT (har line: text, time, kaunsi photo/clip, effect, caption
     ka font/rang, look) Telegram + seekha/projects/<id>.json me rakh deta hai -> Telegram par "✏️ Edit" button.
  2) Phone par V-Editor page: kisi line ki photo/clip badlo (phone se / khoj / AI), effect badlo, caption rang/font
     badlo -> "Render" -> Worker GitHub par ye script bhejta hai:
         VOICE_FILE_ID: <wahi awaaz>
         VEDIT_ID: <project id>
  3) Yahan: project padho -> wahi lines (index pakka) -> har line ke visual LOCK (bina khoj ke wahi file) ->
     awaaz wahi (timing wahi) -> look/caption wahi (ya jo aapne badla).

Band: style.txt  veditor = nahi   (tab VEDIT_ID wali script normal script ki tarah chalegi)
"""
import base64
import json
import os
import re
from pathlib import Path

from common import TOOL, log

VP = {"on": False, "pid": "", "proj": {}, "locks": {}, "moves": {}, "fmt": "short", "sfx": None, "audio": []}
SHOT_KEYS = ("label", "year", "tag_color", "tag_font", "tag_style", "zoom_from", "zoom_to", "ease", "pan_x", "pan_y",
             "speed", "no_zoom", "fx", "text_x", "text_y", "fit_mode")
UA = {"User-Agent": "VG-VideoTool/8.3 (veditor)"}
MOVES = ("focus_push", "spotlight", "mark", "cutout_pop", "print", "collage", "compare", "year", "counter",
         "text_behind", "freeze_frame", "speed_ramp", "plain")


def detect(raw_text):
    m = re.search(r"(?im)^\s*VEDIT_ID\s*:\s*([A-Za-z0-9_\-]{6,40})\s*$", raw_text or "")
    return m.group(1) if m else None


def _gh_json(rel):
    p = TOOL / rel
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:
            log(f"   ⚠️ {rel} kharab: {e}")
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    repo = os.environ.get("GITHUB_REPOSITORY") or ""
    if tok and repo:
        try:
            import requests
            r = requests.get(f"https://api.github.com/repos/{repo}/contents/{rel}",
                             headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json", **UA},
                             timeout=30)
            if r.ok:
                return json.loads(base64.b64decode(r.json().get("content") or "").decode("utf-8"))
            log(f"   ⚠️ {rel} GitHub se nahi mila: HTTP {r.status_code}")
        except Exception as e:
            log(f"   ⚠️ {rel} GitHub fetch fail: {e}")
    return None


def load_prefs():
    """seekha/user_prefs.json — V-Editor me 'aage bhi yahi' dabaya to (caption font/rang, look) har video me."""
    d = _gh_json("seekha/user_prefs.json") or {}
    return d if isinstance(d, dict) else {}


def apply_prefs(style):
    """Har video (normal bhi) — aapki pakki pasand style me. Kabhi exception bahar nahi."""
    try:
        if str(style.get("veditor_prefs", "haan")).strip().lower() in ("nahi", "no", "off", "0"):
            return {}
        pr = load_prefs()
        cap = pr.get("caption") or {}
        if cap.get("color"):
            style["caption_rang"] = str(cap["color"])
            style["_cap_lock_color"] = "1"
        if cap.get("font"):
            style["_eb_capfont"] = str(cap["font"])
            style["_cap_lock_font"] = "1"
        if cap.get("anim"):
            style["caption_anim"] = str(cap["anim"])
        lk = pr.get("look") or {}
        if isinstance(lk, dict) and lk:
            style["_eb_look_pref"] = json.dumps(lk)
        if cap or lk:
            log(f"   💾 aapki pakki pasand laagu: caption {cap.get('font') or 'auto'} / {cap.get('color') or 'auto'}"
                + (f", look {', '.join(f'{k}={v}' for k, v in lk.items())}" if lk else ""))
        return pr
    except Exception as e:
        log(f"   (user prefs skip: {str(e)[:80]})", show=False)
        return {}


def _clean_line(t):
    t = re.sub(r"\s+", " ", str(t or "")).strip().replace("||", " ").strip()
    if t and not re.search(r"[।.!?]$", t):
        t += "।"
    return t


def prepare(script_path, style):
    """VEDIT_ID wali script -> asli script file. Return new Path ya None."""
    try:
        raw = Path(script_path).read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return None
    pid = detect(raw)
    if not pid:
        return None
    if str(style.get("veditor", "haan")).strip().lower() in ("nahi", "no", "off", "0", "band"):
        log("   ⚠️ VEDIT_ID mila par style.txt me veditor = nahi – normal script ki tarah chalegi")
        return None
    proj = _gh_json(f"seekha/projects/{pid}.json")
    lines = [ln for ln in ((proj or {}).get("lines") or []) if str(ln.get("text") or "").strip()]
    if not lines:
        raise RuntimeError(f"V-Editor project '{pid}' nahi mila / khaali hai")
    fmt = "long" if str(proj.get("mode") or "").upper().startswith("L") else "short"
    VP.update(on=True, pid=pid, proj=proj, fmt=fmt, locks={}, moves={}, sfx=None, audio=[])
    out = ["LONG"] if fmt == "long" else []
    if proj.get("category"):
        out.append(f"MODE: {proj['category']}")
    for i, ln in enumerate(lines):
        its = [x for x in (ln.get("items") or []) if isinstance(x, dict) and (x.get("tg_file_id") or x.get("url")
                                                                              or x.get("type") in ("ai_prompt", "map_3d", "map_fly", "card_news", "card_stat", "card_tweet", "card_year"))][:3]
        if its:
            VP["locks"][i] = its
        mv = str(ln.get("move") or "").strip()
        if mv in MOVES:
            VP["moves"][i] = mv
        out.append(_clean_line(ln.get("text")))
    np_ = Path(script_path).with_name("script_veditor.txt")
    np_.write_text("\n".join(out) + "\n", encoding="utf-8")
    style["format"] = "lambi" if fmt == "long" else "short"
    style["_veditor"] = "1"
    cap = proj.get("caption") or {}
    if cap.get("color"):
        style["caption_rang"] = str(cap["color"]); style["_cap_lock_color"] = "1"
    if cap.get("font"):
        style["_eb_capfont"] = str(cap["font"]); style["_cap_lock_font"] = "1"
    if cap.get("anim"):
        style["caption_anim"] = str(cap["anim"])
    if isinstance(proj.get("look"), dict) and proj["look"]:
        style["_eb_look_lock"] = json.dumps(proj["look"])
    if VP["moves"]:
        style["_eb_moves"] = json.dumps({str(k): v for k, v in VP["moves"].items()})
    # v8.3.2: InShot jaisa – har frame ka text/label, keyframe (zoom/pan/ease), speed
    so = {}
    for i, ln in enumerate(lines):
        ov = ln.get("shot") or {}
        if isinstance(ov, dict):
            d = {k: ov[k] for k in SHOT_KEYS if k in ov and ov[k] is not None}
            if d:
                so[str(i)] = d
    if so:
        style["_eb_shot_over"] = json.dumps(so)
    # awaaz-patti: SFX list (None = auto), aapki audio, BGM volume
    if isinstance(proj.get("sfx_edit"), list):
        VP["sfx"] = [x for x in proj["sfx_edit"] if isinstance(x, dict) and x.get("cat") and x.get("t") is not None][:120]
    VP["audio"] = [x for x in (proj.get("audio_add") or []) if isinstance(x, dict) and x.get("tg_file_id")][:8]
    if proj.get("music_volume") not in (None, ""):
        try:
            style["music_awaaz"] = str(max(0, min(60, int(float(proj["music_volume"])))))
        except Exception:
            pass
    if so or VP["sfx"] is not None or VP["audio"]:
        log(f"   ✏️ V-Editor: {len(so)} frame me text/keyframe/speed badlav, "
            f"SFX {'aapki list (' + str(len(VP['sfx'])) + ')' if VP['sfx'] is not None else 'auto'}, {len(VP['audio'])} aapki audio")
    log(f"   ✏️ V-Editor: project {pid} – {len(lines)} lines, {len(VP['locks'])} lines pe pakke visual, "
        f"{len(VP['moves'])} effect aapke, caption {cap.get('font') or 'auto'} / {cap.get('color') or 'auto'}")
    return np_


def on():
    return bool(VP["on"])


def locked(i):
    return bool(VP["on"] and VP["locks"].get(i))


def _download(url, dest):
    import requests
    r = requests.get(url, headers=UA, timeout=90, stream=True)
    r.raise_for_status()
    with open(dest, "wb") as f:
        for ch in r.iter_content(1 << 16):
            f.write(ch)
    return dest if Path(dest).stat().st_size > 2000 else None


def _tg_file(file_id, dest):
    tok = (os.environ.get("TG_TOKEN") or "").strip()
    if not tok or not file_id:
        return None
    import requests
    info = requests.get(f"https://api.telegram.org/bot{tok}/getFile", params={"file_id": file_id}, timeout=30).json()
    fp = (info.get("result") or {}).get("file_path") or ""
    if not fp:
        return None
    ext = Path(fp).suffix.lower()
    if ext and Path(dest).suffix.lower() != ext:
        dest = Path(dest).with_suffix(ext)
    return _download(f"https://api.telegram.org/file/bot{tok}/{fp}", dest)


def fetch_item(pk, work, tag, W=1080, H=1920, keys=None):
    d = Path(work) / "veditor"
    d.mkdir(parents=True, exist_ok=True)
    typ = pk.get("type")
    try:
        if typ == "ai_prompt":
            import cloud_visuals
            return cloud_visuals.generate_scene_image(pk.get("prompt") or "", d, topic="", W=W, H=H, keys=keys or {},
                                                      variation=7, raw=True, force=True)
        if typ == "map_3d":
            from cine import mapanim
            out_m = d / f"{tag}_map3d.mp4"
            place_nm = str(pk.get("place") or pk.get("prompt") or "India").strip()
            dur_m = max(2.2, float(pk.get("dur") or 3.2))
            mapanim.render_name(place_nm, dur_m, str(out_m), W, H, {"map_3d_only": "haan"}, fps=30)
            return out_m if out_m.exists() and out_m.stat().st_size > 2000 else None
        if typ == "map_fly":
            from cine import map_fly
            out_f = d / f"{tag}_mapfly.mp4"
            raw_p = str(pk.get("place") or pk.get("prompt") or "India -> China")
            parts = [x.strip() for x in re.split(r"->|→|,", raw_p) if x.strip()][:12]
            india_m = bool(pk.get("india_mode"))
            stops = [{"name": nm, "label": nm.upper()} for nm in parts]
            dur_f = max(2.5, float(pk.get("dur") or 4.0))
            return map_fly.render_fly_to(stops, dur_f, str(out_f), W, H, {}, fps=30, india_mode=india_m)
        if typ in ("card_news", "card_stat", "card_tweet", "card_year"):
            from cine import doc_cards
            out_c = d / f"{tag}_{typ}.mp4"
            pal = {"accent": [212, 168, 83], "accent2": [210, 65, 55], "bg": [16, 18, 26], "text": [255, 255, 255]}
            dur_c = max(2.2, float(pk.get("dur") or 3.2))
            if typ == "card_news":
                doc_cards.render_news_highlight(str(pk.get("source") or "NEWS REPORT"), str(pk.get("headline") or pk.get("prompt") or ""),
                                                str(pk.get("highlight") or ""), dur_c, str(out_c), W, H, {}, pal, fps=30)
            elif typ == "card_stat":
                doc_cards.render_stat_pro(str(pk.get("value") or "100%"), str(pk.get("label") or pk.get("prompt") or ""),
                                          dur_c, str(out_c), W, H, {}, pal, stamp=str(pk.get("stamp") or ""), fps=30)
            elif typ == "card_tweet":
                doc_cards.render_tweet_card(str(pk.get("author") or "Official"), str(pk.get("handle") or "@verified"),
                                            str(pk.get("body") or pk.get("prompt") or ""), str(pk.get("highlight") or ""),
                                            dur_c, str(out_c), W, H, {}, pal, fps=30)
            else:
                doc_cards.render_year_reveal(str(pk.get("year") or "1947"), str(pk.get("subtitle") or pk.get("prompt") or ""),
                                             dur_c, str(out_c), W, H, {}, pal, fps=30)
            return out_c if out_c.exists() and out_c.stat().st_size > 2000 else None
        if pk.get("tg_file_id"):
            p = _tg_file(pk["tg_file_id"], d / f"{tag}{'.mp4' if typ == 'video' else '.jpg'}")
            if p:
                return p
        url = str(pk.get("url") or "")
        if not url.startswith("http"):
            return None
        try:
            import sources
            q = sources.download({"kind": "video" if typ == "video" else "image", "url": url})
            if q:
                return q
        except Exception:
            pass
        ext = ".mp4" if typ == "video" else (Path(url.split("?")[0]).suffix.lower() or ".jpg")
        if ext not in (".mp4", ".webm", ".mov", ".jpg", ".jpeg", ".png", ".webp"):
            ext = ".mp4" if typ == "video" else ".jpg"
        return _download(url, d / f"{tag}{ext}")
    except Exception as e:
        log(f"   ⚠️ V-Editor visual download fail ({str(pk.get('url') or pk.get('tg_file_id'))[:50]}): {str(e)[:80]}")
        return None


def materialize(i, line_text, span, W, H, style, keys, work, fps=30):
    """Line i ke pakke visuals -> items (kram me)."""
    picks = VP["locks"].get(i) or []
    items = []
    for k, pk in enumerate(picks):
        p = fetch_item(pk, work, f"l{i:02d}_{k}", W, H, keys)
        if not p:
            log(f"   ⚠️ line {i + 1}: shot {k + 1} ({pk.get('src') or pk.get('type')}) nahi mila – chhoda")
            continue
        kind = "video" if Path(str(p)).suffix.lower() in (".mp4", ".webm", ".mov") else "image"
        items.append({"kind": kind, "path": Path(str(p)), "url": pk.get("url") or "",
                      "credit": str(pk.get("credit") or "")[:200], "src": f"aapka chuna ({pk.get('src') or kind})",
                      "ss": float(pk.get("ss") or 0.0), "fullbleed": kind == "image", "dir": True, "user_pick": True,
                      "vscore": 10.0, "vwhy": "V-Editor me pakka", "beat": k})
    if items:
        log(f"   ✏️ line {i + 1}: {len(items)} pakke visual (" + " → ".join(str(x['src']) for x in items) + ")")
    return items


def audio_track(work):
    """make_video mix se pehle: (sfx_list ya None, [{t, path, gain, dur}])."""
    if not VP["on"]:
        return None, []
    out = []
    d = Path(work) / "veditor"
    d.mkdir(parents=True, exist_ok=True)
    for k, a in enumerate(VP.get("audio") or []):
        try:
            p = _tg_file(a["tg_file_id"], d / f"audio_{k}.mp3")
            if p:
                out.append({"t": float(a.get("t") or 0), "path": str(p), "gain": float(a.get("gain") or 1.0),
                            "dur": float(a.get("dur") or 0)})
        except Exception as e:
            log(f"   ⚠️ aapki audio {k + 1} nahi mili: {str(e)[:60]}")
    return VP.get("sfx"), out


def voice_override(work):
    """v8.5: V-Editor InShot Main Audio/Voice Replace -> returns WAV Path or None."""
    if not VP["on"]:
        return None
    fid = str((VP.get("proj") or {}).get("voice_replace_fid") or "").strip()
    if not fid:
        return None
    d = Path(work) / "veditor"
    d.mkdir(parents=True, exist_ok=True)
    raw = _tg_file(fid, d / "voice_replace.mp3")
    if not raw or not Path(raw).exists():
        log("   ⚠️ V-Editor nayi voice download nahi hui", show=True)
        return None
    wav_out = Path(work) / "voice_replaced.wav"
    try:
        import subprocess
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-ac", "1", "-ar", "24000", str(wav_out)],
                           capture_output=True, text=True, timeout=120)
        if r.returncode == 0 and wav_out.exists() and wav_out.stat().st_size > 2000:
            return wav_out
    except Exception as e:
        log(f"   ⚠️ V-Editor voice wav convert fail: {str(e)[:80]}", show=True)
    return None
