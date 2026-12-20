# lazylorislabs.com

Static site, served by GitHub Pages from this folder.

- `python build.py` writes `index.html`, `scrollx/index.html` and `impressum/index.html` from `src/`. `src/works.json` lists the tools on the home page; in order and grouped by `for`; an entry with `href` is out and links there, every other one says "not yet released". When a tool comes out, give it an `href`. Every tool has an anchor (`/#fuzzify`). It also measures the empty white in each picture, so that text lines up with the object shown.
- The Impressum has its own page, `/impressum/` (not indexed); every footer and the privacy pages link to it.
- `brand/trace.py` turns `brand/loris.png` into the vector loris with separate eyelids (`brand/loris.json`).
- `tools/studio.py` renders one object per Blender tool, always cut out on a transparent ground, never with a background of its own; `tools/pictures.py` turns renders and store pictures into `img/`.
- `scrollx/privacy.html`, `snaptex/privacy.html` and the `buy/` pages are written by hand. The extensions link to them, so their addresses stay.
- The cart is Gumroad's. "Cart" in `src/nav.html` (`build.py` copies the menu into the `privacy.html` files) opens https://gumroad.com/checkout; "Add Pro to cart" is the product's Gumroad address with `?wanted=true`, which puts it into that cart.
- After a change in `site.css` or the demo video, run `python build.py`: it puts a new version number behind their addresses in the pages.
- The demo video is recorded by `../scrollX/tools/demo_video.py`; `python tools/pictures.py EMPTY_FOLDER` then makes the web copy and its still picture.
- The site follows the light or dark setting of the system until the visitor clicks the symbol in the menu (`theme.js`, kept in `localStorage`); the colours are the variables at the top of `site.css`. A picture of a dark object has a light twin, `img/NAME-dark.webp` (`tools/studio.py ... --dark 1`), which `build.py` adds by itself.
