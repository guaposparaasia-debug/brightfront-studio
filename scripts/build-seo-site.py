"""Generate the BrightFront SEO site into <repo>/seo/. Usage (from the repo root): python3 scripts/build-seo-site.py .
All internal links are relative, so the folder works both as the root of seo.brightfrontdesign.com
and as brightfrontdesign.com/seo/ (interim)."""
import sys, os, json, html
ROOT = os.path.join(sys.argv[1], "seo")
BASE = "https://seo.brightfrontdesign.com/"
V = "1"
esc = lambda s: html.escape(s, quote=True)

LOGO = ('<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill="#1C3D34"/>'
        '<rect x="7" y="17" width="4" height="8" rx="1.5" fill="#C7F26B"/><rect x="14" y="12" width="4" height="13" rx="1.5" fill="#C7F26B"/>'
        '<rect x="21" y="7" width="4" height="18" rx="1.5" fill="#F7F8F4"/></svg>')
FAV = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%231C3D34'/%3E"
       "%3Crect x='7' y='17' width='4' height='8' rx='1.5' fill='%23C7F26B'/%3E%3Crect x='14' y='12' width='4' height='13' rx='1.5' fill='%23C7F26B'/%3E"
       "%3Crect x='21' y='7' width='4' height='18' rx='1.5' fill='%23F7F8F4'/%3E%3C/svg%3E")

AGENTS = [  # (anchor, icon, name, role, text)
    ("strategy", "🧭", "Compass", "SEO strategy", "Turns your goals into a 90-day plan: which pages to fix, which to write, and in what order."),
    ("keywords", "🌱", "Seedlist", "Keyword research", "Finds the phrases your customers actually type, grouped by what they want to do: visit, compare or learn."),
    ("performance", "📈", "Pulse", "Performance", "Reads your Search Console numbers and tells you, in plain words, what went up, what dropped and why it matters."),
    ("competitors", "🔭", "Lookout", "Competitor watch", "Keeps an eye on the shops you compete with and flags the pages and topics where they are ahead."),
    ("on-page", "✨", "Polish", "On-page SEO", "Checks titles, headings, descriptions and content on each page, then hands you the exact fix."),
    ("internal-links", "🧵", "Weave", "Internal linking", "Suggests links between your own pages so customers and Google can find your best content."),
    ("backlinks", "🌉", "Bridge", "Backlinks", "Lists realistic places to earn links: local directories, partners, suppliers and community sites."),
    ("indexing", "🔔", "Doorbell", "Indexing", "Spots pages Google hasn't picked up yet and walks you through getting them indexed."),
    ("structured-data", "🏷️", "Labeler", "Structured data", "Writes the schema markup for your business, products, events and FAQs, ready to paste."),
    ("local", "📍", "Nearby", "Local SEO", "Tunes your Google Business Profile, local pages and listings so you show up in your area."),
    ("ai-search", "🔎", "Signal", "AI-search visibility", "Checks how AI assistants describe your business and what to change so you get mentioned."),
    ("writing", "✍️", "Quill", "AI writing", "Drafts articles and page copy in your voice, built around the questions customers ask."),
]

def rel(depth): return "../" * depth

def shell(path, title, desc, body, *, noindex=False, jsonld=(), step=None, header=True, bodyclass=""):
    depth = path.count("/")
    r = rel(depth)
    url = BASE + path
    lds = "".join('\n  <script type="application/ld+json">' + json.dumps(j, ensure_ascii=False, separators=(",", ":")) + "</script>" for j in jsonld)
    robots = "noindex, nofollow" if noindex else "index, follow, max-image-preview:large"
    head_nav = f'''  <header class="site-header">
    <div class="wrap bar">
      <a class="brand" href="{r or './'}">{LOGO}<span>BrightFront SEO</span></a>
      <nav class="nav" aria-label="Primary">
        <a class="hide-sm" href="{r}#agents">Features</a><a class="hide-sm" href="{r}#how">How it works</a><a href="{r}pricing/">Pricing</a><a class="hide-sm" href="{r}#faq">FAQ</a><a class="btn lime" href="{r}#try">Try free</a>
      </nav>
    </div>
  </header>''' if header else ""
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}">
  <meta name="robots" content="{robots}">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="BrightFront SEO">
  <meta property="og:url" content="{url}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(desc)}">
  <meta name="twitter:card" content="summary">
  <meta name="theme-color" content="#1C3D34">
  <link rel="icon" href="{FAV}">
  <link rel="preload" href="{r}assets/fonts/instrument-sans-latin.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="{r}assets/seo.css?v={V}">{lds}
</head>
<body data-root="{r}"{f' data-step="{step}"' if step else ""}{f' class="{bodyclass}"' if bodyclass else ""}>
  <a class="skip" href="#main">Skip to content</a>
{head_nav}
  <main id="main">
{body}
  </main>
{footer(r) if header else ""}
  <script src="{r}assets/seo.js?v={V}" defer></script>
