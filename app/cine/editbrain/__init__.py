"""v8.0 EDITOR BRAIN — visuals aa jaane ke baad tool ek EDITOR ki tarah sochta hai.

Kaam ka kram (har video):
  1) look chuno (duniya + rang + font + label/nishaan style + grade + entry) — pichhli 15 videos yaad, dohraav nahi
  2) har line ka MATLAB (ek AI call: GitHub Models muft -> Gemini -> niyam): tulna / saal / ank / insaan / saboot ...
  3) har shot: photo ke andar subject dhoondho (chehra / CLIP / saliency), bolte shabd ka time dhoondho
  4) matlab + subject + pichhla move dekh kar move chuno (focus_push / spotlight / mark / cutout_pop / print /
     collage / compare / year / counter) — har 'number' seed se, koi fixed layout nahi
  5) jhatke wali line -> Pixabay green screen (dhuaan/dhamaka/aag...) khud laao, hara hatao, lagao
  6) shot frame-by-frame bano; fail ho to purana render (video kabhi nahi rukti)
  7) critic: bani hui shots ki tasveer dekh kar kharab/bheed wali shot purane tareeke se dobara

style.txt switches (sab default haan):
  edit_brain = haan | nahi            (poora system)
  edit_brain_ratio = 0.75             (kitne shots edit honge; baaki saaf footage — rhythm ke liye)
  edit_brain_greenscreen = haan       (Pixabay green screen dhuaan/dhamaka)
  edit_brain_cutout = haan            (insaan ko photo se alag karna)
  edit_brain_critic = haan            (bani shots ki jaanch)
  edit_brain_captions = haan          (har video caption font/rang badle)
  edit_brain_trends = haan            (hafte me ek baar viral Shorts dekh kar editing ka zor badlo)
  explain_card = haan                 (AI photo bhi na bane to matlab samjhane wala card)
"""
import json
import random
import re
import time
import traceback
from pathlib import Path

from . import looks as LK
from . import planner as PL

_CTA = re.compile(r"(सब्सक्राइब|subscribe|फॉलो|follow|अगली\s*वीडियो|लाइक|कमेंट|शेयर\s*कर)", re.I)
_NORM = re.compile(r"[\s,.!?।'\"“”‘’()\-:;]+")


def _yes(v):
    return str(v or "").strip().lower() in ("haan", "han", "ha", "yes", "y", "1", "true", "on", "chalu")


def _old_photo(path, src=""):
    """v9.1: purani / archive photo? (black-white / sepia rang, ya Wikimedia ki purani file) -> uspar effect nahi."""
    try:
        if re.search(r"archive|archival|wikimedia|wikipedia|commons|openverse|flickr", str(src or ""), re.I):
            from PIL import Image, ImageStat
            with Image.open(str(path)) as im:
                im = im.convert("RGB").resize((96, 96))
                r, g, b = ImageStat.Stat(im).mean
                hsv = im.convert("HSV")
                sat = ImageStat.Stat(hsv).mean[1]
            return sat < 38 or (r > g > b and sat < 70)          # black-white ya halka bhura (sepia)
    except Exception:
        return False
    return False


def _norm(w):
    return _NORM.sub("", str(w or "")).lower()


