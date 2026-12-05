"""v8.3 LOCAL BRAIN — sab API (Gemini, GitHub Models, Groq, NVIDIA, Google Translate, TTS) band ho jaayein tab bhi
video bane. Sab kuch GitHub ke apne CPU par, bina key, bina kisi company ki API:

  dimaag (script likhna, line samajhna, JSON)  -> llama.cpp + Qwen2.5-3B-Instruct (GGUF, ~1.9 GB)
  Hindi -> English (visual khoj ke liye)        -> wahi local model
  awaaz (jab Gemini TTS + Microsoft edge-tts dono band) -> Piper (hi_IN, CPU par tez)
  AI photo                                     -> cloud_visuals._try_local_ai (LCM Dreamshaper)
  photo/clip ki jaanch                         -> CLIP (aankh.py, pehle se)

Model files kahan se: pehle AAPKI GitHub repo ke Release 'local-models' (GITHUB_PE_HAATH_SE_BADLO/
local_models_mirror.yml ek baar chalao) -> phir Hugging Face. Release me copy ho gayi to Hugging Face band ho
tab bhi chalega.

style.txt:
  local_brain = haan        (API band hon to local; nahi = purana tareeka)
  sirf_local = nahi         (haan = jaan-boojh kar SAARI API chhod do – test: kya bina API video banti hai?)
  local_brain_model = 3b    (7b = behtar Hindi, ~2x dheema, 4.7 GB)
  local_brain_minutes = 15  (ek video me local dimaag ka max samay)
"""
import json
import os
import shutil
import subprocess
import threading
import time
import zipfile
from pathlib import Path

try:
    from common import TOOL, log
except Exception:                                   # test / bahar se
    TOOL = Path(__file__).resolve().parent.parent

    def log(m, show=True):
        print(m)

CACHE = Path(os.environ.get("VG_LOCAL_CACHE") or (Path.home() / ".cache" / "vg_local"))
PORT = int(os.environ.get("VG_LOCAL_PORT") or 8765)
MODELS = {
    "3b": ("Qwen2.5-3B-Instruct-Q4_K_M.gguf", [
        "https://huggingface.co/bartowski/Qwen2.5-3B-Instruct-GGUF/resolve/main/Qwen2.5-3B-Instruct-Q4_K_M.gguf",
        "https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/resolve/main/qwen2.5-3b-instruct-q4_k_m.gguf"]),
    "7b": ("Qwen2.5-7B-Instruct-Q4_K_M.gguf", [
        "https://huggingface.co/bartowski/Qwen2.5-7B-Instruct-GGUF/resolve/main/Qwen2.5-7B-Instruct-Q4_K_M.gguf"]),
}
PIPER_VOICES = {
    "pratham": "hi/hi_IN/pratham/medium/hi_IN-pratham-medium",
    "rohan": "hi/hi_IN/rohan/medium/hi_IN-rohan-medium",
}
ST = {"proc": None, "py": None, "dead": False, "why": "", "spent": 0.0, "calls": 0, "lock": threading.Lock(),
      "ready_t": 0.0, "piper": None, "piper_dead": False, "announced": False}


# ------------------------------------------------------------------ switches
def _style():
    d = {}
    try:
        env = os.environ.get("VG_STYLE_JSON")
        if env:
            j = json.loads(env)
            if isinstance(j, dict):
                d.update({str(k).lower(): str(v) for k, v in j.items()})
    except Exception:
        pass
    try:
        sp = TOOL / "style.txt"
        if sp.exists():
            for ln in sp.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
                if "=" in ln and not ln.strip().startswith("#"):
                    k, v = ln.split("=", 1)
                    d.setdefault(k.strip().lower(), v.split("(")[0].split("#")[0].strip())
    except Exception:
        pass
    return d


def _yes(v, default=True):
    if v is None or str(v).strip() == "":
        return default
    return str(v).strip().lower() not in ("nahi", "no", "off", "0", "false", "band")


def enabled():
    return _yes(_style().get("local_brain"), True) and os.name != "nt" or sirf_local()


def sirf_local():
    """Test switch: saari bahar ki AI API chhod do."""
    return _yes(_style().get("sirf_local"), False) or str(os.environ.get("VG_SIRF_LOCAL", "")).strip() == "1"


