"""v6.6: 4 mood BGM beds (curious / sad / engaging / normal) – 100% apne code se bane (synthesis), koi sample nahi,
isliye 100% copyright-free (CC0 / public domain – kisi ka bhi content ID claim nahi aa sakta).

Dobara banana ho:   python app/music_gen.py      -> assets/music/{curious,sad,engaging,normal}.wav
Har track poore bars ka hai aur reverb circular hai -> loop pe jod sunai nahi deta.
"""
import wave
from pathlib import Path

import numpy as np

SR = 32000
RNG = np.random.default_rng(20261129)


def hz(note):
    names = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
    n, o = note[:-1], int(note[-1])
    return 440.0 * 2 ** ((names[n] + 12 * (o + 1) - 69) / 12)


def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):                    # one-pole (chhote signals pe hi use hota hai)
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def fft_lowpass(x, cutoff, slope=2.0):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1.0 / (1.0 + (f / cutoff) ** (2 * slope))
    return np.fft.irfft(X, len(x)).astype(np.float32)


def fft_highpass(x, cutoff):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1.0 - 1.0 / (1.0 + (f / cutoff) ** 4)
    return np.fft.irfft(X, len(x)).astype(np.float32)


def env_adsr(n, a, d, s, r):
    a, d, r = int(a * SR), int(d * SR), int(r * SR)
    e = np.full(n, s, dtype=np.float32)
    a = min(a, n); e[:a] = np.linspace(0, 1, a, dtype=np.float32) if a else e[:a]
    d = min(d, max(0, n - a))
    if d:
        e[a:a + d] = np.linspace(1, s, d, dtype=np.float32)
    r = min(r, n)
    if r:
        e[-r:] *= np.linspace(1, 0, r, dtype=np.float32)
    return e


def pad(freqs, dur, cutoff=900, detune=0.006, voices=3):
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.zeros(n, dtype=np.float32)
    for f in freqs:
        for v in range(voices):
            ff = f * (1 + detune * (v - (voices - 1) / 2))
            ph = RNG.uniform(0, 1)
            saw = 2 * ((t * ff + ph) % 1.0) - 1
            x += saw.astype(np.float32) * 0.5 + np.sin(2 * np.pi * ff * t + ph * 6).astype(np.float32) * 0.5
    x = fft_lowpass(x, cutoff)
    return x * env_adsr(n, min(1.2, dur * 0.3), 0.2, 0.9, min(1.4, dur * 0.35)) / max(1, len(freqs) * voices)


def pluck(f, dur, bright=0.5, decay=0.996):
    n = int(dur * SR); p = max(2, int(SR / f))
    buf = RNG.uniform(-1, 1, p).astype(np.float32)
    buf = fft_lowpass(np.tile(buf, 4), f * (2 + 8 * bright))[:p] if p > 8 else buf
    out = np.zeros(n, dtype=np.float32)
    for i in range(n):                          # Karplus-Strong
        j = i % p
        nxt = buf[(i + 1) % p]
        out[i] = buf[j]
        buf[j] = decay * 0.5 * (buf[j] + nxt)
    return out * env_adsr(n, 0.002, 0.05, 0.85, 0.08)


def piano(f, dur, vel=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.zeros(n, dtype=np.float32)
    for h, amp in enumerate((1.0, 0.45, 0.28, 0.14, 0.08, 0.05), 1):
        fh = f * h * (1 + 0.0004 * h * h)
        x += (amp * np.sin(2 * np.pi * fh * t) * np.exp(-t * (1.2 + 0.9 * h))).astype(np.float32)
    att = np.minimum(1, t / 0.004).astype(np.float32)
    return x * att * vel * env_adsr(n, 0.001, 0.0, 1.0, 0.25)


def kick(dur=0.45):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 45 + 75 * np.exp(-t * 28)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) * np.exp(-t * 9)).astype(np.float32)


