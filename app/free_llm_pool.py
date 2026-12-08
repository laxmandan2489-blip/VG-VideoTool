"""v9.8 FREE MULTI-API & DUAL-GPU ROUTER (zero single-API dependency).

Priority:
  1. Local GPU Ollama (if OLLAMA_URL env/key is active, e.g. Kaggle T4 GPU 0) -> 0 API limit
  2. Free Cloud Multi-API Failover:
     - Mistral (MISTRAL_API_KEY)
     - NVIDIA NIM (NVIDIA_API_KEY - supports Vision & Text)
     - Groq (GROQ_API_KEY)
     - OpenRouter :free (OPENROUTER_API_KEY)
     - Gemini Key Pool (GEMINI_API_KEY / GEMINI_API_KEYS)
  3. Free Cloud Image (bina GPU):
     - Cloudflare Workers AI (@cf/black-forest-labs/flux-1-schnell)
     - HuggingFace Inference (FLUX.1-schnell)
     - Pollinations (flux)

style.txt toggle: free_llm_pool = haan (default) | nahi
"""
import base64
import io
import json
import os
import re
import urllib.parse
import requests

from common import log


def enabled(style=None):
    v = str((style or {}).get("free_llm_pool", "haan")).strip().lower()
    return v not in ("nahi", "no", "false", "0", "off")


def _split_keys(val):
    return [x.strip() for x in str(val or "").split(",") if x.strip()]


def _to_b64_jpg(img_bytes, max_px=512):
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        im.thumbnail((max_px, max_px))
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=80)
        return base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:
        return base64.b64encode(img_bytes).decode("ascii")


def _parse_json_obj(text):
    if not text:
        return None
    m = re.search(r"\{[\s\S]*\}", str(text))
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def _openai_chat(base_url, api_key, model, messages, timeout=30, max_tokens=256, extra_headers=None):
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    if extra_headers:
        headers.update(extra_headers)
    r = requests.post(
        f"{base_url.rstrip('/')}/chat/completions",
        headers=headers,
        json={
            "model": model,
            "messages": messages,
            "temperature": 0.1,
            "max_tokens": max_tokens,
        },
        timeout=timeout,
    )
    if not r.ok:
        return None, f"HTTP {r.status_code}"
    txt = ((r.json().get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    return txt.strip(), None


def ask_vision_pool(prompt, raw_imgs, keys=None, style=None, timeout=30):
    """Try Ollama Vision (if GPU ON) -> NVIDIA NIM Vision -> OpenRouter :free Vision -> None."""
    if not enabled(style) or not raw_imgs:
        return None
    keys = keys or {}
    b64_list = [_to_b64_jpg(r, max_px=384) for r in raw_imgs[:3]]
    content = [{"type": "text", "text": prompt}]
    for k, b64 in enumerate(b64_list, 1):
        content.append({"type": "text", "text": f"Candidate {k}:"})
        content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}})
    msgs = [{"role": "user", "content": content}]

    # 1. Local / Kaggle GPU Ollama (0 API limit)
    ollama_url = str(keys.get("OLLAMA_URL") or os.environ.get("OLLAMA_URL") or "").strip()
    if ollama_url:
        try:
            r = requests.post(
                f"{ollama_url.rstrip('/')}/api/chat",
                json={
                    "model": os.environ.get("OLLAMA_VISION_MODEL", "qwen2.5vl:7b"),
                    "messages": [{"role": "user", "content": prompt, "images": b64_list}],
                    "stream": False,
                },
                timeout=timeout,
            )
            if r.ok:
                txt = ((r.json().get("message") or {}).get("content")) or ""
                obj = _parse_json_obj(txt)
                if isinstance(obj, dict):
                    return obj
        except Exception as e:
            log(f"  free_llm_pool ollama vision fallback: {str(e)[:70]}", show=True)

    # 2. NVIDIA NIM Vision (Free Tier, 40 RPM)
    for nkey in _split_keys(keys.get("NVIDIA_API_KEY") or os.environ.get("NVIDIA_API_KEY")):
        for model in ("nvidia/nemotron-3.5-super-vl-120b-a12b", "meta/llama-3.2-11b-vision-instruct"):
            try:
                txt, err = _openai_chat("https://integrate.api.nvidia.com/v1", nkey, model, msgs, timeout=timeout, max_tokens=160)
                if txt:
                    obj = _parse_json_obj(txt)
                    if isinstance(obj, dict):
                        return obj
            except Exception as e:
                log(f"  free_llm_pool nvidia vision skip: {str(e)[:60]}", show=True)

    # 3. OpenRouter :free Vision
    for okey in _split_keys(keys.get("OPENROUTER") or keys.get("OPENROUTER_API_KEY") or os.environ.get("OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY")):
        for model in ("google/gemma-3-27b-it:free", "qwen/qwen2.5-vl-32b-instruct:free"):
            try:
                txt, err = _openai_chat(
                    "https://openrouter.ai/api/v1",
                    okey,
                    model,
                    msgs,
                    timeout=timeout,
                    max_tokens=160,
                    extra_headers={"HTTP-Referer": "https://github.com/laxmandan2489-blip/VG-VideoTool"},
                )
                if txt:
                    obj = _parse_json_obj(txt)
                    if isinstance(obj, dict):
                        return obj
            except Exception as e:
                log(f"  free_llm_pool openrouter vision skip: {str(e)[:60]}", show=True)

    return None


