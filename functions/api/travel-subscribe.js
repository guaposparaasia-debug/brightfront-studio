// Brightfront Studio — travel printables email capture (Cloudflare Pages Function)
//
// POST /api/travel-subscribe
//   { email, product, page, hp, source? }
//     -> stores sub:travel:<ISO>-<rand> in KV, Telegram alert + Resend notification
//        to the owner, and a Resend email to the subscriber with the download link.
//        The /travel/ pages then send the visitor to /travel/thanks/?p=<product>,
//        which reveals the same download link.
//
// Env (secrets only from env): TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, RESEND_API_KEY, LEAD_NOTIFY_EMAIL (optional). KV binding: LEADS.
// Same env and KV binding as functions/api/builder-lead.js — no new secrets needed.

const MAX_BODY = 64 * 1024;
const RATE_LIMIT = 5;            // submits per IP per window
const RATE_WINDOW_S = 3600;
const SUB_TTL_S = 365 * 24 * 3600;
const DEFAULT_NOTIFY = "guaposparaasia@gmail.com";
const SITE = "https://brightfrontdesign.com";

// product slug -> download file + display name (keep in sync with /travel/thanks/)
const PRODUCTS = {
  "free-sample-travel-pack":     { name: "Japan + Korea Sample Travel Pack",        file: "free-sample-travel-pack.pdf" },
  "japan-travel-planner":        { name: "Japan Travel Planner",                    file: "japan-travel-planner.pdf" },
  "korea-travel-planner":        { name: "Korea Travel Planner",                    file: "korea-travel-planner.pdf" },
  "japan-korea-combined-planner":{ name: "Japan + Korea in One Trip Planner",       file: "japan-korea-combined-planner.pdf" },
  "japanese-travel-phrases":     { name: "Japanese Travel Phrase Cheat Sheet",      file: "japanese-travel-phrases.pdf" },
  "korean-travel-phrases":       { name: "Korean Travel Phrase Cheat Sheet",        file: "korean-travel-phrases.pdf" },
  "france-travel-planner":       { name: "France Travel Planner",                   file: "france-travel-planner.pdf" },
  "french-travel-phrases":       { name: "French Travel Phrase Cheat Sheet",        file: "french-travel-phrases.pdf" },
  "italy-travel-planner":        { name: "Italy Travel Planner",                    file: "italy-travel-planner.pdf" },
  "italian-travel-phrases":      { name: "Italian Travel Phrase Cheat Sheet",       file: "italian-travel-phrases.pdf" },
  "spain-travel-planner":        { name: "Spain Travel Planner",                    file: "spain-travel-planner.pdf" },
  "spanish-travel-phrases":      { name: "Spanish Travel Phrase Cheat Sheet",       file: "spanish-travel-phrases.pdf" },
  "mexico-travel-planner":       { name: "Mexico Travel Planner",                    file: "mexico-travel-planner.pdf" },
  "mexican-travel-phrases":      { name: "Mexican Spanish Travel Phrase Cheat Sheet", file: "mexican-travel-phrases.pdf" },
  "greece-travel-planner":       { name: "Greece Travel Planner",                    file: "greece-travel-planner.pdf" },
  "greek-travel-phrases":        { name: "Greek Travel Phrase Cheat Sheet",         file: "greek-travel-phrases.pdf" },
  "portugal-travel-planner":     { name: "Portugal Travel Planner",                 file: "portugal-travel-planner.pdf" },
  "portuguese-travel-phrases":   { name: "Portuguese Travel Phrase Cheat Sheet",    file: "portuguese-travel-phrases.pdf" },
  "germany-travel-planner":       { name: "Germany Travel Planner",                  file: "germany-travel-planner.pdf" },
  "german-travel-phrases":        { name: "German Travel Phrase Cheat Sheet",        file: "german-travel-phrases.pdf" },
  "thailand-travel-planner":      { name: "Thailand Travel Planner",                 file: "thailand-travel-planner.pdf" },
  "thai-travel-phrases":          { name: "Thai Travel Phrase Cheat Sheet",          file: "thai-travel-phrases.pdf" },
  "turkey-travel-planner":       { name: "Türkiye Travel Planner",                  file: "turkey-travel-planner.pdf" },
  "turkish-travel-phrases":       { name: "Turkish Travel Phrase Cheat Sheet",       file: "turkish-travel-phrases.pdf" },
  "united-kingdom-travel-planner": { name: "United Kingdom Travel Planner",            file: "united-kingdom-travel-planner.pdf" },
  "costa-rica-travel-planner":      { name: "Costa Rica Travel Planner",                file: "costa-rica-travel-planner.pdf" },
  "costa-rican-travel-phrases":     { name: "Costa Rican Spanish Travel Phrase Cheat Sheet", file: "costa-rican-travel-phrases.pdf" },
  "colombia-travel-planner":        { name: "Colombia Travel Planner",                  file: "colombia-travel-planner.pdf" },
  "colombian-travel-phrases":       { name: "Colombian Spanish Travel Phrase Cheat Sheet", file: "colombian-travel-phrases.pdf" },
  "netherlands-travel-planner":      { name: "Netherlands Travel Planner",               file: "netherlands-travel-planner.pdf" },
  "ireland-travel-planner":         { name: "Ireland Travel Planner",                  file: "ireland-travel-planner.pdf" },
  "switzerland-travel-planner":     { name: "Switzerland Travel Planner",              file: "switzerland-travel-planner.pdf" },
  "austria-travel-planner":         { name: "Austria Travel Planner",                  file: "austria-travel-planner.pdf" },
  "vietnam-travel-planner":         { name: "Vietnam Travel Planner",                  file: "vietnam-travel-planner.pdf" },
  "vietnamese-travel-phrases":      { name: "Vietnamese Travel Phrase Cheat Sheet",    file: "vietnamese-travel-phrases.pdf" },
  "iceland-travel-planner":         { name: "Iceland Travel Planner",                  file: "iceland-travel-planner.pdf" },
  "icelandic-travel-phrases":       { name: "Icelandic Travel Phrase Cheat Sheet",     file: "icelandic-travel-phrases.pdf" },
  "peru-travel-planner":            { name: "Peru Travel Planner",                     file: "peru-travel-planner.pdf" },
  "peruvian-travel-phrases":        { name: "Peruvian Spanish Travel Phrase Cheat Sheet", file: "peruvian-travel-phrases.pdf" },
  "new-zealand-travel-planner":     { name: "New Zealand Travel Planner",              file: "new-zealand-travel-planner.pdf" },
  "chile-travel-planner":           { name: "Chile Travel Planner",                    file: "chile-travel-planner.pdf" },
  "chilean-travel-phrases":         { name: "Chilean Spanish Travel Phrase Cheat Sheet", file: "chilean-travel-phrases.pdf" },
  "argentina-travel-planner":       { name: "Argentina Travel Planner",                file: "argentina-travel-planner.pdf" },
  "argentinian-travel-phrases":     { name: "Argentine Spanish Travel Phrase Cheat Sheet", file: "argentinian-travel-phrases.pdf" },
  "travel-phrase-duo":           { name: "Travel Phrase Duo (Japanese + Korean)",   file: "japanese-travel-phrases.pdf" },
};

