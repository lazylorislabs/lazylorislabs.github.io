"""Build the site from src/ into the folder GitHub Pages serves.

    python build.py

src/works.json lists what the home page shows, in order, grouped by "for"; an entry with "href" is out, the others are not yet released. Each entry in PAGES is one page.
"""
import hashlib
import html
import json
import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"

PAGES = [
    dict(src="home", out="index.html", path="/", kind="home", theme="#171516", theme_dark="#0c0b0c", title="Lazy Loris Labs",
         description="Tools for Blender, and scrollX and SnapTeX for Chrome."),
    dict(src="scrollx", out="scrollx/index.html", path="/scrollx/", kind="plain", theme="#ffffff", theme_dark="#2a2728",
         title="scrollX: full-screen video player for X",
         description="Plays the videos in your X feed full screen."),
    dict(src="impressum", out="impressum/index.html", path="/impressum/", kind="plain", theme="#ffffff", theme_dark="#2a2728",
         title="Impressum: Lazy Loris Labs", description="Impressum of Lazy Loris Labs.", noindex=True),
]
# Pages written by hand, and whether their menu has the Gumroad cart.
HANDWRITTEN = {"scrollx/privacy.html": True, "snaptex/privacy.html": True, "chess-battle/privacy.html": False}
INK = 232


def fill(template, values):
    for key, value in values.items():
        template = template.replace("{{" + key + "}}", value)
    return template


def loris():
    """The drawing as inline SVG. Each eyelid is a black shade that unrolls over the eye behind the lid line."""
    art = json.loads((ROOT / "brand/loris.json").read_text())
    eyes = "".join(
        f'<path d="{eye["ball"]}"/><path class="shade" style="transform-origin:0 {eye["top"]}px" d="{eye["shade"]}"/>'
        f'<path class="lid" style="--drop:{eye["drop"]}px" d="{eye["lid"]}"/>' for eye in art["eyes"].values())
    box = f'0 {-art["top"]} {art["width"]} {art["height"] + art["top"]}'
    awake = (f'<svg class="loris" viewBox="{box}" role="img" aria-label="A slow loris looking at you, half asleep">'
             f'<defs><g id="loris-body"><path fill-rule="evenodd" d="{art["body"]}"/></g></defs>'
             f'<use href="#loris-body"/><g class="awake">{eyes}</g></svg>')
    asleep = (f'<div class="den night" aria-hidden="true"><svg class="loris" viewBox="{box}"><use href="#loris-body"/>'
              f'<g class="asleep">{eyes}</g></svg></div>')
    return awake, asleep


def picture(name, alt, eager):
    """The picture, moved so that the object it shows, not the empty white around it, sits on the column's edges.

    NAME-dark.webp, if there is one, is shown on the dark page. --l and --b are the white left of and below everything darker than INK, in percent of the picture's width.
    """
    im = Image.open(ROOT / f"img/{name}.webp").convert("RGBA")
    w, h = im.size
    flat = Image.new("RGBA", im.size, "white")
    flat.alpha_composite(im)
    left, _, _, bottom = flat.convert("L").point(lambda v: 255 * (v < INK)).getbbox()
    inset = "".join(f"--{key}:{100 * px / w:.2f};" for key, px in (("l", left), ("b", h - bottom)) if px)
    style = f' style="{inset}"' if inset else ""
    load = "" if eager else ' loading="lazy"'
    image = f'<img src="/img/{name}.webp" width="{w}" height="{h}" alt="{html.escape(alt)}"{style}{load}>'
    if not (ROOT / f"img/{name}-dark.webp").exists():
        return image
    return f'<picture><source srcset="/img/{name}-dark.webp" media="(prefers-color-scheme: dark)">{image}</picture>'


def stamp(page):
    """The page with the addresses of the style sheet, the script, the pictures and the demo video carrying a hash of their content, so browsers fetch them again after a change."""
    def versioned(found):
        version = hashlib.sha256((ROOT / found[1].lstrip("/")).read_bytes()).hexdigest()[:8]
        return f'"{found[1]}?v={version}"'
    return re.sub(r'"(/site\.css|/theme\.js|/img/[\w-]+\.(?:mp4|webp))(?:\?v=\w+)?"', versioned, page)


