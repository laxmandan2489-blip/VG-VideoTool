"""v3.1 ORIGINAL SOUND EFFECTS – math se bane (noise + sine), 100% apne, copyright-free.

Reels se kaate sounds (insaan ki awaaz / music ke tukde) ki jagah. Banao:
    python app/sfx_synth.py      -> assets/sfx/<category>/vg_*.wav
"""
import wave
import numpy as np
from pathlib import Path

SR = 44100
OUT = Path(__file__).resolve().parent.parent / "assets" / "sfx"


def _save(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    x = np.clip(x / (np.max(np.abs(x)) + 1e-9) * 0.89, -1, 1)
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def _t(d): return np.arange(int(d * SR)) / SR


def _lp(x, a):
    """one-pole low pass, a = 0..1 (time varying array allowed)"""
    y = np.empty_like(x); s = 0.0
    a = np.broadcast_to(a, x.shape)
    for i in range(len(x)):
        s += a[i] * (x[i] - s); y[i] = s
    return y


def _fade(x, a=0.005, b=0.03):
    n1, n2 = int(a * SR), int(b * SR)
    x[:n1] *= np.linspace(0, 1, n1); x[-n2:] *= np.linspace(1, 0, n2); return x


def whoosh(d=0.9, seed=0, up=True):
    rng = np.random.default_rng(seed); t = _t(d); n = rng.standard_normal(len(t))
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** (1.6 if up else 2.2)
    sweep = 0.02 + 0.35 * (t / d if up else 1 - t / d)
    x = _lp(n, sweep) - _lp(n, sweep * 0.15)              # band-pass sweep
    return _fade(x * env)


def riser(d=2.0, seed=1):
    t = _t(d); rng = np.random.default_rng(seed)
    f = 120 * (2 ** (3 * t / d))
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.5 * np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR)
    noise = _lp(rng.standard_normal(len(t)), 0.05 + 0.3 * t / d)
    return _fade((0.5 * tone + 0.8 * noise) * (t / d) ** 2.2, 0.01, 0.02)


def boom(d=1.6, seed=2):
    t = _t(d); rng = np.random.default_rng(seed)
    f = 30 + 70 * np.exp(-t * 9)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.8)
    click = _lp(rng.standard_normal(len(t)), 0.25) * np.exp(-t * 40)
    return _fade(body + 0.5 * click, 0.001, 0.2)


def ding(d=1.4, f0=1318.5):
    t = _t(d)
    x = sum(a * np.sin(2 * np.pi * f0 * m * t) * np.exp(-t * k) for a, m, k in ((1, 1, 3.5), (0.4, 2.0, 5), (0.2, 3.01, 7)))
    return _fade(x, 0.002, 0.1)


def pop(d=0.12):
    t = _t(d); f = 900 * np.exp(-t * 30) + 200
    return _fade(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 35), 0.001, 0.02)


def click(d=0.05, seed=3):
    t = _t(d); rng = np.random.default_rng(seed)
    return _fade(_lp(rng.standard_normal(len(t)), 0.6) * np.exp(-t * 160), 0.0005, 0.01)


def shimmer(d=1.2, seed=4):
    t = _t(d); rng = np.random.default_rng(seed); x = np.zeros_like(t)
    for f in rng.uniform(2000, 6000, 14):
        x += np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-((t - rng.uniform(0.1, d * 0.7)) ** 2) / 0.02)
    return _fade(x * np.sin(np.pi * t / d))


def glitch(d=0.5, seed=5):
    t = _t(d); rng = np.random.default_rng(seed)
    sq = np.sign(np.sin(2 * np.pi * rng.choice([180, 360, 720], len(t)) * t))
    gate = (rng.random(int(d * 40)) > 0.4).repeat(int(SR / 40) + 1)[:len(t)]
    return _fade(0.4 * sq * gate + 0.3 * rng.standard_normal(len(t)) * gate)


def subdrop(d=1.5):
    t = _t(d); f = 90 * np.exp(-t * 1.6) + 28
    return _fade(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.2), 0.002, 0.2)


def make_all(out=OUT):
    out = Path(out); made = []
    # v3.1: whoosh/riser/glitch synth HATAYE – user ko "machine jaisi" lagi. Sirf naram pop/click/ding/boom.
    plan = {"boom": [boom(1.4, 2), boom(2.0, 3) + 0.6 * subdrop(2.0)],
            "ding": [ding(1.2), ding(1.4, 1567.98)], "pop": [pop(), pop(0.09)], "click": [click(), click(0.04, 9)]}
    for cat, xs in plan.items():
        for k, x in enumerate(xs):
            p = out / cat / f"vg_{cat}_{k+1}.wav"; _save(p, x.astype(np.float32)); made.append(p)
    return made


if __name__ == "__main__":
    for p in make_all(): print(p)


# ------------------------------------------------------------------ v6.35: 6-Layer Pro Documentary SFX (Organic, Soft)
def soft_whoosh(d=0.45, seed=11):
    """Ultra-soft air swish for smooth whip/dissolve transitions (never harsh/robotic)."""
    rng = np.random.default_rng(seed); t = _t(d); n = rng.standard_normal(len(t))
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2.4
    sweep = 0.015 + 0.14 * np.sin(np.pi * np.clip(t / d, 0, 1))
    x = _lp(n, sweep) - _lp(n, sweep * 0.22)
    return _fade(x * env, 0.015, 0.04)


