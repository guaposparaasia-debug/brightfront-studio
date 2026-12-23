// Checks AI After 50 posts before they ship. Run: node scripts/check-ai-posts.mjs [slug ...]
// Fails if a post published from 2026-12-18 on has fewer than 2 prose internal links to other AI After 50 posts,
// if the byline is missing the middot before the reading time, or if the
// favicon data URI contains a raw space.
// Also fails if any blog or AI After 50 page, or blog post source, has a visible photo caption.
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
if (bad) { console.error(`${bad} check(s) failed`); process.exit(1); }
console.log("AI After 50 posts OK");
