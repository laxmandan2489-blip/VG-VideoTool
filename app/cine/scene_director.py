"""v6.16 AI SCENE CHOREOGRAPHER — Line-by-Line Custom Animated Video Engine.

Understands each script line and choreographs a reference-grade 3D motion-graphics scene
(Nitish Rajput / Dhruv Rathee / Rice vs Roti / PM Languages / Indira Gandhi style) rendered
directly to 30fps HD MP4 via Remotion DynamicScene.tsx.
Switch: style.txt -> ai_scene_engine = haan (default "haan", "= nahi" to disable).
"""
import base64
import io
import json
import re
import time
from pathlib import Path

from PIL import Image

from common import log, yes, num
from cine import remotion_bridge

VALID_MODES = {
    "evidence_board",
    "map_tactical",
    "flowchart_3d",
    "data_visual",
    "cutout_story",
    "custom_diagram",
}
VALID_STAGES = {"dark_cinema", "cutting_mat", "wood_desk", "blueprint", "vintage_paper"}


def _img_to_data_uri(path, max_side=640, quality=80):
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


_FAKE_VID_TOKENS = ("kinetic", "explainer", "fallback", "card", "text", "slide", "blender", "stat")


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
    fmt = "9:16 Vertical Short (Nitish/Dhruv/Indira/Rice-vs-Roti/PM-Languages viral explainer)" if is_vertical else "16:9 Documentary (Nitish Rajput / Dhruv Rathee investigative style)"
    lines_txt = "\n".join(
        f"- Line {r['line']} ({r['dur']:.1f}s, has_real_video={r['has_video']}): {r['text']} | EN: {r['eng']}"
        for r in chunk_rows
    )
    return f"""You are an elite Hindi documentary motion-graphics director (Nitish Rajput / Dhruv Rathee / Vox style).
Topic: {topic or 'General Fact'}
Format: {fmt}

For EACH script line below, decide whether to keep an existing real HD video clip ("keep_video" — ONLY if has_real_video=True AND the line describes real-world crowd/action/footage) OR choreograph a custom 3D animated motion-graphics video scene ("render_scene") that VISUALLY EXPLAINS that exact line.

Available `mode` values for `render_scene`:
1. "evidence_board" — Torn newspaper/report/tweet proof card with animated yellow highlighter (`highlight`) & red oval circle (`circleWord`), `source`, `headline`, `body`.
2. "map_tactical" — 3D satellite/tactical map (`layout`: "split" for red dividing line like Rice vs Roti, "route" for dotted red route/distance, "zones" for radar pulses) + `items` (up to 4 cards with `label`, `value`, `highlight`).
3. "flowchart_3d" — Dark 3D canvas with top `headline` + animated yellow dotted arrows branching to 2-3 `items` (`label`, `sub`, `highlight`).
4. "data_visual" — `layout`: "bars" (animated comparison bars) or "table" (Dhruv-style dark table with yellow highlighted row); `items`: [{{label, value, highlight}}].
5. "cutout_story" — Tactile stage ("cutting_mat" | "wood_desk" | "blueprint" | "dark_cinema") with subject photo + torn paper strips (`items`: [{{label, highlight}}]).
6. "custom_diagram" — Unique custom animated vector explainer with `svgElements`: list of up to 12 items of type "rect"|"pill"|"circle"|"arrow"|"line"|"text" in a 1000x1000 viewBox (`x,y,x2,y2,w,h,r,text,color,bg,delay`).

Rules (STRICT VISUAL-FIRST — ZERO TEXT-DUMP):
- NEVER write full Hindi sentences or long paragraphs on screen! This is a VISUAL video, not a PowerPoint slide.
- Keep `title` to 2-3 words max and `headline` to 3-6 punchy words max. Leave `body` EMPTY unless it is a short 1-line historical record.
- Prefer "cutout_story" (real subject photo + 2-3 crisp keyword tags), "map_tactical" (for locations/forts/battles/geography), and "data_visual" (ONLY when the line has a concrete number/stat like 51 cannons, 16th century, etc.).
- NEVER use "flowchart_3d" with only 1 option — use "flowchart_3d" ONLY if the line explicitly compares 2 or 3 distinct options/steps.
- Vary modes across consecutive lines so the video feels rich and cinematic.
- Keep all on-screen text crisp, punchy, and short (never use '₹' — use 'Rs.' or 'INR').
- If a line mentions a specific year/date, set `timelineDate` (e.g. "1975", "17 JUL 2026").
- If a line has a dramatic reveal (scam/invalid/leaked/resigned/banned), set `stamp` (1 word uppercase, e.g. "SCAM", "INVALID").
- Return ONLY a valid JSON array with one object per line:
[
  {{
    "line": 1,
    "decision": "render_scene" | "keep_video",
    "mode": "evidence_board",
    "stage": "dark_cinema",
    "layout": "bars",
    "title": "SHORT KICKER",
    "headline": "Main Visual Headline",
    "body": "Optional 1-line proof detail",
    "highlight": "exact phrase from headline/body",
    "circleWord": "key number/word",
    "source": "SOURCE NAME",
    "sub": "",
    "stamp": "",
    "timelineDate": "",
    "cameraMove": "tilt_3d",
    "accentColor": "#ef4444",
    "items": [{{"label": "...", "value": "...", "sub": "", "highlight": false}}],
    "svgElements": []
  }}
]

Lines:
{lines_txt}
"""


