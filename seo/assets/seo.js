/* BrightFront SEO — site behaviour (landing forms, tabs, pricing toggle, onboarding demo, app shell demo).
   Demo only: nothing is sent to a server, no account is created and no payment is taken.
   State lives in this browser (localStorage, wrapped in try/catch so private windows still work). */
(function () {
  "use strict";
  var body = document.body;
  var ROOT = body.getAttribute("data-root") || "";
  var KEY = "bfseo_demo_v1";
  var mem = {};

  function load() {
    try { var raw = localStorage.getItem(KEY); if (raw) return JSON.parse(raw) || {}; } catch (e) {}
    return mem;
  }
  function save(s) {
    mem = s;
    try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) {}
  }
  function set(k, v) { var s = load(); s[k] = v; save(s); return s; }
  function $(sel, ctx) { return (ctx || document).querySelector(sel); }
  function $$(sel, ctx) { return Array.prototype.slice.call((ctx || document).querySelectorAll(sel)); }
  function go(path) { window.location.href = ROOT + path; }
  function esc(t) { return String(t).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }

  // Turn "https://www.Shop.com/menu?x" into "shop.com"; return "" if it doesn't look like a domain.
  function cleanDomain(v) {
    v = String(v || "").trim().toLowerCase();
    v = v.replace(/^[a-z]+:\/\//, "").replace(/^www\./, "").split(/[\/?#\s]/)[0];
    return /^[a-z0-9-]+(\.[a-z0-9-]+)+$/.test(v) && v.length <= 253 ? v : "";
  }

  // ---- URL forms (hero, mid-page, bottom): go to onboarding step 1
  $$("form.url-form").forEach(function (f) {
    f.addEventListener("submit", function (e) {
      e.preventDefault();
      var input = $("input", f), err = f.parentNode.querySelector(".url-error");
      var d = cleanDomain(input.value);
      if (!d) { if (err) err.textContent = "Please enter your website address, like yourshop.com."; input.focus(); return; }
      if (err) err.textContent = "";
      var s = load(); s.url = d; s.credits = 30; save(s);
      go("start/?url=" + encodeURIComponent(d));
    });
  });

  // ---- Tabs
  $$("[role=tablist]").forEach(function (list) {
    var tabs = $$("[role=tab]", list);
    function pick(t) {
      tabs.forEach(function (x) {
        var on = x === t;
        x.setAttribute("aria-selected", on ? "true" : "false");
        x.tabIndex = on ? 0 : -1;
        var p = document.getElementById(x.getAttribute("aria-controls"));
        if (p) p.hidden = !on;
      });
    }
    tabs.forEach(function (t, i) {
      t.addEventListener("click", function () { pick(t); });
      t.addEventListener("keydown", function (e) {
        var n = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
        if (n) { e.preventDefault(); var j = (i + n + tabs.length) % tabs.length; tabs[j].focus(); pick(tabs[j]); }
      });
    });
  });

  // ---- Pricing: monthly / annual toggle
  var billing = $(".billing");
  if (billing) {
    $$("button", billing).forEach(function (b) {
      b.addEventListener("click", function () {
        var cycle = b.getAttribute("data-cycle");
        $$("button", billing).forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
        $$("[data-monthly]").forEach(function (el) {
          el.textContent = cycle === "annual" ? el.getAttribute("data-annual") : el.getAttribute("data-monthly");
        });
        $$("[data-billed-annual]").forEach(function (el) {
          el.textContent = cycle === "annual" ? el.getAttribute("data-billed-annual") : el.getAttribute("data-billed-monthly");
        });
        set("cycle", cycle);
      });
    });
  }
  // Pricing / plan buttons remember the chosen plan before entering the flow
  $$("[data-plan-link]").forEach(function (a) {
    a.addEventListener("click", function () { set("plan", a.getAttribute("data-plan-link")); });
  });

  var step = body.getAttribute("data-step");
  var s = load();
  $$("[data-domain]").forEach(function (el) { el.textContent = s.url || "yourshop.com"; });

  // ---- Onboarding 1: reading progress
  if (step === "reading") {
    var q = new URLSearchParams(location.search).get("url");
    var d = cleanDomain(q) || s.url || "";
    if (!d) { go(""); return; }
    s = set("url", d);
    if (s.credits == null) s = set("credits", 30);
    $$("[data-domain]").forEach(function (el) { el.textContent = d; });
    var items = $$(".checklist li"), bar = $(".progress b"), next = $("#next");
    var i = 0;
    (function tick() {
      if (i < items.length) { items[i].classList.add("done"); i++; bar.style.width = Math.round(100 * i / items.length) + "%"; setTimeout(tick, 650); }
      else { next.disabled = false; next.focus(); }
    })();
    next.addEventListener("click", function () { go("start/site/"); });
  }

  // ---- Onboarding 2: site summary + optional sitemap
  if (step === "site") {
    if (!s.url) { go(""); return; }
    var sm = $("#sitemap");
    sm.placeholder = "https://" + s.url + "/sitemap.xml";
    if (s.sitemap) sm.value = s.sitemap;
    $("#ob-form").addEventListener("submit", function (e) { e.preventDefault(); set("sitemap", sm.value.trim()); go("start/positioning/"); });
  }

  // ---- Onboarding 3: positioning (chat style)
  if (step === "positioning") {
    if (!s.url) { go(""); return; }
    var ta = $("#pos"), btn = $("#next"), err = $(".url-error");
    if (s.positioning) ta.value = s.positioning;
    $("#ob-form").addEventListener("submit", function (e) {
      e.preventDefault();
      var v = ta.value.trim();
      if (v.length < 8) { err.textContent = "One short sentence is enough, for example: “Gluten-free cakes for families in Austin who need safe birthday treats.”"; ta.focus(); return; }
      set("positioning", v.slice(0, 400)); go("start/competitors/");
    });
  }

  // ---- Onboarding 4: competitors (optional)
  if (step === "competitors") {
    if (!s.url) { go(""); return; }
    var ins = $$(".comp");
    (s.competitors || []).forEach(function (c, k) { if (ins[k]) ins[k].value = c; });
    $("#ob-form").addEventListener("submit", function (e) {
      e.preventDefault();
      set("competitors", ins.map(function (x) { return cleanDomain(x.value); }).filter(Boolean));
      go("start/account/");
    });
    $("#skip").addEventListener("click", function () { set("competitors", []); go("start/account/"); });
  }

  // ---- Onboarding 5: account wall (demo — no credentials collected)
  if (step === "account") {
    if (!s.url) { go(""); return; }
    $$("[data-auth]").forEach(function (b) {
      b.addEventListener("click", function () { set("account", b.getAttribute("data-auth")); go("start/plan/"); });
    });
  }

  // ---- Onboarding 6: plan choice / trial activation (pricing gate, no checkout)
  if (step === "plan") {
    var radios = $$("input[name=plan]");
    var chosen = s.plan || "pro";
    radios.forEach(function (r) { r.checked = r.value === chosen; r.addEventListener("change", function () { set("plan", r.value); }); });
    $("#ob-form").addEventListener("submit", function (e) {
      e.preventDefault();
      var r = radios.filter(function (x) { return x.checked; })[0];
      set("plan", r ? r.value : "pro"); go("start/request/");
    });
  }

  // ---- Request access: opens the visitor's email app with the details (nothing is sent by the site)
  if (step === "request") {
    var names = { starter: "Starter", pro: "Pro", ranker: "Ranker" };
    $("#req-plan").textContent = names[s.plan] || "Pro";
    $("#req-site").textContent = s.url || "—";
    $("#req-form").addEventListener("submit", function (e) {
      e.preventDefault();
      var n = $("#req-name").value.trim(), em = $("#req-email").value.trim(), note = $("#req-note").value.trim();
      var err = $(".url-error");
      if (!n || !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(em)) { err.textContent = "Please add your name and a valid email address."; return; }
      err.textContent = "";
      var lines = ["Hi Brightfront,", "", "I'd like early access to BrightFront SEO.", "",
        "Name: " + n, "Email: " + em, "Website: " + (s.url || "-"), "Plan: " + (names[s.plan] || "Pro") + " (" + (s.cycle === "annual" ? "annual" : "monthly") + ")",
        "What I sell: " + (s.positioning || "-"), "Competitors: " + ((s.competitors || []).join(", ") || "-"), "", note];
      window.location.href = "mailto:info@brightfrontdesign.com?subject=" + encodeURIComponent("BrightFront SEO early access: " + (s.url || "")) + "&body=" + encodeURIComponent(lines.join("\n"));
      $("#req-done").hidden = false;
    });
  }

  // ---- App shell demo
  if (step === "app") {
    var credits = typeof s.credits === "number" ? s.credits : 30;
    var plan = s.plan || "starter";
    var planName = { starter: "Starter", pro: "Pro", ranker: "Ranker" }[plan] || "Starter";
    var thread = $("#thread"), dlg = $("#gate"), cn = $("#credit-n"), meter = $("#meter");
    $("#plan-name").textContent = planName + " · trial";
    function paint() {
      cn.textContent = credits;
      meter.style.width = Math.max(0, Math.min(100, credits / 30 * 100)) + "%";
      set("credits", credits);
    }
    function gate(kind) {
      var t = $("#gate-title"), p = $("#gate-text");
      if (kind === "credits") { t.textContent = "You've used your trial credits"; p.textContent = "Your 30 trial credits are spent. Pick a plan to keep chatting: Starter gives you 100 credits a month, Pro 200 and Ranker 400."; }
      else if (kind === "analytics") { t.textContent = "Analytics is on Pro and Ranker"; p.textContent = "Connect Google Search Console and see clicks, rankings and pages in one place. Upgrade to Pro to unlock it."; }
      else { t.textContent = "API & MCP are on Pro and Ranker"; p.textContent = "Use BrightFront SEO from Claude, ChatGPT or Cursor with your own API key. Upgrade to Pro to unlock it."; }
      if (dlg.showModal) dlg.showModal(); else dlg.setAttribute("open", "");
    }
    $$("[data-close]").forEach(function (b) { b.addEventListener("click", function () { dlg.close ? dlg.close() : dlg.removeAttribute("open"); }); });
    var sites = $("#sites");
    sites.innerHTML = '<li><button class="active" type="button">' + esc(s.url || "yourshop.com") + "</button></li>";
    var replies = [
      "Here's what I'd fix first on <b>" + esc(s.url || "your site") + "</b> (demo answer):<ol><li>Write a clearer page title for your homepage that says what you sell and where.</li><li>Add a short FAQ to your main service page.</li><li>Link your three most visited pages to each other.</li></ol>",
      "Good question. In the full version I'd check your Search Console data first. In this demo, here's the kind of answer you'd get: <ul><li>2 pages share the same title</li><li>1 page is blocked from Google</li><li>Your contact page has no address text</li></ul>",
      "Here are three keyword ideas to test (demo): <table class='mini-table'><tr><th>Phrase</th><th>Intent</th></tr><tr><td>near me + your service</td><td>Visit</td></tr><tr><td>your service + price</td><td>Compare</td></tr><tr><td>how to choose + your product</td><td>Learn</td></tr></table>"
    ];
    var ri = 0;
    function add(cls, html) { var d = document.createElement("div"); d.className = "msg " + cls; d.innerHTML = html; thread.appendChild(d); d.scrollIntoView({ block: "end", behavior: "smooth" }); }
    function spend(n, userText, reply) {
      if (credits < n) { gate("credits"); return; }
      credits -= n; paint();
      add("me", esc(userText));
      setTimeout(function () { add("ai", '<span class="who">BrightFront SEO</span>' + reply); }, 450);
    }
    $("#composer").addEventListener("submit", function (e) {
      e.preventDefault();
      var inp = $("#ask"), v = inp.value.trim(); if (!v) return; inp.value = "";
      spend(1, v, replies[ri++ % replies.length]);
    });
    $("#write").addEventListener("click", function () {
      spend(2, "Write a blog article for my site", "Here's an outline (demo): <ol><li>A clear title with your main phrase</li><li>Three short sections that answer real customer questions</li><li>A closing section that points to your booking or contact page</li></ol>The full article would appear here, ready to publish.");
    });
    $$("[data-gated]").forEach(function (b) {
      b.addEventListener("click", function () {
        var k = b.getAttribute("data-gated");
        if (plan === "starter") { gate(k); return; }
        add("ai", '<span class="who">BrightFront SEO</span>' + (k === "analytics" ? "Analytics would open here on your " + planName + " plan (demo): clicks, impressions and top pages from Search Console." : "Your API key and MCP setup would appear here on your " + planName + " plan (demo)."));
      });
    });
    $$("[data-agent]").forEach(function (b) {
      b.addEventListener("click", function () { $("#ask").value = b.getAttribute("data-agent"); $("#ask").focus(); });
    });
    $("#reset").addEventListener("click", function () { credits = 30; paint(); });
    paint();
  }
})();
