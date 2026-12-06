"""v8.3.2 MOTION LIBRARY — After Effects jaise graph / easing + procedural motion (Editor Brain + V-Editor keyframes).

Easing (0..1 -> 0..1): linear, ease (in-out sine), cubic, quart, quint, expo, circ, back (overshoot),
bounce, elastic (spring), hold (stop-motion jhatka).
Procedural: wiggle (haath me pakda camera), pulse (awaaz par dhadakna), inertia (rukte hue).
"""
import math

import numpy as np


def _c(t):
    return 0.0 if t <= 0 else (1.0 if t >= 1 else float(t))


def linear(t):
    return _c(t)


def ease(t):
    t = _c(t)
    return 0.5 - 0.5 * math.cos(math.pi * t)


def cubic(t):
    t = _c(t)
    return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def quart(t):
    t = _c(t)
    return 8 * t ** 4 if t < 0.5 else 1 - (-2 * t + 2) ** 4 / 2


def quint(t):
    t = _c(t)
    return 16 * t ** 5 if t < 0.5 else 1 - (-2 * t + 2) ** 5 / 2


def expo(t):
    t = _c(t)
    if t in (0.0, 1.0):
        return t
    return 2 ** (20 * t - 10) / 2 if t < 0.5 else (2 - 2 ** (-20 * t + 10)) / 2


def circ(t):
    t = _c(t)
    return (1 - math.sqrt(1 - (2 * t) ** 2)) / 2 if t < 0.5 else (math.sqrt(1 - (-2 * t + 2) ** 2) + 1) / 2


def back(t):
    t = _c(t)
    c1 = 1.70158 * 1.2
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def bounce(t):
    t = _c(t)
    n1, d1 = 7.5625, 2.75
    if t < 1 / d1:
        return n1 * t * t
    if t < 2 / d1:
        t -= 1.5 / d1
        return n1 * t * t + 0.75
    if t < 2.5 / d1:
        t -= 2.25 / d1
        return n1 * t * t + 0.9375
    t -= 2.625 / d1
    return n1 * t * t + 0.984375


def elastic(t):
    t = _c(t)
    if t in (0.0, 1.0):
        return t
    return 2 ** (-10 * t) * math.sin((t * 10 - 0.75) * (2 * math.pi) / 3) + 1


def hold(t, steps=4):
    t = _c(t)
    return math.floor(t * steps) / steps if t < 1 else 1.0


EASES = {"linear": linear, "ease": ease, "smooth": ease, "cubic": cubic, "quart": quart, "quint": quint,
         "expo": expo, "fast": expo, "circ": circ, "back": back, "overshoot": back, "bounce": bounce,
         "elastic": elastic, "spring": elastic, "hold": hold}


def get(name, default="cubic"):
    return EASES.get(str(name or "").strip().lower(), EASES.get(default, cubic))


def wiggle(t, seed=0, amp=1.0, freq=1.6):
    """Smooth random (perlin jaisa) -1..1 do value — haath me pakde camera ka halka hilna."""
    r = np.random.default_rng(int(seed) % (2 ** 31))
    ph = r.uniform(0, 6.28, 6)
    x = (math.sin(t * freq * 2.1 + ph[0]) * 0.6 + math.sin(t * freq * 3.7 + ph[1]) * 0.3 + math.sin(t * freq * 7.3 + ph[2]) * 0.1)
    y = (math.sin(t * freq * 1.7 + ph[3]) * 0.6 + math.sin(t * freq * 3.1 + ph[4]) * 0.3 + math.sin(t * freq * 6.1 + ph[5]) * 0.1)
    return x * amp, y * amp


def pulse(t, beat_times, width=0.18):
    """Beat / shabd par 0..1 dhadkan."""
    best = 0.0
    for b in beat_times or ():
        d = t - b
        if 0 <= d < width:
            best = max(best, 1 - d / width)
    return best
