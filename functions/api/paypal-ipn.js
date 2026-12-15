// Brightfront Studio — PayPal IPN listener (Cloudflare Pages Function)
// ---------------------------------------------------------------------------
// Shared payment-notification core (kept inline in both paypal-webhook.js and
// paypal-ipn.js so each Pages Function is self-contained).
// Secrets come only from env: PAYPAL_CLIENT_ID, PAYPAL_SECRET, PAYPAL_WEBHOOK_ID,
// RESEND_API_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID. KV binding: LEADS.
// ---------------------------------------------------------------------------
const FROM = "Jackie from Brightfront Studio <info@brightfrontdesign.com>";
const REPLY_TO = "info@brightfrontdesign.com";
const RECEIVER_EMAIL = "chedamso@naver.com";
const PAYPAL_API = "https://api-m.paypal.com";

const PACKAGES = {
  starter: { name: "Starter website", price: 299, salePrice: 149.5 },
  business: { name: "Business website", price: 699, salePrice: 349.5 },
  premium: { name: "Premium website", price: 1299, salePrice: 649.5 },
};
// 50% launch sale: ends 2026-10-31 23:59 US Eastern. Sale amounts are accepted until
// SALE_END + SALE_GRACE_MS (covers late IPN/webhook delivery and retries).
const SALE_END = Date.parse("2026-11-01T03:59:00Z");
const SALE_GRACE_MS = 3 * 24 * 3600 * 1000;
function saleAccepted() { return Date.now() < SALE_END + SALE_GRACE_MS; }
function minPrice(pack) { const p = PACKAGES[pack]; return p ? (saleAccepted() && p.salePrice ? p.salePrice : p.price) : NaN; }
const TIERS = {
  basic: { name: "Basic", monthly: 19 },
  standard: { name: "Standard", monthly: 39 },
  pro: { name: "Pro", monthly: 69 },
};
// Current pricing: $250 upfront, $250 after approval, then the $49/month Care Plan (from 2026-11-27).
// Customers who subscribed or were quoted before that keep $39/month, so $39 is still a valid plan amount.
const SUB_MONTHLY = 49;
const SUB_MONTHLY_LEGACY = 39;
// Inbound Front Desk (/ja/front-desk/): ¥25,000/month in JPY via PayPal Standard _xclick-subscriptions
// (a3=25000, p3=1, t3=M, currency JPY, no trial, no setup fee). Item name must contain "Brightfront" and "Front Desk".
const FD_MONTHLY_JPY = 25000;
const FD_MANAGER_EMAIL = "info@brightfrontdesign.com"; // address customers invite as Google Business Profile manager
function isFrontDeskItem(name) { return /brightfront/i.test(name || "") && /front\s*desk/i.test(name || ""); }
function isPlanAmount(a) { return sameAmount(a, SUB_MONTHLY) || sameAmount(a, SUB_MONTHLY_LEGACY); }
function planLabelKo(a) { return sameAmount(a, SUB_MONTHLY_LEGACY) ? "$39/월 유지보수 (기존 요금)" : "$49/월 케어플랜"; }
function planLabelEn(a) { return sameAmount(a, SUB_MONTHLY_LEGACY) ? "$39/month maintenance for your website" : "$49/month Care Plan for your website"; }
const PLAN_MAP = {
  "P-37C72428AU1150909NLEHO6Y": ["starter", "basic"],
  "P-4PJ33085CC684101TNLEHO7A": ["starter", "standard"],
  "P-6YX189848F5148447NLEHO7A": ["starter", "pro"],
  "P-2JH365063T5835500NLEHO7I": ["business", "basic"],
  "P-41B15152K0381711XNLEHO7I": ["business", "standard"],
  "P-3WP32352G4740301WNLEHO7Q": ["business", "pro"],
  "P-83H864985W745880BNLEHO7Q": ["premium", "basic"],
  "P-6K19213792447484YNLEHO7Y": ["premium", "standard"],
  "P-2G234491388005507NLEHO7Y": ["premium", "pro"],
  "P-4RS85756FB082311UNLE4B5Y": ["starter", "basic"], // sale50
  "P-1CF2133630833574BNLE4B5Y": ["starter", "standard"], // sale50
  "P-43K10290WU734083JNLE4B6A": ["starter", "pro"], // sale50
  "P-6LE0506546269533FNLE4B6A": ["business", "basic"], // sale50
  "P-6MR23270EM335745GNLE4B6I": ["business", "standard"], // sale50
  "P-0CR88982JB235362BNLE4B6I": ["business", "pro"], // sale50
  "P-91F51348VA604234KNLE4B6Q": ["premium", "basic"], // sale50
  "P-87N37805SR510571XNLE4B6Q": ["premium", "standard"], // sale50
  "P-1XV43892V2389972YNLE4B6Y": ["premium", "pro"], // sale50
};

