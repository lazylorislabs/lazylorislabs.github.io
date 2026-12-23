"""Copy the products from the Gumroad shop into src/products/ and their pictures into SLUG/media/.

    python tools/gumroad.py            every product in src/seo.json
    python tools/gumroad.py magnets    only this one

Gumroad is where texts, prices and pictures are edited. This reads the public product pages and writes src/products/SLUG.json (name, price, summary, description, media). Files whose Gumroad address has not changed are kept. Needs ffmpeg for the videos. Run build.py afterwards.
"""
import html
import io
import json
import re
import subprocess
import sys
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SHOP = "https://lazylorislabs.gumroad.com/l/"
WIDTH = 1280


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=60) as answer:
        return answer.read()


def product(slug):
    page = fetch(SHOP + slug).decode("utf-8")
    found = re.search(r'data-page="([^"]+)"', page)
    if found:
        data = json.loads(html.unescape(found[1]))["props"]
        if "product" in data:
            return data["product"]
    for block in re.findall(r'data-component-name="\w+"[^>]*>(.*?)</script>', page, re.S):
        data = json.loads(block)
        if "product" in data:
            return data["product"]
    raise SystemExit(f"{slug}: no product data on the Gumroad page")


def tidy(description):
    """The description with links on this site relative and Gumroad's link attributes removed."""
    description = re.sub(r' (?:target|rel)="[^"]*"', "", description)
    description = description.replace('href="https://lazylorislabs.com/', 'href="/')
    return re.sub(r"<li>\s+", "<li>", description).strip()


def picture(data, out):
    im = Image.open(io.BytesIO(data)).convert("RGB")
    im.thumbnail((WIDTH, WIDTH))
    im.save(out, "WEBP", quality=82, method=6)
    return im.size


def video(data, out):
    with tempfile.TemporaryDirectory() as folder:
        source, still = Path(folder, "in"), Path(folder, "still.png")
        source.write_bytes(data)
        quiet = ["ffmpeg", "-v", "error", "-y", "-i", str(source)]
        subprocess.run(quiet + ["-an", "-vf", f"scale='min({WIDTH},iw)':-2", "-c:v", "libx264", "-crf", "25", "-preset", "slow",
                                "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out), "-frames:v", "1", str(still)], check=True)
        return picture(still.read_bytes(), out.with_suffix(".webp"))


def copy(slug):
    data = product(slug)
    target = ROOT / f"src/products/{slug}.json"
    before = json.loads(target.read_text(encoding="utf-8")) if target.exists() else {"media": []}
    known = {m["id"]: m for m in before["media"]}
    folder = ROOT / slug / "media"
    folder.mkdir(parents=True, exist_ok=True)
    media = []
    for cover in data["covers"]:
        moving = cover["type"] == "video"
        name = f'{cover["id"][:8]}.{"mp4" if moving else "webp"}'
        old = known.get(cover["id"])
        if old and (folder / name).exists():
            media.append(old)
            continue
        size = (video if moving else picture)(fetch(cover["original_url"]), folder / name)
        media.append({"id": cover["id"], "file": name, "video": moving, "width": size[0], "height": size[1]})
    kept = {m["file"] for m in media} | {Path(m["file"]).with_suffix(".webp").name for m in media if m["video"]}
    for stale in folder.iterdir():
        if stale.name not in kept:
            stale.unlink()
    result = {"name": data["name"], "price": data["price_cents"] / 100, "currency": data["currency_code"].upper(),
              "summary": data["summary"], "description": tidy(data["description_html"]), "media": media}
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return f'{slug}: {result["price"]} {result["currency"]}, {len(media)} pictures and videos'


if __name__ == "__main__":
    slugs = sys.argv[1:] or list(json.loads((ROOT / "src/seo.json").read_text(encoding="utf-8")))
    with ThreadPoolExecutor(4) as pool:
        for line in pool.map(copy, slugs):
            print(line)
