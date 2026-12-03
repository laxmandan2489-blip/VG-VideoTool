"""v6.6 VISUAL PLANNER RUNNER – Telegram /vplan page pe aapne jo chuna, wahi video me (bina badle).

Script me sirf ek line aati hai:   VPLAN_ID: <batch_id>:<index>
1) seekha/vplans/<batch_id>.json padhta hai (repo checkout me; na mile to GitHub API se)
2) us script ki lines se normal script.txt banata hai (har line ka index pakka – koi split/jod nahi)
3) har line ke chune hue visuals (1 / 2 / 3 – tap ke KRAM me), mood, AI explainer, thumbnail settings deta hai
4) make_video job2 me: chuni line -> materialize(i) -> download / Telegram AI photo / premium explainer render
   Director / plan_guard / AI override in shots ko KABHI nahi badalte (item['vplan'] = True).

Band: style.txt  vplan_mode = nahi
"""
import base64
import json
import os
import re
import subprocess
from pathlib import Path

from common import TOOL, log

VP = {"on": False, "batch": "", "idx": 0, "script": {}, "locks": {}, "moods": {}, "thumb": {}, "fmt": "short",
      "hints": {}}
UA = {"User-Agent": "VG-VideoTool/6.6 (vplan)"}


def detect(raw_text):
    m = re.search(r"(?im)^\s*VPLAN_ID\s*:\s*([A-Za-z0-9_\-]+)\s*:\s*(\d+)", raw_text or "")
    return (m.group(1), int(m.group(2))) if m else None


def _load_batch(batch):
    p = TOOL / "seekha" / "vplans" / f"{batch}.json"
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:
            log(f"   ⚠️ vplan file kharab: {e}")
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    repo = os.environ.get("GITHUB_REPOSITORY") or ""
    if tok and repo:
        try:
            import requests
            r = requests.get(f"https://api.github.com/repos/{repo}/contents/seekha/vplans/{batch}.json",
                             headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json", **UA},
                             timeout=30)
            if r.ok:
                return json.loads(base64.b64decode(r.json().get("content") or "").decode("utf-8"))
            log(f"   ⚠️ vplan GitHub se nahi mila: HTTP {r.status_code}")
        except Exception as e:
            log(f"   ⚠️ vplan GitHub fetch fail: {e}")
    return None


def _clean_line(t):
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    t = t.replace("||", " ").strip()
    if t and not re.search(r"[।.!?]$", t):
        t += "।"                                  # read_script lines ko jodta nahi (index pakka rahe)
    return t


def prepare(script_path, style):
    """VPLAN_ID wali script -> asli script file. Return new Path ya None."""
    try:
        raw = Path(script_path).read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return None
    hit = detect(raw)
    if not hit:
        return None
    if str(style.get("vplan_mode", "haan")).strip().lower() in ("nahi", "no", "off", "0", "band"):
        log("   ⚠️ VPLAN_ID mila par style.txt me vplan_mode = nahi – normal script ki tarah chalegi")
        return None
    batch, idx = hit
    data = _load_batch(batch)
    scripts = (data or {}).get("scripts") or []
    if not scripts or idx >= len(scripts):
        raise RuntimeError(f"Visual Planner batch '{batch}' me script #{idx + 1} nahi mili (Save & Next dabaya tha?)")
    sc = scripts[idx]
    lines = [ln for ln in (sc.get("lines") or []) if str(ln.get("text") or "").strip()]
    if not lines:
        raise RuntimeError("Visual Planner script khaali hai")
    fmt = "long" if str(sc.get("fmt") or "").lower().startswith("l") else "short"
    VP.update(on=True, batch=batch, idx=idx, script=sc, fmt=fmt, locks={}, moods={}, hints={},
              thumb=dict(sc.get("thumb") or {}))
    out = []
    if fmt == "long":
        out.append("LONG")
    if sc.get("mode"):
        out.append(f"MODE: {sc['mode']}")
    if sc.get("title"):
        out.append(f"TITLE: {sc['title']}")
    for i, ln in enumerate(lines):
        picks = [p for p in (ln.get("picks") or []) if isinstance(p, dict) and p.get("type")][:3]
        if picks:
            VP["locks"][i] = picks
        mood = str(ln.get("mood") or "").strip().lower()
        if mood:
            VP["moods"][i] = mood
        beats = [str(b).strip() for b in (ln.get("beats") or []) if str(b).strip()]
        wds = [str(w.get("en") or "").strip() for w in (ln.get("words") or []) if isinstance(w, dict)
               and str(w.get("en") or "").strip() and w.get("en") != "number counter"]
        if wds:                                   # v6.8: shabd-wise saadi khoj pehle (auto visual bhi line ke shabdon se)
            beats = [" ".join(wds[:2])] + wds + beats
        hint = re.sub(r"[|/]+", " ", beats[0])[:80] if beats and not picks else ""
        if hint:
            VP["hints"][i] = beats
        out.append(_clean_line(ln.get("text")) + (f" || {hint}" if hint else ""))
    np_ = Path(script_path).with_name("script_vplan.txt")
    np_.write_text("\n".join(out) + "\n", encoding="utf-8")
    style["format"] = "lambi" if fmt == "long" else "short"
    if VP["moods"]:
        style["_mood_lock"] = dict(VP["moods"])
    log(f"   🗂 Visual Planner: batch {batch} #{idx + 1} – {len(lines)} lines, {len(VP['locks'])} lines pe aapke chune "
        f"visual (lock), {len(VP['moods'])} mood lock, thumbnail: {'haan' if VP['thumb'] else 'auto'}")
    return np_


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
    return _download(f"https://api.telegram.org/file/bot{tok}/{fp}", dest)


