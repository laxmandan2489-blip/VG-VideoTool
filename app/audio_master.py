"""v8.3.2 Audio Master — awaaz ko studio jaisa banana (Module 1 + 2 ka offline hissa).

Sab kuch ffmpeg filters se (internet nahi chahiye). Har cheez ka style.txt switch:
  voice_master=haan            # poora master chain (band = purana voice.enhance chain)
  voice_preset=documentary     # documentary | podcast | studio | phone | cinematic
  voice_denoise=haan           # shor hatana (afftdn / anlmdn)
  voice_dereverb=haan          # kamre ki goonj kam (andaza: gate + spectral)
  voice_deesser=haan           # 'ss' ki seeti
  voice_deplosive=haan         # 'p/b' ka dhamaka (low-cut + low compressor)
  voice_breath=haan            # saans ki awaaz halki (soft gate)
  voice_silence_trim=nahi      # lambi chuppi chhoti (SIRF jab chehra/lip-sync na ho)
  voice_tts_polish=haan        # AI (TTS) awaaz pe halka master
Har filter-chain fail ho to aasan chain, wo bhi fail to original file — video kabhi nahi rukti.
"""
import os
import subprocess
from pathlib import Path

from common import log

PRESETS = {
    # naam: (eq list, compressor, exciter/air)
    "documentary": {"eq": [(110, 1.0, 3.5), (250, 1.2, 1.0), (400, 1.0, -2.0), (1000, 1.3, -2.0), (3500, 1.4, 2.5),
                           (10000, 1.5, 1.5)],
                    "comp": "acompressor=threshold=-21dB:ratio=3.5:attack=6:release=120:makeup=3",
                    "label": "Documentary Deep"},
    "podcast": {"eq": [(140, 1.0, 2.0), (300, 1.2, 1.5), (700, 1.2, -1.0), (3000, 1.4, 1.5), (8000, 1.5, 1.0)],
                "comp": "acompressor=threshold=-20dB:ratio=3:attack=10:release=150:makeup=2.5",
                "label": "Podcast Warm"},
    "studio": {"eq": [(90, 1.0, 1.5), (350, 1.0, -2.5), (2500, 1.4, 2.0), (5000, 1.5, 2.0), (12000, 1.5, 2.5)],
               "comp": "acompressor=threshold=-19dB:ratio=3:attack=4:release=90:makeup=2.5",
               "label": "Studio Crisp"},
    "phone": {"eq": [(300, 0.7, -12.0), (1800, 0.9, 4.0), (3400, 0.7, -10.0)],
              "comp": "acompressor=threshold=-18dB:ratio=5:attack=3:release=60:makeup=3",
              "label": "Phone / Radio", "band": (300, 3400)},
    "cinematic": {"eq": [(80, 1.0, 4.0), (180, 1.0, 2.0), (450, 1.0, -2.5), (3200, 1.4, 2.0), (11000, 1.5, 2.0)],
                  "comp": "acompressor=threshold=-23dB:ratio=4:attack=8:release=160:makeup=4",
                  "label": "Cinematic Trailer"},
}
ALIASES = {"deep": "documentary", "doc": "documentary", "warm": "podcast", "crisp": "studio", "radio": "phone",
           "trailer": "cinematic", "movie": "cinematic"}


def _yes(v, d="haan"):
    return str(v if v not in (None, "") else d).strip().lower() in ("haan", "ha", "yes", "y", "1", "on", "true")


def preset_name(style):
    p = str((style or {}).get("voice_preset") or "documentary").strip().lower()
    p = ALIASES.get(p, p)
    return p if p in PRESETS else "documentary"


def _eq(eqs):
    return [f"equalizer=f={f}:t=q:w={w}:g={g}" for f, w, g in eqs]


