import re
"""v4.31 100% FREE ULTRA-REALISTIC CLOUD AI VISUAL GENERATOR (Zero GPU, Zero Card).

Engine Priority (all 100% FREE, zero international card):
  1. Cloudflare Workers AI (@cf/black-forest-labs/flux-1-schnell — 10,000 Neurons/day FREE, no card!)
     - Direct API using CF_API_TOKEN + CF_ACCOUNT_ID (or Worker proxy /ai-image using TG_TOKEN + env.AI binding)
  2. ComfyUI Bridge (optional: COMFYUI_URL)
  3. Pollinations.ai (gen.pollinations.ai with free POLLINATIONS_API_KEY + legacy image.pollinations.ai fallback)
  4. Hugging Face Free Inference API (optional: HF_TOKEN for FLUX.1-schnell)

All generated visuals are cached by prompt hash and returned as crisp 9:16 or 16:9 35mm documentary photographs.
"""
import base64
import hashlib
import io
import json
import os
import time
import urllib.parse
from pathlib import Path

from common import log

_DEFAULT_CF_ACCOUNT_ID = "79108b20de09ead3bfff43e738f1b8b9"
_WARNED_ONCE = False
_DEAD = set()
_FAILS = {}        # v8.1: har service lagatar kitni baar fail
ERRS = {}          # v5.3: har engine ki aakhri galti alag (pehle sirf aakhri wali dikhti thi – FLUX ki wajah chhup jaati thi)


def _why(code, text=""):
    t = str(text or "")
    if "4006" in t or "daily free allocation" in t.lower():
        return "aaj ki free limit khatam (kal subah ~5:30 IST reset)"
    if code == 429:
        return "temporary rate limit (429) – ruk ke retry karega"
    if code in (401, 403):
        return "token galat / permission nahi (CF_API_TOKEN me Workers AI permission chahiye)"
    if code == 410:
        return "model Cloudflare ne band kar diya"
    if code == 402:
        return "paid ho gaya (free nahi)"
    if code == 400:
        return "request galat (400)"
    return f"HTTP {code}"


def _svc_fail(name, err):
    """v8.1 circuit breaker: band/limit wali service is video me dobara nahi (pehle har beat pe 4 service x timeout
    = 10-20 min atak jaata tha)."""
    e = str(err or "")
    perm = any(c in e for c in ("HTTP 401", "HTTP 402", "HTTP 403", "HTTP 404", "HTTP 410", "4006", "daily free",
                                 "deprecated", "no longer supported", "NameResolution", "Failed to resolve",
                                 "Max retries exceeded", "Connection refused", "ConnectTimeout", "credits"))
    _FAILS[name] = _FAILS.get(name, 0) + 1
    if perm or _FAILS[name] >= 3:
        if name not in _DEAD:
            _DEAD.add(name)
            log(f"   ⛔ AI photo service '{name}' is video me band (wajah: {e[:70]})", show=True)


def _svc_ok(name):
    _FAILS[name] = 0


def last_error_summary():
    """Telegram caption ke liye: kaunsa AI engine kyun fail hua."""
    return "; ".join(f"{k}: {v}" for k, v in ERRS.items())[:300]


def _sanitize_scene_for_ai(scene_desc, topic=""):
    """v4.34: Strip text/chart/number/meta triggers so FLUX NEVER draws garbled English, Chinese signs, or fake 'ubscribe'."""
    s = str(scene_desc or "").strip()
    # Remove internal beat/shot markers, subscribe/comment/UI triggers, and raw percentages/numbers
    s = re.sub(r"\b(?:beat|shot)\s*\d+\b", "", s, flags=re.I)
    # v5.0: "like / follow / share" aam shabd hain ("follow the river") – sirf button/UI wale hatao
    s = re.sub(r"\b(?:subscribe(?: button)?|(?:like|share|comment|follow) button|comment section|bell icon|pie chart|bar chart|"
               r"infographic|text overlay|headline|signboard|banner|billboard|logo|watermark)\b", "", s, flags=re.I)
    s = re.sub(r"\b\d+(?:\.\d+)?\s*(?:%|(?:percent|crore|lakh|million|billion)\b)", "", s, flags=re.I)
    s = re.sub(r"[₹$€]\s*[\d,.]+", "", s)
    s = re.sub(r"\s+", " ", s).strip(" ,.-—|")
    if len(s) < 6 and topic:
        s = f"authentic real-world documentary scene about {topic}"
        # v6.1 Positive-Only Anti-Gibberish Guard: remove calendar/screen/plaque/floating-diagram triggers
    # so FLUX.2 renders pure 35mm documentary photography (ZERO '27 Novmier' calendars, fake screens, or floating ships!)
    s = re.sub(r"\b(wall\s+calendar|desk\s+calendar|calendar\s+showing|calendar|computer\s+screen|laptop\s+screen|monitor\s+showing|wooden\s+plaque|award\s+plaque|certificate|infographic|diagram|flowchart|subscribe\s+button|floating\s+numbers?|stacked\s+silhouettes?)\b", "documentary scene", s, flags=re.I)
    s = re.sub(r"\b\d{1,2}\s+(january|february|march|april|may|june|july|august|september|october|november|december)\b", "historic ceremony", s, flags=re.I)
    return s


