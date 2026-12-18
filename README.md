# brightfront-studio
Brightfront Studio — websites for small businesses

## Travel pages: search indexing

There is no generator for `/travel/` pages; each one is hand-built HTML. Every individual country planner and phrase page uses `<meta name="robots" content="noindex,follow">` and is left out of `sitemap.xml`. Only `/travel/` and `/travel/everything-bundle/` are indexable. When you copy an existing travel page to make a new one, keep that meta tag and do not add the URL to the sitemap.