def _cut_stream(page, ss, secs, dst):
    """X / Pinterest / koi bhi yt-dlp wala page -> aapke chune second se `secs` ka tukda."""
    try:
        import social_visuals as sv
        url = sv._ytdlp_direct_video(page, timeout=30)
        if not url:
            return None
        r = subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-rw_timeout", "15000000", "-ss", f"{max(0.0, ss):.2f}",
                            "-i", url, "-t", f"{secs:.2f}", "-an", "-vf", "scale='min(1920,iw)':-2", "-c:v", "libx264",
                            "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(dst)],
                           capture_output=True, timeout=90, stdin=subprocess.DEVNULL)
        return dst if r.returncode == 0 and Path(dst).exists() and Path(dst).stat().st_size > 20000 else None
    except Exception:
        return None


def fetch_pick(pk, work, tag, secs=4.0):
    """Ek pick -> local file path (ya None). secs = is shot ko kitna chahiye (video tukda)."""
    d = Path(work) / "vplan"
    d.mkdir(parents=True, exist_ok=True)
    typ = pk.get("type")
    src = str(pk.get("src") or "").lower()
    ss = float(pk.get("ss") or 0.0)
    secs = max(2.5, float(secs or 4.0) + 0.6)
    try:
        if typ == "ai_prompt":                    # Worker pe AI nahi tha -> yahin GitHub pe usi prompt se
            import cloud_visuals
            return cloud_visuals.generate_scene_image(pk.get("prompt") or "", d, topic="", W=int(pk.get("_W") or 1080),
                                                      H=int(pk.get("_H") or 1920), keys=pk.get("_keys") or {},
                                                      variation=7, raw=True, force=True)
        if typ == "ai" or pk.get("tg_file_id"):
            return _tg_file(pk.get("tg_file_id"), d / f"{tag}.jpg")
        if pk.get("yt"):                          # YouTube: CC = clip, baaki = screenshot (copyright-safe)
            import yt_clips
            if typ == "video" and "screenshot" not in src:
                return yt_clips._cut(pk["yt"], ss, secs, d / f"{tag}_yt")
            return yt_clips._extract_screenshot(pk["yt"], max(1.0, ss or 5.0), d / f"{tag}_ytss")
        if src in ("x", "pinterest") and typ == "video" and pk.get("url"):
            r = _cut_stream(pk["url"], ss, secs, d / f"{tag}_soc.mp4")
            if r:
                return r
            import social_visuals as sv
            g = sv.grab(pk["url"], secs)
            return (g or {}).get("path")
        if pk.get("url") and not str(pk.get("url")).startswith("https://www.youtube.com"):
            try:                                  # tool ka apna downloader (Pixabay/Wikimedia/NASA/Archive)
                import sources
                q = sources.download({"kind": "video" if typ == "video" else "image", "url": pk["url"]})
                if q:
                    return q
            except Exception:
                pass
        url = pk.get("url") or ""
        if not url:
            return None
        ext = ".mp4" if typ == "video" else (Path(url.split("?")[0]).suffix.lower() or ".jpg")
        if ext not in (".mp4", ".webm", ".mov", ".jpg", ".jpeg", ".png", ".webp"):
            ext = ".mp4" if typ == "video" else ".jpg"
        return _download(url, d / f"{tag}{ext}")
    except Exception as e:
        log(f"   ⚠️ vplan visual download fail ({str(pk.get('url') or pk.get('tg_file_id'))[:60]}): {str(e)[:80]}")
        return None