function jsonResponse(obj, status = 200) {
  return new Response(JSON.stringify(obj), { status, headers: { "Content-Type": "application/json" } });
}
function num(v) { const n = Number(v); return Number.isFinite(n) ? n : NaN; }
function usd(v) { const n = num(v); return Number.isFinite(n) ? "$" + n.toLocaleString("en-US", { minimumFractionDigits: 0, maximumFractionDigits: 2 }) : String(v || ""); }
function amountText(v, cur) { const n = num(v);
  if (cur === "JPY") return (Number.isFinite(n) ? "¥" + Math.round(n).toLocaleString("en-US") : String(v || "?")) + " JPY";
  const s = Number.isFinite(n) ? n.toFixed(2) : String(v || "?"); return (cur === "USD" || !cur ? "$" : "") + s + " " + (cur || "USD"); }
function sameAmount(a, b) { return Number.isFinite(num(a)) && Number.isFinite(num(b)) && Math.abs(num(a) - num(b)) < 0.005; }
function packFromText(s) { s = String(s || "").toLowerCase(); return Object.keys(PACKAGES).find((k) => s.includes(k)) || null; }
function packFromAmount(v) { return Object.keys(PACKAGES).find((k) => sameAmount(v, PACKAGES[k].price) || (saleAccepted() && sameAmount(v, PACKAGES[k].salePrice))) || null; }
function parseCustomId(cid) {
  const m = /^brightfront-(starter|business|premium)-(basic|standard|pro)$/i.exec(String(cid || "").trim());
  return m ? [m[1].toLowerCase(), m[2].toLowerCase()] : null;
}
function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function nowIso() { return new Date().toISOString(); }

// ---- PayPal REST --------------------------------------------------------
async function paypalToken(env) {
  const r = await fetch(PAYPAL_API + "/v1/oauth2/token", {
    method: "POST",
    headers: {
      Authorization: "Basic " + btoa(env.PAYPAL_CLIENT_ID + ":" + env.PAYPAL_SECRET),
      "Content-Type": "application/x-www-form-urlencoded",
    },
    body: "grant_type=client_credentials",
  });
  if (!r.ok) throw new Error("paypal oauth failed: " + r.status);
  const j = await r.json();
  if (!j.access_token) throw new Error("paypal oauth: no token");
  return j.access_token;
}
async function paypalGet(token, path) {
  const r = await fetch(PAYPAL_API + path, { headers: { Authorization: "Bearer " + token, "Content-Type": "application/json" } });
  if (!r.ok) throw new Error("paypal GET " + path + " -> " + r.status);
  return r.json();
}

