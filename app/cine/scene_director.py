"""v6.20 AI SCENE CHOREOGRAPHER — Video-First Multi-Subject Beat Engine.

Reads EVERY script line in full, extracts its 1-3 concrete spoken subjects in exact order
(e.g. Line 1: Murud-Janjira Fort -> Arabian Sea salt water; Line 4: Shivaji Maharaj -> British forces),
fetches REAL HD VIDEO CLIPS FIRST (Pixabay Video -> Pexels Video) for EACH spoken beat,
falling back to real photos (Wikimedia/Pixabay/Pexels) or Remotion 3D motion graphics only
when a live video clip isn't available or when data/evidence/map visuals fit best.
Switch: style.txt -> ai_scene_engine = haan (default "haan", "= nahi" to disable).
"""
import base64
import io
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

from common import log, yes, num
from cine import remotion_bridge

VALID_MODES = {
    "visual_beats",
    "evidence_board",
    "map_tactical",
    "flowchart_3d",
    "data_visual",
    "cutout_story",
    "custom_diagram",
}
VALID_STAGES = {"dark_cinema", "cutting_mat", "wood_desk", "blueprint", "vintage_paper"}
_FAKE_VID_TOKENS = ("kinetic", "explainer", "fallback", "card", "text", "slide", "blender", "stat")
_UA = "VGVideoTool/6.20 (https://github.com/laxmandan2489-blip/VG-VideoTool)"


def _is_real_video(it):
    """v6.18: True ONLY for genuine real-world footage (never text-only kinetic/explainer cards)."""
    if not isinstance(it, dict):
        return False
    if (it.get("kind") or it.get("type")) != "video" or not it.get("path"):
        return False
    src = str(it.get("src") or "").lower()
    name = Path(str(it.get("path"))).name.lower()
    if any(tok in src for tok in _FAKE_VID_TOKENS):
        return False
    if name.startswith(("explain_", "kinetic_", "card_", "stat_")):
        return False
    return True


def _img_to_data_uri(path, max_side=860, quality=84):
    """Resize local image to compact base64 JPEG data URI for Remotion props."""
    if not path:
        return ""
    p = Path(str(path))
    if not p.exists() or not p.is_file():
        return ""
    try:
        with Image.open(p) as im:
            im = im.convert("RGB")
            im.thumbnail((max_side, max_side), Image.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=quality, optimize=True)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            return f"data:image/jpeg;base64,{b64}"
    except Exception:
        return ""


def _http_get_json(url, headers=None, timeout=14):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": _UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", errors="replace"))


