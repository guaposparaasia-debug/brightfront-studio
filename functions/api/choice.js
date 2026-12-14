// Brightfront Studio — "오늘의 선택 / 今日の選択" daily A-vs-B tally (Cloudflare Pages Function)
//
// GET  /api/choice?q=<YYYY-MM-DD>            -> { ok, q, counts, you }
// POST /api/choice { q, pick: "a"|"b", vid } -> records one vote, returns the same shape
//
// counts = { kr: [a, b], jp: [a, b], xx: [a, b] }
//   kr / jp are decided by Cloudflare's request.cf.country (KR / JP); everyone else is "xx"
//   and is stored but not shown. The client never chooses its own country.
//
// Storage: the existing KV binding LEADS (same one builder-lead.js and travel-subscribe.js use),
// keys prefixed "choice:" — no new binding or secret needed.
//   choice:t:<qid>        tally JSON
//   choice:d:<sha256>     one-vote-per-browser marker (hash of qid + anonymous browser id), TTL 60 days
// No IP address or raw browser id is stored.
//
// Known limit: KV has no atomic increment, so two votes landing in the same instant can lose one.
// That is fine for a casual poll; move to a Durable Object if exact counts ever matter.

import QUESTIONS from "../../choice/questions.json";

const MAX_BODY = 1024;
const DUP_TTL_S = 60 * 24 * 3600;
const IDS = QUESTIONS.map((q) => q.id).sort();

function json(obj, status = 200) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
  });
}

// Questions change at midnight Korea/Japan time (both UTC+9).
function todayJST() {
  return new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 10);
}

// A question is open once its date has come. Before the first date, the first question is
// open as a pre-launch preview (matches the client).
function isOpen(qid) {
  if (!IDS.includes(qid)) return false;
  const limit = todayJST() < IDS[0] ? IDS[0] : todayJST();
  return qid <= limit;
}

function region(request) {
  const c = request.cf && request.cf.country;
  return c === "KR" ? "kr" : c === "JP" ? "jp" : "xx";
}

function emptyTally() {
  return { kr: [0, 0], jp: [0, 0], xx: [0, 0] };
}

async function readTally(kv, qid) {
  let t = null;
  try { t = await kv.get("choice:t:" + qid, "json"); } catch (e) {}
  const out = emptyTally();
  if (t && typeof t === "object") {
    for (const k of ["kr", "jp", "xx"]) {
      if (Array.isArray(t[k])) out[k] = [Number(t[k][0]) | 0, Number(t[k][1]) | 0];
    }
  }
  return out;
}

async function sha256Hex(s) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

// Only kr / jp are exposed; "xx" stays internal.
function publicCounts(t) {
  return { kr: t.kr, jp: t.jp };
}

export async function onRequestGet({ request, env }) {
  const kv = env.LEADS;
  if (!kv) return json({ ok: false, error: "not configured" }, 503);
  const qid = new URL(request.url).searchParams.get("q") || "";
  if (!isOpen(qid)) return json({ ok: false, error: "question" }, 404);
  return json({ ok: true, q: qid, counts: publicCounts(await readTally(kv, qid)), you: region(request) });
}

export async function onRequestPost({ request, env }) {
  const kv = env.LEADS;
  if (!kv) return json({ ok: false, error: "not configured" }, 503);

  // Same-origin only (browsers always send Origin on cross-site POSTs).
  const origin = request.headers.get("origin");
  if (origin && new URL(origin).host !== new URL(request.url).host) {
    return json({ ok: false, error: "origin" }, 403);
  }

  const raw = await request.text();
  if (raw.length > MAX_BODY) return json({ ok: false, error: "too large" }, 413);
  let b;
  try { b = JSON.parse(raw); } catch (e) { return json({ ok: false, error: "bad json" }, 400); }
  if (!b || typeof b !== "object") return json({ ok: false, error: "bad body" }, 400);

  const qid = String(b.q || "");
  const pick = b.pick === "a" ? 0 : b.pick === "b" ? 1 : -1;
  const vid = String(b.vid || "");
  if (!isOpen(qid)) return json({ ok: false, error: "question" }, 404);
  if (pick < 0) return json({ ok: false, error: "pick" }, 400);
  if (!/^[A-Za-z0-9-]{16,64}$/.test(vid)) return json({ ok: false, error: "vid" }, 400);

  const where = region(request);
  const dupKey = "choice:d:" + (await sha256Hex(qid + ":" + vid));
  const tally = await readTally(kv, qid);

  let already = false;
  try { already = (await kv.get(dupKey)) !== null; } catch (e) {}
  if (!already) {
    tally[where][pick] += 1;
    try {
      await kv.put(dupKey, "1", { expirationTtl: DUP_TTL_S });
      await kv.put("choice:t:" + qid, JSON.stringify(tally));
    } catch (e) {
      console.error("kv put failed", e && e.message);
      return json({ ok: false, error: "store" }, 500);
    }
  }
  return json({ ok: true, q: qid, counts: publicCounts(tally), you: where, already });
}