// ---- Thank-you email (Resend) ----------------------------------------------
// p.emailItemHtml / p.emailItemText describe what was bought.
function buildFrontDeskEmail(p) {
  const first = (p.firstName || "").trim();
  const mgr = p.managerEmail || FD_MANAGER_EMAIL;
  const subject = "【BrightFront】お申し込みありがとうございます｜次のステップのご案内";
  const greet = (first ? first + " 様" : "お客様");
  const text = [
    greet,
    "",
    "インバウンド・フロントデスク（月額 ¥25,000・PayPal 毎月自動お支払い）にお申し込みいただき、ありがとうございます。",
    "お支払いを確認しました。PayPal からも領収のメールが届いています。",
    "",
    "■ このあとの流れ",
    "1. 無料チェック：お店の現在の Google 上の見え方を1枚にまとめ、3営業日を目安にこのメールへの返信でお送りします。",
    "2. 権限の共有（約10分）：Google ビジネスプロフィールの「管理者」として、下記のメールアドレスを追加してください。パスワードは不要です。",
    "   追加するメールアドレス： " + mgr,
    "   手順：Google マップまたは Google ビジネスプロフィールでお店を開く → プロフィールの設定 → ユーザーとアクセス権 → 追加 → 上記アドレスを「管理者」で招待",
    "   （画面の表記は変わることがあります。迷われたら、このメールに返信してください。画面を見ながらご案内します）",
    "3. 運用開始：権限の追加を確認でき次第、口コミ返信と週次投稿を始めます。",
    "4. 月次レポート：月に1回、対応した口コミ・投稿の件数と反応をメールでお送りします。",
    "",
    "■ 投稿用の素材",
    "週1回の投稿のために、新メニュー・季節の商品・お知らせなどの写真と一言メモを、このメールへの返信で送っていただければ十分です。",
    "",
    "■ 解約について",
    "いつでも解約できます。PayPal のアカウントの「自動支払い」の設定から解約すると、次回以降の自動お支払いは止まります。",
    "",
    "ご不明な点は、このメールにそのままご返信ください。",
    "",
    "BrightFront",
    "https://brightfrontdesign.com/ja/front-desk/",
    "",
    "PayPal 参照番号: " + p.refId,
  ].join("\n");
  const li = (s) => `<li style="margin:6px 0">${s}</li>`;
  const html = `<!doctype html><html lang="ja"><body style="margin:0;padding:0;background:#f6f3ec">
<div style="max-width:560px;margin:0 auto;padding:24px 16px;font-family:'Hiragino Sans','Yu Gothic',Meiryo,sans-serif;font-size:16px;line-height:1.75;color:#1a1714">
<div style="background:#fffdf8;border:1px solid rgba(26,23,20,.12);border-radius:14px;padding:26px 22px">
<p style="margin:0 0 12px">${esc(greet)}</p>
<p style="margin:0 0 12px">インバウンド・フロントデスク（月額 ¥25,000・PayPal 毎月自動お支払い）にお申し込みいただき、ありがとうございます。お支払いを確認しました。PayPal からも領収のメールが届いています。</p>
<p style="margin:0 0 4px"><strong>このあとの流れ</strong></p>
<ol style="margin:0 0 14px;padding-left:20px">
${li("<strong>無料チェック</strong>：お店の現在の Google 上の見え方を1枚にまとめ、3営業日を目安にこのメールへの返信でお送りします。")}
${li("<strong>権限の共有（約10分）</strong>：Google ビジネスプロフィールの「管理者」として、次のメールアドレスを追加してください。パスワードは不要です。<br><strong>" + esc(mgr) + "</strong><br><span style=\"color:#6d665c;font-size:14px\">手順：Google マップまたは Google ビジネスプロフィールでお店を開く → プロフィールの設定 → ユーザーとアクセス権 → 追加 → 上記アドレスを「管理者」で招待。画面の表記は変わることがあります。迷われたらこのメールに返信してください。画面を見ながらご案内します。</span>")}
${li("<strong>運用開始</strong>：権限の追加を確認でき次第、口コミ返信と週次投稿を始めます。")}
${li("<strong>月次レポート</strong>：月に1回、対応した口コミ・投稿の件数と反応をメールでお送りします。")}
</ol>
<p style="margin:0 0 12px"><strong>投稿用の素材</strong>：週1回の投稿のために、新メニュー・季節の商品・お知らせなどの写真と一言メモを、このメールへの返信で送っていただければ十分です。</p>
<p style="margin:0 0 12px"><strong>解約について</strong>：いつでも解約できます。PayPal のアカウントの「自動支払い」の設定から解約すると、次回以降の自動お支払いは止まります。</p>
<p style="margin:0 0 16px">ご不明な点は、このメールにそのままご返信ください。</p>
<p style="margin:0">BrightFront<br><a href="https://brightfrontdesign.com/ja/front-desk/" style="color:#1c3d34">brightfrontdesign.com/ja/front-desk/</a></p>
</div>
<p style="margin:12px 4px 0;font-size:12px;color:#6d665c">PayPal 参照番号: ${esc(p.refId)}</p>
</div></body></html>`;
  return { subject, text, html };
}
function buildThankYouEmail(p) {
  if (p.emailKind === "frontdesk") return buildFrontDeskEmail(p);
  const first = (p.firstName || "").trim() || "there";
  const subject = "Thank you for your order — let’s build your website!";
  const text = [
    `Hi ${first},`,
    "",
    `Thank you so much for choosing Brightfront Studio! Your payment went through for ${p.emailItemText}.`,
    "",
    "Next step: just reply to this email with:",
    "- Your business name",
    "- Your logo and a few photos",
    "- Your opening hours",
    "- Your menu or list of services",
    "",
    "We start right away and will send you the first version of your website within about 3 business days.",
    "",
    "Any questions at all? Just reply — I read every message.",
    "",
    "Warmly,",
    "Jackie",
    "Brightfront Studio · https://brightfrontdesign.com",
    "",
    `PayPal reference: ${p.refId}`,
  ].join("\n");
  const li = (s) => `<li style="margin:4px 0">${s}</li>`;
  const html = `<!doctype html><html><body style="margin:0;padding:0;background:#f3eee6">
<div style="max-width:560px;margin:0 auto;padding:28px 18px;font-family:'Segoe UI',Helvetica,Arial,sans-serif;font-size:16px;line-height:1.6;color:#1a1714">
<div style="background:#fffdf8;border:1px solid rgba(26,23,20,.12);border-radius:18px;padding:28px 24px">
<p style="margin:0 0 14px">Hi ${esc(first)},</p>
<p style="margin:0 0 14px">Thank you so much for choosing <strong>Brightfront Studio</strong>! Your payment went through for ${p.emailItemHtml}.</p>
<p style="margin:0 0 6px"><strong>Next step:</strong> just reply to this email with:</p>
<ul style="margin:0 0 14px;padding-left:20px;color:#3f3a34">${li("Your business name")}${li("Your logo and a few photos")}${li("Your opening hours")}${li("Your menu or list of services")}</ul>
<p style="margin:0 0 14px">We start right away and will send you the first version of your website within about <strong>3 business days</strong>.</p>
<p style="margin:0 0 18px">Any questions at all? Just reply — I read every message.</p>
<p style="margin:0">Warmly,<br>Jackie<br><span style="color:#6d665c">Brightfront Studio · <a href="https://brightfrontdesign.com" style="color:#b8431f">brightfrontdesign.com</a></span></p>
</div>
<p style="margin:14px 4px 0;font-size:12px;color:#6d665c">PayPal reference: ${esc(p.refId)}</p>
</div></body></html>`;
  return { subject, text, html };
}
async function sendThankYouEmail(env, p) {
  if (!env.RESEND_API_KEY) throw new Error("RESEND_API_KEY missing");
  const { subject, text, html } = buildThankYouEmail(p);
  const r = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: {
      Authorization: "Bearer " + env.RESEND_API_KEY,
      "Content-Type": "application/json",
      "Idempotency-Key": "bf-pay-" + p.id,
    },
    body: JSON.stringify({ from: FROM, to: [p.payerEmail], reply_to: REPLY_TO, subject, html, text }),
  });
  if (!r.ok) {
    let detail = "";
    try { detail = (await r.text()).slice(0, 200); } catch (_) {}
    throw new Error("resend failed: " + r.status + " " + detail);
  }
}

