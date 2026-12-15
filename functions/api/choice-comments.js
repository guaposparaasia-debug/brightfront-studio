// Brightfront Studio — comments for "오늘의 선택 / 今日の選択" (Cloudflare Pages Function)
//
// GET  /api/choice-comments?q=<YYYY-MM-DD>                 -> { ok, comments: [{ id, n, t, at, lang }] }
// POST /api/choice-comments { action: "add",       q, name, text, vid, hp }
//                           { action: "report",    q, id, vid }
//                           { action: "translate", q, id, to: "ko"|"ja" }
//
// Storage: KV binding LEADS (same as the poll), one key per question: choice:c:<qid> = JSON array
// (newest first, capped). No new KV binding. Known limit: no atomic append in KV, so two comments
// landing in the same instant can lose one; fine at this scale.
//
// Moderation: URL ban, small profanity list, 1 comment / minute / person, 3 distinct reports hide a
// comment (it stays in KV with hidden=true so the owner can review it in the dashboard).
// Anti-spam uses a SHA-256 of IP + salt kept for 60 seconds only (KV's minimum TTL); the IP itself is never stored.
//
// Translation: Cloudflare Workers AI. Needs a Workers AI binding named AI on the Pages project
// (Settings > Bindings > Workers AI). Without it the translate action answers 503 and the page says so politely.

import QUESTIONS from "../../choice/questions.json";

const IDS = new Set(QUESTIONS.map((q) => q.id));
const FIRST = QUESTIONS.map((q) => q.id).sort()[0];
const MAX_BODY = 4096;
const MAX_TEXT = 200;
const MAX_NAME = 16;
const MAX_STORED = 300;
const MAX_SHOWN = 100;
const HIDE_AT = 3;
const RL_TTL_S = 60;

function json(obj, status = 200) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
  });
}

function todayJST() { return new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 10); }
function isOpen(qid) { return IDS.has(qid) && qid <= (todayJST() < FIRST ? FIRST : todayJST()); }

function clean(v, max) {
  const s = String(v == null ? "" : v).normalize("NFC").replace(/[\u0000-\u001f\u007f​-‏‪-‮⁦-⁩﻿]/g, " ").replace(/\s+/g, " ").trim();
  return Array.from(s).slice(0, max).join("");
}