def paper_rustle(d=0.32, seed=12):
    """Crisp paper/newspaper cutout rustle for proof cards."""
    rng = np.random.default_rng(seed); t = _t(d); n = rng.standard_normal(len(t))
    bursts = np.exp(-((t - 0.07) ** 2) / 0.0025) + 0.7 * np.exp(-((t - 0.18) ** 2) / 0.0035)
    hp = n - _lp(n, 0.18)
    bp = _lp(hp, 0.55)
    return _fade(bp * bursts, 0.004, 0.03)


def marker_sweep(d=0.52, seed=13):
    """Dry felt-tip highlighter stroke sound for yellow marker animations."""
    rng = np.random.default_rng(seed); t = _t(d); n = rng.standard_normal(len(t))
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.3
    tex = 0.75 + 0.25 * np.sin(2 * np.pi * 24 * t)
    bp = _lp(n - _lp(n, 0.12), 0.38)
    return _fade(bp * env * tex, 0.01, 0.03)


def tension_swell(d=1.6, seed=14):
    """Warm cinematic low-pass tension riser before a big twist/reveal."""
    rng = np.random.default_rng(seed); t = _t(d)
    f = 65 * (2 ** (1.6 * t / d))
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR)
    air = _lp(rng.standard_normal(len(t)), 0.02 + 0.12 * (t / d))
    env = (t / d) ** 2.4
    return _fade((0.65 * sub + 0.35 * air) * env, 0.02, 0.02)


def sub_hit(d=1.1, seed=15):
    """Deep cinema sub-bass hit for Hook and Nitish Shock Frame reveals."""
    t = _t(d)
    f = 28 + 68 * np.exp(-t * 11)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.1)
    return _fade(body, 0.002, 0.18)


def make_pro_pack(out=OUT):
    """v6.35: Generate all 6-layer pro documentary SFX WAVs into assets/sfx/."""
    out = Path(out); made = list(make_all(out))
    pro_plan = {
        "whoosh": [soft_whoosh(0.42, 11), soft_whoosh(0.55, 21)],
        "paper": [paper_rustle(0.30, 12), paper_rustle(0.38, 22)],
        "marker": [marker_sweep(0.50, 13)],
        "riser": [tension_swell(1.6, 14)],
        "subhit": [sub_hit(1.1, 15)],
    }
    for cat, xs in pro_plan.items():
        for k, x in enumerate(xs):
            p = out / cat / f"vg_pro_{cat}_{k+1}.wav"
            _save(p, x.astype(np.float32))
            made.append(p)
    return made


# ------------------------------------------------------------------ v6.40: Nitish Rajput Pure-Instrumental Dark Investigative BGM (ZERO human voice)
def make_nitish_bgm(out_path=None, dur=32.0):
    """Pure-instrumental dark investigative documentary BGM (deep minor drone + subtle suspense pulse + soft tick)."""
    if out_path is None:
        out_path = OUT.parent / "music" / "nitish_investigative.wav"
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    t = _t(dur)
    n = len(t)
    # 1) Deep warm D-minor investigative sub-drone (D2=73.4Hz, A2=110Hz, F2=87.3Hz slow chord shift)
    f_root = np.where((t % 16.0) < 8.0, 73.42, np.where((t % 16.0) < 12.0, 65.41, 69.30))
    phase = 2 * np.pi * np.cumsum(f_root) / SR
    sub = 0.34 * np.sin(phase) + 0.14 * np.sin(phase * 2.0)
    # 2) Atmospheric dark minor pad (fifth + minor third with slow LFO breath)
    lfo = 0.65 + 0.35 * np.sin(2 * np.pi * 0.125 * t)
    pad = (0.14 * np.sin(2 * np.pi * 146.83 * t)
           + 0.10 * np.sin(2 * np.pi * 174.61 * t)
           + 0.11 * np.sin(2 * np.pi * 220.00 * t)) * lfo
    # 3) Subtle investigative documentary pulse (120 BPM soft muted bass throb every 0.5s)
    beat_t = t % 0.50
    pulse_env = np.exp(-beat_t * 14.0) * (0.55 + 0.45 * ((t % 2.0) < 0.5))
    pulse = 0.24 * np.sin(2 * np.pi * 55.0 * t) * pulse_env
    # 4) Soft investigative clock/plucked harmonic tick every 1.0s (Nitish/Vox tension feel)
    tick_t = t % 1.0
    tick = 0.09 * np.sin(2 * np.pi * 880.0 * tick_t) * np.exp(-tick_t * 38.0)
    x = _lp(sub + pad + pulse, 0.12) + tick
    # Smooth loop crossfade edges
    x = _fade(x, 0.25, 0.25)
    pk = float(np.max(np.abs(x)) or 1.0)
    x = (x / pk * 0.42).astype(np.float32)
    _save(out_path, x)
    return out_path