// ---- Telegram (Korean, plain text) ------------------------------------------
function buildTelegram(p, mode, emailStatus) {
  const L = [];
  L.push(p.titleKo || "💳 새 결제");
  if (mode === "supplement") L.push("ℹ️ 결제자 정보 보완 (같은 결제)");
  L.push("금액: " + (p.amountKo || "-"));
  L.push("결제자: " + (p.payerName || "-"));
  L.push("이메일: " + (p.payerEmail || "-"));
  L.push("상품: " + (p.itemKo || "-"));
  L.push((p.refLabel || "PayPal ID") + ": " + (p.refId || p.id));
  for (const [k, v] of p.extraKo || []) if (v) L.push(k + ": " + v);
  L.push("메모: " + (p.memo ? String(p.memo) : "없음"));
  if (emailStatus) L.push("감사 이메일: " + emailStatus);
  L.push("경로: " + (p.source || "-"));
  return L.join("\n");
}
async function sendTelegram(env, text) {
  if (!env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_CHAT_ID) throw new Error("telegram env missing");
  const r = await fetch("https://api.telegram.org/bot" + env.TELEGRAM_BOT_TOKEN + "/sendMessage", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ chat_id: env.TELEGRAM_CHAT_ID, text: text.slice(0, 4000), disable_web_page_preview: true }),
  });
  if (!r.ok) throw new Error("telegram failed: " + r.status); // never include the URL (contains token)
}

