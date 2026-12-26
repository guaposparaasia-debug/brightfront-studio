// Checks AI After 50 posts before they ship. Run: node scripts/check-ai-posts.mjs [slug ...]
// Fails if a post published from 2026-12-18 on has fewer than 2 prose internal links to other AI After 50 posts,
// if the byline is missing the middot before the reading time, or if the
// favicon data URI contains a raw space.
// Also fails if any blog or AI After 50 page, or blog post source, has a visible photo caption,
// or if any post on either blog has a search title (<title>) over 75 characters or a meta description over 160.
// The on-page H1 can stay long; only the <title>/og:title (Second Act: the front-matter "title") must be short.
import { readdirSync, readFileSync, existsSync } from "node:fs";
const root = new URL("../ai/", import.meta.url).pathname;
const args = process.argv.slice(2);
const slugs = args.length ? args : readdirSync(root).filter((d) => existsSync(`${root}${d}/index.html`) && d !== "about");
let bad = 0;
for (const slug of slugs) {
  const html = readFileSync(`${root}${slug}/index.html`, "utf8");
  if (!html.includes('class="byline"')) continue; // not a post
  const errs = [];
  const article = (html.match(/<article[\s\S]*?<\/article>/) || [html])[0];
  // In-body = prose only: no toc, author box, CTA, "Keep reading" list or FAQ, so those boxes cannot hide a link-less post.
  const body = article.replace(/<nav class="toc"[\s\S]*?<\/nav>/, "").replace(/<aside class="author-box"[\s\S]*?<\/aside>/, "").replace(/<section class="(cta|related)"[\s\S]*?<\/section>/g, "").replace(/<div class="faq">[\s\S]*?<\/div>/, "");
  const links = new Set([...body.matchAll(/<a href="\/([a-z0-9-]+)\/"/g)].map((m) => m[1]).filter((s) => s !== slug && s !== "about" && existsSync(`${root}${s}/index.html`)));
  const published = (html.match(/"datePublished": ?"([\d-]+)"/) || [])[1] || "";
  if (published >= "2026-12-18" && links.size < 2) errs.push(`needs at least 2 in-body (prose) links to other AI After 50 posts, not counting CTA/Keep reading/FAQ (found ${links.size})`);
  if (!/<\/time> · \d+ min read<\/span>/.test(html)) errs.push('byline must read "Published <date> · N min read" (one span, plain spaces on both sides of the middot)');
  const icon = html.match(/<link rel="icon" href="(data:[^"]*)"/);
  if (icon && icon[1].includes(" ")) errs.push("favicon data URI has an unencoded space (use %20)");
  if (errs.length) { bad++; console.error(`${slug}:\n  - ${errs.join("\n  - ")}`); }
}
// Owner rule: no visible photo captions on either blog (alt text stays). Always checks every page.
const repo = new URL("../", import.meta.url).pathname;
for (const dir of ["ai", "blog", "scripts/blog-posts"]) {
  for (const f of readdirSync(repo + dir, { recursive: true })) {
    if (!f.endsWith(".html") || !/<figcaption\b/i.test(readFileSync(`${repo}${dir}/${f}`, "utf8"))) continue;
    bad++;
    console.error(`${dir}/${f}:\n  - remove the photo caption (<figcaption>); keep the alt text`);
  }
}
// SEO: Google cuts search titles at about 60 characters and descriptions at about 155, so keep both short on every post.
const decode = (s) => s.replace(/&amp;/g, "&").replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">");
for (const dir of ["ai", "blog"]) {
  for (const slug of readdirSync(repo + dir)) {
    const f = `${repo}${dir}/${slug}/index.html`;
    if (!existsSync(f)) continue;
    const html = readFileSync(f, "utf8");
    if (!html.includes('class="byline"')) continue; // not a post
    const t = decode((html.match(/<title>([\s\S]*?)<\/title>/) || [, ""])[1]);
    const d = decode((html.match(/<meta name="description" content="([^"]*)"/) || [, ""])[1]);
    const errs = [];
    if (t.length > 75) errs.push(`search title is ${t.length} characters; keep <title> and og:title at 75 or less (aim for about 60). The H1 can stay long.${dir === "blog" ? ' For Second Act, shorten "title" in scripts/blog-posts/' + slug + '.html and rebuild.' : ""}`);
    if (d.length > 160) errs.push(`meta description is ${d.length} characters; keep it (and og/JSON-LD description) at 160 or less`);
    if (errs.length) { bad++; console.error(`${dir}/${slug}:\n  - ${errs.join("\n  - ")}`); }
  }
}
if (bad) { console.error(`${bad} check(s) failed`); process.exit(1); }
console.log("AI After 50 posts OK");