def _download_video(url, dst_path, timeout=35):
    req = urllib.request.Request(url, headers={"User-Agent": _UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
    if len(data) < 40000:
        return ""
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    dst_path.write_bytes(data)
    return str(dst_path)


def _download_image(url, dst_path, timeout=16):
    req = urllib.request.Request(url, headers={"User-Agent": _UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
    if len(data) < 6000:
        return ""
    with Image.open(io.BytesIO(data)) as im:
        if im.width < 320 or im.height < 240:
            return ""
        im = im.convert("RGB")
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        im.save(dst_path, format="JPEG", quality=88)
    return str(dst_path)


def _fetch_subject_video(query, work, keys, tag="beat", used_urls=None, is_vertical=True):
    """v6.20: Video-first fetcher for an exact spoken subject (Pixabay Videos -> Pexels Videos)."""
    q = re.sub(r"\s+", " ", str(query or "").strip())
    if not q or len(q) < 3:
        return ""
    used = used_urls if used_urls is not None else set()
    dst = Path(work) / "ai_scenes" / "assets" / f"{tag}.mp4"
    if dst.exists() and dst.stat().st_size > 40000:
        return str(dst)

    # 1. Pixabay Videos API
    pkey = (keys or {}).get("PIXABAY")
    if pkey:
        try:
            purl = (
                "https://pixabay.com/api/videos/?key="
                f"{urllib.parse.quote(str(pkey))}&q={urllib.parse.quote(q)}"
                "&safesearch=true&per_page=8"
            )
            data = _http_get_json(purl)
            for hit in (data or {}).get("hits") or []:
                vids = hit.get("videos") or {}
                cand = vids.get("medium") or vids.get("large") or vids.get("small") or {}
                v_url = cand.get("url") or ""
                if not v_url or v_url in used:
                    continue
                p = _download_video(v_url, dst)
                if p:
                    used.add(v_url)
                    return p
        except Exception:
            pass

    # 2. Pexels Videos API
    pxkey = (keys or {}).get("PEXELS")
    if pxkey:
        try:
            orient = "portrait" if is_vertical else "landscape"
            xurl = f"https://api.pexels.com/videos/search?query={urllib.parse.quote(q)}&orientation={orient}&per_page=6"
            data = _http_get_json(xurl, headers={"Authorization": str(pxkey), "User-Agent": _UA})
            for vid in (data or {}).get("videos") or []:
                files = sorted(
                    [f for f in (vid.get("video_files") or []) if f.get("link") and (f.get("width") or 0) >= 640],
                    key=lambda f: abs((f.get("width") or 720) - 720),
                )
                for vf in files:
                    v_url = vf.get("link") or ""
                    if not v_url or v_url in used:
                        continue
                    p = _download_video(v_url, dst)
                    if p:
                        used.add(v_url)
                        return p
        except Exception:
            pass

    return ""


def _fetch_subject_photo(query, work, keys, tag="beat", used_urls=None, return_path=False):
    """v6.19: Fetch a real photo for an exact spoken subject (Wikimedia -> Pixabay -> Pexels)."""
    q = re.sub(r"\s+", " ", str(query or "").strip())
    if not q or len(q) < 3:
        return ""
    used = used_urls if used_urls is not None else set()
    dst = Path(work) / "ai_scenes" / "assets" / f"{tag}.jpg"
    if dst.exists() and dst.stat().st_size > 8000:
        return str(dst) if return_path else _img_to_data_uri(dst)

    # 1. Wikimedia Commons (best for real historical people, Indian forts, places, events)
    try:
        wurl = (
            "https://commons.wikimedia.org/w/api.php?action=query&format=json"
            "&generator=search&gsrnamespace=6&gsrlimit=6"
            f"&gsrsearch={urllib.parse.quote(q)}"
            "&prop=imageinfo&iiprop=url|mime|size&iiurlwidth=1200"
        )
        data = _http_get_json(wurl)
        pages = list(((data or {}).get("query") or {}).get("pages", {}).values())
        for pg in pages:
            infos = pg.get("imageinfo") or []
            if not infos:
                continue
            ii = infos[0]
            mime = str(ii.get("mime") or "").lower()
            if mime not in ("image/jpeg", "image/png", "image/webp"):
                continue
            img_u = ii.get("thumburl") or ii.get("url") or ""
            if not img_u or img_u in used:
                continue
            p = _download_image(img_u, dst)
            if p:
                used.add(img_u)
                return str(p) if return_path else _img_to_data_uri(p)
    except Exception:
        pass

    # 2. Pixabay Photos
    pkey = (keys or {}).get("PIXABAY")
    if pkey:
        try:
            purl = (
                "https://pixabay.com/api/?key="
                f"{urllib.parse.quote(str(pkey))}&q={urllib.parse.quote(q)}"
                "&image_type=photo&safesearch=true&per_page=6"
            )
            data = _http_get_json(purl)
            for hit in (data or {}).get("hits") or []:
                img_u = hit.get("largeImageURL") or hit.get("webformatURL") or ""
                if not img_u or img_u in used:
                    continue
                p = _download_image(img_u, dst)
                if p:
                    used.add(img_u)
                    return str(p) if return_path else _img_to_data_uri(p)
        except Exception:
            pass

    # 3. Pexels Photos
    pxkey = (keys or {}).get("PEXELS")
    if pxkey:
        try:
            xurl = f"https://api.pexels.com/v1/search?query={urllib.parse.quote(q)}&per_page=5"
            data = _http_get_json(xurl, headers={"Authorization": str(pxkey), "User-Agent": _UA})
            for ph in (data or {}).get("photos") or []:
                img_u = (ph.get("src") or {}).get("large2x") or (ph.get("src") or {}).get("large") or ""
                if not img_u or img_u in used:
                    continue
                p = _download_image(img_u, dst)
                if p:
                    used.add(img_u)
                    return str(p) if return_path else _img_to_data_uri(p)
        except Exception:
            pass

    return ""


def _pick_line_image(found_items, fallback_bg=None, all_found=None, line_idx=0):
    """v6.18: Pick a real photo from this line, else nearest line's real photo, else fallback_bg."""
    for it in (found_items or []):
        if (it.get("kind") or it.get("type")) == "image" and it.get("path"):
            uri = _img_to_data_uri(it.get("path"))
            if uri:
                return uri
    if all_found:
        n = len(all_found)
        for dist in range(1, n):
            for j in (line_idx - dist, line_idx + dist):
                if 0 <= j < n and all_found[j]:
                    for it in (all_found[j][0] or []):
                        if (it.get("kind") or it.get("type")) == "image" and it.get("path"):
                            uri = _img_to_data_uri(it.get("path"))
                            if uri:
                                return uri
    if fallback_bg:
        return _img_to_data_uri(fallback_bg)
    return ""


def _parse_json_block(txt):
    if not txt:
        return None
    s = str(txt).strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", s)
    if m:
        s = m.group(1).strip()
    for start_ch, end_ch in (("[", "]"), ("{", "}")):
        i0 = s.find(start_ch)
        i1 = s.rfind(end_ch)
        if i0 != -1 and i1 > i0:
            try:
                return json.loads(s[i0:i1 + 1])
            except Exception:
                pass
    return None


def _ask_llm_text(prompt, keys):
    """Free multi-provider LLM fallback: GitHub Models GPT-4.1 -> Gemini -> Groq/OpenRouter."""
    try:
        import director as _dir
        out = _dir.gh_text(prompt, max_tokens=3200, timeout=90)
        if out and len(str(out).strip()) > 20:
            return str(out)
    except Exception as e:
        log(f"   (scene_director gh_text skip: {str(e)[:90]})", show=True)

    gkey = (keys or {}).get("GEMINI")
    if gkey:
        try:
            import ai as _ai
            out = _ai._ask_gemini(gkey, prompt, timeout=90)
            if out and len(str(out).strip()) > 20:
                return str(out)
        except Exception as e:
            log(f"   (scene_director gemini skip: {str(e)[:90]})", show=True)

    try:
        import free_ai as _fai
        out = _fai.ask_text(keys or {}, prompt, json_mode=True, temperature=0.25, timeout=75)
        if out and len(str(out).strip()) > 20:
            return str(out)
    except Exception as e:
        log(f"   (scene_director free_ai skip: {str(e)[:90]})", show=True)

    return ""


def _build_choreo_prompt(chunk_rows, topic, is_vertical):
    fmt = "9:16 Vertical Short" if is_vertical else "16:9 Documentary"
    lines_txt = "\n".join(
        f"- Line {r['line']} ({r['dur']:.1f}s, has_real_video={r['has_video']}): {r['text']} | EN: {r['eng']}"
        for r in chunk_rows
    )
    return f"""You are an elite Hindi documentary visual director (Nitish Rajput / Dhruv Rathee style).
Topic: {topic or 'General Fact'}
Format: {fmt}

CRITICAL MISSION — VIDEO-FIRST MULTI-SUBJECT BREAKDOWN (FOR EVERY SCRIPT & CATEGORY):
Read EVERY script line in full and extract the 1 to 3 EXACT main concrete subjects spoken in that line, in the EXACT ORDER they are spoken!
Example 1: "महाराष्ट्र के मुरुड-जंजीरा किले को चारों तरफ से खारे पानी ने घेरा है।"
  -> beats: [
       {{"label": "Murud-Janjira Fort", "query": "ancient stone sea fort aerial"}},
       {{"label": "Khara Pani", "query": "ocean waves crashing rocky coast"}}
     ]
Example 2: "शिवाजी महाराज और ब्रिटिश दोनों ने इस पर कई बार जोरदार हमले किए।"
  -> beats: [
       {{"label": "Shivaji Maharaj", "query": "Chhatrapati Shivaji Maharaj historical"}},
       {{"label": "British Forces", "query": "historical wooden warships cannon fire"}}
     ]

Choose the cleanest `mode` per line:
1. "visual_beats" (DEFAULT & PREFERRED for 75%+ of lines!): Video-first real HD clips (or photo fallback if historical) for EACH spoken subject beat in sequence. ZERO clutter!
2. "data_visual" (ONLY when the line has a concrete number/stat like 51 cannons, $105, 25%): `layout`: "bars" or "table", `items`: [{{label, value, highlight}}].
3. "evidence_board" (ONLY for 1-2 historical record/date/news proof lines): clean newspaper cutout (`source`, short `headline`, `highlight`, `circleWord`).
4. "map_tactical" (ONLY for explicit map/route/border geography lines): `layout`: "split"|"route"|"zones", `items`.
5. "keep_video" decision: ONLY if has_real_video=True AND the line has only 1 simple visual subject.

Rules:
- NEVER write full Hindi sentences on screen. Keep `label` to 2-3 words max.
- Every `query` MUST be a crisp, visual English phrase that works great on stock VIDEO search (e.g. "ocean waves crashing cliff", "ancient fort stone walls", "iron cannon firing smoke", "fresh water spring rocks") AND Wikimedia/photo search for named people/places.
- Never use '₹' — use 'Rs.' or 'INR'.
- Return ONLY a valid JSON array:
[
  {{
    "line": 1,
    "decision": "render_scene" | "keep_video",
    "mode": "visual_beats",
    "stage": "dark_cinema",
    "layout": "bars",
    "title": "",
    "headline": "",
    "body": "",
    "highlight": "",
    "circleWord": "",
    "source": "",
    "stamp": "",
    "timelineDate": "",
    "accentColor": "#ef4444",
    "beats": [{{"label": "Murud-Janjira Fort", "query": "ancient stone sea fort aerial"}}],
    "items": []
  }}
]

Lines:
{lines_txt}
"""


def _sanitize_spec(raw, text_line):
    spec = dict(raw or {})
    mode = str(spec.get("mode") or "visual_beats").strip()
    if mode not in VALID_MODES:
        mode = "visual_beats"
    stage = str(spec.get("stage") or "dark_cinema").strip()
    if stage not in VALID_STAGES:
        stage = "dark_cinema"
    spec["mode"] = mode
    spec["stage"] = stage
    for k in ("title", "headline", "body", "highlight", "circleWord", "source", "sub", "stamp", "timelineDate"):
        if spec.get(k) is not None:
            spec[k] = str(spec[k]).replace("₹", "Rs.").strip()[:140]
    if mode == "evidence_board" and not spec.get("headline"):
        spec["headline"] = str(text_line or "HISTORICAL RECORD").replace("₹", "Rs.")[:72]
    if isinstance(spec.get("items"), list):
        clean_items = []
        for it in spec["items"][:6]:
            if isinstance(it, dict):
                ci = dict(it)
                if "label" in ci and ci["label"] is not None:
                    ci["label"] = str(ci["label"]).replace("₹", "Rs.")[:48]
                if "value" in ci and ci["value"] is not None:
                    ci["value"] = str(ci["value"]).replace("₹", "Rs.")[:32]
                if "sub" in ci and ci["sub"] is not None:
                    ci["sub"] = str(ci["sub"]).replace("₹", "Rs.")[:64]
                clean_items.append(ci)
        spec["items"] = clean_items
    else:
        spec["items"] = []
    if not isinstance(spec.get("svgElements"), list):
        spec["svgElements"] = []
    return spec


def _build_video_first_items(i, beats, work, keys, found_items, bg_path, all_found, used_urls, is_vertical):
    """v6.20: For each spoken beat, fetch REAL HD VIDEO first; fallback to real photo only if needed."""
    seq = []
    for b_idx, b in enumerate((beats or [])[:3]):
        if not isinstance(b, dict):
            continue
        lbl = str(b.get("label") or "").replace("₹", "Rs.").strip()[:40]
        q = str(b.get("query") or lbl).strip()
        tag = f"l{i + 1:02d}_b{b_idx + 1}"
        v_path = _fetch_subject_video(q, work, keys, tag=tag, used_urls=used_urls, is_vertical=is_vertical)
        if v_path:
            seq.append({
                "kind": "video",
                "type": "video",
                "path": v_path,
                "src": "ai_scene_video",
                "credit": "",
                "score": 0.97,
                "part": 1,
                "beat_label": lbl,
            })
            continue
        # Fallback: real photo (Wikimedia / Pixabay / Pexels)
        p_path = _fetch_subject_photo(q, work, keys, tag=tag, used_urls=used_urls, return_path=True)
        if p_path:
            seq.append({
                "kind": "image",
                "type": "image",
                "path": p_path,
                "src": "ai_scene_photo",
                "credit": "",
                "score": 0.92,
                "part": 1,
                "beat_label": lbl,
            })
    # If we got at least one real video or mixed sequence, return it directly for native video editing
    if seq and any(x["kind"] == "video" for x in seq):
        return seq
    return None


def render_line_scene(i, scene_spec, dur, work, W, H, fps=30, found_items=None, bg_path=None, all_found=None, keys=None, used_urls=None):
    """Render a single choreographed line into MP4 (used for Remotion 3D graphics/photo-beats)."""
    if not remotion_bridge.dynamic_available():
        return None
    spec = _sanitize_spec(scene_spec, "")

    beats = scene_spec.get("beats") if isinstance(scene_spec, dict) else None
    if isinstance(beats, list) and beats:
        built_items = []
        for b_idx, b in enumerate(beats[:3]):
            if not isinstance(b, dict):
                continue
            lbl = str(b.get("label") or "").replace("₹", "Rs.").strip()[:40]
            q = str(b.get("query") or lbl).strip()
            img_uri = _fetch_subject_photo(q, work, keys, tag=f"l{i + 1:02d}_b{b_idx + 1}", used_urls=used_urls)
            if not img_uri:
                img_uri = _pick_line_image(found_items, bg_path, all_found=all_found, line_idx=i)
            built_items.append({"label": lbl, "image": img_uri})
        if built_items and spec["mode"] in ("visual_beats", "map_tactical", "cutout_story"):
            spec["items"] = built_items
            if not spec.get("subjectImage") and built_items[0].get("image"):
                spec["subjectImage"] = built_items[0]["image"]

    if not spec.get("subjectImage"):
        subj = _pick_line_image(found_items, bg_path, all_found=all_found, line_idx=i)
        if subj:
            spec["subjectImage"] = subj
    if not spec.get("bgImage") and bg_path:
        bg_uri = _img_to_data_uri(bg_path, max_side=720, quality=76)
        if bg_uri:
            spec["bgImage"] = bg_uri

    out_mp4 = Path(work) / "ai_scenes" / f"scene_{i + 1:03d}.mp4"
    return remotion_bridge.render_dynamic_scene(spec, max(2.0, float(dur or 3.5)), out_mp4, W=W, H=H, fps=fps)


def choreograph_script(sents, eng, found, keys, work, W, H, style, topic="", skip_lines=(), bg_path=None, fps=30):
    """v6.20: Video-first multi-subject beat choreography + Remotion 3D MP4 for graphics/stats/evidence."""
    rep = {"enabled": False, "planned": 0, "rendered": 0, "video_beats": 0, "kept_video": 0, "lines": {}}
    if not yes((style or {}).get("ai_scene_engine", "haan")):
        return rep

    rep["enabled"] = True
    t_start = time.time()
    is_vertical = int(H) > int(W)
    budget_s = float(num(style, "ai_scene_time_s", 120, 3600)) if (style or {}).get("ai_scene_time_s") else (720.0 if is_vertical else 1800.0)
    skip_set = set(skip_lines or ())
    used_urls = set()

    rows = []
    for i, s in enumerate(sents or []):
        if i in skip_set:
            continue
        its = (found[i][0] if i < len(found) and found[i] else []) or []
        if any(x.get("vplan") or x.get("whole") for x in its):
            continue
        line_str = str(s.get("script") or s.get("text") or "").strip()
        if i == len(sents) - 1 and i > 0 and re.search(r"(सब्सक्राइब|फॉलो|फोलो|subscribe|follow)", line_str.lower()):
            continue
        has_vid = any(_is_real_video(x) for x in its)
        dur = max(1.8, float(s.get("end", 0) - s.get("start", 0)) or 3.2)
        rows.append({
            "idx": i,
            "line": i + 1,
            "dur": dur,
            "text": line_str[:180],
            "eng": str(eng[i] if i < len(eng) else "").strip()[:180],
            "has_video": has_vid,
        })

    if not rows:
        return rep

    log(f"   🎬 AI Scene Engine (v6.20 Video-First): {len(rows)} lines ke multi-subject video beats plan ho rahe hain...", show=True)
    plan_by_idx = {}
    chunk_sz = 10
    for off in range(0, len(rows), chunk_sz):
        chunk = rows[off:off + chunk_sz]
        prompt = _build_choreo_prompt(chunk, topic, is_vertical)
        raw_txt = _ask_llm_text(prompt, keys)
        parsed = _parse_json_block(raw_txt)
        if isinstance(parsed, list):
            for entry in parsed:
                if not isinstance(entry, dict):
                    continue
                try:
                    idx = int(entry.get("line")) - 1
                except Exception:
                    continue
                if 0 <= idx < len(sents):
                    plan_by_idx[idx] = entry

    rep["planned"] = len(plan_by_idx)
    if not plan_by_idx:
        log("   ⚠️ AI Scene Engine: LLM choreography empty aayi — existing visuals safe rakhe.", show=True)
        return rep

    remotion_ok = remotion_bridge.dynamic_available()
    for r in rows:
        if time.time() - t_start > budget_s:
            log(f"   ⏱️ AI Scene Engine time budget ({int(budget_s)}s) poora — baaki lines existing visuals par.", show=True)
            break
        idx = r["idx"]
        entry = plan_by_idx.get(idx)
        if not entry:
            continue
        dec = str(entry.get("decision") or "render_scene").strip().lower()
        beats_list = entry.get("beats") if isinstance(entry.get("beats"), list) else []
        spec_mode = _sanitize_spec(entry, r["text"])["mode"]

        # Keep existing real HD video clip when single-subject
        if dec == "keep_video" and r["has_video"] and len(beats_list) <= 1:
            rep["kept_video"] += 1
            rep["lines"][idx + 1] = "keep_video"
            continue

        its = (found[idx][0] if idx < len(found) and found[idx] else []) or []

        # v6.20: For visual_beats, ALWAYS try real HD video clips per beat FIRST!
        if spec_mode == "visual_beats" and beats_list:
            vseq = _build_video_first_items(idx, beats_list, work, keys, its, bg_path, found, used_urls, is_vertical)
            if vseq:
                found[idx] = (vseq, f"ai_scene_videos:{len(vseq)}beats")
                rep["video_beats"] += 1
                rep["lines"][idx + 1] = f"video_beats({len(vseq)})"
                continue
            # If line already had real HD video(s) from visual_pick/director, keep them instead of replacing with photos
            real_vids = [x for x in its if _is_real_video(x)]
            if real_vids:
                found[idx] = (real_vids, "kept_real_videos")
                rep["kept_video"] += 1
                rep["lines"][idx + 1] = f"kept_real_videos({len(real_vids)})"
                continue

        if not remotion_ok:
            continue

        mp4 = render_line_scene(
            idx, entry, r["dur"], work, W, H, fps=fps,
            found_items=its, bg_path=bg_path, all_found=found, keys=keys, used_urls=used_urls,
        )
        if mp4:
            found[idx] = (
                [{"kind": "video", "type": "video", "path": mp4, "src": "ai_scene_engine", "credit": "", "score": 0.96, "ai_scene": True, "mode": spec_mode}],
                f"ai_scene:{spec_mode}",
            )
            rep["rendered"] += 1
            rep["lines"][idx + 1] = f"rendered:{spec_mode}({len(beats_list)}beats)"

    log(
        f"   🎬 AI Scene Engine (v6.20) complete: {rep['video_beats']} video-beat lines, "
        f"{rep['rendered']} 3D motion scenes, {rep['kept_video']} real clips kept ({int(time.time() - t_start)}s).",
        show=True,
    )
    return rep