// ---- Dedupe + record in KV ('pay:<id>') + notify ------------------------------
// p: { id, kind, sendEmail, notify, payerName, payerEmail, firstName, emailItemHtml,
//      emailItemText, titleKo, amountKo, itemKo, refLabel, refId, extraKo, memo, source }
const REC_FIELDS = ["kind", "payerName", "payerEmail", "firstName", "itemKo", "amountKo", "refLabel", "refId", "memo", "amount", "currency"];
async function processPayment(env, p) {
  const kv = env.LEADS;
  const key = "pay:" + p.id;
  let rec = null;
  if (kv) { try { rec = await kv.get(key, "json"); } catch (e) { console.error("kv get failed", e && e.message); } }
  const isNew = !rec;
  rec = rec || { id: p.id, first_seen: nowIso() };
  const v = Object.assign({}, p);
  for (const f of REC_FIELDS) {
    if (!v[f] && rec[f]) v[f] = rec[f];
    if (v[f] && !rec[f]) rec[f] = v[f];
  }
  rec.sources = Array.from(new Set([...(rec.sources || []), p.source].filter(Boolean)));
  rec.updated = nowIso();
  const save = async () => { if (kv) { try { await kv.put(key, JSON.stringify(rec)); } catch (e) { console.error("kv put failed", e && e.message); } } };
  const errors = [];
  const actions = [];

  // 1) thank-you email (once per payment id)
  let emailStatus = null;
  let emailJustSent = false;
  if (p.sendEmail) {
    if (rec.email_sent) emailStatus = "이미 발송됨 (" + (rec.email_to || "") + ")";
    else if (!v.payerEmail) emailStatus = "결제자 이메일 없음 — 상세 정보 수신 대기";
    else {
      try {
        await sendThankYouEmail(env, v);
        rec.email_sent = nowIso();
        rec.email_to = v.payerEmail;
        delete rec.email_error;
        emailJustSent = true;
        emailStatus = "발송 완료 → " + v.payerEmail;
        actions.push("email");
        await save();
      } catch (e) {
        rec.email_error = String(e && e.message || e).slice(0, 200);
        emailStatus = "⚠️ 발송 실패 (자동 재시도 예정)";
        errors.push("email");
      }
    }
  } else if (p.kind === "onetime" || p.kind === "subscription") {
    emailStatus = "자동 발송 안 함 (확인 필요)";
  }

  // 2) Telegram to owner (once; plus one supplement if payer details arrive later)
  if (p.notify !== false) {
    let mode = null;
    if (!rec.tg_sent) mode = "first";
    else if (!rec.tg_has_payer && v.payerEmail) mode = "supplement";
    else if (emailJustSent && rec.tg_email_failed) mode = "email-retry";
    if (mode) {
      const text = mode === "email-retry"
        ? "✅ 감사 이메일 재시도 발송 완료 → " + v.payerEmail + "\n" + (v.refLabel || "PayPal ID") + ": " + (v.refId || v.id)
        : buildTelegram(v, mode, emailStatus);
      try {
        await sendTelegram(env, text);
        rec.tg_sent = rec.tg_sent || nowIso();
        if (v.payerEmail) rec.tg_has_payer = true;
        rec.tg_email_failed = errors.includes("email");
        actions.push("telegram:" + mode);
      } catch (e) {
        errors.push("telegram");
      }
    }
  }
  await save();
  return { id: p.id, isNew, duplicate: !isNew && actions.length === 0, actions, errors };
}
// ---------------------------------------------------------------------------

