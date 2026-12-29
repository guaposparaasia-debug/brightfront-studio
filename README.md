# brightfront-studio
Brightfront Studio — websites for small businesses

## Travel pages: search indexing

There is no generator for `/travel/` pages; each one is hand-built HTML. `/travel/` and every product page are indexable and listed in `sitemap.xml`. When you copy an existing travel page to make a new one, add its URL to the sitemap and to the hub.

## AI After 50 pre-publish check

Run `node scripts/check-ai-posts.mjs` before shipping any AI After 50 post. It fails if a post has fewer than 2 in-body links to other AI After 50 posts, if the byline is missing the "·" before the reading time, or if the favicon has a raw space.