def materialize(i, line_text, span, W, H, style, keys, work, fps=30):
    """Line i ke chune visuals -> items (tap ke kram me). Explainer bhi yahin banta hai."""
    picks = VP["locks"].get(i) or []
    if not picks:
        return []
    st, en = float(span[0]), float(span[1])
    slot = max(1.0, (en - st) / max(1, len(picks)) + 0.3)
    items = []
    for k, pk in enumerate(picks):
        typ = pk.get("type")
        tag = f"l{i:02d}_{k}"
        if typ == "explainer":
            try:
                from cine import ai_explainer as AE
                bgp = fetch_pick(pk["bg"], work, tag + "_bg") if isinstance(pk.get("bg"), dict) else None
                spec = {"headline": pk.get("headline") or "", "steps": [s for s in (pk.get("steps") or []) if s][:3],
                        "subject": pk.get("subject") or ""}
                if not spec["steps"]:
                    spec = AE.explain_spec(pk.get("subject") or line_text, line_text, keys)
                out = Path(work) / "shots" / f"vplan_exp_{tag}.mp4"
                out.parent.mkdir(parents=True, exist_ok=True)
                if AE.render_template_explainer(spec.get("subject") or line_text, line_text, slot, out, W, H, style,
                                                keys, fps=fps, spec=spec, bg_path=bgp):
                    items.append({"kind": "video", "path": out, "credit": "", "src": "vplan explainer", "ss": 0.0,
                                  "dir": True, "vplan": True, "vscore": 10.0, "vwhy": "aapka chuna explainer", "beat": k})
                    continue
                log(f"   ⚠️ line {i + 1}: chuna explainer render nahi hua – uski photo lagayi")
                if bgp:
                    items.append({"kind": "image", "path": Path(bgp), "credit": "", "src": "vplan photo",
                                  "fullbleed": True, "dir": True, "vplan": True, "vscore": 10.0, "beat": k})
            except Exception as e:
                log(f"   ⚠️ line {i + 1}: explainer fail: {str(e)[:80]}")
            continue
        if typ == "map":
            try:
                out = Path(work) / "shots" / f"vplan_map_{tag}.mp4"
                out.parent.mkdir(parents=True, exist_ok=True)
                place = str(pk.get("place") or "").strip()
                ok = None
                if pk.get("style") == "route" and pk.get("to"):
                    from cine import route_map
                    ok = route_map.render_route(f"{place} -> {pk['to']}", slot, out, W, H, style, {})
                if not ok and place:
                    import fx
                    ok = fx.map_clip(place, place.split(",")[0], slot, out, W, H, style, work, fps=fps)
                if ok and out.exists():
                    items.append({"kind": "video", "path": out, "credit": "Map data: OpenStreetMap / satellite",
                                  "src": "vplan map", "ss": 0.0, "dir": True, "vplan": True, "vscore": 10.0,
                                  "vwhy": f"aapka chuna map: {place}", "beat": k})
                else:
                    log(f"   ⚠️ line {i + 1}: map '{place}' nahi bana")
            except Exception as e:
                log(f"   ⚠️ line {i + 1}: map fail: {str(e)[:80]}")
            continue
        pk = dict(pk, _W=W, _H=H, _keys=keys)
        p = fetch_pick(pk, work, tag, secs=slot)
        if not p:
            log(f"   ⚠️ line {i + 1}: shot {k + 1} ({pk.get('src') or typ}) download nahi hua – chhoda")
            continue
        kind = "video" if Path(str(p)).suffix.lower() in (".mp4", ".webm", ".mov") else "image"
        items.append({"kind": kind, "path": Path(str(p)), "url": pk.get("url") or "",
                      "credit": str(pk.get("credit") or "")[:200], "src": f"vplan ({pk.get('src') or typ})",
                      "ss": 0.0, "fullbleed": kind == "image",   # tukda pehle hi aapke second se kata hai
                      "dir": True, "vplan": True,
                      "vscore": 10.0, "vwhy": "aapka chuna visual", "beat": k})
    if items:
        log(f"   🗂 line {i + 1}: aapke chune {len(items)} visual (kram: " +
            " → ".join(str(x['src']) for x in items) + ")")
    return items


def thumb_override():
    t = VP.get("thumb") or {}
    return t if VP["on"] and (t.get("text") or t.get("bg") or t.get("subject")) else None
