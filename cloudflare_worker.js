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
    [{ text: "🔥 /trends" }, { text: "🎬 /viralclips" }, { text: "📈 /planner" }],
    [{ text: "📂 /republish" }, { text: "📜 /log" }, { text: "📊 /status" }],
    [{ text: "🎬 /vmode" }, { text: "🎨 /vfilter" }, { text: "🛑 /rok" }],
    [{ text: "🗂 /vplan" }, { text: "🤖 /autopilot" }, { text: "📅 /schedule" }],
    [{ text: "🏁 /sprint" }, { text: "🖥️ /comfy" }, { text: "🩺 /jaanch" }],
    [{ text: "📖 /guide" }, { text: "▶️ Aaj shuru karo (5 Prompt)" }],
    [{ text: "▶️ Aaj shuru karo (5 Prompt)" }, { text: "🎬 Long Prompt" }],
  ],
  resize_keyboard: true,
  is_persistent: true,
};

const BOT_COMMANDS = [
  { command: "trends", description: "🔥 SHORT & LONG viral topics (YouTube + X/IG/FB News + Influencer)" },
  { command: "viralclips", description: "🎬 Auto Hindi Countdown Viral Clips (Animals/Chor/Science/News)" },
  { command: "vplan", description: "🗂 Visual Planner: har line ka visual khud chuno (1-15 scripts)" },
  { command: "series", description: "📺 5-6 Min Long Series Parts (Chori/Police/Karma/Shocking/Janwar)" },
  { command: "sprint", description: "🏁 15-Video Category Sprint + Auto Views/Subs Status" },
  { command: "planner", description: "📈 Auto-Pilot Winner Category & Views Tracker" },
  { command: "republish", description: "📂 Last 10 videos (Cover+Story) 1-tap Re-Upload" },
  { command: "autopilot", description: "🤖 Auto-Pilot 3/din (on / off / status)" },
  { command: "xclip", description: "🐦 X/Twitter keyword se viral clip Short" },
  { command: "timing", description: "⏰ Kis ghante pe sabse zyada views" },
  { command: "schedule", description: "📅 Smart 3/Day Auto-Publish Schedule Queue (IST)" },
  { command: "publish", description: "📤 Purani 20-200MB video catbox link se publish" },
  { command: "log", description: "📜 Last video ki downloadable log + Visual Report" },
  { command: "vmode", description: "🎬 Visual Mode: AI Cinematic vs Stock Search" },
  { command: "vfilter", description: "🎨 Visual Quality Filter ON / OFF" },
  { command: "jaanch", description: "🩺 Pura system & saari API keys test karein" },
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

const SHORTS_PROMPT = `MERA TOPIC (1 se 5 topic likho, ya "AUTO" rehne do to 5 alag-alag viral trending topics khud chuno):
<<< AUTO >>>

You are India's #1 Hindi Fact Shorts Director & Scriptwriter in STRICT NITISH RAJPUT documentary style (calm, authoritative, fact-backed, logical cause-and-effect, verified dates/numbers, zero clickbait) for "The Viral Gyaan". TOPIC RULE: Pick EITHER a genuine trending event from the LAST 15-20 DAYS in that category OR a very old, rare, unheard genuine fact that most people do NOT know.
My automated VideoTool reads EVERY line, applies the EXACT category editing style you choose via MODE:, triggers real pro editing effects from your [tags], renders 30fps AI explainers & realistic AI scenes, and picks visuals STRICTLY from your "||" hints (verified by AI Vision Judge + CLIP!).
Write 5 complete, high-retention Hindi Shorts scripts separated by a line with only ==== (each video MUST feel unique and matched to its category!).

1) CHOOSE CATEGORY EDITING MODE (line 1 of EACH script — controls colour grade, cut speed, film/particle layer, and SFX):
   MODE: science | army | news | business | history | mystery | sports | influencer | technology | general

2) STRICT MICRO-BEAT SCRIPT RULES (40-55 sec, 14-18 SHORT lines, 5-9 words per line — ONE single visual idea/emotion per line):
   - NEVER mix 2 contrasting ideas in 1 line! Split into 2 short lines so each emotion/subject gets its OWN exact visual.
   - HOOK (Line 1): Shocking/curious hook in first 2s. NEVER start with "दोस्तों" or "क्या आप जानते हैं".
   - Write ALL numbers & years in ENGLISH digits (e.g., 1999, 2026, 15 Lakh — NEVER Hindi digits like १९९९, NEVER ** bold markdown, NEVER Chinese/Bengali characters!).
   - Last line CTA MUST ALSO end with "|| <hero closing visual of main topic>" (NEVER "tv screen" or "phone in hand"!): ऐसे ही चौंकाने वाले फैक्ट्स के लिए अभी सब्सक्राइब करें और अगली वीडियो देखना मत भूलना। || <hero closing visual of main topic>

3) PRO EDITING TAGS (put at END of Hindi line, right BEFORE "||" — use tastefully per category, max 4-5 tags per script):
   - [explain: <short mechanism/diagram/process to animate in 30fps>] -> dynamic 30fps HTML5/Canvas explainer (1-2 per Short on lines explaining HOW something works, comparisons, science/tech/finance/anatomy — NEVER on real living celebrities!)
   - [route: PlaceA -> PlaceB | Stat] -> dark night-lights satellite route/flight/money-flow map!
   - [map: Place, Country] -> animated 3D satellite map zoom (MAX 1 per Short — NEVER repeat the same country!)
   - [news: Short Headline | Source] -> realistic newspaper proof card with yellow highlighter sweep (great for news/business/crime/history)
   - [label: 2026 / 828m / ₹500 Cr] -> crisp red typewriter date/number badge (great for science/business/sports)
   - [ink] -> dramatic red ink-splash transition on the biggest twist line!
   - SFX tags (max 2-3 per script — NEVER write [riser], opening riser is automatic!): [impact] on shock/army/reveal, [whoosh] on fast jump, [ding] on stat/fact, [typing] on tech/news.

4) VISUAL HINT RULES (MOST IMPORTANT — EVERY SINGLE LINE INCLUDING LAST CTA MUST HAVE "||"):
   - MULTI-SUBJECT ACCURATE HINTS (v6.39 — ZERO-FILLER 1-TO-1 SUBJECT LOCK): NEVER put random tourist/filler landmarks (like "india gate" or "parliament") unless that exact place is spoken in the line! Match EVERY concrete person/object/action spoken in the Hindi line in exact order separated by " ; " (e.g., if line says "15 din ka videshi paisa", write "reserve bank of india mumbai ; us dollar currency notes", NOT parliament!).  List EVERY concrete subject/person/place/object spoken in that line separated by " ; " (1 to 3 clean subjects max, 2-4 simple lowercase English words each — e.g., "narendra modi ; indian parliament ; constitution of india", "pakistan karachi street protest", "ratan tata ; tata nano 2008"). If the line has 1 subject, write 1 clean subject. NEVER use bare generic hints like "protest flag", "flag waving", "military statue", "tv screen", "phone in hand", "rock concert", "new year balloons", "shocked face", "question mark", "subscribe animation".
   - v7.5 HOW THE TOOL USES YOUR HINT (write hints for THIS): the tool splits the hint at " ; " and treats EACH part as one SUBJECT, in the order spoken. For every subject it searches a REAL VIDEO first, then a REAL PHOTO; if neither exists it makes an AI photo of EXACTLY that subject. So every subject must be a concrete, photographable THING that exists on camera: a named person ("sardar vallabhbhai patel"), a named place/building ("statue of unity aerial view", "narmada river"), a real object/product ("indian rupee notes", "tata nano car"), or a visible action ("rocket launch sriharikota"). Never an event name or abstract idea alone ("inauguration", "jayanti", "success", "history"). Use " ; " ONLY between subjects — never commas, never "and" inside a hint.
     GOOD: इसे बनाने में करीब ₹2,989 करोड़ खर्च हुए। || statue of unity construction ; indian rupee notes
     BAD:  इसे बनाने में करीब ₹2,989 करोड़ खर्च हुए। || cost, money and budget
   - SMART REAL vs AI RULE (MAX 20-25% lines — 2-3 lines per Short): Use "|| AI: <8-14 vivid photorealistic documentary words>" ONLY where NO real camera existed (secret closed-door meetings, pre-1850 ancient history, inside space/black hole/microscopic science, or rare unfilmed wildlife action). ALSO use "|| AI:" (v8.0) for SPECIFIC ACTION / METAPHOR / HYPOTHETICAL moments that no stock or news footage can show (e.g. an arrow hitting a target, a van with all four tyres punctured, money vanishing from a wallet, a man frozen at a crossroads deciding) — describe the scene concretely with NO real person's face.
     * NEVER use "|| AI:" for real people (living or photographed historical), famous buildings/forts/cities, real products/weapons/documents, or news events!
   - STRICTLY BANNED in "||" hints: "reconstruction", "reenactment", "examination", "prehistoric", "cinematic", "footage", "growth", "economy", "crisis", "secret", "interview", "podcast", "chart", "slide", "tv screen", "phone in hand", "[YT]", "[X]", emojis, hashtags, bold (**), or numbering.

OUTPUT EXACTLY THIS (copy-paste ready for Telegram Bot):
MODE: <category>
TITLE: <2-4 crisp words> | <2-4 hook words ONLY — NEVER add a 3rd pipe '|'>
<hook line> [impact] || <exact country/entity-anchored visual hint>
<line 2> [map: Place, Country] || <exact concrete visual hint>
<explainer line> [explain: <mechanism/diagram to animate in 30fps>] || <fallback concrete visual hint>
<wildlife/action line> || AI: <8-14 vivid photorealistic documentary words>
<twist line> [ink] [impact] || <exact concrete visual hint>
...
ऐसे ही चौंकाने वाले फैक्ट्स के लिए अभी सब्सक्राइब करें और अगली वीडियो देखना मत भूलना। || <hero closing visual of main topic>
====
MODE: <different category for Script 2>
TITLE: <Script 2> | <hook>
...`;

const LONG_PROMPT = `MERA TOPIC (Long News + Fact Documentary Video):
<<< yahan apna topic ya breaking news + fact likho >>>

You are India's #1 Hindi Long-Form Documentary Director & Scriptwriter in STRICT NITISH RAJPUT style (calm, authoritative, verified numbers/dates/proof, logical storytelling, zero clickbait) for "The Viral Gyaan". TOPIC RULE: Pick EITHER a genuine major event from the LAST 15-20 DAYS OR a very old, rare, unheard genuine fact that most people do NOT know.
My automated VideoTool renders 16:9 documentary videos with calm 5-second pacing, category-matched colour grading, dynamic 30fps AI explainers, glowing satellite route maps, realistic broadsheet news proof cards, and pinpoint country/person-anchored visuals from your "||" hints.

STRUCTURE (STRICTLY 5-6 min, 42-55 lines, ~750-880 Hindi words, 10-16 words per line):
- Line 1: LONG
- Line 2: MODE: news | army | science | business | history | mystery | sports | influencer | technology
- Line 3: TITLE: <45-60 char high-CTR Hindi title> | <2-3 bold Hindi thumbnail words ONLY — NEVER add a 3rd pipe '|'>
- Cold Open Hook (0-25s) with high stakes -> Escalation with real numbers/dates/proof -> Big Reveal -> Short comment-question CTA.
- Write ALL numbers & years in ENGLISH digits (e.g., 1999, 2026, 10 Billion — NEVER Hindi digits like १९९९, NEVER ** bold markdown, NEVER Chinese/Bengali characters!).
- Only add "## Chapter Title" headings if you want clean named chapters (NEVER write "भाग 2" or generic numbers).

PRO EDITING TAGS (put at END of Hindi line, right BEFORE "||"):
- [explain: <clear mechanism/comparison/process to animate in 30fps>] -> dynamic 30fps HTML5/Canvas explainer (2-4 per Long script on lines explaining HOW something works, science/tech/finance/law/geopolitics/anatomy breakdowns — NEVER on real living celebrities!)
- [route: PlaceA -> PlaceB | Stat] -> dark night-lights satellite route/flight/money-flow map (1-2 lines where movement/connection matters)
- [map: Place, Country] -> MAX 2 times in the ENTIRE Long script (NEVER repeat the same country!)
- [news: Short Headline | Official Source] -> realistic newspaper proof card with yellow highlighter sweep (2-3 proof/report/court/date lines)
- [label: Year / Stat] -> 2-3 key timeline or number badges
- [ink] or [impact] on major reveals (NEVER write [riser], opening riser is automatic!).

VISUAL HINT RULES (EVERY SINGLE LINE INCLUDING LAST CTA MUST HAVE "||"):
- MULTI-SUBJECT ACCURATE HINTS (v6.39 — ZERO-FILLER 1-TO-1 SUBJECT LOCK): NEVER put random tourist/filler landmarks (like "india gate" or "parliament") unless that exact place is spoken in the line! Match EVERY concrete person/object/action spoken in the Hindi line in exact order separated by " ; " (e.g., if line says "15 din ka videshi paisa", write "reserve bank of india mumbai ; us dollar currency notes", NOT parliament!).  List EVERY concrete subject/person/place/object spoken in that line separated by " ; " (1 to 3 clean subjects max, 2-4 simple lowercase English words each — e.g., "narendra modi ; indian parliament ; constitution of india", "rbi vault gold bars ; mumbai airport night", "asim munir ; pakistan army headquarters"). If the line has 1 subject, write 1 clean subject. NEVER bare generic words like "protest flag", "flag waving", "military statue", "tv screen", "phone in hand", "rock concert", "new year 2025", "question mark", "subscribe animation", "economy", "growth", "crisis", "secret", "interview", "chart", "slide".
- v7.5 HOW THE TOOL USES YOUR HINT (write hints for THIS): the tool splits the hint at " ; " and treats EACH part as one SUBJECT, in the order spoken. For every subject it searches a REAL VIDEO first, then a REAL PHOTO; if neither exists it makes an AI photo of EXACTLY that subject. So every subject must be a concrete, photographable THING that exists on camera: a named person ("sardar vallabhbhai patel"), a named place/building ("statue of unity aerial view", "narmada river"), a real object/product ("indian rupee notes", "tata nano car"), or a visible action ("rocket launch sriharikota"). Never an event name or abstract idea alone ("inauguration", "jayanti", "success", "history"). Use " ; " ONLY between subjects — never commas, never "and" inside a hint.
  GOOD: इसे बनाने में करीब ₹2,989 करोड़ खर्च हुए। || statue of unity construction ; indian rupee notes
  BAD:  इसे बनाने में करीब ₹2,989 करोड़ खर्च हुए। || cost, money and budget
- SMART REAL vs AI RULE (MAX 20-25% of lines): Use "|| AI: <8-14 vivid photorealistic documentary words>" ONLY where NO real camera existed (secret closed-door meetings, pre-1850 ancient history, inside space/black hole/microscopic science, or rare unfilmed wildlife action). ALSO use "|| AI:" (v8.0) for SPECIFIC ACTION / METAPHOR / HYPOTHETICAL moments that no stock or news footage can show (e.g. an arrow hitting a target, a van with all four tyres punctured, money vanishing from a wallet, a man frozen at a crossroads deciding) — describe the scene concretely with NO real person's face.
  * NEVER use "|| AI:" for real people (living or photographed historical), famous buildings/forts/cities, real products/weapons/documents, or news events!
- Last CTA line MUST end with "|| <cinematic hero closing visual of main topic>" (NEVER "tv screen" or "phone in hand"!).
- NO emojis, NO hashtags, NO bold (**), NO numbering, NO extra notes.

OUTPUT EXACTLY:
LONG
MODE: <category>
TITLE: <documentary title> | <2-3 bold thumbnail words>
<hook line> [impact] || <exact country/entity-anchored visual hint>
<geography line> [map: Place, Country] || <exact concrete visual hint>
<explainer line> [explain: <mechanism/diagram to animate in 30fps>] || <fallback concrete visual hint>
<proof line> [news: Short Headline | Official Source] || <exact concrete visual hint>
<wildlife/action line> || AI: <8-14 vivid photorealistic documentary words>
...
इस पूरे मामले पर आपकी क्या राय है? कमेंट में ज़रूर बताएं और ऐसे ही रिसर्च वीडियो के लिए सब्सक्राइब करें। || <cinematic hero closing visual of main topic>`;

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
• 📘 /fb off | /fb on: Facebook auto-post band/chalu.\n• 🎨 /textcard off | on: Hindi text cards band (visual-first) / chalu.\n• 🎨 /vfilter: Visual Quality Filter ON/OFF.\n• 🗂 /vplan: Visual Planner – har line ke visual (1/2/3 tap), mood, AI Explainer aur Thumbnail khud chuno, phir Render All.
• 📦 Update: Koi bhi nayi .zip file caption "update" ke saath bhejo -> cloud 30 sec me update!
• ⏪ /purana: Pichhle version par wapas jaane ke liye.`;

export default {
  async fetch(request, env, ctx) {
    // v6.6: Visual Planner page + API (HMAC-signed, sirf owner)
    try {
      const _vpPath = new URL(request.url).pathname;
      if (_vpPath === "/vplan" || _vpPath.startsWith("/vplan/api/")) {
        const _vpRes = await handleVplanHttp(request, env);
        if (_vpRes) return _vpRes;
      }
    } catch (e) {
      return new Response("vplan error: " + String(e).slice(0, 120), { status: 500 });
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
          if (env.ALLOWED_CHAT_ID) {
            await tgReply(
              env.TG_TOKEN,
              env.ALLOWED_CHAT_ID,
              `✅ *${gpu} Ready hai!*\n🔗 ComfyUI link apne aap save ho gaya hai:\n${u}\n\nAb aap seedha Telegram par video bana sakte ho!\n_(Kaam khatam hone par Kaggle par *Cancel Run* dabana mat bhoolna)_`,
              true
            );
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
    // v6.7 VISUAL PLANNER: GitHub par tool ki poori khoj ke nateeje (har script alag file)
    if (update && update._vg_vplan_cands && env.TG_TOKEN && update.auth === env.TG_TOKEN.slice(0, 16)) {
      await vpStoreCands(env, update);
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
    if (env.ALLOWED_CHAT_ID && chatId !== String(env.ALLOWED_CHAT_ID).trim()) {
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

    const text = (msg.text || "").trim();
    const tl = text.toLowerCase();
    if (!text) return new Response("ok", { status: 200 });

    // 2) Start / Menu / Guide (+ auto-sync Telegram "/" command autocomplete menu!)
    if (tl === "/start" || tl === "/menu") {
      await tgApi(env, "setMyCommands", { commands: BOT_COMMANDS });
      await tgReply(env.TG_TOKEN, chatId,
        "☁️ VideoTool Cloud v6.6 (Visual Planner /vplan + Mood BGM + Zero-Repeat) LIVE hai!\n✅ Short/Long alag Trends, Influencer category, Full-Screen Shorts aur Realistic Newspaper sab active hain:", true);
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
    if (tl === "/viralclips" || tl.startsWith("/viralclips ") || text.includes("/viralclips")) {
      const p = handleViralClipsCommand(env, chatId);
      if (ctx && ctx.waitUntil) ctx.waitUntil(p); else await p;
      return new Response("ok", { status: 200 });
    }
    // 2b.55) v6.6: 🗂 /vplan – Visual Planner (signed mobile page)
    if (tl === "/vplan" || tl.startsWith("/vplan ") || tl === "vplan" || text.includes("/vplan")) {
      await handleVplanCommand(env, chatId, new URL(request.url).origin);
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
    if (tl === "/aaj" || tl === "prompt" || tl === "प्रॉम्प्ट" || text.includes("Aaj shuru karo")) {
      await tgReply(env.TG_TOKEN, chatId,
        "📝 Neeche wala 5-Shorts Master Prompt COPY karo → ChatGPT ya Gemini me paste karo → jo script mile use yahan bhej do:", true);
      await tgReply(env.TG_TOKEN, chatId, SHORTS_PROMPT, false);
      return new Response("ok", { status: 200 });
    }
    if (tl === "/aaj long" || tl === "long prompt" || tl === "लॉन्ग प्रॉम्प्ट" || text.includes("Long Prompt")) {
      await tgReply(env.TG_TOKEN, chatId,
        "🎬 Neeche wala Long News+Fact Prompt COPY karo → ChatGPT ya Gemini me paste karo → jawab yahan bhej do:", true);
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
  if (env.ALLOWED_CHAT_ID && chatId !== String(env.ALLOWED_CHAT_ID).trim()) return;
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
    shortHandles: ["@A2Motivation", "@ThinkSchool", "@NitishRajput", "@AbhiandNiyu", "@dhruvrathee", "@RighttoShiksha", "@FactTechz", "@GauravThakur-GSF"],
    longHandles: ["@NitishRajput", "@dhruvrathee", "@ThinkSchool", "@GauravThakur-GSF", "@MohakMangal", "@AbhiandNiyu", "@StudyIQEducationLtd"],
  },
  business: {
    label: "💼 Business, Billionaires & History",
    modeHint: "business | history | mystery",
    visualRule: "CRITICAL FOR BUSINESS/BILLIONAIRES (Ratan Tata / Ambani / Adani / Think School / Nitish Rajput style): Name the exact founder, company, brand, deal, or factory (e.g., 'ratan tata portrait', 'tata motors factory line', 'mukesh ambani antilia mumbai', 'jaguar land rover car').",
    shortHandles: ["@ThinkSchool", "@A2Motivation", "@NitishRajput", "@dhruvrathee", "@LabourLawAdvisor", "@warikoo", "@AbhiandNiyu", "@CasestudybyShubham"],
    longHandles: ["@NitishRajput", "@dhruvrathee", "@ThinkSchool", "@GauravThakur-GSF", "@MohakMangal", "@StudyIQEducationLtd", "@AbhiandNiyu"],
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

async function scanCompetitorTrends(env, catKey = "facts", excludeIds = [], fmt = "SHORT", maxHandles = 12) {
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

  // 5) STRICT 15-DAY FRESH + BREAKOUT MULTIPLIER TIERS (v4.19)
  // Tier 1: Last 15 days AND >= 2.0x breakout (Gold!)
  // Tier 2: Last 15 days AND >= 1.3x strong performer (only if Tier 1 < 5)
  // Tier 3: Last 30 days AND >= 2.0x breakout backup (only if last 15d still < 5)
  // Tier 4: Last 30 days sorted by breakout multiplier (last resort, never old >30d unless empty)
  const fresh15 = all.filter(x => x.ageDays <= 15);
  const fresh30 = all.filter(x => x.ageDays <= 30);

  const pickTiered = (filterSeen) => {
    const ok = (x) => !filterSeen || !seenSet.has(x.id);
    const byScore = (a, b) => b.score - a.score;
    const t1 = fresh15.filter(x => x.outlierMult >= 2.0 && ok(x)).sort(byScore);
    const t2 = fresh15.filter(x => x.outlierMult >= 1.3 && x.outlierMult < 2.0 && ok(x)).sort(byScore);
    const t3 = fresh30.filter(x => x.ageDays > 15 && x.outlierMult >= 2.0 && ok(x)).sort(byScore);
    const t4 = fresh30.filter(x => x.outlierMult < 1.3 && ok(x)).sort((a, b) => (b.outlierMult - a.outlierMult) || (b.score - a.score));
    const ordered = [...t1, ...t2, ...t3, ...t4];
    if (ordered.length) return ordered;
    return all.filter(ok).sort(byScore);
  };

  let pool = pickTiered(true);
  // If unseen high-quality breakout items (<15d, >=1.3x) ran out, recycle 15-day breakouts instead of showing 0.5x junk!
  const unseenGood = pool.filter(x => x.ageDays <= 15 && x.outlierMult >= 1.3).length;
  const totalGood = fresh15.filter(x => x.outlierMult >= 1.3).length;
  const recycled = unseenGood < 3 && totalGood >= 3;
  if (recycled) {
    pool = pickTiered(false);
  } else if (pool.length < 3 && all.length > 0) {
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
      [{ text: "🧠 Facts & Science", callback_data: `tr:cat:facts:${modeTag}` }, { text: "💼 Business & History", callback_data: `tr:cat:business:${modeTag}` }],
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
  let basePrompt = isLongVideo ? `You are India's #1 viral Hindi Documentary Scriptwriter (Dhruv Rathee / Nitish Rajput pacing) for "The Viral Gyaan".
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
   - SMART REAL vs AI RULE (v8.0 — MAX 20-25% of lines): Use "|| AI: <8-14 vivid photorealistic documentary words>" ONLY where NO real camera existed (secret closed-door meetings, pre-1850 ancient history, inside space/black hole/microscopic science, or rare unfilmed wildlife action). ALSO use "|| AI:" (v8.0) for SPECIFIC ACTION / METAPHOR / HYPOTHETICAL moments that no stock or news footage can show (e.g. an arrow hitting a target, a van with all four tyres punctured, money vanishing from a wallet, a man frozen at a crossroads deciding) — describe the scene concretely with NO real person's face. NEVER use "|| AI:" for real people (living or photographed historical), famous buildings/forts/cities, real products/weapons/documents, or news events!
   - SMART AUTO 30FPS AI EXPLAINER (v4.18): Whenever a line explains HOW something works, a mechanism, process, anatomy, science/tech/finance/law/geopolitics breakdown, or comparison, add [explain: <clear visual mechanism/diagram to animate in 30fps>] BEFORE "||" (2-4 per Long script — NEVER on real living celebrities!).
   - MAP & CTA LIMITS: Use [map: Place, Country] AT MOST 2 times in the entire Long script (never repeat the same country!), [route: PlaceA -> PlaceB | Stat] for paths/flights/money flows, [news: Short Headline | Source] max 2-3 times. Last CTA line MUST end with "|| <cinematic hero closing visual of main topic>" (NEVER "tv screen" or "phone in hand"!).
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
  : `You are India's #1 viral Hindi YouTube Shorts Director for "The Viral Gyaan".
TASK:
1) Study this reference viral YouTube Short. Focus ONLY on the factual topic and WHAT REAL FOOTAGES, IMAGES, OBJECTS, PEOPLE, AND SCENES best explain it.
2) Write a 100% ORIGINAL, 100% FACTUAL Hindi YouTube Short script (40-55 sec) using the proven 4-Block Viral Retention Formula:
   - Line 1 (0-3s): Scroll-Stopper Curiosity/Shock Hook (a bold question or surprising fact that stops thumb-scroll in 2 seconds — ZERO slow intro, ZERO broken numbering, ZERO ** markdown!)
   - Lines 2-8: Fast Escalation with 2-3 concrete numbers/facts
   - Lines 9-14: Unexpected Twist / Big Reveal
   - Final Line: Ultra-short 2-sec CTA
   (NEVER copy/translate, and NEVER invent fake app features or fake stats${rewrite ? " — use a COMPLETELY DIFFERENT opening hook and angle than before" : ""}).
3) UNIVERSAL VISUAL HINT & DIGIT RULES (CRITICAL — FOLLOW FOR EVERY LINE):
   - STRICT LANGUAGE & FACT LOCK: Write ONLY in Hindi (Devanagari) + common English words — NEVER output Chinese/Bengali/foreign characters! NEVER invent fake names or fake facts.\n   - CURRENT YEAR IS ${curYear}. NEVER use outdated years like ${curYear - 2} as current! ALWAYS write ALL numbers & years in ENGLISH digits (e.g., 1999, ${curYear}, 15 Lakh, 230°C — NEVER Hindi digits like १९९९! NEVER use markdown ** bold!).
   - MULTI-SUBJECT ACCURATE HINTS (v6.39 — ZERO-FILLER 1-TO-1 SUBJECT LOCK): NEVER put random tourist/filler landmarks (like "india gate" or "parliament") unless that exact place is spoken in the line! Match EVERY concrete person/object/action spoken in the Hindi line in exact order separated by " ; " (e.g., if line says "15 din ka videshi paisa", write "reserve bank of india mumbai ; us dollar currency notes", NOT parliament!).  Every single "||" hint MUST list EVERY concrete subject/person/place/object in that line separated by " ; " (1 to 3 clean subjects max, 2-4 lowercase English words each — e.g., "narendra modi ; indian parliament ; constitution of india", "iphone 17 pro closeup"; NEVER bare "flag waving", "tv screen", "phone in hand", "statue", "rock concert", "new year balloons", "shocked face", "question mark", "subscribe animation").
   - SMART REAL vs AI RULE (v8.0 — MAX 20-25% of lines): Use "|| AI: <8-14 vivid photorealistic documentary words>" ONLY where NO real camera existed (secret closed-door meetings, pre-1850 ancient history, inside space/black hole/microscopic science, or rare unfilmed wildlife action). ALSO use "|| AI:" (v8.0) for SPECIFIC ACTION / METAPHOR / HYPOTHETICAL moments that no stock or news footage can show (e.g. an arrow hitting a target, a van with all four tyres punctured, money vanishing from a wallet, a man frozen at a crossroads deciding) — describe the scene concretely with NO real person's face. NEVER use "|| AI:" for real people (living or photographed historical), famous buildings/forts/cities, real products/weapons/documents, or news events!
   - SMART AUTO 30FPS AI EXPLAINER (v4.18): On 1-2 lines that explain HOW something works, a mechanism, comparison, or step-by-step concept, add [explain: <short mechanism/diagram to animate in 30fps>] BEFORE "||" (NEVER on real living celebrities!).
   - MAP & CTA LIMITS: Max 1 [map:] tag per Short (never repeat!), max 1-2 [news:]/[impact]/[ink] tags. Last Subscribe CTA line MUST end with "|| <hero closing visual of main topic>" (NEVER "tv screen" or "phone in hand"!).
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
    if (vidModel) {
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
  const transcript = await fetchYouTubeTranscriptText(video.id);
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
    if (env.ALLOWED_CHAT_ID && chatId !== String(env.ALLOWED_CHAT_ID).trim()) return;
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
  if (env.ALLOWED_CHAT_ID && chatId !== String(env.ALLOWED_CHAT_ID).trim()) return;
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
  const ctype = ext === "mp4" ? "video/mp4" : "image/jpeg";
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

  // 2) Create & Poll Instagram Reel via Cloudflare clean MP4 + Cover JPEG Media Bridge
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
    if (env.ALLOWED_CHAT_ID && chatId !== String(env.ALLOWED_CHAT_ID).trim()) return;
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
  if (env.ALLOWED_CHAT_ID && chatId !== String(env.ALLOWED_CHAT_ID).trim()) return;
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
  if (env.ALLOWED_CHAT_ID && chatId !== String(env.ALLOWED_CHAT_ID).trim()) return;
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
  if (env.ALLOWED_CHAT_ID && chatId !== String(env.ALLOWED_CHAT_ID).trim()) return;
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
let DAILY_SLOTS_IST = [
  { h: 9,  m: 30, label: "9:30 AM IST",  kind: "fact",  cat: "facts" },
  { h: 12, m: 0,  label: "12:00 PM IST", kind: "viral", cat: "crime" },
  { h: 14, m: 30, label: "2:30 PM IST",  kind: "fact",  cat: "business" },
  { h: 17, m: 0,  label: "5:00 PM IST",  kind: "viral", cat: "animals" },
  { h: 19, m: 30, label: "7:30 PM IST",  kind: "fact",  cat: "tech" },
  { h: 21, m: 30, label: "9:30 PM IST",  kind: "viral", cat: "science" },
];

function findNextFreeIstSlot(existingPending, nowMs = Date.now()) {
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
  try {                                          // v7.8: full 8 daytime slots from ap2TodaySlots
    const a2 = (await ap2Read(env)).ap;
    DAILY_SLOTS_IST = ap2TodaySlots(a2, ap2IstNow().today).map(x => ({ h: x.h, m: x.m, label: x.label }));
  } catch (e) {}
  const slot = findNextFreeIstSlot(pending, Date.now());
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
    `(Roz ke 3 slot /timing me dikhte hain — poora schedule: /schedule)`;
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
  if (env.ALLOWED_CHAT_ID && chatId !== String(env.ALLOWED_CHAT_ID).trim()) return;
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
  if (!trends.length && targetCat !== "business") {      // v7.11: category khaali -> business -> facts
    scanRes = await scanCompetitorTrends(env, targetCat === "legends" ? "business" : "facts", usedIds, slotMode, 3);
    trends = Array.isArray(scanRes) ? scanRes : ((scanRes && scanRes.items) || []);
  }
  if (!trends.length) { LAST_AP_FAIL_REASON = "no_trends"; return false; }
  const _legendRe = /(tata|ambani|adani|modi|salman|shah\s*rukh|srk|dhoni|kohli|kalam|musk|decision|faisla|badla|comeback|downfall|barbad|mistake|galti|empire|billionaire|story|kahani|secret|sach)/i;
  const legendHit = targetCat === "legends" ? trends.find(v => _legendRe.test(String((v && v.title) || ""))) : null;
  const breakout = legendHit || trends.find(v => Number(v.outlierMult || v.mult || v.ratio || 0) >= 3.0);
  const picked = Object.assign({}, breakout || trends[0], { fmt: slotMode, catKey: targetCat });
  if (apTag) picked.extraRule = await apxRecipeRule(env, slotMode);      // v8.2: visual-first + 85+ misaal
  const scriptRes = await callGeminiTrendScript(env, picked, false);
  const rawScript = (typeof scriptRes === "string") ? scriptRes : ((scriptRes && scriptRes.text) || "");
  if (!rawScript) { LAST_AP_FAIL_REASON = "no_script"; return false; }
  const parsed = parseTrendGeminiOutput(rawScript);
  let finalScript = (parsed && parsed.script) ? parsed.script : rawScript;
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
  { h: 12, m: 30, kind: "viral", mode: "SHORT", cat: "crime" },
  { h: 14, m: 30, kind: "fact",  mode: "SHORT", cat: "science" },
  { h: 16, m: 30, kind: "fact",  mode: "SHORT", cat: "science" },
  { h: 18, m: 30, kind: "fact",  mode: "LONG",  cat: "science" },
  { h: 20, m: 15, kind: "viral", mode: "SHORT", cat: "crime" },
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
    const kind = s.kind || "fact";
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
    if (env.ALLOWED_CHAT_ID && chatId !== String(env.ALLOWED_CHAT_ID).trim()) return;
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
// v6.6 VISUAL PLANNER (/vplan) – HMAC-signed mobile page: 1-15 scripts -> har line ke beats + mood -> 4-6 asli
// visual (Pexels / Pixabay / Wikimedia / Openverse) + ✨ AI FLUX + ✨ AI Explainer preview -> 1/2/3 tap (kram lock)
// -> Thumbnail Check -> Save (seekha/vplans/<id>.json) -> Render All (enqueueOrStart FIFO: "VPLAN_ID: id:k").
// =====================================================================================================
const VPLAN_TTL_SEC = 3 * 24 * 3600;

async function vpHmac(env, msg) {
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(String(env.TG_TOKEN || "")),
    { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(msg));
  return Array.from(new Uint8Array(sig)).map(b => b.toString(16).padStart(2, "0")).join("").slice(0, 40);
}

async function vpMakeLink(env, origin, chatId) {
  const exp = Math.floor(Date.now() / 1000) + VPLAN_TTL_SEC;
  const s = await vpHmac(env, `vplan.${chatId}.${exp}`);
  return `${origin}/vplan?c=${encodeURIComponent(chatId)}&e=${exp}&s=${s}`;
}

async function vpVerify(env, c, e, s) {
  if (!env.TG_TOKEN || !c || !e || !s) return false;
  if (Number(e) < Math.floor(Date.now() / 1000)) return false;
  if (env.ALLOWED_CHAT_ID && String(c) !== String(env.ALLOWED_CHAT_ID).trim()) return false;
  const want = await vpHmac(env, `vplan.${c}.${e}`);
  if (want.length !== String(s).length) return false;
  let d = 0;
  for (let i = 0; i < want.length; i++) d |= want.charCodeAt(i) ^ String(s).charCodeAt(i);
  return d === 0;
}

function vpJson(obj, status = 200) {
  return new Response(JSON.stringify(obj), {
    status, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" },
  });
}

async function handleVplanCommand(env, chatId, origin) {
  const link = await vpMakeLink(env, origin, chatId);
  await tgApi(env, "sendMessage", {
    chat_id: chatId,
    text: "🗂 VISUAL PLANNER (sirf aapke liye, 3 din valid)\n\n" +
      "1) 1-15 scripts paste karo (=== se alag) → Short/Long chuno\n" +
      "2) Har line ke beats + mood apne-aap → 4-6 visual har line pe\n" +
      "3) Tap = visual (2-3 tap = us KRAM me 2-3 shot) • ✨ AI • ✨ Explainer\n" +
      "4) Thumbnail Check → 💾 Save & Next → 🚀 Render All\n\n" +
      "Pexels/Pixabay ke liye Cloudflare Worker me PEXELS_KEY / PIXABAY_KEY daalo (na ho to Wikimedia + Openverse + AI chalega).",
    reply_markup: { inline_keyboard: [[{ text: "🗂 Visual Planner kholo", url: link }]] },
  });
}

function vpStripCamera(t) {
  return String(t || "")
    .replace(/\b(?:shot|captured|filmed|taken)\s+(?:on|with)\s+[^,.;]{0,40}/gi, "")
    .replace(/\b\d{2,3}\s*mm\b(?:\s+lens)?/gi, "")
    .replace(/\b(camera|lens|dslr|tripod|photographer|photojournalism|cinematographer|film crew|bokeh|footage|cinematic|stock)\b/gi, "")
    .replace(/\s{2,}/g, " ").replace(/^[\s,]+|[\s,]+$/g, "");
}

function vpLocalMood(t) {
  const s = String(t || "");
  if (/(मौत|मर गए|मर गया|मारे गए|हादसे|शहीद|दुख|दर्द|आंसू|आँसू|त्रासदी|हादसा|बर्बाद|तबाह|अनाथ|बेघर|भूख|मासूम|died|death|tragedy|grief)/i.test(s)) return "sad";
  if (/(रहस्य|राज़|सीक्रेट|छुपा|अजीब|सोचो|कल्पना|क्यों|कैसे|कौन|सवाल|पहेली|असली सच|लेकिन|मगर|अचानक|गायब|\?|mystery|secret|why|how)/i.test(s)) return "curious";
  if (/(सबसे बड़|रिकॉर्ड|पहली बार|जबरदस्त|धमाका|विस्फोट|लॉन्च|हमला|युद्ध|मिसाइल|करोड़|अरब|खुलासा|खतरनाक|record|biggest|launch|attack|war)/i.test(s)) return "engaging";
  return "normal";
}

function vpParseScript(raw) {
  const out = { title: "", mode: "", fmt: "", lines: [] };
  for (let ln of String(raw || "").split(/\n/)) {
    ln = ln.trim();
    if (!ln) continue;
    const up = ln.toUpperCase();
    if (/^(LONG|LAMBI)\b/.test(up) && !out.lines.length) { out.fmt = "long"; continue; }
    if (/^(SHORT|SHORTS)\b/.test(up) && !out.lines.length) { out.fmt = "short"; continue; }
    if (up.startsWith("TITLE:")) { out.title = ln.slice(6).trim(); continue; }
    if (/^(MODE|CATEGORY|STYLE):/.test(up)) { out.mode = ln.split(":").slice(1).join(":").trim(); continue; }
    if (ln.startsWith("#") || /^(KEYWORDS|HOOK TEXT|FACT CHECK)/.test(up)) continue;
    let hint = "";
    if (ln.includes("||")) { const p = ln.split("||"); ln = p[0].trim(); hint = p.slice(1).join(" ").trim(); }
    hint = hint.replace(/^AI\s*:\s*/i, "");
    const text = ln.replace(/\[[^\]]{0,120}\]/g, " ").replace(/\*{2,}/g, "").replace(/\s{2,}/g, " ").trim();
    if (!text || !/[\u0900-\u097F]/.test(text)) continue;
    out.lines.push({ text, hint });
  }
  return out;
}

async function vpGemini(env, prompt, timeoutMs = 25000) {
  const gKeys = getGeminiKeys(env);
  const models = ["gemini-flash-latest", "gemini-flash-lite-latest"];
  for (const key of gKeys) {
    for (const m of models) {
      try {
        const ctl = new AbortController(); const tm = setTimeout(() => ctl.abort(), timeoutMs);
        const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${m}:generateContent?key=${encodeURIComponent(key)}`, {
          method: "POST", signal: ctl.signal, headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ contents: [{ parts: [{ text: prompt }] }],
            generationConfig: { temperature: 0.25, responseMimeType: "application/json" } }),
        });
        clearTimeout(tm);
        if (!r.ok) continue;
        const j = await r.json();
        const txt = (((j.candidates || [])[0] || {}).content || {}).parts?.map(p => p.text || "").join("") || "";
        const obj = vpParseJson(txt);
        if (obj) return obj;
      } catch (e) {}
    }
  }
  const gk = (getGroqKeys(env)[0] || "").trim();   // v7.11: comma wali keys
  if (gk) {
    try {
      const r = await fetch("https://api.groq.com/openai/v1/chat/completions", {
        method: "POST", headers: { "Authorization": `Bearer ${gk}`, "Content-Type": "application/json" },
        body: JSON.stringify({ model: "llama-3.3-70b-versatile", temperature: 0.25, response_format: { type: "json_object" },
          messages: [{ role: "user", content: prompt }] }),
      });
      if (r.ok) {
        const j = await r.json();
        const obj = vpParseJson(((j.choices || [])[0] || {}).message?.content || "");
        if (obj) return obj;
      }
    } catch (e) {}
  }
  return null;
}

