# lazylorislabs.com

Static site, served by GitHub Pages from this folder.

- `python build.py` writes the home page, the scrollX page, the Impressum, one page per product, `sitemap.xml` and `robots.txt` from `src/`. `src/works.json` lists the tools on the home page; in order and grouped by `for`; an entry with `href` is out and links there, every other one says "not yet released". When a tool comes out, give it an `href`. Every tool has an anchor (`/#fuzzify`). It also measures the empty white in each picture, so that text lines up with the object shown.
- Product pages (`/motion-doctor/` and so on): text, price and pictures are edited on Gumroad. `python tools/gumroad.py [SLUG]` copies them into `src/products/` and `SLUG/media/`; then run `build.py`. `src/seo.json` holds what Gumroad does not have: page title, description for search results, the line under the name, related tools and one alt text per picture, in Gumroad's order. `src/how/SLUG.html` is an optional how-to section. After a price change on Gumroad, run both. The `site/index.html` files in the plugin folders are the old forwarding pages; do not copy them here.
- A new product: an entry in `src/seo.json`, `SLUG/share.jpg` (1280 x 640), `SLUG/guide.pdf`, then both commands, then its `href` in `src/works.json`.
- `google1bd6fc9ff1957b38.html` proves to Google Search Console that the site is mine; it has to stay.
- The Impressum has its own page, `/impressum/` (not indexed); every footer and the privacy pages link to it.
- `brand/trace.py` turns `brand/loris.png` into the vector loris with separate eyelids (`brand/loris.json`).
- `tools/studio.py` renders one object per Blender tool, always cut out on a transparent ground, never with a background of its own; `tools/pictures.py` turns renders and store pictures into `img/`.
- `scrollx/privacy.html`, `snaptex/privacy.html` and the `buy/` pages are written by hand. The extensions link to them, so their addresses stay.
- The cart is Gumroad's. "Cart" in `src/nav.html` (`build.py` copies the menu into the `privacy.html` files) opens https://gumroad.com/checkout; "Add Pro to cart" is the product's Gumroad address with `?wanted=true`, which puts it into that cart.
- After a change in `site.css` or the demo video, run `python build.py`: it puts a new version number behind their addresses in the pages.
- The demo video is recorded by `../scrollX/tools/demo_video.py`; `python tools/pictures.py EMPTY_FOLDER` then makes the web copy and its still picture.
- The site follows the light or dark setting of the system until the visitor clicks the symbol in the menu (`theme.js`, kept in `localStorage`); the colours are the variables at the top of `site.css`. A picture of a dark object has a light twin, `img/NAME-dark.webp` (`tools/studio.py ... --dark 1`), which `build.py` adds by itself.
