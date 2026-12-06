"""v8.3.2 Color LUT (.cube) — har category ka apna film-grade (Module 8 ka offline hissa).

style.txt:
  lut=haan            # category LUT lagao (band = sirf purana eq/colorbalance grade)
  lut_taakat=55       # 0-100 kitna gehra
  lut_naam=           # zabardasti: teal_orange | warm_doc | cold_science | noir | military | gold | neon
Apni LUT: repo me  mere_luts/<category>.cube  ya  mere_luts/<naam>.cube  daalo – wahi chalegi.
"""
from pathlib import Path

import numpy as np

CAT_LUT = {
    "science": "cold_science", "space": "cold_science", "technology": "neon", "tech": "neon",
    "history": "warm_doc", "legends": "gold", "mystery": "noir", "crime": "noir", "army": "military",
    "business": "teal_orange", "sports": "teal_orange", "news": "teal_orange", "general": "teal_orange",
}
N = 25


def _smooth(x, lo, hi):
    t = np.clip((x - lo) / max(1e-6, hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def _grade(name, r, g, b):
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    sh = 1 - _smooth(lum, 0.0, 0.5)          # shadows weight
    hl = _smooth(lum, 0.5, 1.0)              # highlights weight
    if name == "teal_orange":
        r = r + 0.06 * hl - 0.03 * sh; g = g + 0.01 * hl + 0.015 * sh; b = b - 0.06 * hl + 0.06 * sh
    elif name == "warm_doc":
        r = r + 0.05 * hl + 0.02 * sh; g = g + 0.02 * hl; b = b - 0.06 * hl - 0.02 * sh
        r, g, b = [lum + (c - lum) * 0.9 for c in (r, g, b)]
    elif name == "cold_science":
        r = r - 0.03 * hl - 0.02 * sh; g = g + 0.01 * hl + 0.01 * sh; b = b + 0.05 * hl + 0.05 * sh
        r, g, b = [c * 0.97 for c in (r, g, b)]
    elif name == "noir":
        r, g, b = [lum + (c - lum) * 0.45 for c in (r, g, b)]
        b = b + 0.03 * sh; r = r + 0.02 * hl
    elif name == "military":
        r = r - 0.01 * sh; g = g + 0.03 * sh + 0.02 * hl; b = b - 0.04 * sh - 0.03 * hl
        r, g, b = [lum + (c - lum) * 0.8 for c in (r, g, b)]
    elif name == "gold":
        r = r + 0.07 * hl + 0.02 * sh; g = g + 0.04 * hl; b = b - 0.07 * hl + 0.02 * sh
    elif name == "neon":
        r = r + 0.03 * hl - 0.02 * sh; b = b + 0.07 * sh + 0.02 * hl; g = g - 0.01 * sh
        r, g, b = [lum + (c - lum) * 1.12 for c in (r, g, b)]
    # filmic S-curve (halki)
    def s(c):
        c = np.clip(c, 0, 1)
        return c + (c - 0.5) * 0.06 * (1 - (2 * c - 1) ** 2)
    return s(r), s(g), s(b)


def build_cube(name, out, strength=0.55):
    i = np.linspace(0, 1, N)
    b, g, r = np.meshgrid(i, i, i, indexing="ij")          # .cube: r sabse tez badalta hai
    R, G, B = _grade(name, r, g, b)
    k = max(0.0, min(1.0, strength))
    R = r + (R - r) * k; G = g + (G - g) * k; B = b + (B - b) * k
    rows = np.stack([np.clip(R, 0, 1), np.clip(G, 0, 1), np.clip(B, 0, 1)], axis=-1).reshape(-1, 3)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as f:
        f.write(f'TITLE "VG {name}"\nLUT_3D_SIZE {N}\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n')
        for x in rows:
            f.write(f"{x[0]:.5f} {x[1]:.5f} {x[2]:.5f}\n")
    return out


def _yes(v, d="haan"):
    return str(v if v not in (None, "") else d).strip().lower() in ("haan", "ha", "yes", "y", "1", "on", "true")


def lut_file(style, work=None, tool_root=None):
    """style se .cube path (ya None). Apni mere_luts pehle."""
    st = style or {}
    if not _yes(st.get("lut", "haan")):
        return None
    cat = str(st.get("category") or "general").strip().lower()
    name = str(st.get("lut_naam") or CAT_LUT.get(cat, "teal_orange")).strip().lower()
    root = Path(tool_root) if tool_root else Path(__file__).resolve().parents[1]
    for cand in (root / "mere_luts" / f"{cat}.cube", root / "mere_luts" / f"{name}.cube"):
        if cand.exists():
            return cand
    try:
        k = float(st.get("lut_taakat") or 55) / 100.0
    except Exception:
        k = 0.55
    base = Path(work) if work else Path("/tmp")
    out = base / "luts" / f"{name}_{int(k * 100)}.cube"
    if not out.exists():
        build_cube(name, out, k)
    return out


def vf(style, work=None):
    """ffmpeg filter tukda ',lut3d=...' ya ''."""
    try:
        p = lut_file(style, work)
        if not p:
            return ""
        s = str(p).replace("\\", "/").replace(":", "\\:").replace("'", "")
        return f",lut3d=file='{s}':interp=tetrahedral"
    except Exception:
        return ""