function vpParseJson(t) {
  try { return JSON.parse(t); } catch (e) {}
  const m = String(t || "").match(/\{[\s\S]*\}/);
  if (m) { try { return JSON.parse(m[0]); } catch (e) {} }
  return null;
}

const VP_BEAT_PROMPT = `You are the B-roll editor of a Hindi documentary channel. For EVERY numbered Hindi narration line,
break it into visual beats IN SPOKEN ORDER and give each beat a concrete English STOCK SEARCH phrase (2-5 words)
that literally shows those words. Every named country/city/person/object gets its own beat
(e.g. "जापान का जहाज़" -> "japanese warship at sea", never a camera). Short line (<7 words) = 1-2 beats, longer = 2-4.
Banned words in beats: camera, lens, shutter, footage, cinematic, stock, shot, scene, video, abstract, concept.
Also give the line's mood: curious (mystery/question/twist), sad (tragic/serious/loss), engaging (hook/reveal/record/action), normal (calm fact).
Also "explain": true only if an animated diagram explains the line better (process, rule, comparison, how-it-works).
Return ONLY JSON: {"lines":[{"n":1,"beats":["..",".."],"mood":"curious","explain":false}]}
LINES:
`;

async function vpBreakdown(env, body) {
  const fmt = body.fmt === "long" ? "long" : "short";
  const parsed = vpParseScript(body.script || "");
  if (!parsed.lines.length) return { ok: false, error: "Is script me Hindi lines nahi mili" };
  const L = parsed.lines.slice(0, 70);
  const res = L.map((x) => ({ text: x.text, beats: x.hint ? [x.hint] : [], mood: vpLocalMood(x.text), explain: false, picks: [] }));
  for (let a = 0; a < L.length; a += 18) {
    const chunk = L.slice(a, a + 18);
    const body_ = chunk.map((x, k) => `${a + k + 1}. ${x.text}${x.hint ? "   (editor hint: " + x.hint + ")" : ""}`).join("\n");
    const obj = await vpGemini(env, VP_BEAT_PROMPT + body_);
    for (const r of ((obj && obj.lines) || [])) {
      const i = Number(r.n) - 1;
      if (!(i >= a && i < a + chunk.length)) continue;
      const beats = (r.beats || []).map(b => vpStripCamera(b)).filter(b => b && b.length >= 3).slice(0, 4);
      if (beats.length) res[i].beats = Array.from(new Set((L[i].hint ? [L[i].hint] : []).concat(beats))).slice(0, 4);
      if (["curious", "sad", "engaging", "normal"].includes(String(r.mood || "").toLowerCase())) res[i].mood = String(r.mood).toLowerCase();
      res[i].explain = !!r.explain;
    }
  }
  for (const r of res) {                                   // AI na chale to bhi kuch to khoje (Latin shabd / line)
    if (!r.beats.length) {
      const lat = (r.text.match(/[A-Za-z0-9]{3,}/g) || []).join(" ");
      r.beats = [lat || r.text.split(/\s+/).slice(0, 5).join(" ")];
    }
  }
  if (res.length && res[0].mood === "normal") res[0].mood = "engaging";
  return { ok: true, fmt: parsed.fmt || fmt, title: parsed.title, mode: parsed.mode, lines: res };
}

