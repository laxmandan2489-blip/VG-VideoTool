"""v8.0 Editor Brain — LOOK chunav + yaaddaasht (koi fixed template nahi).

Ek 'look' = duniya (background) + rang + font + label ka style + nishaan ka style + rang-dhang (grade)
+ andar aane ka tareeka + caption ka font/rang. In sab ke mel se sainkdon combinations bante hain.
Pichhli 15 videos ke look yaad rehte hain (clip_library/edit_memory.json — GitHub cache me bachta hai),
aur pichhli 10 me aaya poora look / pichhli 3 ki duniya dobara nahi aati.
"""
import os
import json
import random
import time
from pathlib import Path

WORLDS = {
    # duniya: (kis tarah ke topic pe jachti hai, tint options)
    "dark": (("crime", "history", "politics", "legends", "mystery", "army", "business", "news", "general",
              "science", "space", "technology", "tech"),
             ["#1b1714", "#14181d", "#1d1512", "#121212"]),
    "paper": (("history", "legends", "business", "general", "facts"),
              ["#d9ccb0", "#e3d8c0", "#cfc2a2", "#ddd3bd"]),
    "desk": (("business", "legends", "general", "facts", "politics"),
             ["#6b4428", "#5a3a24", "#7a5234", "#4e3322"]),
    "chalk": (("science", "facts", "general", "history", "explain"),
              ["#23302a", "#1f2a2e", "#2a2f26"]),
    "news": (("politics", "news", "crime", "legends", "business"),
             ["#cfcac0", "#d6d2c8", "#c8c3b8"]),
    "blueprint": (("science", "tech", "army", "facts", "space"),
                  ["#173a63", "#12304f", "#1b3f57"]),
    "studio": (("business", "facts", "general", "tech", "legends"),
               ["#d9a21b", "#c2410c", "#1e6f5c", "#7c2d12", "#3730a3"]),
}

PALETTES = [
    # (naam, label bg, label text, accent/mark)
    ("yellow_red", "#ffd400", "#111111", "#e53935"),
    ("white_red", "#f5f5f0", "#111111", "#d32f2f"),
    ("black_yellow", "#111111", "#ffd400", "#ffd400"),
    ("red_white", "#d32f2f", "#ffffff", "#ffd400"),
    ("cyan_dark", "#00c2d1", "#0b1320", "#ff5252"),
    ("orange_dark", "#ff8a00", "#111111", "#ffffff"),
    ("lime_dark", "#b6f500", "#0d0d0d", "#ff3d00"),
    ("cream_maroon", "#efe6d2", "#5a1414", "#b71c1c"),
]

# label/tag font (English/Hinglish — PIL me Hindi tabhi jab raqm ho)
TAG_FONTS = ["ArchivoBlack-Regular.ttf", "Anton-Regular.ttf", "BebasNeue-Regular.ttf", "Poppins-Black.ttf",
             "RussoOne-Regular.ttf", "Kanit-Black.ttf", "SpecialElite-Regular.ttf", "PermanentMarker-Regular.ttf",
             "AlfaSlabOne-Regular.ttf", "BlackOpsOne-Regular.ttf", "Bangers-Regular.ttf"]
# bade saal / ank ke liye
BIG_FONTS = ["Anton-Regular.ttf", "ArchivoBlack-Regular.ttf", "BebasNeue-Regular.ttf", "RussoOne-Regular.ttf",
             "AbrilFatface-Regular.ttf", "BlackOpsOne-Regular.ttf", "Poppins-Black.ttf", "AlfaSlabOne-Regular.ttf"]
TAG_STYLES = ["clean"] if os.environ.get("VG_CLEAN_TEXT", "1") != "0" else ["tape", "torn", "pill", "box", "stamp"]
MARK_STYLES = ["marker"]          # v8.3.2: aapki pasand – gola nahi, asli marker (circle/ring/brackets band)
GRADES = ["warm_doc", "bw_accent", "teal_orange", "faded_film", "punchy", "cold_doc"]
ENTRIES = ["drop", "slide", "tear", "flash", "whip", "none"]
if os.environ.get("VG_ENTRY_V2", "1") != "0":          # v8.3.2: transitions library (code se)
    ENTRIES = ENTRIES + ["zoom_punch", "spin", "blur_in", "slide_up", "glitch_in", "iris", "luma_fade", "push_left"]