// ===========================================================================
// POST /api/paypal-ipn — PayPal IPN for the one-time _xclick links
// ===========================================================================
const IPN_VERIFY_URL = "https://ipnpb.paypal.com/cgi-bin/webscr";
const IGNORED_TXN_TYPES = new Set(["subscr_signup", "subscr_payment", "subscr_cancel", "subscr_eot", "subscr_failed", "subscr_modify",
  "recurring_payment", "recurring_payment_profile_created", "recurring_payment_profile_cancel", "recurring_payment_skipped",
  "recurring_payment_failed", "recurring_payment_suspended", "mp_signup", "mp_cancel", "new_case", "adjustment"]);

export async function onRequestPost({ request, env }) {
  const rawBytes = new Uint8Array(await request.arrayBuffer());
  const raw = new TextDecoder().decode(rawBytes);
  if (!raw) return new Response("empty", { status: 400 });

  // 1) Verify with PayPal: post back 'cmd=_notify-validate&' + the exact raw body.
  const prefix = new TextEncoder().encode("cmd=_notify-validate&");
  const postBack = new Uint8Array(prefix.length + rawBytes.length);
  postBack.set(prefix, 0);
  postBack.set(rawBytes, prefix.length);
  let verdict = "";
  try {
    const r = await fetch(IPN_VERIFY_URL, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded", "User-Agent": "Brightfront-IPN-Listener/1.0" },
      body: postBack,
    });
    if (!r.ok) { console.error("ipn verify http", r.status); return new Response("verify unavailable", { status: 503 }); }
    verdict = (await r.text()).trim();
  } catch (e) {
    console.error("ipn verify error", e && e.message);
    return new Response("verify error", { status: 503 });
  }
  if (verdict !== "VERIFIED") { console.warn("ipn: not VERIFIED:", verdict.slice(0, 40)); return new Response("invalid", { status: 400 }); }

  // 2) Business checks.
  const q = new URLSearchParams(raw);
  const g = (k) => (q.get(k) || "").trim();
  const txnId = g("txn_id");
  const txnType = g("txn_type");

  // Subscription cancelled / ended: alert the owner (Telegram, text only), then 200.
  if (txnType === "subscr_cancel" || txnType === "subscr_eot") {
    const recv = (g("receiver_email") || g("business")).toLowerCase();
    if (recv !== RECEIVER_EMAIL) { console.warn("ipn: wrong receiver (subscr end)", g("subscr_id")); return new Response("ignored", { status: 200 }); }
    const fdItem = isFrontDeskItem(g("item_name") || g("item_name1"));
    const label = (fdItem ? "[프론트데스크 ¥25,000/월] " : "") + (txnType === "subscr_cancel" ? "PayPal 구독 해지: " : "PayPal 구독 종료: ");
    try {
      await sendTelegram(env, label + (g("subscr_id") || "-") + " / " + (g("payer_email") || "-"));
      return new Response("", { status: 200 });
    } catch (e) { console.error("ipn " + txnType + " telegram error", e && e.message); return new Response("retry", { status: 500 }); }
  }

  // Brightfront subscription (PayPal Standard _xclick-subscriptions, no plan id):
  // $49/month Care Plan, or $39/month for existing customers (period3 "1 M"), no trial (amount1 absent or 0). The $250 + $250 build
  // payments are separate one-time _xclick payments handled below.
  if (txnType === "subscr_signup" || txnType === "subscr_payment") {
    const recv = (g("receiver_email") || g("business")).toLowerCase();
    if (recv !== RECEIVER_EMAIL) { console.warn("ipn: wrong receiver (subscr)", g("subscr_id")); return new Response("ignored", { status: 200 }); }
    const subId = g("subscr_id");
    const itemName = g("item_name") || g("item_name1");
    const isOurs = /brightfront/i.test(itemName);
    const cur = g("mc_currency") || "USD";
    const first = g("first_name"), last = g("last_name");
    const payer = { payerName: [first, last].filter(Boolean).join(" "), firstName: first, payerEmail: g("payer_email") };
    const amt1 = g("mc_amount1") || g("amount1");
    const noTrial = !amt1 || sameAmount(amt1, 0);
    const amt3 = g("mc_amount3") || g("amount3");
    const period3 = (g("period3") || "").trim();
    const isMonthly = isPlanAmount(amt3) && period3 === "1 M";
    const planOk = noTrial && isMonthly;
    const isFD = isFrontDeskItem(itemName);
    const fdPlanOk = isFD && cur === "JPY" && noTrial && period3 === "1 M" && sameAmount(amt3, FD_MONTHLY_JPY);
    if (txnType === "subscr_signup") {
      const termsOk = isOurs && cur === "USD" && planOk;
      if (!subId) return new Response("ignored", { status: 200 });
      try {
        const result = await processPayment(env, Object.assign({
          id: "subsignup:" + subId, kind: "subscription", sendEmail: false,
          amount: amt3, currency: cur,
          titleKo: isFD
            ? (fdPlanOk ? "🎉 새 구독 신청 — 인바운드 프론트데스크 ¥25,000/월 (Brightfront)" : "💳 PayPal 구독 신청 — 프론트데스크 (조건 다름 — 확인 필요)")
            : (termsOk ? ("🎉 새 구독 신청 — " + planLabelKo(amt3) + " (Brightfront)") : "💳 PayPal 구독 신청 (조건 다름 — 확인 필요)"),
          amountKo: amountText(amt3, cur) + (isFD ? "/월 프론트데스크" : "/월 유지보수"),
          itemKo: itemName || "-", refLabel: "PayPal 구독 ID", refId: subId, memo: [g("custom"), g("option_selection1")].filter(Boolean).join(" / "), source: "PayPal IPN subscr_signup",
        }, payer));
        if (result.errors.length) return new Response("retry", { status: 500 });
        return new Response("", { status: 200 });
      } catch (e) { console.error("ipn subscr_signup error", e && e.message); return new Response("error", { status: 500 }); }
    }
    // subscr_payment
    if (g("payment_status") !== "Completed" || !txnId) { console.log("ipn: subscr_payment status", g("payment_status"), txnId); return new Response("ignored", { status: 200 }); }
    const gross = g("mc_gross") || g("payment_gross");
    const isMonthlyPay = isPlanAmount(gross);
    const fdOk = isFD && cur === "JPY" && sameAmount(gross, FD_MONTHLY_JPY);
    const amountOk = fdOk || (!isFD && isOurs && cur === "USD" && isMonthlyPay);
    // First payment for this subscr_id: marker in KV (not inferred from the payment amount).
    let isFirst = false;
    if (amountOk && subId) {
      const markerKey = "subfirst:" + subId;
      try {
        if (env.LEADS) {
          const existing = await env.LEADS.get(markerKey);
          if (!existing) isFirst = true;
        } else {
          isFirst = true;
        }
      } catch (e) {
        isFirst = true;
      }
    }
    const planText = planLabelEn(gross) + ", after the $250 + $250 build payments";
    const planKo = isFD ? "프론트데스크 ¥25,000/월" : planLabelKo(gross);
    try {
      const result = await processPayment(env, Object.assign({
        id: txnId, kind: "subscription", sendEmail: amountOk && isFirst,
        amount: gross, currency: cur,
        emailKind: isFD ? "frontdesk" : undefined, managerEmail: env.FD_MANAGER_EMAIL || FD_MANAGER_EMAIL,
        emailItemHtml: isFD ? "Inbound Front Desk (¥25,000/month)" : "the <strong>Brightfront Studio website maintenance</strong> plan (" + planText + ")",
        emailItemText: isFD ? "Inbound Front Desk (¥25,000/month)" : "the Brightfront Studio website maintenance plan (" + planText + ")",
        titleKo: amountOk ? (isFirst ? ("🎉 새 결제 — 구독 첫 결제 " + planKo) : ("💳 구독 결제 " + planKo)) : "💳 PayPal 구독 결제 (금액/상품 확인 필요)",
        amountKo: amountText(gross, cur), itemKo: itemName || "-",
        refLabel: "PayPal 거래 ID", refId: txnId, extraKo: [["구독 ID", subId]], memo: [g("custom"), g("option_selection1")].filter(Boolean).join(" / "),
        source: "PayPal IPN subscr_payment",
      }, payer));
      if (result.errors.length) return new Response("retry", { status: 500 });
      // Mark this subscr_id as having had its first payment only after successful processing.
      if (isFirst && amountOk && subId && env.LEADS) {
        try { await env.LEADS.put("subfirst:" + subId, nowIso()); } catch (e) { console.error("subfirst marker put failed", e && e.message); }
      }
      return new Response("", { status: 200 });
    } catch (e) { console.error("ipn subscr_payment error", e && e.message); return new Response("error", { status: 500 }); }
  }
  if (g("payment_status") !== "Completed") { console.log("ipn: ignored status", g("payment_status"), txnId); return new Response("ignored", { status: 200 }); }
  if (g("receiver_email").toLowerCase() !== RECEIVER_EMAIL) { console.warn("ipn: wrong receiver", txnId); return new Response("ignored", { status: 200 }); }
  if (IGNORED_TXN_TYPES.has(txnType)) { console.log("ipn: ignored txn_type", txnType, txnId); return new Response("ignored", { status: 200 }); }
  if (!txnId) return new Response("ignored", { status: 200 });

  const gross = g("mc_gross") || g("payment_gross");
  const cur = g("mc_currency") || "USD";
  const itemName = g("item_name") || g("item_name1");
  const pack = packFromText(itemName) || packFromAmount(gross);
  const isOurs = /brightfront/i.test(itemName) || (!itemName && !!pack);
  const amountOk = !!pack && cur === "USD" && num(gross) >= minPrice(pack) - 0.005;
  // One-time $250 start-build payment from the homepage request form (_xclick).
  // Just log/notify the owner; do not treat it as a subscription or a package mismatch.
  const isFirstBuild = /brightfront/i.test(itemName) && /first payment|start build/i.test(itemName) && cur === "USD" && sameAmount(gross, 250);
  const first = g("first_name"), last = g("last_name");
  const warn = pack && !amountOk && !isFirstBuild ? ` ⚠️ 정가 ${usd(minPrice(pack))} USD와 다름 — 감사 이메일 보류` : "";
  const visitorEmail = g("custom");

  try {
    const result = await processPayment(env, {
      id: txnId, kind: "onetime", sendEmail: isOurs && amountOk && !isFirstBuild,
      amount: gross, currency: cur,
      payerName: [first, last].filter(Boolean).join(" "), firstName: first, payerEmail: g("payer_email"),
      emailItemHtml: pack ? `the <strong>${PACKAGES[pack].name}</strong> package (${usd(gross)}, one-time)` : esc(itemName),
      emailItemText: pack ? `the ${PACKAGES[pack].name} package (${usd(gross)}, one-time)` : itemName,
      titleKo: isFirstBuild ? "🎉 새 결제 — 웹사이트 선금 $250" : (isOurs ? "💳 새 결제 — 일회성 (PayPal 링크)" : "💳 PayPal 결제 (Brightfront 상품 아님)"),
      amountKo: amountText(gross, cur) + warn,
      itemKo: itemName || (pack ? PACKAGES[pack].name : "-"),
      refLabel: "PayPal 거래 ID", refId: txnId,
      extraKo: [["상호(PayPal)", g("payer_business_name")], ["요청 이메일", visitorEmail]],
      memo: [g("memo"), visitorEmail].filter(Boolean).join(" / "),
      source: isFirstBuild ? "PayPal IPN first-build $250" : "PayPal IPN",
    });
    console.log("paypal-ipn", txnId, JSON.stringify(result));
    if (result.errors.length) return new Response("retry", { status: 500 }); // IPN will retry
    return new Response("", { status: 200 });
  } catch (e) {
    console.error("ipn handler error", e && e.message);
    return new Response("error", { status: 500 });
  }
}