# v6.6 ANTI-CAMERA GUARD: prompt me "shot on camera / 35mm lens / photojournalism / camera angle" likhne se FLUX
# tasveer me ASLI kamera, lens, tripod ya photographer bana deta tha (Japan ke jahaz ki jagah camera shutter).
# Ye sirf "photography ki bhasha" hatata hai – line ka asli object (jaise CCTV camera) nahi chhedta.
_CAM_META = [
    (r"\b(?:shot|captured|filmed|taken|photographed)\s+(?:on|with|by|using)\s+[^,.;]{0,40}?(?:camera|lens|dslr|film|leica|canon|nikon|sony|arri|red|imax)\b[^,.;]*", ""),
    (r"\b\d{2,3}\s*mm\b(?:\s+(?:lens|film|photo(?:graph)?y?))?", ""),
    (r"\b(?:dslr|mirrorless|full[- ]frame|telephoto|macro|anamorphic|prime|zoom)\s+lens\b", ""),
    (r"\b(?:lens flare|bokeh|film grain|kodak|portra|fujifilm|leica|canon|nikon|arri alexa)\b", ""),
    (r"\bcamera\s+(angle|distance|movement|move|position|view|perspective|shot|framing|height)\b", r"\1"),
    (r"\b(?:close to|towards?|at|into|facing)\s+(?:the\s+)?camera\b", "toward the viewer"),
    (r"\b(?:photojournalis(?:m|t|tic)|press photographer|documentary photographer|cinematographer|camera ?(?:man|crew|operator))\b", ""),
    (r"\b(?:film crew|behind the scenes|on set|film set|tripod|gimbal|clapperboard)\b", ""),
    (r"\bcinematic\s+(?:still|photograph|photo)\b", "realistic scene"),
]


def strip_camera_words(text):
    t = str(text or "")
    for pat, rep in _CAM_META:
        t = re.sub(pat, rep, t, flags=re.I)
    t = re.sub(r"\s*,\s*(?:,\s*)+", ", ", t)
    return re.sub(r"\s{2,}", " ", t).strip(" ,.;")


def _is_indian(text):
    return bool(re.search(
        r"(india|indian|bharat|hindi|delhi|mumbai|kashmir|tata|mahindra|railway|rupee|gst|isro|rbi|kirana|modi|"
        r"bengaluru|chennai|kolkata|pune|jaipur|truck|bihar|punjab|kerala|gujarat|rajasthan|village|desi)",
        str(text or ""), re.I))


_MIL_AI = re.compile(r"\b(soldiers?|army|troops?|military|regiment|infantry|battalion|brigade|commando|platoon|"
                     r"jawans?|war|battle|battlefield|bunker|trench|frontline|sainik)\b|सैनिक|जवान|सेना|फौज|फ़ौज", re.I)


def _doc_prompt(scene_desc, topic="", W=1080, H=1920, raw=False):
    """v5.0: Saaf photoreal prompt. Pehle prompt me "ZERO text, ZERO Chinese, signs, screens..." likha tha –
    FLUX me negative prompt hota hi nahi, ye shabd likhne se ULTA wahi cheezein aati thi. Ab sirf ye likhte hain ki
    kya CHAHIYE. raw=True: Director ka beat prompt (pehle se poora scene) – topic jodte nahi."""
    clean = strip_camera_words(_sanitize_scene_for_ai(scene_desc, topic))
    if not clean:
        return ""
    combined = f"{clean} {topic}"
    loc = "Real Indian location and real Indian people, natural skin texture. " if _is_indian(combined) else ""
    if _MIL_AI.search(combined):
        # v9.0: "real Indian people" + "snow" pe FLUX gaon ke log / aadivasi pahaadi kapdon me bana deta tha. Fauji
        # scene me saaf likho: vardi, helmet, hathiyar, fauji anushasan (positive shabd – FLUX negative nahi samajhta).
        _ind = "Indian Army" if _is_indian(combined) or re.search(r"भारत|indian", combined, re.I) else "army"
        _yr = re.search(r"\b(19[0-8]\d)\b", combined)
        _kit = ("vintage woollen battle-dress uniforms, steel helmets, webbing belts and bolt-action rifles of that era"
                if _yr else "combat helmets, load-bearing vests, boots and service rifles")
        loc = (f"The people are {_ind} soldiers in proper military uniforms with {_kit}, clean-shaven or trimmed "
               "moustache, disciplined professional military posture. ")
        if re.search(r"snow|ice|himalaya|ladakh|glacier|siachen|kargil|rezang|high[- ]altitude", combined, re.I):
            loc += "Snow camouflage parkas and woollen balaclavas over uniforms, high-altitude Himalayan snow. "
        elif re.search(r"desert|thar|rajasthan|sand|longewala|jaisalmer", combined, re.I):
            loc += "Desert khaki combat uniforms, Thar desert sand. "
    frame = ("Vertical 9:16 composition with the main subject large and centered in the middle of the frame. "
             if H > W else "Wide cinematic composition. ")
    ctx = "" if raw or not topic or topic.lower() in clean.lower() else f" Context: {topic}."
    # v6.6: "Shot on a full-frame camera / photojournalism" HATAYA – isi se tasveer me camera ban jaata tha.
    # v9.1 PREMIUM LOOK: ultra-realistic, film jaisa light / texture (camera / lens shabd NAHI – warna camera ban jaata)
    return (f"Ultra-realistic premium documentary still: {clean}.{ctx} {loc}{frame}"
            "Cinematic natural lighting with soft atmospheric depth, rich true-to-life colors, crisp detail on "
            "faces, skin, fabric, metal and terrain, realistic proportions and anatomy, the main subject large and "
            "clear, high-end film look.")