function json(obj, status = 200) {
  return new Response(JSON.stringify(obj), { status, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });
}

function str(v, max) { return String(v == null ? "" : v).replace(/[\u0000-\u001f\u007f]/g, " ").trim().slice(0, max); }

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

async function sendTelegram(env, msg) {
  if (!env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_CHAT_ID) throw new Error("telegram env missing");
  const r = await fetch("https://api.telegram.org/bot" + env.TELEGRAM_BOT_TOKEN + "/sendMessage", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ chat_id: env.TELEGRAM_CHAT_ID, text: msg.slice(0, 4000), disable_web_page_preview: true }),
    signal: AbortSignal.timeout(8000),
  });
  if (!r.ok) throw new Error("telegram failed: " + r.status); // never include the URL (contains token)
}

async function sendResend(env, payload) {
  if (!env.RESEND_API_KEY) throw new Error("resend env missing");
  const r = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { "Authorization": "Bearer " + env.RESEND_API_KEY, "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal: AbortSignal.timeout(20000),
  });
  if (!r.ok) throw new Error("resend failed: " + r.status); // status only, never the key or response body
}

async function bumpStat(kv, field) {
  const day = new Date().toISOString().slice(0, 10);
  const key = "stat:travel:" + day;
  let rec = {};
  try { rec = (await kv.get(key, "json")) || {}; } catch (e) {}
  rec[field] = (rec[field] || 0) + 1;
  rec.updatedAt = new Date().toISOString();
  await kv.put(key, JSON.stringify(rec), { expirationTtl: 400 * 24 * 3600 });
  return rec;
}