async function vpFetchJson(url, headers = {}, ms = 9000) {
  try {
    const ctl = new AbortController(); const tm = setTimeout(() => ctl.abort(), ms);
    const r = await fetch(url, { headers: Object.assign({ "User-Agent": "VG-VideoTool/6.6 (vplan; personal)" }, headers), signal: ctl.signal });
    clearTimeout(tm);
    if (!r.ok) return null;
    return await r.json();
  } catch (e) { return null; }
}

async function vpSearch(env, body) {
  const q = vpStripCamera(String(body.q || "")).slice(0, 80);
  if (!q) return { ok: true, items: [] };
  const vertical = body.fmt !== "long";
  const page = Math.max(1, Math.min(8, Number(body.page || 1)));
  const jobs = [];
  const pk = String(env.PEXELS_KEY || "").trim();
  const xk = String(env.PIXABAY_KEY || "").trim();
  if (pk) {
    jobs.push(vpFetchJson(`https://api.pexels.com/videos/search?query=${encodeURIComponent(q)}&per_page=4&page=${page}&orientation=${vertical ? "portrait" : "landscape"}`, { Authorization: pk }).then(j => ((j && j.videos) || []).map(v => {
      const files = (v.video_files || []).filter(f => (f.file_type || "").includes("mp4") && f.width && f.height);
      files.sort((a, b) => Math.abs(Math.max(a.width, a.height) - 1920) - Math.abs(Math.max(b.width, b.height) - 1920));
      const f = files[0];
      return f ? { type: "video", url: f.link, thumb: v.image, src: "pexels", dur: v.duration, credit: `Pexels / ${(v.user || {}).name || ""}` } : null;
    })));
    jobs.push(vpFetchJson(`https://api.pexels.com/v1/search?query=${encodeURIComponent(q)}&per_page=2&page=${page}&orientation=${vertical ? "portrait" : "landscape"}`, { Authorization: pk }).then(j => ((j && j.photos) || []).map(p => ({
      type: "image", url: (p.src || {}).large2x || (p.src || {}).original, thumb: (p.src || {}).medium, src: "pexels", credit: `Pexels / ${p.photographer || ""}` }))));
  }
  if (xk) {
    jobs.push(vpFetchJson(`https://pixabay.com/api/videos/?key=${encodeURIComponent(xk)}&q=${encodeURIComponent(q)}&per_page=3&page=${page}&safesearch=true`).then(j => ((j && j.hits) || []).map(h => {
      const v = (h.videos || {}); const m = v.medium || v.small || v.large || {};
      return m.url ? { type: "video", url: m.url, thumb: m.thumbnail || (v.tiny || {}).thumbnail || "", src: "pixabay", dur: h.duration, credit: `Pixabay / ${h.user || ""}` } : null;
    })));
    jobs.push(vpFetchJson(`https://pixabay.com/api/?key=${encodeURIComponent(xk)}&q=${encodeURIComponent(q)}&per_page=3&page=${page}&image_type=photo&safesearch=true`).then(j => ((j && j.hits) || []).map(h => ({
      type: "image", url: h.largeImageURL, thumb: h.webformatURL, src: "pixabay", credit: `Pixabay / ${h.user || ""}` }))));
  }
  jobs.push(vpFetchJson(`https://commons.wikimedia.org/w/api.php?action=query&format=json&origin=*&generator=search&gsrnamespace=6&gsrlimit=4&gsroffset=${(page - 1) * 4}&gsrsearch=${encodeURIComponent(q + " filetype:bitmap")}&prop=imageinfo&iiprop=url|extmetadata&iiurlwidth=480`).then(j => Object.values(((j && j.query) || {}).pages || {}).map(p => {
    const ii = (p.imageinfo || [])[0] || {};
    const art = String(((ii.extmetadata || {}).Artist || {}).value || "").replace(/<[^>]+>/g, "").slice(0, 60);
    return ii.url ? { type: "image", url: ii.thumburl && ii.width > 1600 ? ii.url : ii.url, thumb: ii.thumburl || ii.url, src: "wikimedia", credit: `Wikimedia Commons / ${art}` } : null;
  })));
  if (!pk && !xk) {
    jobs.push(vpFetchJson(`https://api.openverse.org/v1/images/?q=${encodeURIComponent(q)}&page_size=4&page=${page}&mature=false`).then(j => ((j && j.results) || []).map(r => ({
      type: "image", url: r.url, thumb: r.thumbnail || r.url, src: "openverse", credit: `${r.creator || "Openverse"} (${r.license || "cc"})` }))));
  }
  let all = (await Promise.all(jobs)).flat().filter(x => x && x.url && x.thumb);
  const words = q.split(/\s+/).filter(Boolean);
  if (all.length < 3 && words.length > 2 && !body._relaxed) {        // v6.7: lambi query pe kuch nahi -> chhoti se dobara
    const r2 = await vpSearch(env, Object.assign({}, body, { q: words.slice(0, 2).join(" "), _relaxed: true }));
    all = all.concat(r2.items || []);
  }
  const vids = all.filter(x => x.type === "video"), ims = all.filter(x => x.type === "image");
  const items = [];
  while ((vids.length || ims.length) && items.length < 8) {
    if (vids.length) items.push(vids.shift());
    if (ims.length && items.length < 8) items.push(ims.shift());
  }
  return { ok: true, q, items };
}