def _save_resized(img_bytes, out_path, W, H, trim_watermark=False):
    from PIL import Image
    with Image.open(io.BytesIO(img_bytes)) as im:
        im = im.convert("RGB")
        iw, ih = im.size
        if iw < 128 or ih < 128:
            return None
        if trim_watermark and iw >= 300 and ih >= 300:
            im = im.crop((0, 0, int(iw * 0.97), int(ih * 0.93)))
            iw, ih = im.size
        # Center-crop to target aspect ratio (9:16 or 16:9) without stretching
        target_ar = W / float(H)
        cur_ar = iw / float(ih)
        if cur_ar > target_ar * 1.02:
            nw = int(ih * target_ar)
            x0 = (iw - nw) // 2
            im = im.crop((x0, 0, x0 + nw, ih))
        elif cur_ar < target_ar * 0.98:
            nh = int(iw / target_ar)
            y0 = (ih - nh) // 2
            im = im.crop((0, y0, iw, y0 + nh))
        up = W / float(im.width)
        im = im.resize((W, H), Image.LANCZOS)
        if up > 1.25:                                   # v5.0: chhoti (crop ki hui) photo badi -> halka sharpen
            from PIL import ImageFilter
            im = im.filter(ImageFilter.UnsharpMask(radius=1.6, percent=70, threshold=2))
        im.save(out_path, format="JPEG", quality=93)
    return str(out_path)


def _try_cloudflare_direct(prompt, out_path, cf_token, cf_account, W=1080, H=1920, timeout=55, seed=None):
    """v5.4: Next-Gen 100% FREE Cloudflare Workers AI — FLUX.2 [klein] 4B (native 9:16/16:9, ~95/day) + FLUX.2 [dev] + FLUX.1-schnell, with Smart 429 3x Retry!"""
    import requests, time as _time
    acc = (cf_account or _DEFAULT_CF_ACCOUNT_ID).strip()
    gw, gh = (1280, 720) if W > H else (768, 1344)
    seed_int = int(seed) % 2147483647 if seed is not None else (abs(hash(prompt)) % 2147483647)

    # Order: FLUX.2 [klein] 4B (multipart, fixed 4 steps — NEVER pass steps!) -> FLUX.2 [dev] (multipart) -> FLUX.1-schnell (JSON)
    # v9.2: FLUX.2 [dev] hataya – 20 step = ek photo me poori din ki free seema kha jaata tha. klein (achhi quality,
    # ~60/din free) khatam -> schnell (~100/din free). Seema HAR ACCOUNT ki alag (pehle account 1 ki seema khatam hote hi
    # model "dead" ho kar account 2/3 kabhi try hi nahi hote the).
    models = [
        ("@cf/black-forest-labs/flux-2-klein-4b", "multipart",
         {"prompt": prompt[:1800], "width": str(gw), "height": str(gh), "seed": str(seed_int)}),
        ("@cf/black-forest-labs/flux-1-schnell", "json",
         {"prompt": prompt[:1800], "steps": 6, "seed": seed_int}),
    ]
    last_err = ""
    for mdl, mode, payload in models:
        _dk = f"{acc}:{mdl}"
        if _dk in _DEAD or mdl in _DEAD:
            continue
        url = f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/{mdl}"
        for attempt in range(3):
            try:
                if mode == "multipart":
                    files = {k: (None, v) for k, v in payload.items()}
                    r = requests.post(url, headers={"Authorization": f"Bearer {cf_token}"}, files=files, timeout=timeout)
                else:
                    r = requests.post(url, headers={"Authorization": f"Bearer {cf_token}", "Content-Type": "application/json"},
                                      json=payload, timeout=timeout)
                if r.status_code == 200:
                    ct = (r.headers.get("content-type") or "").lower()
                    if ct.startswith("image/") and len(r.content) > 8000:
                        return _save_resized(r.content, out_path, W, H)
                    data = r.json()
                    b64 = (data.get("result") or {}).get("image") or data.get("image")
                    if b64:
                        raw = base64.b64decode(b64)
                        if len(raw) > 8000:
                            return _save_resized(raw, out_path, W, H)
                    last_err = f"{mdl} empty image"
                    break
                txt_low = (r.text or "").lower()
                last_err = f"{mdl} HTTP {r.status_code}: {r.text[:110]}"
                ERRS["Cloudflare " + mdl.split("/")[-1]] = _why(r.status_code, r.text)
                # Genuine daily neuron limit (4006 / daily free allocation) or auth/gone -> mark dead
                if "4006" in txt_low or "daily free allocation" in txt_low or "neuron" in txt_low:
                    if "4006" in txt_low or "daily free allocation" in txt_low:
                        _DEAD.update({f"{acc}:{m_}" for m_, _mo, _p in models})   # is account ki din ki seema poori
                    else:
                        _DEAD.add(_dk)
                    break
                if r.status_code in (401, 403, 404, 410):
                    _DEAD.add(_dk)
                    break
                # Temporary busy / rate-limit 429 or 5xx -> wait & retry up to 3x (v5.4 fix!)
                if r.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                    _time.sleep(2.5 * (attempt + 1))
                    continue
                break
            except Exception as e:
                last_err = f"{mdl}: {str(e)[:90]}"
                if attempt < 2:
                    _time.sleep(2.0)
                    continue
                break
    raise RuntimeError(f"CF Direct failed ({last_err})")


def _try_cloudflare_worker_proxy(prompt, out_path, worker_url, tg_token, W=1080, H=1920, timeout=45):
    """Call user's own vg-bots Cloudflare Worker /ai-image route (uses free Workers AI binding, zero extra secrets!)."""
    import requests
    gw, gh = (1024, 576) if W > H else (768, 1344)
    r = requests.post(
        worker_url.rstrip("/") + "/ai-image",
        headers={"X-VG-Auth": tg_token, "Content-Type": "application/json"},
        json={"prompt": prompt[:1800], "steps": 6},
        timeout=timeout,
    )
    if r.status_code != 200:
        raise RuntimeError(f"CF Worker /ai-image HTTP {r.status_code}: {r.text[:100]}")
    if r.headers.get("content-type", "").lower().startswith("image/") and len(r.content) > 8000:
        return _save_resized(r.content, out_path, W, H)
    data = r.json()
    b64 = data.get("image")
    if b64:
        raw = base64.b64decode(b64)
        if len(raw) > 8000:
            return _save_resized(raw, out_path, W, H)
    return None


