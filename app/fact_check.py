"""v7.0 FACT CHECK – script ki har tathya-wali line Google Search (Gemini grounding) se jaanch.

Kyun: Auto-Pilot doosri viral video dekh ke script likhta hai; galat saal / number / naam se channel ki saakh aur
YouTube strike ka khatra. Ye step:
  * sirf SAAF galat tathya theek karta hai (saal, number, naam, jagah) – likhne ka andaaz, hook, length waise hi
  * har sudhaar ka source (URL) log + Telegram report me
  * kuch bhi shaky ho / Gemini na mile -> script bilkul waisi hi (video kabhi rukti nahi)
style.txt: fact_check = haan / nahi
"""
import json
import re

from common import log

SOURCES = []          # [{"line": i, "url": ..., "title": ...}] – baad me news-clipping / description ke liye
REPORT = []

_PROMPT = """You are a strict fact-checker for a Hindi documentary narration. Use Google Search.
Check ONLY concrete factual claims (years, dates, numbers, money, names, places, records, 'first/biggest' claims).
Ignore opinions, hooks, rhetorical questions and the subscribe line.
For a line with a CLEARLY WRONG fact (contradicted by reliable sources), return a corrected version of the SAME Hindi
line: change only the wrong fact, keep every other word, tone and length; numbers/years in English digits.
Do NOT rewrite correct or unverifiable lines.
Return ONLY JSON: {{"fixes": [{{"i": <line number>, "wrong": "...", "correct": "...", "line": "<corrected Hindi line>",
"source": "<url>"}}], "sources": [{{"i": <line number>, "url": "...", "title": "..."}}]}}

Lines:
{lines}"""


def check(lines, keys, style=None):
    """lines -> (new_lines, n_fixed). Kabhi exception nahi."""
    SOURCES.clear(); REPORT.clear()
    key = (keys or {}).get("GEMINI") or ""
    if not key or not lines:
        return lines, 0
    try:
        import ai
        rows = "\n".join(f"{k + 1}. {ln}" for k, ln in enumerate(lines))
        txt = ai.ask(key, [_PROMPT.format(lines=rows)], json_mode=True, search=True, temperature=0.1, timeout=90,
                     budget=120)
        r = ai.parse_json(txt) if txt else None
    except Exception as e:
        log(f"   (fact check skip: {str(e)[:80]})", show=False)
        return lines, 0
    if not isinstance(r, dict):
        log("   (fact check: jawab nahi mila – script waisi hi)", show=False)
        return lines, 0
    out = list(lines); n = 0
    for f in r.get("fixes") or []:
        try:
            i = int(f.get("i")) - 1
        except Exception:
            continue
        new = str(f.get("line") or "").strip()
        if not (0 <= i < len(out)) or not new or not re.search(r"[ऀ-ॿ]", new):
            continue
        old = out[i]
        ow, nw = len(old.split()), len(new.split())
        if nw < ow * 0.6 or nw > ow * 1.5:                 # poori line badal di – bharosa nahi
            continue
        out[i] = new; n += 1
        REPORT.append({"line": i + 1, "wrong": f.get("wrong"), "correct": f.get("correct"), "source": f.get("source")})
        log(f"   ✅ FACT FIX line {i + 1}: {str(f.get('wrong'))[:40]} -> {str(f.get('correct'))[:40]} ({str(f.get('source'))[:60]})")
    for s in r.get("sources") or []:
        if isinstance(s, dict) and str(s.get("url", "")).startswith("http"):
            SOURCES.append({"line": s.get("i"), "url": s["url"], "title": str(s.get("title") or "")[:120]})
    log(f"   🔎 Fact check: {n} galat tathya theek, {len(SOURCES)} source mile")
    try:
        from common import TOOL
        (TOOL / "temp").mkdir(exist_ok=True)
        (TOOL / "temp" / "fact_check.json").write_text(json.dumps({"fixes": REPORT, "sources": SOURCES},
                                                                  ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass
    return out, n