def ask_text_pool(prompt, keys=None, style=None, timeout=25, max_tokens=512):
    """Multi-API text failover: Ollama (GPU) -> Mistral -> Groq -> OpenRouter :free."""
    if not enabled(style):
        return None
    keys = keys or {}
    msgs = [{"role": "user", "content": prompt}]

    ollama_url = str(keys.get("OLLAMA_URL") or os.environ.get("OLLAMA_URL") or "").strip()
    if ollama_url:
        try:
            r = requests.post(
                f"{ollama_url.rstrip('/')}/api/chat",
                json={
                    "model": os.environ.get("OLLAMA_TEXT_MODEL", "qwen2.5:7b"),
                    "messages": msgs,
                    "stream": False,
                },
                timeout=timeout,
            )
            if r.ok:
                txt = ((r.json().get("message") or {}).get("content")) or ""
                if txt.strip():
                    return txt.strip()
        except Exception as e:
            log(f"  free_llm_pool ollama text fallback: {str(e)[:70]}", show=True)

    providers = [
        ("https://api.mistral.ai/v1", keys.get("MISTRAL_API_KEY") or os.environ.get("MISTRAL_API_KEY") or os.environ.get("MISTRAL_KEY"), "mistral-small-latest"),
        ("https://api.groq.com/openai/v1", keys.get("GROQ") or keys.get("GROQ_API_KEY") or os.environ.get("GROQ_KEY") or os.environ.get("GROQ_API_KEY"), "llama-3.3-70b-versatile"),
        ("https://openrouter.ai/api/v1", keys.get("OPENROUTER") or keys.get("OPENROUTER_API_KEY") or os.environ.get("OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY"), "meta-llama/llama-3.3-70b-instruct:free"),
    ]
    for base, kstr, model in providers:
        for k in _split_keys(kstr):
            try:
                txt, _ = _openai_chat(base, k, model, msgs, timeout=timeout, max_tokens=max_tokens)
                if txt:
                    return txt
            except Exception as e:
                log(f"  free_llm_pool text skip ({model}): {str(e)[:60]}", show=True)
    return None


def generate_free_cloud_image(prompt, out_path, width=1024, height=576, keys=None, style=None, timeout=45):
    """Bina GPU Free Cloud AI Image fallback: Cloudflare Flux -> HuggingFace -> Pollinations."""
    if not enabled(style) or not prompt:
        return None
    keys = keys or {}

    # 1. HuggingFace Serverless Inference (FLUX.1-schnell)
    for hfk in _split_keys(keys.get("HF_TOKEN") or os.environ.get("HF_TOKEN")):
        try:
            r = requests.post(
                "https://api-inference.huggingface.co/models/black-forest-labs/FLUX.1-schnell",
                headers={"Authorization": f"Bearer {hfk}"},
                json={"inputs": prompt},
                timeout=timeout,
            )
            if r.ok and len(r.content) > 4000:
                with open(out_path, "wb") as f:
                    f.write(r.content)
                return out_path
        except Exception as e:
            log(f"  free_llm_pool HF image skip: {str(e)[:60]}", show=True)

    # 2. Pollinations Flux (zero key fallback)
    try:
        enc = urllib.parse.quote(prompt[:350])
        url = f"https://image.pollinations.ai/prompt/{enc}?width={width}&height={height}&nologo=true&model=flux"
        r = requests.get(url, timeout=timeout)
        if r.ok and len(r.content) > 4000:
            with open(out_path, "wb") as f:
                f.write(r.content)
            return out_path
    except Exception as e:
        log(f"  free_llm_pool Pollinations skip: {str(e)[:60]}", show=True)

    return None