def _try_comfyui(prompt, out_path, comfy_url, W=768, H=1344, timeout=120):
    import requests
    base = comfy_url.rstrip("/")
    r = requests.get(f"{base}/system_stats", timeout=3)
    r.raise_for_status()
    obj = requests.get(f"{base}/object_info/CheckpointLoaderSimple", timeout=5).json()
    ckpts = obj.get("CheckpointLoaderSimple", {}).get("input", {}).get("required", {}).get("ckpt_name", [[]])[0]
    if not ckpts:
        return None
    wf = {
        "3": {"class_type": "KSampler", "inputs": {
            "seed": int(time.time()) % 9999999, "steps": 18, "cfg": 6.5,
            "sampler_name": "euler", "scheduler": "normal", "denoise": 1.0,
            "model": ["4", 0], "positive": ["6", 0], "negative": ["7", 0], "latent_image": ["5", 0],
        }},
        "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": ckpts[0]}},
        "5": {"class_type": "EmptyLatentImage", "inputs": {"width": W, "height": H, "batch_size": 1}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["4", 1]}},
        "7": {"class_type": "CLIPTextEncode", "inputs": {
            "text": "text, watermark, subtitle, logo, cartoon, anime, blurry, deformed", "clip": ["4", 1],
        }},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
        "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": "VG_v431", "images": ["8", 0]}},
    }
    resp = requests.post(f"{base}/prompt", json={"prompt": wf}, timeout=15).json()
    pid = resp.get("prompt_id")
    if not pid:
        return None
    deadline = time.time() + timeout
    while time.time() < deadline:
        time.sleep(2.0)
        hist = requests.get(f"{base}/history/{pid}", timeout=10).json()
        if pid in hist:
            outs = hist[pid].get("outputs", {}).get("9", {}).get("images", [])
            if outs:
                fn = outs[0]["filename"]
                sf = outs[0].get("subfolder", "")
                img_r = requests.get(f"{base}/view", params={"filename": fn, "subfolder": sf, "type": "output"}, timeout=20)
                if img_r.status_code == 200 and len(img_r.content) > 5000:
                    return _save_resized(img_r.content, out_path, W, H)
            break
    return None


def _try_pollinations(prompt, out_path, W=1080, H=1920, api_key="", timeout=45):
    """Pollinations gen.pollinations.ai (with free key) + legacy image.pollinations.ai fallback."""
    import requests
    base_seed = int(hashlib.md5(prompt.encode("utf-8")).hexdigest()[:8], 16) % 999999
    q = urllib.parse.quote(prompt, safe="")
    hdrs = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/128.0.0.0 Safari/537.36"}
    urls = []
    if api_key:
        h_auth = dict(hdrs, Authorization=f"Bearer {api_key}")
        urls.append((f"https://gen.pollinations.ai/image/{q}?width={W}&height={H}&seed={base_seed}&model=flux&nologo=true", h_auth, False))
        urls.append((f"https://gen.pollinations.ai/image/{q}?width={W}&height={H}&seed={(base_seed+137)%999999}&model=zimage&nologo=true", h_auth, False))
    urls.append((f"https://image.pollinations.ai/prompt/{q}?width={W}&height={H}&seed={base_seed}&nologo=true&enhance=false&model=flux", hdrs, True))
    urls.append((f"https://image.pollinations.ai/prompt/{q}?width={W}&height={H}&seed={(base_seed+421)%999999}&nologo=true&enhance=false&model=turbo", hdrs, True))

    last_err = ""
    for url, h_use, do_trim in urls:
        try:
            r = requests.get(url, timeout=timeout, headers=h_use)
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("image/") and len(r.content) > 12000:
                return _save_resized(r.content, out_path, W, H, trim_watermark=do_trim)
            last_err = f"HTTP {r.status_code}"
        except Exception as e:
            last_err = str(e)[:80]
            continue
    if last_err:
        raise RuntimeError(f"Pollinations failed ({last_err})")
    return None


def _try_together(prompt, out_path, key, W=1080, H=1920, timeout=60):
    """v9.2: Together AI ka MUFT FLUX.1-schnell-Free endpoint (ek baar ki free key: TOGETHER_API_KEY)."""
    import requests, time as _time
    gw, gh = (1344, 768) if W > H else (768, 1344)
    last = ""
    for attempt in range(3):
        r = requests.post("https://api.together.xyz/v1/images/generations",
                          headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                          json={"model": "black-forest-labs/FLUX.1-schnell-Free", "prompt": prompt[:1800],
                                "width": gw, "height": gh, "steps": 4, "n": 1, "response_format": "b64_json"},
                          timeout=timeout)
        if r.status_code == 200:
            d = (r.json().get("data") or [{}])[0]
            if d.get("b64_json"):
                return _save_resized(base64.b64decode(d["b64_json"]), out_path, W, H)
            if d.get("url"):
                return _save_resized(requests.get(d["url"], timeout=60).content, out_path, W, H)
            raise RuntimeError("Together empty")
        last = f"HTTP {r.status_code}: {r.text[:100]}"
        if r.status_code == 429 and attempt < 2:          # free endpoint: dheere-dheere
            _time.sleep(8 * (attempt + 1))
            continue
        break
    raise RuntimeError(f"Together {last}")