</body>
</html>
'''

def footer(r):
    agents = "".join(f'<li><a href="{r}#agent-{a}">{esc(n)} · {esc(role)}</a></li>' for a, _, n, role, _ in AGENTS[:8])
    return f'''  <footer class="site-footer">
    <div class="wrap">
      <div class="foot">
        <div>
          <a class="brand" href="{r or './'}">{LOGO}<span>BrightFront SEO</span></a>
          <p style="margin-top:1rem;max-width:22rem">Specialist SEO agents in one plain-English chat, for small businesses that want more customers from Google. Made by <a href="https://brightfrontdesign.com/">Brightfront Studio</a>.</p>
          <p class="fine" style="color:#9fb8ab">Early access: trials are set up by our team. This site takes no payments.</p>
        </div>
        <div>
          <h3>Features</h3>
          <ul><li><a href="{r}features/ai-seo-tool/">AI SEO tool</a></li>{agents}</ul>
        </div>
        <div>
          <h3>Free tools</h3>
          <ul>
            <li><a href="https://brightfrontdesign.com/tools/startup-cost-calculator/">Startup cost calculator</a></li>
            <li><a href="https://brightfrontdesign.com/tools/pricing-calculator/">Pricing calculator</a></li>
            <li><a href="https://brightfrontdesign.com/tools/business-plan-generator/">One-page business plan generator</a></li>
            <li><a href="https://brightfrontdesign.com/tools/">All free tools</a></li>
          </ul>
        </div>
        <div>
          <h3>BrightFront SEO</h3>
          <ul>
            <li><a href="{r}pricing/">Pricing</a></li>
            <li><a href="{r}#how">How it works</a></li>
            <li><a href="{r}#faq">FAQ</a></li>
            <li><a href="{r}start/request/">Request access</a></li>
            <li><a href="https://brightfrontdesign.com/blog/">Small business blog</a></li>
            <li><a href="mailto:info@brightfrontdesign.com">info@brightfrontdesign.com</a></li>
          </ul>
        </div>
      </div>
      <div class="legal"><span>© 2026 Brightfront Studio</span><span><a href="https://brightfrontdesign.com/privacy/">Privacy</a></span></div>
    </div>
  </footer>'''

def url_form(fid, label="Analyze my site", dark=False):
    return f'''<form class="url-form" novalidate aria-label="Enter your website to start">
          <label class="sr-only" for="{fid}">Your website address</label>
          <input id="{fid}" name="url" type="text" inputmode="url" autocomplete="url" placeholder="yourshop.com" required>
          <button class="btn{' lime' if dark else ''}" type="submit">{label}</button>
        </form>
        <p class="url-error" role="alert" aria-live="polite"></p>
        <p class="url-note"><span>Free to start</span><span>No card needed</span><span>Takes about 2 minutes</span></p>'''

def spark(points, color="#1C3D34"):
    w, h = 300, 70
    mx, mn = max(points), min(points)
    xs = [i * w / (len(points) - 1) for i in range(len(points))]
    ys = [h - 6 - (p - mn) / (mx - mn or 1) * (h - 14) for p in points]
    line = " ".join(f"{x:.0f},{y:.0f}" for x, y in zip(xs, ys))
    area = f"0,{h} " + line + f" {w},{h}"
    return (f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="none" aria-hidden="true"><polygon points="{area}" fill="{color}" opacity=".08"/>'
            f'<polyline points="{line}" fill="none" stroke="{color}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/></svg>')

def faq_html(items):
    return '<div class="faq">' + "".join(f"<details><summary>{esc(q)}</summary><p>{a}</p></details>" for q, a in items) + "</div>"

def faq_ld(path, items):
    import re
    strip = lambda t: re.sub(r"<[^>]+>", "", t)
    return {"@context": "https://schema.org", "@type": "FAQPage", "url": BASE + path,
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": strip(a)}} for q, a in items]}

APP_LD = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "BrightFront SEO", "applicationCategory": "BusinessApplication",
          "operatingSystem": "Web", "url": BASE, "publisher": {"@type": "Organization", "name": "Brightfront Studio", "url": "https://brightfrontdesign.com/"},
          "offers": {"@type": "AggregateOffer", "priceCurrency": "USD", "lowPrice": "39", "highPrice": "89", "offerCount": "3"}}

HERO_CHAT = '''<div class="mock" aria-label="Example conversation with BrightFront SEO">
          <div class="mock-top"><i></i><i></i><i></i><b>BrightFront SEO</b><span style="margin-left:auto" class="tag">Example chat</span></div>
          <div class="chat">
            <div class="msg me">Why don't I show up when people search “bakery near me”?</div>
            <div class="msg ai"><span class="who">Nearby · Local SEO</span>Three things are holding you back:
              <ol><li>Your Google Business Profile has no opening hours.</li><li>Your homepage title says “Home” instead of your town and what you bake.</li><li>No page mentions your neighborhood.</li></ol>Want me to write the new title and a short “find us” section?</div>
            <div class="msg me">Yes please.</div>
            <div class="msg ai"><span class="who">Polish · On-page</span><b>Title:</b> Fresh Sourdough &amp; Cakes in Eastside | Rosa's Bakery<br><b>Find us:</b> a 3-sentence section with your street, parking and hours — ready to paste.</div>
          </div>
        </div>'''

DEMOS = [
    ("audit", "Site Audit", "Find what's quietly holding your site back.",
     ["Broken links and missing pages", "Duplicate or empty titles", "Slow pages on phones", "Pages Google can't reach"],
     [("me", "Run a quick health check on my site."),
      ("ai", "Polish · On-page", "I checked 24 pages. The fixes that matter most:<table class='mini-table'><tr><th>Issue</th><th>Pages</th><th>Effort</th></tr><tr><td>Missing meta description</td><td>9</td><td>Low</td></tr><tr><td>Two pages with the same title</td><td>2</td><td>Low</td></tr><tr><td>Image-heavy menu page loads slowly</td><td>1</td><td>Medium</td></tr></table>Shall I draft the 9 descriptions now?")]),
    ("competitors", "Competitor Watch", "See where competitors are ahead, and how to catch up.",
     ["Topics they cover that you don't", "Pages that outrank yours", "New pages they publish", "Local listings they use"],
     [("me", "What is my competitor doing better than me?"),
      ("ai", "Lookout · Competitors", "Compared with the two shops you named:<ul><li>Both have a separate page for each service. You have one page for everything.</li><li>One answers price questions openly; it ranks for “cost” searches.</li><li>Both are listed in 3 local directories you're missing.</li></ul>Start with separate service pages — that's the biggest gap.")]),
    ("writing", "Article Writing", "Articles built around what customers actually ask.",
     ["Topics picked from real searches", "Written in your voice", "Internal links added for you", "Publish straight to your CMS"],
     [("me", "Write an article people will actually search for."),
      ("ai", "Quill · AI writing", "Here's a topic with steady local searches: <b>“How far ahead should I order a birthday cake?”</b><ol><li>Short answer up front</li><li>Lead times by cake type</li><li>What to have ready when you order</li><li>Link to your order page</li></ol>About 900 words. Uses 2 credits. Go ahead?")]),
    ("keywords", "Keyword Discovery", "The phrases your customers type, sorted by intent.",
     ["Grouped by visit, compare or learn", "Local and “near me” variations", "Questions people ask", "What you already rank for"],
     [("me", "Which keywords should I target first?"),
      ("ai", "Seedlist · Keywords", "Start with phrases close to a purchase that you almost rank for:<table class='mini-table'><tr><th>Phrase</th><th>Intent</th><th>Your page</th></tr><tr><td>gluten free cake eastside</td><td>Visit</td><td>Page 2</td></tr><tr><td>custom cake price</td><td>Compare</td><td>Not yet</td></tr><tr><td>how to store sourdough</td><td>Learn</td><td>Page 3</td></tr></table>")]),
]

def chat_html(lines):
    out = []
    for l in lines:
        if l[0] == "me": out.append(f'<div class="msg me">{esc(l[1])}</div>')
        else: out.append(f'<div class="msg ai"><span class="who">{esc(l[1])}</span>{l[2]}</div>')
    return "".join(out)

LANDING_FAQ = [
    ("What is BrightFront SEO?", "A chat where you ask SEO questions in plain words and specialist agents answer with specific fixes for your own site: what to change, where, and in what order. It's made by Brightfront Studio, the team that builds websites for small shops."),
    ("Do I need to know anything about SEO?", "No. Ask the way you'd ask a friend: “Why am I not on Google for cakes in my town?” The agents explain the reason and give you the exact text or setting to change."),
    ("How does the free start work?", "Enter your website, answer three short questions and create your account. Trials include 30 credits for 7 days. During early access our team sets up each trial by hand, and this site never asks for card details."),
    ("What is a credit?", "One message to an agent uses 1 credit. A full article uses 2. Plans include 100, 200 or 400 credits a month."),
    ("Which websites does it work with?", "Any public website: WordPress, Shopify, Wix, Squarespace or hand-built. Publishing straight to your CMS works with the common platforms; for others you copy and paste the result."),
    ("Will it change my website without asking?", "No. Agents suggest changes and draft the text. Nothing is published until you approve it."),
    ("Can I use it from Claude, ChatGPT or Cursor?", "Yes, on the Pro and Ranker plans. You get an API key and an MCP connection so the same agents work inside the AI tools you already use."),
    ("What if I'd rather have someone do it for me?", "Choose “Done for you”. A person from Brightfront Studio runs the agents, makes the changes and reports back each month. <a href=\"pricing/#done-for-you\">See Done for you</a>."),
]

def landing():
    results = [
        ([12, 14, 13, 17, 19, 22, 26, 31, 35, 41], "+38%", "“Fixing titles and adding a menu page was the whole job. Calls from Google went up the next month.”", "Example: a neighborhood bakery, 90 days"),
        ([3, 3, 4, 6, 5, 8, 11, 12, 15, 19], "Top 3", "“We now show up in the map pack for our main service in our part of town.”", "Example: a two-chair hair salon, local search"),
        ([40, 42, 41, 47, 52, 55, 61, 66, 70, 78], "12 → 41", "“Pages getting visits from search went from a dozen to over forty after the article plan.”", "Example: an online craft shop, 6 months"),
    ]
    rcards = "".join(f'<article class="rcard"><span class="tag amber">Illustrative example</span>{spark(p)}<div class="num">{n}</div><blockquote>{esc(q)}</blockquote><p class="role">{esc(r)}</p></article>' for p, n, q, r in results)
    tabs = "".join(f'<button role="tab" id="tab-{k}" aria-controls="panel-{k}" aria-selected="{"true" if i == 0 else "false"}" tabindex="{0 if i == 0 else -1}">{esc(t)}</button>' for i, (k, t, *_) in enumerate(DEMOS))
    panels = "".join(f'''<div class="tabpanel" role="tabpanel" id="panel-{k}" aria-labelledby="tab-{k}"{'' if i == 0 else ' hidden'}>
          <div class="demo-grid">
            <div><h3 style="font-size:1.5rem;font-family:var(--serif);font-weight:400">{esc(h)}</h3><ul>{''.join(f'<li>{esc(x)}</li>' for x in bullets)}</ul></div>
            <div class="mock"><div class="mock-top"><i></i><i></i><i></i><b>{esc(t)}</b><span style="margin-left:auto" class="tag">Sample chat</span></div><div class="chat">{chat_html(lines)}</div></div>
          </div>
        </div>''' for i, (k, t, h, bullets, lines) in enumerate(DEMOS))
    wins = [
        ("Rewrite your homepage title", "It says “Home”. Put your service and town in it.", "High impact", "10 min"),
        ("Add opening hours to your Google profile", "Shoppers filter by “open now”; you're hidden from that filter.", "High impact", "5 min"),
        ("Split your services page into three", "Each service can then rank for its own searches.", "High impact", "1–2 hrs"),
        ("Answer the price question", "People search “how much”; a short price guide page wins those clicks.", "Medium impact", "45 min"),
        ("Link your blog posts to your booking page", "Readers who are ready can book in one click.", "Medium impact", "15 min"),
    ]
    winh = "".join(f'<div class="win"><span class="rank">{i+1}</span><div><h3>{esc(a)}</h3><p>{esc(b)}</p></div><div class="meta"><span class="tag{" rose" if c.startswith("High") else ""}">{esc(c)}</span><span class="fine">{esc(d)}</span></div></div>' for i, (a, b, c, d) in enumerate(wins))
    stack = [("Keyword research tool", "Paid separately", "Included"), ("Rank and traffic tracking", "Paid separately", "Included"),
             ("Site audit crawler", "Paid separately", "Included"), ("Competitor research", "Paid separately", "Included"),
             ("AI writing tool", "Paid separately", "Included"), ("Schema and local SEO help", "Freelancer, by the hour", "Included"),
             ("Someone to explain what it all means", "Consultant, by the hour", "Included: just ask")]
    stackh = "".join(f"<tr><th scope='row'>{esc(a)}</th><td>{esc(b)}</td><td class='us'>{esc(c)}</td></tr>" for a, b, c in stack)
    agents = "".join(f'<article class="agent" id="agent-{a}"><div class="ico" aria-hidden="true">{i}</div><h3>{esc(n)}<span>{esc(r)}</span></h3><p>{esc(t)}</p></article>' for a, i, n, r, t in AGENTS)
    wall = [
        ("“Which three things should I fix this week? Keep it short, I run the shop on my own.”", "Example request · a solo florist"),
        ("“Write the text for a page about wedding cakes. Friendly, not salesy.”", "Example request · a bakery owner"),
        ("“My competitor shows up on the map and I don't. What are they doing?”", "Example request · a mobile hairdresser"),
        ("“Explain my Search Console report like I'm not a tech person.”", "Example request · a café owner"),
        ("“Do I need schema? If yes, just give me the code to paste.”", "Example request · an online craft seller"),
        ("“Make a 3-month plan I can follow two hours a week.”", "Example request · a part-time consultant"),
    ]
    wallh = "".join(f"<figure><blockquote>{esc(q)}</blockquote><figcaption>{esc(c)}</figcaption></figure>" for q, c in wall)
    body = f'''    <section class="hero" id="top">
      <div class="wrap hero-grid">
        <div id="try">
          <p class="eyebrow">AI SEO for small businesses</p>
          <h1>An SEO expert in your chat that brings <em>customers</em> from Google.</h1>
          <p class="lede">Twelve specialist agents read your site, find what's holding it back and tell you exactly what to change, in plain words. No jargon, no agency retainer.</p>
          {url_form("url-hero")}
          <div class="proof">
            <div class="stack" aria-hidden="true"><span>🧭</span><span>🌱</span><span>📍</span><span>✍️</span><span>📈</span></div>
            <p><b>12 specialist agents, one chat.</b> Built by Brightfront Studio, the team behind websites for independent shops in the US and Japan.</p>
          </div>
        </div>
        {HERO_CHAT}
      </div>
    </section>

    <section class="tint" aria-labelledby="results-h">
      <div class="wrap">
        <div class="sec-head"><p class="eyebrow">What progress can look like</p><h2 id="results-h">Small fixes, done in the right order, add up.</h2>
          <p>These are illustrative examples of the kind of change small sites can see. They are not customer results, and every site is different.</p></div>
        <div class="results">{rcards}</div>
        <p class="example-note">Illustrative examples only, not testimonials or guaranteed outcomes.</p>
      </div>
    </section>

    <div class="cta-band"><div class="wrap"><div class="cta-box">
      <div><h2>See what your site needs first.</h2><p class="muted" style="margin:.8rem 0 0">Enter your address. We'll set up your free start in about two minutes.</p></div>
      <div>{url_form("url-mid", "Analyze my site", True)}</div>
    </div></div></div>

    <section aria-labelledby="demo-h">
      <div class="wrap">
        <div class="sec-head"><p class="eyebrow">See it work</p><h2 id="demo-h">Ask a question. Get the fix.</h2><p>Four of the things owners ask most, with the kind of answer you get back.</p></div>
        <div class="tabs" role="tablist" aria-label="Demo topics">{tabs}</div>
        {panels}
      </div>
    </section>

    <section class="tint" aria-labelledby="wins-h">
      <div class="wrap two">
        <div class="sec-head"><p class="eyebrow">Find &amp; prioritize</p><h2 id="wins-h">Your next wins, ranked by impact and effort.</h2>
          <p>Instead of a 200-item audit, you get a short list: the fixes that will move the needle most for the least work, in the order to do them.</p>
          <p><a class="btn" href="#try">Get my list</a></p></div>
        <div class="wins" aria-label="Example prioritized action list">{winh}<p class="fine">Example list for a local bakery.</p></div>
      </div>
    </section>

    <section aria-labelledby="stack-h">
      <div class="wrap">
        <div class="sec-head"><p class="eyebrow">Replace your stack</p><h2 id="stack-h">One plan instead of five subscriptions.</h2><p>Most small businesses either pay for several SEO tools they barely use, or go without. BrightFront SEO puts the useful parts in one chat.</p></div>
        <div class="table-wrap"><table class="compare">
          <caption class="sr-only">What BrightFront SEO replaces</caption>
          <thead><tr><th scope="col">What you need</th><th scope="col">The usual way</th><th scope="col">BrightFront SEO</th></tr></thead>
          <tbody>{stackh}</tbody>
          <tfoot><tr><th scope="row">Total</th><td>Several subscriptions plus your time</td><td class="us">From $39/month</td></tr></tfoot>
        </table></div>
      </div>
    </section>

    <section class="dark" id="agents" aria-labelledby="agents-h">
      <div class="wrap">
        <div class="sec-head"><p class="eyebrow">The team</p><h2 id="agents-h">Twelve specialists. You just talk to one chat.</h2><p>Each BrightFront SEO agent is focused on one job. Ask your question and the right one picks it up.</p></div>
        <div class="agents">{agents}</div>
      </div>
    </section>

    <section id="how" aria-labelledby="how-h">
      <div class="wrap">
        <div class="sec-head"><p class="eyebrow">How it works</p><h2 id="how-h">From your address to a published fix in four steps.</h2></div>
        <ol class="steps">
          <li><h3>Connect your site</h3><p>Enter your website and, if you like, connect Google Search Console.</p></li>
          <li><h3>Ask in plain words</h3><p>“Why am I not showing up?” is a perfectly good question.</p></li>
          <li><h3>Get a prioritized action plan</h3><p>A short, ranked list with the exact text or setting to change.</p></li>
          <li><h3>Publish to your CMS</h3><p>Approve a change and send it to WordPress, Shopify or your editor.</p></li>
        </ol>
      </div>
    </section>

    <section class="dark" aria-labelledby="mcp-h">
      <div class="wrap two">
        <div class="sec-head"><p class="eyebrow">API &amp; MCP</p><h2 id="mcp-h">Use the same agents inside the AI tools you already use.</h2>
          <p>On Pro and Ranker you get an API key and an MCP connection, so you can ask BrightFront SEO questions from your AI assistant or code editor.</p>
          <div class="clients"><span>Claude</span><span>ChatGPT</span><span>Cursor</span><span>Any MCP client</span></div>
          <p class="fine">Your personal endpoint and key are sent to you when your access is approved.</p></div>
        <pre class="code" aria-label="Example MCP configuration">{esc('''{
  "mcpServers": {
    "brightfront-seo": {
      "url": "<your BrightFront SEO endpoint>",
      "headers": { "Authorization": "Bearer <your API key>" }
    }
  }
}''')}</pre>
      </div>
    </section>

    <section aria-labelledby="wall-h">
      <div class="wrap">
        <div class="sec-head"><p class="eyebrow">Made for owners, not marketers</p><h2 id="wall-h">The kind of thing people ask.</h2><p>Example requests that show how owners use a plain-English SEO chat. These are illustrations, not customer reviews.</p></div>
        <div class="wall">{wallh}</div>
      </div>
    </section>

    <section class="tint" id="faq" aria-labelledby="faq-h">
      <div class="wrap">
        <div class="sec-head"><p class="eyebrow">FAQ</p><h2 id="faq-h">Questions, answered.</h2></div>
        {faq_html(LANDING_FAQ)}
      </div>
    </section>

    <div class="cta-band"><div class="wrap"><div class="cta-box">
      <div><h2>More customers from Google starts with one question.</h2><p class="muted" style="margin:.8rem 0 0">Enter your website to begin.</p></div>
      <div>{url_form("url-bottom", "Analyze my site", True)}</div>
    </div></div></div>'''
    return shell("", "BrightFront SEO — An SEO Expert in Your Chat for Small Businesses",
                 "BrightFront SEO gives small businesses 12 specialist SEO agents in one plain-English chat: site audits, keywords, local SEO, competitors and articles. Free to start.",
                 body, jsonld=[APP_LD, faq_ld("", LANDING_FAQ)])

PLANS = [  # key, name, monthly, credits, members, sites, extras, popular
    ("starter", "Starter", 39, 100, 1, 1, ["All 12 specialist agents", "Site audit and action plans", "Article writing", "Publish to your CMS"], False),
    ("pro", "Pro", 59, 200, 3, 3, ["Everything in Starter", "Analytics (Search Console)", "API & MCP access"], True),
    ("ranker", "Ranker", 89, 400, 5, 10, ["Everything in Pro", "White-label reports", "Priority support"], False),
]
PRICING_FAQ = [
    ("Why will a trial need a card?", "When self-serve checkout opens, a card will be needed to start the 7-day trial. It keeps the free credits for real businesses. You won't be charged until the trial ends, and you can cancel before then. During early access we set up trials by hand and this site never asks for card details."),
    ("What is a credit?", "One message to an agent uses 1 credit. A full article uses 2 credits because it takes more work. Checking an answer or asking a follow-up is just another message."),
    ("Do unused credits roll over?", "No. Credits reset at the start of each billing month, so you always know what you have."),
    ("What happens if I run out?", "The chat pauses and shows your options: wait for next month's credits or move to a bigger plan. Nothing is charged automatically."),
    ("Which plan should I pick?", "Starter suits one owner with one website. Pro is for small teams, or anyone who wants Search Console analytics and API/MCP access. Ranker is for agencies and people looking after several sites."),
    ("Can I change plans later?", "Yes, up or down, at any time. Upgrades apply straight away; downgrades apply from your next billing date."),
    ("Is there a contract?", "No. Plans are month to month (or year to year on annual billing) and you can cancel anytime."),
    ("Can I get a refund?", "Yes. If BrightFront SEO isn't right for you, ask within 7 days of your first payment for a full refund."),
    ("How much do I save with annual billing?", "Annual billing is 20% less than paying monthly: Starter $31.20, Pro $47.20 and Ranker $71.20 per month, billed once a year."),
    ("Which payment methods will you accept?", "During early access there is nothing to pay on this site. When billing opens, we'll confirm the payment options with you before anything is charged."),
    ("Which languages does it support?", "Agents answer in English and Japanese, and can write content in either language."),
]

def pricing():
    def card(k, n, m, c, mem, sites, extras, pop):
        ann = round(m * 0.8, 2)
        badge = '<span class="badge tag ink">Most popular</span>' if pop else ""
        feats = [f"{c} credits / month", f"{mem} member{'s' if mem > 1 else ''}", f"{sites} connected site{'s' if sites > 1 else ''}"] + extras
        lis = "".join(f"<li>{esc(x)}</li>" for x in feats)
        return f'''<article class="plan{' popular' if pop else ''}" aria-labelledby="plan-{k}">{badge}
          <h3 id="plan-{k}" style="font-size:1.3rem">{n}</h3>
          <div class="price"><span data-monthly="${m}" data-annual="${ann:.2f}">${m}</span> <small>/ month</small></div>
          <p class="billed" data-billed-monthly="Billed monthly" data-billed-annual="${ann*12:.2f} billed yearly">Billed monthly</p>
          <a class="btn{' lime' if pop else ' ghost'} block" href="../start/" data-plan-link="{k}">Try {n} free</a>
          <ul>{lis}</ul>
        </article>'''
    cards = "".join(card(*p) for p in PLANS)
    body = f'''    <section class="hero" style="padding-bottom:2rem">
      <div class="wrap" style="text-align:center">
        <p class="eyebrow">Pricing</p>
        <h1>Simple plans. Pay for what you use.</h1>
        <p class="lede" style="margin:1.2rem auto 0">Every plan includes all twelve agents. Plans differ only in credits, team members and connected sites.</p>
        <div class="billing" role="group" aria-label="Billing period"><button type="button" data-cycle="monthly" aria-pressed="true">Monthly</button><button type="button" data-cycle="annual" aria-pressed="false">Annual<span class="save">−20%</span></button></div>
      </div>
      <div class="wrap">
        <div class="plans">{cards}</div>
        <p class="fine" style="text-align:center;margin-top:1.2rem">7-day trial with 30 credits · cancel anytime · 7-day money-back guarantee. Early access: trials are set up by our team and this site takes no payment.</p>
        <div class="dfy" id="done-for-you">
          <div><p class="eyebrow" style="margin:0 0 .4rem">Done for you</p><h2 style="font-size:2rem">Rather not do it yourself?</h2>
            <p class="muted" style="margin:.6rem 0 0">A person from Brightfront Studio runs the agents for you, makes the changes on your site and sends you a short monthly report. Priced to your site and goals.</p></div>
          <a class="btn" href="mailto:info@brightfrontdesign.com?subject=BrightFront%20SEO%20-%20Done%20for%20you">Talk to us</a>
        </div>
      </div>
    </section>
    <section class="tint" aria-labelledby="cred-h">
      <div class="wrap">
        <div class="sec-head"><p class="eyebrow">How credits work</p><h2 id="cred-h">One message, one credit.</h2></div>
        <div class="credits">
          <div class="credit"><b>1 credit</b>One message to any agent: a question, a check or a follow-up.</div>
          <div class="credit"><b>2 credits</b>One full article, written and ready to publish.</div>
          <div class="credit"><b>30 credits</b>Included in your 7-day trial, on the plan you choose.</div>
        </div>
      </div>
    </section>
    <section aria-labelledby="pfaq-h">
      <div class="wrap">
        <div class="sec-head"><p class="eyebrow">Pricing FAQ</p><h2 id="pfaq-h">Questions about plans and billing.</h2></div>
        {faq_html(PRICING_FAQ)}
      </div>
    </section>
    <div class="cta-band"><div class="wrap"><div class="cta-box">
      <div><h2>Start with your website.</h2><p class="muted" style="margin:.8rem 0 0">Free to start. No card needed.</p></div>
      <div>{url_form("url-pricing", "Try free", True)}</div>
    </div></div></div>'''
    offers = [{"@type": "Offer", "name": n, "price": str(m), "priceCurrency": "USD"} for _, n, m, *_ in PLANS]
    ld = dict(APP_LD, offers=offers)
    return shell("pricing/", "Pricing — BrightFront SEO (Starter $39, Pro $59, Ranker $89)",
                 "BrightFront SEO pricing: Starter $39, Pro $59 and Ranker $89 a month, or 20% less billed annually. 7-day trial with 30 credits, cancel anytime.",
                 body, jsonld=[ld, faq_ld("pricing/", PRICING_FAQ)])

FEATURE_FAQ = [
    ("Is an AI SEO tool safe for my site?", "Yes. Agents suggest and draft; nothing changes on your site until you approve it."),
    ("Will AI-written content hurt my rankings?", "Search engines care about helpful content. Quill writes from the questions your customers ask, in your voice, and you review every article before it goes live."),
    ("How is this different from a normal SEO tool?", "Normal tools give you data and leave the interpretation to you. BrightFront SEO explains what the data means for your site and gives you the exact fix."),
    ("Can I try it before paying?", "Yes. Trials include 30 credits for 7 days on the plan you choose."),
]

def feature():
    picks = AGENTS[:6]
    agents = "".join(f'<article class="agent"><div class="ico" aria-hidden="true">{i}</div><h3>{esc(n)}<span>{esc(r)}</span></h3><p>{esc(t)}</p></article>' for a, i, n, r, t in picks)
    body = f'''    <section class="hero" id="top">
      <div class="wrap hero-grid">
        <div id="try">
          <nav class="crumbs" aria-label="Breadcrumb"><a href="../../">BrightFront SEO</a> / <a href="./">AI SEO tool</a></nav>
          <p class="eyebrow">AI SEO tool</p>
          <h1>An AI SEO tool that tells you <em>what to do</em>, not just what's wrong.</h1>
          <p class="lede">BrightFront SEO reads your site and your search data, then gives you a short, ranked list of fixes with the exact text to use.</p>
          {url_form("url-feature")}
        </div>
        {HERO_CHAT}
      </div>
    </section>
    <section class="tint" aria-labelledby="why-h">
      <div class="wrap two">
        <div class="sec-head"><p class="eyebrow">Why an AI SEO tool</p><h2 id="why-h">Most SEO tools stop at the report.</h2>
          <p>They show charts and scores, and leave you to work out what they mean. An AI SEO tool can go one step further: explain the problem in plain words and write the fix.</p></div>
        <ul class="list-check">
          <li>Plain-English answers, no dashboards to learn</li><li>A ranked action list instead of a 200-item audit</li><li>Fixes written for you: titles, descriptions, schema, articles</li><li>Approve before anything goes live</li><li>Works with any public website</li>
        </ul>
      </div>
    </section>
    <section aria-labelledby="fa-h">
      <div class="wrap">
        <div class="sec-head"><p class="eyebrow">Inside the tool</p><h2 id="fa-h">Six of the twelve agents you get.</h2><p><a href="../../#agents">See all twelve agents</a>.</p></div>
        <div class="agents">{agents}</div>
      </div>
    </section>
    <section class="tint" aria-labelledby="fhow-h">
      <div class="wrap">
        <div class="sec-head"><p class="eyebrow">How it works</p><h2 id="fhow-h">Four steps.</h2></div>
        <ol class="steps">
          <li><h3>Connect your site</h3><p>Enter your website address.</p></li><li><h3>Ask in plain words</h3><p>Any question, any wording.</p></li>
          <li><h3>Get a prioritized action plan</h3><p>Ranked by impact and effort.</p></li><li><h3>Publish to your CMS</h3><p>Approve, then publish.</p></li>
        </ol>
      </div>
    </section>
    <section id="faq" aria-labelledby="ffaq-h">
      <div class="wrap"><div class="sec-head"><p class="eyebrow">FAQ</p><h2 id="ffaq-h">About AI SEO tools.</h2></div>{faq_html(FEATURE_FAQ)}</div>
    </section>
    <div class="cta-band"><div class="wrap"><div class="cta-box">
      <div><h2>Try the AI SEO tool on your site.</h2><p class="muted" style="margin:.8rem 0 0">Free to start, no card needed. <a href="../../pricing/" style="color:#fff">See pricing</a>.</p></div>
      <div>{url_form("url-feature-b", "Try free", True)}</div>
    </div></div></div>'''
    return shell("features/ai-seo-tool/", "AI SEO Tool for Small Businesses — BrightFront SEO",
                 "An AI SEO tool that explains what's holding your site back and writes the fix: titles, schema, local SEO and articles. Free to start, no card.",
                 body, jsonld=[APP_LD, faq_ld("features/ai-seo-tool/", FEATURE_FAQ)])

def ob(path, step, n, title, inner, total=6):
    bars = "".join(f"<i{' class=\"on\"' if k < n else ''}></i>" for k in range(total))
    body = f'''    <div class="ob"><div class="ob-card">
      <div class="ob-steps" aria-label="Step {n} of {total}">{bars}</div>
      <span class="demo-flag">Early-access preview · nothing is sent or charged</span>
{inner}
    </div></div>'''
    return shell(path, title + " — BrightFront SEO", "Set up BrightFront SEO for your website.", body, noindex=True, step=step)

def onboarding():
    pages = {}
    pages["start/"] = ob("start/", "reading", 1, "Getting started", '''      <h1>Welcome. Let's look at <span data-domain>your site</span>.</h1>
      <p class="muted">We're setting up your workspace. Once your account is ready, the agents will read these parts of your site:</p>
      <div class="progress" aria-hidden="true"><b></b></div>
      <ul class="checklist"><li>Homepage and main pages</li><li>Page titles and descriptions</li><li>Links between your pages</li><li>How your site looks on phones</li><li>Local business details</li></ul>
      <div class="ob-actions"><button class="btn" id="next" type="button" disabled>Continue</button></div>''')
    pages["start/site/"] = ob("start/site/", "site", 2, "Your site", '''      <h1>Here's what we'll start with.</h1>
      <div class="summary"><div><span>Website</span><b data-domain>yourshop.com</b></div><div><span>Pages to read first</span><b>Homepage + linked pages</b></div><div><span>Trial credits</span><b>30</b></div></div>
      <form id="ob-form" novalidate>
        <label for="sitemap">Sitemap address <span class="muted" style="font-weight:400">(optional)</span></label>
        <input id="sitemap" name="sitemap" type="url" inputmode="url" autocomplete="off">
        <p class="fine">If you have a sitemap, the agents find every page faster. Leave it empty if you're not sure.</p>
        <div class="ob-actions"><button class="btn" type="submit">Continue</button></div>
      </form>''')
    pages["start/positioning/"] = ob("start/positioning/", "positioning", 3, "What you sell", '''      <h1>Tell us about your business.</h1>
      <div class="chat" style="padding:0;margin:1rem 0">
        <div class="msg ai"><span class="who">Compass · Strategy</span>In one sentence: what do you sell, who is it for, and what problem does it solve for them?</div>
      </div>
      <form id="ob-form" novalidate>
        <label class="sr-only" for="pos">Your answer</label>
        <textarea id="pos" name="positioning" maxlength="400" placeholder="Gluten-free cakes for families in Austin who need safe birthday treats."></textarea>
        <p class="url-error" role="alert" aria-live="polite"></p>
        <div class="ob-actions"><button class="btn" type="submit" id="next">Continue</button></div>
      </form>''')
    pages["start/competitors/"] = ob("start/competitors/", "competitors", 4, "Competitors", '''      <h1>Who do you compete with?</h1>
      <p class="muted">Add up to three websites. Lookout, our competitor agent, will watch where they're ahead. This step is optional.</p>
      <form id="ob-form" novalidate>
        <label for="c1">Competitor 1</label><input class="comp" id="c1" type="text" inputmode="url" placeholder="competitor-one.com">
        <label for="c2">Competitor 2</label><input class="comp" id="c2" type="text" inputmode="url" placeholder="competitor-two.com">
        <label for="c3">Competitor 3</label><input class="comp" id="c3" type="text" inputmode="url" placeholder="competitor-three.com">
        <div class="ob-actions"><button class="btn" type="submit">Continue</button><button class="btn ghost" type="button" id="skip">Skip for now</button></div>
      </form>''')
    pages["start/account/"] = ob("start/account/", "account", 5, "Create your account", '''      <h1>Your setup for <span data-domain>your site</span> is ready.</h1>
      <p class="muted">Create your account to see your first action plan.</p>
      <div class="oauth">
        <button class="btn gbtn" type="button" data-auth="google"><span class="gico"><svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true"><path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 7.9 3l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z"/><path fill="#FF3D00" d="M6.3 14.7l6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.8 1.2 7.9 3l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z"/><path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.2 0-9.6-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z"/><path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C37 38.2 44 33 44 24c0-1.3-.1-2.4-.4-3.5z"/></svg></span>Continue with Google</button>
        <button class="btn ghost" type="button" data-auth="email">Continue with email</button>
      </div>
      <p class="fine" style="margin-top:1.2rem">By continuing you agree to the BrightFront SEO terms and the <a href="https://brightfrontdesign.com/privacy/">privacy policy</a>. Early-access preview: no account is created and nothing is collected.</p>''')
    plans = "".join(f'<label><span><b>{n}</b><br><span class="fine">{c} credits/month · {mem} member{"s" if mem > 1 else ""} · {s} site{"s" if s > 1 else ""}</span></span><span class="p">${m}/mo</span><input type="radio" name="plan" value="{k}"></label>' for k, n, m, c, mem, s, *_ in PLANS)
    pages["start/plan/"] = ob("start/plan/", "plan", 6, "Choose your plan", f'''      <h1>Start your 7-day trial.</h1>
      <p class="muted">Your trial includes <b>30 credits</b> on the plan you choose. Cancel anytime before day 8.</p>
      <form id="ob-form" novalidate>
        <fieldset style="border:0;padding:0;margin:0"><legend class="sr-only">Plan</legend><div class="choice">{plans}</div></fieldset>
        <div class="summary" style="margin-top:1.2rem"><div><span>Today</span><b>$0</b></div><div><span>Trial</span><b>7 days · 30 credits</b></div></div>
        <p class="fine">When self-serve checkout opens, a card will be needed to start a trial. During early access our team activates trials by hand, so there is no card form here.</p>
        <div class="ob-actions"><button class="btn" type="submit">Request access</button><a class="btn ghost" href="../../app/">Open the demo dashboard</a></div>
        <p class="fine" style="margin-top:1rem"><a href="../../pricing/">Compare plans in detail</a></p>
      </form>''')
    pages["start/request/"] = ob("start/request/", "request", 6, "Request access", '''      <h1>Request early access.</h1>
      <p class="muted">We'll set up your trial by hand and email you within one business day.</p>
      <div class="summary"><div><span>Website</span><b id="req-site">—</b></div><div><span>Plan</span><b id="req-plan">Pro</b></div><div><span>Trial</span><b>7 days · 30 credits</b></div></div>
      <form id="req-form" novalidate>
        <label for="req-name">Your name</label><input id="req-name" type="text" autocomplete="name" maxlength="80">
        <label for="req-email">Email</label><input id="req-email" type="email" autocomplete="email" maxlength="120">
        <label for="req-note">Anything we should know? <span class="muted" style="font-weight:400">(optional)</span></label><textarea id="req-note" maxlength="600"></textarea>
        <p class="url-error" role="alert" aria-live="polite"></p>
        <div class="ob-actions"><button class="btn" type="submit">Send request by email</button><a class="btn ghost" href="../../app/">Open the demo dashboard</a></div>
        <p class="fine" style="margin-top:1rem">This opens your email app with the details filled in, addressed to info@brightfrontdesign.com. Nothing is sent until you press send there.</p>
        <p id="req-done" class="summary" hidden>Thanks. If your email app didn't open, write to <a href="mailto:info@brightfrontdesign.com">info@brightfrontdesign.com</a> with your website and the plan you'd like.</p>
      </form>''')
    return pages

def app():
    agents = "".join(f'<li><button type="button" data-agent="{esc(t)}"><span>{i} {esc(n)}</span><span class="fine" style="color:#8fb3a2">{esc(r)}</span></button></li>'
                     for (a, i, n, r, _), t in zip(AGENTS[:6], ["Make me a 90-day SEO plan.", "Which keywords should I target first?", "How did my site do on Google last month?", "What is my competitor doing better?", "Check my homepage title and description.", "Which of my pages should link to each other?"]))
    body = f'''    <p class="demo-strip">Demo dashboard with sample data. Nothing you type leaves this browser and no credits are real.</p>
    <div class="app">
      <aside class="side" aria-label="Workspace">
        <a class="brand" href="../" style="color:#fff">{LOGO}<span>BrightFront SEO</span></a>
        <div><h2>Workspace</h2><ul><li><button class="active" type="button">💬 Chat</button></li><li><button type="button" data-gated="analytics">📊 Analytics <span class="lock">Pro</span></button></li><li><button type="button" data-gated="api">🔌 API &amp; MCP <span class="lock">Pro</span></button></li></ul></div>
        <div><h2>Agents</h2><ul>{agents}</ul></div>
        <div><h2>Sites</h2><ul id="sites"></ul></div>
        <div class="credit-box" aria-live="polite"><span class="fine" style="color:#b8cbbf" id="plan-name">Trial</span><div><b id="credit-n">30</b> <span style="color:#b8cbbf">credits left</span></div><div class="meter"><i id="meter" style="width:100%"></i></div>
          <a href="../pricing/" style="color:var(--lime);font-size:.9rem">Upgrade plan</a> · <button type="button" id="reset" style="all:unset;cursor:pointer;color:#b8cbbf;font-size:.85rem;text-decoration:underline">reset demo</button></div>
      </aside>
      <div class="main">
        <div class="main-head"><b>Chat</b><span class="fine">1 message = 1 credit · article = 2 credits</span></div>
        <div class="thread" id="thread" aria-live="polite">
          <div class="msg ai"><span class="who">BrightFront SEO</span>Hi! I've set up <b data-domain>your site</b> for this demo. Ask me anything about getting found on Google, or pick an agent on the left.</div>
        </div>
        <form class="composer" id="composer" novalidate>
          <label class="sr-only" for="ask">Ask BrightFront SEO</label>
          <input id="ask" type="text" placeholder="Ask anything, e.g. “What should I fix first?”" autocomplete="off" maxlength="300">
          <button class="btn" type="submit">Send · 1 credit</button>
          <button class="btn ghost" type="button" id="write">Write article · 2 credits</button>
        </form>
      </div>
    </div>
    <dialog id="gate" aria-labelledby="gate-title">
      <div class="dlg">
        <p class="eyebrow">Upgrade</p>
        <h2 id="gate-title">Upgrade to continue</h2>
        <p class="muted" id="gate-text"></p>
        <div class="ob-actions"><a class="btn" href="../pricing/">See plans</a><a class="btn ghost" href="../start/request/">Request access</a><button class="btn ghost" type="button" data-close>Not now</button></div>
      </div>
    </dialog>'''
    return shell("app/", "Dashboard (demo) — BrightFront SEO", "BrightFront SEO demo dashboard.", body, noindex=True, step="app", header=False)

def write(path, text):
    p = os.path.join(ROOT, path, "index.html")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(text)
    print("wrote", os.path.relpath(p, ROOT))

write("", landing())
write("pricing/", pricing())
write("features/ai-seo-tool/", feature())
for k, v in onboarding().items(): write(k, v)
write("app/", app())
open(os.path.join(ROOT, "robots.txt"), "w").write("User-agent: *\nDisallow: /start/\nDisallow: /app/\n\nSitemap: https://seo.brightfrontdesign.com/sitemap.xml\n")
urls = ["", "pricing/", "features/ai-seo-tool/"]
open(os.path.join(ROOT, "sitemap.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    "".join(f"  <url><loc>{BASE}{u}</loc><lastmod>2026-11-30</lastmod></url>\n" for u in urls) + "</urlset>\n")
open(os.path.join(ROOT, "_headers"), "w").write("""# Used when seo/ is the root of its own Cloudflare Pages project (seo.brightfrontdesign.com).
/start/*
  X-Robots-Tag: noindex, nofollow
/app/*
  X-Robots-Tag: noindex, nofollow
/assets/*
  Cache-Control: public, max-age=2592000
""")
print("done")
