"""v6.6 PLAN GUARD – render se THEEK pehle aakhri pakki jaanch (Shorts + Long):

1) ZERO REPEAT: poori video me ek photo / ek clip ka ek hi hissa sirf EK baar. Duplicate mila to:
      is line ke achhe (Director 6/10+) na-lage visual -> line ke beat-prompt se nayi AI photo -> lambi clip ka 3.5s+
      door wala alag hissa -> (kuch na mile) pichhla shot thoda lamba.
2) SHORTS MAX 2 SECOND: koi bhi photo/clip 2.0s se zyada screen pe nahi (style: short_max_shot = 2.0).
      Lamba shot tukdon me – har naye tukde pe NAYA, usi line se juda visual (wahi clip ka agla second nahi).
3) Map / explainer / news card / kinetic card / aapki footage / chehra / V-Editor (user_pick) ke shot nahi chhedta.

Band: style.txt  plan_guard = nahi
"""
import math
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common import log

EXEMPT_SRC = ("kinetic", "map", "news", "tweet", "explainer", "ai explainer", "blender", "chehra", "aapki", "remotion",
              "name card", "film trailer", "doc", "safe fallback", "aapka chuna")


def _exempt(it):
    if not isinstance(it, dict):
        return True
    if it.get("whole") or it.get("face") or it.get("user_pick") or it.get("namecard"):
        return True
    src = str(it.get("src", "")).lower()
    if src.startswith(EXEMPT_SRC):
        return True
    p = str(it.get("path") or "")
    return any(x in p for x in ("doc_", "kcard_", "card_", "map_", "cmap_", "dmap_", "explain", "dexp_", "news_", "tweet_"))


def _ukey(it):
    u = str(it.get("url") or "").split("#")[0].lower()
    return u or str(it.get("path") or "")


def _dur(p):
    try:
        from common import duration
        return float(duration(p) or 0.0)
    except Exception:
        return 0.0


def _img_hash(it, cache):
    k = str(it.get("path"))
    if k in cache:
        return cache[k]
    h = None
    try:
        from PIL import Image
        from unique_guard import _dhash
        if it.get("kind") == "image" or Path(k).suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
            h = _dhash(Image.open(k).convert("RGB"))
    except Exception:
        h = None
    cache[k] = h
    return h


class _Registry:
    def __init__(self):
        self.imgs, self.hashes, self.vids, self._hc = set(), [], {}, {}

    def dup(self, it):
        k = _ukey(it)
        if it.get("kind") == "image":
            if k in self.imgs:
                return True
            h = _img_hash(it, self._hc)
            return h is not None and any(bin(h ^ x).count("1") <= 6 for x in self.hashes)
        ss = float(it.get("ss") or 0.0)
        return any(abs(ss - t) < 3.5 for t in self.vids.get(k, []))

    def add(self, it):
        k = _ukey(it)
        if it.get("kind") == "image":
            self.imgs.add(k)
            h = _img_hash(it, self._hc)
            if h is not None:
                self.hashes.append(h)
        else:
            self.vids.setdefault(k, []).append(float(it.get("ss") or 0.0))


def _line_of(n, line_start):
    ks = [k for k in line_start if k <= n]
    return line_start[max(ks)] if ks else 0