def _budget():
    try:
        return max(2.0, float(_style().get("local_brain_minutes") or 15)) * 60
    except Exception:
        return 900.0


# ------------------------------------------------------------------ downloads
def _gh_repo():
    return os.environ.get("GITHUB_REPOSITORY") or "laxmandan2489-blip/VG-VideoTool"


def _urls(fname, extra):
    own = f"https://github.com/{_gh_repo()}/releases/download/local-models/{fname}"
    env = os.environ.get("VG_LOCAL_MODEL_BASE")
    out = ([f"{env.rstrip('/')}/{fname}"] if env else []) + [own] + list(extra)
    return out


def _download(urls, dest, min_bytes=100_000, timeout=900):
    import requests
    dest = Path(dest)
    if dest.exists() and dest.stat().st_size >= min_bytes:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    hdr = {"User-Agent": "VG-VideoTool/8.3 (local brain)"}
    hf = os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_TOKEN") or ""
    for u in urls:
        t0 = time.time()
        try:
            h = dict(hdr)
            if hf and "huggingface.co" in u:
                h["Authorization"] = f"Bearer {hf.split(',')[0].strip()}"
            with requests.get(u, headers=h, stream=True, timeout=(20, 120), allow_redirects=True) as r:
                if r.status_code != 200:
                    continue
                with open(tmp, "wb") as f:
                    for ch in r.iter_content(1 << 20):
                        f.write(ch)
                        if time.time() - t0 > timeout:
                            raise TimeoutError("download bahut dheema")
            if tmp.stat().st_size >= min_bytes:
                tmp.replace(dest)
                log(f"   🧠 local: {dest.name} mila ({dest.stat().st_size / 1e6:.0f} MB, {time.time() - t0:.0f}s, "
                    f"{'aapki repo' if 'github.com' in u else u.split('/')[2]})")
                return dest
        except Exception as e:
            log(f"   (local download {u.split('/')[2]} fail: {str(e)[:80]})", show=False)
        try:
            tmp.unlink()
        except Exception:
            pass
    return None


def _llama_bin():
    """llama.cpp ka taiyaar CPU 'llama-server' (GitHub release se, compile nahi)."""
    for p in [shutil.which("llama-server"), *CACHE.glob("llama*/**/llama-server")]:
        if p and Path(p).exists():
            return Path(p)
    import requests
    import re
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    hdr = {"User-Agent": "VG-VideoTool/8.3", "Accept": "application/vnd.github+json"}
    if tok:
        hdr["Authorization"] = f"Bearer {tok}"
    urls = []
    for rel in (f"https://api.github.com/repos/{_gh_repo()}/releases/tags/local-models",
                "https://api.github.com/repos/ggml-org/llama.cpp/releases/latest"):
        try:
            j = requests.get(rel, headers=hdr, timeout=30).json()
            for a in j.get("assets") or []:
                n = a.get("name", "")
                if re.search(r"bin-ubuntu-x64\.(zip|tar\.gz)$", n) and "vulkan" not in n and "cuda" not in n:
                    urls.append(a["browser_download_url"])
        except Exception:
            pass
    if not urls:
        return None
    for u in urls:
        z = CACHE / Path(u).name
        if not _download([u], z, min_bytes=1_000_000, timeout=300):
            continue
        out = CACHE / ("llama_" + z.name.split(".")[0])
        try:
            if z.suffix == ".zip":
                with zipfile.ZipFile(z) as zf:
                    zf.extractall(out)
            else:
                import tarfile
                with tarfile.open(z) as tf:
                    tf.extractall(out)
        except Exception as e:
            log(f"   (llama.cpp extract fail: {e})", show=False)
            continue
        for p in out.rglob("llama-server"):
            p.chmod(0o755)
            return p
    return None


