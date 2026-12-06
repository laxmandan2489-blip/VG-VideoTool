"""v8.3.2: Offline banaye EXTRA SFX (koi file/licence nahi) – jab mere_sounds / assets me us category ki file na ho.
heartbeat, tick (ghadi), drone (suspense), glitch, paper, riser_soft. Return (x float32 mono, peak_sec) ya None."""
import numpy as np

SYNTH = ("heartbeat", "tick", "clock", "drone", "glitch", "paper", "swell")


def _env(n, a, r, sr):
    e = np.ones(n, dtype=np.float32)
    na = max(1, int(a * sr)); nr = max(1, int(r * sr))
    e[:na] = np.linspace(0, 1, na)
    e[-nr:] *= np.linspace(1, 0, nr)
    return e


def _thump(sr, f0=55, dur=0.18, amp=1.0):
    t = np.arange(int(dur * sr)) / sr
    f = f0 * (1 + 1.6 * np.exp(-t * 40))
    ph = 2 * np.pi * np.cumsum(f) / sr
    return (np.sin(ph) * np.exp(-t * 22) * amp).astype(np.float32)


def make(cat, sr=44100, seed=0):
    rng = np.random.default_rng(seed + len(cat))
    cat = "tick" if cat == "clock" else cat
    if cat == "heartbeat":
        n = int(1.6 * sr); x = np.zeros(n, np.float32)
        for st in (0.05, 0.85):
            a = _thump(sr, 52, 0.2, 1.0); b = _thump(sr, 48, 0.2, 0.7)
            i = int(st * sr); x[i:i + len(a)] += a
            j = int((st + 0.26) * sr); x[j:j + len(b)] += b
        return x * 0.9, 0.06
    if cat == "tick":
        n = int(2.0 * sr); x = np.zeros(n, np.float32)
        for k in range(4):
            t = np.arange(int(0.03 * sr)) / sr
            c = (rng.normal(0, 1, len(t)) * np.exp(-t * 300) + np.sin(2 * np.pi * (3200 if k % 2 else 2600) * t) * np.exp(-t * 200))
            i = int(k * 0.5 * sr); x[i:i + len(c)] += c.astype(np.float32) * 0.38
        return x, 0.01
    if cat == "drone":
        dur = 4.0; t = np.arange(int(dur * sr)) / sr
        x = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * g for f, g in ((55, 0.5), (55.4, 0.4), (82.5, 0.25), (110.3, 0.15)))
        x = x * (0.75 + 0.25 * np.sin(2 * np.pi * 0.25 * t))
        return (x * _env(len(t), 1.2, 1.2, sr) * 0.6).astype(np.float32), 2.0
    if cat == "glitch":
        n = int(0.5 * sr); x = np.zeros(n, np.float32); i = 0
        while i < n:
            L = int(rng.uniform(0.01, 0.05) * sr)
            seg = np.sign(np.sin(2 * np.pi * rng.uniform(200, 2000) * np.arange(L) / sr)) * rng.uniform(0.2, 0.6)
            if rng.random() < 0.4: seg = rng.normal(0, 0.4, L)
            x[i:i + L] = seg[: max(0, min(L, n - i))]; i += L + int(rng.uniform(0, 0.02) * sr)
        return (x * _env(n, 0.005, 0.05, sr)).astype(np.float32), 0.02
    if cat == "paper":
        n = int(0.7 * sr); x = rng.normal(0, 1, n).astype(np.float32)
        x = np.diff(x, prepend=0) * 0.5
        m = np.abs(np.convolve(rng.normal(0, 1, n), np.ones(400) / 400, "same")) * 4
        return (x * m * _env(n, 0.02, 0.2, sr) * 0.5).astype(np.float32), 0.1
    if cat == "swell":
        dur = 2.2; t = np.arange(int(dur * sr)) / sr
        x = rng.normal(0, 1, len(t)) * 0.2 + np.sin(2 * np.pi * (80 + 300 * (t / dur) ** 2) * t) * 0.4
        return (x * (t / dur) ** 2 * _env(len(t), 0.01, 0.08, sr)).astype(np.float32), dur - 0.1
    return None