def guard(plan, line_start, sents, style, long_mode=False, pools=None, beat_prompts=None, ai_fn=None, max_ai=None):
    """plan = [(a, b, item)], line_start = {plan_index: line_index}. Return (new_plan, new_line_start, report)."""
    st = style or {}
    if str(st.get("plan_guard", "haan")).strip().lower() in ("nahi", "no", "off", "0", "band"):
        return plan, line_start, {"off": True}
    try:
        max_shot = float(st.get("short_max_shot", "2.0") if not long_mode else st.get("long_max_shot", "6.0"))
    except Exception:
        max_shot = 2.0 if not long_mode else 6.0
    max_shot = max(1.2, max_shot)
    if max_ai is None:
        try:
            max_ai = int(float(st.get("plan_guard_ai", 8 if long_mode else 6)))
        except Exception:
            max_ai = 8 if long_mode else 6
    pools = {int(k): list(v or []) for k, v in (pools or {}).items()}
    beat_prompts = beat_prompts or {}
    reg = _Registry()
    rep = {"dup_fixed": 0, "split": 0, "ai": 0, "spare": 0, "altcut": 0, "merged": 0, "long_left": 0}

    # 1) slots: har shot -> (a, b, item, line, needs_fill)
    rows = []
    for n, (a, b, it) in enumerate(plan):
        li = _line_of(n, line_start)
        new_line = n in line_start
        if _exempt(it):
            rows.append({"a": a, "b": b, "it": it, "li": li, "new": new_line, "fix": False})
            if isinstance(it, dict) and it.get("path"):
                reg.add(it)
            continue
        d = b - a
        parts = max(1, int(math.ceil((d - 0.25) / max_shot))) if d > max_shot + 0.25 else 1
        seg = d / parts
        for k in range(parts):
            rows.append({"a": a + k * seg, "b": a + (k + 1) * seg, "it": it if k == 0 else None, "li": li,
                         "new": new_line and k == 0, "fix": k > 0, "split": k > 0})
        if parts > 1:
            rep["split"] += 1
    # 2) duplicate jaanch (kram me – pehli baar wala rehta hai)
    for r in rows:
        it = r["it"]
        if it is None or not isinstance(it, dict) or _exempt(it):
            continue
        if reg.dup(it):
            r["fix"] = True; r["was"] = it; r["it"] = None; rep["dup_fixed"] += 1
        else:
            reg.add(it)
    # 3) bharo: spare pool -> AI (parallel) -> alt-cut -> merge
    need = [r for r in rows if r["fix"] and r["it"] is None]
    for r in need:
        for c in list(pools.get(r["li"], [])):
            if c.get("path") and Path(str(c["path"])).exists() and not reg.dup(c):
                pools[r["li"]].remove(c)
                r["it"] = dict(c); reg.add(r["it"]); rep["spare"] += 1
                break
    left = [r for r in need if r["it"] is None]
    if left and ai_fn is not None and max_ai > 0:
        todo = left[:max_ai]
        cnt = {}

        def _mk(r):
            li = r["li"]
            bp = [x for x in (beat_prompts.get(li) or []) if x]
            k = cnt.get(li, 0); cnt[li] = k + 1
            base = bp[k % len(bp)] if bp else str((sents[li] if li < len(sents) else {}).get("text") or "")
            view = ("close-up detail view", "wide view", "side view", "medium view")[k % 4]
            try:
                return r, ai_fn(f"{view}, {base}", li * 53 + k * 11 + 7)
            except Exception:
                return r, None
        with ThreadPoolExecutor(max_workers=2) as ex:
            for r, p in ex.map(_mk, todo):
                if p and Path(str(p)).exists():
                    it = {"kind": "image", "path": Path(str(p)), "credit": "", "src": "cloud flux (plan guard)",
                          "fullbleed": True, "score": 0.36}
                    if not reg.dup(it):
                        r["it"] = it; reg.add(it); rep["ai"] += 1
    for r in [r for r in need if r["it"] is None]:
        base = r.get("was") or next((x["it"] for x in reversed(rows[:rows.index(r)]) if x["it"] is not None
                                     and x["li"] == r["li"] and isinstance(x["it"], dict)
                                     and x["it"].get("kind") == "video"), None)
        if isinstance(base, dict) and base.get("kind") == "video" and not _exempt(base):
            D = _dur(base.get("path"))
            if D >= 9.0:
                taken = reg.vids.get(_ukey(base), [])
                for ss in [x * 0.5 for x in range(0, int((D - max_shot - 0.3) * 2) + 1)]:
                    if all(abs(ss - t) >= 3.5 for t in taken):
                        r["it"] = dict(base, ss=ss); reg.add(r["it"]); rep["altcut"] += 1
                        break
    # 4) jo phir bhi khaali – pichhle tukde me mila do
    out = []
    for r in rows:
        if r["it"] is None:
            if out:
                out[-1]["b"] = r["b"]; rep["merged"] += 1
                if out[-1]["b"] - out[-1]["a"] > max_shot + 0.3 and not _exempt(out[-1]["it"]):
                    rep["long_left"] += 1
                continue
            r["it"] = r.get("was") or {}
        out.append(r)
    new_plan, new_ls = [], {}
    seen_line = set()
    for r in out:
        if r["li"] not in seen_line:
            new_ls[len(new_plan)] = r["li"]; seen_line.add(r["li"])
        new_plan.append((round(r["a"], 3), round(r["b"], 3), r["it"]))
    # line_start me jo line pehle thi par ab koi shot nahi (merge) – unhe bhi rakho jahan tak ho sake
    log(f"   🛡 plan guard: {rep['dup_fixed']} repeat hataye, {rep['split']} lambe shot tode (max {max_shot:.1f}s) – "
        f"bhare: {rep['spare']} spare asli, {rep['ai']} nayi AI, {rep['altcut']} alag hissa; "
        f"{rep['merged']} jod{', ' + str(rep['long_left']) + ' lambe reh gaye' if rep['long_left'] else ''}")
    return new_plan, new_ls, rep
