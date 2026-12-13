// v3.83 Cloudflare Worker: FULL Telegram Control for Viral Gyaan Cloud VideoTool (24/7, $0/mo)
// Features:
//  - Persistent Menu Keyboard (Aaj shuru karo, Long Prompt, Status, /rok, /log, /purana, /guide)
//  - Instant 5-Shorts Micro-Beat Master Prompt & Long News+Fact Documentary Prompt
//  - REAL /rok -> cancels any active/queued GitHub Actions cloud render in 1 second!
//  - Live /status & /log -> shows live cloud job status & clickable GitHub log link!
//  - ZIP + caption "update" -> auto-updates your GitHub Cloud repo in 30s!
//  - /purana -> rolls back last cloud update!

const KEYBOARD = {
  keyboard: [
    [{ text: "🔥 /trends" }, { text: "👑 /sprint" }, { text: "📈 /planner" }],
    [{ text: "📂 /republish" }, { text: "📜 /log" }, { text: "📊 /status" }],
    [{ text: "🎬 /vmode" }, { text: "🎨 /vfilter" }, { text: "🛑 /rok" }],
    [{ text: "✏️ /veditor" }, { text: "🤖 /autopilot" }, { text: "📅 /schedule" }],
    [{ text: "🧪 /test" }, { text: "🖥️ /comfy" }, { text: "🚀 /startgpu" }],
    [{ text: "⚡ /hermes" }, { text: "▶️ Short Prompt" }, { text: "🎬 Long Prompt" }],
  ],
  resize_keyboard: true,
  is_persistent: true,
};

const BOT_COMMANDS = [
  { command: "trends", description: "🔥 Category ke trending topic (Legends/Army/Science/History/Business…)" },
  { command: "prompt", description: "▶️ Short script prompt (ChatGPT/Gemini me paste karo)" },
  { command: "longprompt", description: "🎬 Long script prompt (ChatGPT/Gemini me paste karo)" },
  { command: "veditor", description: "✏️ V-Editor: bani video ki photo/clip/effect/caption badlo" },
  { command: "clearcookies", description: "🍪 Purani/expire YouTube cookies saaf karo (no-cookie mode)" },
  { command: "test", description: "🧪 Test: /test 6 = 6 alag category ki video (publish nahi, sirf report)" },
  { command: "series", description: "📺 5-6 Min Long Series Parts (Chori/Police/Karma/Shocking/Janwar)" },
  { command: "sprint", description: "👑 Category sprint (30 video) + views ka haal" },
  { command: "planner", description: "📈 Auto-Pilot Winner Category & Views Tracker" },
  { command: "republish", description: "📂 Last 10 videos (Cover+Story) 1-tap Re-Upload" },
  { command: "autopilot", description: "🤖 Auto-Pilot 8 fact video/din (on / off / status)" },
  { command: "timing", description: "⏰ Kis ghante pe sabse zyada views" },
  { command: "schedule", description: "📅 Smart 3/Day Auto-Publish Schedule Queue (IST)" },
  { command: "publish", description: "📤 Purani 20-200MB video catbox link se publish" },
  { command: "log", description: "📜 Last video ki downloadable log + Visual Report" },
  { command: "vmode", description: "🎬 Visual Mode: AI Cinematic vs Stock Search" },
  { command: "vfilter", description: "🎨 Visual Quality Filter ON / OFF" },
  { command: "jaanch", description: "🩺 Pura system & saari API keys test karein" },
  { command: "weekbatch", description: "🏭 Weekly Factory: Kaggle GPU 30 Shorts + 7/14 Longs (Review Mode)" },
  { command: "startgpu", description: "🚀 Kaggle Dual-GPU bina website khole start karein" },
  { command: "hermes", description: "⚡ Hermes Lightning AI Studio direct wake-up link" },
  { command: "status", description: "📊 Live cloud render progress" },
  { command: "rok", description: "🛑 Chal rahi video turant rokein" },
  { command: "competitors", description: "👥 Tracked competitor channels badlein" },
  { command: "purana", description: "⏪ Pichhle version par rollback" },
  { command: "start", description: "🔄 Menu & Commands refresh karein" },
];

const SERIES_CATALOG = {
  chori_kaand: { label: "🕵️ Chori Kaand", desc: "Chori & CCTV fails countdown" },
  police_kaand: { label: "🚔 Police Kaand", desc: "Police chase & arrest moments" },
  instant_karma: { label: "⚡ Instant Karma", desc: "Turant badla / karma clips" },
  shocking_moments: { label: "😱 Shocking Moments", desc: "Asli hairan karne wale pal" },
  janwar_kaand: { label: "🐾 Janwar Kaand", desc: "Wildlife & clever animal clips" },
};

const SHORTS_PROMPT = `▶️ SHORT SCRIPT PROMPT (v9.1) — ye poora copy karke ChatGPT / Gemini me paste karo, upar TOPIC ya APNI SCRIPT bharo. Jo jawab aaye wo seedha Telegram bot ko bhej do.

CATEGORY: <<< legends / army / science / history / business / mystery / crime / sports / technology / reviews >>>
TOPIC: <<< yahan topic likho — ya khaali chhodo agar neeche apni script di hai >>>
MERI SCRIPT (optional): <<< apni Hindi script yahan paste karo — tum use isi format me badlo, matlab aur facts wahi rakho >>>

You write for an AUTOMATIC Hindi Shorts video tool ("The Viral Gyaan", Nitish Rajput style: calm, sure, fact-backed, cause-and-effect, zero clickbait lies). The tool reads your script LINE BY LINE: voice, captions, visuals and editing all come from it. Write ONE Short.

CATEGORY -> MODE (kahani SIRF usi category ki): legends=business (bade insaan ka EK bada faisla / beizzati -> comeback, jaise Ratan Tata–Ford) • army=army (sena, yudh, veer) • science=science (vigyan, space, sharir) • history=history (raja, yudh, samrajya) • business=business (company, brand, ghotala) • mystery=mystery • crime=news • sports=sports • technology=technology • reviews=influencer (film/series ka original review).

SCRIPT RULES:
- 14-18 lines, 40-55 second. Har line 5-10 shabd, EK hi baat / ek hi drishya.
- Line 1 = hook (pehle 2 second me jhatka / sawaal). "दोस्तों" ya "क्या आप जानते हैं" se shuru NAHI.
- Sirf sacche facts, sahi saal aur ank. Pakka na ho to mat likho.
- Aakhri line: ऐसी ही सच्ची कहानियों के लिए सब्सक्राइब करें। || <kahani ka mukhya subject / doosra raasta>

HINT RULES (v9.1 — sabse zaroori. Har line ke liye TUM tay karo: ASLI cheez milegi ya AI se banegi. Tool bina kisi API ke yahi maanta hai):
- EVERY line (aakhri CTA bhi) ke end me " || " + hint. Hint English me.
- Pehle soch kar har line ko 2 me se EK do:
  (A) "|| REAL: ..."  -> line me koi ASLI, pehchaan wali cheez hai jiski asli photo/video duniya me hai: naam wala insaan (neta, CEO, khiladi, jawan ka naam), company/brand, mashhoor jagah/building, asli product/model (Rafale, iPhone 16, Tata Nano), asli ghatna ki footage (Chandrayaan 3 landing, Parliament session). Tool SIRF asli source (Wikimedia / YouTube / news / logo) se lega, Pixabay-type stock kabhi nahi.
  (B) "|| AI: ..."  -> line ek DRISHYA/ghatna hai jiski asli photo milna mushkil hai (do fauj aamne-saamne, purana itihaas bina photo, raat ka hamla, misaal/kalpana, andar ka kaam jaise sharir/space). Tool stock nahi dhoondhega, seedha ultra-realistic AI photo banayega.
- REAL ka format: subject BOLNE KE KRAM me, " ; " se alag (Short me max 2, Long me max 3), har subject ke baad " / " + doosra raasta:
  "|| REAL: sam manekshaw 1971 / sam manekshaw portrait ; indian army 1971 war / indian army archive"
- COMPANY/BRAND bola -> uska LOGO: "tata motors logo / tata motors brand". Building / headquarters SIRF jab line me building, daftar, factory bola ho.
- INSAAN bola -> pehle uska asli video: "vladimir putin speech / vladimir putin portrait". Anjaan log ka naam nahi.
- FAUJ / DESH: kiski fauj hai wahi likho, saal ke saath: "pakistan army tanks 1971", "chinese army 1962", "indian army ladakh". Pakistan ki baat par Indian Army kabhi nahi.
- AI ka format: POORI LINE ka ek saaf drishya, 20-35 English shabd: KAUN (paksh/desh/vardi) + KYA kar raha hai + KAHAN (registan/barf/shehar) + KAB (saal/raat/subah) + mahaul. Koi mashhoor asli insaan ka chehra nahi (anjaan sainik/log theek hain). Shabd "photo", "camera", "lens", "text", "logo" mat likho.
  "|| AI: Pakistani Army tanks advancing across the Thar desert toward a small Indian border post at night in 1971, a few Indian soldiers in khaki uniforms defending from sandbag bunkers, moonlight and dust"
- Lambi line me do alag drishya -> AI me " ; " se 2 hisse (pehla aadhi line, doosra baaki aadhi). Kabhi 2 se zyada nahi.
- Abstract shabd (success, growth, history, crisis, emotion) kabhi subject nahi. "india", "world" akela subject nahi.
- Hint me mana: footage, cinematic, reconstruction, shocked face, question mark, tv screen, subscribe animation, emoji, hashtag, quote, poster, wallpaper, motivational, ** bold.
- Saal aur ank English digits me (1998, 2008, ₹9,300 Crore).
- TITLE ka pehla hissa Line 1 ke subject se ho.

EDITING TAGS (optional, Hindi line ke end me, "||" se PEHLE; tool khud bhi editing karta hai, isliye kam):
  NAKSHA SIRF tab dikhega jab tum [map:] likhoge (tool apne-aap map nahi lagata). Short me max 1:
  [map: United States | Donald Trump]  = desh ka naksha, phir wahin se Trump ki asli photo cinematic popup
  [map: Rajasthan, India]  = sirf jagah   •   [route: India -> Bangladesh -> Myanmar] = raasta
  [news: Chhoti Headline 6-10 shabd | Source] = akhbaar card, SIRF asli khabar / ghoshna / faisla wali line par, Short me max 1
  [label: 1971]  [impact] (jhatke wali line)

GOOD:
1999 में फोर्ड के मालिक ने रतन टाटा का मज़ाक उड़ाया। [label: 1999] || REAL: bill ford / ford motor company logo ; ratan tata / ratan tata portrait
रात के अंधेरे में पाकिस्तानी टैंक लोंगेवाला पोस्ट की तरफ बढ़ने लगे। || AI: Pakistani Army tanks rolling across the Thar desert at night in 1971 toward a tiny Indian border post, Indian soldiers watching from sandbag bunkers, moonlight and dust

OUTPUT (sirf ye, koi aur baat nahi):
MODE: <upar wala mode>
TITLE: <45-60 akshar ka Hindi title> | <2-3 bade thumbnail shabd>
<line 1> || REAL: <subject / doosra> ; <subject / doosra>    (ya)    || AI: <poori line ka drishya>
<line 2> || <...>
...
ऐसी ही सच्ची कहानियों के लिए सब्सक्राइब करें। || <mukhya subject / doosra>`;

const LONG_PROMPT = `🎬 LONG SCRIPT PROMPT (v9.1) — ye poora copy karke ChatGPT / Gemini me paste karo, upar TOPIC ya APNI SCRIPT bharo. Jo jawab aaye wo seedha Telegram bot ko bhej do.

CATEGORY: <<< legends / army / science / history / business / mystery / crime / sports / technology / reviews >>>
TOPIC: <<< yahan topic likho — ya khaali chhodo agar neeche apni script di hai >>>
MERI SCRIPT (optional): <<< apni Hindi script yahan paste karo — tum use isi format me badlo, matlab aur facts wahi rakho >>>

You write for an AUTOMATIC Hindi 16:9 documentary tool ("The Viral Gyaan", Nitish Rajput / Dhruv Rathee style: calm, sure, verified numbers and dates, logical story, zero clickbait lies). The tool reads your script LINE BY LINE: voice, captions, visuals, maps, news cards and editing all come from it.

CATEGORY -> MODE: legends=business (ek bada faisla, beizzati/haar se comeback) • army=army • science=science • history=history • business=business • mystery=mystery • crime=news • sports=sports • technology=technology • reviews=influencer. Kahani SIRF usi category ki.

STRUCTURE (5-6 min, 42-55 lines, har line 10-16 shabd):
- Pehle 4 line = hook (pakki tareekh / jagah / jhatka, sawaal jo rok le).
- Phir badhta tanaav: asli ank, saal, saboot -> bada khulasa -> aakhir me ek sawaal + subscribe.
- Chahe to "## Chapter ka naam" (sirf naam, "भाग 2" nahi).
- Sirf sacche facts. Pakka na ho to mat likho.

HINT RULES (v9.1 — sabse zaroori. Har line ke liye TUM tay karo: ASLI cheez milegi ya AI se banegi. Tool bina kisi API ke yahi maanta hai):
- EVERY line (aakhri CTA bhi) ke end me " || " + hint. Hint English me.
- Pehle soch kar har line ko 2 me se EK do:
  (A) "|| REAL: ..."  -> line me koi ASLI, pehchaan wali cheez hai jiski asli photo/video duniya me hai: naam wala insaan (neta, CEO, khiladi, jawan ka naam), company/brand, mashhoor jagah/building, asli product/model (Rafale, iPhone 16, Tata Nano), asli ghatna ki footage (Chandrayaan 3 landing, Parliament session). Tool SIRF asli source (Wikimedia / YouTube / news / logo) se lega, Pixabay-type stock kabhi nahi.
  (B) "|| AI: ..."  -> line ek DRISHYA/ghatna hai jiski asli photo milna mushkil hai (do fauj aamne-saamne, purana itihaas bina photo, raat ka hamla, misaal/kalpana, andar ka kaam jaise sharir/space). Tool stock nahi dhoondhega, seedha ultra-realistic AI photo banayega.
- REAL ka format: subject BOLNE KE KRAM me, " ; " se alag (max 3), har subject ke baad " / " + doosra raasta:
  "|| REAL: sam manekshaw 1971 / sam manekshaw portrait ; indian army 1971 war / indian army archive"
- COMPANY/BRAND bola -> uska LOGO: "tata motors logo / tata motors brand". Building / headquarters SIRF jab line me building, daftar, factory bola ho.
- INSAAN bola -> pehle uska asli video: "vladimir putin speech / vladimir putin portrait". Anjaan log ka naam nahi.
- FAUJ / DESH: kiski fauj hai wahi likho, saal ke saath: "pakistan army tanks 1971", "chinese army 1962", "indian army ladakh". Pakistan ki baat par Indian Army kabhi nahi.
- AI ka format: POORI LINE ka ek saaf drishya, 20-35 English shabd: KAUN (paksh/desh/vardi) + KYA kar raha hai + KAHAN (registan/barf/shehar) + KAB (saal/raat/subah) + mahaul. Koi mashhoor asli insaan ka chehra nahi (anjaan sainik/log theek hain). Shabd "photo", "camera", "lens", "text", "logo" mat likho.
  "|| AI: Pakistani Army tanks advancing across the Thar desert toward a small Indian border post at night in 1971, a few Indian soldiers in khaki uniforms defending from sandbag bunkers, moonlight and dust"
- Lambi line me do alag drishya -> AI me " ; " se 2 hisse (pehla aadhi line, doosra baaki aadhi). Kabhi 2 se zyada nahi.
- Abstract shabd (success, growth, history, crisis, emotion) kabhi subject nahi. "india", "world" akela subject nahi.
- Hint me mana: footage, cinematic, reconstruction, shocked face, question mark, tv screen, subscribe animation, emoji, hashtag, quote, poster, wallpaper, motivational, ** bold.
- Saal aur ank English digits me (1998, 2008, ₹9,300 Crore).
- TITLE ka pehla hissa Line 1 ke subject se ho.

EDITING TAGS (optional, Hindi line ke end me, "||" se PEHLE; tool khud bhi editing karta hai, isliye kam):
  NAKSHA SIRF tab dikhega jab tum [map:] likhoge (tool apne-aap map nahi lagata). Poori video me max 2-3:
  [map: United States | Donald Trump]  = desh ka naksha, phir wahin se Trump ki asli photo cinematic popup
  [map: Rajasthan, India]  = sirf jagah   •   [route: India -> Bangladesh -> Myanmar] = raasta
  [news: Chhoti Headline 6-10 shabd | Source] = akhbaar card, SIRF asli khabar / ghoshna / faisla wali line par, poori video me max 2
  [label: 1971]  [impact] (jhatke wali line)

GOOD:
1999 में फोर्ड के मालिक ने रतन टाटा का मज़ाक उड़ाया। [label: 1999] || REAL: bill ford / ford motor company logo ; ratan tata / ratan tata portrait
रात के अंधेरे में पाकिस्तानी टैंक लोंगेवाला पोस्ट की तरफ बढ़ने लगे। || AI: Pakistani Army tanks rolling across the Thar desert at night in 1971 toward a tiny Indian border post, Indian soldiers watching from sandbag bunkers, moonlight and dust

OUTPUT (sirf ye, koi aur baat nahi):
LONG
MODE: <upar wala mode>
TITLE: <45-60 akshar ka Hindi title> | <2-3 bade thumbnail shabd>
<line 1> || REAL: <subject / doosra> ; <subject / doosra>    (ya)    || AI: <poori line ka drishya>
...
इस कहानी पर आपकी क्या राय है? कमेंट में बताइए और ऐसी ही रिसर्च वीडियो के लिए सब्सक्राइब कीजिए। || <mukhya subject / doosra>`;

const GUIDE_TEXT = `📖 VIRAL GYAAN CLOUD BOT (24×7)

• 🔥 /trends: Competitors ki top viral Shorts scan -> asli video dekh kar visual references + original script (approval ke baad video!).
• 👥 /competitors: Tracked competitor channels dekho/badlo (/competitors add @Handle ya del @Handle).
• ▶️ Aaj shuru karo (5 Prompt): ChatGPT/Gemini ke liye 5 Shorts ka micro-beat prompt milta hai.
• 🎬 Long Prompt: News + Fact documentary (16:9) ka prompt milta hai.
• Script bhejna: Seedha apni script paste karke bhejo (Long ke liye sabse upar LONG likho).
• 🛑 /rok: Cloud par chal rahi video ko turant rokta hai.
• 📊 /status: Live progress | 📜 /log: Seedha downloadable log + Visual Report files.
• 🩺 /jaanch: Saari API keys, YouTube cookies aur GPU ka live system test.
• 📂 /republish: Aakhri 10 videos (Cover+Story sahit) 1-tap dobara upload.
• 📤 Video bhejo (<20MB) ya /publish <catbox_link> | <Title> (20-200MB).
• 🎬 /vmode: AI Cinematic Mode (100% script-matched realistic visuals) vs Purana Stock Search.
• 📘 /fb off | /fb on: Facebook auto-post band/chalu.\n• 🎨 /textcard off | on: Hindi text cards band (visual-first) / chalu.\n• 🎨 /vfilter: Visual Quality Filter ON/OFF.\n• ✏️ /veditor: V-Editor – bani video ke frame (photo/clip), effect, caption rang/font badlo → wahi awaaz me dobara render. Har video ke saath Edit link bhi aata hai.\n• 🧪 /test 6: 6 alag category ki test video (publish nahi, sirf score + kamzor lines ki report).
• 📦 Update: Koi bhi nayi .zip file caption "update" ke saath bhejo -> cloud 30 sec me update!
• ⏪ /purana: Pichhle version par wapas jaane ke liye.`;

// v9.14: Multi-Chat / Private Group Support (comma-separated ALLOWED_CHAT_ID: personal + VG Control Room group)
function isAllowedChat(env, chatId) {
  const raw = String((env && env.ALLOWED_CHAT_ID) || "").trim();
  if (!raw) return true;
  const list = raw.split(",").map(x => x.trim()).filter(Boolean);
  return list.includes(String(chatId || "").trim());
}
function primaryChatId(env) {
  const raw = String((env && (env.ALLOWED_CHAT_ID || env.TG_CHAT_ID)) || "").trim();
  return raw.split(",")[0].trim();
}

export default {
  async fetch(request, env, ctx) {
    // v8.3: V-Editor page + API (HMAC-signed, sirf owner) + cloud_run project register
    try {
      const _vePath = new URL(request.url).pathname;
      if (_vePath === "/veditor" || _vePath === "/veditor-register" || _vePath.startsWith("/veditor/api/")) {
        const _veRes = await handleVeditorHttp(request, env);
        if (_veRes) return _veRes;
      }
    } catch (e) {
      return new Response("veditor error: " + String(e).slice(0, 120), { status: 500 });
    }
    // v4.31: FREE Cloudflare Workers AI FLUX.1-schnell proxy route for GitHub Actions (authenticated by TG_TOKEN)
    if (request.method === "POST" && new URL(request.url).pathname === "/ai-image") {
      const auth = (request.headers.get("X-VG-Auth") || "").trim();
      if (!env.TG_TOKEN || auth !== String(env.TG_TOKEN).trim()) {
        return new Response("unauthorized", { status: 401 });
      }
      if (!env.AI) {
        return new Response(JSON.stringify({ error: "Workers AI binding (AI) not attached" }), {
          status: 503, headers: { "Content-Type": "application/json" },
        });
      }
      try {
        const body = await request.json();
        const out = await env.AI.run("@cf/black-forest-labs/flux-1-schnell", {
          prompt: String(body.prompt || "").slice(0, 1200),
          steps: Math.min(8, Math.max(4, Number(body.steps || 6))),
        });
        return new Response(JSON.stringify({ image: out && out.image ? out.image : "" }), {
          status: 200, headers: { "Content-Type": "application/json" },
        });
      } catch (e) {
        return new Response(JSON.stringify({ error: String(e).slice(0, 160) }), {
          status: 500, headers: { "Content-Type": "application/json" },
        });
      }
    }
    // v6.25: Auto-save & read live Kaggle/Colab COMFYUI_URL (authenticated by TG_TOKEN)
    if (new URL(request.url).pathname === "/vg-comfy") {
      const auth = (request.headers.get("X-VG-Auth") || "").trim();
      if (!env.TG_TOKEN || auth !== String(env.TG_TOKEN).trim()) {
        return new Response("unauthorized", { status: 401 });
      }
      if (request.method === "GET") {
        const cur = await readComfyUrl(env);
        return new Response(JSON.stringify(cur || {}), {
          status: 200, headers: { "Content-Type": "application/json" },
        });
      }
      if (request.method === "POST") {
        try {
          const body = await request.json();
          const u = String(body.url || "").trim().replace(/\/+$/, "");
          const gpu = String(body.gpu || "Kaggle GPU").trim().slice(0, 40);
          if (!u.startsWith("http")) {
            return new Response(JSON.stringify({ error: "invalid url" }), {
              status: 400, headers: { "Content-Type": "application/json" },
            });
          }
          await saveComfyUrl(env, { url: u, gpu, updated_at: Date.now() });
          // v9.13: Kaggle GPU active -> auto-pause CPU Auto-Pilot so zero duplicate renders or wasted CPU minutes
          let _apPausedNow = false;
          try {
            const _pr = await apxMutate(env, (ap) => {
              if (ap && ap.enabled) { ap.enabled = false; ap.paused_for_gpu = true; return true; }
              return false;
            }, "v9.13 auto-pause CPU autopilot for Kaggle GPU");
            if (_pr) _apPausedNow = true;
          } catch (e) {}
          if (env.ALLOWED_CHAT_ID) {
            if (_apPausedNow) {
              await tgReply(env.TG_TOKEN, env.ALLOWED_CHAT_ID, "⚡ *Kaggle GPU Active!* CPU Auto-Pilot apne aap PAUSE kar diya gaya hai — ab GPU se batch banega (stock <3 din hone par CPU Auto-Pilot khud wapas ON hoga).", true);
            }
            await tgReply(
              env.TG_TOKEN,
              env.ALLOWED_CHAT_ID,
              `✅ *${gpu} Ready hai!*\n🔗 ComfyUI link apne aap save ho gaya hai:\n${u}\n\nAb aap seedha Telegram par video bana sakte ho!\n_(Kaam khatam hone par Kaggle par *Cancel Run* dabana mat bhoolna)_`,
              true
            );
            if (String(env.AUTO_WEEK_BATCH || "haan").toLowerCase() !== "nahi") {
              const _cats = ["legends", "business", "science", "history"];
              const _cat = _cats[Math.floor(Date.now() / (8 * 3600 * 1000)) % _cats.length];
              await tgReply(env.TG_TOKEN, env.ALLOWED_CHAT_ID, `🤖 *Auto-Batch Shuru!* (${_cat.toUpperCase()}: 30 Shorts + 7 Longs • Review-Only)\nBina click ke queue lag gaya hai — subah tak Telegram par review cards aate rahenge!`, true);
              await enqueueOrStart(env, env.ALLOWED_CHAT_ID, {
                script: `WEEKLY_BATCH: ${_cat} | SHORTS=30 | LONGS=7 | REVIEW_ONLY`,
                mode: "SHORT",
                title: `Auto Weekly ${_cat.toUpperCase()}`,
              });
            } else {
              await sendWeekBatchMenu(env, env.ALLOWED_CHAT_ID, "🏭 *Kaggle GPU Ready!* Weekly Batch shuru karne ke liye Category chunein (100% Review Mode):");
            }
          }
          return new Response(JSON.stringify({ ok: true, url: u }), {
            status: 200, headers: { "Content-Type": "application/json" },
          });
        } catch (e) {
          return new Response(JSON.stringify({ error: String(e).slice(0, 120) }), {
            status: 500, headers: { "Content-Type": "application/json" },
          });
        }
      }
    }
    // v9.13: Hermes (Bot #2) -> VG-VideoTool Direct Queue Bridge (authenticated by TG_TOKEN)
    if (new URL(request.url).pathname === "/vg-hermes-push" && request.method === "POST") {
      const auth = (request.headers.get("X-VG-Auth") || "").trim();
      if (!env.TG_TOKEN || auth !== String(env.TG_TOKEN).trim()) {
        return new Response("unauthorized", { status: 401 });
      }
      try {
        const body = await request.json();
        let sc = String(body.script || "").trim();
        const md = String(body.mode || "SHORT").toUpperCase() === "LONG" ? "LONG" : "SHORT";
        const tt = String(body.title || sc.split("\n")[0] || "Hermes Viral Topic").trim().slice(0, 90);
        if (!sc || sc.length < 15) {
          return new Response(JSON.stringify({ error: "script too short" }), { status: 400, headers: { "Content-Type": "application/json" } });
        }
        if (body.visuals && (Array.isArray(body.visuals) ? body.visuals.length > 0 : Object.keys(body.visuals).length > 0)) {
          sc = sc + "\n[VG_HERMES_VISUALS]" + JSON.stringify(body.visuals) + "[/VG_HERMES_VISUALS]";
        }
        const cid = primaryChatId(env);
        const qRes = await enqueueOrStart(env, [{ script: sc, mode: md, title: tt }]);
        if (cid) {
          const stTxt = (qRes && qRes.started)
            ? "▶️ Video abhi GitHub par start ho gayi! Review card bante hi yahin aayega."
            : ((qRes && qRes.queued)
              ? `⏳ Queue me lagi (position: ${qRes.queueLen || 1}) — current video ke baad apne aap chalegi.`
              : `⚠️ Dispatch/Queue fail (${LAST_GH_DISPATCH_ERR || "check GitHub/queue"}).`);
          await tgReply(env.TG_TOKEN, cid, `🧠 *Hermes Deep-Research Script Aayi!*
🎬 ${tt} (${md})
${stTxt}`, true);
        }
        return new Response(JSON.stringify({ ok: true, mode: md, title: tt, started: !!(qRes && qRes.started), queued: (qRes && qRes.queued) || 0 }), { status: 200, headers: { "Content-Type": "application/json" } });
      } catch (e) {
        return new Response(JSON.stringify({ error: String(e).slice(0, 120) }), { status: 500, headers: { "Content-Type": "application/json" } });
      }
    }
    if (request.method === "GET" || request.method === "HEAD") {
      const u = new URL(request.url);
      if (u.pathname.startsWith("/media/tg/")) {
        return handleTgMediaBridge(env, u.pathname, u.searchParams.get("fb") || "", request.method === "HEAD");
      }
      if (u.pathname === "/media/proxy") {
        return handleProxyMediaBridge(u.searchParams.get("u") || "", u.searchParams.get("t") || "mp4", request.method === "HEAD");
      }
      return new Response("VideoTool Cloud Bridge v4.28 Auto-Pilot is LIVE!", { status: 200 });
    }
    if (request.method !== "POST") {
      return new Response("Method Not Allowed", { status: 405 });
    }
    let update;
    try {
      update = await request.json();
    } catch {
      return new Response("ok", { status: 200 });
    }
    // v3.86 AUTO-QUEUE: cloud_run.py calls /queue-next when current video finishes
    if (update && update._vg_queue_next && env.TG_TOKEN && update.auth === env.TG_TOKEN.slice(0, 16)) {
      await popAndStartNext(env, update.chat_id || env.ALLOWED_CHAT_ID);
      return new Response("ok", { status: 200 });
    }
    // v3.93 AUTO-PUBLISH: cloud_run.py registers finished video metadata & sends 1-tap Publish Approval Card
    if (update && update._vg_register_publish && env.TG_TOKEN && update.auth === env.TG_TOKEN.slice(0, 16)) {
      await registerPublishCard(env, update);
      return new Response("ok", { status: 200 });
    }
    // v6.32 CATEGORY SPRINT: yt_publish.py reports each uploaded YouTube video ID + category
    if (update && update._vg_yt_published && env.TG_TOKEN && update.auth === env.TG_TOKEN.slice(0, 16)) {
      await sprintRecordPublished(env, update);
      return new Response("ok", { status: 200 });
    }
    // v4.02 LAST-RUN LOG: cloud_run.py saves downloadable log_url & vrep_file_id for instant /log command
    if (update && update._vg_register_log && env.TG_TOKEN && update.auth === env.TG_TOKEN.slice(0, 16)) {
      await registerRunLog(env, update);
      try { await apxOnRunLog(env, update); } catch (e) { console.log("apxOnRunLog err:", e); }   // v7.11
      return new Response("ok", { status: 200 });
    }
    // v3.83: buttons (Short / Long / meri awaaz) ka jawab
    if (update.callback_query) {
      const cdata = (update.callback_query.data || "");
      if (cdata.startsWith("tr:")) {
        const p = handleTrendCallback(env, update.callback_query);
        if (ctx && ctx.waitUntil) ctx.waitUntil(p); else await p;
      } else if (cdata.startsWith("aq:")) {
        const p = handleApxCallback(env, update.callback_query);
        if (ctx && ctx.waitUntil) ctx.waitUntil(p); else await p;
      } else if (cdata.startsWith("ap:")) {
        const p = handleAp2Callback(env, update.callback_query);
        if (ctx && ctx.waitUntil) ctx.waitUntil(p); else await p;
      } else if (cdata.startsWith("pub:")) {
        const p = handlePublishCallback(env, update.callback_query);
        if (ctx && ctx.waitUntil) ctx.waitUntil(p); else await p;
      } else if (cdata.startsWith("vf:")) {
        await handleVfilterCallback(env, update.callback_query);
      } else if (cdata.startsWith("scancel:")) {
   await handleScheduleCancel(env, update.callback_query);
   return new Response("ok");
 }
 if (cdata.startsWith("vm:")) {
        await handleVmodeCallback(env, update.callback_query);
      } else if (cdata.startsWith("pl:")) {
        const p = handlePlannerCallback(env, update.callback_query);
        if (ctx && ctx.waitUntil) ctx.waitUntil(p); else await p;
      } else if (cdata.startsWith("vc:") || cdata.startsWith("vclink:")) {
        const p = handleViralClipCallback(env, update.callback_query);
        if (ctx && ctx.waitUntil) ctx.waitUntil(p); else await p;
      } else if (cdata.startsWith("series:")) {
        const p = handleSeriesCallback(env, update.callback_query);
        if (ctx && ctx.waitUntil) ctx.waitUntil(p); else await p;
      } else if (cdata.startsWith("nb:")) {
        const p = handleNightBatchCallback(env, update.callback_query);
        if (ctx && ctx.waitUntil) ctx.waitUntil(p); else await p;
      } else if (cdata.startsWith("wb:")) {
        const p = handleWeekBatchCallback(env, update.callback_query);
        if (ctx && ctx.waitUntil) ctx.waitUntil(p); else await p;
      } else if (cdata.startsWith("rb:")) {
        await handleRollbackConfirm(env, update.callback_query);
      } else {
        await handleChoice(env, update.callback_query);
      }
      return new Response("ok", { status: 200 });
    }
    const msg = update.message || update.edited_message;
    if (!msg) return new Response("ok", { status: 200 });

    const chatId = String(msg.chat.id);
    if (/^\/chatid(?:@\w+)?\b/i.test((msg.text || "").trim())) {
      await tgReply(env.TG_TOKEN, chatId, `🆔 *Is Chat / Group Ka ID:* \`${chatId}\`\n\n_(Cloudflare secret ALLOWED_CHAT_ID me comma lagakar ye ID jod dein, jaise: puranaID,${chatId})_`, true);
      return new Response("ok");
    }
    if (!isAllowedChat(env, chatId)) {
      return new Response("ok", { status: 200 });
    }

    // 1) Telegram ZIP auto-update (caption: update)
    const doc = msg.document;
    const cap = (msg.caption || "").trim().toLowerCase();
    const fnLo = (doc && doc.file_name ? doc.file_name.toLowerCase() : "");
    if (doc && fnLo.endsWith(".zip") && (cap.includes("update") || fnLo.startsWith("vg_"))) {
      const ok = await dispatchGH(env, "apply_update.yml", { action: "update", file_id: doc.file_id });
      await tgReply(env.TG_TOKEN, chatId, ok
        ? "📦 Update ZIP mil gayi! Cloud par compile aur install kar raha hoon (~40 sec)..."
        : "❌ GitHub update trigger fail. GH_TOKEN permissions (Contents + Actions: Read & Write) check karo.");
      return new Response("ok", { status: 200 });
    }

    // 1b) v3.69: cookies.txt (YouTube / X) phone se -> sirf file_id repo me (cookies khud repo me NAHI jaati)
    if (doc && (fnLo.endsWith(".txt") || fnLo.endsWith(".json")) && (fnLo.includes("cookie") || cap.includes("cookie"))) {
      const both = fnLo + " " + cap;
      // v7.0 FIX: pehle Pinterest ki cookies file bhi "youtube" maan li jaati thi -> YouTube cookies kharab ho jaati
      // thi. Ab file ke ANDAR dekh ke tay hota hai (youtube.com / x.com / pinterest).
      let kind = (both.includes("pinterest") || /(^|[^a-z])pin([^a-z]|$)/.test(both)) ? "pinterest"
        : ((both.includes("x.com") || both.includes("twitter") || /(^|[^a-z])x([^a-z]|$)/.test(both)) ? "x" : "");
      try {
        const gi = await (await fetch(`https://api.telegram.org/bot${env.TG_TOKEN}/getFile?file_id=${doc.file_id}`)).json();
        const fp = gi && gi.result && gi.result.file_path;
        if (fp) {
          const body = (await (await fetch(`https://api.telegram.org/file/bot${env.TG_TOKEN}/${fp}`)).text()).toLowerCase();
          const cnt = (re) => (body.match(re) || []).length;
          const c = { youtube: cnt(/youtube\.com/g), x: cnt(/(^|\s|\.)(x|twitter)\.com/g), pinterest: cnt(/pinterest\./g) };
          const best = Object.keys(c).sort((a, b) => c[b] - c[a])[0];
          if (c[best] > 0) kind = best;
        }
      } catch (e) {}
      if (!kind) kind = "youtube";
      const ok = await saveCookieRef(env, kind, doc.file_id);
      await tgReply(env.TG_TOKEN, chatId, ok
        ? `🍪 ${kind === "x" ? "X/Twitter" : (kind === "pinterest" ? "Pinterest" : "YouTube")} cookies mil gayi ✓ Agli video se apne aap lagengi.\n` +
          "Is message ko DELETE mat karna. Jaanch ke liye: SYSTEM JAANCH KARO"
        : "❌ Cookies save nahi hui – GH_TOKEN ko Contents: Read and write permission chahiye.", true);
      return new Response("ok", { status: 200 });
    }

    // v4.06: Gallery / Forwarded Video (ya video/mp4 File) -> turant 1-Tap Auto-Publish Card (BEFORE `if (!text) return`!)
    const vidObj = msg.video || (doc && /^video\//.test(doc.mime_type || "") ? doc : null);
    if (vidObj && vidObj.file_id && update.message) {
      await handleForwardedVideoPublish(env, chatId, vidObj, msg.caption || "");
      return new Response("ok", { status: 200 });
    }

    // v3.83: aapki awaaz (voice note / audio file) -> pehle chuni hui script ke saath video
    const aud = msg.voice || msg.audio || (doc && /^audio\//.test(doc.mime_type || "") ? doc : null);
    if (aud && update.message) {
      const pend = await readPending(env);
      if (!pend || !pend.script || Date.now() - (pend.ts || 0) > 6 * 3600e3) {
        await tgReply(env.TG_TOKEN, chatId, "🎙 Awaaz mil gayi, par koi script intezaar me nahi hai.\nPehle script bhejo -> '🎙 meri awaaz' button dabao -> phir awaaz bhejo.", true);
        return new Response("ok", { status: 200 });
      }
      if ((aud.file_size || 0) > 20 * 1024 * 1024) {
        await tgReply(env.TG_TOKEN, chatId, "❌ Awaaz ki file 20 MB se badi hai (Telegram bot limit). Voice note ya chhoti mp3/m4a bhejo.", true);
        return new Response("ok", { status: 200 });
      }
      const sc = `VOICE_FILE_ID: ${aud.file_id}\n` + pend.script;
      const ok = await dispatchGH(env, "make_video.yml", { script: sc, mode: pend.mode === "L" ? "LONG" : "SHORT" });
      await clearPending(env);
      await tgReply(env.TG_TOKEN, chatId, ok
        ? `🚀 Aapki AWAAZ ke saath ${pend.mode === "L" ? "LONG" : "SHORT"} video shuru ho gayi!\nBante hi download link + video yahin aayegi.`
        : "❌ GitHub render trigger fail ho gaya.", true);
      return new Response("ok", { status: 200 });
    }

    // v8.3: menu button "✏️ /veditor" / "👑 /sprint" -> "/veditor" (emoji aage ho to bhi command samjho);
    // "/veditor@BotName" (group / menu) -> "/veditor"
    let text = (msg.text || "").trim();
    {
      const mBtn = text.match(/^[^\p{L}\p{N}\/]{1,8}\s*(\/[A-Za-z_]+.*)$/su);
      if (mBtn) text = mBtn[1].trim();
      text = text.replace(/^(\/[A-Za-z_]+)@[A-Za-z0-9_]+/, "$1");
    }
    const tl = text.toLowerCase();
    if (!text) return new Response("ok", { status: 200 });
    // v8.3: "/" wali command list (veditor, test…) Telegram me apne-aap taaza (har naye worker version pe ek baar)
    if (text.startsWith("/") && !globalThis.__VG_CMDS_SYNCED) {
      globalThis.__VG_CMDS_SYNCED = true;
      try {
        const p = tgApi(env, "setMyCommands", { commands: BOT_COMMANDS });
        if (ctx && ctx.waitUntil) ctx.waitUntil(p); else await p;
      } catch (e) {}
    }

    // 2) Start / Menu / Guide (+ auto-sync Telegram "/" command autocomplete menu!)
    if (tl === "/start" || tl === "/menu") {
      await tgApi(env, "setMyCommands", { commands: BOT_COMMANDS });
      await tgReply(env.TG_TOKEN, chatId,
        "☁️ VideoTool Cloud v8.3 (V-Editor /veditor + Draft + Test Mode) LIVE hai!\n✅ Short/Long alag Trends, Influencer category, Full-Screen Shorts aur Realistic Newspaper sab active hain:", true);
      return new Response("ok", { status: 200 });
    }
    if (tl === "/weekbatch" || tl.startsWith("/weekbatch ")) {
      await sendWeekBatchMenu(env, chatId, "🏭 *Weekly Video Factory (Kaggle GPU)*\nCategory chunein — saare videos *Review-Only* aayenge (jo aap bolenge wahi publish hoga):");
      return new Response("ok", { status: 200 });
    }
    if (tl === "/hermes" || tl.startsWith("/hermes ")) {
      await tgApi(env, "sendMessage", {
        chat_id: chatId,
        text: "⚡ *Hermes AI Studio (Lightning AI)*\nNeeche button par tap karke seedha Studio *Start* karein — Bot #2 15 second mein auto-chalu ho jayega:",
        parse_mode: "Markdown",
        reply_markup: {
          inline_keyboard: [[{ text: "⚡ Wake Hermes Studio (Lightning AI)", url: "https://platform.lightning.ai/laxmandan2489-org/my-studios" }]]
        }
      });
      return new Response("ok", { status: 200 });
    }
    if (tl === "/startgpu" || tl.startsWith("/startgpu ")) {
      const ku = (env.KAGGLE_USERNAME || "").trim();
      const kk = (env.KAGGLE_KEY || "").trim();
      const kslug = (env.KAGGLE_KERNEL || "").trim();
      if (!ku || !kk || !kslug) {
        await tgReply(env.TG_TOKEN, chatId, "❌ Cloudflare Worker mein KAGGLE_USERNAME, KAGGLE_KEY, ya KAGGLE_KERNEL missing hai.", true);
        return new Response("ok", { status: 200 });
      }
      const parts = kslug.split("/");
      const kUser = parts.length > 1 ? parts[0] : ku;
      const kName = parts.length > 1 ? parts[1] : kslug;
      const auth = "Basic " + btoa(`${ku}:${kk}`);
      try {
        const pullRes = await fetch(`https://www.kaggle.com/api/v1/kernels/pull?userName=${encodeURIComponent(kUser)}&kernelSlug=${encodeURIComponent(kName)}`, {
          headers: { Authorization: auth },
        });
        if (!pullRes.ok) {
          await tgReply(env.TG_TOKEN, chatId, `❌ Kaggle pull error (${pullRes.status}). Check KAGGLE_KEY/KAGGLE_KERNEL.`, true);
          return new Response("ok", { status: 200 });
        }
        const pullData = await pullRes.json();
        const meta = pullData.metadata || {};
        const pushBody = {
          slug: `${kUser}/${kName}`,
          newTitle: meta.title || kName,
          text: pullData.blob?.source || "",
          language: meta.language || "python",
          kernelType: meta.kernelType || "notebook",
          isPrivate: meta.isPrivate !== undefined ? meta.isPrivate : true,
          enableGpu: true,
          enableInternet: true,
          accelerator: "NvidiaTeslaP100",
        };
        const pushRes = await fetch("https://www.kaggle.com/api/v1/kernels/push", {
          method: "POST",
          headers: { Authorization: auth, "Content-Type": "application/json" },
          body: JSON.stringify(pushBody),
        });
        if (pushRes.ok) {
          await tgReply(env.TG_TOKEN, chatId, `🚀 *Kaggle P100 GPU Start Ho Gaya!*\nKernel: \`${kUser}/${kName}\`\n3–5 minute mein *Ready* message yahan aa jayega.`, true);
        } else {
          const errTxt = (await pushRes.text()).slice(0, 180);
          await tgReply(env.TG_TOKEN, chatId, `❌ Kaggle start fail (${pushRes.status}): ${errTxt}`, true);
        }
      } catch (e) {
        await tgReply(env.TG_TOKEN, chatId, `❌ Kaggle /startgpu error: ${String(e).slice(0, 140)}`, true);
      }
      return new Response("ok", { status: 200 });
    }
    if (tl === "/comfy" || tl.startsWith("/comfy ") || text.includes("/comfy")) {
      const arg = text.replace(/^.*?\/comfy\s*/i, "").trim();
      if (arg.startsWith("http")) {
        const cleanU = arg.replace(/\/+$/, "");
        await saveComfyUrl(env, { url: cleanU, gpu: "Manual", updated_at: Date.now() });
        await tgReply(env.TG_TOKEN, chatId, `✅ ComfyUI URL save ho gaya:\n${cleanU}`, true);
        return new Response("ok", { status: 200 });
      }
      const cur = await readComfyUrl(env);
      if (!cur || !cur.url) {
        await tgReply(env.TG_TOKEN, chatId, "🔴 Abhi koi Kaggle/ComfyUI GPU connected nahi hai.\nKaggle par *Save & Run All* dabane par link apne aap yahan aayega!", true);
        return new Response("ok", { status: 200 });
      }
      let live = false;
      try {
        const pr = await fetch(cur.url.replace(/\/+$/, "") + "/system_stats", { signal: AbortSignal.timeout(4500) });
        live = pr.ok;
      } catch {}
      await tgReply(
        env.TG_TOKEN,
        chatId,
        live
          ? `🟢 *Kaggle GPU LIVE hai!* (${cur.gpu || "GPU"})\n🔗 ${cur.url}`
          : `🔴 *Kaggle GPU abhi band hai* (purana link: ${cur.url})\nDobara chalane ke liye Kaggle par *Save & Run All* dabayein.`,
        true
      );
      return new Response("ok", { status: 200 });
    }
    if (tl === "/jaanch" || text.includes("/jaanch")) {
      const ok = await dispatchGH(env, "make_video.yml", { script: "SYSTEM JAANCH KARO", mode: "SHORT" }, true);
      await tgReply(
        env.TG_TOKEN,
        chatId,
        ok
          ? "🩺 *SYSTEM JAANCH shuru ho gayi hai!*\n1–2 minute me saari API keys, YouTube cookies aur Kaggle GPU ki report yahin aayegi."
          : "❌ System Jaanch start nahi ho paayi — /status check karein.",
        true
      );
      return new Response("ok", { status: 200 });
    }
    if (tl === "/guide" || text.includes("/guide")) {
      await tgReply(env.TG_TOKEN, chatId, GUIDE_TEXT, true);
      return new Response("ok", { status: 200 });
    }

    // 2b) v4.10: 🔥 /trends (Separate SHORT 9:16 vs LONG 5-6m 16:9 + Category Viral Scripts)
    if (tl === "/trends" || tl === "/trend" || tl === "trends" || tl === "trend" || text.includes("/trends")) {
      const p = handleTrendsCommand(env, chatId);
      if (ctx && ctx.waitUntil) ctx.waitUntil(p); else await p;
      return new Response("ok", { status: 200 });
    }
    // 2b.5) v5.4: 🎬 /viralclips (100% Automatic Hindi Countdown Viral Clips Menu + Auto-Hunt 3-4/Day)
    if (tl === "/viralclips" || tl.startsWith("/viralclips ") || tl === "/xclip" || tl.startsWith("/xclip ")) {
      await tgReply(env.TG_TOKEN, chatId, "🚫 Viral clip videos band hain (v8.3). Auto-Pilot ab roz 8 FACT videos banata hai: 2 LONG + 6 SHORT. Category: /sprint", false);
      return new Response("ok", { status: 200 });
    }
    if (false) {
      const p = handleViralClipsCommand(env, chatId);
      if (ctx && ctx.waitUntil) ctx.waitUntil(p); else await p;
      return new Response("ok", { status: 200 });
    }
    // 2b.55) v8.3: ✏️ /veditor – pichhli videos ke Edit link (V-Plan hata diya)
    if (tl === "/veditor" || tl.startsWith("/veditor ") || tl === "/vplan" || tl.startsWith("/vplan ")) {
      await handleVeditorCommand(env, chatId);
      return new Response("ok", { status: 200 });
    }
    // 2b.55b) v8.9.5: 🍪 /clearcookies – expire YouTube/X/Pinterest cookies saaf karo
    if (tl === "/clearcookies" || tl.startsWith("/clearcookies ") || tl === "/clearcookie") {
      try {
        const curCk = await readGhJson(env, "/contents/seekha/cookies_ref.json", {});
        await writeGhJson(env, "/contents/seekha/cookies_ref.json", {}, curCk.sha, "v8.9.5 clear expired cookies");
        await tgReply(env.TG_TOKEN, chatId, "🍪 Purani/expire cookies saaf kar di hain ✓\nAb YouTube bina cookies (tv/mweb client) se chalega. Jab chahein nayi cookies.txt bhej sakte hain.", false);
      } catch (e) {
        await tgReply(env.TG_TOKEN, chatId, "❌ Cookies saaf nahi hui: " + String(e).slice(0, 100), false);
      }
      return new Response("ok", { status: 200 });
    }
    // 2b.56) v8.3: 🧪 /test N – alag category ki test videos (publish nahi, sirf report)
    if (tl === "/test" || tl.startsWith("/test ")) {
      const n = Math.max(1, Math.min(12, parseInt((tl.split(/\s+/)[1] || "6"), 10) || 6));
      const base = Math.floor(Math.random() * 24);
      const items = [];
      for (let k = 0; k < n; k++) items.push({ script: `VG_TEST_SCRIPT: ${(base + k * 2) % 24}`, mode: "SHORT", ts: Date.now() });
      const res = await enqueueOrStart(env, items);
      await tgReply(env.TG_TOKEN, chatId, (res.started + res.queued) > 0
        ? `🧪 Test: ${res.started} shuru + ${res.queued} queue me (har video alag category). Har ek ke baad score + kamzor lines ki report aayegi. Publish kuch nahi hoga.`
        : "❌ Test shuru nahi hua (GH_TOKEN / queue).", false);
      return new Response("ok", { status: 200 });
    }
    // 2b.6) v6.5: 📺 /series (Category-wise 5-6 Min Long Countdown Parts — Manual Default, Auto-Pilot OFF)
    if (tl === "/series" || tl.startsWith("/series ") || text.includes("/series")) {
      const p = handleSeriesCommand(env, chatId);
      if (ctx && ctx.waitUntil) ctx.waitUntil(p); else await p;
      return new Response("ok", { status: 200 });
    }
    // 2b.65) v6.11: 🌙 /nightbatch (Raat ko auto batch: 10 Viral + 10 Fact + 3 Long -> subah best chun ke publish)
    if (tl === "/nightbatch" || tl.startsWith("/nightbatch ") || text.includes("/nightbatch")) {
      // v7.0: Night Batch hata diya (user: sirf Auto-Pilot). Purani raat wali kataar bhi saaf.
      const p = (async () => {
        try {
          const nb = await readGhJson(env, "seekha/night_batch.json", {});
          if (nb.data && nb.data.enabled) { nb.data.enabled = false; await writeGhJson(env, "seekha/night_batch.json", nb.data, nb.sha, "v7.0 night batch removed"); }
        } catch (e) {}
        await tgReply(env.TG_TOKEN, chatId, "🌙 Night Batch ab band (hata diya gaya). Roz ki videos ke liye sirf 🤖 /autopilot use karo — ON = 8 video/din, OFF = kuch bhi apne aap nahi.", true);
      })();
      if (ctx && ctx.waitUntil) ctx.waitUntil(p); else await p;
      return new Response("ok", { status: 200 });
    }
    // 2c) v4.10: 📈 /planner (Winner-Lock & Auto-Pivot Stats Brain + Manual Daily/Long Trigger)
    if (tl === "/planner" || tl.startsWith("/planner ") || text.includes("/planner")) {
      const p = handlePlannerCommand(env, chatId, text);
      if (ctx && ctx.waitUntil) ctx.waitUntil(p); else await p;
      return new Response("ok", { status: 200 });
    }
    if (tl.startsWith("/competitors") || tl.startsWith("/comp")) {
      await handleCompetitorsCommand(env, chatId, text);
      return new Response("ok", { status: 200 });
    }

    // 3) 5-Shorts Master Prompt & Long Documentary Prompt
    // v8.3: prompt EK hi message me (pehle 2 message aate the) – ChatGPT/Gemini me paste -> script yahan bhejo
    if (tl === "/prompt" || tl === "/aaj" || tl === "prompt" || tl === "प्रॉम्प्ट" || text.includes("Aaj shuru karo") || text.includes("Short Prompt")) {
      await tgReply(env.TG_TOKEN, chatId, SHORTS_PROMPT, false);
      return new Response("ok", { status: 200 });
    }
    if (tl === "/longprompt" || tl === "/aaj long" || tl === "long prompt" || tl === "लॉन्ग प्रॉम्प्ट" || text.includes("Long Prompt")) {
      await tgReply(env.TG_TOKEN, chatId, LONG_PROMPT, false);
      return new Response("ok", { status: 200 });
    }

    // 4) REAL /rok -> Cancel running & queued GitHub Actions jobs + clear FIFO queue!
    if (tl === "/rok" || text.includes("/rok") || tl === "rok" || tl === "stop") {
      const canceled = await cancelActiveRuns(env);
      const qCleared = await clearQueue(env);
      await tgReply(env.TG_TOKEN, chatId, (canceled > 0 || qCleared > 0)
        ? `🛑 ${canceled} chal rahi video roki + ${qCleared} line (queue) me lagi scripts hata di gayi hain!`
        : "ℹ️ Abhi cloud par koi video nahi chal rahi hai.", true);
      return new Response("ok", { status: 200 });
    }

    // 5a) Live /status from GitHub Actions API
    if (tl === "/status" || text.includes("/status")) {
      const summary = await getRunsSummary(env);
      await tgReply(env.TG_TOKEN, chatId, summary, true);
      return new Response("ok", { status: 200 });
    }

    // 5b) v4.02 Instant /log -> sends actual downloadable last_video_log.txt + VISUAL_REPORT.md in Telegram!
    if (tl === "/log" || text.includes("/log") || tl === "log") {
      await sendLatestLogFiles(env, chatId);
      return new Response("ok", { status: 200 });
    }

    // v6.3 Auto-Pilot v2 commands
    if (tl === "/autopilot" || tl.startsWith("/autopilot ")) {
      await handleAutopilotCommand(env, chatId, text);
      return new Response("ok");
    }
    if (tl === "/xclip" || tl.startsWith("/xclip ")) {     // v6.3.2: /xclip <keyword> -> X search se viral Short
      const kw = text.replace(/^\/xclip/i, "").trim();
      if (!kw) {
        await tgReply(env.TG_TOKEN, chatId, "Aise bhejo: /xclip elephant rescue  (X pe us shabd ki top viral video se Short banega)", true);
      } else {
        const ok = await launchViralClipRender(env, `xsearch:q=${kw.replace(/[\r\n]+/g, " ").slice(0, 80)}`, "", "news");
        await tgReply(env.TG_TOKEN, chatId, ok ? `🐦 X pe "${kw.slice(0, 50)}" ki top viral video dhoond raha hoon...` : "❌ Render shuru nahi hua.", true);
      }
      return new Response("ok");
    }
    if (tl === "/timing" || tl.startsWith("/timing ")) {
      await tgReply(env.TG_TOKEN, chatId, await ap2TimingText(env), true);
      return new Response("ok");
    }
    if (tl === "/ytchannel" || tl.startsWith("/ytchannel ")) {
      await handleYtChannelCommand(env, chatId, text);
      return new Response("ok");
    }
    // 5b.4) v4.34 Smart 3/Day Publish Schedule Queue (/schedule)
    if (tl === "/schedule" || tl.startsWith("/schedule ") || text.includes("/schedule")) {
      await showScheduleQueue(env, chatId);
      return new Response("ok");
    }
    // 5b.5) v4.27 Visual Mode Switch (/vmode ai | /vmode stock | /vmode)
    if (tl === "/vmode" || tl.startsWith("/vmode ") || text.includes("/vmode")) {
      const arg = tl.replace(/.*\/vmode/, "").trim();
      if (arg === "ai" || arg === "cinematic" || arg === "on") {
        await setVmodeState(env, chatId, true);
      } else if (arg === "stock" || arg === "purana" || arg === "off") {
        await setVmodeState(env, chatId, false);
      } else {
        await showVmodeMenu(env, chatId);
      }
      return new Response("ok", { status: 200 });
    }
    // v6.29: /textcard on | off -> Hindi text cards wapas / band (default band = visual-first)
    if (tl === "/textcard" || tl.startsWith("/textcard ")) {
      const arg = tl.replace("/textcard", "").trim();
      const cur = await readGhJson(env, SETTINGS_PATH, []);
      const arr = Array.isArray(cur.data) ? cur.data : [];
      let on = arr.includes("textcards_on");
      if (arg === "on" || arg === "chalu" || arg === "1") on = true;
      else if (arg === "off" || arg === "band" || arg === "0") on = false;
      if (arg) {
        const next = arr.filter(x => x !== "textcards_on");
        if (on) next.push("textcards_on");
        await writeGhJson(env, SETTINGS_PATH, next, cur.sha, `textcards ${on ? "on" : "off"}`);
      }
      await tgReply(env.TG_TOKEN, chatId, on
        ? "📝 Text cards CHALU (purana style: number / saal / news / keyword ke dabbe).\nVisual-first wapas: /textcard off"
        : "🎨 VISUAL-FIRST chalu: Hindi text ke dabbe band, har line visuals + motion se.\nPurane text cards: /textcard on", false);
      return new Response("ok", { status: 200 });
    }

    // v6.32: /sprint -> 15-Video Category Sprint status + manual view check / switch
    if (tl === "/sprint" || tl.startsWith("/sprint ") || text.includes("/sprint")) {
      const arg = text.replace(/^.*?\/sprint\s*/i, "").trim().toLowerCase();
      if (arg === "check" || arg === "sync") {
        const rep = await sprintCheckViewsAndSwitch(env, true);
        await tgReply(env.TG_TOKEN, chatId, rep, false);
        return new Response("ok", { status: 200 });
      }
      if (arg === "next") {
        const rep = await sprintForceNext(env);
        await tgReply(env.TG_TOKEN, chatId, rep, false);
        return new Response("ok", { status: 200 });
      }
      if (arg && SPRINT_ORDER.includes(arg)) {
        const { data, sha } = await sprintRead(env);
        const prev = data.active_cat;
        data.active_idx = SPRINT_ORDER.indexOf(arg);
        data.active_cat = arg;
        data.target = SPRINT_TARGET;
        await writeGhJson(env, SPRINT_PATH, data, sha, `v7.8 sprint set ${arg}`);
        await tgReply(env.TG_TOKEN, chatId, `✅ Fact Category Sprint set: ${prev.toUpperCase()} → ${arg.toUpperCase()} (target: ${SPRINT_TARGET} videos)`, false);
        return new Response("ok", { status: 200 });
      }
      const stTxt = await sprintStatusText(env);
      await tgReply(env.TG_TOKEN, chatId, stTxt, false);
      return new Response("ok", { status: 200 });
    }
    // v6.27: /fb on | /fb off -> Facebook auto-post chalu/band
    if (tl === "/fb" || tl.startsWith("/fb ")) {
      const arg = tl.replace("/fb", "").trim();
      const cur = await readGhJson(env, SETTINGS_PATH, []);
      const arr = Array.isArray(cur.data) ? cur.data : [];
      let off = arr.includes("fb_off");
      if (arg === "off" || arg === "band" || arg === "0") off = true;
      else if (arg === "on" || arg === "chalu" || arg === "1") off = false;
      if (arg) {
        const next = arr.filter(x => x !== "fb_off");
        if (off) next.push("fb_off");
        await writeGhJson(env, SETTINGS_PATH, next, cur.sha, `fb ${off ? "off" : "on"}`);
      }
      await tgReply(env.TG_TOKEN, chatId, off
        ? "📴 Facebook auto-post BAND hai.\nAb bot sirf YouTube + Instagram (Reel + Story) daalega — schedule wali videos me bhi.\nWapas chalu: /fb on"
        : "📘 Facebook auto-post CHALU hai (Page Reel + Story).\nBand karna ho: /fb off", false);
      return new Response("ok", { status: 200 });
    }

    // 5c) v4.02 Reversible Visual Quality Filter Toggle (/vfilter on | /vfilter off | /vfilter)
    if (tl === "/vfilter" || tl.startsWith("/vfilter ") || text.includes("/vfilter")) {
      const arg = tl.replace("/vfilter", "").trim();
      if (arg === "off" || arg === "band" || arg === "0") {
        await setVfilterState(env, chatId, false);
      } else if (arg === "on" || arg === "chalu" || arg === "1") {
        await setVfilterState(env, chatId, true);
      } else {
        await showVfilterMenu(env, chatId);
      }
      return new Response("ok", { status: 200 });
    }

    // 5d) v4.05 /republish -> Show last 10 rendered videos (with saved Cover + Story + Caption) for 1-tap Re-Upload!
    if (tl === "/republish" || tl === "/reupload" || tl.startsWith("/republish ") || text.includes("/republish")) {
      await showRepublishVault(env, chatId);
      return new Response("ok", { status: 200 });
    }

    // 5e) v4.05 /publish <direct_mp4_url> | <Title> -> Publish any 20MB-200MB old video via link!
    if (tl.startsWith("/publish ")) {
      await handleManualPublishUrl(env, chatId, text.slice(9).trim());
      return new Response("ok", { status: 200 });
    }

    // 6) v3.93 Rollback /purana with 1-tap safety confirmation (stops accidental pocket-taps!)
    if (tl === "/purana" || text.includes("/purana")) {
      await tgApi(env, "sendMessage", {
        chat_id: chatId,
        text: "⚠️ Kya sach me pichhle version par rollback (/purana) karna hai?",
        reply_markup: {
          inline_keyboard: [
            [{ text: "✅ Haan, Rollback Karo", callback_data: "rb:go" }, { text: "❌ Cancel", callback_data: "rb:no" }],
          ],
        },
      });
      return new Response("ok", { status: 200 });
    }

    // 6a) v5.4 Direct X/Twitter or Reddit Clip Link Auto-Detect -> 1-Tap Hindi Countdown Short!
    const vcUrlMatch = text.match(/https?:\/\/(?:www\.|mobile\.)?(?:x\.com|twitter\.com|reddit\.com|v\.redd\.it)\/\S+/i);
    if (vcUrlMatch && text.split("\n").length <= 3 && !text.toUpperCase().startsWith("VIRAL_CLIP:")) {
      const p = handleDirectViralClipLink(env, chatId, vcUrlMatch[0], text.replace(vcUrlMatch[0], "").trim());
      if (ctx && ctx.waitUntil) ctx.waitUntil(p); else await p;
      return new Response("ok", { status: 200 });
    }

    if (/@vg_hermes_ai_bot\b/i.test(text)) return new Response("ok", { status: 200 });

    if (text.length < 15) {
      await tgReply(env.TG_TOKEN, chatId, "⚠️ Script bahut chhoti hai. Poori script bhejo ya neeche ka button dabao!", true);
      return new Response("ok", { status: 200 });
    }

    // 6b) v3.83: script aayi -> pehle poochho: Short / Long / meri awaaz (pehle seedha Short ban jaati thi)
    const firstUp = text.split("\n")[0].trim().toUpperCase();
    const explicit = /^(LONG|LAMBI|SHORT|SHORTS)\b/.test(firstUp) || /^(SYSTEM JAANCH|YTDLP JAANCH|SYSTEM CHECK)/.test(firstUp);
    if (!explicit && update.message) {
      await askChoice(env, chatId, msg.message_id, text);
      return new Response("ok", { status: 200 });
    }

    // 7) Multi-script (====) or Single Script Render!
    const parts = text.split(/\n\s*={3,}\s*\n/).map(s => s.trim()).filter(s => s.length >= 25);
    const scripts = parts.length >= 2 ? parts : [text];
    let startedNow = 0, queuedCnt = 0;
    for (let si = 0; si < scripts.length; si++) {
      const sc = scripts[si];
      const isLong = sc.toUpperCase().startsWith("LONG");
      if (startedNow > 0) {
        await enqueueRenderJob(env, "make_video.yml", { script: sc, mode: isLong ? "LONG" : "SHORT" });
        queuedCnt++;
      } else {
        const ok = await dispatchGH(env, "make_video.yml", { script: sc, mode: isLong ? "LONG" : "SHORT" });
        if (ok) { if (LAST_GH_QUEUED) queuedCnt++; else startedNow++; }
      }
    }
    await tgReply(env.TG_TOKEN, chatId, (startedNow + queuedCnt) > 0
      ? (startedNow > 0
          ? `🚀 1 video abhi shuru ho gayi hai` + (queuedCnt > 0 ? ` aur ${queuedCnt} video strict 1-by-1 queue mein lag gayi hain!` : `!\nBante hi Telegram par aayegi.`)
          : `🕒 Abhi ek video chal rahi hai — aapki ${queuedCnt} video queue mein add ho gayi hai, pehli khatam hote hi apne aap shuru hogi!`)
      : "❌ GitHub render trigger fail ho gaya. GH_TOKEN aur GH_REPO check karo.", true);
    return new Response("ok", { status: 200 });
  },

  // v4.10 AUTO-PILOT CRON:
  //   30 3 * * *       -> Daily 9:00 AM IST  (5 Viral Shorts topics — 70-80% Winner Category!)
  //   30 11 * * 0,2,4  -> Tue/Thu/Sun 5:00 PM IST (5 Viral Long 5-6 min 16:9 topics!)
  async scheduled(event, env, ctx) {
    const cr = event && event.cron ? event.cron : "";
    // v6.3: ek ke baad ek (pehle sab saath chalte the -> queue check me race, 2 render ek saath)
    APX_BUSY_CRON = false;
    const p = (async () => {
      try { await runScheduledPublishes(env); } catch (e) {}   // v7.11: exact slot time publish sabse pehle
      try { await finishPendingIgReels(env); } catch (e) {}   // v6.27: atki IG Reels apne aap publish
      try { await drainRenderQueue(env); } catch (e) {}
      try { await autoManageGpuAutopilot(env); } catch (e) {}   // v9.13: GPU idle + <3d stock -> auto-resume CPU Auto-Pilot
      try { await runAutoPilotV2(env); } catch (e) {}
      try { await sprintCheckViewsAndSwitch(env, false); } catch (e) {}   // v6.32: category sprint views/subs check
      // v7.0: nbTick (Night Batch) hata diya – sirf Auto-Pilot apne aap videos banata hai
    })();
    if (ctx && ctx.waitUntil) ctx.waitUntil(p); else await p;
  },
};

async function ghFetch(env, path, method = "GET", body = null) {
  const opts = {
    method,
    headers: {
      "Authorization": `Bearer ${env.GH_TOKEN}`,
      "Accept": "application/vnd.github+json",
      "User-Agent": "VideoTool-Cloud-Worker",
      "Content-Type": "application/json",
    },
  };
  if (body) opts.body = JSON.stringify(body);
  return fetch(`https://api.github.com/repos/${env.GH_REPO}${path}`, opts);
}

// ---------------- v3.83: Short / Long / meri awaaz chunav ----------------
const CHOICE_KB = {
  inline_keyboard: [
    [{ text: "📱 Short", callback_data: "mk:S" }, { text: "📺 Long video", callback_data: "mk:L" }],
    [{ text: "🎙 Short + meri awaaz", callback_data: "mv:S" }, { text: "🎙 Long + meri awaaz", callback_data: "mv:L" }],
    [{ text: "❌ Cancel", callback_data: "mk:X" }],
  ],
};

async function tgApi(env, method, payload) {
  return fetch(`https://api.telegram.org/bot${env.TG_TOKEN}/${method}`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
  });
}

async function askChoice(env, chatId, replyTo, text) {
  const n = text.split(/\n\s*={3,}\s*\n/).filter(s => s.trim().length >= 25).length;
  await tgApi(env, "sendMessage", {
    chat_id: chatId, reply_to_message_id: replyTo,
    text: `🎬 Script mil gayi${n >= 2 ? ` (${n} scripts)` : ""}! Kaunsi video banaun?`,
    reply_markup: CHOICE_KB,
  });
}

function splitScripts(text) {
  const parts = text.split(/\n\s*={3,}\s*\n/).map(s => s.trim()).filter(s => s.length >= 25);
  return parts.length >= 2 ? parts : [text];
}

async function handleChoice(env, cq) {
  const chatId = String(cq.message && cq.message.chat ? cq.message.chat.id : "");
  await tgApi(env, "answerCallbackQuery", { callback_query_id: cq.id });
  if (!isAllowedChat(env, chatId)) return;
  const data = cq.data || "";
  const orig = (cq.message.reply_to_message && (cq.message.reply_to_message.text || "")) || "";
  const edit = (t) => tgApi(env, "editMessageText", { chat_id: chatId, message_id: cq.message.message_id, text: t });
  if (data === "mk:X") { await edit("❌ Cancel – koi video nahi banegi."); return; }
  if (!orig.trim()) { await edit("⚠️ Script nahi mili (purana message). Script dobara bhejo."); return; }
  const mode = data.endsWith(":L") ? "L" : "S";
  if (data.startsWith("mv:")) {
    const ok = await savePending(env, { script: orig, mode, ts: Date.now() });
    await edit(ok
      ? `🎙 ${mode === "L" ? "LONG" : "SHORT"} + aapki awaaz.\nAb POORI script padh ke apni awaaz bhejo (voice note ya mp3/m4a file, 20 MB tak).\nShaant jagah, saaf awaaz – lines ki timing isi se banegi.`
      : "❌ Script save nahi hui – GH_TOKEN ko Contents: Read and write chahiye.");
    return;
  }
  const vmode = mode === "L" ? "LONG" : "SHORT";
  const rawParts = splitScripts(orig);
  let upgradedAny = false;
  const items = [];
  for (const sc of rawParts) {
    // v4.22 Auto Hint Doctor: auto-upgrade weak/missing/trap '||' hints on pasted scripts too (fast 8.5s cap, silent fallback)
    const opt = (rawParts.length === 1) ? await autoOptimizePastedScript(env, sc, mode === "L") : { script: sc, upgraded: false };
    if (opt.upgraded) upgradedAny = true;
    items.push({ script: opt.script, mode: vmode, ts: Date.now() });
  }
  const optNote = upgradedAny ? "\n🧠 Auto Hint Doctor: weak visual hints apne-aap upgrade kar diye ✓" : "";
  const res = await enqueueOrStart(env, items);
  if (res.started > 0 && res.queued > 0) {
    await edit(`🚀 1 ${vmode} video abhi shuru ho gayi + ${res.queued} videos line (queue) me lag gayi!\nEk ke baad ek apne aap banengi. /status se haal dekho, /rok se sab roko.`);
  } else if (res.started > 0) {
    await edit(`🚀 ${vmode} video cloud par shuru!\nBante hi haatho-haath video + download link yahin aayegi. /status se haal dekho, /rok se roko.`);
  } else if (res.queued > 0) {
    await edit(`📋 Line (Queue) me lag gayi! (Abhi queue me ${res.queueLen} script)\nPehli video complete hote hi apne aap shuru hogi. /rok se sab cancel kar sakte ho.`);
  } else {
    await edit("❌ GitHub render trigger fail ho gaya. GH_TOKEN aur GH_REPO check karo.");
  }
}

function b64e(str) {
  const bytes = new TextEncoder().encode(str); let bin = "";
  for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  return btoa(bin);
}
function b64d(b) {
  const bin = atob((b || "").replace(/\n/g, "")); const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new TextDecoder().decode(bytes);
}

// ---------------- v3.86: 1-by-1 Automatic Multi-Script FIFO Queue ----------------
const QUEUE_PATH = "/contents/seekha/video_queue.json";
async function readQueue(env) {
  try {
    const g = await ghFetch(env, QUEUE_PATH);
    if (!g.ok) return { items: [], sha: undefined };
    const j = await g.json();
    const arr = JSON.parse(b64d(j.content) || "[]");
    return { items: Array.isArray(arr) ? arr : [], sha: j.sha };
  } catch (e) { return { items: [], sha: undefined }; }
}
async function saveQueue(env, items, sha) {
  const body = { message: `queue update (${items.length})`, content: b64e(JSON.stringify(items)), branch: "main" };
  if (sha) body.sha = sha;
  const r = await ghFetch(env, QUEUE_PATH, "PUT", body);
  return r.ok;
}
async function clearQueue(env) {
  const q = await readQueue(env);
  if (!q.items.length) return 0;
  await saveQueue(env, [], q.sha);
  return q.items.length;
}
async function hasActiveVideoRun(env) {
  for (const st of ["in_progress", "queued"]) {
    const r = await ghFetch(env, `/actions/workflows/make_video.yml/runs?status=${st}&per_page=3`);
    if (r.ok) {
      const j = await r.json();
      if ((j.workflow_runs || []).length > 0) return true;
    }
  }
  return false;
}
async function enqueueOrStart(env, newItems) {
  const busy = await hasActiveVideoRun(env);
  let started = 0, toQueue = [];
  if (!busy && newItems.length > 0) {
    const ok = await dispatchGH(env, "make_video.yml", { script: newItems[0].script, mode: newItems[0].mode });
    if (ok) { started = 1; toQueue = newItems.slice(1); }
    else { return { started: 0, queued: 0, queueLen: 0 }; }
  } else {
    toQueue = newItems;
  }
  let qLen = 0;
  if (toQueue.length > 0) {
    const q = await readQueue(env);
    const merged = q.items.concat(toQueue).slice(0, 15);
    const saved = await saveQueue(env, merged, q.sha);
    qLen = saved ? merged.length : q.items.length;
    if (!saved && started === 0) return { started: 0, queued: 0, queueLen: q.items.length };
  }
  return { started, queued: toQueue.length, queueLen: qLen };
}
async function popAndStartNext(env, chatId) {
  const q = await readQueue(env);
  if (!q.items.length) return;
  const next = q.items[0];
  const rest = q.items.slice(1);
  const ok = await dispatchGH(env, "make_video.yml", { script: next.script, mode: next.mode || "SHORT" });
  if (ok) {
    await saveQueue(env, rest, q.sha);
  }
  if (chatId) {
    const firstLn = (next.script || "").split("\n").find(l => l.trim() && !/^(MODE|TITLE|LONG)/i.test(l.trim())) || "Agli video";
    await tgReply(env.TG_TOKEN, chatId, ok
      ? `▶️ Queue se agli ${next.mode || "SHORT"} video shuru ho gayi! (Baaki ${rest.length} line me)\n${firstLn.slice(0, 60)}`
      : `⚠️ Queue se agli video start nahi ho paayi (${LAST_GH_DISPATCH_ERR || "dispatch fail"}) — video queue me safe hai!`, true);
  }
}

const COMFY_PATH = "/contents/seekha/comfy_url.json";
async function readComfyUrl(env) {
  try {
    const g = await ghFetch(env, COMFY_PATH);
    if (!g.ok) return null;
    const j = await g.json();
    const d = JSON.parse(b64d(j.content) || "{}");
    d._sha = j.sha; return d;
  } catch (e) { return null; }
}
async function saveComfyUrl(env, obj) {
  const cur = await readComfyUrl(env);
  const body = { message: "v6.25: update live comfy_url", content: b64e(JSON.stringify(obj)), branch: "main" };
  if (cur && cur._sha) body.sha = cur._sha;
  const r = await ghFetch(env, COMFY_PATH, "PUT", body);
  return r.ok;
}
const PENDING = "/contents/seekha/pending_voice.json";
async function readPending(env) {
  try {
    const g = await ghFetch(env, PENDING);
    if (!g.ok) return null;
    const j = await g.json();
    const d = JSON.parse(b64d(j.content) || "{}");
    d._sha = j.sha; return d;
  } catch (e) { return null; }
}
async function savePending(env, obj) {
  const cur = await readPending(env);
  const body = { message: "pending voice script", content: b64e(JSON.stringify(obj)), branch: "main" };
  if (cur && cur._sha) body.sha = cur._sha;
  const r = await ghFetch(env, PENDING, "PUT", body);
  return r.ok;
}
async function clearPending(env) {
  const cur = await readPending(env);
  if (!cur || !cur._sha) return;
  await ghFetch(env, PENDING, "PUT", { message: "pending voice used", content: b64e("{}"), sha: cur._sha, branch: "main" });
}

async function saveCookieRef(env, kind, fileId) {
  // v3.69: seekha/cookies_ref.json me sirf Telegram file_id + date (bot token ke bina bekaar)
  const path = "/contents/seekha/cookies_ref.json";
  let sha = undefined, data = {};
  try {
    const g = await ghFetch(env, path);
    if (g.ok) {
      const j = await g.json();
      sha = j.sha;
      data = JSON.parse(atob((j.content || "").replace(/\n/g, "")) || "{}");
    }
  } catch (e) { data = {}; }
  data[kind] = { file_id: fileId, date: new Date().toISOString() };
  const body = { message: `cookies ref (${kind}) update`, content: btoa(JSON.stringify(data, null, 1)), branch: "main" };
  if (sha) body.sha = sha;
  const r = await ghFetch(env, path, "PUT", body);
  return r.ok;
}

let LAST_GH_DISPATCH_ERR = "";
let LAST_GH_QUEUED = false;
const RENDER_QUEUE_PATH = "seekha/render_queue.json";

async function hasActiveRenderRun(env) {
  try {
    for (const st of ["in_progress", "queued"]) {
      const r = await ghFetch(env, `/actions/workflows/make_video.yml/runs?status=${st}&per_page=5`);
      if (r.ok) {
        const j = await r.json();
        if ((j.workflow_runs || []).length > 0) return true;
      }
    }
  } catch (e) {}
  return false;
}

async function enqueueRenderJob(env, workflowFile, cleanInputs) {
  const cur = await readGhJson(env, RENDER_QUEUE_PATH, []);
  const q = Array.isArray(cur.data) ? cur.data : [];
  q.push({ workflowFile, inputs: cleanInputs, added_at: Date.now() });
  await writeGhJson(env, RENDER_QUEUE_PATH, q.slice(-30), cur.sha, "enqueue sequential video render");
  return q.length;
}

async function drainRenderQueue(env) {
  try {
    const cur = await readGhJson(env, RENDER_QUEUE_PATH, []);
    const q = Array.isArray(cur.data) ? cur.data : [];
    if (!q.length) return false;
    if (await hasActiveRenderRun(env)) return false;
    const next = q.shift();
    const ok = await dispatchGH(env, next.workflowFile || "make_video.yml", next.inputs || {}, true);
    if (ok) {
      await writeGhJson(env, RENDER_QUEUE_PATH, q, cur.sha, "dequeue next sequential render");
      const chatId = String(env.ALLOWED_CHAT_ID || env.TG_CHAT_ID || "").trim();
      if (chatId && env.TG_TOKEN) {
        await tgReply(env.TG_TOKEN, chatId, `▶️ Queue se agli video ab shuru ho gayi hai! (${q.length} aur queue mein bachi hain)`, false);
      }
      return true;
    }
  } catch (e) {
    console.log("drainRenderQueue err:", e);
  }
  return false;
}

async function dispatchGH(env, workflowFile, inputs, bypassQueue = false) {
  LAST_GH_DISPATCH_ERR = "";
  LAST_GH_QUEUED = false;
  const cleanInputs = {};
  for (const [k, v] of Object.entries(inputs || {})) {
    cleanInputs[k] = (v === undefined || v === null) ? "" : String(v);
  }
  // v6.2 STRICT 1-AT-A-TIME SEQUENTIAL QUEUE: never run 2 make_video.yml renders simultaneously!
  if (!bypassQueue && workflowFile === "make_video.yml") {
    if (await hasActiveRenderRun(env)) {
      await enqueueRenderJob(env, workflowFile, cleanInputs);
      LAST_GH_QUEUED = true;
      return true;
    }
  }
  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      const res = await ghFetch(env, `/actions/workflows/${workflowFile}/dispatches`, "POST", { ref: "main", inputs: cleanInputs });
      if (res.ok || res.status === 204) return true;
      const body = (await res.text().catch(() => "")).slice(0, 140).replace(/\s+/g, " ");
      LAST_GH_DISPATCH_ERR = `HTTP ${res.status}${body ? ": " + body : ""}`;
      if (res.status < 500 && res.status !== 429) return false;
    } catch (e) {
      LAST_GH_DISPATCH_ERR = String(e).slice(0, 120);
    }
    await sleepMs(800);
  }
  return false;
}

async function cancelActiveRuns(env) {
  let count = 0;
  for (const st of ["in_progress", "queued"]) {
    const r = await ghFetch(env, `/actions/runs?status=${st}&per_page=10`);
    if (!r.ok) continue;
    const data = await r.json();
    for (const run of (data.workflow_runs || [])) {
      const cr = await ghFetch(env, `/actions/runs/${run.id}/cancel`, "POST");
      if (cr.ok || cr.status === 202) count++;
    }
  }
  return count;
}

async function getRunsSummary(env) {
  const r = await ghFetch(env, `/actions/runs?per_page=4`);
  if (!r.ok) return "❌ GitHub status nahi mil paya. GH_TOKEN check karo.";
  const data = await r.json();
  const runs = data.workflow_runs || [];
  if (!runs.length) return "ℹ️ Abhi tak koi cloud job nahi chali hai.";
  const lines = ["📊 Cloud Status & Live Logs:"];
  for (const run of runs) {
    const icon = run.status === "in_progress" ? "⏳" : run.status === "queued" ? "🕒" : (run.conclusion === "success" ? "✅" : run.conclusion === "cancelled" ? "🛑" : "❌");
    lines.push(`${icon} ${run.name} (${run.status}${run.conclusion ? "/" + run.conclusion : ""})\n🔗 ${run.html_url}`);
  }
  try {
    const mins = await monthMinutes(env);
    if (mins !== null) {
      const left = 2000 - mins;
      lines.push(`⏱ Is mahine GitHub ke ~${mins} minute lage (free: 2000) – bache ~${left > 0 ? left : 0} min` +
        (left < 300 ? "\n⚠️ Minute khatam hone wale hain!" : ""));
    }
  } catch (e) {}
  return lines.join("\n\n");
}

async function monthMinutes(env) {
  // v3.78: is mahine ke saare runs ka samay (har job minute me upar round – GitHub jaisa andaaza)
  const now = new Date();
  const start = `${now.getUTCFullYear()}-${String(now.getUTCMonth() + 1).padStart(2, "0")}-01`;
  let total = 0, page = 1;
  while (page <= 5) {
    const r = await ghFetch(env, `/actions/runs?per_page=100&page=${page}&created=>=${start}`);
    if (!r.ok) return null;
    const d = await r.json();
    const runs = d.workflow_runs || [];
    for (const run of runs) {
      const a = Date.parse(run.run_started_at || run.created_at), b = Date.parse(run.updated_at);
      if (a && b && b > a) total += Math.ceil((b - a) / 60000);
    }
    if (runs.length < 100) break;
    page++;
  }
  return total;
}

async function tgReply(token, chatId, text, withKb = false) {
  const payload = { chat_id: chatId, text: String(text).slice(0, 4000) };
  if (withKb) payload.reply_markup = KEYBOARD;
  await fetch(`https://api.telegram.org/bot${token}/sendMessage`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}


// ---------------- v3.89: Competitor Trend Radar + Real-Video Visual Reference + Approval Script ----------------
const DEFAULT_COMPETITORS = [
  "@FactsMine",
  "@FactTechz",
  "@GetsetflyFACT",
  "@AbhiandNiyu",
  "@A2Motivation",
  "@ItsFacts",
  "@RighttoShiksha",
  "@Fact2Fact",
  "@GauravThakur-GSF",
  "@ThinkSchool",
  "@dhruvrathee",
  "@NitishRajput",
];
const COMP_PATH = "/contents/seekha/competitors.json";
const TRENDS_CACHE_PATH = "/contents/seekha/trends_cache.json";
const TREND_DRAFT_PATH = "/contents/seekha/trend_draft.json";

// v6.27 FIX: kai paths "seekha/x.json" (bina "/contents/") the -> GitHub 404 -> schedule / render queue /
// settings kabhi save hi nahi hote the. Ab dono tarah ke path chalte hain.
function ghContentsPath(path) {
  const p = String(path || "");
  if (p.startsWith("/")) return p;
  return "/contents/" + p;
}

async function readGhJson(env, path, fallback) {
  path = ghContentsPath(path);
  try {
    const g = await ghFetch(env, path);
    if (!g.ok) return { data: fallback, sha: undefined };
    const j = await g.json();
    const d = JSON.parse(b64d(j.content) || "null");
    return { data: d ?? fallback, sha: j.sha };
  } catch (e) {
    return { data: fallback, sha: undefined };
  }
}

async function writeGhJson(env, path, data, sha, message = "bot state update") {
  path = ghContentsPath(path);
  const body = { message, content: b64e(JSON.stringify(data, null, 1)), branch: "main" };
  if (sha) body.sha = sha;
  const r = await ghFetch(env, path, "PUT", body);
  return r.ok;
}

function parseIsoDurationSec(iso) {
  const m = String(iso || "").match(/PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?/);
  if (!m) return 0;
  return (parseInt(m[1] || "0", 10) * 3600) + (parseInt(m[2] || "0", 10) * 60) + parseInt(m[3] || "0", 10);
}

function fmtViews(v) {
  const n = Number(v || 0);
  if (n >= 1e7) return `${(n / 1e7).toFixed(1)}Cr`;
  if (n >= 1e5) return `${(n / 1e5).toFixed(1)}L`;
  if (n >= 1e3) return `${(n / 1e3).toFixed(1)}K`;
  return String(n);
}

async function handleCompetitorsCommand(env, chatId, text) {
  const parts = text.trim().split(/\s+/);
  const sub = (parts[1] || "").toLowerCase();
  const rawH = (parts[2] || "").trim();
  const cur = await readGhJson(env, COMP_PATH, DEFAULT_COMPETITORS);
  let list = Array.isArray(cur.data) && cur.data.length ? cur.data.slice() : DEFAULT_COMPETITORS.slice();

  if (sub === "add" && rawH) {
    const h = rawH.startsWith("@") ? rawH : "@" + rawH.replace(/^.*youtube\.com\/@?/i, "").replace(/\/.*$/, "");
    if (!list.some(x => x.toLowerCase() === h.toLowerCase())) {
      list.push(h);
      list = list.slice(0, 12);
      await writeGhJson(env, COMP_PATH, list, cur.sha, `competitors add ${h}`);
    }
    await tgReply(env.TG_TOKEN, chatId, `✅ ${h} list me jud gaya!\n\nAbhi tracked channels (${list.length}):\n` + list.join("\n"), true);
    return;
  }
  if ((sub === "del" || sub === "remove") && rawH) {
    const h = (rawH.startsWith("@") ? rawH : "@" + rawH).toLowerCase();
    const next = list.filter(x => x.toLowerCase() !== h);
    await writeGhJson(env, COMP_PATH, next.length ? next : DEFAULT_COMPETITORS, cur.sha, `competitors del ${rawH}`);
    await tgReply(env.TG_TOKEN, chatId, `🗑 ${rawH} hata diya.\n\nAbhi tracked channels:\n` + (next.length ? next : DEFAULT_COMPETITORS).join("\n"), true);
    return;
  }
  if (sub === "reset") {
    await writeGhJson(env, COMP_PATH, DEFAULT_COMPETITORS, cur.sha, "competitors reset");
    await tgReply(env.TG_TOKEN, chatId, "🔄 Default 6 competitor channels restore ho gaye:\n" + DEFAULT_COMPETITORS.join("\n"), true);
    return;
  }
  await tgReply(env.TG_TOKEN, chatId,
    `👥 Tracked Competitor Channels (${list.length}):\n` + list.join("\n") +
    `\n\nBadalne ke liye:\n• /competitors add @ChannelName\n• /competitors del @ChannelName\n• /competitors reset`, true);
}

const TREND_CATEGORIES = {
  facts: {
    label: "🧠 Facts & Science",
    modeHint: "science | history | mystery | general",
    visualRule: "Use exact real-world objects, places, NASA/wildlife/science HD scenes — NEVER abstract words like shocked face or question mark.",
    shortHandles: null, // uses saved /competitors list (DEFAULT_COMPETITORS)
    longHandles: ["@FactTechz", "@GauravThakur-GSF", "@GetsetflySCIENCE", "@AntarikshTV", "@zemtv", "@VigyanTvIndia", "@dhruvrathee", "@NitishRajput", "@ThinkSchool", "@MohakMangal"],
  },
  legends: {
    label: "👑 Legends' Big Decisions (Tata/Ambani/Modi/Stars)",
    modeHint: "business | history | influencer | general",
    visualRule: "CRITICAL FOR LEGENDS' TURNING-POINT DECISIONS (Ratan Tata, Mukesh/Anil/Nita Ambani, Narendra Modi, Salman Khan, Shah Rukh Khan, MS Dhoni, Virat Kohli, APJ Abdul Kalam, Elon Musk): Frame the ENTIRE script around ONE bold/shocking real-life decision or turning point they made that either brought massive success/comeback OR caused a huge setback/loss. Hook in the first 3 seconds with the exact decision & stakes! In every '||' hint, name the exact famous person, brand, event, or place (e.g., 'ratan tata portrait ; jaguar land rover car', 'anil ambani reliance', 'salman khan stage event', 'narendra modi speech').",
    shortHandles: ["@A2Motivation", "@ThinkSchool", "@NitishRajput", "@AbhiandNiyu", "@RighttoShiksha", "@GauravThakur-GSF", "@DrVivekBindra", "@CasestudybyShubham", "@warikoo", "@PushkarRajThakurOfficial", "@HarshvardhanJain", "@SonuSharmaOfficial", "@Fact2Fact", "@ItsFacts", "@MohakMangal"],
    longHandles: ["@NitishRajput", "@dhruvrathee", "@ThinkSchool", "@GauravThakur-GSF", "@MohakMangal", "@AbhiandNiyu", "@StudyIQEducationLtd", "@DrVivekBindra", "@CasestudybyShubham", "@warikoo"],
  },
  business: {
    label: "💼 Business, Billionaires & History",
    modeHint: "business | history | mystery",
    visualRule: "CRITICAL FOR BUSINESS/BILLIONAIRES (Ratan Tata / Ambani / Adani / Think School / Nitish Rajput style): Name the exact founder, company, brand, deal, or factory (e.g., 'ratan tata portrait', 'tata motors factory line', 'mukesh ambani antilia mumbai', 'jaguar land rover car').",
    shortHandles: ["@ThinkSchool", "@A2Motivation", "@NitishRajput", "@dhruvrathee", "@LabourLawAdvisor", "@warikoo", "@AbhiandNiyu", "@CasestudybyShubham"],
    longHandles: ["@NitishRajput", "@dhruvrathee", "@ThinkSchool", "@GauravThakur-GSF", "@MohakMangal", "@StudyIQEducationLtd", "@AbhiandNiyu"],
  },
  science: {
    label: "🔬 Science & Space",
    modeHint: "science",
    visualRule: "CRITICAL FOR SCIENCE & SPACE: name the exact planet, rocket, mission, telescope, scientist, lab experiment, body part, animal or natural phenomenon in every '||' hint (e.g., 'chandrayaan 3 lander moon', 'james webb telescope', 'human brain neurons 3d', 'black hole simulation'). Abstract science line -> '|| AI: <one concrete scene>'.",
    shortHandles: ["@GetsetflySCIENCE", "@AntarikshTV", "@VigyanTvIndia", "@ScienceJourney", "@TheKnowledgeHindi", "@UniverseAdventure", "@FactTechz"],
    longHandles: ["@GetsetflySCIENCE", "@AntarikshTV", "@VigyanTvIndia", "@ScienceJourney", "@TheKnowledgeHindi", "@dhruvrathee"],
  },
  history: {
    label: "📜 History",
    modeHint: "history",
    visualRule: "CRITICAL FOR HISTORY: name the exact king/leader, battle, fort, empire, year, map region or artefact in every '||' hint (e.g., 'panipat battle painting', 'chittorgarh fort aerial', 'mughal empire map', 'red fort 1947'). Old scenes with no photo -> '|| AI: <one concrete period scene, no real face>'.",
    shortHandles: ["@GauravThakur-GSF", "@StudyIQEducationLtd", "@RighttoShiksha", "@NitishRajput", "@dhruvrathee", "@FactTechz"],
    longHandles: ["@GauravThakur-GSF", "@StudyIQEducationLtd", "@NitishRajput", "@dhruvrathee", "@RighttoShiksha", "@MohakMangal"],
  },
  army: {
    label: "🪖 Indian Army & Defence",
    modeHint: "army | history | news",
    visualRule: "CRITICAL FOR INDIAN ARMY & DEFENCE: Name the exact regiment, soldier, war hero, jet, tank, submarine, or border location (e.g., 'indian army soldiers parade', 'rafale fighter jet india', 'ins vikrant aircraft carrier', 'siachen glacier indian army').",
    shortHandles: ["@DefenceSquad", "@MajorGauravArya", "@NitishRajput", "@AbhiandNiyu", "@StudyIQEducationLtd", "@A2Motivation"],
    longHandles: ["@NitishRajput", "@StudyIQEducationLtd", "@AbhiandNiyu", "@DefenceSquad", "@MohakMangal", "@GauravThakur-GSF"],
  },
  influencer: {
    label: "🔥 Influencer & Creator News",
    modeHint: "influencer | news",
    visualRule: "CRITICAL FOR INFLUENCER NEWS: Name the exact creator, event, stage, podcast studio, or platform screen in every '||' hint (e.g., 'bhuvan bam stage event', 'carryminati gaming setup', 'youtube studio analytics mobile') — NEVER generic 'shocked face' or 'subscribe screen'.",
    shortHandles: ["@NeonMan", "@NeuzBoy", "@TriggeredInsaan", "@FukraInsaan", "@TechBurnerShorts", "@ManojDey"],
    longHandles: ["@NeonMan", "@NeuzBoy", "@MohakMangal", "@NitishRajput", "@dhruvrathee", "@DecodingYT"],
  },
  tech: {
    label: "📱 Tech & AI Updates",
    modeHint: "technology | news",
    visualRule: "CRITICAL FOR TECH/AI/UPDATES: Every '||' visual hint MUST include the EXACT smartphone, app, or AI tool name (e.g., 'iphone 17 pro camera closeup', 'instagram reels screen', 'chatgpt app interface') — NEVER generic 'technology' or 'view counter'.",
    shortHandles: ["@TechBurner", "@TrakinTech", "@TechBar", "@ManojDey", "@CreatorSearch2", "@TechnicalYogi"],
    longHandles: ["@TechBurner", "@TechnicalGuruji", "@GyanTherapy", "@Beebom", "@DecodingYT", "@aiuncovered"],
  },
  movies: {
    label: "🎬 Movies & Reviews",
    modeHint: "influencer",
    visualRule: "CRITICAL FOR MOVIES: Every '||' visual hint MUST include the EXACT movie/web-series title or lead actor/scene name (e.g., 'pushpa 2 trailer action', 'kalki movie scene closeup') and keep narration 100% original review/breakdown style (copyright-safe).",
    shortHandles: ["@PJExplained", "@FilmiIndian", "@YogiBoltaHai", "@ComicVerse", "@BnfTV", "@MenOfCulture"],
    longHandles: ["@PJExplained", "@FilmiIndian", "@YogiBoltaHai", "@ComicVerse", "@BnfTV", "@TriedRefusedProductions"],
  },
  updates: {
    label: "📱 Tech & AI Updates",
    modeHint: "technology | news",
    visualRule: "CRITICAL FOR APP/PLATFORM UPDATES: Every '||' visual hint MUST name the EXACT platform/app screen or AI tool.",
    shortHandles: ["@ManojDey", "@CreatorSearch2", "@TechnicalYogi", "@DecodingYT", "@TechBurnerShorts", "@aiuncovered"],
    longHandles: ["@DecodingYT", "@ManojDey", "@TechnicalYogi", "@TechBurner", "@GyanTherapy", "@aiuncovered"],
  },
  socialnews: {
    label: "🌐 X / IG / FB Viral News",
    modeHint: "news | influencer | business | technology",
    visualRule: "CRITICAL FOR VIRAL SOCIAL NEWS: Use concrete real-world people, locations, official press/event scenes, and [news:] / [route:] cards — NEVER generic vlogs.",
    shortHandles: ["@NeonMan", "@NeuzBoy", "@AbhiandNiyu", "@A2Motivation", "@ThinkSchool", "@TheLallantop", "@TechBurnerShorts", "@NitishRajput"],
    longHandles: ["@NitishRajput", "@dhruvrathee", "@AbhiandNiyu", "@MohakMangal", "@TheLallantop", "@StudyIQEducationLtd", "@ThinkSchool", "@NeonMan"],
    isSocialRss: true,
  },
  mix: {
    label: "🌍 Mix All (Top Viral)",
    modeHint: "science | business | history | influencer | technology | mystery",
    visualRule: "Include the exact concrete person/object/place/app name in every '||' visual hint so sharp HD visuals load.",
    shortHandles: ["@FactsMine", "@FactTechz", "@GetsetflyFACT", "@AbhiandNiyu", "@A2Motivation", "@RighttoShiksha", "@Fact2Fact", "@TechBurner", "@PJExplained", "@NeonMan", "@ThinkSchool", "@ManojDey"],
    longHandles: ["@NitishRajput", "@dhruvrathee", "@ThinkSchool", "@GauravThakur-GSF", "@FactTechz", "@MohakMangal", "@AbhiandNiyu", "@PJExplained", "@GetsetflySCIENCE", "@StudyIQEducationLtd"],
  },
};

const BORING_VLOG_RE = /\b(daily\s*vlog|my\s*vlog|mini\s*vlog|unboxing|bought\s*(a\s*)?new\s*(car|bike|phone|house|iphone)|room\s*tour|house\s*tour|home\s*tour|morning\s*routine|night\s*routine|grwm|get\s*ready\s*with\s*me|shopping\s*haul|24\s*hours?\s*challenge|prank\s*on|q\s*&\s*a|meet\s*my\s*(gf|bf|family|wife|husband)|my\s*new\s*car|car\s*delivery|first\s*day\s*vlog)\b/i;

function isBoringVlogTitle(title) {
  return BORING_VLOG_RE.test(String(title || ""));
}

function parseGoogleNewsRss(xmlText, catKey, fmt, defaultSource = "Trending India") {
  const items = [];
  const itemRe = /<item>([\s\S]*?)<\/item>/gi;
  let m;
  while ((m = itemRe.exec(String(xmlText || ""))) !== null) {
    const blk = m[1];
    const getTag = (tag) => {
      const r = new RegExp(`<${tag}[^>]*>([\\s\\S]*?)<\\/${tag}>`, "i").exec(blk);
      return r
        ? r[1]
            .replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, "$1")
            .replace(/<[^>]+>/g, "")
            .replace(/&amp;/g, "&")
            .replace(/&quot;/g, '"')
            .replace(/&#39;/g, "'")
            .replace(/&apos;/g, "'")
            .replace(/&lt;/g, "<")
            .replace(/&gt;/g, ">")
            .replace(/\s+/g, " ")
            .trim()
        : "";
    };
    const title = getTag("title");
    const link = getTag("link");
    const pubDate = getTag("pubDate");
    const source = getTag("source") || defaultSource;
    if (!title || title.length < 18 || isBoringVlogTitle(title)) continue;
    const pubMs = Date.parse(pubDate || "") || Date.now();
    const ageDays = Math.max(0, Math.round((Date.now() - pubMs) / 86400000));
    // Strict 15-day fresh window for social news
    if (ageDays > 15) continue;
    let h = 0;
    for (let i = 0; i < title.length; i++) h = ((h << 5) - h + title.charCodeAt(i)) | 0;
    const id = "gn_" + Math.abs(h).toString(36);
    items.push({
      id,
      title,
      channel: source,
      handle: "@ViralNews",
      catKey,
      fmt,
      views: 300000,
      dur: fmt === "LONG" ? 360 : 50,
      ageDays,
      outlierMult: 4.0,
      viralRating: 9.0,
      score: 1000 / Math.max(1, ageDays + 1),
      url: link || "https://news.google.com/?hl=en-IN&gl=IN&ceid=IN:en",
    });
  }
  return items;
}

async function scanSocialNewsTrends(env, excludeIds = [], fmt = "SHORT") {
  const isLongFmt = String(fmt || "SHORT").toUpperCase() === "LONG";
  const fmtStr = isLongFmt ? "LONG" : "SHORT";
  const seenSet = new Set((excludeIds || []).map(String));
  const feeds = isLongFmt
    ? [
        { url: "https://news.google.com/rss/search?q=India+viral+OR+controversy+OR+influencer+OR+business+when:14d&hl=en-IN&gl=IN&ceid=IN:en", src: "Google News India" },
        { url: "https://news.google.com/rss/search?q=YouTuber+OR+Instagram+OR+Twitter+trending+India+when:14d&hl=en-IN&gl=IN&ceid=IN:en", src: "Google News Social" },
        { url: "https://feeds.feedburner.com/ndtvnews-trending-news", src: "NDTV Trending" },
        { url: "https://timesofindia.indiatimes.com/rssfeedmostread.cms", src: "Times of India Trending" },
        { url: "https://www.hindustantimes.com/feeds/rss/trending/rssfeed.xml", src: "Hindustan Times Trending" },
      ]
    : [
        { url: "https://news.google.com/rss/search?q=viral+Instagram+OR+Twitter+OR+X+India+when:7d&hl=en-IN&gl=IN&ceid=IN:en", src: "Google News Social" },
        { url: "https://news.google.com/rss/search?q=Indian+YouTuber+OR+influencer+viral+news+when:10d&hl=en-IN&gl=IN&ceid=IN:en", src: "Google News Creator" },
        { url: "https://feeds.feedburner.com/ndtvnews-trending-news", src: "NDTV Trending" },
        { url: "https://timesofindia.indiatimes.com/rssfeedmostread.cms", src: "Times of India Trending" },
        { url: "https://www.hindustantimes.com/feeds/rss/trending/rssfeed.xml", src: "Hindustan Times Trending" },
      ];
  const reqHeaders = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
    "Accept": "application/rss+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
  };
  const fetched = await Promise.all(
    feeds.map(async (f) => {
      try {
        const r = await fetchWithTimeout(f.url, { headers: reqHeaders }, 7500);
        if (!r.ok) return [];
        const xml = await r.text();
        return parseGoogleNewsRss(xml, "socialnews", fmtStr, f.src);
      } catch (e) {
        return [];
      }
    })
  );
  const all = fetched.flat();
  const uniq = [];
  const seenTitle = new Set();
  for (const it of all) {
    const key = it.title.toLowerCase().replace(/[^a-z0-9]+/g, "").slice(0, 36);
    if (key && !seenTitle.has(key)) {
      seenTitle.add(key);
      uniq.push(it);
    }
  }
  uniq.sort((a, b) => a.ageDays - b.ageDays);
  const fresh = uniq.filter((x) => !seenSet.has(x.id));
  if (fresh.length >= 3) {
    return { items: fresh.slice(0, 5), recycled: false };
  }
  if (uniq.length >= 3) {
    return { items: uniq.slice(0, 5), recycled: true };
  }
  // Automatic YouTube Viral/Creator News backup if RSS feeds are blocked or empty
  const ytBackup = await scanCompetitorTrends(env, "socialnews", excludeIds, fmtStr);
  if (ytBackup && Array.isArray(ytBackup.items) && ytBackup.items.length) {
    return ytBackup;
  }
  return { items: uniq.slice(0, 5), recycled: false };
}

// v6.13: Live 10K+ to 10M+ Hindi Fact Channel Outlier Discovery (chhote aur bade dono channels ke breakout videos)
const OUTLIER_QUERIES = {
  facts: [
    "amazing facts in hindi shorts", "shocking facts hindi", "rochak tathya hindi",
    "unknown facts india hindi", "science facts hindi shorts", "mystery facts hindi",
    "space facts hindi shorts", "wildlife facts hindi", "history facts hindi shorts",
  ],
  business: [
    "business case study hindi", "indian company success story hindi",
    "startup facts hindi", "history documentary hindi", "scam explained hindi",
  ],
  tech: [
    "ai facts hindi", "future technology hindi shorts", "tech facts hindi",
  ],
  legends: [
    "ratan tata decision story hindi", "nita ambani decision story hindi", "mukesh ambani strategy hindi shorts",
    "anil ambani ek galti hindi", "salman khan big decision story hindi", "shah rukh khan comeback story hindi",
    "dhirubhai ambani story hindi", "ms dhoni masterstroke decision hindi", "virat kohli struggle story hindi",
    "narendra modi strategy story hindi", "apj abdul kalam story hindi shorts", "elon musk biggest risk hindi",
    "amitabh bachchan bankruptcy comeback hindi", "gautam adani story hindi", "vijay mallya downfall story hindi",
    "steve jobs apple comeback hindi", "insult to success story hindi", "billionaire biggest mistake hindi",
  ],
  army: [
    "indian army story hindi", "param vir chakra story hindi", "kargil war story hindi",
    "indian air force facts hindi", "indian navy facts hindi", "surgical strike story hindi",
  ],
  science: [
    "science facts hindi shorts", "space facts hindi shorts", "isro mission hindi", "nasa facts hindi",
    "human body facts hindi", "universe facts hindi",
  ],
  history: [
    "history facts hindi shorts", "indian history story hindi", "mughal history hindi",
    "ancient india facts hindi", "world war history hindi", "king story history hindi",
  ],
  mystery: ["mystery facts hindi shorts", "unsolved mystery hindi", "rahasya hindi story", "haunted place india hindi"],
  crime: ["crime story hindi", "real crime case hindi", "police case story hindi", "scam story hindi"],
  sports: ["cricket facts hindi shorts", "sports story hindi", "olympic story hindi", "cricket record hindi"],
  movies: [
    "movie review hindi", "film explained hindi shorts", "bollywood movie review hindi", "web series review hindi",
  ],
  influencer: [
    "youtuber news hindi", "influencer controversy hindi", "creator news hindi shorts",
  ],
  mix: [
    "viral facts hindi", "unbelievable facts hindi", "india facts hindi shorts",
    "mystery explained hindi", "science documentary hindi",
  ],
};

async function discoverFreshOutliers(env, catKey, excludeIds, isLongFmt) {
  const ytKey = env.YOUTUBE_KEY;
  if (!ytKey) return [];
  try {
    const qPool = OUTLIER_QUERIES[catKey] || OUTLIER_QUERIES.facts;
    // Rotate 2 fresh queries each call so /trends NEVER gets stuck on fixed channels
    const seed = Math.floor(Date.now() / 60000) + (excludeIds ? excludeIds.length : 0);
    const q1 = qPool[seed % qPool.length];
    const q2 = qPool[(seed + 3) % qPool.length];
    const queries = q1 === q2 ? [q1] : [q1, q2];
    const afterIso = new Date(Date.now() - 21 * 86400000).toISOString();
    const durParam = isLongFmt ? "medium" : "short";
    const seenSet = new Set((excludeIds || []).map(String));

    // 1) Live search across ALL YouTube channels (small 10K+ & big)
    const sTasks = queries.map(async (q) => {
      try {
        const u = `https://www.googleapis.com/youtube/v3/search?part=snippet&type=video&order=viewCount` +
          `&regionCode=IN&relevanceLanguage=hi&videoDuration=${durParam}&publishedAfter=${encodeURIComponent(afterIso)}` +
          `&maxResults=25&q=${encodeURIComponent(q)}&key=${encodeURIComponent(ytKey)}`;
        const r = await fetchWithTimeout(u, {}, 6500);
        if (!r.ok) return [];
        const j = await r.json();
        return (j.items || []).map(x => ({
          id: x.id && x.id.videoId,
          channelId: x.snippet && x.snippet.channelId,
          channel: (x.snippet && x.snippet.channelTitle) || "",
        })).filter(x => x.id && x.channelId && !seenSet.has(x.id));
      } catch (e) { console.log("discoverFreshOutliers search err:", e); return []; }
    });
    const foundRaw = (await Promise.all(sTasks)).flat();
    const vMap = new Map();
    for (const x of foundRaw) if (!vMap.has(x.id)) vMap.set(x.id, x);
    const vIds = Array.from(vMap.keys()).slice(0, 50);
    if (!vIds.length) return [];

    // 2) Batch video stats + duration (1 quota unit)
    const vr = await fetchWithTimeout(
      `https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics,contentDetails&id=${vIds.join(",")}&key=${encodeURIComponent(ytKey)}`,
      {}, 7000
    );
    if (!vr.ok) return [];
    const vItems = (await vr.json()).items || [];

    // 3) Batch channel stats (subscriberCount + uploads playlist -> real channel baseline, 1 quota unit!)
    const chIds = Array.from(new Set(vItems.map(v => v.snippet && v.snippet.channelId).filter(Boolean))).slice(0, 50);
    const chMap = new Map();
    if (chIds.length) {
      const cr = await fetchWithTimeout(
        `https://www.googleapis.com/youtube/v3/channels?part=statistics,snippet&id=${chIds.join(",")}&key=${encodeURIComponent(ytKey)}`,
        {}, 7000
      );
      if (cr.ok) {
        for (const c of ((await cr.json()).items || [])) {
          const subs = Number((c.statistics && c.statistics.subscriberCount) || 0);
          const totalV = Number((c.statistics && c.statistics.viewCount) || 0);
          const vidCnt = Math.max(1, Number((c.statistics && c.statistics.videoCount) || 1));
          const avgPerVid = Math.max(1500, Math.round(totalV / vidCnt));
          // Normal expected views = lower of avgPerVid and sub-based baseline (captures both 10K & 10L channels!)
          const baseline = Math.max(1500, Math.min(avgPerVid, Math.max(2500, Math.round(subs * 0.45))));
          chMap.set(c.id, { subs, avgPerVid, baseline, name: (c.snippet && c.snippet.title) || "" });
        }
      }
    }

    const now = Date.now();
    const out = [];
    for (const v of vItems) {
      const cid = v.snippet && v.snippet.channelId;
      const ch = chMap.get(cid);
      if (!ch || ch.subs < 10000) continue;           // User rule: 10,000+ subscribers wale sabhi fact channels
      const dur = parseIsoDurationSec(v.contentDetails && v.contentDetails.duration);
      if (isLongFmt ? (dur < 180 || dur > 2400) : (dur < 12 || dur > 120)) continue;
      const vTitle = (v.snippet && v.snippet.title) || "Untitled";
      if (isBoringVlogTitle(vTitle)) continue;
      const views = Number((v.statistics && v.statistics.viewCount) || 0);
      const mult = views / Math.max(1500, ch.baseline);
      if (mult < 2.0) continue;                       // Sirf asli breakout outliers (>= 2.0x normal views!)
      const pubMs = Date.parse((v.snippet && v.snippet.publishedAt) || "");
      const ageH = Math.max(6, (now - (pubMs || now)) / 3600000);
      const ageDays = Math.round(ageH / 24);
      const multWeight = Math.pow(Math.min(18.0, mult), 1.65);
      const scaleBoost = Math.log10(Math.max(1000, views));
      const recencyBoost = ageDays <= 7 ? 1.35 : (ageDays <= 14 ? 1.1 : 0.75);
      out.push({
        id: v.id,
        title: vTitle,
        channel: ch.name || (v.snippet && v.snippet.channelTitle) || "",
        handle: "",
        subs: ch.subs,
        baseline: ch.baseline,
        catKey,
        fmt: isLongFmt ? "LONG" : "SHORT",
        views,
        dur,
        ageDays,
        outlierMult: Number(mult.toFixed(1)),
        viralRating: Math.min(9.9, Math.max(6.0, Number((5.4 + Math.log2(mult + 0.5) * 1.85).toFixed(1)))),
        score: multWeight * scaleBoost * recencyBoost * 1.15, // slight fresh-discovery preference over old fixed pool
        url: `https://www.youtube.com/watch?v=${v.id}`,
      });
    }
    return out;
  } catch (e) {
    console.log("discoverFreshOutliers err:", e);
    return [];
  }
}

// v8.3: har category ke pakke shabd (English + Hindi + Hinglish). Title me ek bhi na ho -> us category ka nahi.
const TREND_CAT_RE = {
  legends: /(ratan\s*tata|tata|nita\s*ambani|mukesh\s*ambani|anil\s*ambani|dhirubhai|ambani|adani|birla|murthy|premji|modi|kalam|dhoni|kohli|sachin|tendulkar|salman|shah\s*rukh|srk|amitabh|akshay|aamir|elon|musk|jobs|bezos|gates|zuckerberg|mallya|subrata\s*roy|billionaire|arabpati|legend|founder|ceo|decision|faisla|फैसला|फ़ैसला|galti|गलती|insult|beizzat|बेइज्जत|बेइज़्ज़त|comeback|downfall|barbaad|बर्बाद|struggle|sangharsh|संघर्ष|success\s*story|safalta|सफलता|masterstroke|strategy|रणनीति|rags\s*to|garib|गरीब|journey|life\s*story|biography|जीवनी|नीता|रतन|टाटा|अंबानी|अडानी|मोदी|धोनी|कोहली|कलाम|सलमान|शाहरुख|अमिताभ)/i,
  army: /(army|sena|सेना|फौज|fauj|soldier|sainik|सैनिक|jawan|जवान|regiment|para\s*sf|commando|कमांडो|navy|नौसेना|air\s*force|वायुसेना|iaf|rafale|tejas|brahmos|missile|मिसाइल|tank|टैंक|submarine|पनडुब्बी|ins\s|vikrant|kargil|कारगिल|galwan|गलवान|siachen|सियाचिन|surgical\s*strike|\bborder\b|सीमा पर|\blac\b|\bloc\b|\bwar\b|युद्ध|jung|जंग|param\s*vir|परमवीर|drdo|defence|defense|रक्षा|bsf|crpf|nsg|agniveer|अग्निवीर|operation\s|ऑपरेशन|colonel|कर्नल|brigadier)/i,
  science: /(science|vigyan|विज्ञान|scientist|वैज्ञानिक|space|antariksh|अंतरिक्ष|isro|इसरो|nasa|नासा|chandrayaan|चंद्रयान|gaganyaan|mangalyaan|rocket|रॉकेट|satellite|उपग्रह|planet|ग्रह|\bmoon\b|चांद|चाँद|\bmars\b|मंगल ग्रह|\bsun\b|surya|सूर्य|\bstars?\b|तारे|galaxy|universe|ब्रह्मांड|brahmand|black\s*hole|ब्लैक\s*होल|telescope|atom|परमाणु|quantum|physics|chemistry|biology|\bdna\b|कोशिका|\bbrain\b|दिमाग|human\s*body|शरीर|virus|bacteria|evolution|dinosaur|डायनासोर|ocean|समुद्र|earthquake|भूकंप|volcano|ज्वालामुखी|climate|experiment|प्रयोग|asteroid|comet|gravity|गुरुत्वाकर्षण|ऊर्जा|nuclear|light\s*year|प्रकाश)/i,
  history: /(history|itihas|इतिहास|ancient|प्राचीन|empire|samrajya|साम्राज्य|king|raja|राजा|rani|रानी|maharaja|महाराजा|emperor|samrat|सम्राट|mughal|मुगल|मुग़ल|akbar|अकबर|aurangzeb|औरंगजेब|babur|shivaji|शिवाजी|maratha|मराठा|rajput|राजपूत|prithviraj|pratap|प्रताप|ashoka|अशोक|maurya|gupta|chola|british|अंग्रेज|angrez|1857|1947|azadi|आज़ादी|आजादी|freedom|partition|बंटवारा|battle|लड़ाई|yudh|fort|kila|किला|palace|mahal|महल|temple|मंदिर|civilization|सभ्यता|harappa|हड़प्पा|egypt|pyramid|roman|world\s*war|hitler|हिटलर|nazi|gandhi|गांधी|nehru|bhagat\s*singh|भगत|subhas|bose|purana|पुराना|sadi|सदी|century|year\s*\d{3,4}|\b1[0-9]{3}\b)/i,
  business: /(business|vyapar|व्यापार|company|कंपनी|brand|ब्रांड|startup|स्टार्टअप|founder|ceo|billion|million|crore|करोड़|लाख|profit|मुनाफा|loss|घाटा|revenue|market|बाज़ार|बाजार|share|stock|ipo|investor|निवेश|invest|scam|घोटाला|bankrupt|दिवालिया|deal|acquisition|factory|फैक्ट्री|industry|उद्योग|economy|अर्थव्यवस्था|money|paisa|पैसा|rupee|रुपया|dollar|tata|reliance|adani|infosys|zomato|swiggy|paytm|flipkart|amazon|apple|google|tesla|case\s*study|marketing|sales|price|कीमत)/i,
  tech: /(\btech\b|technology|टेक्नोलॉजी|\bai\b|artificial|chatgpt|gemini|openai|robot|रोबोट|\bphone\b|फोन|mobile|मोबाइल|iphone|android|samsung|laptop|computer|कंप्यूटर|\bapps?\b|ऐप|internet|इंटरनेट|\b5g\b|\b6g\b|\bchip\b|चिप|processor|nvidia|software|hacker|हैकर|cyber|gadget|गैजेट|camera|battery|\bev\b|electric\s*car|tesla|drone|ड्रोन|metaverse|smartphone)/i,
  movies: /(movie|\bfilms?\b|फिल्म|फ़िल्म|cinema|सिनेमा|movie\s*review|film\s*review|रिव्यू|trailer|ट्रेलर|teaser|box\s*office|बॉक्स\s*ऑफिस|\bactor\b|अभिनेता|actress|bollywood|बॉलीवुड|hollywood|tollywood|web\s*series|वेब\s*सीरीज|netflix|\bott\b|climax|director|डायरेक्टर|villain|pushpa|kgf|marvel|\bdc\b|\bseason\s*\d|episode)/i,
  mystery: /(mystery|रहस्य|rahasya|secret|राज़|unsolved|haunted|bhoot|भूत|bhutiya|भूतिया|ajeeb|अजीब|strange|bermuda|alien|एलियन|ufo|gayab|गायब|disappear|paranormal|curse|shrap|श्राप)/i,
  crime: /(crime|अपराध|murder|हत्या|qatl|killer|police|पुलिस|case|केस|cbi|investigation|जांच|jail|जेल|court|अदालत|scam|घोटाला|chor|चोर|robbery|डकैती|kidnap|अपहरण|serial|gangster|गैंगस्टर|don|mafia|माफिया|fraud|ठगी)/i,
  sports: /(cricket|क्रिकेट|ipl|world\s*cup|वर्ल्ड\s*कप|olympic|ओलंपिक|football|फुटबॉल|fifa|kabaddi|कबड्डी|hockey|हॉकी|tennis|chess|शतरंज|wwe|boxing|athlete|खिलाड़ी|khiladi|match|मैच|century|शतक|wicket|विकेट|virat|kohli|dhoni|rohit|sachin|bumrah|neeraj|medal|मेडल)/i,
  influencer: /(youtuber|यूट्यूबर|influencer|इन्फ्लुएंसर|creator|vlogger|instagram|इंस्टाग्राम|reels|podcast|पॉडकास्ट|controversy|विवाद|roast|elvish|carry|bhuvan|dhruv\s*rathee|technical\s*guruji|triggered|samay\s*raina|ranveer|beerbiceps|uk07|sourav\s*joshi|bigg\s*boss|बिग\s*बॉस|subscriber|सब्सक्राइबर)/i,
};

const TREND_CAT_NEG = {                          // ye shabd ho to us category ka nahi (jaise Tata Nexon review = legends nahi)
  legends: /(review|रिव्यू|unboxing|launch|price|specs|mileage|माइलेज|features|फीचर्स|trailer|ipl\s*20\d\d\s*auction)/i,
  history: /(movie|film|फिल्म|trailer|review)/i,
  science: /(movie|film|फिल्म|trailer|review|business|बिजनेस|company|startup|profit|stock|share\s*market|crorepati|billionaire|arabpati|ambani|adani|tata|modi|politics|election|bollywood|salman|srk|cricket|ipl|motivation|paise\s*kaise|earning|paisa\s*kamao)/i,
};

function trendCatMatch(catKey, title) {
  const re = TREND_CAT_RE[catKey];
  if (!re) return true;                          // facts / mix / socialnews = khuli category
  const t = String(title || "");
  if (TREND_CAT_NEG[catKey] && TREND_CAT_NEG[catKey].test(t)) return false;
  return re.test(t);
}

// v8.3: YouTube par us category ka kuch na mile (ya YouTube quota khatam) -> category ke pakke evergreen topic
const CATEGORY_SEED_TOPICS = {
  legends: ["Ratan Tata ne Ford ki beizzati ka badla Jaguar Land Rover khareed kar kaise liya", "Dhirubhai Ambani petrol pump ke naukar se Reliance tak",
    "APJ Abdul Kalam pilot nahi ban paaye – phir Missile Man kaise bane", "MS Dhoni ticket collector se World Cup captain", "Narayana Murthy ne patni se 10000 rupaye udhaar le kar Infosys kaise banayi",
    "Amitabh Bachchan diwaliya hone ke baad KBC se comeback", "Shah Rukh Khan Delhi se 'King Khan' tak ka sabse bada faisla", "Steve Jobs ko apni hi company Apple se nikala gaya – phir wapsi",
    "Kunal Shah aur CRED ka ajeeb faisla", "Elon Musk ne aakhri paisa Tesla aur SpaceX me lagaya", "Sachin Tendulkar ka 1999 World Cup ke beech pita ki maut ke baad century",
    "Anand Mahindra aur Ford ki 1999 wali beizzati", "Falguni Nayar ne 50 saal ki umar me naukri chhod kar Nykaa banaya", "Kailash Katiyar ka Quick Heal 400 rupaye se", "Ritesh Agarwal ka OYO aur 19 saal ka faisla"],
  army: ["Captain Vikram Batra – 'Yeh Dil Maange More' ki poori kahani", "Kargil war me Tiger Hill par kabza kaise hua", "1971 me Indian Navy ka Operation Trident – Karachi par hamla",
    "Major Shaitan Singh aur Rezang La ki ladai", "Galwan valley 2020 me kya hua tha", "Surgical strike 2016 ki raat ki kahani", "Operation Meghdoot – Siachen par kabza",
    "Param Vir Chakra Abdul Hamid ne 7 Patton tank kaise tode", "INS Vikrant – Bharat ka apna aircraft carrier", "BrahMos missile itni khatarnak kyon hai", "Balakot air strike 2019",
    "Longewala ki ladai – 120 jawan vs 2000 dushman", "Rafale aur Tejas me kya fark hai", "Operation Blue Star nahi – Operation Cactus Maldives 1988", "Siachen – duniya ka sabse ooncha yudh maidan"],
  science: ["Chandrayaan-3 chaand ke dakshini dhruv par kaise utra", "Black hole ke andar kya hota hai", "Insaan ka dimaag raat ko sapne kyon dikhata hai",
    "Mangalyaan sabse sasta Mars mission kaise bana", "James Webb telescope ne kya dekha", "Agar suraj 8 minute ke liye gayab ho jaaye", "DNA – 2 meter ka dhaaga har cell me",
    "Bijli girne par kya hota hai", "Dinosaur kaise khatam hue", "Space me insaan ka sharir kaise badalta hai", "Gaganyaan – Bharat ka pehla insaani space mission",
    "Neutron star ka ek chammach kitna bhaari", "Samudra ki sabse gehri jagah Mariana Trench", "Quantum computer kya hai", "Aditya L1 – suraj tak Bharat ka mission"],
  history: ["Panipat ki pehli ladai 1526 – Babur ne Ibrahim Lodi ko kaise haraya", "Chittorgarh ka jauhar aur Rani Padmini", "Shivaji Maharaj aur Afzal Khan ki mulakat",
    "1857 ki kranti kaise shuru hui", "Ashoka ne Kalinga yudh ke baad hathiyar kyon chhode", "Plassey 1757 – 3000 angrezon ne Bengal kaise jeeta", "Jallianwala Bagh 1919",
    "Taj Mahal banane wale kaarigaron ki kahani", "Nalanda vishwavidyalaya ko kisne jalaya", "Haldighati ki ladai – Maharana Pratap", "Bharat ka bantwara 1947 – sabse bada palaayan",
    "Harappa sabhyata achanak kaise khatam hui", "Subhas Chandra Bose aur Azad Hind Fauj", "Vijayanagara samrajya – Hampi ka sach", "Mughal khazana Kohinoor kahan gaya"],
  business: ["Nirma ne HUL ko kaise haraya", "Kingfisher Airlines kaise doobi", "Parle-G sabse zyada bikne wala biscuit kaise bana", "Amul ki kahani – Verghese Kurien",
    "Zomato ka IPO aur ghata", "Byju's kaise gira", "Maggi ban hone ke baad kaise lauti", "Patanjali ne bade brand ko kaise takkar di", "Tata Nano fail kyon hui",
    "Reliance Jio ne free data se market kaise jeeta", "Satyam scam – Bharat ka Enron", "Royal Enfield doobne se kaise bachi", "Ola vs Uber ki ladai", "Paytm notebandi me kaise bada", "Haldiram ki kahani"],
};

function apSeedTopic(catKey, usedIds) {
  const pool = CATEGORY_SEED_TOPICS[catKey] || [];
  const used = new Set((usedIds || []).map(String));
  const fresh = pool.filter(t => !used.has("seed:" + t));
  const list = fresh.length ? fresh : pool;
  return list.length ? list[Math.floor(Math.random() * list.length)] : "";
}

async function scanCompetitorTrends(env, catKey = "facts", excludeIds = [], fmt = "SHORT", maxHandles = 12) {
  if (catKey === "technology") catKey = "tech";    // v8.3: sprint ka naam -> trend category
  const ytKey = (env.YOUTUBE_KEY || "").trim();
  if (!ytKey) return { items: [], recycled: false };
  const isLongFmt = String(fmt || "SHORT").toUpperCase() === "LONG";
  const cat = TREND_CATEGORIES[catKey] || TREND_CATEGORIES.facts;
  let handles = isLongFmt ? cat.longHandles : cat.shortHandles;
  if (!handles || !handles.length) {
    const cur = await readGhJson(env, COMP_PATH, DEFAULT_COMPETITORS);
    const saved = Array.isArray(cur.data) && cur.data.length ? cur.data : DEFAULT_COMPETITORS;
    // Merge user's saved competitors with DEFAULT_COMPETITORS so 15-day scan always has a strong 12-channel pool
    const merged = Array.from(new Set([...saved, ...DEFAULT_COMPETITORS]));
    handles = merged.slice(0, maxHandles);
  } else {
    handles = handles.slice(0, maxHandles);
  }
  const seenSet = new Set((excludeIds || []).map(String));

  // 1) Resolve uploads playlist for each handle (1 quota unit each)
  const chanTasks = handles.map(async (h) => {
    try {
      const clean = h.replace(/^@/, "");
      const r = await fetchWithTimeout(`https://www.googleapis.com/youtube/v3/channels?part=contentDetails,snippet&forHandle=${encodeURIComponent(clean)}&key=${encodeURIComponent(ytKey)}`, {}, 6000);
      if (!r.ok) return null;
      const j = await r.json();
      const it = (j.items || [])[0];
      const up = it && it.contentDetails && it.contentDetails.relatedPlaylists && it.contentDetails.relatedPlaylists.uploads;
      if (!up) return null;
      return { handle: h, name: (it.snippet && it.snippet.title) || h, uploads: up };
    } catch (e) { return null; }
  });
  const chans = (await Promise.all(chanTasks)).filter(Boolean);
  if (!chans.length) return { items: [], recycled: false };

  // 2) Fetch last 35 uploads per channel (SAME 1 quota unit per channel!)
  // Used to calculate accurate channel median + catch every breakout in the last 15 days
  const vidTasks = chans.map(async (c) => {
    try {
      const r = await fetchWithTimeout(`https://www.googleapis.com/youtube/v3/playlistItems?part=contentDetails&playlistId=${encodeURIComponent(c.uploads)}&maxResults=35&key=${encodeURIComponent(ytKey)}`, {}, 6500);
      if (!r.ok) return [];
      const j = await r.json();
      return (j.items || []).map(x => ({ id: x.contentDetails && x.contentDetails.videoId, channel: c.name, handle: c.handle })).filter(x => x.id);
    } catch (e) { return []; }
  });
  const rawList = (await Promise.all(vidTasks)).flat();
  const idMap = new Map();
  for (const x of rawList) if (!idMap.has(x.id)) idMap.set(x.id, x);
  const allIds = Array.from(idMap.keys());
  if (!allIds.length) return { items: [], recycled: false };

  // 3) Batch video stats + duration in parallel chunks of 50 (1 quota unit per 50 videos)
  const chunks = [];
  for (let off = 0; off < Math.min(allIds.length, 300); off += 50) {
    chunks.push(allIds.slice(off, off + 50));
  }
  const vBatches = await Promise.all(
    chunks.map(async (chunk) => {
      try {
        const vr = await fetchWithTimeout(`https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics,contentDetails&id=${chunk.join(",")}&key=${encodeURIComponent(ytKey)}`, {}, 7500);
        if (!vr.ok) return [];
        const vj = await vr.json();
        return vj.items || [];
      } catch (e) { return []; }
    })
  );
  const vItems = vBatches.flat();

  const now = Date.now();
  const strictAll = [];
  const relaxedAll = [];
  for (const v of vItems) {
    const dur = parseIsoDurationSec(v.contentDetails && v.contentDetails.duration);
    const pubMs = Date.parse((v.snippet && v.snippet.publishedAt) || "");
    const ageH = Math.max(6, (now - (pubMs || now)) / 3600000);
    const ageDays = Math.round(ageH / 24);
    // Keep up to 180d ONLY for accurate channel baseline median; final selection is strictly 15d (max 30d backup)
    if (ageDays > 180) continue;
    const vTitle = (v.snippet && v.snippet.title) || "Untitled";
    if (isBoringVlogTitle(vTitle)) continue;
    const views = Number((v.statistics && v.statistics.viewCount) || 0);
    if (views < 2000) continue;
    const meta = idMap.get(v.id) || {};
    const entry = {
      id: v.id,
      title: vTitle,
      channel: meta.channel || (v.snippet && v.snippet.channelTitle) || "",
      handle: meta.handle || "",
      catKey,
      fmt: isLongFmt ? "LONG" : "SHORT",
      views,
      dur,
      ageDays,
      velScore: views / Math.pow(ageH, 0.85),
      url: `https://www.youtube.com/watch?v=${v.id}`,
    };
    if (isLongFmt) {
      if (dur >= 240 && dur <= 2400) strictAll.push(entry);
      else if (dur >= 150 && dur <= 3600) relaxedAll.push(entry);
    } else {
      if (dur >= 12 && dur <= 95) strictAll.push(entry);
      else if (dur >= 12 && dur <= 180) relaxedAll.push(entry);
    }
  }
  const all = strictAll.length >= 6 ? strictAll : [...strictAll, ...relaxedAll];

  // 4) Accurate Channel Median & Breakout-First Scoring (v4.19)
  // Prevents brand-new 0.5x videos from beating genuine 3x-10x+ breakout hits!
  const byCh = new Map();
  for (const x of all) {
    const k = x.handle || x.channel;
    if (!byCh.has(k)) byCh.set(k, []);
    byCh.get(k).push(x.views);
  }
  const chMed = new Map();
  for (const [k, arr] of byCh.entries()) {
    arr.sort((a, b) => a - b);
    chMed.set(k, Math.max(2000, arr[Math.floor(arr.length / 2)] || 2000));
  }
  for (const x of all) {
    const med = chMed.get(x.handle || x.channel) || 10000;
    const mult = Math.max(0.2, x.views / med);
    x.outlierMult = Number(mult.toFixed(1));
    x.viralRating = Math.min(9.9, Math.max(5.0, Number((5.2 + Math.log2(mult + 0.5) * 1.85).toFixed(1))));
    const multWeight = Math.pow(Math.min(12.0, mult), 1.65);
    const scaleBoost = Math.log10(Math.max(1000, x.views));
    const recencyBoost = x.ageDays <= 7 ? 1.25 : (x.ageDays <= 15 ? 1.0 : 0.65);
    x.score = multWeight * scaleBoost * recencyBoost;
  }

  // 4b) v6.13: Merge live 10K+ to 10M+ fresh breakout outliers across YouTube (small & big fact channels!)
  try {
    const liveOut = await discoverFreshOutliers(env, catKey, excludeIds, isLongFmt);
    const haveIds = new Set(all.map(x => x.id));
    for (const lv of liveOut) {
      if (!haveIds.has(lv.id)) {
        all.push(lv);
        haveIds.add(lv.id);
      }
    }
  } catch (e) {
    console.log("liveOutliers merge skip:", e);
  }

  // 4c) v8.3: SIRF ISI CATEGORY ke topic (Legends dabaya to Legends hi – science/history ka mix nahi)
  {
    const keep = all.filter(x => trendCatMatch(catKey, x.title));
    if (TREND_CAT_RE[catKey]) {
      console.log(`v8.3 category filter ${catKey}: ${keep.length}/${all.length}`);
      all.length = 0;
      for (const x of keep) all.push(x);
      const _unseenNow = all.filter(x => !seenSet.has(x.id)).length;
      if (_unseenNow < 5 && CATEGORY_SEED_TOPICS[catKey]) {    // v8.5: unseen < 5 -> pakke unseen topics se 5 poore karo
        const ex = new Set((excludeIds || []).map(String));
        for (const t of CATEGORY_SEED_TOPICS[catKey]) {
          if (all.filter(x => !seenSet.has(x.id)).length >= 5) break;
          if (ex.has("seed:" + t)) continue;
          all.push({ id: "seed:" + t, title: t, channel: "📌 Pakka topic (evergreen)", handle: "seed", catKey,
                     fmt: isLongFmt ? "LONG" : "SHORT", views: 0, dur: 0, ageDays: 1, velScore: 0, url: "", seed: true,
                     outlierMult: 1.3, viralRating: 6.0, score: 0.01 });
        }
      }
    }
  }

  // 5) STRICT 15-DAY FRESH + BREAKOUT MULTIPLIER TIERS (v4.19)
  // Tier 1: Last 15 days AND >= 2.0x breakout (Gold!)
  // Tier 2: Last 15 days AND >= 1.3x strong performer (only if Tier 1 < 5)
  // Tier 3: Last 30 days AND >= 2.0x breakout backup (only if last 15d still < 5)
  // Tier 4: Last 30 days sorted by breakout multiplier (last resort, never old >30d unless empty)
  const fresh15 = all.filter(x => x.ageDays <= 15);
  const fresh30 = all.filter(x => x.ageDays <= 30);
  const fresh90 = all.filter(x => x.ageDays <= 90);

  const pickTiered = (filterSeen) => {
    const ok = (x) => !filterSeen || !seenSet.has(x.id);
    const byScore = (a, b) => b.score - a.score;
    const t1 = fresh15.filter(x => x.outlierMult >= 2.0 && ok(x)).sort(byScore);
    const t2 = fresh15.filter(x => x.outlierMult >= 1.3 && x.outlierMult < 2.0 && ok(x)).sort(byScore);
    const t3 = fresh30.filter(x => x.ageDays > 15 && x.outlierMult >= 2.0 && ok(x)).sort(byScore);
    const t4 = fresh30.filter(x => x.outlierMult < 1.3 && ok(x)).sort((a, b) => (b.outlierMult - a.outlierMult) || (b.score - a.score));
    const t5 = fresh90.filter(x => x.ageDays > 30 && ok(x)).sort(byScore);
    const t6 = all.filter(x => x.ageDays > 90 && ok(x)).sort(byScore);
    return [...t1, ...t2, ...t3, ...t4, ...t5, ...t6];
  };

  // v8.5: Strict No-Repeat! Only recycle when genuinely < 3 unseen items remain across the entire 90d+ pool
  let pool = pickTiered(true);
  const recycled = pool.length < 3 && all.length > 0;
  if (recycled) {
    pool = pickTiered(false);
  }

  // Pick Top 5 diverse: prefer 1 per channel from strong breakouts first, then allow 2nd from same channel if it's >= 2.0x
  const picked = [];
  const chCount = new Map();
  for (const v of pool) {
    if (picked.length >= 5) break;
    const k = v.handle || v.channel;
    if ((chCount.get(k) || 0) === 0) {
      picked.push(v);
      chCount.set(k, 1);
    }
  }
  for (const v of pool) {
    if (picked.length >= 5) break;
    if (!picked.some(p => p.id === v.id)) {
      picked.push(v);
    }
  }
  // Keep final Top 5 cleanly ordered by highest breakout score
  picked.sort((a, b) => b.score - a.score);
  return { items: picked, recycled };
}

async function showTrendCategoryMenu(env, chatId, editMsgId = null, fmt = "SHORT") {
  const isLong = String(fmt || "SHORT").toUpperCase() === "LONG";
  const modeTag = isLong ? "L" : "S";
  const txt = isLong
    ? "🎬 /trends [LONG 5–6 min, 16:9] — Kis Category Ke Latest Viral Documentary Topics Scan Karun?\n\nNitish Rajput / Dhruv Rathee style strict 5–6 min (750–900 words) Hindi script + realistic newspaper/maps banenge:"
    : "⚡ /trends [SHORT 9:16, 45–55s] — Kis Category Ke Latest Viral Shorts Scan Karun?\n\n0–3s viral hook + full-screen visuals + exact '||' hints banenge (🔄 Refresh par hamesha 5 NAYE topics!):";
  const kb = {
    inline_keyboard: [
      [
        { text: isLong ? "⚡ Switch to SHORT (9:16)" : "✅ SHORT (9:16)", callback_data: "tr:fmt:SHORT" },
        { text: isLong ? "✅ LONG (5-6m 16:9)" : "🎬 Switch to LONG (5-6m)", callback_data: "tr:fmt:LONG" },
      ],
      [{ text: "👑 Legends (bade faisle)", callback_data: `tr:cat:legends:${modeTag}` }, { text: "🪖 Army & Defence", callback_data: `tr:cat:army:${modeTag}` }],
      [{ text: "🔬 Science & Space", callback_data: `tr:cat:science:${modeTag}` }, { text: "📜 History", callback_data: `tr:cat:history:${modeTag}` }],
      [{ text: "💼 Business", callback_data: `tr:cat:business:${modeTag}` }, { text: "🧠 Mixed Facts", callback_data: `tr:cat:facts:${modeTag}` }],
      [{ text: "🔥 Influencer News", callback_data: `tr:cat:influencer:${modeTag}` }, { text: "📱 Tech & AI Updates", callback_data: `tr:cat:tech:${modeTag}` }],
      [{ text: "🎬 Movies & Reviews", callback_data: `tr:cat:movies:${modeTag}` }, { text: "🌐 X/IG/FB Viral News", callback_data: `tr:cat:socialnews:${modeTag}` }],
      [{ text: "🌍 Mix All (Top Viral)", callback_data: `tr:cat:mix:${modeTag}` }],
    ],
  };
  if (editMsgId) {
    await tgApi(env, "editMessageText", { chat_id: chatId, message_id: editMsgId, text: txt, reply_markup: kb });
  } else {
    await tgApi(env, "sendMessage", { chat_id: chatId, text: txt, reply_markup: kb });
  }
}

async function runTrendsForCategory(env, chatId, catKey = "facts", isRefresh = false, editMsgId = null, fmt = "SHORT") {
  const isLongFmt = String(fmt || "SHORT").toUpperCase() === "LONG";
  const fmtLabel = isLongFmt ? "LONG 5–6m" : "SHORT 9:16";
  const cat = TREND_CATEGORIES[catKey] || TREND_CATEGORIES.facts;
  const waitTxt = `🔥 [${fmtLabel}] ${cat.label} ke ${isRefresh ? "NAYE viral topics" : "latest viral videos"} scan kar raha hoon (~5 sec)...`;
  let waitMsgId = editMsgId;
  if (waitMsgId) {
    await tgApi(env, "editMessageText", { chat_id: chatId, message_id: waitMsgId, text: waitTxt });
  } else {
    const waitRes = await tgApi(env, "sendMessage", { chat_id: chatId, text: waitTxt });
    waitMsgId = waitRes.ok ? ((await waitRes.json()).result || {}).message_id : null;
  }

  const cacheKey = `${catKey}_${isLongFmt ? "LONG" : "SHORT"}`;
  const prev = await readGhJson(env, TRENDS_CACHE_PATH, { items: [], seenByCat: {} });
  const seenByCat = (prev.data && prev.data.seenByCat && typeof prev.data.seenByCat === "object") ? { ...prev.data.seenByCat } : {};
  const prevSeen = Array.isArray(seenByCat[cacheKey]) ? seenByCat[cacheKey] : [];
  const prevIds = (prev.data && Array.isArray(prev.data.items) && prev.data.catKey === catKey && prev.data.fmt === (isLongFmt ? "LONG" : "SHORT"))
    ? prev.data.items.map(x => x.id).filter(Boolean) : [];
  const excludeIds = isRefresh ? Array.from(new Set([...prevSeen, ...prevIds])) : prevSeen;

  const scan = (catKey === "socialnews")
    ? await scanSocialNewsTrends(env, excludeIds, isLongFmt ? "LONG" : "SHORT")
    : await scanCompetitorTrends(env, catKey, excludeIds, isLongFmt ? "LONG" : "SHORT");
  const trends = scan.items || [];
  if (!trends.length) {
    const errTxt = (catKey === "socialnews")
      ? `❌ [${fmtLabel}] ${cat.label} ke news feeds abhi slow hain. 1 minute baad dobara try karein ya doosri category chunein.`
      : `❌ [${fmtLabel}] ${cat.label} me abhi koi fresh trending video nahi mili (YOUTUBE_KEY quota ya doosri category try karein).`;
    if (waitMsgId) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: waitMsgId, text: errTxt });
    else await tgReply(env.TG_TOKEN, chatId, errTxt, true);
    return;
  }

  const newIds = trends.map(v => v.id);
  seenByCat[cacheKey] = scan.recycled
    ? newIds
    : Array.from(new Set([...excludeIds, ...newIds])).slice(-50);

  const taggedTrends = trends.map(v => ({ ...v, fmt: isLongFmt ? "LONG" : "SHORT" }));
  await writeGhJson(env, TRENDS_CACHE_PATH, { items: taggedTrends, catKey, fmt: isLongFmt ? "LONG" : "SHORT", seenByCat, ts: Date.now() }, prev.sha, `trends ${cacheKey}`);

  const lines = [
    `🔥 [${fmtLabel}] ${cat.label} — Top 5 ${isRefresh ? "NAYE " : ""}15-Day Breakout Topics${scan.recycled ? " (Pool reset ✓)" : ""}:\n`,
  ];
  trends.forEach((v, i) => {
    const subTag = v.subs ? ` (${fmtViews(v.subs)} subs)` : "";
    const avgTag = v.baseline ? ` vs avg ${fmtViews(v.baseline)}` : "";
    const badge = v.outlierMult ? ` • 🔥 ${v.outlierMult}x${avgTag} (${v.viralRating}/10)` : "";
    lines.push(`${i + 1}️⃣ ${v.title.slice(0, 72)}\n   📺 ${v.channel}${subTag} • 👁 ${fmtViews(v.views)} (${v.ageDays}d)${badge}\n   🔗 ${v.url}`);
  });
  lines.push(isLongFmt
    ? "\n👇 Number tap karo (STRICT 5–6 min Nitish/Dhruv style Hindi documentary script + realistic newspaper/maps hints banenge):"
    : "\n👇 Number tap karo (100% original Hindi Short script + viral hook + exact visuals hints banenge):");

  const kb = {
    inline_keyboard: [
      trends.slice(0, 3).map((_, i) => ({ text: `${i + 1}️⃣ Script Banao`, callback_data: `tr:pick:${i}` })),
      trends.slice(3, 5).map((_, i) => ({ text: `${i + 4}️⃣ Script Banao`, callback_data: `tr:pick:${i + 3}` })).concat([{ text: "🔄 Naye 5 (Refresh)", callback_data: `tr:ref:${catKey}` }]),
      [{ text: "📂 Category Badlo", callback_data: "tr:menu" }],
    ],
  };
  if (waitMsgId) {
    await tgApi(env, "editMessageText", { chat_id: chatId, message_id: waitMsgId, text: lines.join("\n"), disable_web_page_preview: true, reply_markup: kb });
  } else {
    await tgApi(env, "sendMessage", { chat_id: chatId, text: lines.join("\n"), disable_web_page_preview: true, reply_markup: kb });
  }
}

async function handleTrendsCommand(env, chatId) {
  if (!env.YOUTUBE_KEY || (!env.GEMINI_KEY && !env.GROQ_KEY)) {
    await tgReply(env.TG_TOKEN, chatId,
      "🔑 /trends chalane ke liye Cloudflare Worker (vg-bots) me YOUTUBE_KEY aur GEMINI_KEY/GROQ_KEY honi chahiye.", true);
    return;
  }
  await showTrendCategoryMenu(env, chatId);
}

function getGeminiKeys(env) {
  const out = [];
  for (const raw of [env.GEMINI_KEY, env.GEMINI_KEY_2, env.GEMINI_KEY_3, env.GEMINI_KEY_4]) {
    for (const k of String(raw || "").split(",").map(s => s.trim()).filter(Boolean)) {
      if (!out.includes(k)) out.push(k);
    }
  }
  return out;
}

function getGroqKeys(env) {
  const out = [];
  for (const raw of [env.GROQ_KEY, env.GROQ_KEY_2, env.GROQ_KEY_3]) {
    for (const k of String(raw || "").split(",").map(s => s.trim()).filter(Boolean)) {
      if (!out.includes(k)) out.push(k);
    }
  }
  return out;
}

function sleepMs(ms) {
  return new Promise(r => setTimeout(r, ms));
}

async function fetchWithTimeout(url, opts = {}, ms = 12000) {
  const ctrl = new AbortController();
  const id = setTimeout(() => ctrl.abort("timeout"), ms);
  try {
    return await fetch(url, { ...opts, signal: ctrl.signal });
  } finally {
    clearTimeout(id);
  }
}

async function discoverGeminiModels(gKey) {
  const defaults = [
    "gemini-3.8-flash",
    "gemini-3.8-flash-lite",
    "gemini-3.7-flash",
    "gemini-3.7-flash-lite",
    "gemini-3.6-flash",
    "gemini-flash-latest",
  ];
  if (!gKey) return defaults;
  try {
    const r = await fetchWithTimeout(`https://generativelanguage.googleapis.com/v1beta/models?key=${encodeURIComponent(gKey)}`, {}, 3500);
    if (!r.ok) return defaults;
    const j = await r.json();
    const avail = (j.models || [])
      .filter(m => Array.isArray(m.supportedGenerationMethods) && m.supportedGenerationMethods.includes("generateContent"))
      .map(m => String(m.name || "").replace(/^models\//, ""))
      .filter(n => /gemini/i.test(n) && /flash/i.test(n) && !/(tts|audio|image|embedding|live|robotics|computer|customtools)/i.test(n));
    avail.sort((a, b) => {
      const va = parseFloat((a.match(/gemini-(\d+(?:\.\d+)?)/i) || [0, "0"])[1]);
      const vb = parseFloat((b.match(/gemini-(\d+(?:\.\d+)?)/i) || [0, "0"])[1]);
      if (vb !== va) return vb - va;
      return (/lite/i.test(a) ? 1 : 0) - (/lite/i.test(b) ? 1 : 0);
    });
    // v3.94: Interleave standard Flash + low-congestion Flash-Lite so 503 on heavy Flash jumps to Lite!
    const std = avail.filter(m => !/lite/i.test(m));
    const lite = avail.filter(m => /lite/i.test(m));
    const interleaved = [];
    const maxLen = Math.max(std.length, lite.length);
    for (let i = 0; i < maxLen; i++) {
      if (std[i]) interleaved.push(std[i]);
      if (lite[i]) interleaved.push(lite[i]);
    }
    const out = [];
    for (const m of interleaved.concat(defaults)) if (m && !out.includes(m)) out.push(m);
    return out.slice(0, 6);
  } catch (e) {
    return defaults;
  }
}

async function fetchYouTubeTranscriptText(videoId) {
  try {
    const page = await fetchWithTimeout(`https://www.youtube.com/watch?v=${encodeURIComponent(videoId)}`, {
      headers: { "Accept-Language": "hi-IN,hi;q=0.9,en;q=0.8", "User-Agent": "Mozilla/5.0" },
    }, 4500);
    if (!page.ok) return "";
    const html = await page.text();
    const m = html.match(/"captionTracks":(\[[\s\S]*?\])/);
    if (!m) return "";
    const tracks = JSON.parse(m[1]);
    if (!Array.isArray(tracks) || !tracks.length) return "";
    const pick = tracks.find(t => /^hi/i.test(t.languageCode || "")) || tracks.find(t => /^en/i.test(t.languageCode || "")) || tracks[0];
    if (!pick || !pick.baseUrl) return "";
    const tr = await fetchWithTimeout(pick.baseUrl, {}, 3500);
    if (!tr.ok) return "";
    const xml = await tr.text();
    return xml.replace(/<[^>]+>/g, " ").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">")
      .replace(/&#39;/g, "'").replace(/&quot;/g, '"').replace(/\s+/g, " ").trim().slice(0, 2200);
  } catch (e) {
    return "";
  }
}

async function discoverGroqModels(gk) {
  const defaults = [
    "qwen/qwen3.8-27b",
    "qwen/qwen3.6-27b",
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
  ];
  if (!gk) return defaults;
  try {
    const r = await fetchWithTimeout("https://api.groq.com/openai/v1/models", {
      headers: { "Authorization": `Bearer ${gk}` },
    }, 3000);
    if (!r.ok) return defaults;
    const j = await r.json();
    const ids = (j.data || [])
      .map(m => String(m && m.id || "").trim())
      .filter(id => id && !/(whisper|tts|audio|guard|safeguard|embed|orpheus|playai|vision|distil-whisper)/i.test(id));
    if (!ids.length) return defaults;
    const preferred = [
      "qwen/qwen3.8-27b",
      "qwen/qwen3.6-27b",
      "openai/gpt-oss-120b",
      "openai/gpt-oss-20b",
      "moonshotai/kimi-k2-instruct",
    ];
    const ranked = [];
    for (const p of preferred) {
      if (ids.includes(p)) ranked.push(p);
    }
    for (const id of ids) {
      if (!ranked.includes(id) && /(qwen3|gpt-oss|llama-4|kimi|deepseek|mistral)/i.test(id)) {
        ranked.push(id);
      }
    }
    return (ranked.length ? ranked : ids).slice(0, 5);
  } catch (e) {
    return defaults;
  }
}

async function callGroqTrendScript(env, prompt, hasTranscript, errs, deadlineTs = 0) {
  const groqKeys = getGroqKeys(env);
  if (!groqKeys.length) {
    errs.push("groq: GROQ_KEY missing");
    return null;
  }
  const groqModels = await discoverGroqModels(groqKeys[0]);
  for (const gk of groqKeys.slice(0, 2)) {
    for (const gm of groqModels) {
      if (deadlineTs && Date.now() > deadlineTs) break;
      const baseBody = {
        model: gm,
        temperature: 0.7,
        max_completion_tokens: 2600,
        messages: [
          { role: "system", content: "You are India's #1 viral Hindi YouTube Shorts Director for The Viral Gyaan. Follow the exact requested output format with VISUAL_REFS: and SCRIPT: sections." },
          { role: "user", content: prompt },
        ],
      };
      if (/^qwen\/qwen3/i.test(gm)) baseBody.reasoning_effort = "none";
      else if (/gpt-oss/i.test(gm)) baseBody.reasoning_effort = "low";

      const tryCall = async (payload) => fetchWithTimeout("https://api.groq.com/openai/v1/chat/completions", {
        method: "POST",
        headers: {
          "Authorization": `Bearer ${gk}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      }, 11000);

      try {
        let r = await tryCall(baseBody);
        // If a model rejects reasoning_effort with 400, retry cleanly without it
        if (r.status === 400 && baseBody.reasoning_effort) {
          const cleanBody = { ...baseBody };
          delete cleanBody.reasoning_effort;
          r = await tryCall(cleanBody);
        }
        if (r.ok) {
          const j = await r.json();
          const out = (j.choices && j.choices[0] && j.choices[0].message && j.choices[0].message.content || "").trim();
          if (out && out.includes("MODE:")) {
            return { text: out, mode: hasTranscript ? "groq_transcript" : "groq_topic", model: `groq/${gm}` };
          }
          if (out) {
            return { text: out, mode: hasTranscript ? "groq_transcript" : "groq_topic", model: `groq/${gm}` };
          }
          errs.push(`groq/${gm}: empty`);
        } else {
          errs.push(`groq/${gm}: ${r.status}`);
          if (r.status === 404) continue;
        }
      } catch (e) {
        errs.push(`groq/${gm}: ${String(e).slice(0, 32)}`);
      }
    }
  }
  return null;
}

async function callGeminiTrendScript(env, video, rewrite = false) {
  const t0 = Date.now();
  const keys = getGeminiKeys(env);
  const groqKeys = getGroqKeys(env);
  if (!keys.length && !groqKeys.length) return { text: "", error: "GEMINI_KEY aur GROQ_KEY dono missing hain" };

  const isLongVideo = String((video && video.fmt) || "SHORT").toUpperCase() === "LONG";
  const curYear = new Date().getFullYear();
  const catRule = (TREND_CATEGORIES[(video && video.catKey) || "facts"] || TREND_CATEGORIES.facts).visualRule;
  let basePrompt = isLongVideo ? `You are the Hindi documentary scriptwriter of "The Viral Gyaan" and you write STRICTLY in NITISH RAJPUT style (calm investigator voice, exact dates/places/numbers, cause -> effect chain, verified facts only, no hype words like "और सुनो" / "होश उड़ जाएंगे").
TASK:
1) Study this viral topic and write a 100% ORIGINAL, 100% FACTUAL 5-to-6 minute Hindi YouTube Documentary script (~750-880 Hindi words, NEVER copy/translate, NEVER invent fake features or fake stats${rewrite ? " — use a COMPLETELY DIFFERENT opening hook and angle than before" : ""}).
2) Follow a smooth, continuous Viral Documentary Retention Flow (ZERO chapter headings!):
   - Cold Open Hook (0-25s) with high stakes & curiosity gap
   - Smooth transitions using spoken open loops (like "Par asli khel toh ab shuru hota hai...") — STRICT: NEVER write "अध्याय 1", "अध्याय 2", "भाग 1", "Chapter 1", or "## ..." headings anywhere in the script!
   - Real numbers, dates, proof & climax reveal
   - Short engaging comment-question CTA at the end
3) UNIVERSAL VISUAL HINT & DIGIT RULES (CRITICAL — FOLLOW FOR EVERY LINE):
   - STRICT LANGUAGE & FACT LOCK: Write ONLY in Hindi (Devanagari) + common English words — NEVER output Chinese/Bengali/Arabic/foreign script characters! NEVER invent fake people, fake spy names, or fake operations; use ONLY verified real facts from the reference video.\n   - CURRENT YEAR IS ${curYear}. NEVER refer to ${curYear - 2} as "this year" or outdated timelines. ALWAYS write ALL numbers & years in ENGLISH digits (e.g., 1999, ${curYear}, 10 Billion — NEVER Hindi digits like १९९९! NEVER use markdown ** bold asterisks!).
   - MULTI-SUBJECT ACCURATE HINTS (v6.39 — ZERO-FILLER 1-TO-1 SUBJECT LOCK): NEVER put random tourist/filler landmarks (like "india gate" or "parliament") unless that exact place is spoken in the line! Match EVERY concrete person/object/action spoken in the Hindi line in exact order separated by " ; " (e.g., if line says "15 din ka videshi paisa", write "reserve bank of india mumbai ; us dollar currency notes", NOT parliament!).  Every single "||" hint MUST list EVERY concrete subject/person/place/object in that line separated by " ; " (1 to 3 clean subjects max, 2-4 lowercase English words each — e.g., "narendra modi ; indian parliament ; constitution of india", "asim munir ; pakistan army headquarters"; NEVER bare "protest crowd", "flag waving", "military statue", "tv screen", "phone in hand", "new year 2025", "rock concert", "question mark", "subscribe animation").
   - SMART REAL vs AI RULE (v8.0 – see v9.2 rule below, which wins): Use "|| AI: <8-14 vivid photorealistic documentary words>" ONLY where NO real camera existed (secret closed-door meetings, pre-1850 ancient history, inside space/black hole/microscopic science, or rare unfilmed wildlife action). ALSO use "|| AI:" (v8.0) for SPECIFIC ACTION / METAPHOR / HYPOTHETICAL moments that no stock or news footage can show (e.g. an arrow hitting a target, a van with all four tyres punctured, money vanishing from a wallet, a man frozen at a crossroads deciding) — describe the scene concretely with NO real person's face. NEVER use "|| AI:" for real people (living or photographed historical), famous buildings/forts/cities, real products/weapons/documents, or news events!
   - SMART AUTO 30FPS AI EXPLAINER (v4.18): Whenever a line explains HOW something works, a mechanism, process, anatomy, science/tech/finance/law/geopolitics breakdown, or comparison, add [explain: <clear visual mechanism/diagram to animate in 30fps>] BEFORE "||" (2-4 per Long script — NEVER on real living celebrities!).
   - MAP & CTA LIMITS: Use [map: Place, Country] AT MOST 2 times in the entire Long script (never repeat the same country!), [route: PlaceA -> PlaceB | Stat] for paths/flights/money flows, [news: Short Headline | Source] max 2-3 times. Last CTA line MUST end with "|| <cinematic hero closing visual of main topic>" (NEVER "tv screen" or "phone in hand"!).
   - v9.2 REAL / AI DECISION (OVERRIDES older hint rules above): decide EVERY line as ONE of two:
     (A) "|| REAL: <subject> / <shorter alternative> ; <subject2>" when a REAL photo/video of a named, identifiable thing exists (named person, company -> "<brand> logo", famous place, real product/model, real filmed event). Keep subjects SHORT (2-4 words), most specific first, e.g. "|| REAL: sam manekshaw / sam manekshaw portrait ; indian army 1971". Company -> LOGO, building only if the line says building/office/factory. Person -> "<name> speech / <name>".
     (B) "|| AI: <20-35 English words, ONE concrete scene of the WHOLE line>" when it is an event/clash/scene no real photo shows: WHO (side + country + uniform), DOING WHAT, WHERE (terrain/city), WHEN (year/night/dawn), mood. Never a famous real person's face. No words: photo, camera, lens, text, logo. Long line with two scenes -> "|| AI: <scene 1> ; <scene 2>" (max 2).
     Armies: always name the side + year ("pakistan army tanks 1971", "chinese army 1962") — never show Indian Army for the enemy.
     Map ONLY via [map: Place, Country] (or [map: Country | Leader Name] for map + leader photo). [news: 6-10 word headline | Source] ONLY on real news/announcement/verdict lines (Short max 1, Long max 2).
${catRule}

OUTPUT FORMAT (strictly follow):
VISUAL_REFS:
- <visual reference 1>
- <visual reference 2>
- <visual reference 3>

SCRIPT:
LONG
MODE: <science | army | news | business | history | mystery | sports | influencer | technology | general>
TITLE: <45-60 char high-CTR Hindi SEO title> | <2-3 bold Hindi thumbnail words ONLY — NEVER add a 3rd pipe '|'>
<STRICT FORMAT — EVERY SINGLE SPOKEN LINE MUST END WITH " || <subject1 ; subject2 (exact concrete spoken subjects separated by ; — never filler/camera/lens)>"! NEVER start with "क्या आपने कभी सोचा है" or "चलिए शुरू करते हैं". Follow this exact pattern for all 42-55 lines (750-880 words total) with 3-5 [map:]/[news:]/[impact]/[ink] tags:>
2009 में NASA के ऑर्बिटर ने चाँद की सतह के नीचे एक रहस्यमयी गड्ढा पकड़ा! [impact] || nasa lunar orbiter ; moon surface crater closeup
यह गड्ढा Mare Tranquillitatis इलाके में मिला था। [map: Mare Tranquillitatis, Moon] || moon surface dark crater aerial
रिपोर्ट के मुताबिक इसके अंदर का तापमान हमेशा स्थिर रहता है। [news: NASA Confirms Subsurface Lunar Cave | NASA LRO] || lunar cave rocky interior shadows
... (continue 42-55 lines, EVERY line ending with " || <3-4 lowercase English visual words (concrete nouns of that line — never camera/lens/footage)>") ...
इस पूरे मामले पर आपकी क्या राय है? कमेंट में ज़रूर बताएं और ऐसे ही रिसर्च वीडियो के लिए सब्सक्राइब करें। || <hero closing visual of main topic>`
  : `You are the Hindi Shorts scriptwriter of "The Viral Gyaan" and you write STRICTLY in NITISH RAJPUT style.
NITISH RAJPUT STYLE (v8.3 — every Short, every category):
   - Calm, confident, serious narrator — like an investigator explaining a case, never a hyper "viral" voice.
   - Start with ONE hard fact: exact date / place / number / name (e.g. "1999, डेट्रॉइट।" or "4 दिसंबर 1971 की रात।") — never a cheap "क्या आप जानते हैं" / "दोस्तों" / "रुको".
   - Story moves by CAUSE -> EFFECT: "ये हुआ… इसकी वजह थी… इसका नतीजा ये निकला…" — each line one link of the chain.
   - Short plain spoken Hindi (common English words OK), 6-12 words per line, ONE fact or ONE image per line.
   - Verified numbers and dates only; if unsure say "करीब" / "रिपोर्ट्स के मुताबिक" — NEVER invent.
   - NO hype words: "और सुनो", "रुको ट्विस्ट है", "होश उड़ जाएंगे", "हैरान रह जाएंगे", "पागल कर देगा", "अद्भुत", no emojis.
   - End with the payoff (what it means / the lesson / the real reason) and a calm one-line question or follow line.
TASK:
1) Study this reference viral YouTube Short. Take ONLY the factual topic and WHAT REAL FOOTAGE, IMAGES, OBJECTS, PEOPLE and PLACES best explain it.
2) Write a 100% ORIGINAL, 100% FACTUAL Hindi YouTube Short script (40-55 sec, 14-18 lines) in the NITISH RAJPUT style above:
   - Line 1 (0-3s): hard-fact hook (date/place/number/name + stakes) — ZERO slow intro, ZERO numbering, ZERO ** markdown
   - Lines 2-8: context and cause -> effect with 2-3 concrete verified numbers/dates
   - Lines 9-14: the turning point / real reason / reveal, still calm and factual
   - Final Line: short calm CTA
   (NEVER copy/translate, and NEVER invent fake app features or fake stats${rewrite ? " — use a COMPLETELY DIFFERENT opening hook and angle than before" : ""}).
3) UNIVERSAL VISUAL HINT & DIGIT RULES (CRITICAL — FOLLOW FOR EVERY LINE):
   - STRICT LANGUAGE & FACT LOCK: Write ONLY in Hindi (Devanagari) + common English words — NEVER output Chinese/Bengali/foreign characters! NEVER invent fake names or fake facts.\n   - CURRENT YEAR IS ${curYear}. NEVER use outdated years like ${curYear - 2} as current! ALWAYS write ALL numbers & years in ENGLISH digits (e.g., 1999, ${curYear}, 15 Lakh, 230°C — NEVER Hindi digits like १९९९! NEVER use markdown ** bold!).
   - MULTI-SUBJECT ACCURATE HINTS (v6.39 — ZERO-FILLER 1-TO-1 SUBJECT LOCK): NEVER put random tourist/filler landmarks (like "india gate" or "parliament") unless that exact place is spoken in the line! Match EVERY concrete person/object/action spoken in the Hindi line in exact order separated by " ; " (e.g., if line says "15 din ka videshi paisa", write "reserve bank of india mumbai ; us dollar currency notes", NOT parliament!).  Every single "||" hint MUST list EVERY concrete subject/person/place/object in that line separated by " ; " (1 to 3 clean subjects max, 2-4 lowercase English words each — e.g., "narendra modi ; indian parliament ; constitution of india", "iphone 17 pro closeup"; NEVER bare "flag waving", "tv screen", "phone in hand", "statue", "rock concert", "new year balloons", "shocked face", "question mark", "subscribe animation").
   - SMART REAL vs AI RULE (v8.0 – see v9.2 rule below, which wins): Use "|| AI: <8-14 vivid photorealistic documentary words>" ONLY where NO real camera existed (secret closed-door meetings, pre-1850 ancient history, inside space/black hole/microscopic science, or rare unfilmed wildlife action). ALSO use "|| AI:" (v8.0) for SPECIFIC ACTION / METAPHOR / HYPOTHETICAL moments that no stock or news footage can show (e.g. an arrow hitting a target, a van with all four tyres punctured, money vanishing from a wallet, a man frozen at a crossroads deciding) — describe the scene concretely with NO real person's face. NEVER use "|| AI:" for real people (living or photographed historical), famous buildings/forts/cities, real products/weapons/documents, or news events!
   - SMART AUTO 30FPS AI EXPLAINER (v4.18): On 1-2 lines that explain HOW something works, a mechanism, comparison, or step-by-step concept, add [explain: <short mechanism/diagram to animate in 30fps>] BEFORE "||" (NEVER on real living celebrities!).
   - MAP & CTA LIMITS: Max 1 [map:] tag per Short (never repeat!), max 1-2 [news:]/[impact]/[ink] tags. Last Subscribe CTA line MUST end with "|| <hero closing visual of main topic>" (NEVER "tv screen" or "phone in hand"!).
   - v9.2 REAL / AI DECISION (OVERRIDES older hint rules above): decide EVERY line as ONE of two:
     (A) "|| REAL: <subject> / <shorter alternative> ; <subject2>" when a REAL photo/video of a named, identifiable thing exists (named person, company -> "<brand> logo", famous place, real product/model, real filmed event). Keep subjects SHORT (2-4 words), most specific first, e.g. "|| REAL: sam manekshaw / sam manekshaw portrait ; indian army 1971". Company -> LOGO, building only if the line says building/office/factory. Person -> "<name> speech / <name>".
     (B) "|| AI: <20-35 English words, ONE concrete scene of the WHOLE line>" when it is an event/clash/scene no real photo shows: WHO (side + country + uniform), DOING WHAT, WHERE (terrain/city), WHEN (year/night/dawn), mood. Never a famous real person's face. No words: photo, camera, lens, text, logo. Long line with two scenes -> "|| AI: <scene 1> ; <scene 2>" (max 2).
     Armies: always name the side + year ("pakistan army tanks 1971", "chinese army 1962") — never show Indian Army for the enemy.
     Map ONLY via [map: Place, Country] (or [map: Country | Leader Name] for map + leader photo). [news: 6-10 word headline | Source] ONLY on real news/announcement/verdict lines (Short max 1, Long max 2).
${catRule}

OUTPUT FORMAT (strictly follow):
VISUAL_REFS:
- <visual reference 1>
- <visual reference 2>
- <visual reference 3>

SCRIPT:
MODE: <science | army | news | business | history | mystery | sports | influencer | technology | general>
TITLE: <45-60 char high-CTR Hindi SEO title> | <2-3 bold Hindi thumbnail words ONLY — NEVER add a 3rd pipe '|'>
<STRICT FORMAT — EVERY SINGLE SPOKEN LINE MUST END WITH " || <subject1 ; subject2 (exact concrete spoken subjects separated by ; — never filler/camera/lens)>"! Follow this exact pattern for all 14-17 lines with 2-3 [map:]/[news:]/[impact]/[ink] tags:>
क्या आप यकीन करेंगे कि समुद्र के 11 किलोमीटर नीचे भी ज़िंदगी मौजूद है? [impact] || mariana trench deep ocean ; research submarine underwater
वैज्ञानिकों ने यहाँ एक अनोखा जीव खोजा है। [news: New Deep Sea Species Found | NOAA] || glowing deep sea creature underwater
... (continue 14-17 short lines, EVERY line ending with " || <3-4 lowercase English visual words (concrete nouns of that line — never camera/lens/footage)>") ...
ऐसे ही चौंकाने वाले फैक्ट्स के लिए अभी सब्सक्राइब करें और अगली वीडियो देखना मत भूलना। || <hero closing visual of main topic>`;

  if (video && video.extraRule) basePrompt += "\n\n" + String(video.extraRule).slice(0, 3200);   // v8.2: visual-first + 85+ wali scripts ka tareeka
  const errs = [];
  let models = [];
  let vidFailedModel = "";

  // Step 1: Fast 9s-bounded native YouTube URL video watch (1 top model only -> safe inside CF 30s!)
  if (keys.length) {
    const gKey = keys[0];
    models = await discoverGeminiModels(gKey);
    const vidModel = models.find(m => !/lite/i.test(m)) || models[0];
    if (vidModel && video.url) {                   // v8.3: pakka (evergreen) topic ki koi video nahi
      try {
        const endpoint = `https://generativelanguage.googleapis.com/v1beta/models/${vidModel}:generateContent?key=${encodeURIComponent(gKey)}`;
        const r = await fetchWithTimeout(endpoint, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            contents: [{ role: "user", parts: [{ fileData: { fileUri: video.url, mimeType: "video/*" } }, { text: basePrompt }] }],
          }),
        }, 9000);
        if (r.ok) {
          const j = await r.json();
          const out = j.candidates && j.candidates[0] && j.candidates[0].content && j.candidates[0].content.parts
            ? j.candidates[0].content.parts.map(p => p.text || "").join("\n").trim() : "";
          if (out && out.includes("MODE:")) return { text: out, mode: "video", model: vidModel };
        } else {
          errs.push(`${vidModel}(vid): ${r.status}`);
          if (r.status === 503 || r.status === 429) vidFailedModel = vidModel;
        }
      } catch (e) {
        errs.push(`${vidModel}(vid): ${String(e).slice(0, 32)}`);
      }
    }
  }

  // Step 2: Fast YouTube Transcript/Captions + Topic fallback (v3.94: Flash-Lite priority + key rotation + time budget!)
  const transcript = video.seed ? "" : await fetchYouTubeTranscriptText(video.id);
  const ctxBlock = transcript
    ? `Reference viral Short title: "${video.title}" (Channel: ${video.channel}).\nSpoken transcript (DO NOT copy wording — extract only facts & visuals):\n${transcript}`
    : `Reference viral Short title: "${video.title}" (Channel: ${video.channel}).`;
  const fbPrompt = basePrompt + "\n\nREFERENCE INFO:\n" + ctxBlock;

  if (keys.length) {
    // Prioritize Flash-Lite & non-failed models first so 503 on top Flash doesn't block fallback
    const liteModels = models.filter(m => /lite/i.test(m));
    const otherStd = models.filter(m => !/lite/i.test(m) && m !== vidFailedModel);
    const textModels = [...liteModels.slice(0, 2), ...otherStd.slice(0, 2), ...(vidFailedModel ? [vidFailedModel] : [])]
      .filter((m, idx, arr) => m && arr.indexOf(m) === idx)
      .slice(0, 4);

    // Reserve at least ~8s for Groq backup if GROQ_KEY is available
    const geminiDeadlineMs = groqKeys.length ? 16000 : 24000;
    let tried503 = false;

    for (const model of textModels) {
      for (const k of keys.slice(0, 2)) {
        if (Date.now() - t0 > geminiDeadlineMs) break;
        try {
          if (tried503) {
            await sleepMs(450);
            tried503 = false;
          }
          const endpoint = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${encodeURIComponent(k)}`;
          const r2 = await fetchWithTimeout(endpoint, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ contents: [{ role: "user", parts: [{ text: fbPrompt }] }] }),
          }, 6500);
          if (r2.ok) {
            const j2 = await r2.json();
            const out2 = j2.candidates && j2.candidates[0] && j2.candidates[0].content && j2.candidates[0].content.parts
              ? j2.candidates[0].content.parts.map(p => p.text || "").join("\n").trim() : "";
            if (out2) {
              const fixed2 = await repairMissingVisualHints(env, out2, isLongVideo, t0 + 27500);
              return { text: fixed2, mode: transcript ? "transcript" : "topic", model };
            }
          } else {
            errs.push(`${model}: ${r2.status}`);
            if (r2.status === 503 || r2.status === 429) tried503 = true;
            // If non-transient (404/400), no point retrying same model on second key
            if (r2.status === 404 || r2.status === 400) break;
          }
        } catch (e) {
          errs.push(`${model}: ${String(e).slice(0, 32)}`);
        }
      }
      if (Date.now() - t0 > geminiDeadlineMs) break;
    }
  }

  // Step 3 (v4.01): Instant Groq Zero-Downtime Backup (auto-discovered active models + non-empty reasoning guard!)
  if (groqKeys.length) {
    const groqRes = await callGroqTrendScript(env, fbPrompt, Boolean(transcript), errs, t0 + 22000);
    if (groqRes && groqRes.text) {
      groqRes.text = await repairMissingVisualHints(env, groqRes.text, isLongVideo, t0 + 28000);
      return groqRes;
    }
  }

  const gemErrs = errs.filter(e => !e.startsWith("groq")).slice(0, 4);
  const grqErrs = errs.filter(e => e.startsWith("groq")).slice(0, 4);
  const mergedErrs = [...gemErrs, ...grqErrs];
  return { text: "", error: (mergedErrs.length ? mergedErrs : errs.slice(0, 6)).join(" | ") };
}

const TRAP_VISUAL_HINT_RE = /\b(mockup|warning\s+screen|error\s+screen|settings\s+screen|scanning\s+code|code\s+graphic|graphic|animation\s+overlay|subscribe\s+button|bell\s+icon|infographic|diagram|cartoon|ui\s+screen|blocked\s+internet|shocked\s+face|question\s+mark|flag\s+waving|flag\s+tension|tension\s+visual|tv\s+screen|phone\s+in\s+hand|rock\s+concert|new\s+year|balloons|trophy|clipart|vector\s+icon|line\s+animation|rising\s+animation|flow\s+chart|falling\s+rain|deep\s+hole|world\s+map\s+showing|confused\s+man|calendar\s+page\s+flip|clock\s+ticking)\b/i;

function inspectVisualHints(rawText) {
  const txt = String(rawText || "");
  const idx = txt.indexOf("SCRIPT:");
  const body = idx >= 0 ? txt.slice(idx + 7) : txt;
  const spoken = body.split(/\r?\n/).map(l => l.trim()).filter(l =>
    l && !/^(LONG|SHORT|MODE:|TITLE:|##|#|VISUAL_REFS:|-\s)/i.test(l)
  );
  if (spoken.length < 4) return { total: spoken.length, withHint: spoken.length, weakCount: 0, needsRepair: false };
  let withHint = 0;
  let weakCount = 0;
  for (const line of spoken) {
    const hasExplain = /\[explain:/i.test(line);
    const hasNewsOrMap = /\[(news|map|route):/i.test(line);
    const parts = line.split("||");
    if (parts.length < 2 || !/[a-zA-Z0-9]{2,}/.test(parts[1])) {
      if (!hasExplain && !hasNewsOrMap) weakCount++;
      continue;
    }
    withHint++;
    const hint = parts[1].trim();
    if (/^AI\s*:/i.test(hint)) continue; // explicit photorealistic AI scene hint is valid
    const words = hint.split(/\s+/).filter(Boolean);
    const isTooLong = words.length > 6;
    const isTrap = TRAP_VISUAL_HINT_RE.test(hint);
    if ((isTooLong || isTrap) && !hasExplain && !hasNewsOrMap) {
      weakCount++;
    }
  }
  const explainCount = spoken.filter(l => /\[explain:/i.test(l)).length;
  const hasExplainableLine = spoken.some(l => /(कैसे|काम करता|सिस्टम|सर्वर|डेटा|तकनीक|सेंसर|कानून|नियम|ग्लिच|प्रोसेस|नेटवर्क|सॉफ्टवेयर|फॉरेंसिक|बैलिस्टिक|स्कैनर|सर्जरी|ट्यूमर|ट्रैक|फिंगरप्रिंट|स्याही|how|works|system|server|data|process|forensic|scanner|surgery|brain|law|rule)/i.test(l));
  const missingExplain = (explainCount === 0 && hasExplainableLine && spoken.length >= 6);
  const missingRatio = 1 - (withHint / spoken.length);
  const weakRatio = weakCount / spoken.length;
  const needsRepair = (missingRatio > 0.30) || (weakCount >= 2 && weakRatio >= 0.22) || missingExplain;
  return { total: spoken.length, withHint, weakCount, explainCount, missingExplain, needsRepair };
}

function hasEnoughVisualHints(rawText) {
  return !inspectVisualHints(rawText).needsRepair;
}

async function repairMissingVisualHints(env, rawText, isLongVideo, deadlineMs) {
  const audit = inspectVisualHints(rawText);
  if (!audit.needsRepair) return rawText;
  if (Date.now() > deadlineMs - 3200) return rawText;
  const groqKeys = getGroqKeys(env);
  if (!groqKeys.length) return rawText;
  const repairPrompt = `You are a VideoTool Visual Hint Doctor. Audit and upgrade the "|| <visual hint>" hints in the Hindi script below so our automated stock/YouTube/AI visual engine finds 100% sharp, relatable visuals on EVERY line!
STRICT RULES:
1) KEEP THE EXACT SAME HINDI STORY word-for-word, plus MODE:, TITLE: (max 2 parts separated by ONE '|'), and ${isLongVideo ? "LONG header" : "Short lines"}. Do NOT alter Hindi facts or dialogue.
2) Every spoken Hindi line MUST end with " || <3-5 simple lowercase real-world English visual words (concrete nouns of that line — never camera/lens/footage)>" anchored to the exact country/city/person/object (searchable on YouTube/Pixabay/Pinterest).
3) REPLACE all weak, long (>6 words), or unsearchable hints (NEVER use "mockup", "warning screen", "settings screen", "graphic", "animation overlay", "subscribe button", "bell icon", "diagram", "cartoon", "shocked face", "flag waving", "tv screen", "phone in hand").
4) SMART AUTO ROUTING for hard-to-film scenes:
   - On ${isLongVideo ? "2-3" : "1-2"} lines explaining HOW a mechanism, surveillance, software, science, or rule works, put "[explain: clear 30fps animated diagram/mechanism]" BEFORE "||" (and a simple real-world fallback after "||").
   - On ${isLongVideo ? "3-5" : "1-2"} specific Indian/modern/rare non-celebrity scenes that free stock libraries like Pixabay do NOT have (e.g., Indian rooftop plastic water tank overflowing, electrician installing small water sensor on Indian roof, hidden microchip scanning phone, rare wildlife/historical action — NEVER living celebrities!), use " || AI: <8-12 vivid photorealistic documentary words>".
   - On cross-country loan/debt/trade/flight/geopolitics lines, add "[route: CityA, CountryA -> CityB, CountryB | Short Stat]" (30fps satellite map). On breaking/policy/court proof lines, add "[news: Short Headline | Credible Source]". On viral X/Twitter/social statement lines, add "[tweet: Name | @handle | Short quote]". Max ${isLongVideo ? "2" : "1"} "[map: Place, Country]" (no duplicates).
   - On the closing CTA line, use a clean topic-hero closing scene (NEVER "subscribe button" or "bell icon").
5) NEVER output Chinese/Bengali characters or ** bold markdown.
Return ONLY the upgraded script starting with SCRIPT:

INPUT SCRIPT:
${String(rawText || "").slice(0, 6500)}`;
  try {
    const rep = await callGroqTrendScript(env, repairPrompt, true, [], deadlineMs);
    if (rep && rep.text) {
      const repAudit = inspectVisualHints(rep.text);
      if (repAudit.weakCount < audit.weakCount || (audit.missingExplain && repAudit.explainCount > 0) || !repAudit.needsRepair) {
        const origIdx = String(rawText || "").indexOf("SCRIPT:");
        const origRefs = origIdx > 0 ? String(rawText || "").slice(0, origIdx).trim() : "";
        const repBody = rep.text.includes("SCRIPT:") ? rep.text.slice(rep.text.indexOf("SCRIPT:")).trim() : ("SCRIPT:\n" + rep.text.trim());
        return origRefs ? (origRefs + "\n\n" + repBody) : repBody;
      }
    }
  } catch (e) {}
  return rawText;
}

async function autoOptimizePastedScript(env, rawScript, isLongVideo) {
  try {
    const audit = inspectVisualHints(rawScript);
    if (!audit.needsRepair) return { script: rawScript, upgraded: false };
    const wrapped = "SCRIPT:\n" + String(rawScript || "").trim();
    const fixed = await repairMissingVisualHints(env, wrapped, isLongVideo, Date.now() + 8500);
    if (fixed && fixed !== wrapped) {
      const clean = fixed.includes("SCRIPT:") ? fixed.slice(fixed.indexOf("SCRIPT:") + 7).trim() : fixed.trim();
      if (clean.length >= Math.max(40, String(rawScript || "").trim().length * 0.65)) {
        return { script: clean, upgraded: true };
      }
    }
  } catch (e) {}
  return { script: rawScript, upgraded: false };
}

function devanagariToEngDigits(s) {
  return String(s || "").replace(/[०-९]/g, ch => String(ch.charCodeAt(0) - 0x0966));
}

function parseTrendGeminiOutput(raw) {
  let clean = devanagariToEngDigits(String(raw || "")).replace(/```[a-z]*\n?/gi, "").replace(/```/g, "").trim();
  // v3.98 FIX: Join accidental newlines before punctuation or '||' (prevents empty '।' lines that trigger voice glitches!)
  clean = clean.replace(/\r\n/g, "\n").replace(/\n+\s*([।.!?]+\s*\|\||\|\|)/g, " $1");
  // v4.25: Join accidental mid-sentence Hindi newlines (e.g., "हजारों\nलीटर पानी...")
  clean = clean.replace(/([\u0900-\u097F])\n+\s*([\u0900-\u097F])/g, "$1 $2");
  const idx = clean.indexOf("SCRIPT:");
  if (idx === -1) return { refs: "", script: clean };
  const refs = clean.slice(0, idx).replace(/VISUAL_REFS:/i, "").trim();
  let script = clean.slice(idx + 7).trim();
  // v4.15: sanitize accidental 3rd '|' or placeholder words like '3 शब्द' in TITLE:
  script = script.replace(/^TITLE:\s*(.+)$/im, (_, val) => {
    const parts = val.split("|").map(x => x.trim()).filter(x => x && !/^(\d+\s*शब्द|2-4\s*bold|bold\s*hindi)/i.test(x));
    return "TITLE: " + parts.slice(0, 2).join(" | ");
  });
  // v4.24: fix accidental single-Devanagari + Latin fused LLM typos (e.g. 'मaturity' -> 'maturity') so TTS reads cleanly
  const _DEV_TO_LAT = { "म": "m", "ब": "b", "प": "p", "क": "k", "स": "s", "र": "r", "त": "t", "ट": "t", "द": "d", "ड": "d", "न": "n", "ल": "l", "ग": "g", "फ": "f", "व": "v", "ह": "h", "ज": "j", "च": "c" };
  script = script.split("\n").map(ln => {
    const p = ln.split("||");
    p[0] = p[0].replace(/(^|\s)([\u0905-\u0939])([a-z]{3,})\b/g, (m, sp, dv, lat) => {
      const ch = _DEV_TO_LAT[dv];
      return ch ? (sp + ch + lat) : m;
    });
    return p.join("||");
  }).join("\n");
  return { refs, script };
}

async function handleTrendCallback(env, cq) {
  const chatId = String(cq.message && cq.message.chat ? cq.message.chat.id : "");
  const msgId = cq.message ? cq.message.message_id : null;
  let statusMsg = null;
  try {
    await tgApi(env, "answerCallbackQuery", { callback_query_id: cq.id });
    if (!isAllowedChat(env, chatId)) return;
    const data = cq.data || "";

    if (data === "tr:menu") { await showTrendCategoryMenu(env, chatId, msgId, "SHORT"); return; }
    if (data.startsWith("tr:fmt:")) {
      const fmt = data.split(":")[2] === "LONG" ? "LONG" : "SHORT";
      await showTrendCategoryMenu(env, chatId, msgId, fmt);
      return;
    }
    if (data.startsWith("tr:cat:")) {
      const sp = data.split(":");
      const ck = sp[2] || "facts";
      const fmt = sp[3] === "L" ? "LONG" : "SHORT";
      await runTrendsForCategory(env, chatId, ck, false, msgId, fmt);
      return;
    }
    if (data === "tr:ref" || data.startsWith("tr:ref:")) {
      const sp = data.split(":");
      const ck = data.includes(":ref:") ? (sp[2] || "facts") : "facts";
      const prevC = await readGhJson(env, TRENDS_CACHE_PATH, {});
      const fmt = (prevC.data && prevC.data.fmt) || "SHORT";
      await runTrendsForCategory(env, chatId, ck, true, msgId, fmt);
      return;
    }
    if (data === "tr:no") {
      if (msgId) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: msgId, text: "❌ Cancel — script discard kar di gayi." });
      return;
    }
    if (data === "tr:go") {
      const dr = await readGhJson(env, TREND_DRAFT_PATH, null);
      if (!dr.data || !dr.data.script) {
        if (msgId) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: msgId, text: "⚠️ Draft script nahi mili. Dobara 🔥 /trends chalao." });
        return;
      }
      const cleanDraftScript = String(dr.data.script || "").replace(/\*{2,}/g, "");
      const isLongDraft = /^LONG\b/im.test(cleanDraftScript) || (dr.data.video && String(dr.data.video.fmt || "").toUpperCase() === "LONG");
      const runMode = isLongDraft ? "LONG" : "SHORT";
      const res = await enqueueOrStart(env, [{ script: cleanDraftScript, mode: runMode, ts: Date.now() }]);
      const reply = res.started > 0
        ? `🚀 Approved! ${runMode === "LONG" ? "LONG (5–6 min, 16:9)" : "SHORT (9:16)"} video cloud par shuru ho gayi hai!\nBante hi video + Cover + Story + Auto-Publish buttons yahin aayenge.`
        : (res.queued > 0
          ? `📋 Approved! Queue me lag gayi (queue: ${res.queueLen}). Pehli video khatam hote hi apne aap chalegi.`
          : `❌ GitHub render trigger fail (${LAST_GH_DISPATCH_ERR || "unknown"}).`);
      if (msgId) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: msgId, text: reply });
      return;
    }

    let video = null;
    const rewrite = data === "tr:rw";
    if (rewrite) {
      const dr = await readGhJson(env, TREND_DRAFT_PATH, null);
      video = dr.data && dr.data.video;
    } else if (data.startsWith("tr:pick:")) {
      const idx = parseInt(data.split(":")[2] || "0", 10);
      const cache = await readGhJson(env, TRENDS_CACHE_PATH, { items: [] });
      video = (cache.data && cache.data.items || [])[idx];
    }
    if (!video) {
      await tgReply(env.TG_TOKEN, chatId, "⚠️ Purana list expire ho gaya — dobara 🔥 /trends dabao.", true);
      return;
    }

    const statusRes = await tgApi(env, "sendMessage", {
      chat_id: chatId,
      text: `👀 Gemini asli YouTube video dekh kar visual references aur ${rewrite ? "naya angle" : "original"} Hindi script likh raha hai (~10-15 sec)...\n🔗 ${video.url}`,
      disable_web_page_preview: true,
    });
    statusMsg = statusRes.ok ? (await statusRes.json()).result : null;

    const gen = await callGeminiTrendScript(env, video, rewrite);
    if (!gen || !gen.text) {
      const failTxt = `❌ Script nahi ban payi.\n🔍 Wajah: ${(gen && gen.error) || "GEMINI_KEY ya quota check karo"}`;
      if (statusMsg) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: statusMsg.message_id, text: failTxt });
      else await tgReply(env.TG_TOKEN, chatId, failTxt, true);
      return;
    }

    const parsed = parseTrendGeminiOutput(gen.text);
    const oldDr = await readGhJson(env, TREND_DRAFT_PATH, null);
    await writeGhJson(env, TREND_DRAFT_PATH, { video, script: parsed.script, refs: parsed.refs, ts: Date.now() }, oldDr.sha, "trend draft script");

    const badge = gen.mode === "video"
      ? `👀 Asli YouTube video dekh kar visual references nikaale ✓ (${gen.model})`
      : (gen.mode === "transcript"
        ? `📝 YouTube transcript se 100% original script + visual hints banaye ✓ (${gen.model})`
        : (gen.mode === "groq_transcript"
          ? `⚡ Gemini busy (503) tha — Groq backup ne YouTube transcript se original script + visual hints banaye ✓ (${gen.model})`
          : (gen.mode === "groq_topic"
            ? `⚡ Gemini busy (503) tha — Groq backup ne viral topic se script banayi (${gen.model})\n⚠️ Note: Is video ka transcript nahi mila tha (sirf title se bani) — publish se pehle facts zaroor check kar lein!`
            : `⚡ Viral topic se script banayi (${gen.model})\n⚠️ Note: Is video ka transcript nahi mila tha (sirf title se bani) — publish se pehle facts zaroor check kar lein!`)));
    const fullPreview = `${badge}\n\n${parsed.refs ? "🎬 Visual References:\n" + parsed.refs + "\n\n" : ""}📝 ORIGINAL SCRIPT (Padh kar approve karo):\n\n${parsed.script}`;
    const approveKb = {
      inline_keyboard: [
        [{ text: "✅ Haan, Video Banao", callback_data: "tr:go" }],
        [{ text: "✏️ Dobara Likho", callback_data: "tr:rw" }, { text: "❌ Cancel", callback_data: "tr:no" }],
      ],
    };
    if (fullPreview.length <= 3850) {
      if (statusMsg) {
        await tgApi(env, "editMessageText", { chat_id: chatId, message_id: statusMsg.message_id, text: fullPreview, reply_markup: approveKb });
      } else {
        await tgApi(env, "sendMessage", { chat_id: chatId, text: fullPreview, reply_markup: approveKb });
      }
    } else {
      // v4.24: Split Long script cleanly into 2 Telegram messages at a newline so user reads the FULL 5-6 min script!
      let cut = fullPreview.lastIndexOf("\n", 3700);
      if (cut < 1800) cut = 3700;
      const part1 = fullPreview.slice(0, cut).trim() + "\n\n⬇️ (Part 1/2 — baaki script neeche dekhein)";
      const part2 = "📄 (Part 2/2 — Script continue)\n\n" + fullPreview.slice(cut).trim();
      if (statusMsg) {
        await tgApi(env, "editMessageText", { chat_id: chatId, message_id: statusMsg.message_id, text: part1.slice(0, 3950) });
      } else {
        await tgApi(env, "sendMessage", { chat_id: chatId, text: part1.slice(0, 3950) });
      }
      await tgApi(env, "sendMessage", { chat_id: chatId, text: part2.slice(0, 3950), reply_markup: approveKb });
    }
  } catch (err) {
    const errMsg = `❌ /trends error: ${String(err).slice(0, 220)}\n(Dobara 🔥 /trends try karo)`;
    if (statusMsg) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: statusMsg.message_id, text: errMsg });
    else if (chatId) await tgReply(env.TG_TOKEN, chatId, errMsg, true);
  }
}

// ---------------- v3.93: Rollback Confirmation Guard ----------------
async function handleRollbackConfirm(env, cq) {
  const chatId = String(cq.message && cq.message.chat ? cq.message.chat.id : "");
  const msgId = cq.message ? cq.message.message_id : null;
  await tgApi(env, "answerCallbackQuery", { callback_query_id: cq.id });
  if (!isAllowedChat(env, chatId)) return;
  if (cq.data === "rb:go") {
    const ok = await dispatchGH(env, "apply_update.yml", { action: "rollback", file_id: "" });
    const txt = ok ? "⏪ Pichhla version (/purana) cloud par restore kar raha hoon (~30 sec)..." : "❌ Rollback trigger fail ho gaya.";
    if (msgId) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: msgId, text: txt });
  } else {
    if (msgId) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: msgId, text: "✅ Rollback cancel — current version safe hai." });
  }
}

// ---------------- v3.93: Post-Approval Auto-Publish (YouTube Unlisted + FB Page + IG Reels + Cover + Story) ----------------
const PUB_PATH = "/contents/seekha/pending_publish.json";
const GRAPH_VER = "v27.0";

async function registerPublishCard(env, payload) {
  const chatId = String(payload.chat_id || env.ALLOWED_CHAT_ID || "");
  if (!chatId) return;
  const id = Date.now().toString(36).slice(-6);
  const cur = await readGhJson(env, PUB_PATH, {});
  const store = (cur.data && typeof cur.data === "object") ? { ...cur.data } : {};
  const keys = Object.keys(store);
  if (keys.length >= 10) {
    keys.sort((a, b) => (store[a].ts || 0) - (store[b].ts || 0));
    for (const oldK of keys.slice(0, keys.length - 9)) delete store[oldK];
  }
  const mode = String(payload.mode || "SHORT").toUpperCase();
  store[id] = {
    id, ts: Date.now(), mode,
    category: payload.category || "general",
    video_url: payload.video_url || "",
    tg_file_id: payload.tg_file_id || "",
    cover_url: payload.cover_url || "",
    story_url: payload.story_url || "",
    cover_tg_file_id: payload.cover_tg_file_id || "",
    story_tg_file_id: payload.story_tg_file_id || "",
    title: payload.title || "The Viral Gyaan",
    description: payload.description || "",
    ig_caption: payload.ig_caption || payload.description || "",
    tags: payload.tags || "",
  };
  store[id].ig_caption = payload.ig_caption || payload.description || "";
  if (!payload.rejected_silent) await writeGhJson(env, PUB_PATH, store, cur.sha, `register publish ${id}`);

  // v8.5: < 85% Draft manual publish option (Auto-Pilot auto-publish nahi karega, sirf user ko manual button milega!)
  if (payload.is_draft) {
    const isLongD = mode === "LONG";
    const kbD = buildPublishKeyboard(id, isLongD);
    const whyD = payload.draft_reason || (payload.vscore != null ? `Score ${payload.vscore}/100 (< 85)` : "Draft");
    const dText =
      `📝 DRAFT Publish Option (${isLongD ? "LONG 16:9" : "SHORT 9:16"}) — ${whyD}\n\n` +
      `🎬 Title: ${store[id].title.slice(0, 95)}\n` +
      `👇 Agar aapko ye video badhiya lag rahi hai to yahin se 1-tap me Publish kar sakte hain:`;
    await tgApi(env, "sendMessage", { chat_id: chatId, text: dText.slice(0, 3900), reply_markup: kbD });
    return;
  }

  // v7.11: Auto-Pilot ki video -> pipeline (85+ stock / reject + turant naya render)
  if (payload.ap_job) {
    try { if (await apxOnResult(env, chatId, payload, store[id])) return; } catch (e) { console.log("apxOnResult err:", e); }
  }

  // v7.8: Strict 85+ Visual Score & Clean QC Gate -> <85 silently rejected & retried, 85+ sent for user review!
  const vscore = (payload.vscore !== undefined && payload.vscore !== null) ? Number(payload.vscore) : null;
  const qcOk = payload.qc_ok !== false;
  const qcProbs = Array.isArray(payload.qc_problems) ? payload.qc_problems : [];
  store[id].vscore = vscore;
  store[id].qc_ok = qcOk;
  const gatePass = qcOk && (vscore === null ? true : vscore >= 85);
  if (!gatePass) {
    const why = !qcOk ? `QC Fail (${qcProbs.slice(0, 2).join(", ") || "blank/text defect"})` : `Score ${vscore}/100 (< 85)`;
    // v7.11: apni (manual) video 85 se kam -> sirf batao, apne aap naya trend video nahi (Auto-Pilot alag se 85+ banata hai)
    if (!payload.rejected_silent) {
      await tgReply(env.TG_TOKEN, chatId, `🚫 ${why} — ye video publish list me nahi gayi.\n🎬 ${String(store[id].title || "").slice(0, 70)}`, false);
    }
    return;
  }
  // Pass (>= 85 & QC clean): reset daily fail streak & send review/approval card (never publish without user review!)
  try { await resetDailyQcFails(env); } catch (e) {}
  const isLong = mode === "LONG";
  const kb = buildPublishKeyboard(id, isLong);

  const cardText =
    `🚀 Auto-Publish Ready! (${isLong ? "LONG 16:9" : "SHORT 9:16"})\n\n` +
    `🎬 Title: ${store[id].title.slice(0, 95)}\n` +
    `📝 Desc: ${store[id].description.slice(0, 260)}\n\n` +
    `👇 Kahan aur kaise publish karun? (YouTube PUBLIC ya UNLISTED dono chalu hain!)`;
  await tgApi(env, "sendMessage", { chat_id: chatId, text: cardText.slice(0, 3900), reply_markup: kb });
}

const WORKER_PUBLIC_ORIGIN = "https://vg-bots.laxmandan2489.workers.dev";

function buildMetaMediaUrl(tgFileId, fallbackUrl, ext, preferProxyForVideo = true) {
  const cleanExt = ext === "jpg" ? "jpg" : "mp4";
  // v4.04: For Video (MP4), prioritize Verified Full-HD Master proxy FIRST (0% compression + supports 50-200MB Long Videos!)
  if (cleanExt === "mp4" && preferProxyForVideo && fallbackUrl) {
    return `${WORKER_PUBLIC_ORIGIN}/media/proxy?u=${encodeURIComponent(fallbackUrl)}&t=mp4`;
  }
  if (tgFileId) {
    const fbQ = fallbackUrl ? `?fb=${encodeURIComponent(fallbackUrl)}` : "";
    return `${WORKER_PUBLIC_ORIGIN}/media/tg/${encodeURIComponent(tgFileId)}.${cleanExt}${fbQ}`;
  }
  if (fallbackUrl) {
    return `${WORKER_PUBLIC_ORIGIN}/media/proxy?u=${encodeURIComponent(fallbackUrl)}&t=${cleanExt}`;
  }
  return "";
}

async function handleTgMediaBridge(env, pathname, fallbackUrl = "", headOnly = false) {
  const token = (env.TG_TOKEN || "").trim();
  const raw = pathname.slice("/media/tg/".length);
  const dot = raw.lastIndexOf(".");
  const fid = decodeURIComponent(dot > 0 ? raw.slice(0, dot) : raw).trim();
  const ext = (dot > 0 ? raw.slice(dot + 1) : "jpg").toLowerCase();
  const ctype = ext === "mp4" ? "video/mp4" : (ext === "mp3" ? "audio/mpeg" : (ext === "ogg" ? "audio/ogg" : (ext === "wav" ? "audio/wav" : (ext === "m4a" ? "audio/mp4" : "image/jpeg"))));
  if (token && fid && fid.length >= 10) {
    try {
      const gf = await fetchWithTimeout(`https://api.telegram.org/bot${token}/getFile?file_id=${encodeURIComponent(fid)}`, {}, 8000);
      const gj = await gf.json();
      const fpath = gj && gj.ok && gj.result && gj.result.file_path;
      if (fpath) {
        const upstream = await fetch(`https://api.telegram.org/file/bot${token}/${fpath}`);
        if (upstream.ok) {
          const headers = new Headers({
            "Content-Type": ctype,
            "Accept-Ranges": "none",
            "Cache-Control": "public, max-age=3600",
          });
          const cl = upstream.headers.get("Content-Length");
          if (cl) headers.set("Content-Length", cl);
          return new Response(headOnly ? null : upstream.body, { status: 200, headers });
        }
      }
    } catch (e) {
      // Fall through to fallbackUrl proxy if Telegram getFile >20MB fails
    }
  }
  if (fallbackUrl && /^https?:\/\//i.test(fallbackUrl)) {
    return handleProxyMediaBridge(fallbackUrl, ext, headOnly);
  }
  return new Response("tg file unavailable", { status: 404 });
}

async function handleProxyMediaBridge(rawUrl, typeHint, headOnly = false) {
  const target = String(rawUrl || "").trim();
  if (!/^https?:\/\//i.test(target)) return new Response("bad url", { status: 400 });
  const ctype = typeHint === "jpg" ? "image/jpeg" : "video/mp4";
  try {
    const upstream = await fetch(target, {
      headers: {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/128.0.0.0 Safari/537.36",
        "Accept": "*/*",
      },
      redirect: "follow",
    });
    if (!upstream.ok) return new Response("upstream fail", { status: 502 });
    const headers = new Headers({
      "Content-Type": ctype,
      "Accept-Ranges": "none",
      "Cache-Control": "public, max-age=3600",
    });
    const cl = upstream.headers.get("Content-Length");
    if (cl) headers.set("Content-Length", cl);
    return new Response(headOnly ? null : upstream.body, { status: 200, headers });
  } catch (e) {
    return new Response("proxy bridge err", { status: 502 });
  }
}

async function getFacebookPageToken(systemToken, pageId) {
  // v4.04 FIX: Try BOTH /{pageId}?fields=access_token AND /me/accounts (required for New Pages Experience System Users!)
  try {
    const r = await fetchWithTimeout(
      `https://graph.facebook.com/${GRAPH_VER}/${pageId}?fields=access_token&access_token=${encodeURIComponent(systemToken)}`,
      {},
      8000
    );
    if (r.ok) {
      const j = await r.json();
      if (j && j.access_token) return String(j.access_token).trim();
    }
  } catch (e) {}
  try {
    const r2 = await fetchWithTimeout(
      `https://graph.facebook.com/${GRAPH_VER}/me/accounts?fields=id,name,access_token&limit=50&access_token=${encodeURIComponent(systemToken)}`,
      {},
      8000
    );
    if (r2.ok) {
      const j2 = await r2.json();
      const hit = (j2.data || []).find(p => String(p.id) === String(pageId));
      if (hit && hit.access_token) return String(hit.access_token).trim();
    }
  } catch (e) {}
  return systemToken;
}

async function publishFacebookPageStory(pageId, pageToken, storyBridgeUrl) {
  if (!storyBridgeUrl) return "";
  try {
    // Official Meta Facebook Page Photo Stories 2-step flow:
    // Step 1: Upload unpublished photo to Page
    const p1 = await fetchWithTimeout(`https://graph.facebook.com/${GRAPH_VER}/${pageId}/photos`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: storyBridgeUrl, published: false, access_token: pageToken }),
    }, 12000);
    const pj1 = await p1.json();
    if (!p1.ok || !pj1.id) {
      return `⚠️ FB Story photo fail: ${(pj1.error && pj1.error.message) || p1.status}`;
    }
    // Step 2: Publish photo as Facebook Page Story
    const p2 = await fetchWithTimeout(`https://graph.facebook.com/${GRAPH_VER}/${pageId}/photo_stories`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ photo_id: pj1.id, access_token: pageToken }),
    }, 12000);
    const pj2 = await p2.json();
    if (p2.ok && (pj2.success || pj2.post_id)) {
      return "✅ Facebook Page Story Published!";
    }
    return `⚠️ FB Story publish fail: ${(pj2.error && pj2.error.message) || p2.status}`;
  } catch (e) {
    return `⚠️ FB Story error: ${String(e).slice(0, 90)}`;
  }
}

async function publishFacebookPage(env, item) {
  // v6.27: /fb off -> Facebook par bot kuch nahi daalega (Instagram se khud share karna ho to)
  try {
    const stFb = await readGhJson(env, SETTINGS_PATH, []);
    if (Array.isArray(stFb.data) && stFb.data.includes("fb_off")) {
      return { ok: true, off: true, msg: "📘 Facebook: aap khud post karoge (video + caption neeche)" };
    }
  } catch (e) {}
  const sysToken = (env.META_ACCESS_TOKEN || "").trim();
  const pageId = (env.FB_PAGE_ID || "").trim();
  if (!sysToken || !pageId) return { ok: false, msg: "⚠️ FB skip: Cloudflare me META_ACCESS_TOKEN aur FB_PAGE_ID add karo." };
  const notes = [];
  let mainOk = false;
  try {
    const pageToken = await getFacebookPageToken(sysToken, pageId);
    const primaryMediaUrl = buildMetaMediaUrl(item.mode === "SHORT" ? item.tg_file_id : "", item.video_url, "mp4") || item.video_url;
    const backupMediaUrl = (item.mode === "SHORT" && item.tg_file_id)
      ? buildMetaMediaUrl(item.tg_file_id, item.video_url, "mp4", false)
      : "";
    const coverBridgeUrl = buildMetaMediaUrl(item.cover_tg_file_id, item.cover_url, "jpg");
    const storyBridgeUrl = buildMetaMediaUrl(item.story_tg_file_id, item.story_url, "jpg");

    if (item.mode === "LONG") {
      const vidBody = {
        file_url: primaryMediaUrl,
        title: item.title,
        description: item.ig_caption || item.description || item.title,
        access_token: pageToken,
      };
      const r = await fetchWithTimeout(`https://graph.facebook.com/${GRAPH_VER}/${pageId}/videos`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(vidBody),
      }, 22000);
      const j = await r.json();
      if (r.ok && j.id) {
        mainOk = true;
        notes.push(`✅ Facebook Video Published (ID: ${j.id})`);
      } else {
        notes.push(`❌ FB Video error: ${(j.error && j.error.message) || r.status}`);
      }
    } else {
      // SHORT -> Official Facebook Page Reels 3-step URL flow (with Page Access Token + backup URL fallback!)
      const s1 = await fetchWithTimeout(`https://graph.facebook.com/${GRAPH_VER}/${pageId}/video_reels`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ upload_phase: "start", access_token: pageToken }),
      }, 12000);
      const j1 = await s1.json();
      if (!s1.ok || !j1.video_id) {
        notes.push(`❌ FB Reel start fail: ${(j1.error && j1.error.message) || s1.status}`);
      } else {
        let s2 = await fetchWithTimeout(`https://rupload.facebook.com/video-upload/${GRAPH_VER}/${j1.video_id}`, {
          method: "POST",
          headers: { Authorization: `OAuth ${pageToken}`, file_url: primaryMediaUrl },
        }, 18000);
        // If primary proxy URL failed on rupload, automatically retry once via Telegram file bridge!
        if (!s2.ok && backupMediaUrl && backupMediaUrl !== primaryMediaUrl) {
          s2 = await fetchWithTimeout(`https://rupload.facebook.com/video-upload/${GRAPH_VER}/${j1.video_id}`, {
            method: "POST",
            headers: { Authorization: `OAuth ${pageToken}`, file_url: backupMediaUrl },
          }, 18000);
        }
        if (!s2.ok) {
          const t2 = await s2.text();
          notes.push(`❌ FB Reel upload fail: ${t2.slice(0, 120)}`);
        } else {
          // Give Meta rupload 2.5s to finalize ingestion before finish phase
          await new Promise(r => setTimeout(r, 2500));
          const s3 = await fetchWithTimeout(`https://graph.facebook.com/${GRAPH_VER}/${pageId}/video_reels`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              upload_phase: "finish",
              video_id: j1.video_id,
              video_state: "PUBLISHED",
              title: (item.title || "").slice(0, 250),
              description: item.ig_caption || item.title,
              access_token: pageToken,
            }),
          }, 12000);
          const j3 = await s3.json();
          if (s3.ok && (j3.success || j3.post_id)) {
            mainOk = true;
            let coverNote = "";
            // Best-effort custom Reel Cover/Thumbnail attachment (silent fallback if Page restricts custom reel thumbs)
            if (coverBridgeUrl) {
              try {
                const th = await fetchWithTimeout(`https://graph.facebook.com/${GRAPH_VER}/${j1.video_id}/thumbnails`, {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({ url: coverBridgeUrl, is_preferred: true, access_token: pageToken }),
                }, 8000);
                if (th.ok) coverNote = " (+ Cover)";
              } catch (e) {}
            }
            notes.push(`✅ Facebook Page Reel${coverNote} Published!`);
          } else {
            notes.push(`❌ FB Reel finish fail: ${(j3.error && j3.error.message) || s3.status}`);
          }
        }
      }
    }

    // Publish Facebook Page Designer Story if story image exists
    if (storyBridgeUrl) {
      const stNote = await publishFacebookPageStory(pageId, pageToken, storyBridgeUrl);
      if (stNote) notes.push(stNote);
    }
    return { ok: mainOk, msg: notes.join("\n") };
  } catch (e) {
    notes.push(`❌ FB error: ${String(e).slice(0, 120)}`);
    return { ok: false, msg: notes.join("\n") };
  }
}

async function pollIgContainerStatus(cid, token, maxAttempts = 4, delayMs = 3000) {
  let lastCode = "IN_PROGRESS";
  let lastStatus = "";
  for (let attempt = 0; attempt < maxAttempts; attempt++) {
    await new Promise(r => setTimeout(r, delayMs));
    try {
      const st = await fetchWithTimeout(
        `https://graph.facebook.com/${GRAPH_VER}/${cid}?fields=status_code,status&access_token=${encodeURIComponent(token)}`,
        {},
        8000
      );
      if (st.ok) {
        const sj = await st.json();
        lastCode = String(sj.status_code || "IN_PROGRESS").toUpperCase();
        lastStatus = String(sj.status || "");
        if (lastCode === "FINISHED" || lastCode === "PUBLISHED") {
          return { status: "ready", code: lastCode, detail: lastStatus };
        }
        if (lastCode === "ERROR" || lastCode === "EXPIRED") {
          return { status: "meta_error", code: lastCode, detail: lastStatus || `Meta ${lastCode}` };
        }
      }
    } catch (e) {}
  }
  return { status: "pending", code: lastCode, detail: lastStatus };
}

// v6.27: IG Reel Meta par der se process ho to container ID yahan save -> har cron (15 min) me apne aap publish
const IG_PENDING_PATH = "/contents/seekha/ig_pending.json";

async function igPendingAdd(env, cid, title) {
  for (let i = 0; i < 2; i++) {
    const cur = await readGhJson(env, IG_PENDING_PATH, []);
    const list = (Array.isArray(cur.data) ? cur.data : []).filter(x => x && x.cid !== cid);
    list.push({ cid, title: String(title || "").slice(0, 90), added_at: Date.now(), tries: 0 });
    if (await writeGhJson(env, IG_PENDING_PATH, list.slice(-20), cur.sha, "ig reel pending")) return true;
  }
  return false;
}

async function igPendingRemove(env, cid) {
  try {
    const cur = await readGhJson(env, IG_PENDING_PATH, []);
    const list = Array.isArray(cur.data) ? cur.data : [];
    if (!list.some(x => x && x.cid === cid)) return;
    await writeGhJson(env, IG_PENDING_PATH, list.filter(x => x && x.cid !== cid), cur.sha, "ig reel pending done");
  } catch (e) {}
}

async function finishPendingIgReels(env) {
  const token = (env.META_ACCESS_TOKEN || "").trim();
  const igId = (env.IG_USER_ID || "").trim();
  if (!token || !igId) return;
  const cur = await readGhJson(env, IG_PENDING_PATH, []);
  const list = Array.isArray(cur.data) ? cur.data : [];
  if (!list.length) return;
  const chatId = String(env.ALLOWED_CHAT_ID || env.TG_CHAT_ID || "").trim();
  const keep = [];
  for (const x of list) {
    if (!x || !x.cid) continue;
    let code = "";
    let detail = "";
    try {
      const st = await fetchWithTimeout(
        `https://graph.facebook.com/${GRAPH_VER}/${x.cid}?fields=status_code,status&access_token=${encodeURIComponent(token)}`, {}, 8000);
      const sj = await st.json();
      code = String(sj.status_code || (sj.error ? "ERROR" : "IN_PROGRESS")).toUpperCase();
      detail = String(sj.status || (sj.error && sj.error.message) || "");
    } catch (e) { keep.push(x); continue; }

    if (code === "PUBLISHED") continue;                        // button se pehle hi publish ho chuki
    if (code === "FINISHED") {
      try {
        const pub = await fetchWithTimeout(`https://graph.facebook.com/${GRAPH_VER}/${igId}/media_publish`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ creation_id: x.cid, access_token: token }),
        }, 12000);
        const pj = await pub.json();
        if (pub.ok && pj.id) {
          if (chatId) await tgReply(env.TG_TOKEN, chatId, `✅ Instagram Reel Published!\n🎬 ${x.title}\n📘 Facebook ka video + caption upar bhej diya hai.`, false);
          continue;
        }
        x.tries = (x.tries || 0) + 1;
        if (x.tries < 3) { keep.push(x); continue; }
        if (chatId) await tgReply(env.TG_TOKEN, chatId, `❌ IG Reel publish fail (3 koshish): ${((pj.error && pj.error.message) || pub.status).toString().slice(0, 120)}\n🎬 ${x.title}\nPublish card par '📸 Sirf IG Retry' dabao.`, false);
      } catch (e) { keep.push(x); }
      continue;
    }
    if (code === "ERROR" || code === "EXPIRED") {
      if (chatId) await tgReply(env.TG_TOKEN, chatId, `❌ Meta ne IG Reel reject kiya (${code}): ${detail.slice(0, 120)}\n🎬 ${x.title}\nPublish card par '📸 Sirf IG Retry' dabao.`, false);
      continue;
    }
    if (Date.now() - Number(x.added_at || 0) > 6 * 3600 * 1000) {   // 6 ghante se processing -> chhod do
      if (chatId) await tgReply(env.TG_TOKEN, chatId, `⚠️ IG Reel 6 ghante se Meta par atki hai — '📸 Sirf IG Retry' dabao.\n🎬 ${x.title}`, false);
      continue;
    }
    keep.push(x);
  }
  if (keep.length !== list.length || JSON.stringify(keep) !== JSON.stringify(list)) {
    await writeGhJson(env, IG_PENDING_PATH, keep, cur.sha, "ig reel pending update");
  }
}

async function publishInstagramReelAndStory(env, item) {
  const token = (env.META_ACCESS_TOKEN || "").trim();
  const igId = (env.IG_USER_ID || "").trim();
  if (!token || !igId) return { ok: false, msg: "⚠️ IG skip: Cloudflare me META_ACCESS_TOKEN aur IG_USER_ID add karo." };
  const notes = [];
  let pendingContainer = null;

  // 1) Create, Poll Status & Publish Designer Instagram Story (v4.21: waits for FINISHED instead of blind 2.5s!)
  const storyBridgeUrl = buildMetaMediaUrl(item.story_tg_file_id, item.story_url, "jpg");
  if (storyBridgeUrl) {
    try {
      const st1 = await fetchWithTimeout(`https://graph.facebook.com/${GRAPH_VER}/${igId}/media`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ media_type: "STORIES", image_url: storyBridgeUrl, access_token: token }),
      }, 10000);
      const sj1 = await st1.json();
      if (st1.ok && sj1.id) {
        const stPoll = await pollIgContainerStatus(sj1.id, token, 3, 2500);
        if (stPoll.status === "meta_error") {
          notes.push(`⚠️ IG Story fail (${stPoll.code}): ${stPoll.detail.slice(0, 90)}`);
        } else {
          const st2 = await fetchWithTimeout(`https://graph.facebook.com/${GRAPH_VER}/${igId}/media_publish`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ creation_id: sj1.id, access_token: token }),
          }, 10000);
          const sj2 = await st2.json();
          notes.push(st2.ok && sj2.id ? "✅ IG Designer Story Published!" : `⚠️ IG Story pending/err: ${(sj2.error && sj2.error.message) || st2.status}`);
        }
      } else {
        notes.push(`⚠️ IG Story fail: ${(sj1.error && sj1.error.message) || st1.status}`);
      }
    } catch (e) {
      notes.push(`⚠️ IG Story error: ${String(e).slice(0, 80)}`);
    }
  }

  // 2) v9.11: Guard >20MB TG-only video before Meta 2207076 timeout
  if (!item.video_url && item.tg_file_id && env.TG_TOKEN) {
    try {
      const gfChk = await fetchWithTimeout(`https://api.telegram.org/bot${env.TG_TOKEN}/getFile?file_id=${encodeURIComponent(item.tg_file_id)}`, {}, 6000);
      const gjChk = await gfChk.json();
      if (!gfChk.ok && String((gjChk && gjChk.description) || "").toLowerCase().includes("too big")) {
        notes.push("❌ IG Reel skip: Video >20MB hai aur direct link missing hai — phone se catbox.moe par upload karke /publish <link> | Title bhejo.");
        return { ok: false, msg: notes.join("\n") };
      }
    } catch (e) {}
  }
  // Create & Poll Instagram Reel via Cloudflare clean MP4 + Cover JPEG Media Bridge
  const videoBridgeUrl = buildMetaMediaUrl(item.tg_file_id, item.video_url, "mp4") || item.video_url;
  const coverBridgeUrl = buildMetaMediaUrl(item.cover_tg_file_id, item.cover_url, "jpg");

  const tryCreateAndPollReel = async (includeCover) => {
    const reelBody = {
      media_type: "REELS",
      video_url: videoBridgeUrl,
      caption: (item.ig_caption || item.title).slice(0, 2100),
      share_to_feed: true,
      access_token: token,
    };
    if (includeCover && coverBridgeUrl) reelBody.cover_url = coverBridgeUrl;
    const r1 = await fetchWithTimeout(`https://graph.facebook.com/${GRAPH_VER}/${igId}/media`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(reelBody),
    }, 12000);
    const j1 = await r1.json();
    if (!r1.ok || !j1.id) {
      return { status: "create_fail", err: (j1.error && j1.error.message) || String(r1.status), withCover: includeCover };
    }
    const cid = j1.id;
    const poll = await pollIgContainerStatus(cid, token, 4, 3500);
    if (poll.status === "ready") return { status: "ready", cid, withCover: includeCover };
    if (poll.status === "meta_error") return { status: "meta_error", err: poll.detail, withCover: includeCover };
    return { status: "pending", cid, withCover: includeCover };
  };

  try {
    let res = await tryCreateAndPollReel(true);
    // If failed with cover_url, retry once cleanly without cover_url
    if ((res.status === "create_fail" || res.status === "meta_error") && coverBridgeUrl) {
      res = await tryCreateAndPollReel(false);
    }
    if (res.status === "ready") {
      const pub = await fetchWithTimeout(`https://graph.facebook.com/${GRAPH_VER}/${igId}/media_publish`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ creation_id: res.cid, access_token: token }),
      }, 10000);
      const pj = await pub.json();
      const covLbl = res.withCover && coverBridgeUrl ? " (+ Cover)" : "";
      notes.push(pub.ok && pj.id ? `✅ Instagram Reel${covLbl} Published!` : `❌ IG Publish fail: ${(pj.error && pj.error.message) || pub.status}`);
    } else if (res.status === "pending") {
      pendingContainer = res.cid;
      let saved = false;
      try { saved = await igPendingAdd(env, res.cid, item.title); } catch (e) {}
      notes.push(saved
        ? "⏳ Instagram Reel abhi Meta par process ho rahi hai — 15 min ke andar APNE AAP publish ho jaayegi (Telegram par message aayega)."
        : "⏳ Instagram video abhi Meta par process ho raha hai — 15–20 sec baad neeche '🔄 Complete IG Reel Publish' dabao!");
    } else {
      notes.push(`❌ IG Reel fail: ${res.err}`);
      return { ok: false, msg: notes.join("\n") };
    }
  } catch (e) {
    notes.push(`❌ IG Reel error: ${String(e).slice(0, 100)}`);
  }
  return { ok: !pendingContainer, msg: notes.join("\n"), pendingContainer };
}

async function handlePublishCallback(env, cq) {
  const chatId = String(cq.message && cq.message.chat ? cq.message.chat.id : "");
  const msgId = cq.message ? cq.message.message_id : null;
  try {
    await tgApi(env, "answerCallbackQuery", { callback_query_id: cq.id });
    if (!isAllowedChat(env, chatId)) return;
    const parts = (cq.data || "").split(":");
    const id = parts[1] || "";
    const action = parts[2] || "";

    if (action === "auto_sched") {
      await scheduleVideoAuto(env, chatId, msgId, id);
      return;
    }
    if (action === "regen") {
      // v6.3 FIX: pehle 'item' neeche (const) bana tha -> yahan ReferenceError, Change Karo button kabhi nahi chala
      const storeR = await readGhJson(env, PUB_PATH, {});
      await handleRegenSameCategory(env, chatId, msgId, (storeR.data && storeR.data[id]) || {});
      return;
    }
    if (action === "skip") {
      if (msgId) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: msgId, text: "⏭️ Auto-Publish skip kar diya (video + Cover + Story saved hain — baad me /republish se kabhi bhi daal sakte ho)." });
      return;
    }
    if (action === "card") {
      const storeC = await readGhJson(env, PUB_PATH, {});
      const itC = storeC.data && storeC.data[id];
      if (!itC) {
        await tgReply(env.TG_TOKEN, chatId, "⚠️ Ye video vault me nahi mila (aakhri 10 videos saved rehte hain).", false);
        return;
      }
      await sendPublishCardForItem(env, chatId, itC);
      return;
    }

    // Complete delayed IG Reel container publish (v4.21: checks Meta status_code FIRST!)
    if (action === "igfin") {
      const cid = parts[3] || "";
      const token = (env.META_ACCESS_TOKEN || "").trim();
      const igId = (env.IG_USER_ID || "").trim();
      const poll = await pollIgContainerStatus(cid, token, 2, 2500);
      if (poll.status === "pending") {
        await tgApi(env, "sendMessage", {
          chat_id: chatId,
          text: `⏳ Instagram video Meta par abhi bhi process ho raha hai (${poll.code}). 15–20 sec baad dobara dabao:`,
          reply_markup: { inline_keyboard: [[{ text: "🔄 Complete IG Reel Publish", callback_data: `pub:${id}:igfin:${cid}` }]] },
        });
        return;
      }
      if (poll.status === "meta_error") {
        await tgApi(env, "sendMessage", {
          chat_id: chatId,
          text: `❌ Meta ne yeh Reel container reject/expire kar diya (${poll.code}): ${poll.detail || "processing error"}\n👇 Neeche '📸 Sirf IG Retry' dabao (fresh container + auto-fallback):`,
          reply_markup: { inline_keyboard: [[{ text: "📸 Sirf IG Retry", callback_data: `pub:${id}:ig_only` }]] },
        });
        return;
      }
      const pub = await fetchWithTimeout(`https://graph.facebook.com/${GRAPH_VER}/${igId}/media_publish`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ creation_id: cid, access_token: token }),
      }, 12000);
      const pj = await pub.json();
      if (pub.ok && pj.id) {
        await igPendingRemove(env, cid);
        await tgReply(env.TG_TOKEN, chatId, "✅ Instagram Reel (+ Cover) Published!", false);
      } else {
        await tgApi(env, "sendMessage", {
          chat_id: chatId,
          text: `❌ IG Publish error: ${(pj.error && pj.error.message) || pub.status}\n👇 Neeche '📸 Sirf IG Retry' dabao:`,
          reply_markup: { inline_keyboard: [[{ text: "📸 Sirf IG Retry", callback_data: `pub:${id}:ig_only` }]] },
        });
      }
      return;
    }

    const store = await readGhJson(env, PUB_PATH, {});
    const item = store.data && store.data[id];
    if (!item || (!item.video_url && !item.tg_file_id)) {
      if (msgId) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: msgId, text: "⚠️ Ye publish card purana ho gaya (sirf aakhri 5 videos saved rehte hain)." });
      return;
    }

    if (msgId) {
      await tgApi(env, "editMessageText", { chat_id: chatId, message_id: msgId, text: `⏳ Publishing shuru (${action.toUpperCase()})...\n🎬 ${item.title.slice(0, 70)}` });
    }

    const report = [`📣 Publish Report — ${item.title.slice(0, 65)}`];
    let pendingIgCid = null;

    const doYt = (action === "yt" || action === "all" || action === "yt_pub" || action === "all_pub" || action === "yt_sched" || action === "all_sched");
    const doFb = (action === "meta" || action === "all" || action === "all_pub" || action === "all_sched" || action === "fb_only");
    const doIg = (action === "meta" || action === "all" || action === "all_pub" || action === "all_sched" || action === "ig_only");
    const ytPrivacy = (action === "yt_sched" || action === "all_sched")
      ? "scheduled"
      : ((action === "yt_pub" || action === "all_pub") ? "public" : "unlisted");

    // v4.07 PARALLEL EXECUTION: Run YouTube + Facebook + Instagram simultaneously (~15s total, never hits 30s CF timeout!)
    const ytTask = doYt ? (async () => {
      let ytVideoUrl = item.video_url
        ? (item.tg_file_id ? `${item.video_url}#vg_tg=${item.tg_file_id}` : item.video_url)
        : (item.tg_file_id ? `tgfile://${item.tg_file_id}` : "");
      if (item.cover_tg_file_id) ytVideoUrl += `#vg_th_tg=${item.cover_tg_file_id}`;
      if (item.cover_url) ytVideoUrl += `#vg_th_url=${encodeURIComponent(item.cover_url)}`;
      const ok = await dispatchGH(env, "publish_video.yml", {
        video_url: ytVideoUrl,
        title: item.title,
        description: item.description,
        tags: item.tags,
        mode: item.mode,
        category: item.category,
        privacy: ytPrivacy,
      });
      const privLbl = ytPrivacy === "scheduled" ? "25m Auto-PUBLIC ⏱️" : (ytPrivacy === "public" ? "PUBLIC 🚀" : "Unlisted 🔒");
      return ok
        ? `▶️ YouTube (${privLbl}): Upload shuru ho gaya (~1 min me link yahin aayega!)`
        : `❌ YouTube trigger fail (${LAST_GH_DISPATCH_ERR || "unknown error"}). Agar 401/403 ho to Cloudflare me GH_TOKEN refresh karein.`;
    })() : Promise.resolve(null);

    const fbTask = doFb ? publishFacebookPage(env, item) : Promise.resolve(null);

    const igTask = doIg ? (
      item.mode !== "LONG"
        ? publishInstagramReelAndStory(env, item)
        : Promise.resolve({ ok: true, msg: "ℹ️ Long (16:9) video ke liye Instagram Reels auto-skip kiya gaya." })
    ) : Promise.resolve(null);

    const [ytMsg, fbRes, igRes] = await Promise.all([ytTask, fbTask, igTask]);
    if (ytMsg) report.push(ytMsg);
    if (fbRes) report.push(fbRes.msg);
    if (igRes) {
      report.push(igRes.msg);
      if (igRes.pendingContainer) pendingIgCid = igRes.pendingContainer;
    }

    const retryRows = [];
    if (pendingIgCid) {
      retryRows.push([{ text: "🔄 Complete IG Reel Publish", callback_data: `pub:${id}:igfin:${pendingIgCid}` }]);
    }
    const anyFailed = report.some(line => line.includes("❌") || line.includes("⚠️"));
    if (anyFailed) {
      retryRows.push([
        { text: "🔄 Sab Retry (PUBLIC)", callback_data: `pub:${id}:all_pub` },
        { text: "▶️ YT PUBLIC Retry", callback_data: `pub:${id}:yt_pub` },
      ]);
      retryRows.push([
        { text: "📸 Sirf IG Retry", callback_data: `pub:${id}:ig_only` },
        { text: "📱 FB + IG Retry", callback_data: `pub:${id}:meta` },
      ]);
      retryRows.push([
        { text: "📋 Full Publish Menu", callback_data: `pub:${id}:card` },
      ]);
    }
    const replyMarkup = retryRows.length ? { inline_keyboard: retryRows } : undefined;
    if (msgId) {
      await tgApi(env, "editMessageText", { chat_id: chatId, message_id: msgId, text: report.join("\n\n").slice(0, 3950), reply_markup: replyMarkup });
    } else {
      await tgApi(env, "sendMessage", { chat_id: chatId, text: report.join("\n\n").slice(0, 3950), reply_markup: replyMarkup });
    }
  } catch (err) {
    const em = `❌ Auto-Publish error: ${String(err).slice(0, 220)}`;
    if (msgId) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: msgId, text: em });
    else if (chatId) await tgReply(env.TG_TOKEN, chatId, em, false);
  }
}


// =========================================================================
// v4.02: INSTANT /log DOWNLOADABLE FILE SYSTEM + /vfilter REVERSIBLE TOGGLE
// =========================================================================
const LAST_LOG_PATH = "seekha/last_run_log.json";
const SETTINGS_PATH = "seekha/aapki_settings.json";

async function registerRunLog(env, payload) {
  const cur = await readGhJson(env, LAST_LOG_PATH, {});
  const entry = {
    ts: Date.now(),
    title: String(payload.title || "Latest Video").slice(0, 120),
    mode: String(payload.mode || "SHORT").toUpperCase(),
    status: String(payload.status || "done"),
    elapsed: String(payload.elapsed || ""),
    log_url: String(payload.log_url || ""),
    log_file_id: String(payload.log_file_id || ""),
    vrep_file_id: String(payload.vrep_file_id || ""),
    tail: String(payload.tail || "").slice(-1800),
  };
  await writeGhJson(env, LAST_LOG_PATH, entry, cur.sha, `save last run log (${entry.mode})`);
}

async function sendLatestLogFiles(env, chatId) {
  const cur = await readGhJson(env, LAST_LOG_PATH, null);
  const info = cur && cur.data && typeof cur.data === "object" ? cur.data : null;
  let sentDoc = false;

  if (info && (info.log_file_id || info.log_url || info.vrep_file_id)) {
    const cap = `📋 Last Video Log (${info.mode || "SHORT"} • ${info.status || "done"}${info.elapsed ? " • " + info.elapsed : ""})\n🎬 ${(info.title || "").slice(0, 90)}\n\n👉 Ye file seedha Gemini ko forward kar do!`;
    if (info.log_file_id) {
      const r = await tgApi(env, "sendDocument", { chat_id: chatId, document: info.log_file_id, caption: cap.slice(0, 950) });
      if (r && r.ok) sentDoc = true;
    }
    if (!sentDoc && info.log_url) {
      const r = await tgApi(env, "sendDocument", { chat_id: chatId, document: info.log_url, caption: cap.slice(0, 950) });
      if (r && r.ok) sentDoc = true;
    }
    if (info.vrep_file_id) {
      await tgApi(env, "sendDocument", {
        chat_id: chatId,
        document: info.vrep_file_id,
        caption: `🧾 Visual Report — ${(info.title || "").slice(0, 80)}`,
      });
    }
    if (!sentDoc && info.tail) {
      await tgReply(env.TG_TOKEN, chatId, `📋 Last Video Log Tail (${info.title || ""}):\n\n${info.tail.slice(-3200)}`, false);
      sentDoc = true;
    }
  }

  if (!sentDoc) {
    const summary = await getRunsSummary(env);
    await tgReply(
      env.TG_TOKEN,
      chatId,
      `ℹ️ Abhi koi naya v4.02 video log saved nahi hai (agli video bante hi /log par seedha downloadable .txt file aayegi).\n\n${summary}`,
      true
    );
  }
}

async function getVfilterEnabled(env) {
  const cur = await readGhJson(env, SETTINGS_PATH, []);
  const arr = Array.isArray(cur.data) ? cur.data : [];
  return { enabled: !arr.includes("vfilter_off"), arr, sha: cur.sha };
}

async function setVfilterState(env, chatId, enable) {
  const st = await getVfilterEnabled(env);
  const next = st.arr.filter(x => x !== "vfilter_off");
  if (!enable) next.push("vfilter_off");
  await writeGhJson(env, SETTINGS_PATH, next, st.sha, `vfilter ${enable ? "on" : "off"}`);
  const msg = enable
    ? "✅ Visual Quality Filter ON kar diya!\nBlurry / low-res / ganda visuals ab auto-reject honge.\n(Voice fix, Copyright Shield aur /log 100% active hain.)"
    : "↩️ Visual Quality Filter OFF kar diya (Purana v4.0 Visual Mode wapas)!\n✅ Aapka Voice fix, Copyright Screenshot Shield aur /log system 100% SAFE & ACTIVE hain.";
  await tgReply(env.TG_TOKEN, chatId, msg, true);
}

async function showVfilterMenu(env, chatId) {
  const st = await getVfilterEnabled(env);
  await tgApi(env, "sendMessage", {
    chat_id: chatId,
    text: `🎨 Visual Quality Filter abhi: ${st.enabled ? "✅ ON (Blurry/Low-res reject)" : "↩️ OFF (Purana Visual Mode)"}\n\nNote: Isko OFF karne par sirf visual filter purana hota hai — Voice fix, Copyright Shield aur /log bilkul nahi hatenge!`,
    reply_markup: {
      inline_keyboard: [[
        { text: "✅ Filter ON", callback_data: "vf:on" },
        { text: "↩️ Filter OFF (Purana Mode)", callback_data: "vf:off" },
      ]],
    },
  });
}

async function handleVfilterCallback(env, cq) {
  const chatId = String(cq.message && cq.message.chat ? cq.message.chat.id : "");
  await tgApi(env, "answerCallbackQuery", { callback_query_id: cq.id });
  if (!isAllowedChat(env, chatId)) return;
  const enable = cq.data === "vf:on";
  await setVfilterState(env, chatId, enable);
}

// v4.30: /vmode AI CINEMATIC DOCUMENTARY MODE (DEFAULT ON) vs STOCK SEARCH SWITCH
async function getVmodeAiEnabled(env) {
  const cur = await readGhJson(env, SETTINGS_PATH, []);
  const arr = Array.isArray(cur.data) ? cur.data : [];
  // Default ON unless user explicitly selected Purana Stock Mode ("vmode_stock")
  return { enabled: !arr.includes("vmode_stock"), arr, sha: cur.sha };
}

async function setVmodeState(env, chatId, enableAi) {
  const st = await getVmodeAiEnabled(env);
  const next = st.arr.filter(x => x !== "vmode_ai" && x !== "vmode_stock");
  if (enableAi) next.push("vmode_ai");
  else next.push("vmode_stock");
  await writeGhJson(env, SETTINGS_PATH, next, st.sha, `vmode ${enableAi ? "ai" : "stock"}`);
  const msg = enableAi
    ? "🎬 Visual Mode: AI CINEMATIC DOCUMENTARY ON ⭐ (Default)\n\nAb har video mein automatic ultra-realistic 35mm AI scenes + fast 2-2.5s cuts + 30fps AI Explainer + real Wikimedia portraits (celebrities ke liye) banenge!\n(Stock mode chahiye ho toh kabhi bhi /vmode stock dabaein.)"
    : "🔎 Visual Mode: PURANA STOCK SEARCH ON\n\nAb Pixabay + YouTube + Wikimedia stock search chalega (AI fallback backup ke saath).\n(Wapas AI Cinematic Mode ke liye kabhi bhi /vmode ai dabaein.)";
  await tgReply(env.TG_TOKEN, chatId, msg, true);
}

async function showVmodeMenu(env, chatId) {
  const st = await getVmodeAiEnabled(env);
  await tgApi(env, "sendMessage", {
    chat_id: chatId,
    text: `🎬 Visual Mode abhi: ${st.enabled ? "✨ AI CINEMATIC DOCUMENTARY (Default ON ⭐)" : "🔎 PURANA STOCK SEARCH (Pixabay + YouTube)"}\n\nKaunsa mode chalu rakhna hai?`,
    reply_markup: {
      inline_keyboard: [[
        { text: "✨ AI Cinematic Mode (Default ⭐)", callback_data: "vm:ai" },
        { text: "🔎 Purana Stock Mode", callback_data: "vm:stock" },
      ]],
    },
  });
}

async function handleVmodeCallback(env, cq) {
  const chatId = String(cq.message && cq.message.chat ? cq.message.chat.id : "");
  await tgApi(env, "answerCallbackQuery", { callback_query_id: cq.id });
  if (!isAllowedChat(env, chatId)) return;
  const enableAi = cq.data === "vm:ai";
  await setVmodeState(env, chatId, enableAi);
}


// =========================================================================
// v4.05: 1-TAP RE-UPLOAD / RE-PUBLISH VAULT (/republish, /publish, Video Forward)
// =========================================================================
function buildPublishKeyboard(id, isLong) {
  return isLong ? {
    inline_keyboard: [
      [{ text: "📅 Auto-Schedule (agla khaali slot ⭐)", callback_data: `pub:${id}:auto_sched` }],
      [{ text: "⏱️ YT 25m Auto-Public + FB Page (Turant)", callback_data: `pub:${id}:all_sched` }],
      [{ text: "🚀 YT Instant PUBLIC + FB Page", callback_data: `pub:${id}:all_pub` }],
      [{ text: "⏱️ YT 25m Auto-Public", callback_data: `pub:${id}:yt_sched` }, { text: "🔒 YT Unlisted", callback_data: `pub:${id}:yt` }],
      [{ text: "🔄 Change Karo (Same Category Naya Video)", callback_data: `pub:${id}:regen` }],
      [{ text: "📱 Sirf Facebook Page", callback_data: `pub:${id}:meta` }, { text: "❌ Skip", callback_data: `pub:${id}:skip` }],
    ],
  } : {
    inline_keyboard: [
      [{ text: "📅 Auto-Schedule (agla khaali slot ⭐)", callback_data: `pub:${id}:auto_sched` }],
      [{ text: "⏱️ Sab Par (YT 25m Auto-Public + FB + IG ⭐)", callback_data: `pub:${id}:all_sched` }],
      [{ text: "🚀 Sab Par Instant PUBLIC (YT + FB + IG)", callback_data: `pub:${id}:all_pub` }],
      [{ text: "⏱️ YT 25m Auto-Public", callback_data: `pub:${id}:yt_sched` }, { text: "🔒 YT Unlisted", callback_data: `pub:${id}:yt` }],
      [{ text: "📱 Sirf FB + IG", callback_data: `pub:${id}:meta` }, { text: "📸 Sirf IG", callback_data: `pub:${id}:ig_only` }],
      [{ text: "🔄 Change Karo (Same Category Naya Video)", callback_data: `pub:${id}:regen` }],
      [{ text: "❌ Skip", callback_data: `pub:${id}:skip` }],
    ],
  };
}

async function sendPublishCardForItem(env, chatId, item) {
  const isLong = String(item.mode || "SHORT").toUpperCase() === "LONG";
  const hasAssets = (item.cover_tg_file_id || item.cover_url ? "🖼️ Cover ✓ " : "") +
    (item.story_tg_file_id || item.story_url ? "✨ Story ✓" : "");
  const cardText =
    `🚀 Auto-Publish Ready! (${isLong ? "LONG 16:9" : "SHORT 9:16"})\n\n` +
    `🎬 Title: ${String(item.title || "The Viral Gyaan").slice(0, 95)}\n` +
    (hasAssets ? `🎨 Assets: ${hasAssets.trim()}\n` : "") +
    `📝 Desc: ${String(item.description || "").slice(0, 240)}\n\n` +
    `👇 Kahan aur kaise publish karun?`;
  await tgApi(env, "sendMessage", {
    chat_id: chatId,
    text: cardText.slice(0, 3900),
    reply_markup: buildPublishKeyboard(item.id, isLong),
  });
}

async function showRepublishVault(env, chatId) {
  const cur = await readGhJson(env, PUB_PATH, {});
  const store = (cur.data && typeof cur.data === "object") ? cur.data : {};
  const list = Object.values(store).sort((a, b) => (b.ts || 0) - (a.ts || 0)).slice(0, 10);
  if (!list.length) {
    await tgReply(env.TG_TOKEN, chatId, "ℹ️ Abhi vault me koi saved video nahi hai. Nayi video banne ke baad ya koi purani video forward karke publish kar sakte ho!", true);
    return;
  }
  const kb = {
    inline_keyboard: list.map((it, idx) => [{
      text: `${idx + 1}. [${it.mode === "LONG" ? "LONG" : "SHORT"}] ${String(it.title || "Video").slice(0, 42)}`,
      callback_data: `pub:${it.id}:card`,
    }]),
  };
  await tgApi(env, "sendMessage", {
    chat_id: chatId,
    text: `📂 Saved Videos Vault (Aakhri ${list.length} videos — Cover, Story aur Caption ke saath!)\n\n👇 Jis video ko dobara YouTube / FB / IG par upload karna hai uspe tap karo:`,
    reply_markup: kb,
  });
}

async function handleManualPublishUrl(env, chatId, rawArgs) {
  const parts = rawArgs.split("|").map(s => s.trim()).filter(Boolean);
  let mode = "SHORT";
  if (parts[0] && /^(LONG|SHORT)$/i.test(parts[0])) {
    mode = parts.shift().toUpperCase();
  }
  const url = parts[0] || "";
  const title = parts[1] || "The Viral Gyaan";
  if (!/^https?:\/\/\S+/i.test(url)) {
    await tgReply(
      env.TG_TOKEN,
      chatId,
      "⚠️ Sahi format:\n/publish https://files.catbox.moe/xxxxx.mp4 | Aapka Video Title\n\n(Long 16:9 video ke liye: /publish LONG | https://... | Title)",
      false
    );
    return;
  }
  await registerPublishCard(env, {
    chat_id: chatId,
    mode,
    category: "general",
    video_url: url,
    title,
    description: `${title}\n\n#TheViralGyaan ${mode === "SHORT" ? "#shorts #facts #viral" : "#hindifacts"}`,
    ig_caption: `${title}\n\n#TheViralGyaan #reels #facts`,
    tags: "TheViralGyaan, facts, hindi, viral",
  });
}

async function handleForwardedVideoPublish(env, chatId, videoObj, caption) {
  const sizeMb = (Number(videoObj.file_size || 0) / (1024 * 1024));
  const title = (caption || "").split("\n")[0].replace(/^✅\s*\[(SHORT|LONG)\]\s*/i, "").trim().slice(0, 95) || "The Viral Gyaan";
  const isLong = Number(videoObj.width || 0) > Number(videoObj.height || 0);
  const mode = isLong ? "LONG" : "SHORT";

  if (sizeMb > 19.8) {
    await tgReply(
      env.TG_TOKEN,
      chatId,
      `⚠️ Ye purani video ${sizeMb.toFixed(1)} MB ki hai (Telegram Bot 20 MB se badi forwarded file download nahi kar sakta).\n\n✅ 10-Second Tarika:\n1) Phone browser me catbox.moe khol kar ye video upload karo\n2) Mila hua link yahan bhejo:\n/publish <link> | ${title}\n\n(Note: Ab se banne wali har nayi video me /republish par 1-tap direct retry chalega — chahe 100 MB ki ho!)`,
      false
    );
    return;
  }

  await registerPublishCard(env, {
    chat_id: chatId,
    mode,
    category: "general",
    tg_file_id: videoObj.file_id,
    video_url: "",
    title,
    description: `${title}\n\n#TheViralGyaan ${mode === "SHORT" ? "#shorts #facts #viral" : "#hindifacts"}`,
    ig_caption: `${title}\n\n#TheViralGyaan #reels #facts`,
    tags: "TheViralGyaan, facts, hindi, viral",
  });
}


// =========================================================================
// v4.10: AUTO-PILOT VIRAL PLANNER (/planner) + WINNER-LOCK + AUTO-PIVOT + CRON
// =========================================================================
const PLANNER_PATH = "seekha/planner_stats.json";

function computePlannerInsights(data) {
  const entries = Array.isArray(data && data.entries) ? data.entries : [];
  const byCat = {};
  for (const e of entries) {
    const c = e.cat || "facts";
    if (!byCat[c]) byCat[c] = [];
    byCat[c].push(Number(e.views || 0));
  }
  const catStats = {};
  let allViews = [];
  for (const [c, arr] of Object.entries(byCat)) {
    const avg = arr.reduce((a, b) => a + b, 0) / Math.max(1, arr.length);
    const recent3 = arr.slice(-3);
    const recAvg = recent3.reduce((a, b) => a + b, 0) / Math.max(1, recent3.length);
    const peak = Math.max(...arr);
    catStats[c] = { count: arr.length, avg: Math.round(avg), recAvg: Math.round(recAvg), peak };
    allViews = allViews.concat(arr);
  }
  const overallAvg = allViews.length ? Math.round(allViews.reduce((a, b) => a + b, 0) / allViews.length) : 0;

  let winner = (data && data.manualLock) || "";
  if (!winner && overallAvg > 0) {
    const ranked = Object.entries(catStats).sort((a, b) => b[1].avg - a[1].avg);
    if (ranked.length && ranked[0][1].avg >= overallAvg * 1.8 && ranked[0][1].count >= 2) {
      winner = ranked[0][0];
    }
  }

  let pivotAlert = "";
  if (winner && catStats[winner] && catStats[winner].count >= 3) {
    const st = catStats[winner];
    if (st.avg > 0 && st.recAvg <= st.avg * 0.60) {
      const nextBest = Object.entries(catStats)
        .filter(([c]) => c !== winner)
        .sort((a, b) => b[1].recAvg - a[1].recAvg)[0];
      const nextLbl = nextBest ? (TREND_CATEGORIES[nextBest[0]]?.label || nextBest[0]) : "📱 Tech & Gadgets / 💼 Business";
      pivotAlert = `🚨 AUTO-PIVOT ALERT: "${TREND_CATEGORIES[winner]?.label || winner}" ke aakhri 3 videos ke views 40%+ gir gaye (avg ${st.avg} -> recent ${st.recAvg})!\n👉 Agli best category try karo: ${nextLbl}`;
    }
  }

  return { winner, overallAvg, catStats, pivotAlert, total: entries.length };
}

async function handlePlannerCommand(env, chatId, rawText) {
  const parts = rawText.trim().split(/\s+/);
  const sub = (parts[1] || "").toLowerCase();
  const cur = await readGhJson(env, PLANNER_PATH, { entries: [], manualLock: "" });
  const data = (cur.data && typeof cur.data === "object") ? { entries: cur.data.entries || [], manualLock: cur.data.manualLock || "" } : { entries: [], manualLock: "" };

  if (sub === "log" && parts.length >= 5) {
    const cat = parts[2].toLowerCase();
    const plat = parts[3].toLowerCase();
    const views = Math.max(0, parseInt(parts[4], 10) || 0);
    if (!TREND_CATEGORIES[cat]) {
      await tgReply(env.TG_TOKEN, chatId, "⚠️ Valid categories: facts, tech, movies, updates, business", false);
      return;
    }
    data.entries.push({ ts: Date.now(), cat, plat, views });
    data.entries = data.entries.slice(-120);
    await writeGhJson(env, PLANNER_PATH, data, cur.sha, `planner log ${cat} ${plat} ${views}`);
    const ins = computePlannerInsights(data);
    let msg = `✅ Logged: ${TREND_CATEGORIES[cat].label} (${plat}) = ${views} views!\n`;
    if (ins.winner) msg += `🏆 Active Winner Category: ${TREND_CATEGORIES[ins.winner]?.label || ins.winner} (70-80% daily focus)\n`;
    if (ins.pivotAlert) msg += `\n${ins.pivotAlert}`;
    await tgReply(env.TG_TOKEN, chatId, msg, true);
    return;
  }

  if (sub === "lock" && parts[2]) {
    const cat = parts[2].toLowerCase();
    if (!TREND_CATEGORIES[cat]) {
      await tgReply(env.TG_TOKEN, chatId, "⚠️ Valid categories: facts, tech, movies, updates, business", false);
      return;
    }
    data.manualLock = cat;
    await writeGhJson(env, PLANNER_PATH, data, cur.sha, `planner lock ${cat}`);
    await tgReply(env.TG_TOKEN, chatId, `🏆 Winner Category manually locked: ${TREND_CATEGORIES[cat].label}\nAb daily 9 AM Shorts me 70-80% topics isi category par aayenge!`, true);
    return;
  }

  if (sub === "unlock") {
    data.manualLock = "";
    await writeGhJson(env, PLANNER_PATH, data, cur.sha, "planner unlock");
    await tgReply(env.TG_TOKEN, chatId, "🔓 Manual Winner Lock hata diya — ab auto 2x+ Winner detection chalu hai!", true);
    return;
  }

  const ins = computePlannerInsights(data);
  const lines = [
    "📈 VIRAL GYAAN AUTO-PILOT PLANNER (v4.10)",
    `🏆 Active Winner: ${ins.winner ? (TREND_CATEGORIES[ins.winner]?.label || ins.winner) : "Auto-detecting (abhi 🧠 Facts & Science default)"}`,
    `📊 Tracked Videos: ${ins.total} | Overall Avg: ${ins.overallAvg} views`,
    "",
  ];
  for (const [c, st] of Object.entries(ins.catStats)) {
    lines.push(`• ${TREND_CATEGORIES[c]?.label || c}: avg ${st.avg} (last 3: ${st.recAvg}, peak: ${st.peak}, n=${st.count})`);
  }
  if (!ins.total) {
    lines.push("ℹ️ Views log karne ka 1-line format:\n/planner log facts yt_short 1200\n/planner log tech ig 450");
  }
  if (ins.pivotAlert) {
    lines.push("", ins.pivotAlert);
  }
  lines.push("", "⏰ Auto Schedule (Cloudflare Cron): Daily 9 AM IST (5 Shorts) • Tue/Thu/Sun 5 PM IST (5 Long 5-6m)");

  const apCur = await readGhJson(env, AUTOPILOT_6DAY_PATH, { enabled: true, date: "", done_slots: [], part_counts: {} });
  const apSt = apCur.data || { enabled: true };
  const ap2s = (await ap2Read(env)).ap;
  const rqCur = await readGhJson(env, RENDER_QUEUE_PATH, []);
  const rqLen = Array.isArray(rqCur.data) ? rqCur.data.length : 0;
  lines.push(
    "",
    `🤖 Auto-Pilot v2 (3/din, approval ke saath): ${ap2s.enabled ? "✅ ON" : "⏸️ OFF"} — /autopilot • /timing`,
    `⏳ Sequential Queue: ${rqLen} waiting (Strict 1-at-a-time ✓)`,
    `🏆 Viral Sub-Type Winner (20d): ${apSt.viral_winner || "Auto-testing (crime/animals/science)"}`
  );
  const kb = {
    inline_keyboard: [
      [{ text: ap2s.enabled ? "⏸️ Auto-Pilot (3/din) BAND Karo" : "✅ Auto-Pilot (3/din) CHALU Karo", callback_data: "pl:auto6" }],
      [{ text: "⚡ Abhi 1 Auto Video Banao", callback_data: "pl:run1" }, { text: "🔄 Sync 20-Day YT Views", callback_data: "pl:sync20" }],
      [{ text: "🏆 Lock Facts/Science", callback_data: "pl:lock:facts" }, { text: "🔓 Auto Mode", callback_data: "pl:unlock" }],
    ],
  };
  await tgApi(env, "sendMessage", { chat_id: chatId, text: lines.join("\n").slice(0, 3900), reply_markup: kb });
}

async function handlePlannerCallback(env, cq) {
  const chatId = String(cq.message && cq.message.chat ? cq.message.chat.id : "");
  await tgApi(env, "answerCallbackQuery", { callback_query_id: cq.id });
  if (!isAllowedChat(env, chatId)) return;
  const parts = (cq.data || "").split(":");
  const act = parts[1] || "";
  if (act === "shorts") {
    await runAutoPilotCron(env, "30 3 * * *", chatId);
    return;
  }
  if (act === "long") {
    await runAutoPilotCron(env, "30 11 * * 0,2,4", chatId);
    return;
  }
  if (act === "lock" && parts[2]) {
    await handlePlannerCommand(env, chatId, `/planner lock ${parts[2]}`);
    return;
  }
  if (act === "unlock") {
    await handlePlannerCommand(env, chatId, "/planner unlock");
    return;
  }
  if (act === "auto6") {
    const a2 = await ap2Read(env);
    await handleAutopilotCommand(env, chatId, a2.ap.enabled ? "/autopilot off" : "/autopilot on");
    return;
  }
  if (act === "auto6_old") {
    const cur = await readGhJson(env, AUTOPILOT_6DAY_PATH, { enabled: true, date: "", done_slots: [], part_counts: {} });
    const st = cur.data || { enabled: true, date: "", done_slots: [], part_counts: {} };
    st.enabled = !st.enabled;
    await writeGhJson(env, AUTOPILOT_6DAY_PATH, st, cur.sha, "toggle 6/day autopilot");
    await tgReply(env.TG_TOKEN, chatId, st.enabled
      ? "✅ 6/Day Auto-Pilot CHALU! Ab roz 9:30 AM, 12:00 PM, 2:30 PM, 5:00 PM, 7:30 PM, 9:30 PM IST se 30 min pehle apne aap video bankar Telegram par aayegi!"
      : "⏸️ 6/Day Auto-Pilot BAND kar diya gaya.", true);
    return;
  }
  if (act === "sync20") {
    const res = await syncYouTubeViews20Day(env);
    await tgReply(env.TG_TOKEN, chatId, res, true);
    return;
  }
  if (act === "run1") {
    await tgReply(env.TG_TOKEN, chatId, "⚡ Auto-Pilot abhi 1 best trending video khud select karke shuru kar raha hai...", false);
    await triggerSingleAutoPilotSlot(env, chatId, { label: "Manual Now", kind: "fact", cat: "facts" }, true);
  }
}

async function runAutoPilotCron(env, cronExpr, overrideChatId = "") {
  const chatId = String(overrideChatId || env.ALLOWED_CHAT_ID || "").trim();
  if (!chatId || !env.TG_TOKEN) return;
  const cur = await readGhJson(env, PLANNER_PATH, { entries: [], manualLock: "" });
  const ins = computePlannerInsights(cur.data || {});
  const isLongCron = String(cronExpr || "").includes("11") || String(cronExpr || "").toLowerCase().includes("long");
  const targetCat = isLongCron ? "mix" : (ins.winner || "facts");

  if (ins.pivotAlert) {
    await tgReply(env.TG_TOKEN, chatId, ins.pivotAlert, false);
  }
  const intro = isLongCron
    ? "🎬 AUTO-PILOT LONG VIDEO RADAR (5–6 min, 16:9 — Tue/Thu/Sun 5 PM IST)\nAaj ke Top 5 Viral Documentary Topics nikaal raha hoon..."
    : `🌅 GOOD MORNING! DAILY AUTO-PILOT SHORTS RADAR (9:00 AM IST)\n🏆 Focus Category: ${TREND_CATEGORIES[targetCat]?.label || targetCat}`;
  await tgReply(env.TG_TOKEN, chatId, intro, false);
  await runTrendsForCategory(env, chatId, targetCat, true, null, isLongCron ? "LONG" : "SHORT");
}


// =========================================================================
// v4.34: SMART 3-VIDEOS/DAY AUTO-SCHEDULER (9:00 AM, 1:30 PM, 7:00 PM IST)
// =========================================================================
const SCHED_PUB_PATH = "seekha/publish_schedule.json";
const IST_OFFSET_MS = 5.5 * 3600 * 1000;
// v9.11: 6-Slot Daily Schedule (4 Fact Reels + 2 Morning/Evening Long Videos, all 15-min cron aligned!)
let DAILY_SLOTS_IST = [
  { h: 8,  m: 30, label: "8:30 AM IST",  kind: "fact", mode: "LONG",  cat: "science" },
  { h: 10, m: 30, label: "10:30 AM IST", kind: "fact", mode: "SHORT", cat: "facts" },
  { h: 13, m: 30, label: "1:30 PM IST",  kind: "fact", mode: "SHORT", cat: "business" },
  { h: 16, m: 30, label: "4:30 PM IST",  kind: "fact", mode: "SHORT", cat: "tech" },
  { h: 18, m: 30, label: "6:30 PM IST",  kind: "fact", mode: "LONG",  cat: "history" },
  { h: 21, m: 0,  label: "9:00 PM IST",  kind: "fact", mode: "SHORT", cat: "general" },
];

function findNextFreeIstSlot(existingPending, nowMs = Date.now(), wantMode = "") {
  const taken = new Set(existingPending.map(x => Number(x.slot_utc_ms || 0)));
  const minAllowed = nowMs + 15 * 60 * 1000;
  const istNow = new Date(nowMs + IST_OFFSET_MS);
  const baseYear = istNow.getUTCFullYear();
  const baseMonth = istNow.getUTCMonth();
  const baseDay = istNow.getUTCDate();
  const days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

  for (let dOff = 0; dOff < 45; dOff++) {
    for (const sl of DAILY_SLOTS_IST) {
      if (wantMode && sl.mode && sl.mode !== wantMode) continue;
      const slotIstWallMs = Date.UTC(baseYear, baseMonth, baseDay + dOff, sl.h, sl.m, 0, 0);
      const slotUtcMs = slotIstWallMs - IST_OFFSET_MS;
      if (slotUtcMs < minAllowed) continue;
      let clash = false;
      for (const tk of taken) {
        if (Math.abs(tk - slotUtcMs) < 10 * 60 * 1000) { clash = true; break; }
      }
      if (!clash) {
        const dt = new Date(slotIstWallMs);
        const dayStr = `${days[dt.getUTCDay()]}, ${dt.getUTCDate()} ${months[dt.getUTCMonth()]} — ${sl.label}`;
        return { slot_utc_ms: slotUtcMs, slot_ist: dayStr };
      }
    }
  }
  const fb = nowMs + 24 * 3600 * 1000;
  return { slot_utc_ms: fb, slot_ist: "Tomorrow 9:00 AM IST" };
}

async function scheduleVideoAuto(env, chatId, msgId, id) {
  const store = await readGhJson(env, PUB_PATH, {});
  const item = store.data && store.data[id];
  if (!item || (!item.video_url && !item.tg_file_id)) {
    if (msgId) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: msgId, text: "⚠️ Ye publish card purana ho gaya — /republish se dobara kholein." });
    return;
  }
  const qCur = await readGhJson(env, SCHED_PUB_PATH, []);
  const queue = Array.isArray(qCur.data) ? qCur.data : [];
  const pending = queue.filter(x => x && x.status === "pending");
  const already = pending.find(x => x.id === id);
  if (already) {
    if (msgId) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: msgId, text: `📅 Ye video pehle se scheduled hai!\n⏰ ${already.slot_ist}\n🎬 ${String(item.title || "").slice(0, 75)}` });
    return;
  }
  const wantMode = String(item.mode || "SHORT").toUpperCase();
  const slot = findNextFreeIstSlot(pending, Date.now(), wantMode);
  const entry = {
    id: item.id,
    title: String(item.title || "The Viral Gyaan").slice(0, 100),
    description: String(item.description || "").slice(0, 2000),
    tags: item.tags || "",
    mode: item.mode || "SHORT",
    category: item.category || "general",
    video_url: item.video_url || "",
    tg_file_id: item.tg_file_id || "",
    cover_tg_file_id: item.cover_tg_file_id || "",
    cover_url: item.cover_url || "",
    story_tg_file_id: item.story_tg_file_id || "",
    story_url: item.story_url || "",
    slot_utc_ms: slot.slot_utc_ms,
    slot_ist: slot.slot_ist,
    status: "pending",
    queued_at: Date.now(),
  };
  const nextQ = [...queue.filter(x => x && (x.status === "pending" || (Date.now() - Number(x.done_at || 0)) < 7 * 86400000)), entry];
  await writeGhJson(env, SCHED_PUB_PATH, nextQ, qCur.sha, `schedule ${item.id} at ${slot.slot_ist}`);
  const isLong = String(entry.mode).toUpperCase() === "LONG";
  const plats = isLong ? "YouTube + Facebook Page" : "YouTube + Facebook Page + Instagram";
  const pos = pending.length + 1;
  const txt =
    `✅ Smart Auto-Schedule Set! (#${pos} in queue)\n\n` +
    `🎬 ${entry.title}\n` +
    `⏰ Publish Time: ${slot.slot_ist}\n` +
    `📣 Platforms: ${plats}\n\n` +
    `(Roz: 4 Fact Reels + 2 Morning/Evening Long — poora 30-din schedule: /schedule)`;
  if (msgId) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: msgId, text: txt });
  else await tgReply(env.TG_TOKEN, chatId, txt, true);
}

async function showScheduleQueue(env, chatId) {
  const qCur = await readGhJson(env, SCHED_PUB_PATH, []);
  const queue = Array.isArray(qCur.data) ? qCur.data : [];
  const pending = queue.filter(x => x && x.status === "pending").sort((a, b) => Number(a.slot_utc_ms) - Number(b.slot_utc_ms));
  if (!pending.length) {
    await tgReply(env.TG_TOKEN, chatId, "📅 Abhi koi video schedule queue mein nahi hai.\n\nKisi bhi ready video par '📅 Auto-Schedule (agla khaali slot ⭐)' dabaein — roz 9:30 AM, 12:00 PM, 2:30 PM, 5:00 PM, 7:30 PM aur 9:30 PM IST par apne aap publish hoti jayegi!", true);
    return;
  }
  const lines = [`📅 Scheduled Videos Queue (${pending.length} pending — 3/Day IST):`, ""];
  const kb = [];
  for (let i = 0; i < Math.min(12, pending.length); i++) {
    const it = pending[i];
    const badge = String(it.mode || "SHORT").toUpperCase() === "LONG" ? "📺" : "📱";
    lines.push(`${i + 1}. ${badge} ${it.slot_ist}\n   🎬 ${String(it.title || "").slice(0, 62)}`);
    if (i < 6) kb.push([{ text: `❌ Cancel #${i + 1} (${String(it.slot_ist).slice(0, 18)})`, callback_data: `scancel:${it.id}` }]);
  }
  await tgApi(env, "sendMessage", {
    chat_id: chatId,
    text: lines.join("\n").slice(0, 3900),
    reply_markup: { inline_keyboard: kb },
  });
}

async function handleScheduleCancel(env, cq) {
  const chatId = String(cq.message && cq.message.chat ? cq.message.chat.id : "");
  const msgId = cq.message ? cq.message.message_id : null;
  await tgApi(env, "answerCallbackQuery", { callback_query_id: cq.id });
  if (!isAllowedChat(env, chatId)) return;
  const targetId = String(cq.data || "").replace("scancel:", "").trim();
  const qCur = await readGhJson(env, SCHED_PUB_PATH, []);
  const queue = Array.isArray(qCur.data) ? qCur.data : [];
  const nextQ = queue.filter(x => !(x && x.id === targetId && x.status === "pending"));
  await writeGhJson(env, SCHED_PUB_PATH, nextQ, qCur.sha, `cancel scheduled ${targetId}`);
  if (msgId) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: msgId, text: "🗑️ Scheduled video queue se hata di gayi. (/schedule se updated list dekhein)" });
}

async function runScheduledPublishes(env) {
  try {
    const qCur = await readGhJson(env, SCHED_PUB_PATH, []);
    const queue = Array.isArray(qCur.data) ? qCur.data : [];
    const nowMs = Date.now();
    // v6.3: SAARE due items (pehle har 15-min cron me sirf 1)
    // pehle sab due ko "done" likh do (taaki timeout/dobara cron pe 2 baar publish na ho), phir publish
    const dueList = [];
    for (let k = 0; k < queue.length; k++) {
      const x = queue[k];
      if (x && x.status === "pending" && Number(x.slot_utc_ms || 0) <= nowMs + 2 * 60 * 1000) {
        dueList.push({ ...x });
        queue[k] = { ...x, status: "done", done_at: Date.now() };
      }
    }
    if (!dueList.length) return;
    APX_BUSY_CRON = true;   // v7.11: is cron me publish hua -> naya render agle cron me (50-subrequest limit)
    await writeGhJson(env, SCHED_PUB_PATH, queue, qCur.sha, `publishing ${dueList.length} scheduled item(s)`);
    for (const item of dueList) {
      const isLong = String(item.mode || "SHORT").toUpperCase() === "LONG";
      let ytVideoUrl = item.video_url
        ? (item.tg_file_id ? `${item.video_url}#vg_tg=${item.tg_file_id}` : item.video_url)
        : (item.tg_file_id ? `tgfile://${item.tg_file_id}` : "");
      if (item.cover_tg_file_id) ytVideoUrl += `#vg_th_tg=${item.cover_tg_file_id}`;
      if (item.cover_url) ytVideoUrl += `#vg_th_url=${encodeURIComponent(item.cover_url)}`;

      const ytTask = dispatchGH(env, "publish_video.yml", {
        video_url: ytVideoUrl, title: item.title, description: item.description,
        tags: item.tags, mode: item.mode, category: item.category, privacy: "scheduled",
      });
      const fbTask = publishFacebookPage(env, item);   // /fb off hai to kuch nahi karega -> neeche FB kit
      const igTask = !isLong ? publishInstagramReelAndStory(env, item) : Promise.resolve({ ok: true, msg: "ℹ️ Long video: IG skip" });
      const [ytOk, fbRes, igRes] = await Promise.all([ytTask, fbTask, igTask]);

      if (item.ap_key) {
        try { await apxMutate(env, (a) => { if (a.plan[item.ap_key]) a.plan[item.ap_key].status = "published"; else return false; }, `autopilot published ${item.ap_key}`); } catch (e) {}
      }
      if (item.ap_slot) {
        try {
          const a2 = await ap2Read(env);
          if (a2.ap.day && a2.ap.day[item.ap_slot]) { a2.ap.day[item.ap_slot].status = "published"; await ap2Write(env, a2.ap, a2.sha, `autopilot published ${item.ap_slot}`); }
        } catch (e) {}
      }

      const chatId = String(env.ALLOWED_CHAT_ID || env.TG_CHAT_ID || "").trim();
      if (chatId) {
        const msg =
          `⏰ Scheduled Auto-Publish Triggered!\n` +
          `🎬 ${item.title}\n` +
          `🗓️ Slot: ${item.slot_ist}\n` +
          `▶️ YouTube: ${ytOk ? "25m Auto-Public shuru ✓" : "fail"}\n` +
          `${fbRes ? fbRes.msg : ""}\n` +
          `${igRes ? igRes.msg : ""}`.trim();
        await tgReply(env.TG_TOKEN, chatId, msg, true);
        // v7.11: Facebook bot se nahi jaata -> video + caption + hashtags bhejo (khud post karne ke liye)
        if (!fbRes || fbRes.off || !fbRes.ok) await sendFacebookManualKit(env, chatId, item, !isLong && igRes && igRes.ok);
      }
    }
  } catch (e) {
    console.log("runScheduledPublishes err:", e);
  }
}


// ============================================================================
// v5.4: 100% AUTOMATIC "HINDI COUNTDOWN" VIRAL CLIPS ENGINE
//   - Hunts copyright-safe raw organic clips (Animals, Chor/Police, Science, Real Viral)
//   - Direct X/Twitter & Reddit link auto-detect -> 1-tap Hindi Countdown Short
//   - Auto-Hunt Cron: automatically renders 3-4 Shorts/day -> sends to Telegram for 1-tap Approve/Auto-Schedule
// ============================================================================
const VIRAL_CLIP_CATEGORIES = {
  animals: {
    label: "🐾 Animals & Wildlife",
    subs: ["AnimalsBeingGeniuses", "natureismetal", "AnimalsBeingBros", "Damnthatsinteresting"],
    ytQueries: [
      "clever animal caught on camera",
      "wild animal amazing moment",
      "bird steals caught on camera",
      "smart dog cat rescue moment",
    ],
  },
  crime: {
    label: "🚨 Chor / Police / Karma",
    subs: ["InstantKarma", "IdiotsInCars", "Whatcouldgowrong", "Unexpected"],
    ytQueries: [
      "thief caught on cctv instant karma",
      "police chase caught on dashcam",
      "robber fail caught on camera",
      "instant karma caught on camera",
    ],
  },
  science: {
    label: "⚙️ Science & Kaam Kaise Hota Hai",
    subs: ["interestingasfuck", "specializedtools", "oddlysatisfying", "BeAmazed"],
    ytQueries: [
      "amazing factory machine how it works",
      "satisfying engineering tool process",
      "incredible science experiment slow motion",
      "how things are made factory process",
    ],
  },
  news: {
    label: "🔥 Shocking Real Moments",
    subs: ["nextfuckinglevel", "HumansBeingBros", "AbruptChaos", "Unexpected"],
    ytQueries: [
      "unbelievable moment caught on camera",
      "heroic rescue caught on camera",
      "incredible lucky escape caught on camera",
      "amazing real life moment cctv",
    ],
  },
  history: {
    label: "🏛️ Rare & Unbelievable Clips",
    subs: ["Damnthatsinteresting", "BeAmazed", "nextfuckinglevel"],
    ytQueries: [
      "rare historical footage restored",
      "unbelievable old footage caught on film",
      "vintage amazing invention footage",
    ],
  },
};

const VIRAL_CLIP_STATE_PATH = "seekha/viral_clips_state.json";
const VIRAL_CLIP_PENDING_PATH = "seekha/pending_viral_link.json";
const VIRAL_COPYRIGHT_BLOCK_RE = /\b(netflix|disney|marvel|espn|cnn|bbc|fox news|nba|nfl|ufc|wwe|official trailer|music video|podcast|mrbeast|pewdiepie|t-series|sony music|vevo|hbo|amazon prime)\b/i;

function getIstDateKey(nowMs = Date.now()) {
  const ist = new Date(nowMs + 5.5 * 3600e3);
  return ist.toISOString().slice(0, 10);
}

async function readViralClipsState(env) {
  const def = { enabled: true, daily_limit: 3, used_ids: [], today: getIstDateKey(), today_count: 0, last_run_ms: 0, cat_idx: 0 };
  const { data, sha } = await readGhJson(env, VIRAL_CLIP_STATE_PATH, def);
  const st = Object.assign({}, def, data || {});
  if (!Array.isArray(st.used_ids)) st.used_ids = [];
  const todayKey = getIstDateKey();
  if (st.today !== todayKey) {
    st.today = todayKey;
    st.today_count = 0;
  }
  return { st, sha };
}

async function fetchViralClipForCategory(env, catKey, usedIds = []) {
  const catKeys = Object.keys(VIRAL_CLIP_CATEGORIES);
  const resolvedKey = VIRAL_CLIP_CATEGORIES[catKey] ? catKey : catKeys[Math.floor(Math.random() * catKeys.length)];
  const cat = VIRAL_CLIP_CATEGORIES[resolvedKey];
  const usedSet = new Set(usedIds || []);

  // 1) PRIMARY (v6.3.3): YouTube CC BY – sirf HD, pichhle 1 saal ki, sabse zyada VIEWS wali (pehle: relevance, koi bhi purani/SD)
  const ytKey = (env.YOUTUBE_KEY || "").trim();
  if (ytKey && Array.isArray(cat.ytQueries) && cat.ytQueries.length > 0) {
    const shuffled = [...cat.ytQueries].sort(() => Math.random() - 0.5);
    const after = new Date(Date.now() - 365 * 86400000).toISOString();
    const pool = [];
    for (const q of shuffled.slice(0, 2)) {
      try {
        const apiUrl =
          `https://www.googleapis.com/youtube/v3/search?part=snippet&type=video` +
          `&videoLicense=creativeCommon&videoEmbeddable=true&safeSearch=moderate` +   // v6.3.5: 480p bhi chalega (blur check Python me)
          `&publishedAfter=${encodeURIComponent(after)}&maxResults=25&order=viewCount` +
          `&q=${encodeURIComponent(q)}&key=${encodeURIComponent(ytKey)}`;
        const res = await fetchWithTimeout(apiUrl, {}, 9000);
        if (!res.ok) continue;
        const js = await res.json();
        for (const it of (Array.isArray(js && js.items) ? js.items : [])) {
          const vid = it && it.id && it.id.videoId;
          const title = String((it && it.snippet && it.snippet.title) || "").trim();
          if (!vid || usedSet.has("yt_" + vid) || !title || VIRAL_COPYRIGHT_BLOCK_RE.test(title)) continue;
          if (!pool.find(p => p.vid === vid)) pool.push({ vid, title });
        }
      } catch (e) {
        console.log("fetchViralClip YT CC err:", q, e);
      }
    }
    if (pool.length) {
      try {                                          // views + lambai (1 unit)
        const vr = await fetchWithTimeout(`https://www.googleapis.com/youtube/v3/videos?part=statistics,contentDetails` +
          `&id=${pool.slice(0, 50).map(p => p.vid).join(",")}&key=${encodeURIComponent(ytKey)}`, {}, 9000);
        const vj = vr.ok ? await vr.json() : { items: [] };
        const secs = (iso) => { const m = String(iso || "").match(/PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?/); return m ? (+m[1] || 0) * 3600 + (+m[2] || 0) * 60 + (+m[3] || 0) : 0; };
        for (const v of (vj.items || [])) {
          const p = pool.find(x => x.vid === v.id);
          if (p) { p.views = Number((v.statistics || {}).viewCount || 0); p.dur = secs((v.contentDetails || {}).duration); }
        }
      } catch (e) {}
      const good = pool.filter(p => !p.dur || (p.dur >= 8 && p.dur <= 600)).sort((a, b) => (b.views || 0) - (a.views || 0));
      const best = good[0];
      if (best) {
        return {
          id: "yt_" + best.vid,
          title: best.title.slice(0, 140),
          url: `https://www.youtube.com/watch?v=${best.vid}`,
          mediaUrl: `https://www.youtube.com/watch?v=${best.vid}`,
          sub: "YouTube CC BY (1 saal)",
          score: best.views || 1000,
          views: best.views || 0,
          dur: Math.min(55, best.dur || 35),
          catKey: resolvedKey,
          catLabel: cat.label,
        };
      }
    }
  }

  // 2) BACKUP (v5.4.4): PullPush Reddit Public Mirror (never blocked by Reddit's Cloudflare WAF!)
  for (const sub of cat.subs) {
    try {
      const ppUrl = `https://api.pullpush.io/reddit/search/submission/?subreddit=${encodeURIComponent(sub)}&size=25&sort=desc`;
      const res = await fetchWithTimeout(ppUrl, {
        headers: { "User-Agent": "VG-VideoTool/5.4.4", "Accept": "application/json" },
      }, 9000);
      if (res.ok) {
        const js = await res.json();
        const posts = Array.isArray(js && js.data) ? js.data : [];
        for (const p of posts) {
          if (!p || !p.id || usedSet.has(p.id)) continue;
          if (p.over_18 || !p.is_video) continue;
          const rv = p.media && p.media.reddit_video;
          const dur = Number((rv && rv.duration) || 20);
          if (dur < 6 || dur > 90) continue;
          const title = String(p.title || "").trim();
          if (!title || VIRAL_COPYRIGHT_BLOCK_RE.test(title)) continue;
          const link = p.permalink ? `https://www.reddit.com${p.permalink}` : (p.url || "");
          if (!link) continue;
          return {
            id: p.id,
            title: title.slice(0, 140),
            url: link,
            mediaUrl: (rv && rv.fallback_url) ? String(rv.fallback_url).split("?")[0] : link,
            sub,
            score: Number(p.score || 300),
            dur,
            catKey: resolvedKey,
            catLabel: cat.label,
          };
        }
      }
    } catch (e) {
      console.log("fetchViralClip PullPush err:", sub, e);
    }
  }

  // 3) ZERO-FAIL 3RD FALLBACK (v5.4.5): GitHub Actions yt-dlp direct search (0 YouTube API quota, 0 Cloudflare IP block!)
  if (Array.isArray(cat.ytQueries) && cat.ytQueries.length > 0) {
    const qPick = cat.ytQueries[Math.floor(Math.random() * cat.ytQueries.length)];
    return {
      id: "yts_" + Date.now(),
      title: qPick,
      url: `ytsearch1:${qPick} shorts creative commons`,
      mediaUrl: `ytsearch1:${qPick} shorts creative commons`,
      sub: "GitHub yt-dlp Search",
      score: 500,
      dur: 40,
      catKey: resolvedKey,
      catLabel: cat.label,
    };
  }
  return null;
}

async function launchViralClipRender(env, clipUrl, titleHint, catKey, ytViews = null, apTag = "") {
  const safeTitle = String(titleHint || "").replace(/[\r\n]+/g, " ").trim().slice(0, 120);
  const isYt = /youtube\.com|youtu\.be/i.test(String(clipUrl || ""));
  const sc = [
    `VIRAL_CLIP: ${clipUrl}`,
    `CATEGORY: ${catKey || "viral"}`,
    safeTitle ? `TITLE_HINT: ${safeTitle}` : "",
    // v6.3.3: YouTube clip ke saath X bhi dekho – jiske views zyada, wahi (fail ho to doosra)
    (isYt && ytViews !== null) ? `X_ALSO: ${catKey || "news"}` : "",
    (isYt && ytViews !== null) ? `YT_VIEWS: ${Math.max(0, Number(ytViews) || 0)}` : "",
    apTag ? `AP_JOB: ${apTag}` : "",
  ].filter(Boolean).join("\n");
  return await enqueueOrStart(env, [{ script: sc, mode: "SHORT" }]);
}

async function handleViralClipsCommand(env, chatId) {
  const { st } = await readViralClipsState(env);
  const autoBadge = st.enabled ? `🟢 ON (${st.today_count}/${st.daily_limit} aaj)` : "🔴 OFF";
  const txt =
    `🎬 *Hindi Countdown Auto Viral Clips (v6.1)*\n\n` +
    `• Original audio 100% MUTE (Copyright-Safe)\n` +
    `• Gemini Vision clip dekhkar Hindi script + floating PNG popups banata hai\n` +
    `• Locked Charon awaaz + Smart Frame Fit + 1-Tap Approve/Auto-Schedule\n` +
    `• Daily Auto-Hunt: *${autoBadge}*\n\n` +
    `👇 Category chuno ya koi bhi X/Twitter/Reddit video link seedha chat me paste kar do:`;

  await tgApi(env, "sendMessage", {
    chat_id: chatId,
    text: txt,
    parse_mode: "Markdown",
    reply_markup: {
      inline_keyboard: [
        [{ text: "⚡ Auto-Pick Best Viral Clip", callback_data: "vc:pick:auto" }],
        [
          { text: "🐾 Animals / Wildlife", callback_data: "vc:pick:animals" },
          { text: "🚨 Chor / Police / Karma", callback_data: "vc:pick:crime" },
        ],
        [
          { text: "⚙️ Science / How It Works", callback_data: "vc:pick:science" },
          { text: "🔥 Real Shocking Moments", callback_data: "vc:pick:news" },
        ],
        [{ text: "🏛️ Rare & Unbelievable", callback_data: "vc:pick:history" }],
        [
          { text: "🐦 X: Animals", callback_data: "vc:x:animals" },
          { text: "🐦 X: Chor/Karma", callback_data: "vc:x:crime" },
        ],
        [
          { text: "🐦 X: Shocking", callback_data: "vc:x:news" },
          { text: "🐦 X: Desi/India", callback_data: "vc:x:desi" },
        ],
        [
          { text: st.enabled ? "⏸️ Auto-Hunt Band Karo" : "▶️ Auto-Hunt Chalu Karo", callback_data: "vc:toggle" },
          { text: `🎯 Limit: ${st.daily_limit}/Day (Badlo)`, callback_data: "vc:limit" },
        ],
      ],
    },
  });
}

async function handleDirectViralClipLink(env, chatId, url, noteText = "") {
  const { sha } = await readGhJson(env, VIRAL_CLIP_PENDING_PATH, {});
  await writeGhJson(env, VIRAL_CLIP_PENDING_PATH, { url, title: noteText, ts: Date.now() }, sha, "save pending viral clip link");
  await tgApi(env, "sendMessage", {
    chat_id: chatId,
    text:
      `🎬 *Viral Clip Link Mil Gaya!*\n` +
      `🔗 ${url.slice(0, 90)}\n\n` +
      `Kya is clip par *Hindi Countdown* style Short (Muted audio + Vision Hindi script + PNG Popups + Charon voice) banau?`,
    parse_mode: "Markdown",
    reply_markup: {
      inline_keyboard: [
        [{ text: "🔥 Haan, Hindi Countdown Short Banao", callback_data: "vclink:go" }],
        [{ text: "❌ Cancel", callback_data: "vclink:no" }],
      ],
    },
  });
}

async function handleViralClipCallback(env, cq) {
  const chatId = String(cq.message && cq.message.chat && cq.message.chat.id || env.ALLOWED_CHAT_ID || "");
  const msgId = cq.message && cq.message.message_id;
  const data = String(cq.data || "");
  await tgApi(env, "answerCallbackQuery", { callback_query_id: cq.id });

  if (data === "vclink:no") {
    if (msgId) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: msgId, text: "❌ Viral clip cancel kar di gayi." });
    return;
  }

  if (data === "vclink:go") {
    const { data: pend } = await readGhJson(env, VIRAL_CLIP_PENDING_PATH, {});
    if (!pend || !pend.url) {
      await tgReply(env.TG_TOKEN, chatId, "⚠️ Pending link expire ho gaya. Link dobara bhejo.", true);
      return;
    }
    const ok = await launchViralClipRender(env, pend.url, pend.title || "", "viral");
    const txt = ok
      ? `🚀 *Hindi Countdown Short shuru ho gayi!*\n🔗 ${pend.url.slice(0, 80)}\nBante hi 1-Tap Approve / Auto-Schedule card yahin aayega.`
      : "❌ Cloud render trigger fail ho gaya. Thodi der baad try karo.";
    if (msgId) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: msgId, text: txt, parse_mode: "Markdown" });
    return;
  }

  if (data === "vc:toggle") {
    const { st, sha } = await readViralClipsState(env);
    st.enabled = !st.enabled;
    await writeGhJson(env, VIRAL_CLIP_STATE_PATH, st, sha, "toggle viral clips auto-hunt");
    await tgReply(env.TG_TOKEN, chatId, st.enabled
      ? `✅ Daily Auto-Hunt CHALU ho gaya! Ab roz apne aap ${st.daily_limit} copyright-safe Hindi Countdown Shorts bankar review ke liye aayengi.`
      : "⏸️ Daily Auto-Hunt BAND kar diya gaya. Aap jab chahein /viralclips se manually bana sakte hain.", true);
    return;
  }

  if (data === "vc:limit") {
    const { st, sha } = await readViralClipsState(env);
    st.daily_limit = st.daily_limit === 3 ? 4 : (st.daily_limit === 4 ? 2 : 3);
    await writeGhJson(env, VIRAL_CLIP_STATE_PATH, st, sha, "update viral clips daily limit");
    await tgReply(env.TG_TOKEN, chatId, `🎯 Daily Auto-Hunt limit ab *${st.daily_limit} Shorts/day* set ho gayi hai!`, true);
    return;
  }

  if (data.startsWith("vc:x:")) {                 // v6.3.2: X/Twitter se top viral video (GitHub pe gallery-dl + X_COOKIES)
    const xc = data.slice(5) || "news";
    const ok = await launchViralClipRender(env, `xsearch:${xc}`, "", xc === "desi" ? "news" : xc);
    const txt = ok
      ? `🐦 X/Twitter se ${xc} ki top viral video dhoond ke Short bana raha hoon (~10-15 min)...\nDhyan: GitHub secret X_COOKIES zaroori hai.`
      : `❌ Render shuru nahi hua (${LAST_GH_DISPATCH_ERR || "GitHub error"}).`;
    if (msgId) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: msgId, text: txt });
    return;
  }

  if (data.startsWith("vc:pick:")) {
    const catKey = data.slice(8) || "auto";
    if (msgId) {
      await tgApi(env, "editMessageText", {
        chat_id: chatId,
        message_id: msgId,
        text: `🔍 Copyright-safe viral clip dhoondh raha hoon (${catKey})...`,
      });
    }
    const { st, sha } = await readViralClipsState(env);
    const clip = await fetchViralClipForCategory(env, catKey, st.used_ids);
    if (!clip) {
      await tgReply(env.TG_TOKEN, chatId, "⚠️ Abhi is category me naya copyright-safe clip nahi mila. Doosri category try karo ya X/Reddit link paste karo.", true);
      return;
    }
    st.used_ids = [clip.id, ...st.used_ids].slice(0, 200);
    st.today_count = (st.today_count || 0) + 1;
    st.last_run_ms = Date.now();
    await writeGhJson(env, VIRAL_CLIP_STATE_PATH, st, sha, "record picked viral clip");
    const ok = await launchViralClipRender(env, clip.url, clip.title, clip.catKey, clip.views !== undefined ? clip.views : null);
    const txt = ok
      ? `🚀 *Hindi Countdown Short shuru!*\n📂 ${clip.catLabel}\n🎬 Pehla option (YouTube): ${clip.title}\n⚖️ Ye X ki best clip se bhi milaya jayega – jo behtar/chalne wali hogi wahi lagegi.\n📌 Asli clip ka link video ke saath aayega.`
      : "❌ Cloud render trigger fail ho gaya.";
    if (msgId) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: msgId, text: txt, parse_mode: "Markdown" });
    else await tgReply(env.TG_TOKEN, chatId, txt, true);
  }
}

async function runAutoViralCountdownCron(env, cronExpr = "") {
  return;                                       // v8.3: viral clip videos aapne band karwaye (sirf fact videos)
  try {
    const chatId = String(env.ALLOWED_CHAT_ID || "").trim();
    if (!chatId || !env.TG_TOKEN || !env.GH_TOKEN) return;
    const { st, sha } = await readViralClipsState(env);
    if (!st.enabled) return;
    if ((st.today_count || 0) >= (st.daily_limit || 3)) return;
    // Space out auto-hunted clips by at least 3 hours so 3-4/day spread naturally
    if (st.last_run_ms && (Date.now() - st.last_run_ms) < 3 * 3600e3) return;

    const rotCats = ["animals", "crime", "science", "news"];
    const catKey = rotCats[(st.cat_idx || 0) % rotCats.length];
    const clip = await fetchViralClipForCategory(env, catKey, st.used_ids);
    if (!clip) return;

    st.used_ids = [clip.id, ...st.used_ids].slice(0, 200);
    st.today_count = (st.today_count || 0) + 1;
    st.last_run_ms = Date.now();
    st.cat_idx = ((st.cat_idx || 0) + 1) % rotCats.length;
    await writeGhJson(env, VIRAL_CLIP_STATE_PATH, st, sha, "auto-hunt viral countdown clip");

    const ok = await launchViralClipRender(env, clip.url, clip.title, clip.catKey, clip.views !== undefined ? clip.views : null);
    if (ok) {
      await tgReply(
        env.TG_TOKEN,
        chatId,
        `🤖 Auto Hindi Countdown Clip #${st.today_count}/${st.daily_limit} shuru!\n📂 ${clip.catLabel}\n🎬 ${clip.title}\nBante hi preview aur 1-Tap Approve / Auto-Schedule button yahin aayega.`,
        false
      );
    }
  } catch (e) {
    console.log("runAutoViralCountdownCron err:", e);
  }
}


// ============================================================================
// v6.2: 6-VIDEO/DAY AUTO-PILOT (9:30 AM – 9:30 PM IST) + 20-DAY WINNER BRAIN + 1-TAP CHANGE KARO
// ============================================================================
const AUTOPILOT_6DAY_PATH = "seekha/autopilot_6day.json";

async function syncYouTubeViews20Day(env) {
  try {
    if (!env.YOUTUBE_KEY) return "⚠️ YOUTUBE_KEY set nahi hai — YouTube views sync skip.";
    const pCur = await readGhJson(env, PLANNER_PATH, { entries: [], manualLock: "" });
    const pData = pCur.data || { entries: [], manualLock: "" };
    const apCur = await readGhJson(env, AUTOPILOT_6DAY_PATH, { enabled: true, date: "", done_slots: [], part_counts: {}, viral_winner: "", last_sync_day: "" });
    const ap = apCur.data || { enabled: true, date: "", done_slots: [], part_counts: {}, viral_winner: "", last_sync_day: "" };

    const pubCur = await readGhJson(env, PUB_PATH, {});
    const pubItems = Object.values(pubCur.data || {}).filter(x => x && x.yt_video_id && (Date.now() - Number(x.published_at || x.created_at || 0)) <= 20 * 86400e3);
    const ids = pubItems.map(x => x.yt_video_id).slice(0, 45);
    if (!ids.length) {
      return "📊 20-Day Sync: Abhi tak 20 din ke andar koi published YouTube video ID record nahi hui (jaise hi publish hongi, views apne aap track honge!).";
    }
    const r = await fetch(`https://www.googleapis.com/youtube/v3/videos?part=statistics&id=${encodeURIComponent(ids.join(","))}&key=${encodeURIComponent(env.YOUTUBE_KEY)}`);
    if (!r.ok) return `⚠️ YouTube API error (HTTP ${r.status})`;
    const j = await r.json();
    const viewMap = {};
    for (const v of (j.items || [])) {
      viewMap[v.id] = Number((v.statistics && v.statistics.viewCount) || 0);
    }

    const viralSum = {}, viralCnt = {};
    for (const it of pubItems) {
      const vw = viewMap[it.yt_video_id];
      if (vw === undefined) continue;
      const cat = String(it.category || "facts").toLowerCase();
      if (VIRAL_CLIP_CATEGORIES[cat]) {
        viralSum[cat] = (viralSum[cat] || 0) + vw;
        viralCnt[cat] = (viralCnt[cat] || 0) + 1;
      }
      pData.entries = (pData.entries || []).filter(e => e.yt_video_id !== it.yt_video_id);
      pData.entries.push({ cat, platform: "yt_short", views: vw, ts: Number(it.published_at || Date.now()), yt_video_id: it.yt_video_id });
    }
    pData.entries = (pData.entries || []).slice(-120);
    await writeGhJson(env, PLANNER_PATH, pData, pCur.sha, "sync 20-day youtube views");

    let bestViral = "", bestViralAvg = 0;
    for (const [k, s] of Object.entries(viralSum)) {
      const avg = s / Math.max(1, viralCnt[k]);
      if (avg > bestViralAvg && viralCnt[k] >= 2) { bestViralAvg = avg; bestViral = k; }
    }
    const istDay = new Date(Date.now() + IST_OFFSET_MS).toISOString().slice(0, 10);
    ap.viral_winner = bestViral || ap.viral_winner || "";
    ap.last_sync_day = istDay;
    await writeGhJson(env, AUTOPILOT_6DAY_PATH, ap, apCur.sha, "save 20-day viral winner");

    const ins = computePlannerInsights(pData);
    return `✅ 20-Day YouTube Views Synced (${ids.length} videos)!\n🏆 Fact Winner: ${ins.winner || "Exploring"}\n🔥 Viral Clip Winner: ${ap.viral_winner || "Exploring"}`;
  } catch (e) {
    return `⚠️ 20-Day Sync error: ${String(e).slice(0, 80)}`;
  }
}

async function triggerSingleAutoPilotSlot(env, chatId, slotObj, isManual = false, apTag = "") {
  const apCur = await readGhJson(env, AUTOPILOT_6DAY_PATH, { enabled: true, date: "", done_slots: [], part_counts: {}, viral_winner: "", used_topic_ids: [] });
  const ap = apCur.data || { enabled: true, date: "", done_slots: [], part_counts: {}, viral_winner: "", used_topic_ids: [] };
  const pCur = await readGhJson(env, PLANNER_PATH, { entries: [], manualLock: "" });
  const ins = computePlannerInsights(pCur.data || {});

  const hasWinner = (ins.total >= 12) && Boolean(ins.winner);
  const kind = slotObj.kind || "fact";

  if (kind === "viral") {
    let _vspCat = "";
    try { _vspCat = String(((await sprintRead(env)).data || {}).viral_active_cat || "").toLowerCase(); } catch (e) {}
    const subCat = (_vspCat && VIRAL_CLIP_CATEGORIES[_vspCat]) ? _vspCat : ((hasWinner && ap.viral_winner && VIRAL_CLIP_CATEGORIES[ap.viral_winner]) ? ap.viral_winner : (slotObj.cat || "crime"));
    const { st, sha } = await readViralClipsState(env);
    const clip = await fetchViralClipForCategory(env, subCat, st.used_ids || []);
    if (!clip) { LAST_AP_FAIL_REASON = "no_clip"; return false; }
    st.used_ids = [clip.id, ...(st.used_ids || [])].slice(0, 200);
    st.today_count = (st.today_count || 0) + 1;
    st.last_run_ms = Date.now();
    await writeGhJson(env, VIRAL_CLIP_STATE_PATH, st, sha, "autopilot6 viral clip");

    ap.part_counts = ap.part_counts || {};
    const nextPart = Number(ap.part_counts[subCat] || 0) + 1;
    ap.part_counts[subCat] = nextPart;
    const titled = (hasWinner && subCat === ap.viral_winner && nextPart >= 2) ? `${clip.title} (Part ${nextPart})` : clip.title;
    await writeGhJson(env, AUTOPILOT_6DAY_PATH, ap, apCur.sha, "autopilot6 part count");

    const vres = await launchViralClipRender(env, clip.url, titled, subCat, clip.views !== undefined ? clip.views : null, apTag);
    const ok = Boolean(vres && (vres.started || vres.queued));
    if (!ok) LAST_AP_FAIL_REASON = "dispatch";
    if (ok && chatId && env.TG_TOKEN && !apTag) {
      await tgReply(env.TG_TOKEN, chatId,
        `🤖 Auto-Pilot (${slotObj.label}) — Hindi Countdown Clip ${LAST_GH_QUEUED ? "Queue mein" : "shuru"}!\n📂 ${clip.catLabel}\n🎬 ${titled}\n(Publish se ~30 min pehle review + Publish/Change card yahin aayega)`, false);
    }
    return ok;
  }

  let _spCat = "";
  try { _spCat = String(((await sprintRead(env)).data || {}).active_cat || "").toLowerCase(); } catch (e) {}
  const targetCat = _spCat || (hasWinner ? ins.winner : (slotObj.cat || "science"));
  const slotMode = String(slotObj.mode || "SHORT").toUpperCase() === "LONG" ? "LONG" : "SHORT";
  const isLongSlot = slotMode === "LONG";
  const usedIds = Array.isArray(ap.used_topic_ids) ? ap.used_topic_ids : [];
  let scanRes = await scanCompetitorTrends(env, targetCat, usedIds, slotMode, 4);
  let trends = Array.isArray(scanRes) ? scanRes : ((scanRes && scanRes.items) || []);
  if (!trends.length) {                                    // v8.3: dusri category me NAHI jaate – isi category ka pakka topic
    const seed = apSeedTopic(targetCat, usedIds);
    if (seed) trends = [{ id: "seed:" + seed, title: seed, seed: true }];
  }
  if (!trends.length) { LAST_AP_FAIL_REASON = "no_trends"; return false; }
  const _legendRe = /(tata|ambani|adani|modi|salman|shah\s*rukh|srk|dhoni|kohli|kalam|musk|decision|faisla|badla|comeback|downfall|barbad|mistake|galti|empire|billionaire|story|kahani|secret|sach)/i;
  const legendHit = targetCat === "legends" ? trends.find(v => _legendRe.test(String((v && v.title) || ""))) : null;
  const breakout = legendHit || trends.find(v => Number(v.outlierMult || v.mult || v.ratio || 0) >= 3.0);
  const picked = Object.assign({}, breakout || trends[0], { fmt: slotMode, catKey: targetCat });
  if (apTag) picked.extraRule = await apxRecipeRule(env, slotMode);      // v8.2: visual-first + 85+ misaal
  const scriptRes = picked.seed ? "" : await callGeminiTrendScript(env, picked, false);
  const rawScript = (typeof scriptRes === "string") ? scriptRes : ((scriptRes && scriptRes.text) || "");
  let finalScript = "";
  if (!rawScript) {
    // v8.3 LOCAL BRAIN: yahan (Cloudflare) Gemini nahi mila -> topic GitHub ko bhejo, wahan apna local model likhega
    const tp = String(picked.title || picked.topic || "").replace(/[\r\n]+/g, " ").replace(/#\S+/g, "").trim().slice(0, 140);
    if (!tp) { LAST_AP_FAIL_REASON = "no_script"; return false; }
    const angle = targetCat === "legends" ? " (ek bade insaan ka ek bada faisla – beizzati/haar se comeback, sach aur tathya)" : "";
    finalScript = isLongSlot ? `LONG\nLONG_DOC: ${tp}${angle}` : `TOPIC: ${tp}${angle}`;
  } else {
    const parsed = parseTrendGeminiOutput(rawScript);
    finalScript = (parsed && parsed.script) ? parsed.script : rawScript;
  }
  if (apTag) finalScript = `${finalScript.trim()}\nAP_JOB: ${apTag}`;

  ap.used_topic_ids = [picked.id || picked.videoId || picked.title, ...usedIds].slice(0, 150);
  await writeGhJson(env, AUTOPILOT_6DAY_PATH, ap, apCur.sha, "autopilot6 fact topic");

  const ok = await dispatchGH(env, "make_video.yml", { script: finalScript, mode: slotMode });
  if (!ok) LAST_AP_FAIL_REASON = "dispatch";
  if (ok && chatId && env.TG_TOKEN && !apTag) {
    await tgReply(env.TG_TOKEN, chatId,
      `🤖 Auto-Pilot (${slotObj.label}) — Nitish Rajput ${isLongSlot ? "LONG 16:9" : "SHORT 9:16"} ${LAST_GH_QUEUED ? "Queue mein" : "shuru"}!\n📂 Sprint: ${targetCat.toUpperCase()}${breakout ? " 🔥 (3x+ Breakout!)" : ""}\n🎬 ${String(picked.title || "").slice(0, 75)}\n(85+ & QC Clean hone par review card aayega — slot time se pehle ready!)`, false);
  }
  return ok;
}

async function handleRegenSameCategory(env, chatId, msgId, item) {
  const cat = String((item && item.category) || "facts").toLowerCase();
  const isViral = Boolean(VIRAL_CLIP_CATEGORIES[cat]);
  if (msgId) {
    await tgApi(env, "editMessageText", {
      chat_id: chatId,
      message_id: msgId,
      text: `🔄 Theek hai! Is video ko skip kar diya — ab *${cat}* category mein naya video turant bana raha hoon...`,
      parse_mode: "Markdown",
    });
  }
  const ok = await triggerSingleAutoPilotSlot(env, chatId, {
    label: "🔄 Change Karo",
    kind: isViral ? "viral" : "fact",
    cat,
  }, true);
  if (!ok) {
    await tgReply(env.TG_TOKEN, chatId, `⚠️ ${cat} category mein naya topic/clip abhi nahi mila — 2 min baad dobara try karein.`, true);
  }
}

async function runDaily6AutoPilot(env, cronExpr = "") {
  try {
    const chatId = String(env.ALLOWED_CHAT_ID || env.TG_CHAT_ID || "").trim();
    if (!chatId || !env.TG_TOKEN || !env.GH_TOKEN) return;
    const apCur = await readGhJson(env, AUTOPILOT_6DAY_PATH, { enabled: true, date: "", done_slots: [], part_counts: {}, viral_winner: "", last_sync_day: "", used_topic_ids: [] });
    const ap = apCur.data || { enabled: true, date: "", done_slots: [], part_counts: {}, viral_winner: "", last_sync_day: "", used_topic_ids: [] };
    if (!ap.enabled) return;

    const ist = new Date(Date.now() + IST_OFFSET_MS);
    const today = ist.toISOString().slice(0, 10);
    const nowMin = ist.getUTCHours() * 60 + ist.getUTCMinutes();

    if (ap.date !== today) {
      ap.date = today;
      ap.done_slots = [];
      await writeGhJson(env, AUTOPILOT_6DAY_PATH, ap, apCur.sha, "reset daily 6 slots");
    }
    if (ap.last_sync_day !== today && nowMin >= 8 * 60 + 15) {
      await syncYouTubeViews20Day(env);
    }

    for (let idx = 0; idx < DAILY_SLOTS_IST.length; idx++) {
      const sl = DAILY_SLOTS_IST[idx];
      if ((ap.done_slots || []).includes(sl.label)) continue;
      const slotMin = sl.h * 60 + sl.m;
      const leadMin = slotMin - nowMin;
      if (leadMin <= 50 && leadMin >= -10) {
        ap.done_slots = [...(ap.done_slots || []), sl.label];
        await writeGhJson(env, AUTOPILOT_6DAY_PATH, ap, apCur.sha, `mark slot ${sl.label}`);
        await triggerSingleAutoPilotSlot(env, chatId, sl, false);
        break;
      }
    }
  } catch (e) {
    console.log("runDaily6AutoPilot err:", e);
  }
}

// ============================================================================
// v6.3 AUTO-PILOT v2 – 3 video/din + aapki approval + apne views se best timing
//   - Har slot se ~60 min pehle render shuru -> video ready hote hi card: ✅ Publish / 🔄 Doosra / ⏭ Skip
//   - Jawab na mile to INTEZAAR (kabhi apne aap publish nahi) + har ghante reminder (din me max 3)
//   - Timing brain: channel ki uploads (playlistItems = 1 unit) + views (videos.list = 1 unit) ->
//     jis ghante pe sabse zyada views, slot wahan khisakta hai. /timing se dekho, /ytchannel @handle se jodo.
// ============================================================================
const AP2_PATH = "seekha/autopilot_v2.json";
const AP2_DEFAULT_SLOTS = [
  { h: 8,  m: 30, kind: "fact",  mode: "LONG",  cat: "science" },
  { h: 10, m: 30, kind: "fact",  mode: "SHORT", cat: "science" },
  { h: 12, m: 30, kind: "fact",  mode: "SHORT", cat: "science" },
  { h: 14, m: 30, kind: "fact",  mode: "SHORT", cat: "science" },
  { h: 16, m: 30, kind: "fact",  mode: "SHORT", cat: "science" },
  { h: 18, m: 30, kind: "fact",  mode: "LONG",  cat: "science" },
  { h: 20, m: 15, kind: "fact",  mode: "SHORT", cat: "science" },
  { h: 21, m: 45, kind: "fact",  mode: "SHORT", cat: "science" },
];
const AP2_EXPLORE_MIN = [0, -90, 90];        // naye ghante bhi aazmao (data aane tak)

function ap2Default() {
  return { enabled: false, slots: AP2_DEFAULT_SLOTS.map(s => ({ ...s })), date: "", day: {}, reminders_today: 0,
           yt_channel: "", timing: {}, timing_day: "", history: [], minutes_warn_day: "", mix_viral: false };
}

function ap2Label(h, m) {
  const hh = ((h + 11) % 12) + 1;
  return `${hh}:${String(m).padStart(2, "0")} ${h < 12 ? "AM" : "PM"} IST`;
}

function ap2IstNow(nowMs = Date.now()) {
  const ist = new Date(nowMs + IST_OFFSET_MS);
  return { ist, today: ist.toISOString().slice(0, 10), nowMin: ist.getUTCHours() * 60 + ist.getUTCMinutes() };
}

// aaj ke slots (exploration ke saath: har din ek slot ±90 min khiskta hai jab tak timing data kam ho)
function ap2TodaySlots(ap, today) {
  // v6.33: Auto-upgrade legacy 3-slot config to full 8-slot daytime schedule (2 Long + 4 Fact Shorts + 2 Viral Clips)
  const base = (Array.isArray(ap.slots) && ap.slots.length >= 8 ? ap.slots : AP2_DEFAULT_SLOTS).slice(0, 8);
  return base.map((s, idx) => {
    const mins = Math.max(8 * 60, Math.min(22 * 60 + 30, Number(s.h || 9) * 60 + Number(s.m || 0)));
    const h = Math.floor(mins / 60), m = mins % 60;
    const kind = "fact";                        // v8.3: viral clip videos band – roz 8 FACT (2 LONG + 6 SHORT)
    const mode = String(s.mode || "SHORT").toUpperCase();
    return { idx, h, m, label: ap2Label(h, m), kind, mode, cat: kind === "viral" ? (s.cat || "crime") : (s.cat || "science") };
  });
}

function ap2SlotUtcMs(today, h, m) {
  const [Y, M, D] = today.split("-").map(Number);
  return Date.UTC(Y, M - 1, D, h, m, 0, 0) - IST_OFFSET_MS;
}

async function ap2Read(env) {
  const cur = await readGhJson(env, AP2_PATH, ap2Default());
  const ap = Object.assign(ap2Default(), cur.data || {});
  return { ap, sha: cur.sha };
}

async function ap2Write(env, ap, sha, msg) {
  let ok = await writeGhJson(env, AP2_PATH, ap, sha, msg);
  if (!ok) {                                   // sha purana (kisi aur ne likha) -> taaza padh ke dobara
    const fresh = await readGhJson(env, AP2_PATH, ap2Default());
    ok = await writeGhJson(env, AP2_PATH, ap, fresh.sha, msg + " (retry)");
  }
  return ok;
}

function ap2CardKb(id) {
  return { inline_keyboard: [
    [{ text: "✅ Publish karo (slot time pe)", callback_data: `ap:ok:${id}` }],
    [{ text: "🔄 Doosra banao", callback_data: `ap:re:${id}` }, { text: "⏭ Skip", callback_data: `ap:sk:${id}` }],
    [{ text: "📋 Poora publish menu", callback_data: `pub:${id}:card` }],
  ] };
}

// registerPublishCard se: kya ye video kisi autopilot slot ki hai? -> haan to approval card
async function ap2AttachVideo(env, chatId, id, item) {
  try {
    const { ap, sha } = await ap2Read(env);
    const { today } = ap2IstNow();
    if (ap.date !== today || !ap.day) return false;
    const now = Date.now();
    let best = null;
    for (const [lab, st] of Object.entries(ap.day)) {
      if (!st || st.status !== "rendering" || now - Number(st.started_ms || 0) > 4 * 3600e3) continue;
      const catOk = String(item.category || "").toLowerCase() === String(st.cat || "").toLowerCase();
      const score = (catOk ? 0 : 1e13) + Number(st.started_ms || 0);
      if (!best || score < best.score) best = { lab, st, score };
    }
    if (!best) return false;
    best.st.status = "ready"; best.st.pub_id = id; best.st.ready_ms = now; best.st.reminded = 0;
    ap.history = [{ title: String(item.title || "").slice(0, 90), cat: item.category || "", slot: best.lab, ts: now },
                  ...(ap.history || [])].slice(0, 80);
    await ap2Write(env, ap, sha, `autopilot: video ready for ${best.lab}`);
    const slotMs = ap2SlotUtcMs(today, best.st.h, best.st.m);
    const late = slotMs < now;
    await tgApi(env, "sendMessage", {
      chat_id: chatId,
      text: (`🤖 Auto-Pilot video READY — slot ${best.lab}${best.st.tries ? ` (koshish #${best.st.tries + 1})` : ""}\n\n` +
             `🎬 ${String(item.title || "").slice(0, 95)}\n📂 ${item.category || "-"}\n\n` +
             (late ? "⏰ Slot ka time nikal chuka hai – ✅ dabate hi turant publish hogi." :
                     "✅ dabao to slot ke time pe publish hogi. Kuch nahi dabaya to video INTEZAAR karegi (apne aap publish nahi).")).slice(0, 3900),
      reply_markup: ap2CardKb(id),
    });
    return true;
  } catch (e) {
    console.log("ap2AttachVideo err:", e);
    return false;
  }
}

async function ap2FindByPub(ap, id) {
  for (const [lab, st] of Object.entries(ap.day || {})) {
    if (st && st.pub_id === id) return { lab, st };
  }
  return null;
}

async function handleAp2Callback(env, cq) {
  const chatId = String(cq.message && cq.message.chat ? cq.message.chat.id : "");
  const msgId = cq.message ? cq.message.message_id : null;
  try {
    await tgApi(env, "answerCallbackQuery", { callback_query_id: cq.id });
    if (!isAllowedChat(env, chatId)) return;
    const [, act, id] = String(cq.data || "").split(":");
    const { ap, sha } = await ap2Read(env);
    const hit = await ap2FindByPub(ap, id);
    const edit = async (t) => { if (msgId) await tgApi(env, "editMessageText", { chat_id: chatId, message_id: msgId, text: t.slice(0, 3900) }); };
    if (!hit) { await edit("⚠️ Ye Auto-Pilot card purana ho gaya (din badal gaya). /republish se video mil jayegi."); return; }
    const { lab, st } = hit;
    if (act === "sk") {
      st.status = "skipped";
      await ap2Write(env, ap, sha, `autopilot skip ${lab}`);
      await edit(`⏭ Slot ${lab} skip. Video /republish me saved hai.`);
      return;
    }
    if (act === "re") {
      st.status = "rendering"; st.pub_id = ""; st.tries = Number(st.tries || 0) + 1; st.started_ms = Date.now();
      await ap2Write(env, ap, sha, `autopilot regen ${lab}`);
      await edit(`🔄 Theek hai — slot ${lab} ke liye DOOSRI video ban rahi hai (~15 min). Ready hote hi naya card aayega.`);
      const ok = await triggerSingleAutoPilotSlot(env, chatId, { label: lab, kind: st.kind || "fact", cat: st.cat || "facts" }, true);
      if (!ok) {
        const again = await ap2Read(env);
        const s2 = (again.ap.day || {})[lab];
        if (s2) { s2.status = "failed"; await ap2Write(env, again.ap, again.sha, `autopilot regen fail ${lab}`); }
        await tgReply(env.TG_TOKEN, chatId, "⚠️ Naya topic abhi nahi mila. /planner → '⚡ Abhi 1 Auto Video Banao' se try karo.", false);
      }
      return;
    }
    if (act === "ok") {
      const store = await readGhJson(env, PUB_PATH, {});
      const item = store.data && store.data[id];
      if (!item || (!item.video_url && !item.tg_file_id)) { await edit("⚠️ Video vault me nahi mili (sirf aakhri 10 saved rehti hain)."); return; }
      const { today } = ap2IstNow();
      const slotMs = Math.max(ap2SlotUtcMs(ap.date || today, st.h, st.m), Date.now() + 60 * 1000);
      const qCur = await readGhJson(env, SCHED_PUB_PATH, []);
      const queue = Array.isArray(qCur.data) ? qCur.data : [];
      if (!queue.find(x => x && x.id === id && x.status === "pending")) {
        queue.push({
          id: item.id, title: String(item.title || "The Viral Gyaan").slice(0, 100), description: String(item.description || "").slice(0, 2000),
          tags: item.tags || "", mode: item.mode || "SHORT", category: item.category || "general",
          video_url: item.video_url || "", tg_file_id: item.tg_file_id || "", cover_tg_file_id: item.cover_tg_file_id || "",
          cover_url: item.cover_url || "", story_tg_file_id: item.story_tg_file_id || "", story_url: item.story_url || "",
          slot_utc_ms: slotMs, slot_ist: `Aaj — ${lab}`, status: "pending", queued_at: Date.now(), ap_slot: lab,
        });
        const keep = queue.filter(x => x && (x.status === "pending" || (Date.now() - Number(x.done_at || 0)) < 7 * 86400000));
        await writeGhJson(env, SCHED_PUB_PATH, keep, qCur.sha, `autopilot approve ${lab}`);
      }
      st.status = "approved"; st.approved_ms = Date.now();
      await ap2Write(env, ap, sha, `autopilot approved ${lab}`);
      const mins = Math.max(0, Math.round((slotMs - Date.now()) / 60000));
      await edit(`✅ Approved! "${String(item.title || "").slice(0, 70)}"\n⏰ ${mins <= 2 ? "Agle ~15 min me publish" : `${lab} pe publish (~${mins} min baad)`} — YouTube + FB${String(item.mode).toUpperCase() === "LONG" ? "" : " + IG"}.`);
      return;
    }
  } catch (e) {
    console.log("handleAp2Callback err:", e);
  }
}

// ------------------------------------------------------------------ timing brain
async function ap2ResolveChannel(env, arg) {
  const key = env.YOUTUBE_KEY || env.YOUTUBE_API_KEY || "";
  if (!key) return { err: "YOUTUBE_KEY Cloudflare me set nahi hai." };
  let a = String(arg || "").trim();
  const m = a.match(/(UC[\w-]{20,})/);
  if (m) return { id: m[1] };
  a = a.replace(/^https?:\/\/(www\.)?youtube\.com\//i, "").replace(/^@?/, "@").split(/[/?#\s]/)[0];
  const r = await fetch(`https://www.googleapis.com/youtube/v3/channels?part=id,snippet&forHandle=${encodeURIComponent(a)}&key=${encodeURIComponent(key)}`);
  if (!r.ok) return { err: `YouTube API HTTP ${r.status}` };
  const j = await r.json();
  const it = (j.items || [])[0];
  return it ? { id: it.id, name: (it.snippet || {}).title || "" } : { err: `Channel ${a} nahi mila.` };
}

async function ap2SyncTiming(env, ap) {
  const key = env.YOUTUBE_KEY || env.YOUTUBE_API_KEY || "";
  if (!key || !ap.yt_channel) return "";
  const pl = "UU" + ap.yt_channel.slice(2);
  const r = await fetch(`https://www.googleapis.com/youtube/v3/playlistItems?part=contentDetails&maxResults=50&playlistId=${pl}&key=${encodeURIComponent(key)}`);
  if (!r.ok) return `⚠️ timing sync: playlist HTTP ${r.status}`;
  const ids = ((await r.json()).items || []).map(x => x.contentDetails && x.contentDetails.videoId).filter(Boolean);
  if (!ids.length) return "";
  const v = await fetch(`https://www.googleapis.com/youtube/v3/videos?part=statistics,snippet&id=${ids.join(",")}&key=${encodeURIComponent(key)}`);
  if (!v.ok) return `⚠️ timing sync: videos HTTP ${v.status}`;
  const vids = (await v.json()).items || [];
  const now = Date.now();
  const byHour = {};
  const rows = [];
  for (const x of vids) {
    const pub = Date.parse((x.snippet || {}).publishedAt || "");
    if (!pub || now - pub < 48 * 3600e3 || now - pub > 30 * 86400e3) continue;   // 48 ghante se purani, 30 din tak
    const views = Number((x.statistics || {}).viewCount || 0);
    const hr = new Date(pub + IST_OFFSET_MS).getUTCHours();
    (byHour[hr] = byHour[hr] || []).push(views);
    rows.push({ title: (x.snippet || {}).title || "", views, ts: pub, id: x.id });
  }
  const timing = {};
  for (const [hr, arr] of Object.entries(byHour)) {
    const s = [...arr].sort((a, b) => a - b);
    timing[hr] = { n: s.length, median: s[Math.floor(s.length / 2)] };
  }
  ap.timing = timing;
  // 3 sabse achhe ghante (kam se kam 3 video wale), 3 ghante ki doori; baaki purane slot hi
  const good = Object.entries(timing).filter(([, t]) => t.n >= 3)
    .map(([h, t]) => ({ h: Number(h), med: t.median })).filter(x => x.h >= 9 && x.h <= 22).sort((a, b) => b.med - a.med);
  const pick = [];
  for (const g of good) {
    if (pick.every(p => Math.abs(p - g.h) >= 3)) pick.push(g.h);
    if (pick.length >= 3) break;
  }
  if (pick.length) {
    const cur = (ap.slots || AP2_DEFAULT_SLOTS).map(s => ({ ...s }));
    const newSlots = [...pick.map(h => ({ h, m: 0 }))];
    for (const s of cur) {
      if (newSlots.length >= 3) break;
      if (newSlots.every(n => Math.abs(n.h - s.h) >= 3)) newSlots.push({ h: s.h, m: s.m });
    }
    newSlots.sort((a, b) => a.h * 60 + a.m - (b.h * 60 + b.m));
    ap.slots = newSlots.slice(0, 3).map((s, i) => ({ ...s, kind: (cur[i] || {}).kind || "fact", cat: (cur[i] || {}).cat || "facts" }));
  }
  // winner brain ko bhi asli views (title se category milao)
  try {
    const pCur = await readGhJson(env, PLANNER_PATH, { entries: [], manualLock: "" });
    const pData = pCur.data || { entries: [], manualLock: "" };
    const hist = ap.history || [];
    let added = 0;
    for (const row of rows) {
      const h = hist.find(x => x.title && row.title && (row.title.startsWith(x.title.slice(0, 40)) || x.title.startsWith(row.title.slice(0, 40))));
      if (!h || !h.cat) continue;
      pData.entries = (pData.entries || []).filter(e => e.yt_video_id !== row.id);
      pData.entries.push({ cat: String(h.cat).toLowerCase(), platform: "yt_short", views: row.views, ts: row.ts, yt_video_id: row.id });
      added++;
    }
    if (added) {
      pData.entries = pData.entries.slice(-150);
      await writeGhJson(env, PLANNER_PATH, pData, pCur.sha, "autopilot v2: real youtube views");
    }
  } catch (e) {}
  return "";
}

async function ap2TimingText(env) {
  const { ap } = await ap2Read(env);
  const { today } = ap2IstNow();
  const lines = [`⏰ Auto-Pilot Timing (${ap.enabled ? "✅ ON" : "⏸ OFF"})`, ""];
  lines.push("Aaj ke slot: " + ap2TodaySlots(ap, today).map(s => s.label).join(" • "));
  if (!ap.yt_channel) {
    lines.push("", "📺 Channel abhi juda nahi. Bhejo: /ytchannel @aapka_handle  (ya UC... channel id)");
  }
  const t = Object.entries(ap.timing || {}).sort((a, b) => Number(a[0]) - Number(b[0]));
  if (t.length) {
    lines.push("", "Ghanta → videos → median views (48 ghante+ purani):");
    for (const [h, x] of t) lines.push(`${ap2Label(Number(h), 0).replace(":00", "")}: ${x.n} video • ${fmtViews(x.median)} views${x.n < 3 ? " (data kam)" : ""}`);
  } else {
    lines.push("", "Abhi views ka data nahi hai — 2-3 hafte publish ke baad tool khud best ghante chunega.");
  }
  return lines.join("\n");
}

async function handleAutopilotCommand(env, chatId, text) {
  const arg = String(text || "").replace(/.*\/autopilot/i, "").trim().toLowerCase();
  const { ap, sha } = await ap2Read(env);
  if (arg === "on" || arg === "off") {
    ap.enabled = arg === "on";
    await ap2Write(env, ap, sha, `autopilot ${arg}`);
    const sl = ap2TodaySlots(ap, ap2IstNow().today).map(s => s.label).join(" • ");
    await tgReply(env.TG_TOKEN, chatId, ap.enabled
      ? `✅ Auto-Pilot CHALU (8 video/din): ${sl}\nVideo lagaatar banti rahegi — sirf ${APX_MIN_SCORE}+ wali slot me lagegi aur EXACT time par YouTube + Instagram par jayegi. Slot se 1 ghanta pehle Badlo/Roko ka option aayega. Facebook ke liye video + caption alag aayega.`
      : "⏸ Auto-Pilot BAND.", true);
    if (ap.enabled) {
      try { await apxMutate(env, (a) => { a.next_try_ms = 0; }, "autopilot on: pause hatao"); } catch (e) {}
      try { await apxStartJob(env, chatId); } catch (e) {}
    }
    return;
  }
  if (arg === "mix" || arg === "viral") {
    ap.mix_viral = !ap.mix_viral;
    await ap2Write(env, ap, sha, "autopilot mix toggle");
    await tgReply(env.TG_TOKEN, chatId, ap.mix_viral
      ? "🎬 Beech wala slot ab Viral Clip hoga. (Dhyan: dusre ki clip pe copyright/reused-content ka khatra rehta hai.)"
      : "📚 Teeno slot ab Fact video.", true);
    return;
  }
  if (!arg || arg === "status") { await tgReply(env.TG_TOKEN, chatId, await apxStatusText(env), true); return; }
  const { today } = ap2IstNow();
  const lines = [`🤖 Auto-Pilot v2: ${ap.enabled ? "✅ ON" : "⏸ OFF"} (3 video/din, aapki approval ke saath)`, ""];
  for (const s of ap2TodaySlots(ap, today)) {
    const st = (ap.date === today && ap.day && ap.day[s.label]) || null;
    const stTxt = !st ? "⏳ baad me" : ({ rendering: "🎞 ban rahi", ready: "📩 aapke jawab ka intezaar", approved: "✅ approved",
      published: "🚀 publish", skipped: "⏭ skip", failed: "⚠️ nahi bani" }[st.status] || st.status);
    lines.push(`${s.label} (${s.kind === "viral" ? "viral clip" : "fact"}): ${stTxt}`);
  }
  lines.push("", "/autopilot on | off • /autopilot mix (beech me viral clip) • /timing • /ytchannel @handle");
  await tgReply(env.TG_TOKEN, chatId, lines.join("\n"), true);
}

async function handleYtChannelCommand(env, chatId, text) {
  const arg = String(text || "").replace(/.*\/ytchannel/i, "").trim();
  if (!arg) { await tgReply(env.TG_TOKEN, chatId, "Aise bhejo: /ytchannel @TheViralGyaan  (apna asli handle)", true); return; }
  const res = await ap2ResolveChannel(env, arg);
  if (res.err) { await tgReply(env.TG_TOKEN, chatId, `⚠️ ${res.err}`, true); return; }
  const { ap, sha } = await ap2Read(env);
  ap.yt_channel = res.id; ap.timing_day = "";
  await ap2Write(env, ap, sha, "autopilot: yt channel set");
  await tgReply(env.TG_TOKEN, chatId, `✅ Channel juda: ${res.name || res.id}\nAb roz subah views padh ke best timing seekhega. /timing se dekho.`, true);
}

// ------------------------------------------------------------------ cron (har 15 min)
async function runAutoPilotV2(env) {
  // v7.11: purana "slot se 90 min pehle ek video" hata diya -> lagaatar 85+ pipeline (apxTick)
  try {
    const chatId = String(env.ALLOWED_CHAT_ID || env.TG_CHAT_ID || "").trim();
    if (!chatId || !env.TG_TOKEN || !env.GH_TOKEN) return;
    await apxTick(env, chatId);
  } catch (e) {
    console.log("runAutoPilotV2 err:", e);
  }
}

// ============================================================================
// v6.5: /series — Category-wise 5-6 Min Long Countdown Parts (Auto-Pilot OFF by default)
// ============================================================================
async function handleSeriesCommand(env, chatId) {
  const txt =
    `📺 *Category-wise Long Series Parts (v6.5)*\n\n` +
    `• 5–6 min 16:9 Pure Black + Rounded Corners (Hindi Countdown Look)\n` +
    `• Automatic Part N numbering + #8 → #1 countdown + per-clip @creator credits\n` +
    `• Safety Stop: <5 clips mile to render ruk kar Hindi me wajah batayega\n` +
    `• Auto-Pilot: *🔴 OFF (Default)* — neeche se 1-tap manual shuru karein:`;

  await tgApi(env, "sendMessage", {
    chat_id: chatId,
    text: txt,
    parse_mode: "Markdown",
    reply_markup: {
      inline_keyboard: [
        [
          { text: SERIES_CATALOG.chori_kaand.label, callback_data: "series:chori_kaand" },
          { text: SERIES_CATALOG.police_kaand.label, callback_data: "series:police_kaand" },
        ],
        [
          { text: SERIES_CATALOG.instant_karma.label, callback_data: "series:instant_karma" },
          { text: SERIES_CATALOG.shocking_moments.label, callback_data: "series:shocking_moments" },
        ],
        [
          { text: SERIES_CATALOG.janwar_kaand.label, callback_data: "series:janwar_kaand" },
        ],
      ],
    },
  });
}

async function handleSeriesCallback(env, cq) {
  const chatId = String((cq.message && cq.message.chat && cq.message.chat.id) || env.ALLOWED_CHAT_ID || "");
  const msgId = cq.message && cq.message.message_id;
  const data = String(cq.data || "");
  await tgApi(env, "answerCallbackQuery", { callback_query_id: cq.id });

  const key = data.replace(/^series:/, "").trim().toLowerCase();
  const item = SERIES_CATALOG[key];
  if (!item) {
    await tgReply(env.TG_TOKEN, chatId, "⚠️ Galat series category. /series dobara kholein.", true);
    return;
  }
  const sc = `SERIES_MODE: ${key}`;
  const ok = await enqueueOrStart(env, [{ script: sc, mode: "LONG" }]);
  const msg = ok
    ? `🚀 *${item.label}* — Agla Long Part (16:9) ${LAST_GH_QUEUED ? "Queue mein add ho gaya" : "Cloud render shuru ho gaya"}!\nBante hi video + thumbnail + clip credits yahin aayenge.`
    : "❌ Cloud render trigger fail ho gaya. Thodi der baad try karein.";
  if (msgId) {
    await tgApi(env, "editMessageText", {
      chat_id: chatId,
      message_id: msgId,
      text: msg,
      parse_mode: "Markdown",
    });
  } else {
    await tgReply(env.TG_TOKEN, chatId, msg, true);
  }
}

// =====================================================================================================
// v8.3 V-EDITOR (/veditor) – V-Plan ki jagah. Bani hui video ko phone se InShot jaisa edit karo:
// har line (frame) ki photo/clip badlo (phone se / khoj / AI), effect badlo, caption ka font/rang badlo,
// "aage ki videos me bhi yahi" -> seekha/user_prefs.json. Render = wahi awaaz + wahi timing, sirf badlav.
// Project: cloud_run.py -> /veditor-register -> seekha/projects/<pid>.json (files Telegram me, repo halka).
// =====================================================================================================
const VE_TTL_SEC = 14 * 24 * 3600;
const VE_MOVES = ["focus_push", "spotlight", "mark", "cutout_pop", "print", "collage", "compare", "year", "counter",
  "text_behind", "freeze_frame", "speed_ramp", "plain"];
const VE_COLORS = ["peela", "hara", "laal", "neela", "safed", "orange", "gulabi", "baingani", "aasmani"];

async function veHmac(env, msg) {
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(String(env.TG_TOKEN || "")),
    { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(msg));
  return Array.from(new Uint8Array(sig)).map(b => b.toString(16).padStart(2, "0")).join("").slice(0, 40);
}

async function veMakeLink(env, origin, chatId, pid) {
  const exp = Math.floor(Date.now() / 1000) + VE_TTL_SEC;
  const s = await veHmac(env, `veditor.${chatId}.${pid}.${exp}`);
  return `${origin}/veditor?c=${encodeURIComponent(chatId)}&p=${encodeURIComponent(pid)}&e=${exp}&s=${s}`;
}

async function veVerify(env, c, p, e, s) {
  if (!env.TG_TOKEN || !c || !p || !e || !s) return false;
  if (!/^[A-Za-z0-9_\-]{6,40}$/.test(String(p))) return false;
  if (Number(e) < Math.floor(Date.now() / 1000)) return false;
  if (!isAllowedChat(env, c)) return false;
  const want = await veHmac(env, `veditor.${c}.${p}.${e}`);
  if (want.length !== String(s).length) return false;
  let d = 0;
  for (let i = 0; i < want.length; i++) d |= want.charCodeAt(i) ^ String(s).charCodeAt(i);
  return d === 0;
}

function veJson(obj, status = 200) {
  return new Response(JSON.stringify(obj), {
    status, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" },
  });
}

function veStripCamera(t) {
  return String(t || "").replace(/\b(close[- ]?up|wide shot|medium shot|aerial|drone|cinematic|4k|hd|b-roll|shot of|footage of)\b/gi, " ")
    .replace(/\s+/g, " ").trim();
}

async function veFetchJson(url, headers = {}, ms = 9000) {
  try {
    const ctl = new AbortController(); const tm = setTimeout(() => ctl.abort(), ms);
    const r = await fetch(url, { headers: Object.assign({ "User-Agent": "VG-VideoTool/8.3 (veditor; personal)" }, headers), signal: ctl.signal });
    clearTimeout(tm);
    if (!r.ok) return null;
    return await r.json();
  } catch (e) { return null; }
}

// Khoj: Pixabay (video+photo) + Wikimedia (asli log/jagah) + Openverse — Pexels band hai
async function veSearch(env, body) {
  const q = veStripCamera(String(body.q || "")).slice(0, 80);
  if (!q) return { ok: true, items: [] };
  const page = Math.max(1, Math.min(8, Number(body.page || 1)));
  const jobs = [];
  const xk = String(env.PIXABAY_KEY || "").trim();
  if (xk) {
    jobs.push(veFetchJson(`https://pixabay.com/api/videos/?key=${encodeURIComponent(xk)}&q=${encodeURIComponent(q)}&per_page=4&page=${page}&safesearch=true`).then(j => ((j && j.hits) || []).map(h => {
      const v = (h.videos || {}); const m = v.medium || v.small || v.large || {};
      return m.url ? { type: "video", url: m.url, thumb: m.thumbnail || (v.tiny || {}).thumbnail || "", src: "pixabay", credit: `Pixabay / ${h.user || ""}` } : null;
    })));
    jobs.push(veFetchJson(`https://pixabay.com/api/?key=${encodeURIComponent(xk)}&q=${encodeURIComponent(q)}&per_page=4&page=${page}&image_type=photo&safesearch=true`).then(j => ((j && j.hits) || []).map(h => ({
      type: "image", url: h.largeImageURL, thumb: h.webformatURL, src: "pixabay", credit: `Pixabay / ${h.user || ""}` }))));
  }
  jobs.push(veFetchJson(`https://commons.wikimedia.org/w/api.php?action=query&format=json&origin=*&generator=search&gsrnamespace=6&gsrlimit=4&gsroffset=${(page - 1) * 4}&gsrsearch=${encodeURIComponent(q + " filetype:bitmap")}&prop=imageinfo&iiprop=url|extmetadata&iiurlwidth=480`).then(j => Object.values(((j && j.query) || {}).pages || {}).map(p => {
    const ii = (p.imageinfo || [])[0] || {};
    const art = String(((ii.extmetadata || {}).Artist || {}).value || "").replace(/<[^>]+>/g, "").slice(0, 60);
    return ii.url ? { type: "image", url: ii.url, thumb: ii.thumburl || ii.url, src: "wikimedia", credit: `Wikimedia Commons / ${art}` } : null;
  })));
  if (page === 1) {                                   // Wikipedia ki mukhya photo (asli insaan / jagah)
    jobs.push(veFetchJson(`https://en.wikipedia.org/w/api.php?action=query&format=json&origin=*&generator=search&gsrsearch=${encodeURIComponent(q)}&gsrlimit=3&prop=pageimages&piprop=original|thumbnail&pithumbsize=480`).then(j => Object.values(((j && j.query) || {}).pages || {}).map(p => {
      const o = (p.original || {}).source; const t = (p.thumbnail || {}).source;
      return o ? { type: "image", url: o, thumb: t || o, src: "wikipedia", credit: `Wikipedia: ${String(p.title || "").slice(0, 60)}` } : null;
    })));
  }
  if (!xk) {
    jobs.push(veFetchJson(`https://api.openverse.org/v1/images/?q=${encodeURIComponent(q)}&page_size=4&page=${page}&mature=false`).then(j => ((j && j.results) || []).map(r => ({
      type: "image", url: r.url, thumb: r.thumbnail || r.url, src: "openverse", credit: `${r.creator || "Openverse"} (${r.license || "cc"})` }))));
  }
  const all = (await Promise.all(jobs)).flat().filter(x => x && x.url && x.thumb);
  const vids = all.filter(x => x.type === "video"), ims = all.filter(x => x.type === "image");
  const items = [];
  while ((vids.length || ims.length) && items.length < 12) {
    if (vids.length) items.push(vids.shift());
    if (ims.length && items.length < 12) items.push(ims.shift());
  }
  return { ok: true, q, items };
}

function veB64ToBytes(b64) {
  const bin = atob(b64); const u = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
  return u;
}

async function veTgStore(env, chatId, blob, name) {
  // Telegram me rakh ke message turant delete -> file_id (repo bhaari nahi)
  const fd = new FormData();
  fd.append("chat_id", String(chatId));
  fd.append("disable_notification", "true");
  fd.append("disable_content_type_detection", "true");
  fd.append("document", blob, name);
  const r = await fetch(`https://api.telegram.org/bot${env.TG_TOKEN}/sendDocument`, { method: "POST", body: fd });
  const j = await r.json();
  const res = j.result || {};
  const fid = ((res.document || res.video || {}).file_id) || "";
  if (res.message_id) { try { await tgApi(env, "deleteMessage", { chat_id: chatId, message_id: res.message_id }); } catch (e) {} }
  return fid;
}

async function veAi(env, body, chatId) {
  const prompt = veStripCamera(String(body.prompt || "")).slice(0, 600);
  if (!prompt) return { ok: false, error: "prompt khaali" };
  const vertical = body.fmt !== "LONG";
  const full = `Photorealistic real-world scene: ${prompt}. ${vertical ? "Vertical composition, main subject large and centered." : "Wide composition."} Natural light, realistic colors, sharp focus, true-to-life detail. No text, no watermark.`;
  const seed = Number(body.seed || 0) || Math.floor(Math.random() * 1e9);
  let b64 = "";
  if (env.AI) {
    try { const o = await env.AI.run("@cf/black-forest-labs/flux-1-schnell", { prompt: full, steps: 6, seed }); b64 = (o && o.image) || ""; } catch (e) {}
  }
  const cfTok = String(env.CF_API_TOKEN || env.CLOUDFLARE_API_TOKEN || "").split(",")[0].trim();
  if (!b64 && cfTok) {
    try {
      const acc = String(env.CF_ACCOUNT_ID || "79108b20de09ead3bfff43e738f1b8b9").trim();
      const r = await fetch(`https://api.cloudflare.com/client/v4/accounts/${acc}/ai/run/@cf/black-forest-labs/flux-1-schnell`, {
        method: "POST", headers: { Authorization: `Bearer ${cfTok}`, "Content-Type": "application/json" },
        body: JSON.stringify({ prompt: full, steps: 6, seed }) });
      if (r.ok) { const j = await r.json(); b64 = ((j && j.result) || {}).image || ""; }
    } catch (e) {}
  }
  if (!b64) return { ok: true, deferred: true, item: { type: "ai_prompt", prompt, src: "AI (render par banegi)" } };
  let fid = "";
  try { fid = await veTgStore(env, chatId, new Blob([veB64ToBytes(b64)], { type: "image/jpeg" }), "veditor_ai.jpg"); } catch (e) {}
  if (!fid) return { ok: true, deferred: true, item: { type: "ai_prompt", prompt, src: "AI (render par banegi)" } };
  return { ok: true, item: { type: "image", tg_file_id: fid, src: "AI", credit: "AI image" }, img: "data:image/jpeg;base64," + b64 };
}

function veCleanItem(p) {
  if (!p || typeof p !== "object") return null;
  const t = String(p.type || "");
  if (t === "ai_prompt") return p.prompt ? { type: "ai_prompt", prompt: String(p.prompt).slice(0, 400), src: "AI" } : null;
  if (t !== "video" && t !== "image") return null;
  const o = { type: t, src: String(p.src || "").slice(0, 40), credit: String(p.credit || "").slice(0, 160) };
  if (p.tg_file_id && /^[A-Za-z0-9_\-]{10,200}$/.test(String(p.tg_file_id))) o.tg_file_id = String(p.tg_file_id);
  if (/^https:\/\//.test(String(p.url || ""))) o.url = String(p.url).slice(0, 600);
  if (/^https:\/\//.test(String(p.thumb || ""))) o.thumb = String(p.thumb).slice(0, 600);
  if (Number(p.ss) > 0) o.ss = Math.min(36000, Math.round(Number(p.ss) * 100) / 100);
  if (Number.isInteger(p.tile) && p.tile >= 0) o.tile = p.tile;
  if (p.yt && /^[A-Za-z0-9_-]{6,15}$/.test(String(p.yt))) o.yt = String(p.yt);
  return (o.tg_file_id || o.url) ? o : null;
}

const VE_SFX = ["whoosh", "boom", "impact", "pop", "click", "ding", "cash", "typing", "paper", "riser", "flash", "glitch",
  "rewind", "gears", "loading", "wrong", "censor", "heartbeat", "tick", "drone", "swell"];
const VE_EASES = ["", "linear", "ease", "cubic", "expo", "back", "bounce", "elastic", "hold"];
const VE_TAGSTYLES = ["", "box", "pill", "tape", "torn", "stamp"];
const VE_FX = ["vhs", "crt", "halftone", "glow", "halation", "god_rays", "dust", "tilt_shift", "focus_pull", "magnifier",
  "neon_edge", "light_sweep", "shake_hand", "shake_impact", "rgb_split", "lens_flare", "letterbox", "bloom_pulse"];

function veNum(v, lo, hi) {
  const n = Number(v);
  return Number.isFinite(n) ? Math.min(hi, Math.max(lo, n)) : null;
}

function veCleanShot(o) {
  if (!o || typeof o !== "object") return {};
  const r = {};
  if (typeof o.label === "string") r.label = o.label.slice(0, 28);
  if (typeof o.year === "string") r.year = o.year.slice(0, 12);
  if (/^#[0-9a-fA-F]{6}$/.test(String(o.tag_color || ""))) r.tag_color = String(o.tag_color);
  if (/^[A-Za-z0-9 _\-]{3,40}\.(ttf|otf)$/.test(String(o.tag_font || ""))) r.tag_font = String(o.tag_font);
  if (VE_TAGSTYLES.includes(String(o.tag_style || "")) && o.tag_style) r.tag_style = String(o.tag_style);
  for (const k of ["zoom_from", "zoom_to"]) { const n = veNum(o[k], 1, 3); if (n !== null && o[k] !== "" && o[k] !== undefined) r[k] = n; }
  for (const k of ["pan_x", "pan_y"]) { const n = veNum(o[k], 0, 1); if (n !== null && o[k] !== "" && o[k] !== undefined) r[k] = n; }
  if (VE_EASES.includes(String(o.ease || "")) && o.ease) r.ease = String(o.ease);
  { const n = veNum(o.speed, 0.25, 4); if (n !== null && o.speed !== "" && o.speed !== undefined && n !== 1) r.speed = n; }
  if (o.no_zoom) r.no_zoom = true;
  if (typeof o.fx === "string" && (o.fx === "" || VE_FX.includes(o.fx))) r.fx = o.fx;
  return r;
}

function veCleanProject(p) {
  const lines = (p.lines || []).slice(0, 120).map(l => ({
    shot: veCleanShot(l.shot), auto_label: String(l.auto_label || "").slice(0, 28), auto_year: String(l.auto_year || "").slice(0, 12),
    text: String(l.text || "").slice(0, 600),
    start: Number(l.start) || 0, end: Number(l.end) || 0,
    items: (l.items || []).map(veCleanItem).filter(Boolean).slice(0, 3),
    move: VE_MOVES.includes(String(l.move || "")) ? String(l.move) : "",
    auto_move: String(l.auto_move || "").slice(0, 20),
    changed: !!l.changed,
  }));
  const cap = p.caption || {};
  return {
    v: 1, ts: Number(p.ts) || Date.now() / 1000 | 0, mode: String(p.mode || "SHORT").toUpperCase() === "LONG" ? "LONG" : "SHORT",
    title: String(p.title || "").slice(0, 120), category: String(p.category || "").slice(0, 30),
    voice_fid: /^[A-Za-z0-9_\-]{10,200}$/.test(String(p.voice_fid || "")) ? String(p.voice_fid) : "",
    duration: Number(p.duration) || 0,
    look: (p.look && typeof p.look === "object") ? Object.fromEntries(Object.entries(p.look).filter(([k, v]) => /^[a-z_]{2,20}$/.test(k) && ["string", "number"].includes(typeof v)).slice(0, 30)) : {},
    caption: { font: String(cap.font || "").slice(0, 40), color: VE_COLORS.includes(String(cap.color || "")) ? String(cap.color) : "",
               anim: ["pop", "karaoke", "box", "bounce"].includes(String(cap.anim || "")) ? String(cap.anim) : "" },
    sprite_fid: /^[A-Za-z0-9_\-]{10,200}$/.test(String(p.sprite_fid || "")) ? String(p.sprite_fid) : "",
    sprite: p.sprite && typeof p.sprite === "object" ? { cols: Number(p.sprite.cols) || 10, tw: Number(p.sprite.tw) || 144, th: Number(p.sprite.th) || 256, n: Number(p.sprite.n) || 0 } : null,
    score: (p.score === null || p.score === undefined) ? null : Number(p.score),
    weak_lines: (p.weak_lines || []).map(Number).filter(n => n > 0).slice(0, 30),
    lines,
    sfx_auto: (p.sfx_auto || []).filter(x => x && VE_SFX.concat(["whoosh", "riser", "boom", "pop", "click", "ding", "paper", "flash"]).includes(String(x.cat)))
      .map(x => ({ t: veNum(x.t, 0, 3600) || 0, cat: String(x.cat), gain: veNum(x.gain, 0, 2) || 0.4 })).slice(0, 150),
    sfx_edit: Array.isArray(p.sfx_edit) ? p.sfx_edit.filter(x => x && VE_SFX.includes(String(x.cat)))
      .map(x => ({ t: veNum(x.t, 0, 3600) || 0, cat: String(x.cat), gain: veNum(x.gain, 0, 2) ?? 0.5 })).slice(0, 120) : null,
    audio_add: (p.audio_add || []).filter(x => x && /^[A-Za-z0-9_\-]{10,200}$/.test(String(x.tg_file_id || "")))
      .map(x => ({ tg_file_id: String(x.tg_file_id), t: veNum(x.t, 0, 3600) || 0, gain: veNum(x.gain, 0, 3) ?? 1,
                   dur: veNum(x.dur, 0, 600) || 0, name: String(x.name || "audio").slice(0, 40) })).slice(0, 8),
    music_volume: (p.music_volume === "" || p.music_volume === null || p.music_volume === undefined) ? "" : String(veNum(p.music_volume, 0, 60)),
    voice_replace_fid: /^[A-Za-z0-9_\-]{10,200}$/.test(String(p.voice_replace_fid || "")) ? String(p.voice_replace_fid) : "",
  };
}

async function veRegister(env, request) {
  let u = {};
  try { u = await request.json(); } catch (e) { return veJson({ ok: false, error: "bad json" }, 400); }
  if (!(u && u._vg_veditor_register && env.TG_TOKEN && u.auth === env.TG_TOKEN.slice(0, 16))) return veJson({ ok: false }, 403);
  const proj = veCleanProject(u.project || {});
  if (!proj.lines.length || !proj.voice_fid) return veJson({ ok: false, error: "project khaali" }, 400);
  const pid = "ve" + new Date().toISOString().slice(2, 16).replace(/[-:T]/g, "") + Math.random().toString(36).slice(2, 6);
  proj.pid = pid;
  const ok = await writeGhJson(env, `/contents/seekha/projects/${pid}.json`, proj, undefined, `veditor project ${pid}`);
  if (!ok) return veJson({ ok: false, error: "GitHub save fail" }, 500);
  const chatId = String(u.chat_id || env.ALLOWED_CHAT_ID || "");
  const url = await veMakeLink(env, new URL(request.url).origin, chatId, pid);
  try {                                               // repo halka: sirf aakhri 40 project, purane 2-2 karke hatao
    const ls = await ghFetch(env, "/contents/seekha/projects");
    if (ls.ok) {
      const files = (await ls.json()).filter(x => /^ve.*\.json$/.test(x.name)).sort((a, b) => a.name < b.name ? -1 : 1);
      for (const f of files.slice(0, Math.max(0, Math.min(2, files.length - 40)))) {
        await ghFetch(env, `/contents/seekha/projects/${f.name}`, "DELETE", { message: `veditor purana project hataya ${f.name}`, sha: f.sha, branch: "main" });
      }
    }
  } catch (e) {}
  return veJson({ ok: true, pid, url });
}

async function veLoad(env, pid) {
  const cur = await readGhJson(env, `/contents/seekha/projects/${pid}.json`, null);
  return cur;
}

async function veSave(env, pid, body, chatId) {
  const cur = await veLoad(env, pid);
  if (!cur.data) return { ok: false, error: "project nahi mila" };
  const inc = veCleanProject(Object.assign({}, cur.data, body.project || {}));
  inc.pid = pid; inc.voice_fid = cur.data.voice_fid; inc.sprite_fid = cur.data.sprite_fid; inc.sprite = cur.data.sprite;
  inc.edited_ts = Date.now();
  const ok = await writeGhJson(env, `/contents/seekha/projects/${pid}.json`, inc, cur.sha, `veditor save ${pid}`);
  if (!ok) return { ok: false, error: "GitHub save fail" };
  let prefMsg = "";
  if (body.prefs && (body.prefs.caption || body.prefs.look)) {        // "aage ki videos me bhi yahi"
    const pp = await readGhJson(env, "/contents/seekha/user_prefs.json", {});
    const pr = (pp.data && typeof pp.data === "object") ? pp.data : {};
    if (body.prefs.caption) pr.caption = { font: inc.caption.font, color: inc.caption.color, anim: inc.caption.anim || "" };
    if (body.prefs.look) {
      const lk = {};
      for (const k of ["world", "grade", "palette"]) if (inc.look[k]) lk[k] = inc.look[k];
      pr.look = lk;
    }
    if (body.prefs.clear) { delete pr.caption; delete pr.look; }
    pr.ts = Date.now();
    const ok2 = await writeGhJson(env, "/contents/seekha/user_prefs.json", pr, pp.sha, "veditor: pakki pasand");
    prefMsg = ok2 ? "pasand pakki ✓" : "pasand save fail";
  }
  return { ok: true, pid, prefs: prefMsg, project: inc };
}

async function veRender(env, pid, body, chatId) {
  const sv = await veSave(env, pid, body, chatId);
  if (!sv.ok) return sv;
  const p = sv.project;
  if (!p.voice_fid) return { ok: false, error: "awaaz ka file_id nahi" };
  const script = `VOICE_FILE_ID: ${p.voice_fid}\nVEDIT_ID: ${pid}`;
  const res = await enqueueOrStart(env, [{ script, mode: p.mode === "LONG" ? "LONG" : "SHORT", ts: Date.now() }]);
  const tot = res.started + res.queued;
  await tgReply(env.TG_TOKEN, chatId, tot > 0
    ? `✏️ V-Editor: "${String(p.title || pid).slice(0, 60)}" dobara ban rahi hai (${res.started ? "shuru" : "queue me"}).\nWahi awaaz + aapke badlav. /status se haal dekho.`
    : "❌ V-Editor render shuru nahi hua (GH_TOKEN / queue).", false);
  return { ok: tot > 0, started: res.started, queued: res.queued };
}

async function veUpload(env, request, chatId) {
  const fd = await request.formData();
  const f = fd.get("file");
  if (!f || typeof f === "string") return { ok: false, error: "file nahi mili" };
  if (f.size > 19 * 1024 * 1024) return { ok: false, error: "19 MB se badi file nahi (Telegram limit). Video chhota karke bhejo." };
  const isAud = /^audio\//.test(f.type || "") || /\.(mp3|m4a|wav|ogg|aac|opus)$/i.test(f.name || "");
  const isVid = !isAud && (/^video\//.test(f.type || "") || /\.(mp4|mov|webm|m4v)$/i.test(f.name || ""));
  const ext = isAud ? ((String(f.name || "").match(/\.(mp3|m4a|wav|ogg|aac|opus)$/i) || [".mp3"])[0]) : (isVid ? ".mp4" : ".jpg");
  const fid = await veTgStore(env, chatId, f, "veditor_upload" + ext);
  if (!fid) return { ok: false, error: "Telegram me upload fail" };
  if (isAud) return { ok: true, audio: { tg_file_id: fid, name: String(f.name || "audio").slice(0, 40) } };
  return { ok: true, item: { type: isVid ? "video" : "image", tg_file_id: fid, src: "aapka phone", credit: "" } };
}

async function handleVeditorCommand(env, chatId) {
  const cur = await ghFetch(env, "/contents/seekha/projects");
  let names = [];
  try { if (cur.ok) names = (await cur.json()).map(x => x.name).filter(n => /^ve.*\.json$/.test(n)).sort().reverse().slice(0, 6); } catch (e) {}
  if (!names.length) {
    await tgReply(env.TG_TOKEN, chatId, "✏️ V-Editor: abhi koi project nahi. Har nayi video ke saath 'Edit' link apne-aap aata hai.", false);
    return;
  }
  const rows = [];
  for (const n of names) {
    const pid = n.replace(/\.json$/, "");
    rows.push([{ text: `✏️ ${pid.slice(2, 12)}`, url: await veMakeLink(env, WORKER_PUBLIC_ORIGIN, chatId, pid) }]);
  }
  await tgApi(env, "sendMessage", { chat_id: chatId, text: "✏️ V-EDITOR – pichhli videos (naya sabse upar). Kholo aur photo/clip/effect/caption badlo:", reply_markup: { inline_keyboard: rows } });
}

async function handleVeditorHttp(request, env) {
  const u = new URL(request.url);
  if (request.method === "POST" && u.pathname === "/veditor-register") return veRegister(env, request);
  if (request.method === "GET" && u.pathname === "/veditor") {
    const ok = await veVerify(env, u.searchParams.get("c"), u.searchParams.get("p"), u.searchParams.get("e"), u.searchParams.get("s"));
    if (!ok) return new Response("Link expire / galat. Telegram me /veditor bhejo.", { status: 403 });
    return new Response(VEDITOR_HTML, { status: 200, headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store",
      "X-Robots-Tag": "noindex", "Referrer-Policy": "no-referrer" } });
  }
  if (request.method === "POST" && u.pathname.startsWith("/veditor/api/")) {
    const act = u.pathname.slice("/veditor/api/".length);
    if (act === "upload") {
      const a = { c: u.searchParams.get("c"), p: u.searchParams.get("p"), e: u.searchParams.get("e"), s: u.searchParams.get("s") };
      if (!(await veVerify(env, a.c, a.p, a.e, a.s))) return veJson({ ok: false, error: "auth" }, 403);
      try { return veJson(await veUpload(env, request, a.c)); } catch (e) { return veJson({ ok: false, error: String(e).slice(0, 160) }, 500); }
    }
    let body = {};
    try { body = await request.json(); } catch (e) { return veJson({ ok: false, error: "bad json" }, 400); }
    const a = body.auth || {};
    if (!(await veVerify(env, a.c, a.p, a.e, a.s))) return veJson({ ok: false, error: "auth" }, 403);
    try {
      if (act === "load") { const cur = await veLoad(env, a.p); return veJson(cur.data ? { ok: true, project: cur.data } : { ok: false, error: "project nahi mila" }); }
      if (act === "search") return veJson(await veSearch(env, body));
      if (act === "ai") return veJson(await veAi(env, body, a.c));
      if (act === "save") return veJson(await veSave(env, a.p, body, a.c));
      if (act === "render") return veJson(await veRender(env, a.p, body, a.c));
    } catch (e) { return veJson({ ok: false, error: String(e).slice(0, 160) }, 500); }
    return veJson({ ok: false, error: "unknown action" }, 404);
  }
  return null;
}

const VEDITOR_HTML = `<!DOCTYPE html><html lang="hi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>VG V-Editor Pro</title><meta name="robots" content="noindex"><meta name="theme-color" content="#0b0d12">
<style>
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent;margin:0;padding:0}
html,body{height:100dvh;overflow:hidden;background:#0b0d12;color:#f3f0e8;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;display:flex;flex-direction:column}
/* Top Bar */
.top{height:48px;flex:0 0 48px;display:flex;align-items:center;justify-content:space-between;padding:0 10px;background:#11141c;border-bottom:1px solid #232836;gap:6px}
.top-l{min-width:0;display:flex;align-items:center;gap:6px}
.top-t{font-size:14px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:135px}
.bdg{font-size:11px;padding:2px 7px;border-radius:99px;background:#1e2432;color:#cfd6e4;white-space:nowrap}
.bdg.ok{background:#163826;color:#6ef0a4}.bdg.bad{background:#3c181a;color:#ff8080}
.top-r{display:flex;align-items:center;gap:5px}
.ibtn{background:#1c2130;color:#e4e8f2;border:1px solid #2b3244;border-radius:8px;height:32px;padding:0 9px;font-size:13px;font-weight:700;cursor:pointer}
.ibtn.pri{background:#e6be64;color:#12141a;border-color:#e6be64}
/* Live Preview Stage */
.stage{flex:1 1 auto;min-height:0;display:flex;align-items:center;justify-content:center;position:relative;padding:8px 10px;background:#07090d;gap:10px}
#preview{position:relative;height:100%;max-height:100%;aspect-ratio:9/16;background:#121620;border-radius:12px;overflow:hidden;border:1.5px solid #2a3142;box-shadow:0 10px 30px rgba(0,0,0,.6);touch-action:none}
#preview.land{width:92%;height:auto;max-height:100%;aspect-ratio:16/9}
#pvmedia{width:100%;height:100%;display:flex;align-items:center;justify-content:center;background:#0c0f16}
#pvmedia img,#pvmedia video{width:100%;height:100%;object-fit:cover}
#pvtag{position:absolute;left:50%;top:28%;transform:translate(-50%,-50%);padding:6px 12px;font-weight:800;font-size:17px;color:#faf6ee;text-shadow:0 3px 12px rgba(0,0,0,.95);border:1.5px dashed rgba(230,190,100,.85);border-radius:6px;background:rgba(12,15,22,.45);cursor:move;display:none;user-select:none;z-index:6;white-space:nowrap}
#pvtag .tx{display:inline-flex;align-items:center;justify-content:center;width:18px;height:18px;border-radius:50%;background:#e04444;color:#fff;font-size:12px;margin-left:7px;vertical-align:middle}
#pvcap{position:absolute;left:6%;right:6%;bottom:10%;text-align:center;font-weight:800;font-size:15px;line-height:1.25;text-shadow:0 2px 8px rgba(0,0,0,.95);padding:4px 8px;border-radius:6px;cursor:pointer;z-index:5}
/* Beat Pills beside preview */
.beats{display:flex;flex-direction:column;gap:6px;align-items:center}
.bpill{width:34px;height:34px;border-radius:8px;border:1.5px solid #2b3244;background:#151924;color:#cbd3e3;font-size:12px;font-weight:700;cursor:pointer;background-size:cover;background-position:center;position:relative;overflow:hidden}
.bpill.on{border-color:#e6be64;box-shadow:0 0 0 2px rgba(230,190,100,.3)}
.bpill span{background:rgba(0,0,0,.65);padding:1px 4px;border-radius:4px;font-size:10px}
/* Transport Bar */
.ctrl{height:38px;flex:0 0 38px;display:flex;align-items:center;justify-content:space-between;padding:0 14px;background:#11141c;border-top:1px solid #1e2330;border-bottom:1px solid #1e2330}
.tc{font-size:12px;color:#aeb7c8;font-variant-numeric:tabular-nums}
.playbtn{width:32px;height:32px;border-radius:50%;border:1px solid #e6be64;background:#1d2230;color:#f5f0e6;font-size:14px;cursor:pointer;display:flex;align-items:center;justify-content:center}
/* Multi-Track InShot Timeline */
.tl-wrap{height:212px;flex:0 0 212px;position:relative;background:#0e1118;overflow-x:auto;overflow-y:hidden;-webkit-overflow-scrolling:touch}
.tl-inner{position:relative;min-width:100%;height:100%;padding:22px 50vw 8px 50vw}
.playhead{position:fixed;left:50%;bottom:66px;height:212px;width:2px;background:#ffffff;z-index:15;pointer-events:none;box-shadow:0 0 8px rgba(255,255,255,.5)}
.playhead:before{content:"";position:absolute;top:0;left:-5px;border-left:6px solid transparent;border-right:6px solid transparent;border-top:8px solid #e6be64}
.tr{height:34px;margin-bottom:6px;display:flex;align-items:center;position:relative}
.tr.clips{height:58px}
.tr-lbl{position:sticky;left:6px;z-index:12;width:24px;height:24px;border-radius:6px;background:rgba(15,18,26,.92);border:1px solid #2b3244;display:flex;align-items:center;justify-content:center;font-size:12px;margin-right:6px;flex:0 0 24px}
.clip-row{display:flex;align-items:center;gap:0;height:100%}
.fr{position:relative;height:54px;border-radius:7px;overflow:hidden;border:1.5px solid #30384a;background:#181d29;flex:0 0 auto;cursor:pointer;margin-right:2px}
.fr.sel{border-color:#e6be64;box-shadow:0 0 0 1.5px #e6be64}
.fr.weak{border-color:#ff5252}
.fr.chg:after{content:"";position:absolute;top:4px;right:4px;width:7px;height:7px;border-radius:50%;background:#4be88d}
.fr .th{width:100%;height:100%;background-size:cover;background-position:center;opacity:.88}
.fr .n{position:absolute;left:4px;bottom:3px;font-size:10px;font-weight:700;background:rgba(0,0,0,.72);padding:1px 4px;border-radius:4px;color:#f4f0e6}
.tbox{width:16px;height:16px;border-radius:4px;background:#e4e8f0;color:#111;font-size:10px;font-weight:900;display:flex;align-items:center;justify-content:center;margin:0 -9px;z-index:8;flex:0 0 16px;cursor:pointer;border:1px solid #0b0d12}
.tpill{position:absolute;height:24px;border-radius:5px;background:#6d5120;border:1px solid #e6be64;color:#fff6dc;font-size:10px;font-weight:700;padding:0 6px;display:flex;align-items:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;cursor:pointer}
.audbar{height:30px;border-radius:6px;background:linear-gradient(90deg,#1a4d3c,#216650,#1a4d3c);border:1px solid #3ec896;display:flex;align-items:center;padding:0 10px;font-size:11px;font-weight:700;color:#dcfff0;cursor:pointer;position:relative;overflow:hidden}
.audbar.orig{background:linear-gradient(90deg,#1c3552,#24466c,#1c3552);border-color:#5b9bd5;color:#dceeff}
.sfxp{position:absolute;height:24px;border-radius:5px;background:#9c4128;border:1px solid #ffad87;color:#fff2ec;font-size:10px;font-weight:700;padding:0 6px;display:flex;align-items:center;cursor:pointer;white-space:nowrap}
/* Bottom InShot Icon Dock */
.dock{height:66px;flex:0 0 66px;background:#11141c;border-top:1px solid #232836;display:grid;grid-template-columns:repeat(6,1fr);align-items:center;padding:4px 4px 8px}
.ditem{background:none;border:none;color:#cfd6e4;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;font-size:10.5px;font-weight:700;cursor:pointer;padding:4px 2px;border-radius:8px}
.ditem i{font-style:normal;font-size:19px;line-height:1}
.ditem:active,.ditem.on{background:rgba(230,190,100,.14);color:#f2cb72}
/* Bottom Pop-up Sheet */
.dim{position:fixed;inset:0;background:rgba(0,0,0,.62);z-index:30;display:none}
.sheet{position:fixed;left:0;right:0;bottom:0;max-height:74dvh;background:#141822;border-top:1.5px solid #2e364a;border-radius:16px 16px 0 0;z-index:31;display:none;flex-direction:column;overflow:hidden}
.sh-h{display:flex;align-items:center;justify-content:space-between;padding:10px 14px;border-bottom:1px solid #23293a}
.sh-h b{font-size:14px;color:#f5e6c4}
.sh-b{padding:12px 14px 22px;overflow-y:auto;display:flex;flex-direction:column;gap:10px}
.row{display:flex;gap:8px;align-items:center}
.row>*{flex:1}
input[type=text],input[type=number],select,textarea{width:100%;background:#0c0f16;color:#f3f0e8;border:1px solid #2d3548;border-radius:9px;padding:9px 10px;font-size:13px}
textarea{min-height:58px;resize:vertical}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{background:#1d2332;color:#dce2ef;border:1px solid #2f384e;border-radius:8px;padding:6px 10px;font-size:12px;font-weight:600;cursor:pointer}
.chip.on{background:#e6be64;color:#12141a;border-color:#e6be64}
.sw{width:26px;height:26px;border-radius:50%;border:2px solid #2f384e;cursor:pointer}
.sw.on{border-color:#fff;transform:scale(1.12)}
.btn{width:100%;border:none;border-radius:10px;padding:11px;font-size:13px;font-weight:800;cursor:pointer}
.btn.r{background:#e6be64;color:#12141a}.btn.s{background:#232a3b;color:#eef2fa}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.cand{aspect-ratio:9/16;border-radius:8px;border:1px solid #2f384e;background:#0d1017 center/cover no-repeat;position:relative;cursor:pointer;overflow:hidden}
.cand i{position:absolute;left:4px;bottom:4px;font-style:normal;font-size:10px;background:rgba(0,0,0,.74);color:#fff;padding:1px 5px;border-radius:4px}
.hint{font-size:11.5px;color:#939eb3;line-height:1.35}
.mini{font-size:11.5px;color:#c2cad9;display:flex;flex-direction:column;gap:4px}
.toast{position:fixed;top:56px;left:50%;transform:translateX(-50%);background:#1f2535;color:#fff;border:1px solid #e6be64;padding:8px 14px;border-radius:99px;font-size:12px;font-weight:700;z-index:50;display:none;white-space:nowrap}
</style></head><body>
<div class="top">
 <div class="top-l"><span class="top-t" id="ttl">V-Editor Pro</span><span class="bdg" id="sub"></span></div>
 <div class="top-r"><button class="ibtn" id="bUndo">↶</button><button class="ibtn" id="bRedo">↷</button><button class="ibtn" id="bSave">💾</button><button class="ibtn pri" id="bRender">🚀 Render</button></div>
</div>
<div class="stage">
 <div id="preview"><div id="pvmedia"></div><div id="pvtag"></div><div id="pvcap"></div></div>
 <div class="beats" id="beats"></div>
</div>
<div class="ctrl">
 <span class="tc" id="tc">0.0s / 0.0s</span>
 <div style="display:flex;gap:8px;align-items:center"><button class="playbtn" id="bPlay">▶</button><button class="ibtn" id="bLineAud" style="height:28px;font-size:11.5px">🔊 Suno</button></div>
 <span class="tc" id="fmtb">9:16 • Frame 1</span>
</div>
<div class="playhead"></div>
<div class="tl-wrap" id="tlWrap">
 <div class="tl-inner" id="tlInner">
  <div class="tr" id="trText"><div class="tr-lbl">T</div><div id="textRow" style="position:relative;height:100%"></div></div>
  <div class="tr clips" id="trClips"><div class="tr-lbl">🎞</div><div class="clip-row" id="strip"></div></div>
  <div class="tr" id="trAud"><div class="tr-lbl">🎤</div><div id="audTrack"></div></div>
  <div class="tr" id="trSfx"><div class="tr-lbl">🔊</div><div id="sfxRow" style="position:relative;height:100%"></div></div>
 </div>
</div>
<div class="dock">
 <button class="ditem" id="dRep"><i>🔄</i>Replace</button>
 <button class="ditem" id="dTxt"><i>✍️</i>Text</button>
 <button class="ditem" id="dAud"><i>🎤</i>Audio</button>
 <button class="ditem" id="dSfx"><i>🔊</i>SFX</button>
 <button class="ditem" id="dMot"><i>🎥</i>Motion</button>
 <button class="ditem" id="dFx"><i>⚡</i>FX/Look</button>
</div>
<div class="dim" id="dim"></div>
<div class="sheet" id="sheet"><div class="sh-h"><b id="shTitle">Edit</b><button class="ibtn" id="shClose">✕</button></div><div class="sh-b" id="sheetBody"></div></div>
<input type="file" id="file" accept="image/*,video/*" style="display:none">
<input type="file" id="afile" accept="audio/*,.mp3,.m4a,.wav,.ogg,.aac" style="display:none">
<input type="file" id="vrepfile" accept="audio/*,.mp3,.m4a,.wav,.ogg,.aac" style="display:none"><audio id="vAud" preload="auto" style="display:none"></audio>
<div class="toast" id="toast"></div>
<script>
var Q=new URLSearchParams(location.search),AUTH={c:Q.get("c"),p:Q.get("p"),e:Q.get("e"),s:Q.get("s")};
var P=null,CUR=0,BEAT=0,REPL=0,PREF={caption:false,look:false},UNDO=[],REDO=[],PLAYING=false,PLAY_T=null,PX_SEC=34;
var MOVES=[["","🤖 Auto"],["focus_push","🔍 Zoom"],["spotlight","🔦 Spotlight"],["mark","🖍 Marker"],["cutout_pop","🧍 Cutout"],["text_behind","🅰 Text peechhe"],["compare","⚔ VS"],["year","📅 Saal"],["counter","🔢 Ginti"],["freeze_frame","⏸ Freeze"],["speed_ramp","⏩ Speed ramp"],["plain","▫ Saaf"]];
var FONTS=["Poppins ExtraBold","Poppins Black","Archivo Black","Anton","Bebas Neue","Mukta ExtraBold","Khand","Hind","Kalam","VT Baloo"];
var TFONTS=[["","🤖 Auto"],["Poppins-Black.ttf","Poppins Black"],["DMSerifDisplay-Regular.ttf","Serif Editorial"],["Anton-Regular.ttf","Anton"],["ArchivoBlack-Regular.ttf","Archivo Black"],["BebasNeue-Regular.ttf","Bebas Neue"],["Mukta-ExtraBold.ttf","Mukta (हिंदी)"],["Khand-Bold.ttf","Khand (हिंदी)"]];
var TSTYLES=[["clean","✨ Clean (No Box)"],["","🤖 Auto"],["box","▭ Box"],["pill","💊 Pill"],["tape","🩹 Tape"],["torn","📄 Phata kagaz"],["stamp","🔴 Stamp"]];
var TCOLS=["#faf6ee","#e6be64","#ff3c3c","#3ce65a","#3caaff","#ff8c2a","#111111"];
var EASES=[["","🤖 Auto"],["linear","Seedha"],["ease","Smooth"],["cubic","Cubic"],["expo","Tez-shuru"],["back","Overshoot"],["bounce","Bounce"],["elastic","Spring"]];
var FXS=[["auto","🤖 Auto"],["","🚫 Koi nahi"],["glow","✨ Glow"],["halation","🔴 Halation"],["god_rays","☀ God rays"],["light_sweep","⚡ Sweep"],["dust","🌫 Dust"],["focus_pull","🎯 Focus"],["vhs","📼 VHS"],["crt","📺 CRT"],["rgb_split","🌈 RGB"],["shake_impact","💥 Shake"],["letterbox","🎬 Letterbox"]];
var SPEEDS=[["","1x"],["0.5","0.5x"],["0.75","0.75x"],["1.5","1.5x"],["2","2x"]];
var KFP=[["","🤖 Auto"],["in","🔍 Zoom in"],["out","🔎 Zoom out"],["left","⬅ Pan"],["right","➡ Pan"],["still","⏹ Still"]];
var SFXN=["whoosh","boom","impact","pop","click","ding","cash","typing","paper","riser","flash","glitch","rewind","heartbeat","tick","drone","swell"];
var COLS=[["peela","#ffdd00"],["safed","#ffffff"],["laal","#ff3c3c"],["hara","#3ce65a"],["neela","#3caaff"],["orange","#ff8c2a"],["aasmani","#00dcff"]];
var WORLDS=[["","🤖 Auto"],["dark","Andhera"],["paper","Kagaz"],["desk","Desk"],["news","Akhbaar"],["blueprint","Blueprint"],["studio","Studio"]];
var GRADES=[["","🤖 Auto"],["warm_doc","Garam doc"],["teal_orange","Teal-Orange"],["bw_accent","B&W + rang"],["faded_film","Purani film"],["punchy","Tez rang"],["cold_doc","Thanda"]];
function $(i){return document.getElementById(i)}
function toast(t,ms){var e=$("toast");e.textContent=t;e.style.display="block";clearTimeout(toast.t);toast.t=setTimeout(function(){e.style.display="none"},ms||2400)}
function esc(t){return String(t==null?"":t).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function api(a,b){b=b||{};b.auth=AUTH;return fetch("/veditor/api/"+a,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)}).then(function(r){return r.json()}).catch(function(e){return{ok:false,error:String(e)}})}
function media(fid,ext){return "/media/tg/"+encodeURIComponent(fid)+"."+ext}
function portrait(){return P&&P.mode!=="LONG"}
function snap(){if(!P)return;try{UNDO.push(JSON.stringify(P.lines));if(UNDO.length>25)UNDO.shift();REDO=[]}catch(e){}}
function tileCss(it){if(!it)return"";if(it.thumb)return"background-image:url('"+esc(it.thumb)+"')";if(it._data)return"background-image:url('"+esc(it._data)+"')";
 if(Number.isInteger(it.tile)&&P.sprite_fid&&P.sprite){var s=P.sprite,c=it.tile%s.cols,r=Math.floor(it.tile/s.cols),rows=Math.ceil(s.n/s.cols);
  return"background-image:url('"+media(P.sprite_fid,"jpg")+"');background-size:"+(s.cols*100)+"% "+(rows*100)+"%;background-position:"+(s.cols>1?c/(s.cols-1)*100:0)+"% "+(rows>1?r/(rows-1)*100:0)+"%"}
 if(it.type==="image"&&it.tg_file_id)return"background-image:url('"+media(it.tg_file_id,"jpg")+"')";return""}
function openSheet(title,html){$("shTitle").textContent=title;$("sheetBody").innerHTML=html;$("dim").style.display="block";$("sheet").style.display="flex"}
function closeSheet(){$("dim").style.display="none";$("sheet").style.display="none"}
$("dim").onclick=closeSheet;$("shClose").onclick=closeSheet;

function drawTimeline(){
 var st=$("strip"),txR=$("textRow"),sfR=$("sfxRow"),audT=$("audTrack");
 st.innerHTML="";txR.innerHTML="";sfR.innerHTML="";
 var weak=new Set((P.weak_lines||[]).map(Number)),xPos=0,totW=0;
 P.lines.forEach(function(l,i){
  var d=Math.max(0.8,(l.end-l.start)||2),w=Math.max(58,Math.round(d*PX_SEC));
  if(i>0){var tb=document.createElement("div");tb.className="tbox";tb.textContent="|";tb.onclick=function(ev){ev.stopPropagation();pick(i);openMotionSheet()};st.appendChild(tb)}
  var e=document.createElement("div");e.className="fr"+(i===CUR?" sel":"")+(weak.has(i+1)?" weak":"")+(l.changed?" chg":"");e.style.width=w+"px";
  e.innerHTML=(l.items.length?'<div class="th" style="'+tileCss(l.items[0])+'"></div>':'<div class="th" style="display:flex;align-items:center;justify-content:center;color:#ff8080;font-size:10px;font-weight:800">＋ BLANK</div>')+'<span class="n">'+(i+1)+" · "+d.toFixed(1)+"s</span>";
  e.onclick=function(){pick(i)};st.appendChild(e);
  var tagT=(l.shot&&l.shot.label!==undefined)?l.shot.label:(l.auto_label||"");
  if(tagT){var tp=document.createElement("div");tp.className="tpill";tp.style.left=xPos+"px";tp.style.width=Math.max(52,w-4)+"px";tp.textContent=tagT;tp.onclick=function(){pick(i);openTextSheet()};txR.appendChild(tp)}
  xPos+=w+2;totW=xPos;
 });
 txR.style.width=totW+"px";sfR.style.width=totW+"px";
 audT.innerHTML='<div class="audbar'+(P.voice_replace_fid?"":" orig")+'" style="width:'+Math.max(220,totW)+'px">'+(P.voice_replace_fid?"🎤 NEW VOICE REPLACED ✓":"🎤 ORIGINAL VOICEOVER")+' • BGM '+(P.music_volume||"Auto")+'</div>';
 audT.onclick=openAudioSheet;
 var sfxList=Array.isArray(P.sfx_edit)?P.sfx_edit:(P.sfx_auto||[]);
 var totDur=Math.max(1,P.duration||1);
 sfxList.forEach(function(s){
  var sx=Math.round((s.t/totDur)*totW);
  var sp=document.createElement("div");sp.className="sfxp";sp.style.left=sx+"px";sp.textContent="🔊 "+s.cat;sp.onclick=openSfxSheet;sfR.appendChild(sp);
 });
}
function drawBeats(){
 var b=$("beats"),l=P.lines[CUR];b.innerHTML="";if(!l)return;
 l.items.forEach(function(it,k){
  var el=document.createElement("button");el.className="bpill"+(k===BEAT?" on":"");el.setAttribute("style",tileCss(it));
  el.innerHTML="<span>"+(k+1)+"</span>";el.onclick=function(){BEAT=k;preview(it);drawBeats()};b.appendChild(el);
 });
 if(l.items.length<3){var add=document.createElement("button");add.className="bpill";add.textContent="＋";add.onclick=function(){openReplace(l.items.length)};b.appendChild(add)}
}
function applyLiveTransform(){
 var el=$("pvmedia").querySelector("img,video");if(!el||!P||!P.lines[CUR])return;
 var so=P.lines[CUR].shot||{};
 var z=so.no_zoom?1:(so.zoom_from||1);
 var px=(so.pan_x!=null?so.pan_x:0.5)-0.5,py=(so.pan_y!=null?so.pan_y:0.5)-0.5;
 el.style.objectFit=(so.fit_mode==="fit")?"contain":"cover";
 el.style.transition="transform 0.25s ease";
 el.style.transform="scale("+z+") translate("+(-px*30)+"%,"+(-py*30)+"%)";
}
function preview(it){
 var m=$("pvmedia");m.innerHTML="";
 if(!it){
  m.innerHTML='<button class="btn r" id="fillBlank" style="width:auto;padding:12px 18px;font-size:13px">＋ Blank Frame<br><span style="font-size:11px;font-weight:600">Tap karke Photo / Video / Map lagao</span></button>';
  $("fillBlank").onclick=function(ev){ev.stopPropagation();openReplace(0)};
  return;
 }
 if(it.type==="video"&&(it.tg_file_id||it.url)){var v=document.createElement("video");v.src=it.tg_file_id?media(it.tg_file_id,"mp4"):it.url;v.muted=true;v.autoplay=true;v.loop=true;v.playsInline=true;v.setAttribute("playsinline","");m.appendChild(v);applyLiveTransform();return}
 if(["map_3d","map_fly","card_news","card_stat","card_tweet","card_year"].indexOf(it.type)>=0){
  m.innerHTML='<div style="padding:16px;text-align:center;color:#f5e6c4;font-weight:700">🗺 '+esc(it.type.toUpperCase())+'<br><span class="hint">'+esc(it.place||it.headline||it.value||it.year||"")+'</span></div>';return;
 }
 var src=it._data||(it.tg_file_id?media(it.tg_file_id,"jpg"):(it.url||""));
 if(src){var im=document.createElement("img");im.src=src;m.appendChild(im);applyLiveTransform()}
 else{m.innerHTML='<div class="hint" style="padding:14px;text-align:center">'+(it.type==="ai_prompt"?"✨ AI Scene":"🖼 Visual")+"</div>"}
}
function syncPvTag(){
 var el=$("pvtag"),l=P.lines[CUR];if(!el||!l)return;var so=l.shot||{};
 var t=(so.label!==undefined)?so.label:(l.auto_label||"");
 if(!t){el.style.display="none";return}
 el.style.display="block";el.innerHTML=esc(t)+'<span class="tx" id="pvtagX">×</span>';
 el.style.left=((so.text_x!=null?so.text_x:0.5)*100)+"%";el.style.top=((so.text_y!=null?so.text_y:0.28)*100)+"%";
 $("pvtagX").onclick=function(ev){ev.stopPropagation();snap();l.shot=l.shot||{};l.shot.label="";l.changed=true;syncPvTag();drawTimeline();toast("🗑 Text hata diya")};
}
function pick(i,fromAud){
 CUR=Math.max(0,Math.min(P.lines.length-1,i));BEAT=0;var l=P.lines[CUR];
 drawTimeline();drawBeats();preview(l.items[0]);syncPvTag();
 $("pvcap").textContent=l.text;$("pvcap").style.color=(COLS.find(function(c){return c[0]===P.caption.color})||["","#ffdd00"])[1];
 $("tc").textContent=(l.start||0).toFixed(1)+"s / "+(P.duration||0).toFixed(1)+"s";
 $("fmtb").textContent=(portrait()?"9:16":"16:9")+" • Frame "+(CUR+1)+"/"+P.lines.length;
 var frs=$("strip").querySelectorAll(".fr");if(frs[CUR])frs[CUR].scrollIntoView({behavior:"smooth",inline:"center",block:"nearest"});if(!fromAud&&$("vAud")&&$("vAud").readyState>=1){try{$("vAud").currentTime=Math.max(0,l.start||0)}catch(e){}}
}
/* Direct On-Canvas Touch Drag + Double-Tap Edit */
(function(){var el=$("pvtag"),pv=$("preview"),drag=false;
 function mv(cx,cy){var r=pv.getBoundingClientRect();var nx=Math.max(0.1,Math.min(0.9,(cx-r.left)/r.width)),ny=Math.max(0.08,Math.min(0.78,(cy-r.top)/r.height));
  el.style.left=(nx*100)+"%";el.style.top=(ny*100)+"%";var l=P.lines[CUR];l.shot=l.shot||{};l.shot.text_x=+nx.toFixed(3);l.shot.text_y=+ny.toFixed(3);l.changed=true}
 el.addEventListener("pointerdown",function(e){if(e.target&&e.target.id==="pvtagX")return;snap();drag=true;el.setPointerCapture(e.pointerId)});
 el.addEventListener("pointermove",function(e){if(drag)mv(e.clientX,e.clientY)});
 el.addEventListener("pointerup",function(){if(drag){drag=false;drawTimeline();toast("📍 Position set!")}});
 el.addEventListener("dblclick",function(){openTextSheet()});
 $("pvcap").onclick=function(){openTextSheet()};
})();
/* Bottom Sheet Builders (InShot Tools) */
function openReplace(k){REPL=(k!=null?k:BEAT);
 openSheet("🔄 Replace Clip (Frame "+(CUR+1)+")",'<div class="chips"><button class="chip on" id="tS">🔎 Stock / Wiki</button><button class="chip" id="tP">📱 Phone Gallery</button><button class="chip" id="tA">✨ AI Scene</button><button class="chip" id="tM">🗺 Map / Card</button>'+(P.lines[CUR].items.length>1?'<button class="chip" id="tD" style="background:#5a1d1d">🗑 Delete Beat</button>':"")+'</div><div id="rb"></div>');
 $("tS").onclick=function(){rTab("S")};$("tP").onclick=function(){rTab("P")};$("tA").onclick=function(){rTab("A")};$("tM").onclick=function(){rTab("M")};
 if($("tD"))$("tD").onclick=function(){snap();P.lines[CUR].items.splice(BEAT,1);P.lines[CUR].changed=true;closeSheet();pick(CUR);toast("🗑 Clip hata di")};
 rTab("S")}
function rTab(t){["S","P","A","M"].forEach(function(x){if($("t"+x))$("t"+x).className="chip"+(x===t?" on":"")});var rb=$("rb");
 if(t==="S"){rb.innerHTML='<div class="row"><input type="text" id="q" placeholder="Search e.g. Ratan Tata, ISRO rocket"><button class="chip on" id="go" style="flex:0 0 auto">Khojo</button></div><div class="grid" id="res"></div>';
  $("go").onclick=function(){doSearch(1)};$("q").onkeydown=function(e){if(e.key==="Enter")doSearch(1)};$("q").focus()}
 if(t==="P"){rb.innerHTML='<button class="btn r" id="up">📱 Gallery se Photo / Video Chuno (19MB max)</button><div id="ups" class="hint"></div>';$("up").onclick=function(){$("file").click()}}
 if(t==="A"){rb.innerHTML='<textarea id="ap" placeholder="English scene likho e.g. ancient fort aerial view cinematic sunset"></textarea><button class="btn r" id="ag">✨ AI Photo Banao</button><div id="ar"></div>';$("ag").onclick=aiGen}
 if(t==="M"){rb.innerHTML='<select id="mcType"><option value="map_3d">🗺 3D Map (e.g. Gujarat, Delhi, USA)</option><option value="map_fly">✈️ Multi Fly-To Map (Jaipur -> Delhi -> MP)</option><option value="card_news">📰 Newspaper Card</option><option value="card_stat">📊 Stat / Number Card</option><option value="card_tweet">🐦 Tweet / X Card</option><option value="card_year">📅 Year Card</option></select>'+
  '<input type="text" id="mcMain" placeholder="Jagah / Headline / Number (e.g. Gujarat ya India -> China -> Russia)" style="margin-top:8px">'+
  '<input type="text" id="mcSub" placeholder="Highlight / Label / Subtitle (optional)" style="margin-top:8px">'+
  '<label class="hint" style="display:flex;gap:6px;align-items:center;margin-top:8px"><input type="checkbox" id="mcInd" checked> India States/Cities mode (Fly-To Map ke liye)</label>'+
  '<button class="btn r" id="mcGo" style="margin-top:10px">✓ Is Frame Par Lagao</button>';
  $("mcGo").onclick=function(){var tp=$("mcType").value,mn=$("mcMain").value.trim(),sb=$("mcSub").value.trim();if(!mn){toast("Pehle naam/text likho!");return}
   var it={type:tp,src:tp,place:mn,headline:mn,value:mn,body:mn,year:mn,highlight:sb,label:sb,subtitle:sb,india_mode:$("mcInd").checked};setItem(REPL,it)}}}
function setItem(k,it){snap();var l=P.lines[CUR];if(k>=l.items.length)l.items.push(it);else l.items[k]=it;l.changed=true;closeSheet();pick(CUR);toast("✓ Clip Replace ho gayi!")}
function doSearch(pg){var q=$("q").value.trim();if(!q)return;$("res").innerHTML='<div class="hint">Khoj raha hoon…</div>';
 api("search",{q:q,page:pg,fmt:P.mode}).then(function(r){var res=$("res");res.innerHTML="";(r.items||[]).forEach(function(it){var b=document.createElement("button");b.className="cand";b.style.backgroundImage="url('"+it.thumb+"')";b.innerHTML="<i>"+(it.type==="video"?"🎞 ":"🖼 ")+esc(it.src)+"</i>";b.onclick=function(){setItem(REPL,it)};res.appendChild(b)});if(!(r.items||[]).length)res.innerHTML='<div class="hint">Kuch nahi mila.</div>'})}
function aiGen(){var pr=$("ap").value.trim();if(!pr)return;$("ar").innerHTML='<div class="hint">AI photo ban rahi hai…</div>';
 api("ai",{prompt:pr,fmt:P.mode}).then(function(r){if(!r.ok){$("ar").innerHTML='<div class="hint">❌ '+esc(r.error||"fail")+"</div>";return}var it=r.item;if(r.img)it._data=r.img;$("ar").innerHTML=(r.img?'<img src="'+r.img+'" style="width:100%;border-radius:10px">':'<div class="hint">Render par banega.</div>')+'<button class="btn r" id="ause" style="margin-top:8px">✓ Ye Lagao</button>';$("ause").onclick=function(){setItem(REPL,it)}})}
function openTextSheet(){var l=P.lines[CUR];l.shot=l.shot||{};var so=l.shot;
 openSheet("✍️ Text & Caption (Frame "+(CUR+1)+")",
  '<label class="mini">Caption Text (spelling fix)<textarea id="lt">'+esc(l.text)+'</textarea></label>'+
  '<label class="mini">Screen Tag (video par drag bhi kar sakte ho)<div class="row"><input type="text" id="tgL" maxlength="28" placeholder="'+(l.auto_label||"e.g. ISRO")+'" value="'+esc(so.label||"")+'"><button class="chip" id="tgX" style="flex:0 0 auto">'+(so.label===""?"↩ Wapas":"🗑 Hatao")+'</button></div></label>'+
  '<div class="row"><select id="tgS">'+TSTYLES.map(function(x){return'<option value="'+x[0]+'"'+((so.tag_style||"")===x[0]?" selected":"")+'>'+x[1]+'</option>'}).join("")+'</select><select id="tgF">'+TFONTS.map(function(x){return'<option value="'+x[0]+'"'+((so.tag_font||"")===x[0]?" selected":"")+'>'+x[1]+'</option>'}).join("")+'</select></div>'+
  '<input type="text" id="yrT" maxlength="12" placeholder="📅 Saal / Number (optional)" value="'+esc(so.year||"")+'">');
 $("lt").oninput=function(){l.text=this.value;l.changed=true;$("pvcap").textContent=l.text};
 $("tgL").oninput=function(){so.label=this.value;if(!this.value)delete so.label;l.changed=true;syncPvTag();drawTimeline()};
 $("tgX").onclick=function(){snap();if(so.label==="")delete so.label;else so.label="";l.changed=true;syncPvTag();drawTimeline();openTextSheet()};
 $("tgS").onchange=function(){if(this.value)so.tag_style=this.value;else delete so.tag_style;l.changed=true};
 $("tgF").onchange=function(){if(this.value)so.tag_font=this.value;else delete so.tag_font;l.changed=true};
 $("yrT").oninput=function(){if(this.value)so.year=this.value;else delete so.year;l.changed=true};
}
function openAudioSheet(){
 P.audio_add=P.audio_add||[];
 var h='<button class="btn r" id="repVBtn">'+(P.voice_replace_fid?"🎤 Main Voice Replaced ✓ (Dobara Badlo)":"🎤 Replace Main Voice (MP3/WAV/M4A)")+'</button>'+
  '<label class="mini">🎵 BGM Volume: <b id="bgV">'+(P.music_volume!==""&&P.music_volume!=null?P.music_volume:"auto")+'</b><input type="range" id="bgm" min="0" max="60" value="'+(P.music_volume||12)+'"></label>'+
  '<button class="btn s" id="audUp">＋ Extra Audio / Music Jodo</button><div id="audL"></div>';
 openSheet("🎤 Audio & Voice Replace",h);
 $("repVBtn").onclick=function(){$("vrepfile").click()};
 $("audUp").onclick=function(){$("afile").click()};
 $("bgm").oninput=function(){P.music_volume=String(this.value);$("bgV").textContent=this.value;P._audChg=true;drawTimeline()};
 $("audL").innerHTML=P.audio_add.map(function(a,i){return'<div class="row"><span class="hint">🎵 '+esc(a.name)+' @ '+a.t+'s</span><button class="chip" data-ad="'+i+'" style="flex:0 0 auto">×</button></div>'}).join("");
 $("audL").querySelectorAll("[data-ad]").forEach(function(b){b.onclick=function(){P.audio_add.splice(+b.dataset.ad,1);P._audChg=true;openAudioSheet()}});
}
function openSfxSheet(){
 var ed=Array.isArray(P.sfx_edit),list=ed?P.sfx_edit:(P.sfx_auto||[]);
 var h='<div class="row"><button class="chip on" id="sfxAddNow">＋ Frame '+(CUR+1)+' par SFX Lagao</button><button class="chip" id="sfxAuto">🤖 Auto Reset</button></div>';
 list.slice().sort(function(a,b){return a.t-b.t}).forEach(function(x){var i=list.indexOf(x);
  h+='<div class="row" style="margin-top:4px">'+(ed?'<select data-sc="'+i+'">'+SFXN.map(function(n){return"<option"+(n===x.cat?" selected":"")+">"+n+"</option>"}).join("")+'</select><input type="number" step="0.1" data-st="'+i+'" value="'+(+x.t).toFixed(1)+'" style="max-width:72px"><button class="chip" data-sd="'+i+'" style="flex:0 0 auto">×</button>':'<span class="hint">🔊 '+esc(x.cat)+' @ '+(+x.t).toFixed(1)+'s</span>')+'</div>'});
 openSheet("🔊 Sound Effects (SFX Track)",h);
 $("sfxAddNow").onclick=function(){if(!Array.isArray(P.sfx_edit))P.sfx_edit=(P.sfx_auto||[]).map(function(x){return{t:x.t,cat:x.cat,gain:x.gain||0.5}});
  P.sfx_edit.push({t:+(P.lines[CUR].start+0.05).toFixed(2),cat:"whoosh",gain:0.6});playSfxDemo("whoosh");P._audChg=true;drawTimeline();openSfxSheet();toast("🔊 SFX jud gaya!")};
 $("sfxAuto").onclick=function(){P.sfx_edit=null;P._audChg=true;drawTimeline();openSfxSheet()};
 $("sheetBody").querySelectorAll("[data-sc]").forEach(function(e){e.onchange=function(){P.sfx_edit[+e.dataset.sc].cat=e.value;P._audChg=true;drawTimeline();playSfxDemo(e.value)}});
 $("sheetBody").querySelectorAll("[data-st]").forEach(function(e){e.onchange=function(){P.sfx_edit[+e.dataset.st].t=Math.max(0,+e.value||0);P._audChg=true;drawTimeline()}});
 $("sheetBody").querySelectorAll("[data-sd]").forEach(function(e){e.onclick=function(){P.sfx_edit.splice(+e.dataset.sd,1);P._audChg=true;drawTimeline();openSfxSheet()}});
}
function openMotionSheet(){var l=P.lines[CUR];l.shot=l.shot||{};var so=l.shot;
 openSheet("🎥 Fit, Zoom & Keyframe (Live Preview)",
  '<div class="row"><button class="chip'+(so.fit_mode!=="fit"?" on":"")+'" id="mFill">⬛ Full Fill</button><button class="chip'+(so.fit_mode==="fit"?" on":"")+'" id="mFit">📐 Fit Frame</button><button class="chip on" id="mKfPlay">◆ Test Keyframe</button></div>'+
  '<div class="row"><label class="mini">◆ Start Zoom: <b id="zfV">'+(so.zoom_from||1)+'x</b><input type="range" id="zf" min="0.8" max="2.2" step="0.05" value="'+(so.zoom_from||1)+'"></label><label class="mini">◆ End Zoom: <b id="ztV">'+(so.zoom_to||1.15)+'x</b><input type="range" id="zt" min="0.8" max="2.2" step="0.05" value="'+(so.zoom_to||1.15)+'"></label></div>'+
  '<div class="row"><label class="mini">⬅➡ Pan X<input type="range" id="pxS" min="0" max="1" step="0.05" value="'+(so.pan_x!=null?so.pan_x:0.5)+'"></label><label class="mini">⬆⬇ Pan Y<input type="range" id="pyS" min="0" max="1" step="0.05" value="'+(so.pan_y!=null?so.pan_y:0.5)+'"></label></div>'+
  '<div class="hint">Quick Keyframe Presets</div><div class="chips" id="kfC"></div>'+
  '<div class="row"><select id="kfE">'+EASES.map(function(x){return'<option value="'+x[0]+'"'+((so.ease||"")===x[0]?" selected":"")+'>Chaal: '+x[1]+'</option>'}).join("")+'</select></div>'+
  '<div class="hint">Effect Move & Speed</div><div class="chips" id="mvC"></div><div class="chips" id="spC"></div>');
 $("mFill").onclick=function(){so.fit_mode="fill";l.changed=true;applyLiveTransform();openMotionSheet()};
 $("mFit").onclick=function(){so.fit_mode="fit";l.changed=true;applyLiveTransform();openMotionSheet()};
 $("mKfPlay").onclick=function(){var el=$("pvmedia").querySelector("img,video");if(!el)return;
  var z0=so.zoom_from||1,z1=so.zoom_to||1.2;el.style.transition="none";el.style.transform="scale("+z0+")";
  setTimeout(function(){el.style.transition="transform 1.4s ease-in-out";el.style.transform="scale("+z1+")"},50);toast("◆ Keyframe live preview!")};
 MOVES.forEach(function(m){var b=document.createElement("button");b.className="chip"+((l.move||"")===m[0]?" on":"");b.textContent=m[1];b.onclick=function(){l.move=m[0];l.changed=true;drawTimeline();openMotionSheet()};$("mvC").appendChild(b)});
 KFP.forEach(function(x){var b=document.createElement("button");b.className="chip"+((so._kp||"")===x[0]?" on":"");b.textContent=x[1];b.onclick=function(){["zoom_from","zoom_to","pan_x","pan_y","no_zoom","_kp"].forEach(function(k){delete so[k]});if(x[0]==="in"){so.zoom_from=1;so.zoom_to=1.25}else if(x[0]==="out"){so.zoom_from=1.25;so.zoom_to=1}else if(x[0]==="left"){so.zoom_from=1.18;so.zoom_to=1.18;so.pan_x=0.8}else if(x[0]==="right"){so.zoom_from=1.18;so.zoom_to=1.18;so.pan_x=0.2}else if(x[0]==="still"){so.no_zoom=true}so._kp=x[0];l.changed=true;applyLiveTransform();drawTimeline();openMotionSheet()};$("kfC").appendChild(b)});
 SPEEDS.forEach(function(x){var b=document.createElement("button");b.className="chip"+(String(so.speed||"")===x[0]?" on":"");b.textContent=x[1];b.onclick=function(){if(x[0])so.speed=+x[0];else delete so.speed;l.changed=true;openMotionSheet()};$("spC").appendChild(b)});
 $("zf").oninput=function(){so.zoom_from=+this.value;delete so.no_zoom;$("zfV").textContent=this.value+"x";l.changed=true;applyLiveTransform()};
 $("zt").oninput=function(){so.zoom_to=+this.value;delete so.no_zoom;$("ztV").textContent=this.value+"x";l.changed=true;var el=$("pvmedia").querySelector("img,video");if(el){el.style.transform="scale("+this.value+")"}};
 $("pxS").oninput=function(){so.pan_x=+this.value;l.changed=true;applyLiveTransform()};
 $("pyS").oninput=function(){so.pan_y=+this.value;l.changed=true;applyLiveTransform()};
 $("kfE").onchange=function(){if(this.value)so.ease=this.value;else delete so.ease;l.changed=true};
}
function openFxSheet(){var l=P.lines[CUR];l.shot=l.shot||{};var so=l.shot;
 openSheet("⚡ FX, Look & Caption Style",
  '<div class="hint">Is Frame ka FX</div><div class="chips" id="fxC"></div>'+
  '<div class="hint">Poori Video ka Look (World + Grade)</div><div class="row"><select id="lkW">'+WORLDS.map(function(x){return'<option value="'+x[0]+'"'+((P.look.world||"")===x[0]?" selected":"")+'>'+x[1]+'</option>'}).join("")+'</select><select id="lkG">'+GRADES.map(function(x){return'<option value="'+x[0]+'"'+((P.look.grade||"")===x[0]?" selected":"")+'>'+x[1]+'</option>'}).join("")+'</select></div>'+
  '<div class="hint">Caption Font & Color</div><select id="capF"><option value="">🤖 Auto Font</option>'+FONTS.map(function(x){return'<option'+(P.caption.font===x?" selected":"")+'>'+x+'</option>'}).join("")+'</select><div class="chips" id="capC"></div>');
 FXS.forEach(function(x){var cur=("fx" in so)?so.fx:"auto";var b=document.createElement("button");b.className="chip"+(cur===x[0]?" on":"");b.textContent=x[1];b.onclick=function(){if(x[0]==="auto")delete so.fx;else so.fx=x[0];l.changed=true;openFxSheet()};$("fxC").appendChild(b)});
 COLS.forEach(function(x){var b=document.createElement("button");b.className="sw"+(P.caption.color===x[0]?" on":"");b.style.background=x[1];b.onclick=function(){P.caption.color=x[0];P._capChanged=true;$("pvcap").style.color=x[1];openFxSheet()};$("capC").appendChild(b)});
 $("lkW").onchange=function(){P._lkW=true;if(this.value)P.look.world=this.value};
 $("lkG").onchange=function(){P._lkG=true;if(this.value)P.look.grade=this.value};
 $("capF").onchange=function(){P.caption.font=this.value;P._capChanged=true};
}
/* Wire Dock + Top Controls + Uploads */
$("dRep").onclick=function(){openReplace(BEAT)};$("dTxt").onclick=openTextSheet;$("dAud").onclick=openAudioSheet;$("dSfx").onclick=openSfxSheet;$("dMot").onclick=openMotionSheet;$("dFx").onclick=openFxSheet;
$("bUndo").onclick=function(){if(!UNDO.length){toast("Kuch undo nahi");return}REDO.push(JSON.stringify(P.lines));P.lines=JSON.parse(UNDO.pop());pick(CUR);toast("↶ Undo")};
$("bRedo").onclick=function(){if(!REDO.length){toast("Kuch redo nahi");return}UNDO.push(JSON.stringify(P.lines));P.lines=JSON.parse(REDO.pop());pick(CUR);toast("↷ Redo")};
var AC=null,STOP_AT=null;
function playSfxDemo(cat){try{AC=AC||new(window.AudioContext||window.webkitAudioContext)();if(AC.state==="suspended")AC.resume();
 var o=AC.createOscillator(),g=AC.createGain(),now=AC.currentTime;o.connect(g);g.connect(AC.destination);
 if(cat==="ding"||cat==="cash"){o.type="sine";o.frequency.setValueAtTime(cat==="cash"?1200:880,now);o.frequency.exponentialRampToValueAtTime(1760,now+0.12);g.gain.setValueAtTime(0.35,now);g.gain.exponentialRampToValueAtTime(0.001,now+0.45);o.start(now);o.stop(now+0.46)}
 else if(cat==="boom"||cat==="impact"){o.type="triangle";o.frequency.setValueAtTime(140,now);o.frequency.exponentialRampToValueAtTime(32,now+0.35);g.gain.setValueAtTime(0.5,now);g.gain.exponentialRampToValueAtTime(0.001,now+0.4);o.start(now);o.stop(now+0.42)}
 else if(cat==="pop"||cat==="click"){o.type="sine";o.frequency.setValueAtTime(420,now);o.frequency.exponentialRampToValueAtTime(140,now+0.08);g.gain.setValueAtTime(0.4,now);g.gain.exponentialRampToValueAtTime(0.001,now+0.1);o.start(now);o.stop(now+0.11)}
 else{o.type="sawtooth";o.frequency.setValueAtTime(260,now);o.frequency.exponentialRampToValueAtTime(680,now+0.18);g.gain.setValueAtTime(0.22,now);g.gain.exponentialRampToValueAtTime(0.001,now+0.28);o.start(now);o.stop(now+0.3)}
}catch(e){}}
function loadVoiceAudio(){var a=$("vAud");if(!a||!P)return;var fid=P.voice_replace_fid||P.voice_fid;if(!fid)return;
 var u=media(fid,"mp3");if(a.dataset.u!==u){a.src=u;a.dataset.u=u;a.load()}}
$("vAud").ontimeupdate=function(){var a=$("vAud");if(!P||!P.lines.length)return;var ct=a.currentTime;
 if(STOP_AT!=null&&ct>=STOP_AT){a.pause();STOP_AT=null;PLAYING=false;$("bPlay").textContent="▶";return}
 $("tc").textContent=ct.toFixed(1)+"s / "+(P.duration||0).toFixed(1)+"s";
 for(var i=0;i<P.lines.length;i++){if(ct>=P.lines[i].start&&ct<P.lines[i].end){
  if(i!==CUR)pick(i,true);
  var its=P.lines[i].items||[];
  if(its.length>1){var bi=Math.min(its.length-1,Math.floor(((ct-P.lines[i].start)/Math.max(0.2,P.lines[i].end-P.lines[i].start))*its.length));if(bi!==BEAT){BEAT=bi;preview(its[bi]);drawBeats()}}
  break}}};
$("vAud").onended=function(){PLAYING=false;$("bPlay").textContent="▶";STOP_AT=null};
$("bPlay").onclick=function(){var a=$("vAud");loadVoiceAudio();STOP_AT=null;
 if(PLAYING){PLAYING=false;$("bPlay").textContent="▶";try{a.pause()}catch(e){}clearInterval(PLAY_T);return}
 PLAYING=true;$("bPlay").textContent="⏸";
 if(a&&a.src){try{if(P.lines[CUR])a.currentTime=Math.max(0,P.lines[CUR].start||0);a.play().catch(function(){toast("⚠️ Voice load nahi hui, silent play")})}catch(e){}}
 else{PLAY_T=setInterval(function(){if(!P||!P.lines.length)return;pick((CUR+1)%P.lines.length)},1600)}};
$("bLineAud").onclick=function(){var a=$("vAud");loadVoiceAudio();var l=P.lines[CUR];if(!l||!a||!a.src){toast("Voice available nahi");return}
 STOP_AT=l.end;PLAYING=true;$("bPlay").textContent="⏸";a.currentTime=Math.max(0,l.start||0);a.play().catch(function(){toast("Tap again to play audio")})};
$("file").onchange=function(){var f=this.files[0];this.value="";if(!f)return;if(f.size>19*1024*1024){toast("19 MB max",3000);return}
 toast("Upload ho raha hai…",6000);var fd=new FormData();fd.append("file",f);
 var qs="?c="+encodeURIComponent(AUTH.c)+"&p="+encodeURIComponent(AUTH.p)+"&e="+AUTH.e+"&s="+AUTH.s;
 fetch("/veditor/api/upload"+qs,{method:"POST",body:fd}).then(function(r){return r.json()}).then(function(r){if(!r.ok){toast("❌ "+(r.error||"fail"),3500);return}
  var it=r.item;if(it.type==="image"){var rd=new FileReader();rd.onload=function(){it._data=rd.result;setItem(REPL,it)};rd.readAsDataURL(f)}else setItem(REPL,it)}).catch(function(e){toast("❌ "+e)})};
$("afile").onchange=function(){var f=this.files[0];this.value="";if(!f)return;if(f.size>19*1024*1024){toast("19 MB max",3000);return}
 toast("Audio upload ho raha hai…",6000);var fd=new FormData();fd.append("file",f);
 var qs="?c="+encodeURIComponent(AUTH.c)+"&p="+encodeURIComponent(AUTH.p)+"&e="+AUTH.e+"&s="+AUTH.s;
 fetch("/veditor/api/upload"+qs,{method:"POST",body:fd}).then(function(r){return r.json()}).then(function(r){if(!r.ok||!r.audio){toast("❌ "+(r.error||"fail"),3500);return}
  P.audio_add=P.audio_add||[];P.audio_add.push({tg_file_id:r.audio.tg_file_id,name:r.audio.name,t:+(P.lines[CUR]?P.lines[CUR].start:0).toFixed(2),gain:1,dur:0});P._audChg=true;openAudioSheet();toast("✓ Extra audio jud gaya!")})};
$("vrepfile").onchange=function(){var f=this.files[0];this.value="";if(!f)return;if(f.size>19*1024*1024){toast("19 MB max",3000);return}
 toast("🎤 Nayi main voice upload ho rahi hai…",8000);var fd=new FormData();fd.append("file",f);
 var qs="?c="+encodeURIComponent(AUTH.c)+"&p="+encodeURIComponent(AUTH.p)+"&e="+AUTH.e+"&s="+AUTH.s+"&kind=audio";
 fetch("/veditor/api/upload"+qs,{method:"POST",body:fd}).then(function(r){return r.json()}).then(function(r){if(!r.ok||!r.audio){toast("❌ "+(r.error||"fail"),3500);return}
  P.voice_replace_fid=r.audio.tg_file_id;P._audChg=true;drawTimeline();openAudioSheet();toast("✅ Nayi Main Voice Set!")})};
function payload(){var p=JSON.parse(JSON.stringify(P));p.lines.forEach(function(l){l.items.forEach(function(it){delete it._data});if(l.shot)delete l.shot._kp});return{project:p,prefs:{caption:PREF.caption,look:PREF.look}}}
$("bSave").onclick=function(){toast("Saving…");api("save",payload()).then(function(r){toast(r.ok?"✓ Saved":"❌ "+(r.error||"fail"))})};
$("bRender").onclick=function(){var n=P.lines.filter(function(l){return l.changed}).length;if(!confirm("Render karun? "+n+" frame badle hain"+(P._audChg?" + audio badla":"")+". Nayi video Telegram par aayegi."))return;
 toast("🚀 Render shuru…");api("render",payload()).then(function(r){toast(r.ok?"🚀 Render shuru – Telegram dekho!":"❌ "+(r.error||"fail"),4000)})};
api("load").then(function(r){if(!r.ok){document.body.innerHTML="<p style='padding:20px'>❌ "+esc(r.error||"load fail")+"</p>";return}
 P=r.project;P.caption=P.caption||{};P.look=P.look||{};
 $("ttl").textContent=P.title||"V-Editor Pro";
 var sc=P.score;$("sub").textContent=(sc!=null?sc+"/100":"Edit");$("sub").className="bdg "+(sc>=85?"ok":(sc!=null?"bad":""));
 if(!portrait())$("preview").className="land";
 loadVoiceAudio();var fw=(P.weak_lines||[])[0];pick(fw?Math.max(0,Math.min(P.lines.length-1,fw-1)):0)});
</script></body></html>`;


// ============================================================================
// v6.11: NIGHT BATCH FACTORY (nb*) — Raat ko auto-generate, subah best publish
// ============================================================================
const NB_STATE_PATH = "/contents/seekha/night_batch.json";
const NB_VIRAL_CATS = ["animals", "chor", "science", "news", "karma", "sports", "shocking", "space"];
const NB_SERIES_KEYS = ["chori_kaand", "police_kaand", "instant_karma", "shocking_moments", "janwar_kaand"];
const NB_FACT_POOL = [
  "Duniya ke sabse hairan karne wale space secrets aur NASA discoveries",
  "Indian Army aur defence technology ke sabse khatarnak weapons",
  "Samundar ki gehrai me mile sabse ajeeb aur rahasyamayi jeev",
  "Duniya ki sabse badi business companies ke chupe hue secrets",
  "Human body ke wo 5 scientific facts jo 99% log nahi jaante",
  "Itihaas ke sabse bade unsolved mysteries aur khoj",
  "Future AI aur robotics technology jo duniya badal rahi hai",
  "Duniya ke sabse khatarnak airports, bridges aur engineering wonders",
  "Sports history ke sabse impossible world records aur comebacks",
  "Nature aur wildlife ke sabse shocking survival skills",
  "Bharat ke sabse rahasyamayi mandir aur purani engineering",
  "Billionaires aur tech founders ki shock karne wali kahaniyan",
  "Duniya ke sabse ajeeb kanoon aur deshon ke anokhe niyam",
  "Cyber crime, hacking aur digital security ke asli kaand",
];
const NB_LONG_DOC_POOL = [
  "Duniya ke sabse bade unsolved science aur space mysteries ka poora sach",
  "Bharat ki sabse badi defence aur ISRO milestones ki poori kahani",
  "Duniya ke sabse bade business frauds aur corporate scams ka breakdown",
  "Samundar ki sabse gehri jagah Mariana Trench ke asli raaz",
];

function nbDefault() {
  return { enabled: true, viral: 10, facts: 10, longs: 3, hour_ist: 23, min_ist: 30, last_date: "", last_queued: 0 };
}

async function nbRead(env) {
  const cur = await readGhJson(env, NB_STATE_PATH, nbDefault());
  const nb = Object.assign(nbDefault(), cur.data || {});
  return { nb, sha: cur.sha };
}

async function nbWrite(env, nb, sha, msg) {
  let ok = await writeGhJson(env, NB_STATE_PATH, nb, sha, msg);
  if (!ok) {
    const fresh = await readGhJson(env, NB_STATE_PATH, nbDefault());
    ok = await writeGhJson(env, NB_STATE_PATH, nb, fresh.sha, msg + " (retry)");
  }
  return ok;
}

function nbIstNow(nowMs = Date.now()) {
  const ist = new Date(nowMs + 330 * 60 * 1000);
  return {
    today: ist.toISOString().slice(0, 10),
    h: ist.getUTCHours(),
    m: ist.getUTCMinutes(),
    dayNum: Math.floor((nowMs + 330 * 60 * 1000) / 86400000),
  };
}

function nbBuildItems(nb, dayNum = 0) {
  const items = [];
  const nViral = Math.max(0, Math.min(15, Number(nb.viral) || 0));
  const nFacts = Math.max(0, Math.min(15, Number(nb.facts) || 0));
  const nLongs = Math.max(0, Math.min(6, Number(nb.longs) || 0));
  const nowTs = Date.now();

  // 1) Long videos first (2 Viral Series + remaining Fact Long Documentary)
  const nSeries = Math.min(nLongs, Math.max(1, nLongs - 1));
  for (let i = 0; i < nSeries; i++) {
    const sk = NB_SERIES_KEYS[(dayNum + i) % NB_SERIES_KEYS.length];
    items.push({ script: `SERIES_MODE: ${sk}`, mode: "LONG", ts: nowTs + items.length });
  }
  for (let i = 0; i < nLongs - nSeries; i++) {
    const ltopic = NB_LONG_DOC_POOL[(dayNum + i) % NB_LONG_DOC_POOL.length];
    items.push({ script: `LONG\nLONG_DOC: ${ltopic} (Day ${dayNum % 100 + 1})`, mode: "LONG", ts: nowTs + items.length });
  }

  // 2) ViralClip Shorts (X/Twitter + Reddit auto-fallback, clean mode without stickers)
  for (let i = 0; i < nViral; i++) {
    const cat = NB_VIRAL_CATS[(dayNum + i) % NB_VIRAL_CATS.length];
    const sc = `VIRAL_CLIP: xsearch:${cat}\nCATEGORY: ${cat}\nTITLE_HINT: Viral ${cat} moment #${i + 1}`;
    items.push({ script: sc, mode: "SHORT", ts: nowTs + items.length });
  }

  // 3) Fact Shorts (fresh unique topics)
  for (let i = 0; i < nFacts; i++) {
    const topic = NB_FACT_POOL[(dayNum * 3 + i) % NB_FACT_POOL.length];
    items.push({ script: `TOPIC: ${topic} — naya angle #${i + 1} (${dayNum % 100 + 1})`, mode: "SHORT", ts: nowTs + items.length });
  }
  return items;
}

async function nbRunNow(env, chatId, nb, sha, today, dayNum, reason = "auto") {
  const items = nbBuildItems(nb, dayNum);
  if (!items.length) return { ok: false, count: 0 };
  const ok = await enqueueOrStart(env, items);
  if (ok) {
    nb.last_date = today;
    nb.last_queued = items.length;
    await nbWrite(env, nb, sha, `night_batch ${reason} ${today} (${items.length} videos)`);
    if (chatId) {
      await tgReply(
        env.TG_TOKEN, chatId,
        `🌙 *Night Batch Shuru!* (${items.length} videos queue me)\n` +
        `• 🎬 ViralClip Shorts: ${nb.viral}\n` +
        `• 🧠 Fact Shorts: ${nb.facts}\n` +
        `• 📺 Long Videos: ${nb.longs}\n\n` +
        `Subah sabhi videos Telegram par 1-tap Publish/Schedule cards ke saath taiyaar milengi — best chun ke schedule kar lijiye!`,
        true
      );
    }
  }
  return { ok, count: items.length };
}

async function nbTick(env) { return; // v7.8: Night Batch permanently removed (sirf Auto-Pilot)
  const { nb, sha } = await nbRead(env);
  if (!nb.enabled) return;
  const { today, h, m, dayNum } = nbIstNow();
  if (nb.last_date === today) return;
  const targetMin = (Number(nb.hour_ist) || 23) * 60 + (Number(nb.min_ist) || 30);
  const nowMin = h * 60 + m;
  // Trigger window: 11:30 PM IST se 11:59 PM IST (same IST day)
  if (nowMin >= targetMin && nowMin < targetMin + 29) {
    const chatId = String(env.ALLOWED_CHAT_ID || "").trim();
    await nbRunNow(env, chatId, nb, sha, today, dayNum, "cron");
  }
}

function nbPanelText(nb) {
  const st = nb.enabled ? "✅ ON" : "⏸️ OFF";
  const tot = (Number(nb.viral) || 0) + (Number(nb.facts) || 0) + (Number(nb.longs) || 0);
  const hh = String(nb.hour_ist ?? 23).padStart(2, "0");
  const mm = String(nb.min_ist ?? 30).padStart(2, "0");
  return (
    `🌙 *Night Batch Factory (v6.11)*\n` +
    `Status: *${st}* (Roz ${hh}:${mm} IST)\n` +
    `• 🎬 ViralClip Shorts: *${nb.viral}* (clean mode, bina stickers)\n` +
    `• 🧠 Fact Shorts: *${nb.facts}*\n` +
    `• 📺 Long Videos: *${nb.longs}* (Series + Fact Documentary)\n` +
    `• 📦 Total: *${tot} videos/raat* (sab approval cards ke saath aayengi)\n` +
    (nb.last_date ? `• 🕒 Aakhri batch: ${nb.last_date} (${nb.last_queued || 0} videos)\n` : "") +
    `\nSubah best 3 Fact + 3 ViralClip + 2 Long chun kar 1-tap schedule kar lijiye.`
  );
}

function nbPanelKb(nb) {
  const isH = Number(nb.viral) === 10 && Number(nb.facts) === 10 && Number(nb.longs) === 3;
  const isM = Number(nb.viral) === 5 && Number(nb.facts) === 5 && Number(nb.longs) === 2;
  const isL = Number(nb.viral) === 3 && Number(nb.facts) === 3 && Number(nb.longs) === 2;
  return {
    inline_keyboard: [
      [
        { text: nb.enabled ? "⏸️ Night Batch BAND Karo" : "✅ Night Batch CHALU Karo", callback_data: "nb:toggle" },
        { text: "🚀 Abhi Chala Do", callback_data: "nb:runnow" },
      ],
      [{ text: `${isH ? "✅ " : "📦 "}Heavy (10 Viral + 10 Fact + 3 Long)`, callback_data: "nb:preset:10:10:3" }],
      [
        { text: `${isM ? "✅ " : "⚖️ "}Medium (5+5+2)`, callback_data: "nb:preset:5:5:2" },
        { text: `${isL ? "✅ " : "⚡ "}Light (3+3+2)`, callback_data: "nb:preset:3:3:2" },
      ],
    ],
  };
}

async function handleNightBatchCommand(env, chatId) {
  const { nb } = await nbRead(env);
  await tgApi(env, "sendMessage", {
    chat_id: chatId,
    text: nbPanelText(nb),
    parse_mode: "Markdown",
    reply_markup: nbPanelKb(nb),
  });
}

async function handleNightBatchCallback(env, cq) {
  const chatId = String((cq.message && cq.message.chat && cq.message.chat.id) || env.ALLOWED_CHAT_ID || "");
  const msgId = cq.message && cq.message.message_id;
  const data = String(cq.data || "");
  let toast = "✅ Updated";

  const { nb, sha } = await nbRead(env);
  let savedOk = true;
  if (data === "nb:toggle") {
    nb.enabled = !nb.enabled;
    savedOk = await nbWrite(env, nb, sha, `night_batch toggle ${nb.enabled ? "on" : "off"}`);
    toast = nb.enabled ? "✅ Night Batch ON" : "⏸️ Night Batch OFF";
  } else if (data.startsWith("nb:preset:")) {
    const parts = data.split(":");
    nb.viral = Number(parts[2]) || 0;
    nb.facts = Number(parts[3]) || 0;
    nb.longs = Number(parts[4]) || 0;
    savedOk = await nbWrite(env, nb, sha, `night_batch preset ${nb.viral}/${nb.facts}/${nb.longs}`);
    toast = `✅ Preset saved: ${nb.viral}+${nb.facts}+${nb.longs}`;
  } else if (data === "nb:runnow") {
    await tgApi(env, "answerCallbackQuery", { callback_query_id: cq.id, text: "🚀 Night Batch shuru ho raha hai..." });
    const { today, dayNum } = nbIstNow();
    const res = await nbRunNow(env, chatId, nb, sha, today, dayNum, "manual");
    if (!res.ok) {
      await tgReply(env.TG_TOKEN, chatId, "❌ Night Batch queue trigger fail hua — GH_TOKEN / GH_REPO check karein.", true);
    }
    return;
  }
  await tgApi(env, "answerCallbackQuery", { callback_query_id: cq.id, text: savedOk ? toast : "⚠️ Save fail (GH_TOKEN check karein)" });
  const editPayload = {
    chat_id: chatId,
    text: nbPanelText(nb) + (savedOk ? "" : "\n\n⚠️ GitHub save fail hua — GH_TOKEN check karein."),
    parse_mode: "Markdown",
    reply_markup: nbPanelKb(nb),
  };
  if (msgId) {
    const er = await tgApi(env, "editMessageText", { ...editPayload, message_id: msgId });
    if (!er.ok) await tgApi(env, "sendMessage", editPayload);
  } else {
    await tgApi(env, "sendMessage", editPayload);
  }
}


// =========================================================================
// v6.33: DUAL 15-VIDEO CATEGORY SPRINT BRAIN (FACT + VIRAL) + 80+ QC GATE
// =========================================================================
const SPRINT_PATH = "/contents/seekha/category_sprint.json";
const QC_RETRY_PATH = "/contents/seekha/qc_retry_state.json";
const SPRINT_ORDER = ["legends", "army", "science", "history", "business", "technology", "mystery", "crime", "sports", "news"];
const VIRAL_SPRINT_ORDER = ["crime", "science", "history", "animals"];
const SPRINT_TARGET = 30;                       // v8.3: ek category ki 30 video, phir views dekh kar faisla

function sprintDefault() {
  return {
    active_idx: 0,
    active_cat: SPRINT_ORDER[0],
    target: SPRINT_TARGET,
    viral_active_idx: 0,
    viral_active_cat: VIRAL_SPRINT_ORDER[0],
    viral_target: SPRINT_TARGET,
    videos: [],
    viral_videos: [],
    history: [],
    viral_history: [],
    last_subs: 0,
    last_check_day: "",
  };
}

async function sprintRead(env) {
  const cur = await readGhJson(env, SPRINT_PATH, sprintDefault());
  const d = Object.assign(sprintDefault(), cur.data || {});
  if (!Array.isArray(d.videos)) d.videos = [];
  if (!Array.isArray(d.viral_videos)) d.viral_videos = [];
  if (!Array.isArray(d.history)) d.history = [];
  if (!Array.isArray(d.viral_history)) d.viral_history = [];
  return { data: d, sha: cur.sha };
}

async function sprintRecordPublished(env, payload) {
  try {
    const vid = String(payload.yt_video_id || "").trim();
    if (!vid) return;
    const { data, sha } = await sprintRead(env);
    // v8.3: Auto-Pilot ki fact video us waqt ki sprint category (jaise LEGENDS) me gini jaaye – tool ka apna
    // andaaza (business/history) nahi, warna 30 ki ginti kabhi poori nahi hoti
    const _apFact = String(payload.ap_job || "") && !/\|viral\|/.test(String(payload.ap_job || "") + "|");
    const cat = String((_apFact && data.active_cat) || payload.category || data.active_cat || "science").toLowerCase();
    const isViralCat = false;                    // v8.3: viral clip band – science/history/crime SHORT ab fact sprint me gine
    const bucket = isViralCat ? "viral_videos" : "videos";
    if (data[bucket].some(x => x && x.vid === vid)) return;
    data[bucket].push({
      vid,
      cat,
      title: String(payload.title || "").slice(0, 90),
      mode: String(payload.mode || "SHORT").toUpperCase(),
      ts: Date.now(),
      views: 0,
    });
    data[bucket] = data[bucket].slice(-200);
    await writeGhJson(env, SPRINT_PATH, data, sha, `v6.33 sprint record ${vid}`);
  } catch (e) {
    console.log("sprintRecordPublished err:", e);
  }
}

async function sprintStatusText(env) {
  const { data } = await sprintRead(env);
  const act = data.active_cat || SPRINT_ORDER[0];
  const actVids = data.videos.filter(x => x && x.cat === act);
  const avg = actVids.length ? Math.round(actVids.reduce((a, b) => a + Number(b.views || 0), 0) / actVids.length) : 0;
  const vact = data.viral_active_cat || VIRAL_SPRINT_ORDER[0];
  const vVids = data.viral_videos.filter(x => x && x.cat === vact);
  const vavg = vVids.length ? Math.round(vVids.reduce((a, b) => a + Number(b.views || 0), 0) / vVids.length) : 0;
  return (
    `🏁 Category Sprint Status (v6.33 — 8 Videos/Day)\n\n` +
    `📚 Fact Sprint (2 Long + 6 Short/day): ${act.toUpperCase()} (${actVids.length}/${data.target || SPRINT_TARGET}) | Avg Views: ${avg}\n` +
    `🎬 Viral Clip Sprint (2/day): ${vact.toUpperCase()} (${vVids.length}/${data.viral_target || SPRINT_TARGET}) | Avg Views: ${vavg}\n` +
    `👥 Last Channel Subs: ${data.last_subs || 0}\n` +
    `🔄 Fact Order: ${SPRINT_ORDER.join(" → ")}\n` +
    `🔄 Viral Order: ${VIRAL_SPRINT_ORDER.join(" → ")}\n\n` +
    `Commands: /sprint check (views sync) • /sprint next (agli fact category)`
  );
}

async function sprintForceNext(env) {
  const { data, sha } = await sprintRead(env);
  const prev = data.active_cat;
  data.active_idx = (Number(data.active_idx || 0) + 1) % SPRINT_ORDER.length;
  data.active_cat = SPRINT_ORDER[data.active_idx];
  await writeGhJson(env, SPRINT_PATH, data, sha, `v6.33 sprint switch ${prev} -> ${data.active_cat}`);
  return `🔄 Fact Category Sprint switched: ${prev.toUpperCase()} → ${data.active_cat.toUpperCase()} (target: ${data.target || SPRINT_TARGET} videos)`;
}

async function pickHottestTrendCategory(env, excludeCat = "") {
  // v7.10: Live YouTube trend scan across Fact categories to pick whichever is getting highest viral views right now
  const pool = ["legends", "army", "facts", "business", "tech", "influencer", "movies", "socialnews"]
    .filter(c => c !== String(excludeCat || "").toLowerCase() && TREND_CATEGORIES[c]);
  const candidates = pool.slice(0, 5); // <= 25 subrequests total (Cloudflare 50-limit safe)
  let best = null;
  for (const cat of candidates) {
    try {
      const scanRes = await scanCompetitorTrends(env, cat, [], "SHORT", 2);
      const items = Array.isArray(scanRes) ? scanRes : ((scanRes && scanRes.items) || []);
      if (!items.length) continue;
      const top3 = items.slice(0, 3);
      const avgViews = Math.round(top3.reduce((a, b) => a + Number(b.views || 0), 0) / top3.length);
      const maxOutlier = Math.max(...top3.map(x => Number(x.outlierMult || 1)));
      const score = avgViews * Math.min(5, Math.max(1, maxOutlier / 2));
      if (!best || score > best.score) {
        best = { cat, avgViews, maxOutlier: Number(maxOutlier.toFixed(1)), topTitle: String((top3[0] && top3[0].title) || "").slice(0, 65), score };
      }
    } catch (e) {
      console.log("pickHottestTrendCategory err:", cat, e);
    }
  }
  return best;
}

async function sprintCheckViewsAndSwitch(env, force = false) {
  try {
    if (!env.YOUTUBE_KEY) return "⚠️ YOUTUBE_KEY set nahi hai.";
    const istDay = new Date(Date.now() + IST_OFFSET_MS).toISOString().slice(0, 10);
    const { data, sha } = await sprintRead(env);
    if (!force && data.last_check_day === istDay) return "";
    const act = data.active_cat || SPRINT_ORDER[0];
    const actVids = data.videos.filter(x => x && x.cat === act);
    const vact = data.viral_active_cat || VIRAL_SPRINT_ORDER[0];
    const vActVids = data.viral_videos.filter(x => x && x.cat === vact);
    if (!actVids.length && !vActVids.length) {
      if (force) return `🏁 Sprint (${act.toUpperCase()} / Viral: ${vact.toUpperCase()}): abhi 0 published videos tracked hain (YouTube upload hote hi auto-track shuru hoga).`;
      return "";
    }
    const ids = [...actVids.slice(-30), ...vActVids.slice(-20)].map(x => x.vid).filter(Boolean);
    if (ids.length) {
      const vr = await fetch(`https://www.googleapis.com/youtube/v3/videos?part=statistics&id=${encodeURIComponent(ids.join(","))}&key=${encodeURIComponent(env.YOUTUBE_KEY)}`);
      if (vr.ok) {
        const vj = await vr.json();
        const vmap = {};
        for (const it of (vj.items || [])) vmap[it.id] = Number((it.statistics && it.statistics.viewCount) || 0);
        for (const v of data.videos) { if (v && vmap[v.vid] !== undefined) v.views = vmap[v.vid]; }
        for (const v of data.viral_videos) { if (v && vmap[v.vid] !== undefined) v.views = vmap[v.vid]; }
      }
    }
    let curSubs = data.last_subs || 0;
    const chId = (env.YT_CHANNEL_ID || "").trim();
    if (chId) {
      try {
        const cr = await fetch(`https://www.googleapis.com/youtube/v3/channels?part=statistics&id=${encodeURIComponent(chId)}&key=${encodeURIComponent(env.YOUTUBE_KEY)}`);
        if (cr.ok) {
          const cj = await cr.json();
          const c0 = (cj.items || [])[0];
          if (c0 && c0.statistics && c0.statistics.subscriberCount) curSubs = Number(c0.statistics.subscriberCount);
        }
      } catch (e) {}
    }
    const subDelta = curSubs - Number(data.last_subs || 0);
    const updatedAct = data.videos.filter(x => x && x.cat === act);
    const avgViews = Math.round(updatedAct.reduce((a, b) => a + Number(b.views || 0), 0) / Math.max(1, updatedAct.length));
    const prevAvgs = data.history.map(h => Number(h.avg_views || 0)).filter(x => x > 0);
    const baseline = prevAvgs.length ? Math.round(prevAvgs.reduce((a, b) => a + b, 0) / prevAvgs.length) : 1200;

    const updVAct = data.viral_videos.filter(x => x && x.cat === vact);
    const vAvg = Math.round(updVAct.reduce((a, b) => a + Number(b.views || 0), 0) / Math.max(1, updVAct.length));
    const vPrev = data.viral_history.map(h => Number(h.avg_views || 0)).filter(x => x > 0);
    const vBase = vPrev.length ? Math.round(vPrev.reduce((a, b) => a + b, 0) / vPrev.length) : 1200;

    let msg =
      `📊 Dual Sprint Auto-Report (v6.33)\n` +
      `📚 Fact (${act.toUpperCase()}): ${updatedAct.length}/${data.target || SPRINT_TARGET} | Avg Views: ${avgViews} (Base: ${baseline})\n` +
      `🎬 Viral (${vact.toUpperCase()}): ${updVAct.length}/${data.viral_target || SPRINT_TARGET} | Avg Views: ${vAvg} (Base: ${vBase})\n` +
      `👥 Subs: ${curSubs} (${subDelta >= 0 ? "+" : ""}${subDelta})`;

    const targetN = Number(data.target || SPRINT_TARGET);
    if (updatedAct.length >= targetN) {
      const win = avgViews >= Math.max(1200, Math.round(baseline * 1.15));
      const secondChance = !win && data.second_chance_cat !== act;      // v8.3: na chali -> ek baar aur 30, phir switch
      data.history.push({ cat: act, count: updatedAct.length, avg_views: avgViews, sub_delta: subDelta, decision: win ? "continue" : (secondChance ? "second_chance" : "switch"), day: istDay });
      if (win) {
        data.target = targetN + SPRINT_TARGET;
        data.second_chance_cat = "";
        msg += `\n\n✅ Fact Decision: ${act.toUpperCase()} achha chal rahi hai — BAND NAHI hogi, agle ${SPRINT_TARGET} videos bhi ${act.toUpperCase()} continue!`;
      } else if (secondChance) {
        data.target = targetN + SPRINT_TARGET;
        data.second_chance_cat = act;
        msg += `\n\n🔁 Fact Decision: ${act.toUpperCase()} abhi utni nahi chali — EK MAUKA aur: agle ${SPRINT_TARGET} videos bhi ${act.toUpperCase()}. Phir bhi na chali to dusri category.`;
      } else {
        data.second_chance_cat = "";
        const hot = await pickHottestTrendCategory(env, act);
        if (hot && hot.cat) {
          data.active_cat = hot.cat;
          const hi = SPRINT_ORDER.indexOf(hot.cat);
          data.active_idx = hi >= 0 ? hi : (Number(data.active_idx || 0) + 1) % SPRINT_ORDER.length;
          data.target = SPRINT_TARGET;
          msg += `\n\n🔥 Smart Trend Switch: Abhi YouTube par *${hot.cat.toUpperCase()}* sabse zyada viral chal rahi hai (avg ${hot.avgViews} views, ${hot.maxOutlier}x breakout) — ab agle ${SPRINT_TARGET} videos ${hot.cat.toUpperCase()} par switch!`;
        } else {
          data.active_idx = (Number(data.active_idx || 0) + 1) % SPRINT_ORDER.length;
          data.active_cat = SPRINT_ORDER[data.active_idx];
          data.target = SPRINT_TARGET;
          msg += `\n\n🔄 Fact Decision: Ab ${data.active_cat.toUpperCase()} (${SPRINT_TARGET} videos) par switch!`;
        }
      }
    }
    const vTargetN = Number(data.viral_target || SPRINT_TARGET);
    if (updVAct.length >= vTargetN) {
      const vWin = vAvg >= Math.max(1200, Math.round(vBase * 1.15));
      data.viral_history.push({ cat: vact, count: updVAct.length, avg_views: vAvg, decision: vWin ? "continue" : "switch", day: istDay });
      if (vWin) {
        data.viral_target = vTargetN + SPRINT_TARGET;
        msg += `\n✅ Viral Decision: ${vact.toUpperCase()} jeet rahi hai — agle ${SPRINT_TARGET} clips bhi ${vact.toUpperCase()} continue!`;
      } else {
        data.viral_active_idx = (Number(data.viral_active_idx || 0) + 1) % VIRAL_SPRINT_ORDER.length;
        data.viral_active_cat = VIRAL_SPRINT_ORDER[data.viral_active_idx];
        data.viral_target = SPRINT_TARGET;
        msg += `\n🔄 Viral Decision: Ab ${data.viral_active_cat.toUpperCase()} (${SPRINT_TARGET} clips) par switch!`;
      }
    }
    data.last_subs = curSubs;
    data.last_check_day = istDay;
    await writeGhJson(env, SPRINT_PATH, data, sha, `v6.33 sprint views sync ${istDay}`);
    const chatId = String(env.ALLOWED_CHAT_ID || env.TG_CHAT_ID || "").trim();
    if (chatId && !force) await tgReply(env.TG_TOKEN, chatId, msg, false);
    return msg;
  } catch (e) {
    return `⚠️ Sprint sync error: ${String(e).slice(0, 80)}`;
  }
}

async function resetDailyQcFails(env) {
  const istDay = new Date(Date.now() + IST_OFFSET_MS).toISOString().slice(0, 10);
  const cur = await readGhJson(env, QC_RETRY_PATH, { day: istDay, fails: 0 });
  if ((cur.data && cur.data.fails) > 0) {
    await writeGhJson(env, QC_RETRY_PATH, { day: istDay, fails: 0 }, cur.sha, "v6.33 reset qc fail streak");
  }
}

async function handleLowScoreRejectAndRetry(env, chatId, item, why) {
  // v6.41 FIX: NEVER auto-start a new video when /autopilot is OFF!
  try {
    const _apChk = await ap2Read(env);
    if (!_apChk || !_apChk.ap || !_apChk.ap.enabled) {
      await tgReply(env.TG_TOKEN, chatId, `⚠️ Quality Gate Alert (${why})\n🎬 ${String(item.title || "").slice(0, 65)}\n\n⏸ Auto-Pilot OFF hai — isliye koi naya automatic video start nahi kiya.`, false);
      return;
    }
  } catch (e) {}
  const istDay = new Date(Date.now() + IST_OFFSET_MS).toISOString().slice(0, 10);
  const cur = await readGhJson(env, QC_RETRY_PATH, { day: istDay, fails: 0 });
  const prev = (cur.data && cur.data.day === istDay) ? cur.data : { day: istDay, fails: 0 };
  const fails = Number(prev.fails || 0) + 1;
  await writeGhJson(env, QC_RETRY_PATH, { day: istDay, fails }, cur.sha, `v6.33 qc reject #${fails}`);
  const sp = (await sprintRead(env)).data;
  const actCat = sp.active_cat || item.category || "science";
  if (fails >= 5) {
    await tgReply(
      env.TG_TOKEN,
      chatId,
      `🛑 Quality Gate Blocked (${why})\n🎬 ${String(item.title || "").slice(0, 65)}\n\n⚠️ Lagatar ${fails} videos 85+ / QC pass nahi hui — API quota bachane ke liye abhi ruk gaya hoon.`,
      false
    );
    return;
  }
  await tgReply(
    env.TG_TOKEN,
    chatId,
    `🚫 Video Discard (${why}) — Telegram par nahi bheji\n🎬 ${String(item.title || "").slice(0, 65)}\n\n🔄 ${actCat.toUpperCase()} me NAYA trending topic utha kar 85+ video dobara bana raha hoon (Attempt ${fails}/5)...`,
    false
  );
  try {
    await runTrendsForCategory(env, chatId, actCat, true, null, item.mode === "LONG" ? "LONG" : "SHORT");
  } catch (e) {
    console.log("v6.33 retry dispatch err:", e);
  }
}

// ============================================================================
// v7.11: AUTO-PILOT PIPELINE — har slot se PEHLE 85+ video tayyar (stock + exact time publish)
//   • Video lagaatar banti rehti hai: 85 se kam -> chupchaap hatao, turant naya topic (koi 5-limit nahi)
//   • 85+ video -> stock -> agle khaali slot me lag jaati hai (aaj + kal subah tak, 24 ghante aage)
//   • Sab slot bhar gaye to 2 extra video stock me (backup)
//   • Slot se 1 ghanta pehle preview + [🔄 Badlo] [⏭ Roko]; kuch nahi dabaya to EXACT time pe auto-publish
//   • YouTube + Instagram auto; Facebook ke liye video + caption + hashtags Telegram par
//   • Quota khatam / script na bane -> Telegram alert
// ============================================================================
const APX_MIN_SCORE = 85;
const APX_LATE_MS = 90 * 60e3;          // slot ka time nikalne ke 90 min tak bhi video lag sakti hai (turant publish)
const APX_JOB_STALE_MS = 150 * 60e3;    // render 150 min me result na de to dead maano
const APX_SPARE = 2;                    // sab slot bharne ke baad itni extra video stock me
let LAST_AP_FAIL_REASON = "";
let APX_BUSY_CRON = false;

function apxPad(n) { return String(n).padStart(2, "0"); }
function apxKey(date, h, m) { return `${date.replace(/-/g, "")}_${apxPad(h)}${apxPad(m)}`; }
function apxIstDate(ms) { return new Date(ms + IST_OFFSET_MS).toISOString().slice(0, 10); }

function apxUpcoming(ap, nowMs) {
  const d0 = apxIstDate(nowMs), d1 = apxIstDate(nowMs + 24 * 3600e3);
  const out = [];
  for (const date of (d0 === d1 ? [d0] : [d0, d1])) {
    for (const s of ap2TodaySlots(ap, date)) {
      const ms = ap2SlotUtcMs(date, s.h, s.m);
      if (ms > nowMs - APX_LATE_MS && ms < nowMs + 24 * 3600e3) {
        out.push({ ...s, date, ms, key: apxKey(date, s.h, s.m) });
      }
    }
  }
  return out.sort((a, b) => a.ms - b.ms);
}

function apxEnsure(ap) {
  if (!ap.plan || typeof ap.plan !== "object") ap.plan = {};
  if (!Array.isArray(ap.stock)) ap.stock = [];
  if (!ap.stats || typeof ap.stats !== "object") ap.stats = { day: "", made: 0, rejected: 0, failed: 0, missed: 0 };
  return ap;
}

// stock se khaali slots bharo. Returns [{slot, item, publishMs}]
function apxAssign(ap, nowMs) {
  apxEnsure(ap);
  const out = [];
  for (const s of apxUpcoming(ap, nowMs)) {
    if (ap.plan[s.key]) continue;
    const lead = s.ms - nowMs;
    let i = ap.stock.findIndex(x => x.kind === s.kind && x.mode === s.mode);
    if (i < 0 && lead <= 60 * 60e3) i = ap.stock.findIndex(x => x.mode === s.mode);          // viral<->fact (same format)
    if (i < 0 && lead <= 30 * 60e3) i = ap.stock.findIndex(() => true);                       // aakhri chance: koi bhi 85+
    if (i < 0) continue;
    const item = ap.stock.splice(i, 1)[0];
    const publishMs = Math.max(s.ms, nowMs + 2 * 60e3);
    ap.plan[s.key] = {
      status: "queued", ms: publishMs, label: s.label, kind: s.kind, mode: s.mode,
      pub_id: item.id, title: String(item.title || "").slice(0, 90), vscore: item.vscore,
      tg_file_id: item.tg_file_id || "", video_url: item.video_url || "", previewed: false,
    };
    out.push({ slot: s, item, publishMs });
  }
  // purane plan entries saaf (2 din se purane)
  for (const [k, p] of Object.entries(ap.plan)) {
    if (!p || Number(p.ms || 0) < nowMs - 2 * 86400e3) delete ap.plan[k];
  }
  return out;
}

// agla render kis cheez ka? (sabse pehla khaali slot, warna spare)
function apxNeed(ap, nowMs) {
  apxEnsure(ap);
  const viralPaused = Number(ap.viral_pause_until || 0) > nowMs;
  for (const s of apxUpcoming(ap, nowMs)) {
    if (ap.plan[s.key]) continue;
    if (s.kind === "viral" && viralPaused) return { kind: "fact", mode: s.mode, label: s.label, key: s.key, cat: "" };
    return { kind: s.kind, mode: s.mode, label: s.label, key: s.key, cat: s.cat };
  }
  if (ap.stock.length < APX_SPARE) return { kind: "fact", mode: "SHORT", label: "Stock (backup)", key: "", cat: "" };
  return null;
}

async function apxMutate(env, fn, msg) {
  for (let i = 0; i < 3; i++) {
    const { ap, sha } = await ap2Read(env);
    apxEnsure(ap);
    const r = await fn(ap);
    if (r === false) return { ap, changed: false };
    if (await writeGhJson(env, AP2_PATH, ap, sha, msg)) return { ap, changed: true, result: r };
  }
  return null;
}

async function apxEnqueue(env, assigns) {
  if (!assigns || !assigns.length) return;
  for (let t = 0; t < 3; t++) {
    const qCur = await readGhJson(env, SCHED_PUB_PATH, []);
    const queue = Array.isArray(qCur.data) ? qCur.data : [];
    for (const a of assigns) {
      const it = a.item;
      if (queue.find(x => x && x.id === it.id && x.status === "pending")) continue;
      queue.push({
        id: it.id, title: String(it.title || "The Viral Gyaan").slice(0, 100), description: String(it.description || "").slice(0, 2000),
        ig_caption: String(it.ig_caption || "").slice(0, 2200),
        tags: it.tags || "", mode: it.mode || "SHORT", category: it.category || "general",
        video_url: it.video_url || "", tg_file_id: it.tg_file_id || "", cover_tg_file_id: it.cover_tg_file_id || "",
        cover_url: it.cover_url || "", story_tg_file_id: it.story_tg_file_id || "", story_url: it.story_url || "",
        slot_utc_ms: a.publishMs, slot_ist: `${a.slot.date === apxIstDate(Date.now()) ? "Aaj" : "Kal"} — ${a.slot.label}`,
        status: "pending", queued_at: Date.now(), ap_key: a.slot.key,
      });
    }
    const keep = queue.filter(x => x && (x.status === "pending" || (Date.now() - Number(x.done_at || x.queued_at || 0)) < 7 * 86400000));
    if (await writeGhJson(env, SCHED_PUB_PATH, keep, qCur.sha, `autopilot queue ${assigns.length} video`)) return;
  }
}

async function apxCancelQueued(env, apKey) {
  for (let t = 0; t < 3; t++) {
    const qCur = await readGhJson(env, SCHED_PUB_PATH, []);
    const queue = Array.isArray(qCur.data) ? qCur.data : [];
    let hit = false;
    for (let k = 0; k < queue.length; k++) {
      const x = queue[k];
      if (x && x.ap_key === apKey && x.status === "pending") { queue[k] = { ...x, status: "cancelled", done_at: Date.now() }; hit = true; }
    }
    if (!hit) return false;
    if (await writeGhJson(env, SCHED_PUB_PATH, queue, qCur.sha, `autopilot cancel ${apKey}`)) return true;
  }
  return false;
}

async function apxAlert(env, chatId, text) {
  const r = await apxMutate(env, (ap) => {
    if (Date.now() - Number(ap.alert_ms || 0) < 3 * 3600e3) return false;
    ap.alert_ms = Date.now();
  }, "autopilot alert");
  if (r && r.changed) await tgReply(env.TG_TOKEN, chatId, text, false);
}

function apxNextEmptyText(ap) {
  const nowMs = Date.now();
  const s = apxUpcoming(ap, nowMs).find(x => !ap.plan[x.key]);
  if (!s) return "";
  const mins = Math.round((s.ms - nowMs) / 60000);
  return `\n⏰ Agla khaali slot: ${s.label} (${mins >= 0 ? `${mins} min baad` : `${-mins} min late`})`;
}

// naya render shuru karo (ek waqt me sirf ek Auto-Pilot render)
async function apxStartJob(env, chatId) {
  const nowMs = Date.now();
  const jobId = nowMs.toString(36);
  const r = await apxMutate(env, (ap) => {
    if (!ap.enabled) return false;
    if (ap.job) {
      const age = nowMs - Number(ap.job.started_ms || 0);
      const dead = age > APX_JOB_STALE_MS || (!ap.job.dispatched && age > 12 * 60e3);
      if (!dead) return false;
      ap.stats.failed = Number(ap.stats.failed || 0) + 1;
      apxSlotFail(ap, ap.job);
      ap.job = null;
    }
    if (Number(ap.next_try_ms || 0) > nowMs) return false;
    const need = apxNeed(ap, nowMs);
    if (!need) return false;
    ap.job = { id: jobId, started_ms: nowMs, kind: need.kind, mode: need.mode, label: need.label, key: need.key, dispatched: false };
    return need;
  }, "autopilot job start");
  if (!r || !r.changed) return false;
  const need = r.result;
  LAST_AP_FAIL_REASON = "";
  let ok = false;
  try {
    ok = await triggerSingleAutoPilotSlot(env, chatId,
      { label: need.label, kind: need.kind, mode: need.mode, cat: need.cat || (need.kind === "viral" ? "crime" : "science") },
      false, `${jobId}|${need.kind}|${need.mode}`);
  } catch (e) {
    LAST_AP_FAIL_REASON = LAST_AP_FAIL_REASON || ("error: " + String(e && e.message ? e.message : e).slice(0, 80));
  }
  const reason = LAST_AP_FAIL_REASON;
  const r2 = await apxMutate(env, (ap) => {
    if (!ap.job || ap.job.id !== jobId) return false;
    if (ok) { ap.job.dispatched = true; return "ok"; }
    ap.job = null;
    ap.fails_in_row = Number(ap.fails_in_row || 0) + 1;
    ap.next_try_ms = Date.now() + 10 * 60e3;
    if (need.kind === "viral") {
      ap.viral_fails = Number(ap.viral_fails || 0) + 1;
      if (ap.viral_fails >= 3) { ap.viral_pause_until = Date.now() + 2 * 3600e3; ap.viral_fails = 0; }
    }
    return ap.fails_in_row;
  }, ok ? "autopilot job dispatched" : "autopilot job fail");
  if (!ok && r2 && r2.result >= 2) {
    const ap = r2.ap;
    const why = reason === "no_script"
      ? "Gemini se script nahi ban rahi — Gemini quota khatam ho gaya lagta hai. GitHub aur Cloudflare dono me GEMINI_KEY me comma laga ke nayi key jodo (key1,key2)."
      : reason === "no_trends" ? "Trending topic nahi mil raha — YouTube API (YOUTUBE_KEY) ka quota khatam ho sakta hai."
      : reason === "no_clip" ? "Viral clip nahi mil rahi — 2 ghante ke liye viral slot me fact video banegi."
      : `Render shuru nahi ho pa raha (${reason || LAST_GH_DISPATCH_ERR || "wajah pata nahi"}).`;
    await apxAlert(env, chatId, `⚠️ Auto-Pilot ALERT: lagatar ${r2.result} baar naya video shuru nahi hua.\n${why}${apxNextEmptyText(ap)}\n(10 min baad apne aap dobara koshish hogi)`);
  }
  return ok;
}

// cloud_run.py ka nateeja (register-publish) — Auto-Pilot ki video hai to yahin sambhalo
async function apxOnResult(env, chatId, payload, item) {
  const tag = String(payload.ap_job || "").trim();
  if (!tag) return false;
  const [jobId, kindTag] = tag.split("|");
  const kind = kindTag === "viral" ? "viral" : "fact";
  const vscore = (payload.vscore !== undefined && payload.vscore !== null && payload.vscore !== "") ? Number(payload.vscore) : null;
  const qcOk = payload.qc_ok !== false;
  const hasVideo = Boolean(item && (item.video_url || item.tg_file_id));
  const pass = !payload.rejected_silent && hasVideo && qcOk && (vscore !== null ? vscore >= APX_MIN_SCORE : kind === "viral");
  let assigns = [];
  let longSkipped = "";
  const r = await apxMutate(env, (ap) => {
    longSkipped = "";
    const myJob = (ap.job && ap.job.id === jobId) ? ap.job : null;
    if (myJob) ap.job = null;
    if (!pass) {
      ap.stats.rejected = Number(ap.stats.rejected || 0) + 1;
      longSkipped = apxSlotFail(ap, myJob);
      return "rej";
    }
    ap.stats.made = Number(ap.stats.made || 0) + 1;
    ap.fails_in_row = 0;
    if (kind === "viral") ap.viral_fails = 0;
    ap.stock.push({ ...item, kind, mode: String(item.mode || "SHORT").toUpperCase(), vscore, ready_ms: Date.now() });
    ap.stock = ap.stock.slice(-6);
    assigns = apxAssign(ap, Date.now());
    return "ok";
  }, pass ? "autopilot 85+ ready" : "autopilot reject");
  if (longSkipped) {
    await tgReply(env.TG_TOKEN, chatId, `⏭ ${longSkipped} wali LONG video 2 baar 85 tak nahi pahunchi (har baar ~1 ghanta) — use chhod kar ab Shorts bana raha hoon, taaki baaki slot khaali na jaayein.`, false);
  }
  if (pass) {
    await apxEnqueue(env, assigns);
    if (vscore !== null) await apxSaveRecipe(env, payload, vscore);
    const a = assigns.find(x => x.item.id === item.id);
    const sc = vscore !== null ? `${vscore}/100` : "QC clean";
    await tgReply(env.TG_TOKEN, chatId, a
      ? `✅ Auto-Pilot: ${sc} video tayyar!\n🎬 ${String(item.title || "").slice(0, 80)}\n⏰ ${a.slot.date === apxIstDate(Date.now()) ? "Aaj" : "Kal"} ${a.slot.label} par apne aap publish hogi (YouTube + Instagram).\nSlot se 1 ghanta pehle Badlo/Roko ka option aayega.`
      : `✅ Auto-Pilot: ${sc} video tayyar — backup stock me rakhi (koi slot khaali hote hi lag jayegi).\n🎬 ${String(item.title || "").slice(0, 80)}`, false);
  }
  // v8.0: agla render yahin shuru NAHI (is request me GitHub/Telegram calls pehle hi zyada — 50-subrequest limit me
  // job atak jaata tha ~30 min). Ab 15-min cron turant agla shuru karta hai (apxTick).
  return true;
}

// cloud_run.py fail/reject (register-log) -> job khatam, LONG ginti, quota khatam ho to ruko
async function apxOnRunLog(env, payload) {
  const tag = String(payload.ap_job || "").trim();
  const status = String(payload.status || "");
  const isFail = /^fail/i.test(status), isRej = /^reject/i.test(status);
  if (!tag || !(isFail || isRej)) return;
  const chatId = String(payload.chat_id || env.ALLOWED_CHAT_ID || env.TG_CHAT_ID || "").trim();
  const jobId = tag.split("|")[0];
  const q = (payload.quota && typeof payload.quota === "object") ? payload.quota : {};
  const quotaDead = Boolean(q.gemini && (q.judge || q.ai_img));
  let longSkipped = "", pauseNote = false;
  const r = await apxMutate(env, (ap) => {
    longSkipped = ""; pauseNote = false;
    let ch = false;
    if (isFail && ap.job && ap.job.id === jobId) {
      longSkipped = apxSlotFail(ap, ap.job);
      ap.job = null;
      ap.stats.failed = Number(ap.stats.failed || 0) + 1;
      ch = true;
    }
    if (quotaDead) {                       // v8.3: API khatam -> ROKO MAT (local brain), bas 40 min ka faasla
      const until = Date.now() + 40 * 60e3;
      if (Number(ap.next_try_ms || 0) < until) {
        ap.next_try_ms = until;
        if (ap.pause_note_day !== apxIstDate(Date.now())) { ap.pause_note_day = apxIstDate(Date.now()); pauseNote = true; }
        ch = true;
      }
    }
    return ch ? true : false;
  }, "autopilot run log");
  if (longSkipped) {
    await tgReply(env.TG_TOKEN, chatId, `⏭ ${longSkipped} wali LONG video 2 baar fail — chhod kar ab Shorts bana raha hoon.`, false);
  }
  if (pauseNote) {
    const parts = [q.gemini ? "Gemini" : "", q.judge ? "Cloudflare judge (85 wala score)" : "", q.ai_img ? "AI photo services" : ""].filter(Boolean).join(" + ");
    await tgReply(env.TG_TOKEN, chatId, `🧠 ${parts} ki aaj ki limit khatam — Auto-Pilot RUKA NAHI: ab LOCAL BRAIN (GitHub ka apna model, bina API) se video ban rahi hain, har 40 min me ek. Score kam aa sakta hai -> Draft me aayengi, aap dekh ke publish/edit karo.\nDopahar 1:35 (Gemini reset) ke baad phir poori quality.`, false);
  }
  const txt = `${status} ${payload.tail || ""}`;
  if (!quotaDead && isFail && /429|quota|RESOURCE_EXHAUSTED|rate.?limit|limit khatam|exceeded/i.test(txt)) {
    const which = /gemini|generativelanguage/i.test(txt) ? "Gemini" : /nvidia/i.test(txt) ? "NVIDIA" : /groq/i.test(txt) ? "Groq"
      : /cloudflare|flux/i.test(txt) ? "Cloudflare AI" : /hugging/i.test(txt) ? "HuggingFace" : "kisi API";
    await apxAlert(env, chatId, `⚠️ Auto-Pilot ALERT: video banate waqt ${which} ka quota/limit khatam ho gaya.\nNayi key jodo (secret me comma laga ke: key1,key2). Tab tak tool koshish karta rahega.${r && r.ap ? apxNextEmptyText(r.ap) : ""}`);
  }
  // agla render cron (apxTick) shuru karega — yahan nahi (subrequest limit)
}

// v8.2: 85+ wali scripts ka TAREEKA yaad rakho (topic nahi — hint likhne ka dhang) -> agli script me misaal
const RECIPE_PATH = "seekha/success_recipes.json";
const VISUAL_FIRST_RULE = `VISUAL-FIRST RULE (v8.2 — this video is auto-scored on how well REAL footage matches EVERY line; it must reach 85/100 or it is thrown away):
- Every spoken line's hint after "||" must name CONCRETE, PHOTOGRAPHABLE subjects that exist in news/stock/archive footage: a named person, building, company logo, vehicle, place/city, object, crowd, document, map.
- NEVER abstract-only hints (success, decision, pressure, emotion, idea, growth). For an abstract or hypothetical line write "|| AI: <one concrete scene, no real person's face>".
- Prefer a famous, well-photographed subject over an obscure one when both tell the story.
- Max 2 subjects per hint, the first one is what the viewer must SEE.`;

async function apxSaveRecipe(env, payload, vscore) {
  try {
    const sample = String(payload.script_sample || "").split("\n").filter(l => l.includes("||")).slice(0, 8).join("\n");
    if (!sample) return;
    for (let t = 0; t < 2; t++) {
      const cur = await readGhJson(env, RECIPE_PATH, []);
      const arr = Array.isArray(cur.data) ? cur.data : [];
      arr.push({ ts: Date.now(), title: String(payload.title || "").slice(0, 90), vscore, mode: payload.mode || "SHORT",
                 cat: payload.category || "", sample });
      if (await writeGhJson(env, RECIPE_PATH, arr.slice(-8), cur.sha, `85+ recipe yaad (${vscore})`)) return;
    }
  } catch (e) { console.log("recipe save err:", e); }
}

async function apxRecipeRule(env, mode) {
  let ex = "";
  try {
    const cur = await readGhJson(env, RECIPE_PATH, []);
    const arr = (Array.isArray(cur.data) ? cur.data : []).filter(x => x && x.sample);
    const pick = arr.filter(x => String(x.mode || "SHORT").toUpperCase() === mode).slice(-2);
    const use = pick.length ? pick : arr.slice(-2);
    if (use.length) {
      ex = "\n\nThese earlier scripts of this channel scored 85+ on visual match — copy their HINT STYLE (how concrete the subjects after || are), NOT their topic or words:\n" +
        use.map(x => `--- (${x.vscore}/100) ${x.title}\n${x.sample}`).join("\n");
    }
  } catch (e) {}
  return VISUAL_FIRST_RULE + ex;
}

// v8.1: kisi slot ka render fail/reject -> gino; LONG 2 baar -> chhodo (warna 1-1 ghante ke LONG poori line rok dete)
function apxSlotFail(ap, job) {
  if (!job || !job.key) return "";
  if (!ap.slot_fails || typeof ap.slot_fails !== "object") ap.slot_fails = {};
  const n = (ap.slot_fails[job.key] = Number(ap.slot_fails[job.key] || 0) + 1);
  for (const k of Object.keys(ap.slot_fails)) { if (k.slice(0, 8) < apxIstDate(Date.now() - 2 * 86400e3).replace(/-/g, "")) delete ap.slot_fails[k]; }
  if (String(job.mode).toUpperCase() === "LONG" && n >= 2 && !ap.plan[job.key]) {
    ap.plan[job.key] = { status: "skipped", ms: Date.now(), label: job.label, kind: job.kind, mode: "LONG", reason: "long_fail" };
    return job.label || job.key;
  }
  return "";
}

function apxNextIstMs(h, m) {
  const now = Date.now();
  const d = apxIstDate(now);
  let t = Date.parse(`${d}T${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:00+05:30`);
  if (t <= now) t += 86400e3;
  return t;
}

function apxPreviewKb(key) {
  return { inline_keyboard: [[
    { text: "🔄 Badlo (doosri video)", callback_data: `aq:ch:${key}` },
    { text: "⏭ Roko (is slot me nahi)", callback_data: `aq:st:${key}` },
  ]] };
}

// v9.13: Smart GPU <-> CPU Auto-Pilot Switch (pauses on Kaggle GPU, resumes when GPU off & <18 scheduled videos)
async function autoManageGpuAutopilot(env) {
  try {
    const cu = await readComfyUrl(env);
    const gpuFresh = cu && cu.updated_at && (Date.now() - Number(cu.updated_at)) < 3 * 3600 * 1000;
    if (gpuFresh) return;
    const qCur = await readGhJson(env, SCHED_PUB_PATH, []);
    const pendingCount = (Array.isArray(qCur.data) ? qCur.data : []).filter(x => x && x.status === "pending").length;
    if (pendingCount >= 18) return;
    let resumed = false;
    await apxMutate(env, (ap) => {
      if (ap && !ap.enabled && ap.paused_for_gpu) {
        ap.enabled = true;
        ap.paused_for_gpu = false;
        resumed = true;
        return true;
      }
      return false;
    }, "v9.13 auto-resume CPU autopilot (stock <3d)");
    const cid = primaryChatId(env);
    if (resumed && cid) {
      await tgReply(env.TG_TOKEN, cid, `🤖 *CPU Auto-Pilot Wapas ON!* Schedule queue me sirf ${pendingCount} videos bachi hain (<3 din) aur Kaggle GPU off hai — channel rukne nahi denge!`, true);
    }
  } catch (e) {}
}

async function apxTick(env, chatId) {
  const nowMs = Date.now();
  const today = apxIstDate(nowMs);
  let assigns = [], previews = [], summary = "", legends = false;
  const r = await apxMutate(env, (ap) => {
    if (!ap.enabled) return false;
    let dirty = false;
    if (ap.stats.day !== today) {
      if (ap.stats.day) {
        summary = `📊 Auto-Pilot ka kal ka hisaab: ${ap.stats.made || 0} video 85+ bani • ${ap.stats.rejected || 0} video 85 se kam (hata di) • ${ap.stats.failed || 0} render fail.`;
      }
      ap.stats = { day: today, made: 0, rejected: 0, failed: 0, missed: 0 };
      dirty = true;
    }
    if (!ap.v83_legends30) { ap.v83_legends30 = true; legends = true; dirty = true; }   // v8.3: LEGENDS ki 30 video
    assigns = apxAssign(ap, nowMs);
    if (assigns.length) dirty = true;
    for (const [k, p] of Object.entries(ap.plan)) {
      if (p && p.status === "queued" && !p.previewed && p.ms - nowMs <= 65 * 60e3 && p.ms > nowMs) {
        p.previewed = true; dirty = true;
        previews.push({ key: k, ...p });
      }
    }
    return dirty ? true : false;
  }, "autopilot tick");
  if (!r) return;
  if (!r.ap.enabled) return;
  if (assigns.length) await apxEnqueue(env, assigns);
  if (summary) await tgReply(env.TG_TOKEN, chatId, summary, false);
  if (legends) {
    try {
      const { data, sha } = await sprintRead(env);
      if (data) {
        const prev = data.active_cat || "-";
        const done = (data.videos || []).filter(v => v && v.cat === "legends").length;
        data.active_cat = "legends"; data.active_idx = SPRINT_ORDER.indexOf("legends");
        data.target = Math.max(SPRINT_TARGET, done < SPRINT_TARGET ? SPRINT_TARGET : done + 10);
        data.second_chance_cat = "";
        await writeGhJson(env, SPRINT_PATH, data, sha, "v8.3 sprint -> legends 30");
        await tgReply(env.TG_TOKEN, chatId, `👑 Fact category: LEGENDS (Ratan Tata–Ford jaise bade faisle, beizzati se comeback) — pehle ${String(prev).toUpperCase()} thi.\nPehle ${data.target} video (abhi ${done} bani). Achhi chali -> aur 30. Na chali -> ek mauka aur 30. Phir bhi na chali -> dusri category.\nRoz 8 fact video: 2 LONG + 6 SHORT (viral clip band).`, false);
      }
    } catch (e) { console.log("legends switch err:", e); }
  }
  for (const p of previews) {
    const mins = Math.max(1, Math.round((p.ms - Date.now()) / 60000));
    const cap = `⏰ ${p.label} — ${mins} min baad ye video apne aap publish hogi (YouTube + Instagram)\n🎬 ${p.title}${p.vscore != null ? `\n🎯 Score: ${p.vscore}/100` : ""}\n\nKuch nahi dabaya to time pe chali jayegi.`;
    try {
      if (p.tg_file_id) {
        await tgApi(env, "sendVideo", { chat_id: chatId, video: p.tg_file_id, caption: cap.slice(0, 1000), reply_markup: apxPreviewKb(p.key) });
      } else {
        await tgApi(env, "sendMessage", { chat_id: chatId, text: cap + (p.video_url ? `\n⬇️ ${p.video_url}` : ""), reply_markup: apxPreviewKb(p.key) });
      }
    } catch (e) {}
  }
  if (!previews.length && !APX_BUSY_CRON) {
    try { await apxStartJob(env, chatId); } catch (e) { console.log("apx tick job err:", e); }
  }
}

async function handleApxCallback(env, cq) {
  const chatId = String(cq.message && cq.message.chat ? cq.message.chat.id : "");
  try {
    await tgApi(env, "answerCallbackQuery", { callback_query_id: cq.id });
    if (!isAllowedChat(env, chatId)) return;
    const [, act, key] = String(cq.data || "").split(":");
    const { ap } = await ap2Read(env);
    apxEnsure(ap);
    const p = ap.plan[key];
    if (!p || p.status !== "queued") { await tgReply(env.TG_TOKEN, chatId, "ℹ️ Is slot ki video pehle hi publish/badli ja chuki hai.", false); return; }
    if (p.ms <= Date.now()) { await tgReply(env.TG_TOKEN, chatId, "ℹ️ Slot ka time ho chuka — video publish ho rahi hai.", false); return; }
    await apxCancelQueued(env, key);
    if (act === "st") {
      await apxMutate(env, (a) => { if (a.plan[key]) a.plan[key].status = "skipped"; }, `autopilot stop ${key}`);
      await tgReply(env.TG_TOKEN, chatId, `⏭ ${p.label} wali video ROK di — is slot me kuch publish nahi hoga.`, false);
      return;
    }
    let assigns = [];
    await apxMutate(env, (a) => { delete a.plan[key]; assigns = apxAssign(a, Date.now()); }, `autopilot change ${key}`);
    await apxEnqueue(env, assigns);
    const got = assigns.find(x => x.slot.key === key);
    if (got) {
      await tgReply(env.TG_TOKEN, chatId, `🔄 Badal di! ${p.label} par ab ye jayegi:\n🎬 ${String(got.item.title || "").slice(0, 80)}${got.item.vscore != null ? ` (${got.item.vscore}/100)` : ""}`, false);
    } else {
      await tgReply(env.TG_TOKEN, chatId, `🔄 Purani video hata di. Stock me doosri video nahi thi — ${p.label} ke liye nayi 85+ video ban rahi hai, tayyar hote hi lag jayegi.`, false);
      await apxStartJob(env, chatId);
    }
  } catch (e) {
    console.log("handleApxCallback err:", e);
  }
}

async function apxStatusText(env) {
  const { ap } = await ap2Read(env);
  apxEnsure(ap);
  const nowMs = Date.now();
  const lines = [`🤖 Auto-Pilot: ${ap.enabled ? "✅ ON" : "⏸ OFF"} — har slot se pehle sirf ${APX_MIN_SCORE}+ video, time par apne aap publish`, ""];
  const today = apxIstDate(nowMs);
  for (const s of apxUpcoming(ap, nowMs)) {
    const p = ap.plan[s.key];
    const st = !p ? "⏳ video ban rahi / baaki" : ({ queued: `✅ tayyar (${p.vscore != null ? p.vscore + "/100" : "QC ok"})`, published: "🚀 publish ho gayi", skipped: (p.reason === "long_fail" ? "⏭ chhodi (LONG 2 baar fail)" : "⏭ roki") }[p.status] || p.status);
    lines.push(`${s.date === today ? "Aaj" : "Kal"} ${s.label} (${s.kind === "viral" ? "viral" : "fact"} ${s.mode}): ${st}`);
  }
  lines.push("", `📦 Backup stock: ${ap.stock.length} video`);
  if (ap.job) lines.push(`🎞 Abhi ban rahi: ${ap.job.kind} ${ap.job.mode} (${ap.job.label}) — ${Math.round((nowMs - ap.job.started_ms) / 60000)} min se`);
  if (Number(ap.next_try_ms || 0) > nowMs + 20 * 60e3) lines.push(`⏸ Ruka hua (API limit) — ${new Date(Number(ap.next_try_ms) + IST_OFFSET_MS).toISOString().slice(11, 16)} IST tak`);
  lines.push(`📊 Aaj: ${ap.stats.made || 0} pass • ${ap.stats.rejected || 0} hatai (85 se kam) • ${ap.stats.failed || 0} fail`);
  lines.push("", "/autopilot on | off");
  return lines.join("\n");
}

// v7.11: Facebook manual kit — Instagram ke baad video + caption + hashtags Telegram par (FB par khud daalne ke liye)
async function sendFacebookManualKit(env, chatId, item, igOk) {
  try {
    const tagsArr = String(item.tags || "").split(",").map(t => t.trim().replace(/^#/, "")).filter(Boolean)
      .map(t => "#" + t.replace(/\s+/g, ""));
    let caption = String(item.ig_caption || item.description || item.title || "").trim();
    // caption me pehle se hashtags hain to unhe alag nikaalo
    const capTags = caption.match(/#[^\s#]+/g) || [];
    const allTags = Array.from(new Set([...capTags, ...tagsArr])).slice(0, 25);
    caption = caption.replace(/(\s*#[^\s#]+)+\s*$/g, "").trim() || String(item.title || "").trim();
    const head = `📘 FACEBOOK ke liye tayyar (${item.slot_ist || "abhi"})\n` +
      (igOk ? "✅ Instagram par post ho gayi. " : "") +
      "Ye video download karo aur Facebook par khud post karo 👇";
    if (item.tg_file_id) {
      await tgApi(env, "sendVideo", { chat_id: chatId, video: item.tg_file_id, caption: head.slice(0, 1000) });
    } else {
      await tgReply(env.TG_TOKEN, chatId, head + (item.video_url ? `\n⬇️ ${item.video_url}` : ""), false);
    }
    await tgReply(env.TG_TOKEN, chatId, `📋 CAPTION (copy karo):\n\n${caption}`, false);
    if (allTags.length) await tgReply(env.TG_TOKEN, chatId, `🏷️ HASHTAGS (copy karo):\n\n${allTags.join(" ")}`, false);
  } catch (e) {
    console.log("FB kit err:", e);
  }
}


// ==================== v9.6 WEEKLY FACTORY (ADD-ONLY) ====================
async function sendWeekBatchMenu(env, chatId, headerText) {
  const kb = {
    inline_keyboard: [
      [{ text: "🏆 Legends", callback_data: "wb:cat:legends" }, { text: "📜 History", callback_data: "wb:cat:history" }],
      [{ text: "💼 Business", callback_data: "wb:cat:business" }, { text: "🚀 Science", callback_data: "wb:cat:science" }],
      [{ text: "💰 Economy", callback_data: "wb:cat:economy" }, { text: "🕵️ Mystery", callback_data: "wb:cat:mystery" }],
    ],
  };
  await tgApi(env, "sendMessage", {
    chat_id: chatId,
    text: headerText,
    parse_mode: "Markdown",
    reply_markup: kb,
  });
}

async function handleWeekBatchCallback(env, cq) {
  const chatId = cq.message && cq.message.chat && cq.message.chat.id;
  const data = String(cq.data || "");
  await tgApi(env, "answerCallbackQuery", { callback_query_id: cq.id });
  if (!chatId) return;
  const parts = data.split(":");
  if (parts[1] === "cat" && parts[2]) {
    const cat = parts[2];
    const kb = {
      inline_keyboard: [
        [{ text: "📦 30 Shorts + 7 Longs (Review Mode)", callback_data: `wb:run:${cat}:30:7` }],
        [{ text: "🔥 30 Shorts + 14 Longs (Review Mode)", callback_data: `wb:run:${cat}:30:14` }],
      ],
    };
    await tgApi(env, "sendMessage", {
      chat_id: chatId,
      text: `✅ Category *${cat.toUpperCase()}* chuni gayi!\nAb batch size chunein (saare videos pehle review ke liye aayenge, bina aapki marzi ke koi publish nahi hoga):`,
      parse_mode: "Markdown",
      reply_markup: kb,
    });
    return;
  }
  if (parts[1] === "run" && parts[2]) {
    const cat = parts[2];
    const sN = parseInt(parts[3] || "30", 10) || 30;
    const lN = parseInt(parts[4] || "7", 10) || 7;
    await tgReply(
      env.TG_TOKEN,
      chatId,
      `🏭 *Weekly Batch Shuru!* (${cat.toUpperCase()}: ${sN} Shorts + ${lN} Longs)\n• Mode: *100% Review-Only* (Publish button har video ke saath aayega)\n• Pehla Short + Long queue me lag raha hai — aap Telegram par check karte rahein!`,
      true
    );
    await enqueueOrStart(env, chatId, {
      script: `WEEKLY_BATCH: ${cat} | SHORTS=${sN} | LONGS=${lN} | REVIEW_ONLY`,
      mode: "SHORT",
      title: `Weekly Batch ${cat.toUpperCase()}`,
    });
  }
}