def _sanitize_spec(raw, text_line):
    spec = dict(raw or {})
    mode = str(spec.get("mode") or "evidence_board").strip()
    if mode not in VALID_MODES:
        mode = "evidence_board"
    stage = str(spec.get("stage") or "dark_cinema").strip()
    if stage not in VALID_STAGES:
        stage = "dark_cinema"
    spec["mode"] = mode
    spec["stage"] = stage
    for k in ("title", "headline", "body", "highlight", "circleWord", "source", "sub", "stamp", "timelineDate"):
        if spec.get(k) is not None:
            spec[k] = str(spec[k]).replace("₹", "Rs.").strip()[:140]
    if not spec.get("headline") and not spec.get("title"):
        spec["headline"] = str(text_line or "KEY FACT").replace("₹", "Rs.")[:72]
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


def render_line_scene(i, scene_spec, dur, work, W, H, fps=30, found_items=None, bg_path=None, all_found=None):
    """Render a single choreographed line into an MP4 using Remotion DynamicScene."""
    if not remotion_bridge.dynamic_available():
        return None
    spec = _sanitize_spec(scene_spec, "")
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
    """v6.16: Plan & render custom animated Remotion scenes line-by-line across the script."""
    rep = {"enabled": False, "planned": 0, "rendered": 0, "kept_video": 0, "lines": {}}
    if not yes((style or {}).get("ai_scene_engine", "haan")):
        return rep
    if not remotion_bridge.dynamic_available():
        log(f"   ⚠️ AI Scene Engine skip: Remotion DynamicScene available nahi ({remotion_bridge.STATE.get('why', '')})", show=True)
        return rep

    rep["enabled"] = True
    t_start = time.time()
    is_vertical = int(H) > int(W)
    budget_s = float(num(style, "ai_scene_time_s", 120, 3600)) if (style or {}).get("ai_scene_time_s") else (600.0 if is_vertical else 1500.0)
    skip_set = set(skip_lines or ())

    rows = []
    for i, s in enumerate(sents or []):
        if i in skip_set:
            continue
        its = (found[i][0] if i < len(found) and found[i] else []) or []
        if any(x.get("vplan") or x.get("whole") for x in its):
            continue
        line_str = str(s.get("script") or s.get("text") or "").strip()
        # v6.18: Never put text/flowchart cards on the Subscribe/Follow CTA line
        if i == len(sents) - 1 and i > 0 and re.search(r"(सब्सक्राइब|फॉलो|फोलो|subscribe|follow)", line_str.lower()):
            continue
        has_vid = any(_is_real_video(x) for x in its)
        dur = max(1.8, float(s.get("end", 0) - s.get("start", 0)) or 3.2)
        rows.append({
            "idx": i,
            "line": i + 1,
            "dur": dur,
            "text": str(s.get("script") or s.get("text") or "").strip()[:180],
            "eng": str(eng[i] if i < len(eng) else "").strip()[:180],
            "has_video": has_vid,
        })

    if not rows:
        return rep

    log(f"   🎬 AI Scene Engine (v6.16): {len(rows)} lines ki custom 3D motion choreography bana raha hoon...", show=True)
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
                ln = entry.get("line")
                try:
                    idx = int(ln) - 1
                except Exception:
                    continue
                if 0 <= idx < len(sents):
                    plan_by_idx[idx] = entry

    rep["planned"] = len(plan_by_idx)
    if not plan_by_idx:
        log("   ⚠️ AI Scene Engine: LLM choreography empty aayi — existing visuals safe rakhe.", show=True)
        return rep

    for r in rows:
        if time.time() - t_start > budget_s:
            log(f"   ⏱️ AI Scene Engine time budget ({int(budget_s)}s) poora — baaki lines existing visuals par.", show=True)
            break
        idx = r["idx"]
        entry = plan_by_idx.get(idx)
        if not entry:
            continue
        dec = str(entry.get("decision") or "render_scene").strip().lower()
        if dec == "keep_video" and r["has_video"]:
            rep["kept_video"] += 1
            rep["lines"][idx + 1] = "keep_video"
            continue

        spec = _sanitize_spec(entry, r["text"])
        its = (found[idx][0] if idx < len(found) and found[idx] else []) or []
        mp4 = render_line_scene(idx, spec, r["dur"], work, W, H, fps=fps, found_items=its, bg_path=bg_path, all_found=found)
        if mp4:
            found[idx] = (
                [{"kind": "video", "type": "video", "path": mp4, "src": "ai_scene_engine", "credit": "", "score": 0.96, "ai_scene": True, "mode": spec["mode"]}],
                f"ai_scene:{spec['mode']}",
            )
            rep["rendered"] += 1
            rep["lines"][idx + 1] = f"rendered:{spec['mode']}"

    log(
        f"   🎬 AI Scene Engine complete: {rep['rendered']} custom 3D scenes rendered, "
        f"{rep['kept_video']} real HD video clips kept ({int(time.time() - t_start)}s).",
        show=True,
    )
    return rep