def _try_horde(prompt, out_path, key="", W=1080, H=1920, timeout=240):
    """v9.2: AI Horde – volunteers ke computer, HAMESHA muft, bina key bhi ('0000000000'). Dheema; aakhri sahara.
    Sirf photo jaise (realistic) models maange jaate hain."""
    import requests, time as _time
    hk = (key or "0000000000").strip()
    gw, gh = (1024, 576) if W > H else (576, 1024)
    body = {"prompt": prompt[:1000] + " ### cartoon, anime, illustration, painting, drawing, text, watermark, blurry, "
                                      "deformed, extra fingers, low quality",
            "params": {"width": gw, "height": gh, "steps": 28, "cfg_scale": 6.5, "sampler_name": "k_dpmpp_2m",
                       "karras": True, "n": 1},
            "models": ["Juggernaut XL", "AlbedoBase XL (SDXL)", "ICBINP XL", "Realistic Vision", "RealVisXL"],
            "nsfw": False, "censor_nsfw": True, "r2": True, "trusted_workers": False}
    h = {"apikey": hk, "Client-Agent": "VG-VideoTool:9.2:anon", "Content-Type": "application/json"}
    r = requests.post("https://aihorde.net/api/v2/generate/async", json=body, headers=h, timeout=40)
    if r.status_code not in (200, 202):
        raise RuntimeError(f"Horde HTTP {r.status_code}: {r.text[:100]}")
    jid = r.json().get("id")
    t0 = _time.time()
    while _time.time() - t0 < timeout:
        _time.sleep(6)
        st = requests.get(f"https://aihorde.net/api/v2/generate/check/{jid}", timeout=30).json()
        if st.get("done"):
            res = requests.get(f"https://aihorde.net/api/v2/generate/status/{jid}", timeout=30).json()
            gens = res.get("generations") or []
            if gens and gens[0].get("img"):
                img = gens[0]["img"]
                raw = requests.get(img, timeout=60).content if img.startswith("http") else base64.b64decode(img)
                return _save_resized(raw, out_path, W, H)
            raise RuntimeError("Horde empty")
        if st.get("faulted") or st.get("is_possible") is False:
            break
    try:
        requests.delete(f"https://aihorde.net/api/v2/generate/status/{jid}", timeout=15)
    except Exception:
        pass
    raise RuntimeError("Horde timeout/faulted")


def _try_huggingface(prompt, out_path, hf_token, W=1080, H=1920, timeout=60):
    """v8.1: hf-inference ne FLUX.1-schnell July 2026 me hata diya (HTTP 410). Ab HF 'Inference Providers'
    (provider=auto) — HF account ke muft monthly credits se. Credits khatam (402) -> is video me band."""
    try:
        from huggingface_hub import InferenceClient
    except Exception:
        raise RuntimeError("HF HTTP 410 (huggingface_hub nahi — purana rasta band)")
    try:
        cli = InferenceClient(provider="auto", api_key=hf_token, timeout=timeout)
        img = cli.text_to_image(prompt[:1500], model="black-forest-labs/FLUX.1-schnell",
                                width=1024 if W >= H else 768, height=768 if W >= H else 1024)
        import io
        buf = io.BytesIO()
        img.convert("RGB").save(buf, format="JPEG", quality=92)
        return _save_resized(buf.getvalue(), out_path, W, H)
    except Exception as e:
        m = str(e)
        code = "402" if ("402" in m or "credit" in m.lower()) else ("410" if "410" in m else "")
        raise RuntimeError(f"HF HTTP {code or 'err'}: {m[:80]}")


def _try_nvidia_nim(prompt, out_path, nv_key, W=1080, H=1920, timeout=60):
    """v6.24: Free NVIDIA NIM Visual API (build.nvidia.com, no card required)."""
    import requests
    endpoints = [
        ("https://ai.api.nvidia.com/v1/genai/black-forest-labs/flux.1-schnell",
         {"prompt": prompt, "width": 1024 if W >= H else 768, "height": 768 if W >= H else 1024, "steps": 4}),
        ("https://ai.api.nvidia.com/v1/genai/stabilityai/stable-diffusion-xl",
         {"text_prompts": [{"text": prompt, "weight": 1.0}], "cfg_scale": 5, "steps": 25,
          "width": 1024 if W >= H else 768, "height": 768 if W >= H else 1024}),
    ]
    last_err = ""
    for url, body in endpoints:
        try:
            r = requests.post(
                url,
                headers={"Authorization": f"Bearer {nv_key}", "Accept": "application/json", "Content-Type": "application/json"},
                json=body,
                timeout=timeout,
            )
            if r.status_code == 200:
                j = r.json()
                b64 = j.get("image") or ((j.get("artifacts") or [{}])[0].get("base64")) or ((j.get("data") or [{}])[0].get("b64_json"))
                if b64:
                    raw = base64.b64decode(b64)
                    if len(raw) > 8000:
                        return _save_resized(raw, out_path, W, H)
            last_err = f"HTTP {r.status_code}"
        except Exception as e:
            last_err = str(e)[:60]
    raise RuntimeError(f"NVIDIA NIM failed ({last_err})")


def _try_fal(prompt, out_path, fal_key, W=1080, H=1920, timeout=60):
    """v6.24: Fal.ai FLUX.1-schnell (free $10 starter credits)."""
    import requests
    sz = "landscape_16_9" if W >= H else "portrait_16_9"
    r = requests.post(
        "https://fal.run/fal-ai/flux/schnell",
        headers={"Authorization": f"Key {fal_key}", "Content-Type": "application/json"},
        json={"prompt": prompt, "image_size": sz, "num_inference_steps": 4},
        timeout=timeout,
    )
    if r.status_code == 200:
        j = r.json()
        img_u = ((j.get("images") or [{}])[0]).get("url")
        if img_u:
            ir = requests.get(img_u, timeout=30)
            if ir.status_code == 200 and len(ir.content) > 8000:
                return _save_resized(ir.content, out_path, W, H)
    raise RuntimeError(f"Fal HTTP {r.status_code}")