function vpB64ToBytes(b64) {
  const bin = atob(b64); const u = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
  return u;
}

async function vpAi(env, body, chatId) {
  const prompt = vpStripCamera(String(body.prompt || "")).slice(0, 600);
  if (!prompt) return { ok: false, error: "prompt khaali" };
  const vertical = body.fmt !== "long";
  const full = `Photorealistic real-world scene: ${prompt}. ${vertical ? "Vertical composition, main subject large and centered." : "Wide composition."} Natural light, realistic colors, sharp focus, true-to-life detail.`;
  const seed = Number(body.seed || 0) || Math.floor(Math.random() * 1e9);
  let b64 = "";
  // v6.7: 1) Worker AI binding  2) Cloudflare REST (Worker secret CF_API_TOKEN)  3) render ke waqt GitHub pe banegi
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
  if (!b64) return { ok: true, deferred: true, prompt };
  let fid = "";
  try {                                               // Telegram me rakh ke turant delete -> file_id (repo bhaari nahi)
    const fd = new FormData();
    fd.append("chat_id", String(chatId));
    fd.append("disable_notification", "true");
    fd.append("document", new Blob([vpB64ToBytes(b64)], { type: "image/jpeg" }), "vplan_ai.jpg");
    const r = await fetch(`https://api.telegram.org/bot${env.TG_TOKEN}/sendDocument`, { method: "POST", body: fd });
    const j = await r.json();
    fid = ((j.result || {}).document || {}).file_id || "";
    const mid = (j.result || {}).message_id;
    if (mid) await tgApi(env, "deleteMessage", { chat_id: chatId, message_id: mid });
  } catch (e) {}
  return { ok: true, img: "data:image/jpeg;base64," + b64, tg_file_id: fid, prompt };
}