# ------------------------------------------------------------------ LLM server
def _start():
    if ST["proc"] is not None or ST["py"] is not None:
        return True
    if ST["dead"]:
        return False
    t0 = time.time()
    key = "7b" if str(_style().get("local_brain_model", "3b")).lower().startswith("7") else "3b"
    fname, extra = MODELS[key]
    log(f"   🧠 LOCAL BRAIN chalu ho raha hai (bina API) – model {key} …", show=True)
    model = _download(_urls(fname, extra), CACHE / fname, min_bytes=500_000_000)
    if not model:
        ST.update(dead=True, why="model download nahi hua")
        log("   ⚠️ local brain: model nahi mila (Release 'local-models' / Hugging Face) – rules se kaam", show=True)
        return False
    threads = str(max(2, os.cpu_count() or 4))
    exe = None
    try:
        exe = _llama_bin()
    except Exception as e:
        log(f"   (llama-server nahi mila: {e})", show=False)
    if exe:
        env = dict(os.environ, LD_LIBRARY_PATH=f"{exe.parent}:{os.environ.get('LD_LIBRARY_PATH', '')}")
        try:
            ST["proc"] = subprocess.Popen([str(exe), "-m", str(model), "-c", "8192", "-t", threads, "--host",
                                           "127.0.0.1", "--port", str(PORT), "-np", "1"],
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
            import requests
            for _ in range(180):
                time.sleep(1)
                if ST["proc"].poll() is not None:
                    break
                try:
                    if requests.get(f"http://127.0.0.1:{PORT}/health", timeout=2).status_code == 200:
                        ST["ready_t"] = time.time() - t0
                        log(f"   🧠 local brain taiyaar (llama.cpp, {ST['ready_t']:.0f}s)", show=True)
                        return True
                except Exception:
                    pass
        except Exception as e:
            log(f"   (llama-server start fail: {e})", show=False)
        try:
            if ST["proc"]:
                ST["proc"].kill()
        except Exception:
            pass
        ST["proc"] = None
    # doosra raasta: llama-cpp-python (CPU wheel, compile nahi)
    try:
        try:
            import llama_cpp  # noqa
        except Exception:
            subprocess.run(["python3", "-m", "pip", "install", "-q", "--prefer-binary", "llama-cpp-python",
                            "--extra-index-url", "https://abetlen.github.io/llama-cpp-python/whl/cpu"],
                           timeout=420, capture_output=True)
        from llama_cpp import Llama
        ST["py"] = Llama(model_path=str(model), n_ctx=8192, n_threads=int(threads), verbose=False)
        ST["ready_t"] = time.time() - t0
        log(f"   🧠 local brain taiyaar (llama-cpp-python, {ST['ready_t']:.0f}s)", show=True)
        return True
    except Exception as e:
        ST.update(dead=True, why=f"llama start fail: {str(e)[:80]}")
        log(f"   ⚠️ local brain shuru nahi hua ({str(e)[:80]}) – rules se kaam", show=True)
        return False


def stop():
    try:
        if ST["proc"]:
            ST["proc"].kill()
    except Exception:
        pass
    ST["proc"] = None


def ask(prompt, json_mode=False, temperature=0.6, max_tokens=None, system=None, force=False):
    """Local model se jawab (text) ya None. Kabhi exception bahar nahi."""
    if not (enabled() or force):
        return None
    if ST["spent"] >= _budget():
        if ST["calls"] >= 0 and not ST.get("budget_logged"):
            ST["budget_logged"] = True
            log(f"   ⏱ local brain ka samay khatam ({_budget() / 60:.0f} min) – aage rules se", show=True)
        return None
    with ST["lock"]:
        if not _start():
            return None
        t0 = time.time()
        sysmsg = system or ("You are a precise assistant for a Hindi YouTube documentary tool. "
                            + ("Reply with ONE valid JSON value only, no markdown, no explanation." if json_mode else
                               "Follow the requested format exactly."))
        mt = int(max_tokens or (1400 if json_mode else 2600))
        msgs = [{"role": "system", "content": sysmsg}, {"role": "user", "content": str(prompt)[:24000]}]
        try:
            if ST["proc"] is not None:
                import requests
                body = {"messages": msgs, "temperature": float(temperature), "max_tokens": mt, "stream": False}
                if json_mode:
                    body["response_format"] = {"type": "json_object"}
                r = requests.post(f"http://127.0.0.1:{PORT}/v1/chat/completions", json=body,
                                  timeout=max(60, min(600, _budget() - ST["spent"])))
                if r.status_code != 200 and json_mode:      # purana server json_object na samjhe
                    body.pop("response_format", None)
                    r = requests.post(f"http://127.0.0.1:{PORT}/v1/chat/completions", json=body, timeout=600)
                txt = ((r.json().get("choices") or [{}])[0].get("message") or {}).get("content") or ""
            else:
                kw = {"messages": msgs, "temperature": float(temperature), "max_tokens": mt}
                if json_mode:
                    kw["response_format"] = {"type": "json_object"}
                out = ST["py"].create_chat_completion(**kw)
                txt = ((out.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
            ST["calls"] += 1
            dt = time.time() - t0
            if not ST["announced"]:
                ST["announced"] = True
                log(f"   🧠 Gemini/API nahi – LOCAL BRAIN se kaam (pehla jawab {dt:.0f}s)", show=True)
            return txt.strip() or None
        except Exception as e:
            log(f"   (local brain jawab fail: {str(e)[:100]})", show=False)
            return None
        finally:
            ST["spent"] += time.time() - t0


def translate_lines(lines):
    """Hindi lines -> English (ek hi call). Return list ya None."""
    lines = [str(x or "") for x in lines]
    if not lines:
        return []
    p = ("Translate each Hindi line to simple English (keep names, numbers, years exactly). Return JSON: "
         '{"en": ["...", "..."]} with exactly ' + str(len(lines)) + " items in the same order.\n\n"
         + "\n".join(f"{i + 1}. {t}" for i, t in enumerate(lines)))
    txt = ask(p, json_mode=True, temperature=0.1, max_tokens=60 * len(lines) + 200)
    if not txt:
        return None
    try:
        import re
        t = re.sub(r"```(?:json)?", "", txt)
        j = json.loads(t[t.find("{"):t.rfind("}") + 1])
        en = [str(x) for x in (j.get("en") or [])]
        if len(en) == len(lines):
            return en
    except Exception:
        pass
    return None


# ------------------------------------------------------------------ Piper (awaaz)
def piper_tts(text, out_wav, voice=None):
    """Hindi text -> wav (Piper, CPU). Return Path ya None."""
    if ST["piper_dead"]:
        return None
    try:
        if ST["piper"] is None:
            try:
                import piper  # noqa
            except Exception:
                subprocess.run(["python3", "-m", "pip", "install", "-q", "piper-tts"], timeout=300, capture_output=True)
            from piper import PiperVoice
            vname = (voice or _style().get("local_awaaz") or "rohan").strip().lower()
            rel = PIPER_VOICES.get(vname, PIPER_VOICES["rohan"])
            base = Path(rel).name
            hf = "https://huggingface.co/rhasspy/piper-voices/resolve/main/"
            onnx = _download(_urls(base + ".onnx", [hf + rel + ".onnx"]), CACHE / (base + ".onnx"), min_bytes=1_000_000)
            cfg = _download(_urls(base + ".onnx.json", [hf + rel + ".onnx.json"]), CACHE / (base + ".onnx.json"),
                            min_bytes=200)
            if not (onnx and cfg):
                if vname != "pratham":
                    return piper_tts(text, out_wav, "pratham")
                ST["piper_dead"] = True
                return None
            ST["piper"] = PiperVoice.load(str(onnx), config_path=str(cfg))
            log(f"   🗣 local awaaz (Piper {base}) taiyaar – bina API", show=True)
        import wave
        with wave.open(str(out_wav), "wb") as wf:
            v = ST["piper"]
            if hasattr(v, "synthesize_wav"):
                v.synthesize_wav(str(text), wf)
            else:
                v.synthesize(str(text), wf)
        return Path(out_wav) if Path(out_wav).exists() and Path(out_wav).stat().st_size > 2000 else None
    except Exception as e:
        ST["piper_dead"] = True
        log(f"   ⚠️ local awaaz (Piper) fail: {str(e)[:100]}", show=True)
        return None


def report():
    if not ST["calls"] and not ST["piper"]:
        return ""
    return (f"🧠 Local Brain: {ST['calls']} jawab, {ST['spent'] / 60:.1f} min"
            + (" + local awaaz" if ST["piper"] else ""))
