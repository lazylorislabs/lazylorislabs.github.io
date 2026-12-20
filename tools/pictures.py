"""Turn the renders of tools/studio.py and the product screenshots into the pictures in img/.

    python tools/pictures.py RENDER_FOLDER [--renders-only]

Cut-outs are trimmed to the object and its shadow; the shadow fades to nothing at the edge of the picture. NAME-dark is the picture for the dark
page, cut like NAME.
skin.png and bones.png are the subjects animals and bones of tools/studio.py; they become one picture.
"""
import subprocess
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT.parent / "scrollX/store"
OUT = ROOT / "img"
LONG = 1600
FADE = 0.10
CUT = 0.02
SPLIT = 50  # percent of the width
PALE = 0.3
POSTER = "0"  # seconds into the demo: its first picture, so nothing jumps when it starts by itself


def cutout(src, dst, box=None):
    a = np.asarray(Image.open(src).convert("RGBA")).astype(float)
    h, w = a.shape[:2]
    grey = a[..., :3] @ (0.2126, 0.7152, 0.0722)
    alpha = a[..., 3] / 255
    ramp = lambda n, f: np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / (f * n), 0, 1)
    edge = np.minimum.outer(ramp(h, FADE), ramp(w, FADE))
    edge = edge * edge * (3 - 2 * edge)
    solid = alpha > 0.97
    alpha = np.clip((alpha - 0.015) / 0.985, 0, 1) * np.where(solid & (grey > 1), 1, edge)
    ys, xs = np.nonzero(alpha > CUT)
    box = box or (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    alpha = np.clip((alpha - CUT) / (1 - CUT), 0, 1)
    im = Image.fromarray(np.dstack([grey, grey, grey, alpha * 255]).round().astype("uint8")).crop(box)
    im.thumbnail((LONG, LONG), Image.LANCZOS)
    im.save(dst, quality=86, method=6)
    print(dst.name, im.size, dst.stat().st_size)
    return box


def rigged(folder, end):
    """The animals, with the left half pale under its skeletons."""
    skin, bones = (Image.open(folder / name).convert("RGBA") for name in ("skin.png", f"bones{end}.png"))
    a = np.asarray(skin).astype(float)
    half = a.shape[1] * SPLIT // 100
    a[:, :half, 3] *= PALE
    sheet = Image.fromarray(a.round().astype("uint8"))
    sheet.alpha_composite(bones.crop((0, 0, half, bones.height)))
    sheet.save(folder / f"f_animals{end}.png")


OUT.mkdir(exist_ok=True)
args = argparse.ArgumentParser(description=__doc__)
args.add_argument("folder", type=Path)
args.add_argument("--renders-only", action="store_true", help="Convert Blender renders only")
options = args.parse_args()
for end in ("", "-dark"):
    if (options.folder / f"bones{end}.png").exists():
        rigged(options.folder, end)
for path in sorted(options.folder.glob("f_*.png")):
    if path.stem.endswith("-dark"):
        continue
    box = cutout(path, OUT / f"{path.stem[2:]}.webp")
    dark = path.with_stem(path.stem + "-dark")
    if dark.exists():
        cutout(dark, OUT / f"{dark.stem[2:]}.webp", box)
if options.renders_only:
    raise SystemExit(0)
Image.open(STORE / "tiles/player.png").convert("RGB").save(OUT / "scrollx.webp", quality=88, method=6)
if not (OUT / "scrollx.mp4").exists() or (OUT / "scrollx.mp4").stat().st_mtime < (STORE / "demo.mp4").stat().st_mtime:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", STORE / "demo.mp4", "-c:v", "libx264", "-crf", "25", "-preset", "slow",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT / "scrollx.mp4"], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", POSTER, "-i", STORE / "demo.mp4", "-frames:v", "1", OUT / "scrollx-poster.webp"], check=True)