def formula():
    svg = (SRC / "formula.svg").read_text()
    svg = svg[svg.index("<svg"):].replace("<svg ", '<svg role="img" aria-label="Parseval\'s theorem, selected with SnapTeX" ', 1)
    svg = svg.replace("rgb(0%, 0%, 0%)", "currentColor")
    code = r"\int_{-\infty}^{\infty} |f(t)|^2\,dt = \frac{1}{2\pi}\int_{-\infty}^{\infty} |F(\omega)|^2\,d\omega"
    return f'<div class="snip"><div class="box">{svg}</div><code>{html.escape(code)}</code></div>'


def tool_index(items):
    """The row above the Blender tools: their index."""
    links = "".join(f'<li><a href="#{item["slug"]}">{html.escape(item["name"])}</a></li>' for item in items)
    return (f'<div class="shelf"><details class="tool-index"><summary>Blender tools</summary>'
            f'<nav aria-label="Blender tools"><ul>{links}</ul></nav></details></div>')


def ratio(item):
    """The picture's width over its height, for the height limit of wide pictures in site.css."""
    if "image" not in item:
        return ""
    w, h = Image.open(ROOT / f'img/{item["image"]}.webp').size
    return f' style="--ratio:{w / h:.3f}"'


def work(item, eager):
    art = formula() if item.get("figure") == "formula" else picture(item["image"], item["alt"], eager)
    name = html.escape(item["name"])
    notes = [f'For {item["for"]}'] * (item["for"] != "Blender") + ["not yet released"] * ("href" not in item)
    line = ", ".join(notes)
    status = f'<p class="status">{line[0].upper()}{line[1:]}</p>' if line else ""
    more = f'<span class="product-link">View {name} <span aria-hidden="true">→</span></span>' if "href" in item else ""
    content = (f'<div class="art"{ratio(item)}>{art}</div><div class="caption"><div><h2>{name}</h2>'
               f'<p>{html.escape(item["text"])}</p>{status}{more}</div></div>')
    if "href" in item:
        content = f'<a class="product" href="{item["href"]}" aria-label="View {name}">{content}</a>'
    return f'<article id="{item["slug"]}" class="{item["size"]} {item["slug"]}">{content}</article>'


def main():
    awake, asleep = loris()
    works = json.loads((SRC / "works.json").read_text(encoding="utf-8"))
    parts = {"loris": awake, "asleep": asleep, "nav": (SRC / "nav.html").read_text(encoding="utf-8").strip()}
    for group in ("Blender", "Chrome"):
        items = [w for w in works if w["for"] == group]
        parts[group.lower()] = "\n  ".join(work(w, w is works[0]) for w in items)
        if group == "Blender":
            parts["shelf"] = tool_index(items)
    shell = (SRC / "shell.html").read_text(encoding="utf-8")
    for page in PAGES:
        body = fill((SRC / f'pages/{page["src"]}.html').read_text(encoding="utf-8"), parts)
        meta = {k: html.escape(v) for k, v in page.items() if isinstance(v, str)}
        robots = '<meta name="robots" content="noindex">\n' if page.get("noindex") else ""
        out = ROOT / page["out"]
        out.parent.mkdir(exist_ok=True)
        out.write_text(stamp(fill(shell, meta | {"robots": robots, "body": body.strip()})), encoding="utf-8", newline="\n")
        print(page["out"], out.stat().st_size)
    for name, cart in HANDWRITTEN.items():
        nav = parts["nav"] if cart else re.sub(r'<a [^>]*>Cart</a>', "", parts["nav"])
        page = ROOT / name
        text = re.sub(r'<nav aria-label="Main">.*?</nav>', lambda _: nav, page.read_text(encoding="utf-8"), flags=re.S)
        page.write_text(stamp(text), encoding="utf-8", newline="\n")


main()