export async function onRequestPost({ request, env }) {
  const kv = env.LEADS;
  if (!kv) return json({ ok: false, error: "not configured" }, 503);

  const len = Number(request.headers.get("content-length") || 0);
  if (len > MAX_BODY) return json({ ok: false, error: "too large" }, 413);
  const raw = await request.text();
  if (raw.length > MAX_BODY) return json({ ok: false, error: "too large" }, 413);

  let b;
  try { b = JSON.parse(raw); } catch (e) { return json({ ok: false, error: "bad json" }, 400); }
  if (!b || typeof b !== "object") return json({ ok: false, error: "bad body" }, 400);

  // Honeypot: bots fill hidden fields. Pretend success, store nothing.
  if (str(b.hp, 200)) return json({ ok: true });

  const email = str(b.email, 120);
  const slug = str(b.product, 60);
  const product = PRODUCTS[slug];
  if (!EMAIL_RE.test(email)) return json({ ok: false, error: "email" }, 400);
  if (!product) return json({ ok: false, error: "product" }, 400);

  // Per-IP rate limit (KV counter with TTL).
  const ip = request.headers.get("cf-connecting-ip") || "unknown";
  const rlKey = "rl:travel:" + ip;
  let count = 0;
  try { count = parseInt((await kv.get(rlKey)) || "0", 10) || 0; } catch (e) {}
  if (count >= RATE_LIMIT) return json({ ok: false, error: "rate limited" }, 429);
  try { await kv.put(rlKey, String(count + 1), { expirationTtl: RATE_WINDOW_S }); } catch (e) {}

  const createdAt = new Date().toISOString();
  const key = "sub:travel:" + createdAt + "-" + crypto.randomUUID().slice(0, 8);
  const downloadUrl = SITE + "/travel/downloads/" + product.file;
  const rec = {
    source: str(b.source, 40) || "travel", product: slug, productName: product.name,
    email, createdAt,
    page: str(b.page, 200), ua: str(request.headers.get("user-agent"), 200),
    country: (request.cf && request.cf.country) || "",
  };

  try { await kv.put(key, JSON.stringify(rec), { expirationTtl: SUB_TTL_S }); }
  catch (e) { console.error("kv put failed", e && e.message); return json({ ok: false, error: "store" }, 500); }
  try { await bumpStat(kv, "subscribe"); } catch (e) {}

  // Notifications run in parallel; none of them can break the response.
  const kst = new Date(Date.now() + 9 * 3600 * 1000).toISOString().replace("T", " ").slice(0, 16);
  const tgText = [
    "✈️ 새 여행 플래너 구독 (Brightfront Travel)",
    "이메일: " + email,
    "상품: " + product.name + " (" + slug + ")",
    "페이지: " + (rec.page || "-"),
    "시간: " + kst + " (UTC+9)",
    "KV: " + key,
  ].join("\n");

  const notifyTo = str(env.LEAD_NOTIFY_EMAIL, 200) || DEFAULT_NOTIFY;
  const jobs = [
    sendTelegram(env, tgText).then(() => "ok", (e) => { console.error("travel telegram", e && e.message); return "failed"; }),
    sendResend(env, {
      from: "Brightfront Studio <info@brightfrontdesign.com>",
      to: [notifyTo],
      reply_to: email,
      subject: "New travel subscriber: " + email + " (" + product.name + ")",
      text: ["New travel printables subscriber", "", "Email: " + email, "Product: " + product.name + " (" + slug + ")", "Page: " + (rec.page || "-"), "Time: " + createdAt + " (UTC)", "KV: " + key].join("\n"),
    }).then(() => "ok", (e) => { console.error("travel resend notify", e && e.message); return "failed"; }),
    sendResend(env, {
      from: "Brightfront Studio <info@brightfrontdesign.com>",
      to: [email],
      subject: "Your free " + product.name + " — download link",
      text: [
        "Thanks for signing up — here is your free download:",
        "",
        product.name,
        downloadUrl,
        "",
        slug === "travel-phrase-duo" ? "The Korean cheat sheet is here too: " + SITE + "/travel/downloads/korean-travel-phrases.pdf" + "\n" : "",
        "Print it at 100% on A4, or save it to a tablet — it works with no signal, which is rather the point.",
        "",
        "We will email you when new country planners land. No spam; unsubscribe any time by replying to this email.",
        "",
        "— Brightfront Studio",
      ].join("\n"),
    }).then(() => "ok", (e) => { console.error("travel resend subscriber", e && e.message); return "failed"; }),
  ];
  const [tg, mail, sub] = await Promise.all(jobs);

  return json({ ok: true, key, telegram: tg, email: mail, subscriberEmail: sub, download: "/travel/downloads/" + product.file });
}

export function onRequest() { return json({ ok: false, error: "method" }, 405); }