# v7.0 ASLI PEHLE (user: "AI video/AI images nahi – asli photo/footage se Nitish jaisi editing"):
# ek video me AI photo ki SEEMA. Seema poori -> None (tool asli footage ka alag hissa / card lagata hai).
# force=True: aapka khud ka AI hint / thumbnail / Planner me chuna prompt (seema se bahar).
AI_CAP = {"n": 0, "max": None}


# ------------------------------------------------------------------ v8.3: apna (local) AI – sab API band hon tab
_LOCAL = {"pipe": None, "dead": False, "n": 0, "spent": 0.0, "max_n": 6, "max_s": 330.0}
_LOCAL_MODEL = "SimianLuo/LCM_Dreamshaper_v7"     # CreativeML OpenRAIL-M, 4 step me photo (CPU par ~20-40 sec)


def _local_on():
    v = str(os.environ.get("VG_LOCAL_AI", "")).strip().lower()
    if v in ("0", "nahi", "no", "off"):
        return False
    try:
        from common import TOOL
        st = (TOOL / "style.txt")
        if st.exists():
            for ln in st.read_text(encoding="utf-8", errors="ignore").splitlines():
                if ln.strip().lower().startswith("local_ai_image") and "=" in ln:
                    return ln.split("=", 1)[1].split("(")[0].split("#")[0].strip().lower() not in ("nahi", "no", "off", "0")
    except Exception:
        pass
    return bool(os.environ.get("GITHUB_ACTIONS")) or v in ("1", "haan", "yes", "on")


def _try_local_ai(prompt, out_path, W=1080, H=1920):
    """Saari AI photo services band/limit khatam -> GitHub ke apne CPU par chhota AI model (bina API, bina key).
    Dheema hai, isliye ek video me max 6 photo / ~5.5 min. Kuch bhi galat -> None (samjhane wala card)."""
    if _LOCAL["dead"] or _LOCAL["n"] >= _LOCAL["max_n"] or _LOCAL["spent"] >= _LOCAL["max_s"] or not _local_on():
        return None
    t0 = time.time()
    try:
        try:
            import psutil
            if psutil.virtual_memory().available < 4.5 * 1024 ** 3:
                _LOCAL["dead"] = True
                log("   (local AI skip: RAM kam hai)", show=False)
                return None
        except Exception:
            pass
        if _LOCAL["pipe"] is None:
            try:
                import diffusers  # noqa
            except Exception:
                import subprocess, sys
                log("   🧩 local AI: diffusers install ho raha hai (pehli baar ~1 min)…", show=True)
                subprocess.run([sys.executable, "-m", "pip", "install", "-q", "diffusers>=0.27", "transformers>=4.40",
                                "accelerate"], timeout=360, capture_output=True)
            import torch
            from diffusers import DiffusionPipeline
            torch.set_num_threads(max(2, (os.cpu_count() or 4)))
            pipe = DiffusionPipeline.from_pretrained(_LOCAL_MODEL, torch_dtype=torch.float32, safety_checker=None)
            pipe.to("cpu")
            try:
                pipe.set_progress_bar_config(disable=True)
            except Exception:
                pass
            _LOCAL["pipe"] = pipe
            log(f"   🧩 local AI model taiyaar ({time.time() - t0:.0f}s)", show=True)
        import torch
        portrait = H >= W
        w, h = (512, 768) if portrait else (768, 512)
        seed = int(hashlib.md5(prompt.encode("utf-8")).hexdigest()[:8], 16)
        img = _LOCAL["pipe"](prompt=prompt[:300] + ", photorealistic, documentary photo, natural light, sharp",
                             num_inference_steps=4, guidance_scale=8.0, width=w, height=h,
                             generator=torch.Generator("cpu").manual_seed(seed)).images[0]
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        res = _save_resized(buf.getvalue(), out_path, W, H)
        _LOCAL["n"] += 1
        log(f"   🧩 local AI photo ✓ ({time.time() - t0:.0f}s, {_LOCAL['n']}/{_LOCAL['max_n']}) – bina API", show=True)
        return res
    except Exception as e:
        _LOCAL["dead"] = True
        log(f"   (local AI band: {str(e)[:100]})", show=True)
        return None
    finally:
        _LOCAL["spent"] += time.time() - t0


def ai_cap_reset(max_n):
    AI_CAP["n"] = 0
    AI_CAP["max"] = None if max_n is None else max(0, int(max_n))


def ai_cap_ok(force=False):
    if force or AI_CAP["max"] is None:
        return True
    return AI_CAP["n"] < AI_CAP["max"]


def generate_scene_image(scene_desc, out_dir, topic="", W=1080, H=1920, keys=None, variation=0, raw=False, force=False):
    """Generate a realistic documentary AI photograph (zero GPU, zero card).
    v5.0: raw=True (Director) -> prompt me framing pehle se hai, doosra (takrata hua) framing shabd nahi judta;
    variation -> alag seed."""
    global _WARNED_ONCE
    keys = keys or {}
    if not ai_cap_ok(force):
        log(f"   🚫 AI photo seema poori ({AI_CAP['n']}/{AI_CAP['max']}) – asli visual / card lagega", show=False)
        return None
    _r = _generate_scene_image(scene_desc, out_dir, topic, W, H, keys, variation, raw)
    if _r and not force:
        AI_CAP["n"] += 1
    return _r


