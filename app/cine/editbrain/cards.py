"""v8.0 — jab AI photo bhi na bane: line ka MATLAB samjhane wala card (pichhli photo dobara nahi).

Card = look ki duniya (kagaz/andhera/chalkboard...) + bade akshar me subject (English/Hinglish) + rekha/gola.
Iske upar Editor Brain apni harkat (zoom/nishaan) lagata hai, isliye ye bhi 'scene' lagta hai, khaali nahi.
"""
import random
import re

import numpy as np
import cv2

from . import canvas as C

_STOP = {"a", "an", "the", "of", "in", "on", "with", "and", "shot", "close", "up", "closeup", "wide", "medium",
         "angle", "low", "high", "view", "photo", "image", "cinematic", "documentary", "realistic", "detail",
         "establishing", "another", "candid", "footage", "4k", "hd", "real", "world", "scene"}


def short_text(subject, max_words=4):
    words = [w for w in re.findall(r"[A-Za-z0-9₹$%'-]+", str(subject or "")) if w.lower() not in _STOP]
    return " ".join(words[:max_words]).upper()


_NEWS_CAP = {"n": 0, "last_hl": ""}


def explain_card(subject, W, H, out, seed=0, world=None, headline=None, source=""):
    """v8.9: AI prompt akhbaar me kabhi nahi chhapega (brief=""), aur ek Short me max 1 akhbaar card (kabhi lagatar 2 nahi)."""
    try:
        from cine import doc_cards as _dc
        hl = re.sub(r"\s*\[[^\]]*\]", "", str(headline or "")).strip(" ।|") or short_text(subject, 6).title()
        max_n = 1 if H > W else 2
        if _NEWS_CAP["n"] >= max_n or (hl and hl == _NEWS_CAP["last_hl"]):
            return None
        _NEWS_CAP["n"] += 1
        _NEWS_CAP["last_hl"] = hl
        variant = "broadsheet"
        # v8.9: brief="" taaki AI prompt ("A montage of...") akhbaar me kabhi na chhape!
        card = _dc.RealisticNewsProofCard(source or "THE VIRAL GYAAN", hl, hl, W, H, {}, 3.0, "",
                                          variant=variant, brief="")
        fr = card.frame(int(3.0 * 30) - 1, 30)
        fr.convert("RGB").save(str(out), quality=93)
        return out
    except Exception:
        pass
    return None


def _old_explain_card(subject, W, H, out, seed=0, world=None):
    rng = random.Random(seed)
    world = world or rng.choice(["dark", "paper", "chalk", "blueprint", "news"])
    bg = C.texture(world, W, H, seed=seed)
    txt = short_text(subject) or "?"
    light = world in ("paper", "news")
    fg = "#141414" if light else "#f4f1ea"
    acc = rng.choice(["#e53935", "#ffd400", "#ff8a00", "#00c2d1"]) if not light else rng.choice(["#b71c1c", "#0d47a1"])
    font = rng.choice(["ArchivoBlack-Regular.ttf", "Anton-Regular.ttf", "RussoOne-Regular.ttf", "Poppins-Black.ttf",
                       "SpecialElite-Regular.ttf", "PermanentMarker-Regular.ttf"])
    # shabd ko 1-2 line me todo
    words = txt.split()
    lines = [" ".join(words[:2]), " ".join(words[2:])] if len(words) > 2 else [txt]
    size = int(W * (0.12 if W < H else 0.07))
    y = H * rng.uniform(0.24, 0.34)
    y_top = y
    maxw = 0
    for ln in [l for l in lines if l]:
        lay = C.text_layer(ln, font, size, fill=fg)
        while lay.shape[1] > W * 0.86 and size > 20:
            size = int(size * 0.88)
            lay = C.text_layer(ln, font, size, fill=fg)
        C.over(bg, lay, W / 2 - lay.shape[1] / 2, y)
        maxw = max(maxw, lay.shape[1])
        y += lay.shape[0] * 1.02
    # haath se bana gola / rekha
    cy = (y_top + y) / 2
    pts = C.rough_ellipse_pts(W / 2, cy, min(W * 0.48, maxw * 0.62 + W * 0.04), (y - y_top) * 0.75 + size * 0.2,
                              rng, turns=1.08)
    C.draw_partial(bg, pts, 1.0, C.hex2bgr(acc), max(4, W // 150))
    cv2.imencode(".jpg", bg, [cv2.IMWRITE_JPEG_QUALITY, 92])[1].tofile(str(out))
    return out