const VP_EXP_PROMPT = `Design a premium Hindi documentary explainer card for this narration line.
Line (Hindi): {LINE}
Visual beat: {BEAT}
Return ONLY JSON {"headline":"2-5 Hindi words","steps":["2-5 Hindi words","2-5 Hindi words","(optional 3rd)"],"subject":"English: one concrete real photo subject for the background (no text, no camera)"}
Steps = cause -> effect in order, ONLY facts/numbers present in the line.`;

async function vpExplainer(env, body) {
  const line = String(body.line || "").slice(0, 400);
  const obj = await vpGemini(env, VP_EXP_PROMPT.replace("{LINE}", line).replace("{BEAT}", String(body.beat || "")), 20000);
  if (obj && obj.headline && Array.isArray(obj.steps) && obj.steps.length >= 2) {
    return { ok: true, headline: String(obj.headline).slice(0, 40), steps: obj.steps.map(s => String(s).slice(0, 40)).slice(0, 3),
      subject: vpStripCamera(obj.subject || body.beat || "") };
  }
  const parts = line.replace(/[।?!]/g, "").split(/,|\s(?:और|लेकिन|मगर|क्योंकि|इसलिए|तो)\s/).map(s => s.trim().split(/\s+/).slice(0, 5).join(" ")).filter(s => s.split(" ").length >= 2).slice(0, 3);
  return { ok: true, headline: line.split(/\s+/).slice(0, 4).join(" "), steps: parts.length >= 2 ? parts : [line.split(/\s+/).slice(0, 5).join(" ")], subject: vpStripCamera(body.beat || "") };
}

function vpCleanPick(p) {
  if (!p || typeof p !== "object") return null;
  const t = String(p.type || "");
  if (t === "explainer") {
    return { type: "explainer", headline: String(p.headline || "").slice(0, 60), steps: (p.steps || []).map(s => String(s).slice(0, 60)).slice(0, 3),
      subject: String(p.subject || "").slice(0, 200), bg: vpCleanPick(p.bg) };
  }
  if (t === "ai") return p.tg_file_id ? { type: "ai", tg_file_id: String(p.tg_file_id), prompt: String(p.prompt || "").slice(0, 300) } : null;
  if (t === "ai_prompt") return p.prompt ? { type: "ai_prompt", prompt: String(p.prompt).slice(0, 400) } : null;
  if (t === "map") return p.place ? { type: "map", place: String(p.place).slice(0, 60), style: p.style === "route" ? "route" : "zoom", to: String(p.to || "").slice(0, 60) } : null;
  if ((t === "video" || t === "image") && /^https:\/\//.test(String(p.url || ""))) {
    const o = { type: t, url: String(p.url), thumb: /^https:\/\//.test(String(p.thumb || "")) ? String(p.thumb) : "", src: String(p.src || "").slice(0, 24), credit: String(p.credit || "").slice(0, 160) };
    if (p.yt && /^[A-Za-z0-9_-]{6,15}$/.test(String(p.yt))) o.yt = String(p.yt);
    if (Number(p.ss) > 0) o.ss = Math.min(36000, Math.round(Number(p.ss) * 10) / 10);
    return o;
  }
  return null;
}

async function vpSave(env, body) {
  const id = /^[A-Za-z0-9_\-]{6,40}$/.test(String(body.batch_id || "")) ? String(body.batch_id) :
    ("vp" + new Date().toISOString().slice(0, 16).replace(/[-:T]/g, "") + Math.random().toString(36).slice(2, 6));
  const scripts = (body.scripts || []).slice(0, 15).map(sc => ({
    title: String(sc.title || "").slice(0, 120), mode: String(sc.mode || "").slice(0, 30),
    fmt: sc.fmt === "long" ? "long" : "short",
    lines: (sc.lines || []).slice(0, 80).map(l => ({
      text: String(l.text || "").slice(0, 500), mood: ["curious", "sad", "engaging", "normal"].includes(l.mood) ? l.mood : "",
      beats: (l.beats || []).map(b => String(b).slice(0, 80)).slice(0, 4),
      picks: (l.picks || []).map(vpCleanPick).filter(Boolean).slice(0, 3),
    })),
    thumb: sc.thumb ? { bg: vpCleanPick(sc.thumb.bg), text: String(sc.thumb.text || "").slice(0, 60),
      subject: String(sc.thumb.subject || "").slice(0, 80), arrow: sc.thumb.arrow !== false } : null,
  }));
  const path = `/contents/seekha/vplans/${id}.json`;
  const cur = await readGhJson(env, path, null);
  const ok = await writeGhJson(env, path, { batch_id: id, saved: Date.now(), scripts }, cur.sha, `vplan save ${id} (${scripts.length})`);
  return ok ? { ok: true, batch_id: id, n: scripts.length } : { ok: false, error: "GitHub save fail (GH_TOKEN Contents: write?)" };
}

async function vpLoad(env, body) {
  const id = String(body.batch_id || "");
  if (!/^[A-Za-z0-9_\-]{6,40}$/.test(id)) return { ok: false, error: "galat batch id" };
  const cur = await readGhJson(env, `/contents/seekha/vplans/${id}.json`, null);
  return cur.data ? { ok: true, data: cur.data } : { ok: false, error: "batch nahi mila" };
}

async function vpRender(env, body, chatId) {
  const saved = await vpSave(env, body);
  if (!saved.ok) return saved;
  const sc = (body.scripts || []).slice(0, 15);
  const items = sc.map((s, k) => ({ script: `VPLAN_ID: ${saved.batch_id}:${k}`, mode: s.fmt === "long" ? "LONG" : "SHORT", ts: Date.now() }));
  const res = await enqueueOrStart(env, items);
  const tot = res.started + res.queued;
  await tgReply(env.TG_TOKEN, chatId, tot > 0
    ? `🗂 Visual Planner batch ${saved.batch_id}: ${res.started} video shuru + ${res.queued} queue me.\nAapke chune visuals, mood aur thumbnail hi lagenge. /status se haal dekho.`
    : "❌ Visual Planner render shuru nahi hua (GH_TOKEN / queue).", true);
  return { ok: tot > 0, batch_id: saved.batch_id, started: res.started, queued: res.queued };
}

async function vpDeepSearch(env, body) {
  const saved = await vpSave(env, body);
  if (!saved.ok) return saved;
  const ok = await dispatchGH(env, "make_video.yml", { script: `VPLAN_SEARCH: ${saved.batch_id}`, mode: "SHORT" });
  return ok ? { ok: true, batch_id: saved.batch_id, queued: LAST_GH_QUEUED } : { ok: false, error: "GitHub khoj shuru nahi hui: " + (LAST_GH_DISPATCH_ERR || "") };
}

async function vpReadRaw(env, path) {
  try {
    const r = await fetch(`https://api.github.com/repos/${env.GH_REPO}/contents/${path}?ref=main&t=${Date.now()}`, {
      headers: { Authorization: `Bearer ${env.GH_TOKEN}`, Accept: "application/vnd.github.raw", "User-Agent": "VideoTool-Cloud-Worker" } });
    if (!r.ok) return null;
    return JSON.parse(await r.text());
  } catch (e) { return null; }
}

async function vpStoreCands(env, u) {
  const id = String(u.batch_id || "");
  if (!/^[A-Za-z0-9_\-]{6,40}$/.test(id)) return;
  if (u.done) {
    const path = `/contents/seekha/vplans/${id}_status.json`;
    const cur = await readGhJson(env, path, null);
    await writeGhJson(env, path, { done: true, n: u.n || 0, stats: u.stats || {}, t: Date.now() }, cur.sha, `vplan khoj done ${id}`);
    return;
  }
  const k = Math.max(0, Math.min(14, Number(u.k || 0)));
  const lines = (u.lines || []).slice(0, 80).map(l => ({ cands: (l.cands || []).slice(0, 30).map(c => {
    const t = String(c.type || "");
    if (t === "map") return { type: "map", place: String(c.place || "").slice(0, 60), style: "zoom", src: "map", beat: String(c.beat || "").slice(0, 60) };
    const o = vpCleanPick(c);
    if (!o) return null;
    if (c.dur) o.dur = Number(c.dur) || null;
    if (c.beat) o.beat = String(c.beat).slice(0, 60);
    if (c.title) o.title = String(c.title).slice(0, 90);
    return o;
  }).filter(Boolean) }));
  const path = `/contents/seekha/vplans/${id}_c${k}.json`;
  const cur = await readGhJson(env, path, null);
  await writeGhJson(env, path, { k, lines, t: Date.now() }, cur.sha, `vplan khoj ${id} #${k + 1}`);
}

async function vpCands(env, body) {
  const id = String(body.batch_id || "");
  if (!/^[A-Za-z0-9_\-]{6,40}$/.test(id)) return { ok: false, error: "batch id nahi" };
  const k = Math.max(0, Math.min(14, Number(body.k || 0)));
  const [st, c] = await Promise.all([vpReadRaw(env, `seekha/vplans/${id}_status.json`), vpReadRaw(env, `seekha/vplans/${id}_c${k}.json`)]);
  return { ok: true, done: !!(st && st.done), stats: (st && st.stats) || null, lines: (c && c.lines) || null };
}

async function handleVplanHttp(request, env) {
  const u = new URL(request.url);
  if (request.method === "GET" && u.pathname === "/vplan") {
    const ok = await vpVerify(env, u.searchParams.get("c"), u.searchParams.get("e"), u.searchParams.get("s"));
    if (!ok) return new Response("Link expire / galat. Telegram me /vplan dobara bhejo.", { status: 403 });
    return new Response(VPLAN_HTML, { status: 200, headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store",
      "X-Robots-Tag": "noindex", "Referrer-Policy": "no-referrer" } });
  }
  if (request.method === "POST" && u.pathname.startsWith("/vplan/api/")) {
    let body = {};
    try { body = await request.json(); } catch (e) { return vpJson({ ok: false, error: "bad json" }, 400); }
    const a = body.auth || {};
    if (!(await vpVerify(env, a.c, a.e, a.s))) return vpJson({ ok: false, error: "auth" }, 403);
    const act = u.pathname.slice("/vplan/api/".length);
    try {
      if (act === "breakdown") return vpJson(await vpBreakdown(env, body));
      if (act === "search") return vpJson(await vpSearch(env, body));
      if (act === "ai") return vpJson(await vpAi(env, body, a.c));
      if (act === "explainer") return vpJson(await vpExplainer(env, body));
      if (act === "save") return vpJson(await vpSave(env, body));
      if (act === "load") return vpJson(await vpLoad(env, body));
      if (act === "render") return vpJson(await vpRender(env, body, a.c));
      if (act === "deepsearch") return vpJson(await vpDeepSearch(env, body));
      if (act === "cands") return vpJson(await vpCands(env, body));
    } catch (e) { return vpJson({ ok: false, error: String(e).slice(0, 160) }, 500); }
    return vpJson({ ok: false, error: "unknown action" }, 404);
  }
  return null;
}

