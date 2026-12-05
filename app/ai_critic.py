"""v6.16 HUMAN-LIKE AI VISION CRITIC & SELF-HEALING AGENT.

Phase 1 (Pre-Render): Packs up to 9 line visuals into a numbered 3x3 contact sheet, scores
every shot 1-10 via free Cloud Vision LLMs (GitHub Models GPT-4.1 -> Gemini -> Groq/OpenRouter),
and auto-fixes weak (<7/10) shots via targeted re-search, AI DynamicScene, AI explainer, or stat card.
Phase 2 (Post-Render): Extracts actual frames from the rendered MP4 (with captions & overlays)
and flags any visual/caption/crop defects with exact fix instructions for the qc_round loop.
Switches: style.txt -> ai_critic_agent = haan, ai_critic_post_edit = haan.
"""
import base64
import io
import json
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

from common import log, yes


def _extract_frame(path, t_sec=1.0, width=360):
    """Return PIL RGB Image from an image or video path."""
    if not path:
        return None
    p = Path(str(path))
    if not p.exists():
        return None
    ext = p.suffix.lower()
    if ext in (".jpg", ".jpeg", ".png", ".webp", ".bmp"):
        try:
            with Image.open(p) as im:
                im = im.convert("RGB")
                im.thumbnail((width, width), Image.LANCZOS)
                return im
        except Exception:
            return None
    try:
        cmd = [
            "ffmpeg", "-nostdin", "-ss", f"{max(0.0, float(t_sec)):.2f}",
            "-i", str(p), "-frames:v", "1", "-vf", f"scale={width}:-2",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-",
        ]
        r = subprocess.run(cmd, capture_output=True, timeout=25, stdin=subprocess.DEVNULL)
        if r.returncode == 0 and r.stdout:
            return Image.open(io.BytesIO(r.stdout)).convert("RGB")
    except Exception:
        pass
    return None


def _build_contact_sheet(frames_with_labels, cols=3, cell_w=360, cell_h=360):
    """Combine up to 9 labeled frames into a single numbered 3x3 JPEG contact sheet."""
    items = list(frames_with_labels or [])[:9]
    if not items:
        return None
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), (12, 16, 24))
    draw = ImageDraw.Draw(sheet)

    for idx, (label, img) in enumerate(items):
        r, c = divmod(idx, cols)
        x0, y0 = c * cell_w, r * cell_h
        if img is not None:
            tile = img.copy()
            tile.thumbnail((cell_w - 8, cell_h - 36), Image.LANCZOS)
            ox = x0 + (cell_w - tile.width) // 2
            oy = y0 + 30 + (cell_h - 34 - tile.height) // 2
            sheet.paste(tile, (ox, oy))
        draw.rectangle([x0, y0, x0 + cell_w - 1, y0 + 28], fill=(220, 38, 38))
        draw.text((x0 + 10, y0 + 7), str(label)[:28], fill=(255, 255, 255))
        draw.rectangle([x0, y0, x0 + cell_w - 1, y0 + cell_h - 1], outline=(70, 85, 110), width=2)
    return sheet


def _parse_json_any(txt):
    if not txt:
        return None
    s = str(txt).strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", s)
    if m:
        s = m.group(1).strip()
    for a, b in (("[", "]"), ("{", "}")):
        i0, i1 = s.find(a), s.rfind(b)
        if i0 != -1 and i1 > i0:
            try:
                return json.loads(s[i0:i1 + 1])
            except Exception:
                pass
    return None


def _ask_vision_critic(keys, prompt, sheet_img):
    """Multi-provider free Vision fallback: GitHub GPT-4.1 -> Gemini -> Groq/OpenRouter."""
    if sheet_img is None:
        return None
    buf = io.BytesIO()
    sheet_img.save(buf, format="JPEG", quality=82, optimize=True)
    jpg_bytes = buf.getvalue()
    b64 = base64.b64encode(jpg_bytes).decode("ascii")

    # 1. GitHub Models GPT-4.1 Vision (free with GITHUB_TOKEN models:read)
    try:
        import director as _dir
        content = [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}", "detail": "high"}},
        ]
        out = _dir._gh_chat(content, "openai/gpt-4.1", max_tokens=2200, timeout=90)
        parsed = _parse_json_any(out)
        if parsed:
            return parsed
    except Exception as e:
        log(f"   (ai_critic gh vision skip: {str(e)[:90]})", show=True)

    # 2. Gemini Vision
    gkey = (keys or {}).get("GEMINI")
    if gkey:
        try:
            import director as _dir
            parts = [
                {"text": prompt},
                {"inline_data": {"mime_type": "image/jpeg", "data": b64}},
            ]
            parsed = _dir._ask_json(gkey, parts, temperature=0.15, timeout=90)
            if parsed:
                return parsed
        except Exception as e:
            log(f"   (ai_critic gemini vision skip: {str(e)[:90]})", show=True)

    # 3. Free AI backup (Groq Llama-4 Vision / OpenRouter Qwen2.5-VL / Gemma-3)
    try:
        import free_ai as _fai
        out = _fai.ask_vision(keys or {}, prompt, [jpg_bytes], temperature=0.15, timeout=90)
        parsed = _parse_json_any(out)
        if parsed:
            return parsed
    except Exception as e:
        log(f"   (ai_critic free_ai vision skip: {str(e)[:90]})", show=True)

    return None


