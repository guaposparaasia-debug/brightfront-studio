(function () {
  "use strict";
  var T = {
    ko: {
      pickHint: "하나를 고르면 한국·일본의 결과가 보여요.",
      resultTitle: "한국 · 일본은 어느 쪽?",
      kr: "한국", jp: "일본", votes: "명",
      none: "아직 투표가 없어요",
      note: "결과는 접속 국가 기준으로 집계돼요. 오른쪽 숫자는 투표 수예요.",
      noteOther: "지금 접속 중인 국가는 한국·일본이 아니라서 내 표는 아래 집계에 포함되지 않아요.",
      save: "공유 카드 저장", share: "공유하기",
      saved: "카드를 저장했어요.", shared: "공유했어요.", failed: "저장하지 못했어요. 다시 시도해 주세요.",
      archive: "지난 질문", err: "연결이 불안정해요. 잠시 후 다시 눌러 주세요.",
      privacy: "투표는 익명이에요. 이름·IP 주소는 저장하지 않고, 브라우저마다 무작위 ID로 중복 투표만 막아요. 댓글 도배 방지를 위해 IP의 해시값만 1분 동안 보관해요.",
      cTitle: "댓글", cNameL: "닉네임", cName: "닉네임 (비워 두면 익명)", cTextL: "댓글", cText: "한국·일본 친구들에게 한마디 (200자까지, 링크 금지)",
      cSend: "남기기", cEmpty: "아직 댓글이 없어요. 첫 댓글을 남겨 보세요.", anon: "익명",
      tr: "번역", trBack: "원문 보기", trWait: "번역 중…", trFail: "번역할 수 없어요. 잠시 후 다시 시도해 주세요.", trOff: "번역 기능을 준비 중이에요.",
      report: "신고", reported: "신고했어요", sent: "댓글을 남겼어요.",
      eLink: "링크는 넣을 수 없어요.", eBad: "부적절한 표현이 들어 있어요.", eRate: "1분에 한 개만 남길 수 있어요. 잠시 후 다시 시도해 주세요.", eEmpty: "내용을 입력해 주세요.",
      today: "오늘", mine: "내 선택", pre: "공개 예정 질문",
      cardTitle: "오늘의 선택", cardPick: "내 선택", cardAsk: "너는 어느 쪽?"
    },
    ja: {
      pickHint: "ひとつ選ぶと、韓国と日本の結果が見られます。",
      resultTitle: "韓国と日本、どっちが多い？",
      kr: "韓国", jp: "日本", votes: "票",
      none: "まだ投票がありません",
      note: "結果はアクセス元の国で集計しています。右の数字は投票数です。",
      noteOther: "いまのアクセス元は韓国・日本ではないため、あなたの1票は下の集計には含まれません。",
      save: "シェアカードを保存", share: "シェアする",
      saved: "カードを保存しました。", shared: "シェアしました。", failed: "保存できませんでした。もう一度お試しください。",
      archive: "過去の質問", err: "接続が不安定です。しばらくしてからもう一度お試しください。",
      privacy: "投票は匿名です。名前やIPアドレスは保存せず、ブラウザごとのランダムIDで重複投票だけを防ぎます。コメントの連投防止のため、IPのハッシュ値のみ1分間保管します。",
      cTitle: "コメント", cNameL: "ニックネーム", cName: "ニックネーム（空欄なら匿名）", cTextL: "コメント", cText: "韓国・日本の友だちにひとこと（200文字まで、リンク不可）",
      cSend: "投稿する", cEmpty: "まだコメントがありません。最初のコメントをどうぞ。", anon: "匿名",
      tr: "翻訳", trBack: "原文を見る", trWait: "翻訳中…", trFail: "翻訳できませんでした。しばらくしてからもう一度お試しください。", trOff: "翻訳機能は準備中です。",
      report: "報告", reported: "報告しました", sent: "コメントを投稿しました。",
      eLink: "リンクは入れられません。", eBad: "不適切な表現が含まれています。", eRate: "投稿は1分に1件までです。しばらくしてからお試しください。", eEmpty: "内容を入力してください。",
      today: "今日", mine: "あなたの選択", pre: "公開予定の質問",
      cardTitle: "今日の選択", cardPick: "わたしの選択", cardAsk: "あなたはどっち？"
    }
  };
  var $ = function (id) { return document.getElementById(id); };
  var lang = "ko", Q = [], cur = null, counts = null, mine = null, you = "xx";

  function store(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) {} return null; }
  function jstToday() { return new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10); }
  function vid() {
    var v = store("choice:vid");
    if (!v) {
      v = (crypto.randomUUID ? crypto.randomUUID() : String(Math.random()).slice(2) + Date.now().toString(16) + "0000000000");
      store("choice:vid", v);
    }
    return v;
  }
  function pct(x, tot) { return tot ? Math.round(x / tot * 100) : 0; }
  function fmtDate(id) {
    var p = id.split("-");
    return lang === "ko" ? Number(p[1]) + "월 " + Number(p[2]) + "일" : Number(p[1]) + "月" + Number(p[2]) + "日";
  }

  function pickLang() {
    var s = store("choice:lang");
    if (s === "ko" || s === "ja") return s;
    return /^ja/i.test(navigator.language || "") ? "ja" : "ko";
  }

  function todayId() {
    var t = jstToday(), ids = Q.map(function (q) { return q.id; });
    if (t < ids[0]) return ids[0];
    var last = ids[0];
    ids.forEach(function (i) { if (i <= t) last = i; });
    return last;
  }

  function render() {
    var t = T[lang];
    document.documentElement.lang = lang;
    document.querySelectorAll(".lang button").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.lang === lang)); });
    if (!cur) return;
    var upcoming = jstToday() < Q[0].id;
    var label = upcoming ? t.pre : cur.id === jstToday() ? t.today : "";
    $("date").textContent = (label ? label + " · " : "") + fmtDate(cur.id);
    $("question").textContent = cur.q[lang];
    $("optA").textContent = cur.a[lang];
    $("optB").textContent = cur.b[lang];
    $("hint").textContent = mine ? "" : t.pickHint;
    $("hint").hidden = !!mine;
    $("saveBtn").textContent = t.save;
    $("shareBtn").textContent = t.share;
    $("archiveTitle").textContent = t.archive;
    $("privacy").textContent = t.privacy;
    document.title = (lang === "ko" ? "오늘의 선택" : "今日の選択") + " · Brightfront";
    document.querySelectorAll(".opt").forEach(function (o) {
      o.disabled = !!mine;
      o.classList.toggle("mine", mine === o.dataset.pick);
      o.classList.toggle("other", !!mine && mine !== o.dataset.pick);
    });
    renderResult();
    renderArchive();
    renderCommentsUi();
  }

  function rowHtml(key) {
    var t = T[lang], c = counts[key], tot = c[0] + c[1];
    var el = key === "kr" ? $("rowKr") : $("rowJp");
    el.textContent = "";
    var who = document.createElement("div"); who.className = "who";
    var b = document.createElement("b"); b.textContent = t[key];
    var s = document.createElement("span"); s.textContent = tot ? tot.toLocaleString() + t.votes : t.none;
    who.appendChild(b); who.appendChild(s); el.appendChild(who);
    var bar = document.createElement("div"); bar.className = "bar";
    bar.setAttribute("role", "img");
    var pa = pct(c[0], tot), pb = tot ? 100 - pa : 0;
    bar.setAttribute("aria-label", t[key] + " A " + pa + "%, B " + pb + "%");
    if (tot) {
      var a = document.createElement("i"); a.className = "a"; a.textContent = "A " + pa + "%"; a.style.width = "0%";
      var bb = document.createElement("i"); bb.className = "b"; bb.textContent = "B " + pb + "%"; bb.style.width = "0%";
      bar.appendChild(a); bar.appendChild(bb);
      requestAnimationFrame(function () { requestAnimationFrame(function () { a.style.width = pa + "%"; bb.style.width = pb + "%"; }); });
    }
    el.appendChild(bar);
  }

  function renderResult() {
    var t = T[lang];
    $("result").hidden = !mine || !counts;
    if (!mine || !counts) return;
    $("resultTitle").textContent = t.resultTitle;
    rowHtml("kr"); rowHtml("jp");
    $("note").textContent = you === "kr" || you === "jp" ? t.note : t.noteOther;
    $("shareBtn").hidden = !(navigator.canShare && navigator.share);
  }

  function renderArchive() {
    var ul = $("archiveList"), t = jstToday();
    ul.textContent = "";
    Q.filter(function (q) { return q.id <= (t < Q[0].id ? Q[0].id : t); }).reverse().forEach(function (q) {
      var li = document.createElement("li"), a = document.createElement("a");
      a.href = "?d=" + q.id;
      if (q.id === cur.id) a.setAttribute("aria-current", "true");
      var tm = document.createElement("time"); tm.textContent = fmtDate(q.id);
      var sp = document.createElement("span"); sp.textContent = q.q[lang];
      a.appendChild(tm); a.appendChild(sp); li.appendChild(a); ul.appendChild(li);
      a.addEventListener("click", function (e) { e.preventDefault(); history.replaceState(null, "", q.id === todayId() ? "./" : "?d=" + q.id); load(q.id); });
    });
  }

  function api(method, body) {
    var url = "/api/choice" + (method === "GET" ? "?q=" + encodeURIComponent(cur.id) : "");
    return fetch(url, method === "GET" ? { cache: "no-store" } : {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body)
    }).then(function (r) { return r.json().then(function (j) { if (!r.ok || !j.ok) throw new Error(j.error || r.status); return j; }); });
  }

  function load(id) {
    var t = jstToday(), open = t < Q[0].id ? Q[0].id : t;
    cur = Q.filter(function (q) { return q.id === id && q.id <= open; })[0] || Q.filter(function (q) { return q.id === todayId(); })[0];
    mine = store("choice:pick:" + cur.id); counts = null; $("status").textContent = "";
    render();
    loadComments();
    if (mine) api("GET").then(function (j) { counts = j.counts; you = j.you; renderResult(); }).catch(function () { $("status").textContent = T[lang].err; });
  }

  function vote(pick) {
    var id = cur.id;
    document.querySelectorAll(".opt").forEach(function (o) { o.disabled = true; });
    api("POST", { q: id, pick: pick, vid: vid() }).then(function (j) {
      if (cur.id !== id) return;
      store("choice:pick:" + id, pick); mine = pick; counts = j.counts; you = j.you; render();
    }).catch(function () {
      document.querySelectorAll(".opt").forEach(function (o) { o.disabled = false; });
      $("status").textContent = T[lang].err;
      $("result").hidden = false; $("rowKr").textContent = ""; $("rowJp").textContent = "";
    });
  }

  // ---- Comments ----
  var comments = [], trCache = {}, reportedIds = {};
  function renderCommentsUi() {
    var t = T[lang];
    $("cTitle").textContent = t.cTitle;
    $("cNameL").textContent = t.cNameL; $("cName").placeholder = t.cName;
    $("cTextL").textContent = t.cTextL; $("cText").placeholder = t.cText;
    $("cSend").textContent = t.cSend;
    $("cEmpty").textContent = t.cEmpty; $("cEmpty").hidden = comments.length > 0;
    var ul = $("cList"); ul.textContent = "";
    comments.forEach(function (c) { ul.appendChild(commentEl(c)); });
  }
  function fmtAt(iso) {
    var d = new Date(new Date(iso).getTime() + 9 * 3600e3), p = function (n) { return String(n).padStart(2, "0"); };
    return (d.getUTCMonth() + 1) + "/" + d.getUTCDate() + " " + p(d.getUTCHours()) + ":" + p(d.getUTCMinutes());
  }
  function commentEl(c) {
    var t = T[lang], li = document.createElement("li");
    var head = document.createElement("div"); head.className = "c-head";
    var nm = document.createElement("b"); nm.textContent = c.n || t.anon;
    var tm = document.createElement("time"); tm.textContent = fmtAt(c.at);
    head.appendChild(nm); head.appendChild(tm); li.appendChild(head);
    var body = document.createElement("p"); body.className = "c-body"; body.textContent = c.t; li.appendChild(body);
    var tr = document.createElement("p"); tr.className = "c-tr"; tr.hidden = true; li.appendChild(tr);
    var act = document.createElement("div"); act.className = "c-act";
    if (c.lang !== lang) {
      var tb = document.createElement("button"); tb.type = "button"; tb.textContent = t.tr;
      var shown = false;
      tb.addEventListener("click", function () {
        if (shown) { tr.hidden = true; shown = false; tb.textContent = T[lang].tr; return; }
        var key = cur.id + "|" + c.id + "|" + lang;
        var show = function (txt) { tr.textContent = txt; tr.hidden = false; shown = true; tb.textContent = T[lang].trBack; tb.disabled = false; };
        if (trCache[key]) return show(trCache[key]);
        tb.disabled = true; tb.textContent = T[lang].trWait;
        post({ action: "translate", q: cur.id, id: c.id, to: lang }).then(function (j) { trCache[key] = j.text; show(j.text); })
          .catch(function (e) { tb.disabled = false; tb.textContent = T[lang].tr; $("cStatus").textContent = e.message === "translate unavailable" ? T[lang].trOff : T[lang].trFail; });
      });
      act.appendChild(tb);
    }
    var rb = document.createElement("button"); rb.type = "button";
    var done = !!reportedIds[c.id] || store("choice:rep:" + cur.id + ":" + c.id) === "1";
    rb.textContent = done ? t.reported : t.report; rb.disabled = done;
    rb.addEventListener("click", function () {
      rb.disabled = true;
      post({ action: "report", q: cur.id, id: c.id, vid: vid() }).then(function (j) {
        reportedIds[c.id] = true; store("choice:rep:" + cur.id + ":" + c.id, "1"); rb.textContent = T[lang].reported;
        if (j.hidden) { comments = comments.filter(function (x) { return x.id !== c.id; }); renderCommentsUi(); }
      }).catch(function () { rb.disabled = false; });
    });
    act.appendChild(rb); li.appendChild(act);
    return li;
  }
  function post(body) {
    return fetch("/api/choice-comments", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
      .then(function (r) { return r.json().then(function (j) { if (!r.ok || !j.ok) throw new Error(j.error || r.status); return j; }); });
  }
  function loadComments() {
    var id = cur.id; comments = []; renderCommentsUi();
    fetch("/api/choice-comments?q=" + encodeURIComponent(id), { cache: "no-store" }).then(function (r) { return r.json(); })
      .then(function (j) { if (j.ok && cur.id === id) { comments = j.comments; renderCommentsUi(); } }).catch(function () {});
  }
  function submitComment(e) {
    e.preventDefault();
    var t = T[lang], text = $("cText").value.trim(), name = $("cName").value.trim();
    if (!text) { $("cStatus").textContent = t.eEmpty; return; }
    $("cSend").disabled = true; $("cStatus").textContent = "";
    post({ action: "add", q: cur.id, name: name, text: text, vid: vid(), hp: $("cHp").value }).then(function (j) {
      store("choice:name", name);
      $("cText").value = ""; $("cCount").textContent = "0/200";
      if (j.comment) { comments.unshift(j.comment); renderCommentsUi(); }
      $("cStatus").textContent = t.sent;
    }).catch(function (err) {
      var m = { link: t.eLink, profanity: t.eBad, rate: t.eRate, empty: t.eEmpty }[err.message];
      $("cStatus").textContent = m || t.err;
    }).then(function () { $("cSend").disabled = false; });
  }
  $("cForm").addEventListener("submit", submitComment);
  $("cText").addEventListener("input", function () { $("cCount").textContent = Array.from($("cText").value).length + "/200"; });
  $("cName").value = store("choice:name") || "";

  // ---- Share card (1080x1350 PNG drawn on a canvas) ----
  function wrap(ctx, text, maxW) {
    var lines = [], line = "";
    text.split(/(\s+)/).forEach(function (tok) {
      var test = line + tok;
      if (ctx.measureText(test).width <= maxW) { line = test; return; }
      if (line.trim()) { lines.push(line.trim()); line = ""; }
      // break long tokens (CJK has no spaces) by character
      Array.from(tok.trimStart()).forEach(function (ch) {
        if (ctx.measureText(line + ch).width > maxW && line) { lines.push(line); line = ""; }
        line += ch;
      });
    });
    if (line.trim()) lines.push(line.trim());
    return lines;
  }
  function rrect(ctx, x, y, w, h, r) {
    ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
  }
  function drawCard() {
    var t = T[lang], W = 1080, H = 1350, F = '"Pretendard","Noto Sans KR","Noto Sans JP","Apple SD Gothic Neo","Hiragino Sans","Yu Gothic","Malgun Gothic",sans-serif';
    var c = document.createElement("canvas"); c.width = W; c.height = H; var x = c.getContext("2d");
    x.fillStyle = "#F6F3EC"; x.fillRect(0, 0, W, H);
    x.fillStyle = "#1C3D34"; x.fillRect(0, 0, W, 16);
    x.textBaseline = "alphabetic"; x.textAlign = "left";
    x.fillStyle = "#5E5A53"; x.font = "600 34px " + F; x.fillText(t.cardTitle + "  ·  " + fmtDate(cur.id), 80, 130);
    x.fillStyle = "#1A1916"; x.font = "700 68px " + F;
    var lines = wrap(x, cur.q[lang], W - 160), y = 250;
    lines.slice(0, 3).forEach(function (l) { x.fillText(l, 80, y); y += 90; });
    y += 20;
    // my pick
    var pickTxt = (mine === "a" ? "A  " + cur.a[lang] : "B  " + cur.b[lang]);
    x.fillStyle = "#1C3D34"; rrect(x, 80, y, W - 160, 150, 24); x.fill();
    x.fillStyle = "#F6F3EC"; x.font = "500 28px " + F; x.fillText(t.cardPick, 116, y + 52);
    x.font = "700 44px " + F; x.fillText(fitText(x, pickTxt, W - 232), 116, y + 110);
    y += 240;
    // bars
    ["kr", "jp"].forEach(function (k) {
      var cc = counts[k], tot = cc[0] + cc[1], pa = pct(cc[0], tot), pb = tot ? 100 - pa : 0;
      x.fillStyle = "#1A1916"; x.font = "700 40px " + F; x.fillText(t[k], 80, y);
      x.fillStyle = "#5E5A53"; x.font = "500 30px " + F; x.textAlign = "right";
      x.fillText(tot ? tot.toLocaleString() + t.votes : t.none, W - 80, y); x.textAlign = "left";
      var bx = 80, bw = W - 160, by = y + 24, bh = 84;
      x.save(); rrect(x, bx, by, bw, bh, 18); x.clip();
      x.fillStyle = "#DDD6C8"; x.fillRect(bx, by, bw, bh);
      if (tot) {
        var wa = bw * pa / 100;
        x.fillStyle = "#1C3D34"; x.fillRect(bx, by, wa, bh);
        x.fillStyle = "#B5893B"; x.fillRect(bx + wa, by, bw - wa, bh);
        x.font = "700 38px " + F; x.fillStyle = "#fff";
        if (pa >= 14) x.fillText("A " + pa + "%", bx + 24, by + 56);
        if (pb >= 14) { x.textAlign = "right"; x.fillText("B " + pb + "%", bx + bw - 24, by + 56); x.textAlign = "left"; }
      }
      x.restore();
      y += 190;
    });
    // legend A / B text
    x.fillStyle = "#5E5A53"; x.font = "500 28px " + F;
    x.fillText("A  " + fitText(x, cur.a[lang], 400), 80, y - 40);
    x.textAlign = "right"; x.fillText("B  " + fitText(x, cur.b[lang], 400), W - 80, y - 40); x.textAlign = "left";
    // footer
    x.fillStyle = "#1C3D34"; x.font = "700 40px " + F; x.fillText(t.cardAsk, 80, H - 140);
    x.fillStyle = "#5E5A53"; x.font = "500 32px " + F; x.fillText("brightfrontdesign.com/choice", 80, H - 88);
    return c;
  }
  function fitText(ctx, s, maxW) {
    if (ctx.measureText(s).width <= maxW) return s;
    while (s.length > 1 && ctx.measureText(s + "…").width > maxW) s = s.slice(0, -1);
    return s + "…";
  }
  function cardBlob() {
    var go = function () { return new Promise(function (res, rej) { drawCard().toBlob(function (b) { b ? res(b) : rej(new Error("blob")); }, "image/png"); }); };
    return (document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(go);
  }
  function fileName() { return "choice-" + cur.id + "-" + lang + ".png"; }

  function save() {
    var t = T[lang];
    cardBlob().then(function (b) {
      var u = URL.createObjectURL(b), a = document.createElement("a");
      a.href = u; a.download = fileName(); document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(u); }, 4000);
      $("status").textContent = t.saved;
    }).catch(function () { $("status").textContent = t.failed; });
  }
  function share() {
    var t = T[lang];
    cardBlob().then(function (b) {
      var f = new File([b], fileName(), { type: "image/png" });
      var data = { files: [f], title: t.cardTitle, text: cur.q[lang] + " https://brightfrontdesign.com/choice/" };
      if (!navigator.canShare(data)) { return save(); }
      return navigator.share(data).then(function () { $("status").textContent = t.shared; });
    }).catch(function (e) { if (e && e.name === "AbortError") return; $("status").textContent = t.failed; });
  }

  document.querySelectorAll(".opt").forEach(function (o) { o.addEventListener("click", function () { vote(o.dataset.pick); }); });
  document.querySelectorAll(".lang button").forEach(function (b) { b.addEventListener("click", function () { lang = b.dataset.lang; store("choice:lang", lang); render(); }); });
  $("saveBtn").addEventListener("click", save);
  $("shareBtn").addEventListener("click", share);

  lang = pickLang();
  fetch("questions.json?v=1").then(function (r) { return r.json(); }).then(function (j) {
    Q = j.sort(function (a, b) { return a.id < b.id ? -1 : 1; });
    var d = new URLSearchParams(location.search).get("d");
    load(d || todayId());
  }).catch(function () { $("question").textContent = T[lang].err; });
})();