class Session:
    def __init__(self, sents, eng, style, keys, work, W, H, fps, topic="", title="", category="", tool_root=None,
                 log=None):
        self.log = log or (lambda m, show=True: print(m))
        self.style = style or {}
        self.on = _yes(self.style.get("edit_brain", "haan"))
        self.sents, self.eng = sents, list(eng or [])
        self.keys = keys or {}
        self.work = Path(work)
        self.W, self.H, self.fps = W, H, fps
        self.topic, self.title = topic, title
        self.category = str(category or "").lower()
        self.fx_last = -99.0                    # v8.3.2: FX library – ~har 3-4 EB shot me ek, bheed nahi
        self.tool_root = Path(tool_root) if tool_root else Path(__file__).resolve().parents[3]
        seed_src = f"{title}|{len(sents)}|{time.strftime('%Y%m%d%H')}"
        self.seed = abs(hash(seed_src)) % (10 ** 8)
        self.rng = random.Random(self.seed)
        self.ratio = 0.75
        try:
            self.ratio = max(0.0, min(1.0, float(str(self.style.get("edit_brain_ratio", "0.75")).split()[0])))
        except Exception:
            pass
        self.mem = LK.load_memory(self.tool_root)
        hindi_caps = str(self.style.get("caption_lipi", "hinglish")).lower() == "hindi"
        _lock = self._json_style("_eb_look_lock")           # v8.3: V-Editor re-render -> wahi look (wahi seed)
        if isinstance(_lock, dict) and _lock.get("world"):
            self.look = LK.pick(category or topic, self.seed, {"looks": []}, {}, hindi_caps)   # kami wali keys bharo
            self.look.update({k: v for k, v in _lock.items() if v not in (None, "")})
            try:
                self.seed = int(_lock.get("seed") or self.seed)
                self.rng = random.Random(self.seed)
            except Exception:
                pass
        else:
            self.look = LK.pick(category or topic, self.seed, self.mem, self._trend_weights(), hindi_caps)
            _pref = self._json_style("_eb_look_pref")     # v8.3: 'aage bhi yahi' wali pasand (world/grade/...)
            if isinstance(_pref, dict):
                for _k, _v in _pref.items():
                    if _k in ("world", "palette", "grade", "tag_style", "mark", "entry", "big_font", "tag_font") and _v:
                        self.look[_k] = _v
        self.moves_lock = {}
        self.line_moves = {}
        self.line_specs = {}                                        # v8.3.2: V-Editor ko dikhane ke liye
        self.shot_over = {}
        _so = self._json_style("_eb_shot_over")
        if isinstance(_so, dict):
            for _k, _v in _so.items():
                try:
                    self.shot_over[int(_k)] = dict(_v)
                except Exception:
                    pass
        _mv = self._json_style("_eb_moves")
        if isinstance(_mv, dict):
            for _k, _v in _mv.items():
                try:
                    self.moves_lock[int(_k)] = str(_v)
                except Exception:
                    pass
        self.lplan = []
        self.plan_src = "off"
        self.line_shots = {}
        self.assigned = {}
        self.moves_used = []
        self.last_moves = []
        self.plain_run = 0
        self.eb_run = 0
        self.last_gs_t = -99.0
        self.label_done = set()
        self.year_done = set()
        self.num_done = set()
        self.fail = 0
        self.ok = 0
        self.prepared = False

    # ------------------------------------------------------------ setup
    def _json_style(self, key):
        v = self.style.get(key)
        if not v:
            return None
        if isinstance(v, (dict, list)):
            return v
        try:
            return json.loads(v)
        except Exception:
            return None

    def look_for_project(self):
        """V-Editor project me rakhne ke liye (re-render me wahi look)."""
        d = {k: v for k, v in (self.look or {}).items() if isinstance(v, (str, int, float))}
        d["seed"] = self.seed
        return d

    def _trend_weights(self):
        if not self.on or not _yes(self.style.get("edit_brain_trends", "haan")):
            return {}
        try:
            from . import trends
            return trends.maybe_update(self.tool_root, self.log) or {}
        except Exception:
            return {}

    def caption_overrides(self):
        """style me caption font/rang (har video alag) — render.write_ass padhta hai."""
        if not (self.on and _yes(self.style.get("edit_brain_captions", "haan"))):
            return {}
        out = {"_eb_capfont": self.look.get("cap_font"), "caption_rang": self.look.get("cap_color", "peela")}
        if self.style.get("_cap_lock_font") and self.style.get("_eb_capfont"):       # v8.3: aapki pakki pasand
            out["_eb_capfont"] = self.style["_eb_capfont"]
        if self.style.get("_cap_lock_color") and self.style.get("caption_rang"):
            out["caption_rang"] = self.style["caption_rang"]
        self.look["cap_font"], self.look["cap_color"] = out["_eb_capfont"], out["caption_rang"]
        return out

    def begin_round(self):
        """QC ka har round same faisle de (naya random nahi) — per-round state reset."""
        self.rng = random.Random(self.seed)
        self.assigned = {}
        self.moves_used = []
        self.last_moves = []
        self.plain_run = 0
        self.eb_run = 0
        self.last_gs_t = -99.0
        self.label_done = set()
        self.year_done = set()
        self.num_done = set()
        self.line_lock = {}

    def prepare(self, plan, line_start):
        """Shots ki list dekh kar har line ke shots gino + line ka matlab (AI) ek baar."""
        if not self.on:
            return
        self.begin_round()
        try:
            self.line_shots = {}
            cur = 0
            for n in range(len(plan)):
                if n in line_start:
                    cur = line_start[n]
                self.line_shots.setdefault(cur, []).append(n)
            if not self.prepared:
                lines = [str(s.get("script") or s.get("text") or "") for s in self.sents]
                beats = self._beats()
                who = self._who()
                self.lplan, self.plan_src = PL.plan(lines, self.eng, beats, who, self.keys, self.log)
                self.prepared = True
                self.log(f"   🎬 Editor Brain: look = {self.look['world']} • {self.look['palette']} • "
                         f"{self.look['grade']} • label {self.look['tag_style']} • nishaan {self.look['mark']} • "
                         f"entry {self.look['entry']} (line ka matlab: {self.plan_src})")
        except Exception as e:
            self.log(f"   ⚠️ Editor Brain prepare fail (purani editing chalegi): {str(e)[:120]}", show=True)
            self.on = False

    def _beats(self):
        try:
            import sys
            d = sys.modules.get("director")
            if d is None:
                import director as d
            return {i: list(v or []) for i, v in (d.STATE.get("beats") or {}).items()}
        except Exception:
            return {}

    def _who(self):
        try:
            import sources
            return dict(getattr(sources, "WHO", {}) or {})
        except Exception:
            return {}

    # ------------------------------------------------------------ per shot
    def _focus_time(self, li, t0, dur, cands):
        words = (self.sents[li].get("words") if 0 <= li < len(self.sents) else None) or []
        keys_ = [_norm(c) for c in cands if _norm(c)]
        best = None
        for w in words:
            ws = float(w.get("start") or 0)
            if ws < t0 - 0.15 or ws > t0 + dur - 0.3:
                continue
            nw = _norm(w.get("w"))
            if not nw:
                continue
            for k in keys_:
                if nw == k or (len(k) >= 3 and (k in nw or nw in k)):
                    best = ws if best is None else min(best, ws)
        if best is not None:
            return max(0.12, best - t0)
        return None

    def _choose(self, lp, k, m, kind, person, n, new_line, li):
        ty = (lp or {}).get("type", "explain")
        r = self.rng
        recent = self.last_moves[-4:]
        img = kind == "image"

        pro = _yes(self.style.get("edit_brain_pro", "haan"))       # v8.3: AE/CapCut wale naye moves

        _hook_line = (li == 0)                                      # v8.3.2: pehli line par upar hook-title hai

        def ok(mv):
            if _hook_line and mv in ("year", "counter"):
                return False
            if not img and mv in ("cutout_pop", "collage", "compare", "text_behind", "print"):  # v8.9: video pe polaroid card band
                return False
            if img and mv in ("freeze_frame", "speed_ramp"):
                return False
            if mv in ("freeze_frame", "speed_ramp", "text_behind") and not pro:
                return False
            if mv == "text_behind" and not ((lp or {}).get("label") or (lp or {}).get("year")):
                return False
            if mv == "cutout_pop" and not _yes(self.style.get("edit_brain_cutout", "nahi")):  # v8.9: rough white outline cutout default band
                return False
            if recent and recent[-1] == mv and mv not in ("collage",):
                return False
            if recent.count(mv) >= 2 and mv not in ("collage",):
                return False
            return True

        prefs = []
        if ty == "list" and m >= 3 and img and self._line_all_images(li):
            return "collage"
        if ty == "compare" and k >= 1 and img and self._prev_image(li, n):
            return "compare"
        if ty == "person_intro":
            if not img:
                prefs = ["freeze_frame", "focus_push", "spotlight"]
            elif person:
                prefs = r.sample(["cutout_pop", "text_behind"], 2) + ["spotlight", "focus_push"]
            else:
                prefs = ["focus_push", "mark"]
        elif ty == "time_jump":
            prefs = ["year", "print", "focus_push"] if k == 0 else ["print", "focus_push"]
        elif ty == "number":
            prefs = ["counter", "mark", "focus_push"] if k == 0 else ["focus_push", "print"]
        elif ty == "proof":
            prefs = ["print", "mark", "spotlight"]
        elif ty == "impact":
            prefs = (["speed_ramp", "freeze_frame", "focus_push"] if not img else ["spotlight", "focus_push", "cutout_pop"])
        elif ty == "place":
            prefs = (["text_behind", "mark", "focus_push", "print"] if r.random() < 0.4 else ["mark", "focus_push", "print"])
        elif ty == "cause_effect":
            prefs = ["mark", "spotlight", "print"]
        elif ty == "compare":
            prefs = ["mark", "focus_push", "print"]
        elif ty == "list":
            prefs = ["print", "mark", "focus_push"]
        else:
            prefs = r.sample(["focus_push", "print", "spotlight", "mark", "focus_push", "cutout_pop" if person else "print"], 6)
            if not img and r.random() < 0.3:
                prefs = ["speed_ramp"] + prefs
        for mv in prefs:
            if ok(mv):
                return mv
        for mv in r.sample(["focus_push", "spotlight", "mark", "print"], 4):
            if ok(mv):
                return mv
        return "focus_push"

    def _line_all_images(self, li):
        return all(self.assigned.get(("kind", x), "image") == "image" for x in self.line_shots.get(li, []))

    def _prev_image(self, li, n):
        shots = self.line_shots.get(li, [])
        prev = [x for x in shots if x < n]
        if not prev:
            return None
        p = self.assigned.get(("path", prev[-1]))
        return p if p and self.assigned.get(("kind", prev[-1])) == "image" else None

    def assign(self, n, it, li, t0, dur, new_line, effects):
        """Shot ko edit-plan do (it['eb']) — ya waise hi chhod do. Kabhi exception bahar nahi."""
        if not self.on or not isinstance(it, dict):
            return it
        try:
            return self._assign(n, it, li, t0, dur, new_line, effects)
        except Exception as e:
            self.log(f"   (editbrain assign skip shot {n+1}: {str(e)[:80]})", show=True)
            return it

    def _assign(self, n, it, li, t0, dur, new_line, effects):
        kind = it.get("kind")
        path = it.get("path")
        self.assigned[("kind", n)] = kind
        self.assigned[("path", n)] = path
        if kind not in ("image", "video") or not path or not Path(str(path)).exists():
            self.plain_run += 1; self.eb_run = 0
            return it
        src = str(it.get("src", ""))
        if (it.get("hero") or it.get("pro_comp") or it.get("ov") or it.get("green") or it.get("face")
                or it.get("blender") or src.startswith(("kinetic", "text card", "card", "explain card"))
                or (it.get("whole") and _yes(self.style.get("graphic_saaf", "haan")))      # v8.4.1: map/chart/explainer pe tag-counter nahi
                or re.search(r"^(map|mograph|ai explainer|explainer|route|chart)", src.lower())
                or re.search(r"(explain_card|fix_card|news_|doc_card|mg_|route_|explain_|fxmap_|map_)", str(path)) or dur < 1.0):   # v8.3.2: akhbaar card par dobara nishaan nahi
            self.plain_run += 1; self.eb_run = 0
            return it
        if 0 <= li < len(self.sents) and li == len(self.sents) - 1 and _CTA.search(
                str(self.sents[li].get("script") or self.sents[li].get("text") or "")):
            return it
        locked = self.line_lock.get(li)
        _user_mv = self.moves_lock.get(li)                # v8.3: V-Editor me aapne effect chuna
        if not _user_mv and not locked and _yes(self.style.get("edit_zaroorat_par", "haan")):
            # v9.1: editing SIRF zaroorat par. Saal / ank / pehli baar naam / tulna / saboot ho tabhi effect;
            # warna saaf shot (sirf halka zoom). Purani / archive / black-white photo par kabhi effect nahi.
            _lp0 = self.lplan[li] if 0 <= li < len(self.lplan) else {}
            _need = bool(_lp0.get("year") or _lp0.get("number") or _lp0.get("label") or _lp0.get("impact")
                         or _lp0.get("type") in ("compare", "proof", "impact", "person_intro", "time_jump", "number"))
            if not _need or (kind == "image" and _old_photo(path, src)):
                self.plain_run += 1; self.eb_run = 0
                return it
        if _user_mv == "plain":
            self.plain_run += 1; self.eb_run = 0
            return it
        if _user_mv and not locked:
            locked = _user_mv
        if not locked and not self.shot_over.get(li) and (self.eb_run >= 4 or (self.plain_run == 0 and self.rng.random() > self.ratio)):
            self.plain_run += 1; self.eb_run = 0
            return it
        lp = self.lplan[li] if 0 <= li < len(self.lplan) else {"type": "explain"}
        shots = self.line_shots.get(li, [n])
        k = shots.index(n) if n in shots else 0
        m = len(shots)
        beats = self._beats().get(li) or []
        bj = it.get("beat", k)
        b = beats[bj] if isinstance(bj, int) and 0 <= bj < len(beats) else (beats[k] if k < len(beats) else {})
        subject = str(b.get("show") or it.get("label") or it.get("entity") or "")[:90]
        who = str(self._who().get(li) or "")
        from . import locate as L
        person = L.looks_like_person(subject, who)
        if locked and (kind == "image" or locked in ("focus_push", "spotlight", "mark", "year", "counter", "freeze_frame",
                                                    "speed_ramp", "text_behind")):
            mv = locked
            if kind != "image" and mv in ("cutout_pop", "collage", "compare", "print"):
                mv = "focus_push"
        else:
            mv = self._choose(lp, k, m, kind, person, n, new_line, li)
        if mv == "collage":
            self.line_lock[li] = "collage"
        cands = [b.get("phrase", "")] + list(lp.get("focus") or [])
        if lp.get("year"):
            cands.append(lp["year"])
        if isinstance(lp.get("number"), dict):
            _v = lp["number"].get("to")
            try:
                cands.append(str(int(_v)) if float(_v) == int(float(_v)) else str(_v))
            except Exception:
                pass
        ft = self._focus_time(li, t0, dur, cands)
        if ft is None:
            ft = dur * (0.32 if new_line else 0.22)
        spec = {
            "move": mv, "kind": kind, "path": str(path), "ss": it.get("ss"), "subject": subject, "who": who,
            "focus_t": ft, "seed": self.seed + n * 7919, "line_seed": self.seed + li * 104729,
            "type": lp.get("type"),
        }
        try:                                           # v8.3.2: FX (glow/VHS/god rays/focus pull ...) – switch edit_fx
            if _yes(self.style.get("edit_fx", "nahi")) and t0 - self.fx_last > 10.0 and self.rng.random() < 0.30:
                from . import fxlib as _FXL
                spec["fx"] = _FXL.auto_pick(self.category or self.look.get("world"), self.rng, mv)
                self.fx_last = t0
        except Exception:
            pass
        if mv == "text_behind" and not _yes(self.style.get("allow_text_behind", "nahi")):
            mv = "focus_push"                         # v8.7: photo ke peeche bada naam (bhadda) default band
            spec["move"] = mv                         # v8.9 FIX: pehle sirf mv badalta tha, spec me text_behind reh jaata tha
            if self.line_lock.get(li) == "text_behind":
                self.line_lock.pop(li, None)
        if mv == "text_behind":                       # v8.3: bada shabd insaan ke peechhe (label dobara nahi)
            spec["big_word"] = str(lp.get("label") or lp.get("year") or "").strip()[:16]
            self.label_done.add(li)
        if mv == "freeze_frame" and effects is not None:
            effects.append((t0 + ft, "sfx", ("click", 0.36)))
        # label: line me ek baar + v8.5 Shorts me max 3 mukhya jagahon par hi (har line pe nahi!)
        _max_tags = int(float(self.style.get("max_tags_short") or (3 if self.H > self.W else 6)))
        lab = str(lp.get("label") or "").strip()
        try:                                          # v8.9: "PM MODI" sirf Modi ki verified photo par; naam dobara nahi
            import v89_guard as _v89
            if lab and not _v89.label_ok(lab, it, who, self.style):
                lab = ""
        except Exception:
            pass
        _hook_block = (li == 0 or t0 < 3.2) and _yes(self.style.get("hook_no_overlap", "haan"))
        if lab and not _hook_block and li not in self.label_done and len(self.label_done) < _max_tags and mv not in ("year", "counter", "compare"):
            spec["label"] = lab
            self.label_done.add(li)
            try:
                import v89_guard as _v89m
                _v89m.mark_name(lab)                    # v8.9: ek naam poori video me ek hi baar
            except Exception:
                pass
        _one_txt = _yes(self.style.get("ek_frame_ek_text", "haan"))      # v8.4.1: caption ke alawa ek frame me ek hi text
        if lp.get("year") and li not in self.year_done and (mv == "year" or lp.get("type") == "time_jump"):
            if _one_txt and spec.get("label") and mv != "year":
                self.year_done.add(li)                                  # saal caption me bola ja chuka – tag hi kaafi
            else:
                spec["year"] = lp["year"]; spec["show_year"] = True
                self.year_done.add(li)
                if _one_txt and mv == "year":
                    spec.pop("label", None); self.label_done.discard(li)
        if lp.get("number") and li not in self.num_done and mv == "counter":
            spec["number"] = lp["number"]
            self.num_done.add(li)
        if mv == "counter" and not spec.get("number"):
            spec["move"] = mv = "mark"
        if mv == "year" and not spec.get("year"):
            spec["move"] = mv = "print"
        if mv == "compare":
            _real_cmp = lp.get("type") == "compare"
            if _yes(self.style.get("vs_sirf_tulna", "haan")):
                try:
                    import pro_composer as _pcv
                    _real_cmp = bool(_pcv._is_compare_line(txt, self.style))
                except Exception:
                    pass
            if _real_cmp:
                spec["stack"] = [self._prev_image(li, n)]
                spec["vs"] = True
            else:
                spec["move"] = mv = "push"
        if mv == "collage":
            prev = [self.assigned.get(("path", x)) for x in shots if x < n]
            spec["stack"] = [p for p in prev if p]
            spec["stack_total"] = m
        if mv == "spotlight" and lp.get("type") in ("proof", "cause_effect") and self.rng.random() < 0.5:
            spec["mark"] = True
        # entry
        if mv == "collage" and k > 0:
            spec["no_entry"] = True
        elif not new_line:
            spec["entry"] = self.rng.choice(["none", "none", "drop", "whip"])
        elif self.rng.random() < 0.3:
            spec["entry"] = self.rng.choice(LK.ENTRIES)
        # impact (green screen) — sirf sach me dramatic line, ~12s me ek baar
        imp = lp.get("impact") or "none"
        _lt = (str(self.sents[li].get("script") or self.sents[li].get("text") or "") if 0 <= li < len(self.sents) else "") + \
            " " + (self.eng[li] if 0 <= li < len(self.eng) else "")
        if imp == "fire" and not re.search(r"(आग|जला|जली|जले|जलकर|जलती|लपट|fire|burn|blaze|flame)", _lt, re.I):
            imp = "none"                                         # v8.4.1: "kaata gaya" pe nakli aag nahi
        elif imp in ("explosion",) and not re.search(r"(धमाका|विस्फोट|बम|blast|explosion|bomb)", _lt, re.I):
            imp = "smoke" if re.search(r"(युद्ध|जंग|हमला|war|attack)", _lt, re.I) else "none"
        if (imp != "none" and int(lp.get("intensity", 1)) >= 1 and k == 0 and t0 - self.last_gs_t > 12
                and _yes(self.style.get("edit_brain_greenscreen", "haan"))):
            try:
                from . import gsfx
                paths = gsfx.ensure(self.tool_root, imp, self.keys.get("PIXABAY"), self.log)
                gp = gsfx.pick(paths, spec["seed"])
                if gp:
                    spec["impact"] = imp; spec["gs_path"] = gp; spec["shake"] = True
                    self.last_gs_t = t0
            except Exception as e:
                self.log(f"   (green screen skip: {str(e)[:60]})", show=True)
        if lp.get("type") == "impact" and int(lp.get("intensity", 1)) >= 2:
            spec["shake"] = True
        # SFX — bheed nahi: aas-paas pehle se awaaz ho to nahi
        self._sfx(effects, t0, ft, spec, new_line)
        if re.search(r"(youtube|youtu\.be|\byt\b|news|wion|ndtv|aaj ?tak|\bani\b|theprint|hindustan|zee|abp|india ?today|"
                     r"times ?now|republic|bbc|reuters|lallantop)", (src + " " + str(it.get("url") or "")).lower()):
            spec["wm_crop"] = True                                  # v8.3.2: news logo wale kone kaato
        _ov = self.shot_over.get(li) or {}                          # v8.3.2: V-Editor (keyframe / speed / text)
        if _ov:
            for _k in ("zoom_from", "zoom_to", "ease", "pan_x", "pan_y", "speed", "no_zoom"):
                if _ov.get(_k) not in (None, ""):
                    spec["kf_" + _k if _k not in ("speed",) else "speed"] = _ov[_k]
            if "label" in _ov:
                if str(_ov.get("label") or "").strip():
                    spec["label"] = str(_ov["label"]).strip()[:28]
                else:
                    spec.pop("label", None)
            if _ov.get("year") is not None:
                if str(_ov["year"]).strip():
                    spec["year"] = str(_ov["year"]).strip()[:12]; spec["show_year"] = True
                else:
                    spec.pop("year", None); spec.pop("show_year", None)
            for _k in ("tag_color", "tag_font", "tag_style"):
                if _ov.get(_k):
                    spec[_k] = _ov[_k]
            if "fx" in _ov:                                       # V-Editor: "" = koi FX nahi
                if _ov.get("fx"):
                    spec["fx"] = str(_ov["fx"])
                else:
                    spec.pop("fx", None)
        it = dict(it, eb=spec)
        try:
            self.line_moves.setdefault(int(li), mv)       # v8.3: V-Editor me dikhane ke liye
            self.line_specs.setdefault(int(li), {k_: spec.get(k_) for k_ in ("label", "year", "move") if spec.get(k_)})
        except Exception:
            pass
        self.moves_used.append(mv)
        self.last_moves.append(mv)
        self.eb_run += 1; self.plain_run = 0
        return it

    def _sfx(self, effects, t0, ft, spec, new_line):
        if effects is None:
            return

        def free(t):
            return not any(abs(float(e[0]) - t) < 0.7 for e in effects if isinstance(e, (list, tuple)) and e)
        e = spec.get("entry") or (self.look.get("entry") if new_line else "none")
        if new_line and not spec.get("no_entry"):
            snd = {"tear": "paper", "slide": "whoosh", "whip": "whoosh", "flash": "flash", "drop": "whoosh"}.get(e)
            if snd and free(t0):
                effects.append((t0 + 0.02, "sfx", (snd, 0.38)))
        tf = t0 + ft
        mv = spec["move"]
        snd = None
        if spec.get("impact"):
            snd, g = "boom", 0.5
        elif mv == "year":
            snd, g = "impact", 0.42
        elif mv == "counter":
            snd, g = ("cash" if str((spec.get("number") or {}).get("prefix")) in ("₹", "$") else "typing"), 0.34
        elif spec.get("label"):
            snd, g = "pop", 0.32
        elif mv in ("mark",) or spec.get("mark"):
            snd, g = "click", 0.3
        elif mv == "cutout_pop":
            snd, g = "whoosh", 0.3
        if snd and free(tf):
            effects.append((tf, "sfx", (snd, g)))

    # ------------------------------------------------------------ render
    def render(self, it, dur, out, style, n, enc_args, extra_vf=""):
        spec = (it or {}).get("eb")
        if not spec or not self.on:
            return None
        try:
            from .shot import Shot
            s = Shot(spec, self.W, self.H, self.fps, dur, self.look, out, enc_args, extra_vf, self.log,
                     self.tool_root, self.keys.get("PIXABAY", ""))
            r = s.render()
            if r and Path(r).exists() and Path(r).stat().st_size > 2000:
                self.ok += 1
                return r
        except Exception as e:
            self.fail += 1
            self.log(f"   ⚠️ Editor Brain shot {n+1} ({spec.get('move')}) fail -> purana render: {str(e)[:120]}", show=True)
            if self.fail <= 2:
                self.log(traceback.format_exc()[-600:], show=False)
        return None

    # ------------------------------------------------------------ critic
    def critic(self, jobs, log_prefix="   "):
        """Bani shots ki beech wali tasveer: khaali/kaali/bheed wali shot -> list (dobara purane tareeke se)."""
        bad = []
        if not (self.on and _yes(self.style.get("edit_brain_critic", "haan"))):
            return bad
        try:
            import subprocess
            import numpy as np
            import cv2
            thumbs = []
            for job in jobs:
                n_, it_, d_, out_ = job[0], job[1], job[2], job[3]
                if not (isinstance(it_, dict) and it_.get("eb")) or not Path(out_).exists():
                    continue
                r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{max(0.1, d_ * 0.6):.2f}", "-i",
                                    str(out_), "-frames:v", "1", "-vf", "scale=240:-2", "-f", "image2pipe",
                                    "-vcodec", "png", "-"], capture_output=True, timeout=30)
                img = cv2.imdecode(np.frombuffer(r.stdout or b"", np.uint8), cv2.IMREAD_COLOR) if r.stdout else None
                if img is None:
                    bad.append(n_); continue
                g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                if g.mean() < 14 or g.std() < 9:
                    bad.append(n_); continue
                thumbs.append((n_, img, it_["eb"].get("move")))
            bad += self._llm_critic(thumbs)
            if bad:
                self.log(f"{log_prefix}🧐 Editor critic: {len(bad)} shot kamzor -> purane tareeke se dobara: "
                         f"{', '.join(str(b + 1) for b in sorted(set(bad))[:12])}")
        except Exception as e:
            self.log(f"{log_prefix}(editor critic skip: {str(e)[:80]})", show=True)
        return sorted(set(bad))

    def _llm_critic(self, thumbs):
        if len(thumbs) < 3:
            return []
        try:
            import base64
            import cv2
            import director as _d
            content = [{"type": "text", "text": (
                "You are a strict YouTube Shorts editor. Each image is one edited shot (numbered). Flag ONLY shots that "
                "are clearly BROKEN: unreadable/garbled text, label covering a face, subject cut off badly, messy "
                "overlapping cards, blank/ugly frame. Normal good shots must NOT be flagged. "
                "Return ONLY JSON: {\"bad\": [shot numbers]}")}]
            for n_, img, mv in thumbs[:24]:
                ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 70])
                content.append({"type": "text", "text": f"shot {n_ + 1} ({mv})"})
                content.append({"type": "image_url", "image_url": {
                    "url": "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode(), "detail": "low"}})
            for mdl in ("openai/gpt-4.1-mini", "openai/gpt-4.1"):
                data = _d._gh_chat(content, mdl, max_tokens=300, timeout=90)
                if isinstance(data, dict) and isinstance(data.get("bad"), list):
                    valid = {t[0] for t in thumbs}
                    out = []
                    for x in data["bad"]:
                        try:
                            v = int(x) - 1
                        except Exception:
                            continue
                        if v in valid:
                            out.append(v)
                    if len(out) > len(thumbs) * 0.5:          # aadhe se zyada 'kharab' = critic hi galat
                        return []
                    return out
        except Exception as e:
            self.log(f"   (AI critic skip: {str(e)[:60]})", show=False)
        return []

    # ------------------------------------------------------------ end
    def finish(self):
        if not self.on:
            return
        try:
            LK.remember(self.mem, self.look, self.moves_used, self.title)
            LK.save_memory(self.tool_root, self.mem)
            from collections import Counter
            c = Counter(self.moves_used)
            self.log(f"   🎬 Editor Brain: {self.ok} shots edit hue ({', '.join(f'{k}×{v}' for k, v in c.most_common())})"
                     + (f" • {self.fail} fail -> purana render" if self.fail else ""))
        except Exception as e:
            self.log(f"   (editbrain finish: {str(e)[:60]})", show=True)
