"""v8.0 — TREND SE SEEKHNA (hafte me ek baar, muft).

Competitor ke sabse zyada chalne wale Shorts (seekha/trends_cache.json — worker pehle se bharta hai) ki
YouTube wali muft preview tasveerein (i.ytimg.com/vi/<id>/hq1-3.jpg) GitHub Models (muft vision) ko dikhao:
"inme kaunsi editing duniya / nishaan / label dikh rahe hain?" -> jo zyada chal raha, uska weight badhao.
Nateeja clip_library/edit_trends.json me (GitHub cache me bachta hai). Kuch fail ho to purane weights.

Sach: nayi editing chaal tool khud nahi seekh sakta — wo code me banani padti hai. Ye sirf maujood chaalon
me se 'abhi kya chal raha' uska zor badhata hai.
"""
import base64
import json
import time
from pathlib import Path

WEEK = 7 * 86400
KEYS = ["dark", "paper", "desk", "chalk", "news", "blueprint", "studio",
        "circle", "brackets", "underline", "ring", "tear", "flash", "slide", "whip"]


def _path(tool_root):
    return Path(tool_root) / "clip_library" / "edit_trends.json"


def maybe_update(tool_root, log=None, force=False):
    log = log or (lambda m, show=True: print(m))
    p = _path(tool_root)
    try:
        old = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        old = {}
    if not force and time.time() - float(old.get("ts") or 0) < WEEK:
        return old.get("weights") or {}
    try:
        import requests
        tc = Path(tool_root) / "seekha" / "trends_cache.json"
        items = (json.loads(tc.read_text(encoding="utf-8")) or {}).get("items") or []
        items = [x for x in items if str(x.get("fmt", "SHORT")).upper() == "SHORT" and x.get("id")]
        items.sort(key=lambda x: -float(x.get("outlierMult") or 0))
        items = items[:8]
        if len(items) < 3:
            return old.get("weights") or {}
        content = [{"type": "text", "text": (
            "These are preview frames (3 per video) of the most viral Indian fact/documentary YouTube Shorts this week. "
            "Count in how many VIDEOS each editing element appears. Elements: "
            "dark (dark moody grunge background), paper (old paper texture), desk (photos printed on a wooden table), "
            "chalk (chalkboard), news (newspaper clipping background), blueprint (blue grid), studio (solid colour "
            "gradient background), circle (hand-drawn circle around something), brackets (corner brackets), underline "
            "(highlighter/underline on text), ring (glowing ring/halo), tear (torn paper edges), flash, slide, whip "
            "(motion blur). Return ONLY JSON: {\"counts\": {\"dark\": 0, ...}}")}]
        n = 0
        for it in items:
            for k in (1, 2, 3):
                try:
                    r = requests.get(f"https://i.ytimg.com/vi/{it['id']}/hq{k}.jpg", timeout=8)
                    if r.status_code == 200 and len(r.content) > 2000:
                        content.append({"type": "image_url", "image_url": {
                            "url": "data:image/jpeg;base64," + base64.b64encode(r.content).decode(), "detail": "low"}})
                        n += 1
                except Exception:
                    continue
        if n < 6:
            return old.get("weights") or {}
        import director as _d
        data = _d._gh_chat(content, "openai/gpt-4.1-mini", max_tokens=400, timeout=90)
        counts = (data or {}).get("counts") if isinstance(data, dict) else None
        if not isinstance(counts, dict):
            return old.get("weights") or {}
        tot = max(1, len(items))
        weights = {}
        for k in KEYS:
            try:
                c = float(counts.get(k) or 0)
            except Exception:
                c = 0.0
            weights[k] = round(max(0.6, min(2.0, 0.8 + 1.4 * c / tot)), 2)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"ts": time.time(), "weights": weights, "videos": [x["id"] for x in items]},
                                indent=1), encoding="utf-8")
        top = sorted(weights.items(), key=lambda kv: -kv[1])[:4]
        log(f"   📈 Editing trend seekha ({len(items)} viral Shorts): " + ", ".join(f"{k}×{v}" for k, v in top))
        return weights
    except Exception as e:
        log(f"   (editing trend seekhna skip: {str(e)[:80]})", show=True)
        return old.get("weights") or {}