def _critic_prompt(batch_meta, topic, phase="pre"):
    lines_desc = "\n".join(
        f"- Tile #{m['line']}: {m['text']} (EN: {m['eng']})"
        for m in batch_meta
    )
    extra = (
        "These are FINAL RENDERED MP4 frames with captions/overlays. Also check caption readability, face crop, and visual-text overlap."
        if phase == "post"
        else "These are PRE-RENDER visuals selected for each script line. Check strict script-visual relevance, sharpness, no watermarks, and premium documentary feel."
    )
    return f"""You are a strict human video editor reviewing a 3x3 numbered contact sheet for topic: "{topic or 'Fact Video'}".
{extra}

Tiles in the image:
{lines_desc}

For EVERY tile, score 1-10:
- 8-10: Strong, relevant, crisp, premium.
- 7: Acceptable.
- 1-6: Weak/bad (irrelevant, blurry, watermark, blank/dark void, ugly crop, caption clash).

For any tile with score < 7, provide the BEST fix `action`:
- "ai_scene": custom 3D visual scene (include `scene_spec` with mode: "visual_beats"|"cutout_story"|"map_tactical"|"data_visual" and `beats`: [{{"label": "...", "query": "..."}}]; NEVER put text-only Hindi boxes or "Identify Your..." cards!)
- "research": targeted real visual search (include `new_query` in English)
- "ai_explainer": photorealistic AI editorial visual (include `ai_prompt`)
- "stat_card": photo-backed stat card (include `stat_value` and `stat_label`)
- For score >= 7, set `action`: "keep".

Return ONLY a valid JSON array:
[
  {{
    "line": 1,
    "score": 8,
    "issue": "ok",
    "action": "keep",
    "new_query": "",
    "ai_prompt": "",
    "stat_value": "",
    "stat_label": "",
    "scene_spec": {{}}
  }}
]
"""