def chain(style, recorded=True, level="full", noise_db=None):
    """ffmpeg -af string. level: full | safe | min."""
    st = style or {}
    pr = PRESETS[preset_name(st)]
    p = ["highpass=f=70" if not _yes(st.get("voice_deplosive", "haan")) else "highpass=f=85"]
    if recorded and _yes(st.get("voice_denoise", "haan")):
        nf = noise_db if noise_db is not None else -45
        nf = max(-80, min(-20, nf))
        if level == "full":
            p.append(f"afftdn=nr=14:nf={nf:.0f}:tn=1")
            p.append("anlmdn=s=0.0008:p=0.002:r=0.006")
        else:
            p.append(f"afftdn=nr=12:nf={nf:.0f}")
    if recorded and _yes(st.get("voice_dereverb", "haan")) and level != "min":
        # goonj ki poonchh (tail) ko neeche dabana: halka expander/gate
        p.append("agate=threshold=0.012:ratio=2.5:range=0.25:attack=4:release=180:knee=4")
    if recorded and _yes(st.get("voice_breath", "haan")) and level == "full":
        p.append("agate=threshold=0.02:ratio=1.8:range=0.4:attack=2:release=90")
    if _yes(st.get("voice_deplosive", "haan")) and level != "min":
        p.append("equalizer=f=120:t=q:w=0.8:g=-1.5")
    if "band" in pr:
        p += [f"highpass=f={pr['band'][0]}", f"lowpass=f={pr['band'][1]}"]
    p += _eq(pr["eq"])
    if _yes(st.get("voice_deesser", "haan")):
        p.append("deesser=i=0.4:m=0.5:f=0.5")
    p.append(pr["comp"])
    if level == "full" and "band" not in pr:
        p.append("aexciter=amount=1.5:drive=4:freq=6000:ceil=16000:blend=0")
    p.append("alimiter=limit=0.93:attack=3:release=60")
    return ",".join(p)


def _noise_db(src):
    try:
        import numpy as np
        from voice import load_wav, SR
        x = load_wav(src)
        hop = int(0.02 * SR); n = len(x) // hop
        if n < 20:
            return None
        e = np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1))
        return float(20 * np.log10(max(1e-5, np.percentile(e, 10))))
    except Exception:
        return None


def _run(src, out, af, sr):
    r = subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(src), "-vn", "-ac", "1", "-ar", str(sr),
                        "-af", af, str(out)], capture_output=True, text=True, timeout=600)
    return r.returncode == 0 and Path(out).exists() and Path(out).stat().st_size > 1000, (r.stderr or "")[-200:]


def master_file(src, style, work, recorded=True, out_name="voice_master.wav"):
    """Recording / voice file -> mastered wav (lambai same, jab tak silence_trim band). Fail = None."""
    if not _yes((style or {}).get("voice_master", "haan")):
        return None
    try:
        from voice import SR
    except Exception:
        SR = 44100
    out = Path(work) / out_name
    nd = _noise_db(src) if recorded else None
    for lvl in ("full", "safe", "min"):
        ok, err = _run(src, out, chain(style, recorded, lvl, nd), SR)
        if ok:
            log(f"  🎙 awaaz master ✓ ({PRESETS[preset_name(style)]['label']}, {lvl})")
            return out
        log(f"  (awaaz master {lvl} nahi chala: {err[:90]})", show=False)
    return None


def trim_silence(src, style, work, max_gap=0.45):
    """Lambi chuppi ko max_gap tak chhota (sirf audio-only recording ke liye). Fail = src."""
    if not _yes((style or {}).get("voice_silence_trim", "nahi"), "nahi"):
        return Path(src)
    out = Path(work) / "voice_trim.wav"
    af = (f"silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.1:"
          f"stop_periods=-1:stop_duration={max_gap}:stop_threshold=-45dB:stop_silence={max_gap}")
    try:
        r = subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(src), "-af", af, str(out)],
                           capture_output=True, text=True, timeout=300)
        if r.returncode == 0 and out.exists() and out.stat().st_size > 1000:
            log("  ✂️ lambi chuppi chhoti ki")
            return out
    except Exception:
        pass
    return Path(src)


def polish_tts(wav, style):
    """AI awaaz (Gemini/Piper/Kokoro) pe halka master – in-place. Fail = kuch nahi badla."""
    st = style or {}
    if not (_yes(st.get("voice_master", "haan")) and _yes(st.get("voice_tts_polish", "haan"))):
        return False
    wav = Path(wav)
    tmp = wav.with_name(wav.stem + "_pol.wav")
    try:
        from voice import SR
    except Exception:
        SR = 44100
    pr = PRESETS[preset_name(st)]
    if "band" in pr:                       # phone preset TTS pe bhi
        af = chain(st, recorded=False, level="safe")
    else:
        eqs = [(f, w, round(g * 0.5, 2)) for f, w, g in pr["eq"]]     # TTS pehle se saaf – aadha EQ
        af = ",".join(["highpass=f=60"] + _eq(eqs) + (["deesser=i=0.3"] if _yes(st.get("voice_deesser", "haan")) else [])
                      + ["acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=1.5",
                         "alimiter=limit=0.93:attack=3:release=60"])
    try:
        ok, _ = _run(wav, tmp, af, SR)
        if ok:
            os.replace(tmp, wav)
            return True
    except Exception as e:
        log(f"  (TTS polish skip: {str(e)[:60]})", show=False)
    try:
        if tmp.exists():
            tmp.unlink()
    except Exception:
        pass
    return False