def hat(dur=0.07, level=1.0):
    n = int(dur * SR)
    x = fft_highpass(RNG.uniform(-1, 1, n).astype(np.float32), 6500)
    return x * np.exp(-np.arange(n) / SR * 60).astype(np.float32) * level


def tick(dur=0.03):
    n = int(dur * SR)
    x = fft_highpass(RNG.uniform(-1, 1, n).astype(np.float32), 2500)
    return x * np.exp(-np.arange(n) / SR * 180).astype(np.float32)


def sub(f, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) * env_adsr(n, 0.01, 0.1, 0.8, 0.1)).astype(np.float32)


def place(track, x, t, gain=1.0):
    """Circular placement – loop ke jod pe bhi note poora (seamless loop)."""
    i = int(t * SR) % len(track)
    n = len(x)
    end = i + n
    if end <= len(track):
        track[i:end] += x * gain
    else:
        k = len(track) - i
        track[i:] += x[:k] * gain
        track[:n - k] += x[k:] * gain


def reverb(x, secs=2.4, mix=0.3, damp=3500):
    n = int(secs * SR)
    ir = RNG.normal(0, 1, n).astype(np.float32) * np.exp(-np.arange(n) / SR * (6.9 / secs)).astype(np.float32)
    ir = fft_lowpass(ir, damp)
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    L = len(x)
    pad_ir = np.zeros(L, dtype=np.float32)
    pad_ir[:min(n, L)] = ir[:min(n, L)]
    wet = np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(pad_ir), L).astype(np.float32)   # circular = seamless loop
    wet *= np.sqrt(np.mean(x ** 2)) / (np.sqrt(np.mean(wet ** 2)) + 1e-9)
    return x * (1 - mix) + wet * mix


def finish(x, peak=0.89):
    x = x - np.mean(x)
    x = fft_highpass(x, 28)
    return (x / (np.max(np.abs(x)) + 1e-9) * peak).astype(np.float32)


# ------------------------------------------------------------------ 4 tracks
def make_curious(bars=12, bpm=76):
    beat = 60 / bpm; bar = beat * 4; L = int(bars * bar * SR)
    tr = np.zeros(L, dtype=np.float32)
    chords = [["D2", "A2", "D3", "F3"], ["A#1", "F2", "A#2", "D3"], ["G1", "D2", "G2", "A#2"], ["A1", "E2", "A2", "C#3"]]
    for b in range(bars):
        ch = chords[b % 4]
        place(tr, pad([hz(c) for c in ch], bar + 0.6, cutoff=650), b * bar, 0.55)
        place(tr, sub(hz(ch[0]), bar * 0.95), b * bar, 0.25)
    motif = ["D4", "F4", "A4", "E4", "D4", "A#3", "A4", "C#4"]
    for k in range(bars * 8):                       # pizzicato 8ths, kabhi-kabhi chup (saans)
        if k % 16 in (7, 15) or RNG.uniform() < 0.12:
            continue
        place(tr, pluck(hz(motif[k % len(motif)]), beat * 0.9, bright=0.35, decay=0.993), k * beat / 2, 0.32)
    for k in range(bars * 16):                      # clock tick (halka)
        place(tr, tick(), k * beat / 4, 0.018 if k % 4 else 0.035)
    tr = reverb(tr, 2.8, 0.38, 3000)
    return finish(tr)


