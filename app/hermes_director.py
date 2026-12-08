"""v9.9 HERMES SCENE DIRECTOR (OpenMontage + Hermes style inside VG-VideoTool).

Runs natively inside VG-VideoTool (GitHub Actions / Kaggle / Local) using
the multi-API failover pool (`free_llm_pool.py`) — zero Lightning AI dependency.
Responsibilities:
  1. Enhances weak/generic visual queries per Hindi line into concrete documentary queries.
  2. Suggests beat-level pacing/transition (`whoosh`, `cut`, `flash`) and board type (`skia`, `3d_route`, `stamp`).
  3. Never fails silently — falls back cleanly to existing queries on error.

style.txt toggle: hermes_director = haan (default) | nahi
"""
import json
import re

from common import log


def enabled(style=None):
    v = str((style or {}).get("hermes_director", "haan")).strip().lower()
    return v not in ("nahi", "no", "false", "0", "off")


def refine_scene_beat(line_hi, raw_query="", is_long=True, keys=None, style=None):
    """Return refined visual plan dict: {'query': str, 'sfx': str, 'board': str}."""
    base_q = str(raw_query or "").strip()
    out = {"query": base_q, "sfx": "cut", "board": "none"}
    if not enabled(style) or not line_hi:
        return out

    # Fast deterministic cue detection first (0 API cost)
    txt = str(line_hi)
    if re.search(r"(किमी|km|किलोमीटर|रास्ता|सीमा|बॉर्डर)", txt, re.I):
        out["board"] = "route_map"
        out["sfx"] = "whoosh"
    elif re.search(r"(दिवालिया|स्कैम|घोटाला|इनवैलिड|बैन|इतिहास|रिकॉर्ड|scam|invalid|banned|record|crisis)", txt, re.I):
        out["board"] = "skia" if is_long else "stamp"
        out["sfx"] = "whoosh"

    # Optional multi-API query refinement only if raw_query is very short/generic
    if len(base_q.split()) <= 2:
        try:
            import free_llm_pool
            prompt = (
                "Convert this Hindi documentary line into a concrete 4-6 word English visual search query "
                "(no camera words like zoom/pan/4k). Return ONLY JSON: {\"query\": \"...\", \"sfx\": \"cut|whoosh\"}.\n"
                f"Line: {txt[:160]}\nCurrent query: {base_q}"
            )
            ans = free_llm_pool.ask_text_pool(prompt, keys=keys, style=style, timeout=12, max_tokens=80)
            if ans:
                m = re.search(r"\{[\s\S]*\}", ans)
                if m:
                    obj = json.loads(m.group(0))
                    if obj.get("query"):
                        out["query"] = str(obj["query"]).strip()[:80]
                    if obj.get("sfx") in ("cut", "whoosh", "flash"):
                        out["sfx"] = obj["sfx"]
        except Exception as e:
            log(f"  hermes_director refine fallback: {str(e)[:60]}", show=True)

    return out
