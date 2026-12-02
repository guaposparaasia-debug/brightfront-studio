# BrightFront SEO site (`seo/`)

Standalone marketing + demo site for BrightFront SEO, meant to be served at
**https://seo.brightfrontdesign.com**.

- Source: `scripts/build-seo-site.py` writes every page in `seo/`. Edit the script, then run
  `python3 scripts/build-seo-site.py .` from the repo root. Styles and behaviour are hand-written in
  `seo/assets/seo.css` and `seo/assets/seo.js`.
- All internal links are relative, so the folder works both as the root of its own Cloudflare Pages
  project and as `brightfrontdesign.com/seo/` (interim copy, kept `noindex` by the root `_headers`).
- `seo/_headers`, `seo/robots.txt` and `seo/sitemap.xml` only apply when `seo/` is the project root.

## Connecting seo.brightfrontdesign.com (Cloudflare dashboard)

- 2026-12-02: because the subdomain is not connected yet, the canonical (plus og:url and JSON-LD url) of the
  indexable pages `/seo/`, `/seo/pricing/` and `/seo/features/ai-seo-tool/` was switched to
  `https://brightfrontdesign.com/seo/...`, and those three URLs were added to the root `sitemap.xml`.
  Switch them back to `https://seo.brightfrontdesign.com/...` (and remove them from the root sitemap)
  if/when the subdomain is connected. Note: `scripts/build-seo-site.py` still writes the subdomain URLs,
  so a rebuild would revert this change until the generator's `BASE` is updated.

1. Workers & Pages → Create → Pages → Connect to Git → `guaposparaasia-debug/brightfront-studio`.
2. Production branch `main`; Framework preset: None; Build command: (empty);
   Build output directory: `seo`.
3. After the first deploy: the new project → Custom domains → Set up a domain →
   `seo.brightfrontdesign.com`. Cloudflare adds the DNS record because the zone is on the same account.

## Demo boundaries

- Onboarding and dashboard are a front-end demo. No account is created, nothing is sent to a server,
  no payment is taken. "Request access" opens the visitor's email app addressed to
  info@brightfrontdesign.com. Demo state lives in the visitor's own browser (`localStorage`).
- Results cards and the "example requests" wall are labelled as illustrative examples, not customer
  results or reviews.

## Photos

None yet. The pages use HTML/CSS product mock-ups instead. Requirements for adding photos: real
photos only (no AI images), not already used on brightfrontdesign.com (all current site, blog and
resources photos are from Pexels; see `photoCredit` in `scripts/blog-posts/`), and record the
source URL/ID of each one here.