def make_sad(bars=12, bpm=62):
    beat = 60 / bpm; bar = beat * 4; L = int(bars * bar * SR)
    tr = np.zeros(L, dtype=np.float32)
    chords = [["A2", "E3", "A3", "C4"], ["F2", "C3", "F3", "A3"], ["C3", "G3", "C4", "E4"], ["E2", "B2", "E3", "G#3"]]
    for b in range(bars):
        ch = chords[b % 4]
        place(tr, pad([hz(c) for c in ch[1:]], bar + 1.0, cutoff=1100, detune=0.004), b * bar, 0.42)
        place(tr, piano(hz(ch[0]), bar * 1.1, 0.8), b * bar, 0.5)
        arp = [ch[1], ch[2], ch[3], ch[2]]
        for k, nt in enumerate(arp):
            place(tr, piano(hz(nt), beat * 2.2, 0.55 if k else 0.7), b * bar + k * beat, 0.42)
    mel = ["E5", "", "C5", "", "D5", "", "B4", "", "C5", "", "A4", "", "B4", "", "G#4", ""]
    for k in range(bars * 4):
        nt = mel[k % len(mel)]
        if nt and (k // 16) % 2 == 1:               # har doosre 4-bar me halki dhun
            place(tr, piano(hz(nt), beat * 2.5, 0.45), k * beat, 0.28)
    tr = reverb(tr, 3.4, 0.45, 2600)
    return finish(tr)


def make_engaging(bars=16, bpm=118):
    beat = 60 / bpm; bar = beat * 4; L = int(bars * bar * SR)
    tr = np.zeros(L, dtype=np.float32)
    prog = [["E2", "B2", "E3", "G3"], ["C2", "G2", "C3", "E3"], ["G2", "D3", "G3", "B3"], ["D2", "A2", "D3", "F#3"]]
    for b in range(bars):
        ch = prog[b % 4]
        place(tr, pad([hz(c) for c in ch[1:]], bar + 0.3, cutoff=1800, detune=0.008), b * bar, 0.28)
        for k in range(8):                           # bass 8ths
            place(tr, sub(hz(ch[0]), beat * 0.45), b * bar + k * beat / 2, 0.42 if k % 2 == 0 else 0.3)
        for k in range(4):
            place(tr, kick(), b * bar + k * beat, 0.85)
        for k in range(8):
            place(tr, hat(0.06, 1.0 if k % 2 else 0.55), b * bar + k * beat / 2, 0.07)
        arp = [ch[2], ch[3], ch[1], ch[3]]
        for k in range(16):                          # bright 16th arp
            f = hz(arp[k % 4]) * 2
            place(tr, pluck(f, beat * 0.4, bright=0.8, decay=0.99), b * bar + k * beat / 4, 0.16 if k % 4 else 0.22)
    tr = reverb(tr, 1.6, 0.2, 5000)
    return finish(tr)


def make_normal(bars=12, bpm=88):
    beat = 60 / bpm; bar = beat * 4; L = int(bars * bar * SR)
    tr = np.zeros(L, dtype=np.float32)
    prog = [["C3", "G3", "C4", "E4"], ["G2", "D3", "G3", "B3"], ["A2", "E3", "A3", "C4"], ["F2", "C3", "F3", "A3"]]
    for b in range(bars):
        ch = prog[b % 4]
        place(tr, pad([hz(c) for c in ch[1:]], bar + 0.6, cutoff=1500, detune=0.005), b * bar, 0.4)
        place(tr, sub(hz(ch[0]), bar * 0.9), b * bar, 0.2)
        arp = [ch[1], ch[2], ch[3], ch[2], ch[1], ch[2], ch[3], ch[2]]
        for k, nt in enumerate(arp):
            place(tr, pluck(hz(nt) * 2, beat * 0.8, bright=0.45, decay=0.994), b * bar + k * beat / 2, 0.17)
        for k in range(8):
            place(tr, hat(0.05, 0.4), b * bar + k * beat / 2 + beat / 4, 0.035)
    tr = reverb(tr, 2.2, 0.3, 4000)
    return finish(tr)


def save(path, x):
    x16 = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(x16.tobytes())


def main(out_dir=None):
    out = Path(out_dir) if out_dir else Path(__file__).resolve().parent.parent / "assets" / "music"
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in (("curious", make_curious), ("sad", make_sad), ("engaging", make_engaging), ("normal", make_normal)):
        x = fn()
        save(out / f"{name}.wav", x)
        print(f"{name}.wav  {len(x) / SR:.1f}s")


if __name__ == "__main__":
    main()