def apply_critic_fix(i, fix, found, sents, eng, keys, work, W, H, style,
                     search_fn=None, explain_fn=None, stat_fn=None, bg_path=None, fps=30):
    """Apply a single AI Critic fix instruction to found[i]. Returns True if replaced."""
    if not isinstance(fix, dict) or i < 0 or i >= len(found):
        return False
    action = str(fix.get("action") or "research").strip().lower()
    if action == "keep":
        return False

    dur = max(2.0, float(sents[i].get("end", 0) - sents[i].get("start", 0)) if i < len(sents) else 3.5)
    line_txt = str(sents[i].get("script") or sents[i].get("text") or "").strip() if i < len(sents) else ""
    old_items = (found[i][0] if found[i] else []) or []

    # Mark old URLs used so re-search never repeats the rejected visual
    try:
        import sources as _src
        for it in old_items:
            if it.get("url"):
                _src._used.add(it["url"])
    except Exception:
        pass

    # 1. Custom 3D Remotion DynamicScene
    if action == "ai_scene":
        try:
            from cine import scene_director
            spec = fix.get("scene_spec") or {"mode": "visual_beats", "beats": [{"label": (eng[i] if i < len(eng) else "Scene")[:32], "query": (eng[i] if i < len(eng) else line_txt)[:80]}]}
            mp4 = scene_director.render_line_scene(i, spec, dur, work, W, H, fps=fps, found_items=old_items, bg_path=bg_path)
            if mp4:
                found[i] = ([{"kind": "video", "type": "video", "path": mp4, "src": "ai_critic_scene", "credit": "", "score": 0.95, "ai_scene": True}], "critic:ai_scene")
                return True
        except Exception as e:
            log(f"   ⚠️ ai_critic ai_scene fix fail (line {i + 1}): {str(e)[:100]}", show=True)

    # 2. Photo-backed Stat Card
    if action == "stat_card" and stat_fn and fix.get("stat_value"):
        try:
            out_s = Path(work) / "critic_fixes" / f"stat_{i + 1:03d}.mp4"
            out_s.parent.mkdir(parents=True, exist_ok=True)
            res = stat_fn(str(fix.get("stat_value"))[:18], str(fix.get("stat_label") or line_txt)[:28], dur, out_s)
            if res and Path(str(res)).exists():
                found[i] = ([{"kind": "video", "type": "video", "path": str(res), "src": "ai_critic_stat", "credit": "", "score": 0.92}], "critic:stat_card")
                return True
        except Exception as e:
            log(f"   ⚠️ ai_critic stat_card fix fail (line {i + 1}): {str(e)[:100]}", show=True)

    # 3. AI Explainer scene
    if action == "ai_explainer" and explain_fn:
        try:
            out_e = Path(work) / "critic_fixes" / f"exp_{i + 1:03d}.mp4"
            out_e.parent.mkdir(parents=True, exist_ok=True)
            prompt_e = str(fix.get("ai_prompt") or eng[i] or line_txt)[:160]
            if explain_fn(prompt_e, line_txt, dur, out_e):
                found[i] = ([{"kind": "video", "type": "video", "path": str(out_e), "src": "ai_critic_explainer", "credit": "", "score": 0.91}], "critic:ai_explainer")
                return True
        except Exception as e:
            log(f"   ⚠️ ai_critic ai_explainer fix fail (line {i + 1}): {str(e)[:100]}", show=True)

    # 4. Targeted Re-Search (using AI Critic's new_query if supplied)
    if search_fn:
        old_eng = eng[i] if i < len(eng) else ""
        try:
            if fix.get("new_query") and i < len(eng):
                eng[i] = str(fix["new_query"]).strip()[:140]
            new_res = search_fn(i)
            if new_res and new_res[0]:
                found[i] = new_res
                return True
        except Exception as e:
            log(f"   ⚠️ ai_critic research fix fail (line {i + 1}): {str(e)[:100]}", show=True)
        finally:
            if i < len(eng):
                eng[i] = old_eng
    return False


def pre_render_critic(found, sents, eng, keys, work, W, H, style, topic="", skip_lines=(),
                      search_fn=None, explain_fn=None, stat_fn=None, max_rounds=2, bg_path=None, fps=30):
    """v6.16 Phase 1: Contact-sheet Vision AI review + auto-fix before final render."""
    rep = {"enabled": False, "reviewed": 0, "fixed": 0, "scores": {}, "issues": {}}
    if not yes((style or {}).get("ai_critic_agent", "haan")):
        return rep
    rep["enabled"] = True
    skip_set = set(skip_lines or ())

    candidate_idxs = [
        i for i in range(min(len(sents), len(found)))
        if i not in skip_set and not any(x.get("user_pick") or x.get("whole") for x in ((found[i][0] if found[i] else []) or []))
    ]
    if not candidate_idxs:
        return rep

    log(f"   👁️ AI Vision Critic (Phase 1): {len(candidate_idxs)} shots 3x3 contact sheet par check ho rahe hain...", show=True)
    to_check = list(candidate_idxs)

    for rnd in range(1, max(1, int(max_rounds)) + 1):
        weak_fixes = {}
        for off in range(0, len(to_check), 9):
            batch = to_check[off:off + 9]
            frames, meta = [], []
            for idx in batch:
                its = (found[idx][0] if found[idx] else []) or []
                first = its[0] if its else {}
                im = _extract_frame(first.get("path"), t_sec=1.0)
                frames.append((f"#{idx + 1}", im))
                meta.append({
                    "line": idx + 1,
                    "text": str(sents[idx].get("script") or sents[idx].get("text") or "")[:120],
                    "eng": str(eng[idx] if idx < len(eng) else "")[:120],
                })
            sheet = _build_contact_sheet(frames)
            res = _ask_vision_critic(keys, _critic_prompt(meta, topic, phase="pre"), sheet)
            if not isinstance(res, list):
                continue
            for row in res:
                if not isinstance(row, dict):
                    continue
                try:
                    idx = int(row.get("line")) - 1
                    sc = float(row.get("score", 7))
                except Exception:
                    continue
                if idx not in batch:
                    continue
                rep["scores"][idx + 1] = sc
                rep["reviewed"] = len(rep["scores"])
                if sc < 7.0 and str(row.get("action") or "").lower() != "keep":
                    rep["issues"][idx + 1] = str(row.get("issue") or "weak visual")
                    weak_fixes[idx] = row

        if not weak_fixes:
            log(f"   ✅ AI Vision Critic Round {rnd}: sabhi checked shots pass (>=7/10).", show=True)
            break

        log(f"   🔧 AI Vision Critic Round {rnd}: {len(weak_fixes)} kamzor shot(s) auto-fix ho rahe hain: {[k + 1 for k in weak_fixes]}", show=True)
        fixed_now = []
        for idx, fix in weak_fixes.items():
            if apply_critic_fix(idx, fix, found, sents, eng, keys, work, W, H, style,
                                search_fn=search_fn, explain_fn=explain_fn, stat_fn=stat_fn, bg_path=bg_path, fps=fps):
                rep["fixed"] += 1
                fixed_now.append(idx)
        if not fixed_now:
            break
        to_check = fixed_now

    return rep