// ---- moderation ----
const URL_RE = /(https?:\/\/|www\.|[a-z0-9-]+\.(com|net|org|jp|kr|co|io|me|xyz|info|biz|ly|gl|link|site|top|shop)\b|\bt\.me\b|bit\.ly)/i;
const BAD = [
  // ko
  "씨발", "시발", "씨팔", "ㅅㅂ", "ㅆㅂ", "병신", "ㅂㅅ", "개새끼", "개세끼", "좆", "지랄", "닥쳐", "미친놈", "미친년", "썅", "느금마",
  // ja
  "死ね", "しね", "殺す", "ころす", "クソ野郎", "くそやろう", "ちんこ", "チンコ", "まんこ", "マンコ", "きちがい", "キチガイ", "ガイジ", "池沼",
  // en
  "fuck", "shit", "bitch", "nigger", "nigga", "cunt", "asshole",
];
function squash(s) { return s.normalize("NFKC").toLowerCase().replace(/[\s.\-_*~!?,'"`^|/\\·・。、]+/g, ""); }
function isBad(s) { const q = squash(s); return BAD.some((w) => q.includes(squash(w))); }
function hasLink(s) { return URL_RE.test(s.normalize("NFKC")); }

// ---- language guess (Japanese kana beats Hangul beats unknown) ----
function guessLang(s) {
  if (/[぀-ヿ]/.test(s)) return "ja";
  if (/[가-힣㄰-㆏]/.test(s)) return "ko";
  return "";
}

async function sha256Hex(s) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
function salt(env) { return env.CHOICE_SALT || "brightfront-choice-v1"; }

async function load(kv, qid) {
  let a = null;
  try { a = await kv.get("choice:c:" + qid, "json"); } catch (e) {}
  return Array.isArray(a) ? a : [];
}
const pub = (c) => ({ id: c.id, n: c.n, t: c.t, at: c.at, lang: c.lang || "" });

export async function onRequestGet({ request, env }) {
  const kv = env.LEADS;
  if (!kv) return json({ ok: false, error: "not configured" }, 503);
  const qid = new URL(request.url).searchParams.get("q") || "";
  if (!isOpen(qid)) return json({ ok: false, error: "question" }, 404);
  const list = (await load(kv, qid)).filter((c) => !c.hidden).slice(0, MAX_SHOWN).map(pub);
  return json({ ok: true, comments: list });
}

export async function onRequestPost({ request, env }) {
  const kv = env.LEADS;
  if (!kv) return json({ ok: false, error: "not configured" }, 503);

  const origin = request.headers.get("origin");
  if (origin && new URL(origin).host !== new URL(request.url).host) return json({ ok: false, error: "origin" }, 403);

  const raw = await request.text();
  if (raw.length > MAX_BODY) return json({ ok: false, error: "too large" }, 413);
  let b;
  try { b = JSON.parse(raw); } catch (e) { return json({ ok: false, error: "bad json" }, 400); }
  if (!b || typeof b !== "object") return json({ ok: false, error: "bad body" }, 400);

  const qid = String(b.q || "");
  if (!isOpen(qid)) return json({ ok: false, error: "question" }, 404);
  const action = b.action;

  if (action === "add") return add(b, qid, request, env, kv);
  if (action === "report") return report(b, qid, env, kv);
  if (action === "translate") return translate(b, qid, env, kv, request);
  return json({ ok: false, error: "action" }, 400);
}

async function add(b, qid, request, env, kv) {
  if (clean(b.hp, 50)) return json({ ok: true, comment: null }); // honeypot: pretend success
  const vid = String(b.vid || "");
  if (!/^[A-Za-z0-9-]{16,64}$/.test(vid)) return json({ ok: false, error: "vid" }, 400);

  const name = clean(b.name, MAX_NAME) || "";
  const text = clean(b.text, MAX_TEXT);
  if (!text) return json({ ok: false, error: "empty" }, 400);
  if (hasLink(text) || hasLink(name)) return json({ ok: false, error: "link" }, 400);
  if (isBad(text) || isBad(name)) return json({ ok: false, error: "profanity" }, 400);

  // 1 comment per minute per person: by browser id AND by (salted, hashed) IP.
  const ip = request.headers.get("cf-connecting-ip") || "unknown";
  const rlKeys = [
    "choice:rl:v:" + (await sha256Hex(salt(env) + ":v:" + vid)).slice(0, 32),
    "choice:rl:i:" + (await sha256Hex(salt(env) + ":i:" + ip)).slice(0, 32),
  ];
  for (const k of rlKeys) {
    let hit = null;
    try { hit = await kv.get(k); } catch (e) {}
    if (hit !== null) return json({ ok: false, error: "rate" }, 429);
  }

  const c = {
    id: crypto.randomUUID().replace(/-/g, "").slice(0, 10),
    n: name, t: text, at: new Date().toISOString(),
    lang: guessLang(text), r: [], hidden: false,
  };
  const list = await load(kv, qid);
  list.unshift(c);
  try {
    await kv.put("choice:c:" + qid, JSON.stringify(list.slice(0, MAX_STORED)));
    await Promise.all(rlKeys.map((k) => kv.put(k, "1", { expirationTtl: RL_TTL_S })));
  } catch (e) {
    console.error("kv put failed", e && e.message);
    return json({ ok: false, error: "store" }, 500);
  }
  return json({ ok: true, comment: pub(c) });
}

async function report(b, qid, env, kv) {
  const vid = String(b.vid || "");
  const id = String(b.id || "");
  if (!/^[A-Za-z0-9-]{16,64}$/.test(vid)) return json({ ok: false, error: "vid" }, 400);
  const list = await load(kv, qid);
  const c = list.find((x) => x.id === id);
  if (!c) return json({ ok: false, error: "not found" }, 404);
  const who = (await sha256Hex(salt(env) + ":r:" + vid)).slice(0, 16);
  if (!Array.isArray(c.r)) c.r = [];
  if (!c.r.includes(who)) {
    c.r.push(who);
    if (c.r.length >= HIDE_AT) c.hidden = true;
    try { await kv.put("choice:c:" + qid, JSON.stringify(list)); }
    catch (e) { return json({ ok: false, error: "store" }, 500); }
  }
  return json({ ok: true, hidden: !!c.hidden });
}

async function translate(b, qid, env, kv, request) {
  if (!env.AI) return json({ ok: false, error: "translate unavailable" }, 503);
  const to = b.to === "ja" ? "ja" : b.to === "ko" ? "ko" : "";
  if (!to) return json({ ok: false, error: "to" }, 400);
  const list = await load(kv, qid);
  const c = list.find((x) => x.id === String(b.id || ""));
  if (!c || c.hidden) return json({ ok: false, error: "not found" }, 404);
  const from = guessLang(c.t) || (to === "ko" ? "ja" : "ko");
  if (from === to) return json({ ok: true, text: c.t, same: true });

  // Cache API (best effort) so each comment is translated at most once per target language.
  const cache = typeof caches !== "undefined" ? caches.default : null;
  const ckey = new Request("https://choice-translate.invalid/" + qid + "/" + c.id + "/" + to);
  try {
    const hit = cache && (await cache.match(ckey));
    if (hit) return json({ ok: true, text: await hit.text() });
  } catch (e) {}

  let out = "";
  try {
    const r = await env.AI.run("@cf/meta/m2m100-1.2b", { text: c.t, source_lang: from, target_lang: to });
    out = clean(r && r.translated_text, 600);
  } catch (e) {
    console.error("ai failed", e && e.message);
    return json({ ok: false, error: "translate failed" }, 502);
  }
  if (!out) return json({ ok: false, error: "translate failed" }, 502);
  try { if (cache) await cache.put(ckey, new Response(out, { headers: { "Cache-Control": "public, max-age=86400" } })); } catch (e) {}
  return json({ ok: true, text: out });
}