def _generate_scene_image(scene_desc, out_dir, topic="", W=1080, H=1920, keys=None, variation=0, raw=False):
    global _WARNED_ONCE
    keys = keys or {}
    prompt = _doc_prompt(scene_desc, topic, W, H, raw=raw)
    if not prompt:
        return None

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if variation and not raw:
        _var_tag = ("wide view", "medium view of the action", "close-up detail view", "side view")[int(variation or 0) % 4]
        prompt = f"{_var_tag}. {prompt}"
    h = hashlib.sha1(f"{prompt}|{W}x{H}|v{int(variation or 0)}".encode("utf-8")).hexdigest()[:12]
    out_path = out_dir / f"ai_doc_{h}.jpg"
    if out_path.exists() and out_path.stat().st_size > 8000:
        return str(out_path)

    errors = []
    try:                                                 # v8.3: sirf_local test -> seedha apna local AI
        import local_brain as _lbx
        if _lbx.sirf_local():
            return _try_local_ai(prompt, out_path, W=W, H=H)
    except Exception:
        pass
    if _FAILS.get("_all_dead_logged"):
        return _try_local_ai(prompt, out_path, W=W, H=H)    # v8.3: online sab band -> apna local AI (ya None)

    def _key_pool(primary, *extra_envs):
        out = []
        for raw in (primary, *[keys.get(e) or os.environ.get(e) for e in extra_envs]):
            for item in str(raw or "").split(","):
                item = item.strip()
                if item and item not in out:
                    out.append(item)
        return out

    # 1. PRIMARY (v4.31 + v7.8 multi-key): Cloudflare Workers AI FLUX.1-schnell Direct
    cf_toks = _key_pool(
        keys.get("CF_API_TOKEN") or keys.get("CLOUDFLARE_API_TOKEN")
        or os.environ.get("CF_API_TOKEN") or os.environ.get("CLOUDFLARE_API_TOKEN"),
        "CF_API_TOKEN_2", "CF_API_TOKEN_3",
    )
    cf_accs = _key_pool(
        keys.get("CF_ACCOUNT_ID") or keys.get("CLOUDFLARE_ACCOUNT_ID")
        or os.environ.get("CF_ACCOUNT_ID") or os.environ.get("CLOUDFLARE_ACCOUNT_ID") or _DEFAULT_CF_ACCOUNT_ID,
        "CF_ACCOUNT_ID_2", "CF_ACCOUNT_ID_3",
    ) or [_DEFAULT_CF_ACCOUNT_ID]
    for _ci, cf_tok in enumerate(cf_toks):
        cf_acc = cf_accs[_ci] if _ci < len(cf_accs) else cf_accs[0]
        _nm = f"cf#{_ci+1}"
        if _nm in _DEAD:
            continue
        try:
            res = _try_cloudflare_direct(prompt, out_path, cf_tok, cf_acc, W=W, H=H,
                                         seed=(int(hashlib.md5(prompt.encode("utf-8")).hexdigest()[:6], 16) + int(variation or 0) * 7919))
            if res:
                _svc_ok(_nm)
                log(f"   🎨 Cloudflare FLUX 35mm visual ready ✓ ({out_path.name})", show=False)
                return res
        except Exception as e:
            errors.append(f"CF-Direct#{_ci+1}: {str(e)[:80]}")
            if all(f"{cf_acc.strip()}:{m}" in _DEAD for m in ("@cf/black-forest-labs/flux-2-klein-4b",
                                                             "@cf/black-forest-labs/flux-1-schnell")):
                _DEAD.add(_nm)
                log(f"   ⏭ Cloudflare account #{_ci+1} ki aaj ki free seema poori – agla rasta", show=True)
            else:
                _svc_fail(_nm, e)

    # 1b. Cloudflare Worker /ai-image Proxy (if VG_WORKER_URL + TG_TOKEN available)
    w_url = (keys.get("VG_WORKER_URL") or os.environ.get("VG_WORKER_URL") or "").strip()
    tg_tok = (keys.get("TG_TOKEN") or os.environ.get("TG_TOKEN") or "").strip()
    if w_url and tg_tok and "cf-worker" not in _DEAD:
        try:
            res = _try_cloudflare_worker_proxy(prompt, out_path, w_url, tg_tok, W=W, H=H)
            if res:
                _svc_ok("cf-worker")
                log(f"   🎨 Cloudflare Worker AI FLUX ready ✓ ({out_path.name})", show=False)
                return res
        except Exception as e:
            errors.append(f"CF-Worker: {str(e)[:90]}")
            _svc_fail("cf-worker", e)

    # 1c. v9.2 Together AI MUFT FLUX schnell (ek baar ki free key)
    for _ti, tg_key in enumerate(_key_pool(keys.get("TOGETHER_API_KEY") or os.environ.get("TOGETHER_API_KEY"),
                                           "TOGETHER_API_KEY_2")):
        _nm = f"together#{_ti+1}"
        if _nm in _DEAD:
            continue
        try:
            res = _try_together(prompt, out_path, tg_key, W=W, H=H)
            if res:
                _svc_ok(_nm)
                log(f"   🎨 Together FLUX (free) visual ready ✓ ({out_path.name})", show=False)
                return res
        except Exception as e:
            errors.append(f"Together#{_ti+1}: {str(e)[:70]}")
            if any(c in str(e) for c in ("401", "402", "403", "404")):
                _DEAD.add(_nm)
            else:
                _svc_fail(_nm, e)

    # 2. Optional ComfyUI
    comfy_url = (keys.get("COMFYUI_URL") or os.environ.get("COMFYUI_URL") or "").strip()
    if comfy_url and "comfyui" not in _DEAD:
        try:
            res = _try_comfyui(prompt, out_path, comfy_url)
            if res:
                return res
            _svc_fail("comfyui", "empty")
        except Exception as e:
            errors.append(f"ComfyUI: {str(e)[:70]}")
            _DEAD.add("comfyui")                       # v8.1: purana trycloudflare link band -> turant chhodo
            log("   ⛔ ComfyUI link band hai (trycloudflare purana) — is video me skip", show=True)

    # 3. Pollinations (gen.pollinations.ai if free key present + legacy fallback)
    pol_key = (keys.get("POLLINATIONS_API_KEY") or os.environ.get("POLLINATIONS_API_KEY") or "").strip()
    if pol_key and "pollinations" not in _DEAD:                     # v5.3: bina key ab 402 (paid) – ek baar fail to is video me dobara nahi
        try:
            res = _try_pollinations(prompt, out_path, W=W, H=H, api_key=pol_key)
            if res:
                log(f"   🎨 Pollinations 35mm visual ready ✓ ({out_path.name})", show=False)
                return res
        except Exception as e:
            errors.append(f"Pollinations: {str(e)[:90]}")
            if "402" in str(e) or "401" in str(e):
                _DEAD.add("pollinations"); ERRS["Pollinations"] = _why(402)

    # 4. Optional Hugging Face Free Inference (v7.8 multi-key rotation)
    for _hi, hf_tok in enumerate(_key_pool(keys.get("HF_TOKEN") or os.environ.get("HF_TOKEN"), "HF_TOKEN_2", "HF_TOKEN_3")):
        _nm = f"hf#{_hi+1}"
        if _nm in _DEAD:
            continue
        try:
            res = _try_huggingface(prompt, out_path, hf_tok, W=W, H=H)
            if res:
                _svc_ok(_nm)
                log(f"   🎨 HuggingFace FLUX visual ready ✓ ({out_path.name})", show=False)
                return res
        except Exception as e:
            errors.append(f"HF#{_hi+1}: {str(e)[:65]}")
            _svc_fail(_nm, e)

    # 5. Optional NVIDIA NIM Free API (v6.24 + v7.8 multi-key rotation)
    for _ni, nv_key in enumerate(_key_pool(keys.get("NVIDIA_API_KEY") or os.environ.get("NVIDIA_API_KEY"), "NVIDIA_API_KEY_2", "NVIDIA_API_KEY_3")):
        _nm = f"nvidia#{_ni+1}"
        if _nm in _DEAD:
            continue
        try:
            res = _try_nvidia_nim(prompt, out_path, nv_key, W=W, H=H)
            if res:
                _svc_ok(_nm)
                log(f"   🎨 NVIDIA NIM visual ready ✓ ({out_path.name})", show=False)
                return res
        except Exception as e:
            errors.append(f"NVIDIA#{_ni+1}: {str(e)[:65]}")
            _svc_fail(_nm, e)

    # 6. Optional Fal.ai FLUX (v6.24 + v7.8 multi-key rotation)
    for _fi, fal_key in enumerate(_key_pool(keys.get("FAL_KEY") or os.environ.get("FAL_KEY"), "FAL_KEY_2", "FAL_KEY_3")):
        _nm = f"fal#{_fi+1}"
        if _nm in _DEAD:
            continue
        try:
            res = _try_fal(prompt, out_path, fal_key, W=W, H=H)
            if res:
                _svc_ok(_nm)
                log(f"   🎨 Fal.ai FLUX visual ready ✓ ({out_path.name})", show=False)
                return res
        except Exception as e:
            errors.append(f"Fal#{_fi+1}: {str(e)[:65]}")
            _svc_fail(_nm, e)

    # 7. v9.2 AI Horde – hamesha muft (bina key bhi). Dheema, isliye sabse aakhir me.
    if "horde" not in _DEAD and os.environ.get("AI_HORDE_OFF", "") != "1":
        try:
            res = _try_horde(prompt, out_path, keys.get("AI_HORDE_KEY") or os.environ.get("AI_HORDE_KEY") or "", W=W, H=H)
            if res:
                _svc_ok("horde")
                log(f"   🎨 AI Horde (free) visual ready ✓ ({out_path.name})", show=False)
                return res
        except Exception as e:
            errors.append(f"Horde: {str(e)[:70]}")
            _svc_fail("horde", e)

    # v8.3: koi bhi online service nahi chali -> GitHub ke apne CPU par chhota AI model (bina API)
    try:
        _lres = _try_local_ai(prompt, out_path, W=W, H=H)
        if _lres:
            return _lres
    except Exception as _le:
        errors.append(f"local: {str(_le)[:60]}")

    # v8.1: sab service band ho gayi -> is video me aage AI photo ki koshish hi nahi (atakna band)
    _live = [n for n in list(_FAILS) if not n.startswith("_") and n not in _DEAD]
    if errors and not _live and len(_DEAD) >= 1 and all(
            any(e.startswith(px) for px in ("CF-", "ComfyUI", "HF#", "NVIDIA#", "Fal#", "Pollinations", "Together", "Horde")) for e in errors):
        _cnt = sum(1 for n in _FAILS if not n.startswith("_"))
        if _cnt and all(n in _DEAD for n in _FAILS if not n.startswith("_")):
            _FAILS["_all_dead_logged"] = 1
            log("   ⛔ Saari AI photo services band/limit khatam — is video me baaki beats pe AI photo nahi (samjhane wala card)", show=True)
    # Loud diagnostic log ONCE so user immediately knows why AI fell back to Stock
    if not ERRS and errors:
        ERRS["AI photo"] = errors[0][:80]
    if not _WARNED_ONCE:
        _WARNED_ONCE = True
        msg = " | ".join(errors) if errors else "no AI image key configured"
        log(f"   ⚠️ AI Visual Engine skip ({msg}) — CF_API_TOKEN in make_video.yml ya Worker AI binding check karein!")
    return None