const VPLAN_HTML = `<!DOCTYPE html><html lang="hi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>VG Visual Planner</title><meta name="robots" content="noindex">
<style>
:root{--bg:#0b0f19;--card:#141a29;--card2:#1b2336;--line:#2a3550;--tx:#eef2ff;--mut:#9aa6c2;--acc:#facc15;--ok:#22c55e;--bad:#ef4444;--cur:#38bdf8;--sad:#a78bfa;--eng:#fb923c;--nor:#94a3b8}
*{box-sizing:border-box}html,body{margin:0;background:var(--bg);color:var(--tx);font-family:system-ui,-apple-system,"Noto Sans Devanagari",sans-serif;font-size:15px}
body{padding:env(safe-area-inset-top,0) 0 calc(86px + env(safe-area-inset-bottom,0))}
header{position:sticky;top:0;z-index:20;background:rgba(11,15,25,.96);backdrop-filter:blur(8px);border-bottom:1px solid var(--line);padding:10px 12px}
h1{font-size:17px;margin:0 0 4px}.row{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
button{font:inherit;border:1px solid var(--line);background:var(--card2);color:var(--tx);border-radius:10px;padding:9px 12px;min-height:40px}
button.pri{background:var(--acc);color:#111;border-color:var(--acc);font-weight:700}button.on{outline:2px solid var(--acc)}
button:disabled{opacity:.5}textarea,input{font:inherit;width:100%;background:var(--card);color:var(--tx);border:1px solid var(--line);border-radius:10px;padding:10px}
textarea{min-height:190px}.wrap{padding:12px;max-width:900px;margin:0 auto}
.tabs{display:flex;gap:6px;overflow-x:auto;padding:6px 0 2px}.tabs button{flex:0 0 auto;padding:6px 11px;min-height:34px}
.tabs .done{border-color:var(--ok)}
.deep{display:flex;gap:8px;align-items:center;margin-top:6px}.deep button{flex:0 0 auto;padding:7px 11px;min-height:36px;font-size:13px;background:#1e3a5f;border-color:#38bdf8}
.deep span{font-size:12px;color:var(--mut)}
.lc{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:11px;margin:12px 0}
.lt{font-size:16px;line-height:1.45;margin:2px 0 8px}.ln{color:var(--mut);font-size:12px}
.shots{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin:6px 0 4px}
.slot{position:relative;border:2px dashed var(--line);border-radius:10px;aspect-ratio:9/12;overflow:hidden;background:#0a0e18;display:flex;align-items:center;justify-content:center;color:var(--mut);font-size:12px;text-align:center}
.long .slot{aspect-ratio:16/10}.slot.f{border-style:solid;border-color:var(--acc)}
.slot img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.slot .n{position:absolute;left:4px;top:4px;background:var(--acc);color:#111;font-weight:800;border-radius:50%;width:22px;height:22px;display:flex;align-items:center;justify-content:center;font-size:12px}
.slot .sl{position:absolute;left:0;right:0;bottom:0;background:rgba(0,0,0,.72);font-size:10px;padding:2px 3px;color:#fff}
.slot .ctl{position:absolute;right:3px;top:3px;display:flex;gap:3px}.slot .ctl b{background:rgba(0,0,0,.75);border-radius:6px;padding:1px 6px;font-size:13px;color:#fff}
.hint{font-size:11px;color:var(--mut);margin-bottom:6px}
.moods button{padding:4px 9px;min-height:30px;font-size:13px;border-radius:20px}
.moods .curious.on{background:var(--cur);color:#04121b}.moods .sad.on{background:var(--sad);color:#120a24}.moods .engaging.on{background:var(--eng);color:#1f0c00}.moods .normal.on{background:var(--nor);color:#0b1220}
.beats,.filt{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0}.beats button,.filt button{padding:4px 10px;min-height:30px;font-size:13px;border-radius:20px}
.filt button{font-size:12px;padding:3px 9px;min-height:28px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}@media(min-width:640px){.grid{grid-template-columns:repeat(4,1fr)}}
.tile{position:relative;border-radius:10px;overflow:hidden;background:#000;border:2px solid transparent;aspect-ratio:9/16}
.long .tile{aspect-ratio:16/9}.tile img{width:100%;height:100%;object-fit:cover;display:block}
.tile .tag{position:absolute;left:4px;bottom:4px;font-size:10px;background:rgba(0,0,0,.75);padding:1px 5px;border-radius:6px}
.tile .tag.yt{background:#c4302b}.tile .tag.x{background:#111;border:1px solid #555}.tile .tag.pinterest{background:#bd081c}.tile .tag.map{background:#0e7490}
.tile .ord{position:absolute;right:4px;top:4px;width:26px;height:26px;border-radius:50%;background:var(--acc);color:#111;font-weight:800;display:none;align-items:center;justify-content:center}
.tile.sel{border-color:var(--acc)}.tile.sel .ord{display:flex}
.tile .eye{position:absolute;left:4px;top:4px;background:rgba(0,0,0,.78);border-radius:8px;padding:3px 7px;font-size:12px}
.tile .dur{position:absolute;right:4px;bottom:4px;font-size:10px;background:rgba(0,0,0,.75);padding:1px 5px;border-radius:6px}
.mapt{width:100%;height:100%;background:radial-gradient(circle at 50% 40%,#0e7490,#06121f 70%);display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;font-weight:800;font-size:13px;padding:6px}
.mapt i{font-style:normal;font-size:28px}.mapt small{font-weight:500;font-size:10px;color:#a5f3fc}
.aip{width:100%;height:100%;background:linear-gradient(160deg,#3b0764,#0b0f19);display:flex;align-items:center;justify-content:center;text-align:center;font-size:11px;padding:8px}
.exp{position:relative;width:100%;height:100%;background:#0a0f1c center/cover no-repeat}
.exp .h{position:absolute;left:6%;right:6%;top:9%;font-size:10px;font-weight:800;text-align:center;background:rgba(8,12,24,.78);border:1px solid var(--acc);border-radius:8px;padding:3px}
.exp .st{position:absolute;left:8%;right:8%;top:28%;display:flex;flex-direction:column;gap:4px}
.long .exp .st{flex-direction:row}.exp .st div{font-size:9px;font-weight:700;background:rgba(10,14,26,.85);border:1px solid rgba(250,204,21,.7);border-radius:6px;padding:3px}
.tools{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}.tools button{padding:6px 10px;min-height:34px;font-size:13px}
.qrow{display:flex;gap:6px;margin-top:6px}.qrow input{padding:7px}.qrow button{flex:0 0 auto}
.foot{position:fixed;left:0;right:0;bottom:0;z-index:30;background:rgba(11,15,25,.97);border-top:1px solid var(--line);padding:10px 12px calc(10px + env(safe-area-inset-bottom,0));display:flex;gap:8px}
.foot button{flex:1}.toast{position:fixed;left:50%;bottom:96px;transform:translateX(-50%);background:#111827;border:1px solid var(--line);padding:9px 14px;border-radius:12px;z-index:60;display:none;max-width:92vw}
.thumb{background:var(--card);border:1px solid var(--acc);border-radius:14px;padding:11px;margin:16px 0}
.tp{position:relative;width:min(100%,260px);aspect-ratio:9/16;border-radius:12px;overflow:hidden;background:#111 center/cover no-repeat;margin:8px auto}
.long .tp{width:100%;aspect-ratio:16/9}.tp .tt{position:absolute;left:6%;right:6%;top:24%;background:#ffee00;color:#111;font-weight:900;text-align:center;font-size:22px;border:3px solid #000;border-radius:8px;padding:6px;line-height:1.15}
.long .tp .tt{top:auto;bottom:10%;right:40%}.tp .ar{position:absolute;right:10%;bottom:22%;font-size:13px;background:rgba(239,68,68,.9);padding:3px 7px;border-radius:8px;display:none}
.small{font-size:12px;color:var(--mut)}.hide{display:none!important}label.sw{display:flex;gap:8px;align-items:center}
.modal{position:fixed;inset:0;z-index:50;background:rgba(0,0,0,.86);display:none;align-items:center;justify-content:center;padding:14px}
.modal .box{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px;width:min(520px,100%);max-height:92vh;overflow:auto}
.modal video,.modal iframe,.modal img{width:100%;max-height:56vh;border:0;border-radius:10px;background:#000;display:block}
.modal .row{margin-top:10px}
</style></head><body>
<header><h1>🗂 Visual Planner</h1><div class="small" id="hdr">Script paste karo → Breakdown</div><div class="tabs" id="tabs"></div>
<div class="deep hide" id="deepbar"><button id="bDeep">🔎 Tool ki poori khoj</button><span id="deepst">YouTube · X · Pinterest · Pixabay · Wikimedia · NASA · Archive · Map</span></div></header>
<div class="wrap" id="app"></div>
<div class="foot"><button id="bSave">💾 Save &amp; Next</button><button class="pri" id="bRender">🚀 Render All</button></div>
<div class="toast" id="toast"></div>
<div class="modal" id="modal"><div class="box" id="mbox"></div></div>
<script>
var P=new URLSearchParams(location.search);var AUTH={c:P.get("c"),e:P.get("e"),s:P.get("s")};
var KEY="vgvp_"+AUTH.c;var ST=load()||{batch_id:"",fmt:"short",raw:"",scripts:[],cur:0,deep:null};
var MOODS=[["curious","🤔 Curious"],["sad","😢 Sad"],["engaging","⚡ Engaging"],["normal","📘 Normal"]];
var FILTERS=[["all","Sab"],["video","🎥 Video"],["youtube","YouTube"],["x","X"],["pinterest","Pinterest"],["image","🖼 Photo"],["map","🗺 Map"]];
var CAND={},FILT={},DEEP={},POLL=null;
function load(){try{return JSON.parse(localStorage.getItem(KEY)||"null")}catch(e){return null}}
function persist(){try{var c=JSON.parse(JSON.stringify(ST));c.scripts.forEach(function(s){s.lines.forEach(function(l){l.picks.forEach(strip)});if(s.thumb&&s.thumb.bg)strip(s.thumb.bg)});localStorage.setItem(KEY,JSON.stringify(c))}catch(e){}}
function strip(p){if(!p)return;if(p.thumb&&String(p.thumb).indexOf("data:")===0)p.thumb="";if(p.bg)strip(p.bg)}
function toast(t,ms){var e=document.getElementById("toast");e.textContent=t;e.style.display="block";clearTimeout(toast.t);toast.t=setTimeout(function(){e.style.display="none"},ms||2800)}
function api(a,b){b=b||{};b.auth=AUTH;return fetch("/vplan/api/"+a,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)}).then(function(r){return r.json()}).catch(function(e){return{ok:false,error:String(e)}})}
function esc(t){return String(t||"").replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function el(h){var d=document.createElement("div");d.innerHTML=h;return d.firstElementChild}
function cur(){return ST.scripts[ST.cur]}
function kind(it){var s=String(it.src||"").toLowerCase();if(it.type==="map")return"map";if(s.indexOf("youtube")===0)return"youtube";if(s==="x")return"x";if(s==="pinterest")return"pinterest";return it.type}
function same(a,b){if(!a||!b||a.type!==b.type)return false;if(a.type==="map")return a.place===b.place&&a.style===b.style;if(a.type==="explainer")return a.headline===b.headline&&String(a.steps)===String(b.steps);if(a.type==="ai_prompt")return a.prompt===b.prompt;
 return !!(a.yt&&a.yt===b.yt)||!!(a.url&&a.url===b.url)||!!(a.tg_file_id&&a.tg_file_id===b.tg_file_id)}
function renderInput(){var a=document.getElementById("app");document.getElementById("tabs").innerHTML="";document.getElementById("deepbar").className="deep hide";a.className="wrap";
 a.innerHTML='<div class="row" style="margin-bottom:8px"><button id="fS">📱 Short 9:16</button><button id="fL">📺 Long 16:9</button><button id="addS">+ Add Script</button></div>'+
 '<textarea id="raw" placeholder="1 se 15 scripts paste karo. Har script ke beech ek line me ===\\n\\nTITLE: ...\\nपहली लाइन...\\nदूसरी लाइन..."></textarea>'+
 '<div class="row" style="margin-top:10px"><button class="pri" id="go" style="flex:1">⚡ Breakdown (beats + mood + visuals)</button></div>'+
 '<p class="small">Breakdown ke baad upar <b>🔎 Tool ki poori khoj</b> dabao – aapka VideoTool GitHub pe YouTube, X, Pinterest, Pixabay, Wikimedia, NASA, Archive se har line ke visual laayega (3-5 min).</p>'+
 (ST.scripts.length?'<button id="back" style="width:100%">↩️ Pichhla plan kholo ('+ST.scripts.length+' scripts)</button>':'');
 document.getElementById("raw").value=ST.raw||"";
 function fm(){document.getElementById("fS").className=ST.fmt==="short"?"on":"";document.getElementById("fL").className=ST.fmt==="long"?"on":""}fm();
 document.getElementById("fS").onclick=function(){ST.fmt="short";fm()};document.getElementById("fL").onclick=function(){ST.fmt="long";fm()};
 document.getElementById("addS").onclick=function(){var r=document.getElementById("raw");r.value=r.value.replace(/\\s+$/,"")+"\\n===\\n";r.focus()};
 if(document.getElementById("back"))document.getElementById("back").onclick=function(){renderPlan()};
 document.getElementById("go").onclick=breakdown}
function breakdown(){var raw=document.getElementById("raw").value;ST.raw=raw;
 var parts=raw.split(/\\n\\s*={3,}\\s*\\n/).map(function(s){return s.trim()}).filter(function(s){return s.length>=10}).slice(0,15);
 if(!parts.length){toast("Script khaali hai");return}
 ST.scripts=[];ST.batch_id="";ST.cur=0;ST.deep=null;DEEP={};CAND={};var btn=document.getElementById("go");btn.disabled=true;var k=0;
 (function next(){if(k>=parts.length){btn.disabled=false;persist();renderPlan();toast("Ab upar 🔎 Tool ki poori khoj dabao – YouTube/X/Pinterest video bhi aayenge",5000);return}
  btn.textContent="⏳ Script "+(k+1)+"/"+parts.length+" samajh raha hoon...";
  api("breakdown",{script:parts[k],fmt:ST.fmt}).then(function(r){
   if(r&&r.ok){ST.scripts.push({title:r.title||"",mode:r.mode||"",fmt:r.fmt||ST.fmt,lines:r.lines,thumb:{bg:null,text:(r.title||"").split("|").pop().trim(),subject:"",arrow:true},done:false})}
   else toast("Script "+(k+1)+": "+((r&&r.error)||"fail"));k++;next()})})()}
function renderTabs(){var t=document.getElementById("tabs");t.innerHTML="";
 var b0=el('<button>✏️ Scripts</button>');b0.onclick=renderInput;t.appendChild(b0);
 ST.scripts.forEach(function(s,i){var b=el('<button class="'+(i===ST.cur?"on ":"")+(s.done?"done":"")+'">S'+(i+1)+(s.done?" ✓":"")+'</button>');b.onclick=function(){ST.cur=i;renderPlan();window.scrollTo(0,0)};t.appendChild(b)});
 document.getElementById("deepbar").className="deep";deepStatus()}
function deepStatus(m){var s=document.getElementById("deepst");if(m){s.textContent=m;return}
 if(!ST.deep)s.textContent="YouTube · X · Pinterest · Pixabay · Wikimedia · NASA · Archive · Map";
 else if(ST.deep.done)s.textContent="✅ Khoj poori – har line pe naye visuals";else s.textContent="⏳ Khoj chal rahi hai (GitHub pe, 3-5 min)... page khula rakho ya baad me kholo"}
function renderPlan(){if(!ST.scripts.length){renderInput();return}renderTabs();var s=cur();var a=document.getElementById("app");
 a.className="wrap "+(s.fmt==="long"?"long":"");a.innerHTML="";
 document.getElementById("hdr").textContent="Script "+(ST.cur+1)+"/"+ST.scripts.length+" • "+(s.fmt==="long"?"Long 16:9":"Short 9:16")+" • "+s.lines.length+" lines"+(s.title?" • "+s.title.slice(0,40):"");
 s.lines.forEach(function(l,i){a.appendChild(lineCard(s,l,i))});a.appendChild(thumbPanel(s));
 var q=s.lines.map(function(l,i){return i}).filter(function(i){return !CAND[ST.cur+":"+i]});var run=0;
 (function pump(){while(run<2&&q.length){var i=q.shift();run++;loadCands(i,s.lines[i].beats[0]||s.lines[i].text,1,function(){run--;pump()})}})();
 if(ST.deep&&ST.batch_id)pollDeep(true)}
function slotsHtml(l){var h="";for(var k=0;k<3;k++){var p=l.picks[k];
  if(!p){h+='<div class="slot">+ Shot '+(k+1)+'<br>neeche se tap</div>';continue}
  h+='<div class="slot f" data-k="'+k+'">'+miniThumb(p)+'<span class="n">'+(k+1)+'</span><span class="ctl">'+(k>0?'<b data-a="l">◀</b>':'')+(k<l.picks.length-1?'<b data-a="r">▶</b>':'')+'<b data-a="x">✖</b></span><span class="sl">'+esc(label(p))+'</span></div>'}
 return h}
function label(p){var k=kind(p);if(k==="map")return"🗺 "+p.place+(p.style==="route"&&p.to?" → "+p.to:"");if(p.type==="explainer")return"✨ Explainer";if(p.type==="ai"||p.type==="ai_prompt")return"✨ AI";
 return (k==="youtube"?"YouTube":k==="x"?"X":k==="pinterest"?"Pinterest":(p.src||p.type))+(p.ss?" @"+p.ss+"s":"")}
function miniThumb(p){if(p.type==="map")return'<div class="mapt"><i>🗺</i>'+esc(p.place)+'</div>';if(p.type==="explainer")return tileHtml(p);if(p.type==="ai_prompt")return'<div class="aip">✨ AI</div>';return p.thumb?'<img src="'+esc(p.thumb)+'">':'<div class="aip">'+esc(p.src||"")+'</div>'}
function lineCard(s,l,i){var c=el('<div class="lc" id="lc'+i+'"></div>');
 c.innerHTML='<div class="ln">Line '+(i+1)+'</div><div class="lt">'+esc(l.text)+'</div>'+
 '<div class="small">🎬 Shots – isi kram me lagenge (line ka samay inme barabar batega):</div><div class="shots" id="sh'+i+'"></div>'+
 '<div class="hint">Beat badlo / khoj karo / 🗺 Map – jo chun liya wo yahin bana rahega. ◀ ▶ se kram badlo.</div>'+
 '<div class="row moods">'+MOODS.map(function(m){return '<button class="'+m[0]+(l.mood===m[0]?" on":"")+'" data-m="'+m[0]+'">'+m[1]+'</button>'}).join("")+'</div>'+
 '<div class="beats">'+l.beats.map(function(b,k){return '<button data-b="'+k+'">'+(k+1)+') '+esc(b)+'</button>'}).join("")+'<button data-map="1">🗺 Map</button></div>'+
 '<div class="filt" id="f'+i+'"></div><div class="grid" id="g'+i+'"><div class="small">⏳ visuals aa rahe hain...</div></div>'+
 '<div class="tools"><button data-t="more">🔄 More</button><button data-t="ai">✨ AI FLUX</button><button data-t="exp">✨ AI Explainer</button><button data-t="clr">✖ Clear</button></div>'+
 '<div class="qrow"><input id="q'+i+'" placeholder="apna search (English) – optional"><button data-t="q">🔎</button></div>';
 c.querySelectorAll(".moods button").forEach(function(b){b.onclick=function(){l.mood=b.getAttribute("data-m");c.querySelectorAll(".moods button").forEach(function(x){x.classList.toggle("on",x===b)});persist()}});
 c.querySelectorAll(".beats button[data-b]").forEach(function(b){b.onclick=function(){var k=+b.getAttribute("data-b");loadCands(i,l.beats[k],1)}});
 c.querySelector(".beats button[data-map]").onclick=function(){var guess=(l.beats.join(" ").match(/\\b[A-Za-z][a-z]{3,}\\b/g)||[]).filter(function(w){return !/^(airport|construction|building|india|view|aerial|outline|site|map|landscape|stack|currency|machine|passenger|terminal)$/i.test(w)})[0]||"";
  var place=prompt("Kis jagah ka cinematic map? (English, jaise: Assam, India)",guess?guess.charAt(0).toUpperCase()+guess.slice(1)+", India":"");if(!place)return;
  var to=prompt("Route chahiye to kahan tak? (khaali chhodo = sirf zoom)","")||"";addCand(i,{type:"map",place:place.trim(),style:to.trim()?"route":"zoom",to:to.trim(),src:"map"},true)};
 c.querySelectorAll(".tools button,.qrow button").forEach(function(b){b.onclick=function(){var t=b.getAttribute("data-t");
  var key=ST.cur+":"+i;var st=CAND[key]||{q:l.beats[0],page:1,items:[]};
  if(t==="more")loadCands(i,st.q,(st.page||1)+1,null,true);
  if(t==="q"){var v=document.getElementById("q"+i).value.trim();if(v)loadCands(i,v,1)}
  if(t==="clr"){l.picks=[];drawGrid(i);persist()}
  if(t==="ai"){b.disabled=true;b.textContent="⏳ AI...";var pr=(st.q||l.beats[0]||l.text);
   api("ai",{prompt:pr,fmt:s.fmt}).then(function(r){b.disabled=false;b.textContent="✨ AI FLUX";
    if(r.ok&&r.deferred){addCand(i,{type:"ai_prompt",prompt:r.prompt,src:"AI"},true);toast("AI photo video bante waqt GitHub pe isi prompt se banegi ✓")}
    else if(r.ok){addCand(i,{type:"ai",tg_file_id:r.tg_file_id,thumb:r.img,prompt:r.prompt,src:"AI"},true)}else toast("AI: "+r.error)})}
  if(t==="exp"){b.disabled=true;b.textContent="⏳ Explainer...";
   api("explainer",{line:l.text,beat:l.beats[0]||""}).then(function(r){b.disabled=false;b.textContent="✨ AI Explainer";
    if(r.ok){var bg=l.picks.filter(function(p){return(p.type==="image"||p.type==="ai")&&p.thumb})[0]||allItems(i).filter(function(x){return x.type==="image"&&x.thumb})[0]||null;
     addCand(i,{type:"explainer",headline:r.headline,steps:r.steps,subject:r.subject,bg:bg?JSON.parse(JSON.stringify(bg)):null,src:"Explainer"},true);toast("Explainer preview bana aur shot me jud gaya")}else toast("Explainer fail")})}}});
 setTimeout(function(){drawGrid(i)},0);return c}
function allItems(i){var key=ST.cur+":"+i;var st=CAND[key]||{items:[]};var d=DEEP[key]||[];var out=[];
 (st.extra||[]).concat(d,st.items).forEach(function(x){if(!out.some(function(y){return same(x,y)}))out.push(x)});return out}
function loadCands(i,q,page,cb,append){var s=cur();var key=ST.cur+":"+i;var g=document.getElementById("g"+i);
 if(g&&!append&&!(DEEP[key]||[]).length)g.innerHTML='<div class="small">⏳ "'+esc(q)+'" ...</div>';
 api("search",{q:q,fmt:s.fmt,page:page}).then(function(r){var prev=CAND[key]||{items:[],extra:[]};
  CAND[key]={q:q,page:page,extra:prev.extra||[],items:(append?prev.items:[]).concat((r&&r.items)||[])};drawGrid(i);if(cb)cb()})}
function addCand(i,it,sel){var key=ST.cur+":"+i;CAND[key]=CAND[key]||{q:"",page:1,items:[],extra:[]};CAND[key].extra=[it].concat(CAND[key].extra||[]);
 if(sel){var l=cur().lines[i];if(l.picks.length<3)l.picks.push(it);else toast("3 shot bhar gaye – pehle ek ✖ karo");persist()}drawGrid(i)}
function tileHtml(it){if(it.type==="explainer"){var bg=it.bg&&it.bg.thumb?'background-image:url('+esc(it.bg.thumb)+')':"";
  return '<div class="exp" style="'+bg+'"><div class="h">'+esc(it.headline)+'</div><div class="st">'+(it.steps||[]).map(function(s,k){return "<div>"+(k+1)+". "+esc(s)+"</div>"}).join("")+'</div></div>'}
 if(it.type==="map")return'<div class="mapt"><i>🗺</i>'+esc(it.place)+'<small>'+(it.style==="route"&&it.to?"route → "+esc(it.to):"cinematic satellite zoom")+'</small></div>';
 if(it.type==="ai_prompt")return'<div class="aip">✨ AI photo<br>(video bante waqt)<br><br>'+esc(String(it.prompt).slice(0,60))+'</div>';
 return '<img loading="lazy" src="'+esc(it.thumb)+'">'}
function drawFilters(i){var f=document.getElementById("f"+i);if(!f)return;var items=allItems(i);var cur_=FILT[ST.cur+":"+i]||"all";f.innerHTML="";
 FILTERS.forEach(function(x){var n=x[0]==="all"?items.length:items.filter(function(it){var k=kind(it);return x[0]==="video"?(it.type==="video"):x[0]==="image"?(it.type==="image"||it.type==="ai"):k===x[0]}).length;
  if(x[0]!=="all"&&!n)return;var b=el('<button class="'+(cur_===x[0]?"on":"")+'">'+x[1]+' '+n+'</button>');b.onclick=function(){FILT[ST.cur+":"+i]=x[0];drawGrid(i)};f.appendChild(b)})}
function drawShots(i){var l=cur().lines[i];var sh=document.getElementById("sh"+i);if(!sh)return;sh.innerHTML=slotsHtml(l);
 sh.querySelectorAll(".slot.f").forEach(function(sl){var k=+sl.getAttribute("data-k");sl.querySelectorAll("b").forEach(function(b){b.onclick=function(ev){ev.stopPropagation();var a=b.getAttribute("data-a");
  if(a==="x")l.picks.splice(k,1);if(a==="l"){var t=l.picks[k-1];l.picks[k-1]=l.picks[k];l.picks[k]=t}if(a==="r"){var t2=l.picks[k+1];l.picks[k+1]=l.picks[k];l.picks[k]=t2}persist();drawGrid(i)}});
  sl.onclick=function(){openPreview(i,l.picks[k],true)}})}
function drawGrid(i){var g=document.getElementById("g"+i);if(!g)return;var l=cur().lines[i];var fl=FILT[ST.cur+":"+i]||"all";
 var items=allItems(i).filter(function(it){var k=kind(it);return fl==="all"||(fl==="video"?it.type==="video":fl==="image"?(it.type==="image"||it.type==="ai"):k===fl)});g.innerHTML="";
 if(!items.length)g.innerHTML='<div class="small">Yahan kuch nahi – 🔎 Tool ki poori khoj, doosra beat, apna search ya ✨ AI</div>';
 items.forEach(function(it){var idx=-1;l.picks.forEach(function(p,k){if(same(p,it))idx=k});var k=kind(it);
  var t=el('<div class="tile'+(idx>=0?" sel":"")+'">'+tileHtml(it)+(it.type==="video"||it.yt?'<span class="eye">▶ dekho</span>':'<span class="eye">👁</span>')+
   '<span class="tag '+k+'">'+esc(k==="youtube"?(it.type==="image"?"YouTube 📸":"YouTube"):k==="x"?"X":k==="pinterest"?"Pinterest":(it.src||it.type))+'</span>'+(it.dur?'<span class="dur">'+Math.round(it.dur)+'s</span>':'')+'<span class="ord">'+(idx+1)+'</span></div>');
  t.querySelector(".eye").onclick=function(ev){ev.stopPropagation();openPreview(i,it,false)};
  t.onclick=function(){togglePick(i,it)};g.appendChild(t)});
 drawFilters(i);drawShots(i);if(window.TH_REFRESH)window.TH_REFRESH()}
function togglePick(i,it){var l=cur().lines[i];var k=-1;l.picks.forEach(function(p,j){if(same(p,it))k=j});
 if(k>=0)l.picks.splice(k,1);else if(l.picks.length<3)l.picks.push(JSON.parse(JSON.stringify(it)));else{toast("Max 3 shot ek line pe – pehle ek ✖ karo");return}persist();drawGrid(i)}
function openPreview(i,it,isPick){var m=document.getElementById("modal"),b=document.getElementById("mbox");var k=kind(it);var media="";
 if(k==="youtube")media='<iframe allow="autoplay; encrypted-media" allowfullscreen src="https://www.youtube.com/embed/'+esc(it.yt)+'?start='+Math.floor(it.ss||0)+'&autoplay=1&mute=1&playsinline=1"></iframe>';
 else if(it.type==="video"&&k!=="x"&&k!=="pinterest")media='<video src="'+esc(it.url)+'" controls autoplay muted playsinline loop></video>';
 else if(it.type==="map")media=tileHtml(it).replace('class="mapt"','class="mapt" style="height:220px;border-radius:10px"');
 else if(it.type==="explainer"||it.type==="ai_prompt")media='<div style="height:300px">'+tileHtml(it)+'</div>';
 else media='<img src="'+esc(it.thumb)+'">';
 var canSec=(it.type==="video"||!!it.yt);
 b.innerHTML=media+'<div class="small" style="margin-top:8px">'+esc(it.title||it.credit||it.beat||"")+'</div>'+
  ((k==="x"||k==="pinterest")?'<div class="row"><a href="'+esc(it.url)+'" target="_blank" style="color:#38bdf8">↗ '+(k==="x"?"X":"Pinterest")+' pe poori video dekho</a></div>':'')+
  (canSec?'<div class="row"><span class="small">Kis second se shuru:</span><input id="mss" type="number" min="0" step="0.5" style="width:110px" value="'+(it.ss||0)+'"></div>':'')+
  (it.type==="map"?'<div class="row"><input id="mpl" value="'+esc(it.place)+'" placeholder="jagah"><input id="mto" value="'+esc(it.to||"")+'" placeholder="route kahan tak (optional)"></div>':'')+
  '<div class="row"><button class="pri" id="mok" style="flex:1">'+(isPick?"✓ Theek hai":"✓ Shot me jodo")+'</button><button id="mx">Band</button></div>';
 m.style.display="flex";
 function close(){m.style.display="none";b.innerHTML=""}
 document.getElementById("mx").onclick=close;m.onclick=function(ev){if(ev.target===m)close()};
 document.getElementById("mok").onclick=function(){var l=cur().lines[i];var target=it;
  if(!isPick){var k2=-1;l.picks.forEach(function(p,j){if(same(p,it))k2=j});if(k2<0){if(l.picks.length>=3){toast("3 shot bhar gaye");return}l.picks.push(JSON.parse(JSON.stringify(it)));k2=l.picks.length-1}target=l.picks[k2]}
  var ss=document.getElementById("mss");if(ss)target.ss=Math.max(0,Number(ss.value)||0);
  var pl=document.getElementById("mpl");if(pl){target.place=pl.value.trim()||target.place;var to=document.getElementById("mto").value.trim();target.to=to;target.style=to?"route":"zoom"}
  persist();close();drawGrid(i)}}
function thumbPanel(s){var th=s.thumb=s.thumb||{bg:null,text:"",subject:"",arrow:true};
 var c=el('<div class="thumb"><b>🖼 Thumbnail Check</b><div class="small">BG chuno (chune shots me se) ya ✨ AI Thumb</div><div class="grid" id="tbg" style="margin-top:6px"></div>'+
 '<div class="tools"><button id="tai">✨ AI Thumb</button></div><div style="margin-top:8px"><input id="ttx" placeholder="Hook text (2-4 Hindi shabd)"></div>'+
 '<div style="margin-top:6px"><input id="tsb" placeholder="Subject focus (jaise: airport terminal)"></div><label class="sw" style="margin-top:8px"><input type="checkbox" id="tar" style="width:auto"> Red arrow / tracker sirf is subject pe</label>'+
 '<div class="tp" id="tpv"><div class="tt" id="tpt"></div><div class="ar" id="tpa">➜ arrow</div></div></div>');
 var ttx=c.querySelector("#ttx"),tsb=c.querySelector("#tsb"),tar=c.querySelector("#tar");ttx.value=th.text||"";tsb.value=th.subject||"";tar.checked=th.arrow!==false;
 function pv(){c.querySelector("#tpv").style.backgroundImage=th.bg&&th.bg.thumb?"url("+th.bg.thumb+")":"none";c.querySelector("#tpt").textContent=th.text||"HOOK TEXT";
  var a=c.querySelector("#tpa");a.style.display=th.arrow!==false&&th.subject?"block":"none";a.textContent="➜ arrow: "+(th.subject||"")}
 function grid(){var g=c.querySelector("#tbg");g.innerHTML="";var opts=[];s.lines.forEach(function(l){l.picks.forEach(function(p){if(p.thumb&&(p.type==="image"||p.type==="video"||p.type==="ai"))opts.push(p)})});if(th.bg&&!opts.some(function(o){return same(o,th.bg)}))opts.unshift(th.bg);
  if(!opts.length)g.innerHTML='<div class="small">Pehle lines ke shots chuno</div>';
  opts.slice(0,12).forEach(function(o){var t=el('<div class="tile'+(same(o,th.bg)?" sel":"")+'"><img src="'+esc(o.thumb)+'"><span class="ord">✓</span></div>');t.onclick=function(){th.bg=same(o,th.bg)?null:JSON.parse(JSON.stringify(o));persist();grid();pv()};g.appendChild(t)})}
 ttx.oninput=function(){th.text=ttx.value;pv();persist()};tsb.oninput=function(){th.subject=tsb.value;pv();persist()};tar.onchange=function(){th.arrow=tar.checked;pv();persist()};
 c.querySelector("#tai").onclick=function(){var b=this;b.disabled=true;b.textContent="⏳...";
  var pr=(th.subject||"")+" "+((s.lines[0]||{}).beats||[""])[0]+", dramatic thumbnail background, high contrast, one big clear subject";
  api("ai",{prompt:pr,fmt:s.fmt}).then(function(r){b.disabled=false;b.textContent="✨ AI Thumb";
   if(r.ok&&!r.deferred){th.bg={type:"ai",tg_file_id:r.tg_file_id,thumb:r.img,prompt:r.prompt,src:"AI"};persist();grid();pv()}else if(r.ok)toast("AI thumb abhi nahi bani – koi chuna shot BG bana do");else toast("AI: "+r.error)})};
 window.TH_REFRESH=function(){grid();pv()};setTimeout(function(){grid();pv()},0);return c}
function payload(){return{batch_id:ST.batch_id,scripts:ST.scripts.map(function(s){return{title:s.title,mode:s.mode,fmt:s.fmt,thumb:s.thumb,lines:s.lines.map(function(l){return{text:l.text,mood:l.mood,beats:l.beats,picks:l.picks}})}})}}
function pollDeep(once){if(!ST.batch_id)return;clearTimeout(POLL);
 api("cands",{batch_id:ST.batch_id,k:ST.cur}).then(function(r){if(r&&r.ok){
  if(r.lines){r.lines.forEach(function(L,i){DEEP[ST.cur+":"+i]=(L&&L.cands)||[];drawGrid(i)})}
  if(r.done){var wasDone=ST.deep&&ST.deep.done;ST.deep={done:true};persist();deepStatus();
   if(!wasDone){var s=r.stats||{};toast("✅ Khoj poori: "+(s.video||0)+" video (YouTube "+(s.youtube||0)+", X "+(s.x||0)+", Pinterest "+(s.pinterest||0)+"), "+(s.image||0)+" photo, "+(s.map||0)+" map",6000)}
   if(!r.lines)POLL=setTimeout(function(){pollDeep(true)},8000);return}}
  deepStatus();POLL=setTimeout(function(){pollDeep(false)},20000)})}
document.getElementById("bDeep").onclick=function(){if(!ST.scripts.length){toast("Pehle Breakdown karo");return}
 if(!confirm("Aapka VideoTool GitHub pe har line ke visual dhoondhega (YouTube, X, Pinterest, Pixabay, Wikimedia, NASA, Archive, Map).\\n3-5 min lagenge (zyada scripts = zyada). Koi video chal rahi ho to uske baad shuru hoga.\\nShuru karun?"))return;
 var b=this;b.disabled=true;b.textContent="⏳...";api("deepsearch",payload()).then(function(r){b.disabled=false;b.textContent="🔎 Tool ki poori khoj";
  if(r.ok){ST.batch_id=r.batch_id;ST.deep={done:false,t:Date.now()};persist();deepStatus(r.queued?"🕒 Abhi ek video ban rahi hai – uske baad khoj shuru hogi":null);toast("🔎 Khoj shuru – Telegram pe bhi batayega",4000);POLL=setTimeout(function(){pollDeep(false)},30000)}
  else toast("Khoj shuru nahi hui: "+(r.error||""),5000)})};
document.getElementById("bSave").onclick=function(){if(!ST.scripts.length){toast("Pehle Breakdown karo");return}var b=this;b.disabled=true;
 api("save",payload()).then(function(r){b.disabled=false;if(r.ok){ST.batch_id=r.batch_id;cur().done=true;persist();toast("💾 Save ✓ ("+r.batch_id+")");if(ST.cur<ST.scripts.length-1){ST.cur++}renderPlan();window.scrollTo(0,0)}else toast("Save fail: "+r.error,4000)})};
document.getElementById("bRender").onclick=function(){if(!ST.scripts.length){toast("Pehle Breakdown karo");return}
 var none=ST.scripts.reduce(function(n,s){return n+s.lines.filter(function(l){return !l.picks.length}).length},0);
 if(!confirm(ST.scripts.length+" video render karun?"+(none?"\\n("+none+" lines pe aapne shot nahi chuna – unpe auto visual lagega)":"")))return;
 var b=this;b.disabled=true;b.textContent="⏳...";api("render",payload()).then(function(r){b.disabled=false;b.textContent="🚀 Render All";
  if(r.ok){ST.batch_id=r.batch_id;ST.scripts.forEach(function(s){s.done=true});persist();toast("🚀 "+r.started+" shuru + "+r.queued+" queue me. Telegram dekho!",5000);renderTabs()}else toast("Render fail: "+(r.error||""),5000)})};
if(ST.scripts.length)renderPlan();else renderInput();
</script></body></html>
`;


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
const SPRINT_TARGET = 20;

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
    const cat = String(payload.category || data.active_cat || "science").toLowerCase();
    const isViralCat = Boolean(VIRAL_CLIP_CATEGORIES && VIRAL_CLIP_CATEGORIES[cat]) && String(payload.mode || "SHORT").toUpperCase() !== "LONG";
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
    `📚 Fact Sprint (2 Long + 4 Short/day): ${act.toUpperCase()} (${actVids.length}/${data.target || SPRINT_TARGET}) | Avg Views: ${avg}\n` +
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
      data.history.push({ cat: act, count: updatedAct.length, avg_views: avgViews, sub_delta: subDelta, decision: win ? "continue" : "switch", day: istDay });
      if (win) {
        data.target = targetN + SPRINT_TARGET;
        msg += `\n\n✅ Fact Decision: ${act.toUpperCase()} achha chal rahi hai — BAND NAHI hogi, agle ${SPRINT_TARGET} videos bhi ${act.toUpperCase()} continue!`;
      } else {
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
    if (quotaDead) {                       // Gemini + judge/AI photo sab khatam -> 85 aa hi nahi sakta: Gemini reset tak ruko
      const until = apxNextIstMs(13, 35);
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
    await tgReply(env.TG_TOKEN, chatId, `⏸ Auto-Pilot ruk gaya: ${parts} ki aaj ki limit khatam. Is haal me 85+ video ban hi nahi sakti, isliye bekaar me ghanton render nahi karunga.\n⏰ Dopahar 1:35 baje (Gemini reset) apne aap phir shuru.\nJaldi chahiye to nayi keys daalo aur /autopilot on bhejo.`, false);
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
    if (!ap.v711_legends) { ap.v711_legends = true; legends = true; dirty = true; }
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
      if (data && data.active_cat !== "legends") {
        const prev = data.active_cat || "-";
        data.active_cat = "legends"; data.active_idx = SPRINT_ORDER.indexOf("legends"); data.target = SPRINT_TARGET;
        await writeGhJson(env, SPRINT_PATH, data, sha, "v7.11 sprint -> legends");
        await tgReply(env.TG_TOKEN, chatId, `👑 Fact category ab LEGENDS (bade logon ke bade faisle) — pehle ${String(prev).toUpperCase()} thi. ${SPRINT_TARGET} video ke baad views dekh kar faisla hoga.`, false);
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
    if (env.ALLOWED_CHAT_ID && chatId !== String(env.ALLOWED_CHAT_ID).trim()) return;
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