# caption (libass) fonts — file assets/fonts me hain; Hinglish (Latin) aur Hindi (Devanagari) alag
CAP_LATIN = ["Poppins ExtraBold", "Poppins Black", "Archivo Black", "Kanit Black", "Russo One", "Anton"]
CAP_HINDI = ["Mukta ExtraBold", "Sarpanch Black", "Khand", "Hind", "Rozha One", "Yatra One"]
CAP_HI_COLORS = ["peela", "peela", "hara", "laal", "neela", "orange"]

# duniya ke hisaab se kaunse grade jachte hain
WORLD_GRADES = {
    "dark": ["warm_doc", "bw_accent", "teal_orange", "punchy"],
    "paper": ["warm_doc", "faded_film", "bw_accent"],
    "desk": ["warm_doc", "punchy", "faded_film"],
    "chalk": ["cold_doc", "faded_film", "warm_doc"],
    "news": ["bw_accent", "faded_film", "cold_doc"],
    "blueprint": ["cold_doc", "teal_orange", "punchy"],
    "studio": ["punchy", "teal_orange", "warm_doc"],
}


def _mem_path(tool_root):
    return Path(tool_root) / "clip_library" / "edit_memory.json"


def load_memory(tool_root):
    p = _mem_path(tool_root)
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(d, dict):
            d.setdefault("looks", [])
            d.setdefault("moves", {})
            return d
    except Exception:
        pass
    return {"looks": [], "moves": {}}


def save_memory(tool_root, mem):
    p = _mem_path(tool_root)
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        mem["looks"] = mem.get("looks", [])[-15:]
        p.write_text(json.dumps(mem, ensure_ascii=False, indent=1), encoding="utf-8")
        return True
    except Exception:
        return False


def _sig(look):
    return "|".join(str(look.get(k)) for k in ("world", "palette", "tag_style", "mark", "grade", "entry"))


def pick(category, seed, memory, trend_weights=None, hindi_caps=False):
    """Is video ka look chuno. category = sprint/topic category. trend_weights = {world/move: weight}."""
    rng = random.Random(seed)
    recent = memory.get("looks", [])[-10:]
    recent_worlds = [x.get("world") for x in recent[-3:]]
    recent_sigs = {x.get("sig") for x in recent}
    cat = str(category or "general").lower()
    tw = trend_weights or {}

    def wpick(options, weight_fn):
        ws = [max(0.02, weight_fn(o)) for o in options]
        return rng.choices(options, weights=ws, k=1)[0]

    for _ in range(40):
        _SPACEY = cat in ("science", "space", "technology", "tech")     # v8.3.2: science/space par kagaz/mez nahi
        world = wpick(list(WORLDS), lambda w: (0.0 if (_SPACEY and w in ("paper", "desk", "news", "studio")) else
                                               (2.2 if cat in WORLDS[w][0] else 0.6))
                      * (0.08 if w in recent_worlds else 1.0) * float(tw.get(w, 1.0)))
        look = {
            "world": world,
            "tint": rng.choice(WORLDS[world][1]),
            "palette": rng.choice(PALETTES)[0],
            "tag_style": rng.choice(TAG_STYLES),
            "tag_font": rng.choice(TAG_FONTS),
            "big_font": rng.choice(BIG_FONTS),
            "mark": wpick(MARK_STYLES, lambda m: float(tw.get(m, 1.0))),
            "grade": rng.choice(WORLD_GRADES.get(world, GRADES)),
            "entry": wpick(ENTRIES, lambda e: (0.4 if e == "none" else 1.0) * float(tw.get(e, 1.0))),
            "grain": rng.choice([4, 6, 8, 10]),
            "vignette": rng.choice([0.25, 0.35, 0.45, 0.55]),
            "tilt": rng.uniform(1.2, 4.5),
            "cap_font": rng.choice(CAP_HINDI if hindi_caps else CAP_LATIN),
            "cap_color": rng.choice(CAP_HI_COLORS),
            "seed": seed,
        }
        look["sig"] = _sig(look)
        if look["sig"] not in recent_sigs:
            return look
    return look


def palette(name):
    for p in PALETTES:
        if p[0] == name:
            return p[1], p[2], p[3]
    return PALETTES[0][1], PALETTES[0][2], PALETTES[0][3]


def remember(memory, look, moves_used, title=""):
    memory.setdefault("looks", []).append({"sig": look.get("sig"), "world": look.get("world"),
                                           "ts": int(time.time()), "title": str(title)[:60]})
    mv = memory.setdefault("moves", {})
    for m in moves_used:
        mv[m] = int(mv.get(m, 0)) + 1
    return memory
