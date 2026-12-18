# brightfront-studio
Brightfront Studio — websites for small businesses

## Travel pages: search indexing

There is no generator for `/travel/` pages; each one is hand-built HTML. Every individual country planner and phrase page uses `<meta name="robots" content="noindex,follow">` and is left out of `sitemap.xml`. Only `/travel/` and `/travel/everything-bundle/` are indexable. When you copy an existing travel page to make a new one, keep that meta tag and do not add the URL to the sitemap.

## AI After 50 pre-publish check

Run `node scripts/check-ai-posts.mjs` before shipping any AI After 50 post. It fails if a post has fewer than 2 in-body links to other AI After 50 posts, if the byline is missing the "·" before the reading time, or if the favicon has a raw space.