def post_render_critic(out_mp4, sents, eng, keys, work, W, H, style, topic="", skip_lines=()):
    """v6.16 Phase 2: Inspect rendered MP4 frames (with captions) & return {line_idx: fix_dict}."""
    if not yes((style or {}).get("ai_critic_agent", "haan")) or not yes((style or {}).get("ai_critic_post_edit", "haan")):
        return {}
    if not out_mp4 or not Path(str(out_mp4)).exists():
        return {}

    skip_set = set(skip_lines or ())
    idxs = [i for i in range(len(sents or [])) if i not in skip_set]
    if not idxs:
        return {}

    log(f"   🎬 AI Vision Critic (Phase 2): final rendered MP4 ke {len(idxs)} cuts check kar raha hoon...", show=True)
    bad_fixes = {}
    for off in range(0, len(idxs), 9):
        batch = idxs[off:off + 9]
        frames, meta = [], []
        for idx in batch:
            s = sents[idx]
            mid_t = (float(s.get("start", 0)) + float(s.get("end", 0))) / 2.0
            im = _extract_frame(out_mp4, t_sec=mid_t)
            frames.append((f"#{idx + 1}", im))
            meta.append({
                "line": idx + 1,
                "text": str(s.get("script") or s.get("text") or "")[:120],
                "eng": str(eng[idx] if idx < len(eng) else "")[:120],
            })
        sheet = _build_contact_sheet(frames)
        res = _ask_vision_critic(keys, _critic_prompt(meta, topic, phase="post"), sheet)
        if not isinstance(res, list):
            continue
        for row in res:
            if not isinstance(row, dict):
                continue
            try:
                idx = int(row.get("line")) - 1
                sc = float(row.get("score", 7))
            except Exception:
                continue
            if idx in batch and sc < 7.0 and str(row.get("action") or "").lower() != "keep":
                bad_fixes[idx] = row

    if bad_fixes:
        log(f"   ⚠️ Post-Render Critic ne {len(bad_fixes)} cut(s) flag kiye: {[k + 1 for k in bad_fixes]}", show=True)
    else:
        log("   ✅ Post-Render Critic: final MP4 edit PASS!", show=True)
    return bad_fixes


def write_critic_report(work, name, pre_rep=None, post_fixes=None):
    """Write a concise markdown report of AI Vision Critic scores and fixes."""
    try:
        out = Path(work) / f"{name or 'video'}_CRITIC.md"
        lines = ["# AI Vision Critic Report (v6.16)", ""]
        if pre_rep:
            lines.append(f"- Pre-Render Reviewed: {pre_rep.get('reviewed', 0)}, Auto-Fixed: {pre_rep.get('fixed', 0)}")
            for ln, sc in sorted((pre_rep.get("scores") or {}).items()):
                iss = (pre_rep.get("issues") or {}).get(ln, "ok")
                lines.append(f"  - Line {ln}: {sc:.0f}/10 ({iss})")
        if post_fixes:
            lines.append("")
            lines.append(f"- Post-Render Flagged: {len(post_fixes)}")
            for idx, fx in sorted(post_fixes.items()):
                lines.append(f"  - Line {idx + 1}: {fx.get('issue', 'weak')} -> {fx.get('action', 'research')}")
        out.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return str(out)
    except Exception as e:
        log(f"   (critic report write skip: {str(e)[:80]})", show=True)
        return None
