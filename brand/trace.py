"""Trace brand/loris.png into brand/loris.json: SVG paths for the body, the eyes and the eyelids.

    pip install potracer numpy pillow scipy
    python brand/trace.py

The drawing is cut at the top of the head, so TOP rows of background are added above it and the
missing arc of the skull is closed. It is also cut below the chin, where TAIL rows let the strokes run out.
"""
import json
from pathlib import Path

import numpy as np
import potrace
from PIL import Image, ImageDraw, ImageOps
from scipy.ndimage import gaussian_filter

HERE = Path(__file__).resolve().parent
TOP = 60
TAIL = 40
EYES = {"left": (405, 366, 562, 556), "right": (687, 346, 842, 541)}
LID = {"left": 391, "right": 371}
TUFT = [(728, 154.6), (744, 149.6), (762, 147.0), (780, 146.8)]

art = Image.open(HERE / "loris.png").convert("L")
W, H = art.size
canvas = Image.new("L", (W, H + TOP), 0)
canvas.paste(art, (0, TOP))
row = np.asarray(art)[1] > 128
runs = np.flatnonzero(row)
x0, x1 = int(runs.min()), int(runs.max())
draw = ImageDraw.Draw(canvas)
half, rise = (x1 - x0) / 2, 30
radius = (half * half + rise * rise) / (2 * rise)
cx = (x0 + x1) / 2
draw.pieslice([cx - radius, TOP - rise, cx + radius, TOP - rise + 2 * radius], 0, 0)
arc = [(x, TOP + 2 - rise * (1 - ((x - cx) / half) ** 2)) for x in np.linspace(x0, x1, 200)]
draw.polygon(arc + [(x1, TOP + 3), (x0, TOP + 3)], fill=255)
last = np.asarray(art)[H - 6] < 128
canvas = ImageOps.expand(canvas, (0, 0, 0, TAIL), 0)
draw = ImageDraw.Draw(canvas)
inside = np.flatnonzero(~last)
span = lambda y: (lambda q: (int(q.min()), int(q.max())))(np.flatnonzero(np.asarray(art)[y] > 128))
(l0, r0), (l1, r1) = span(H - 90), span(H - 6)
k = (TAIL + 6) / 84
draw.polygon([(l1, H + TOP - 6), (r1, H + TOP - 6), (r1 + (r1 - r0) * k, H + TOP + TAIL), (l1 + (l1 - l0) * k, H + TOP + TAIL)], fill=255)
edges = np.flatnonzero(np.diff(np.r_[False, last[inside.min():inside.max()], False])) + int(inside.min())
for a, b in zip(edges[::2], edges[1::2]):
    draw.polygon([(a, H + TOP - 7), (b, H + TOP - 7), ((a + b) / 2, H + TOP + TAIL - 12)], fill=0)
H += TAIL
grey = np.asarray(canvas).astype(float)
# the lowest tuft on the left starts with a square step in the drawing; this curve leads the fur into its tip
bend = np.poly1d(np.polyfit(*zip(*TUFT), 3))
for y in range(TUFT[0][0], TUFT[-1][0] + 1):
    edge = np.clip(np.arange(W) + 0.5 - bend(y), 0, 1) * 255
    grey[y + TOP] = np.minimum(grey[y + TOP], edge)


def trace(a, turd=12):
    """SVG path data of the light areas, traced at twice the size of the drawing."""
    big = np.asarray(Image.fromarray(a.astype(np.uint8)).resize((a.shape[1] * 2, a.shape[0] * 2), Image.LANCZOS))
    light = gaussian_filter(big.astype(float), 1.0) > 128
    out = []
    p = lambda q: f"{q.x / 2:.1f} {q.y / 2 - TOP:.1f}"
    for curve in potrace.Bitmap(~light).trace(turdsize=turd, alphamax=1.0, opttolerance=0.4):
        d = [f"M{p(curve.start_point)}"]
        for s in curve.segments:
            d.append(f"L{p(s.c)}L{p(s.end_point)}" if s.is_corner else f"C{p(s.c1)} {p(s.c2)} {p(s.end_point)}")
        out.append("".join(d) + "Z")
    return "".join(out)


body = grey.copy()
parts = {"width": W, "height": H, "top": TOP, "eyes": {}}
for name, (l, t, r, b) in EYES.items():
    only = np.zeros_like(grey)
    only[t + TOP:b + TOP, l:r] = grey[t + TOP:b + TOP, l:r]
    body[t + TOP:b + TOP, l:r] = 0
    lid, ball = only.copy(), only.copy()
    xs = np.arange(W)
    # the lid line rises slightly to the right; this splits it from the eyeball below
    cut = (LID[name] + TOP) - 0.055 * (xs - (l + r) / 2)
    ys = np.arange(H + TOP)[:, None]
    lid[ys > cut[None, :]] = 0
    ball[ys <= cut[None, :]] = 0
    y, x = np.nonzero(ball > 128)
    l, r, top, bottom = int(x.min()) - 4, int(x.max()) + 4, LID[name], int(y.max()) - TOP + 3
    slope = 0.055 * (r - l) / 2
    shade = f"M{l} {top - 4 + slope:.1f}L{r} {top - 4 - slope:.1f}L{r} {bottom - slope:.1f}L{l} {bottom + slope:.1f}Z"
    parts["eyes"][name] = {"lid": trace(lid), "ball": trace(ball), "shade": shade, "top": top, "drop": bottom - top}
parts["body"] = trace(body)
(HERE / "loris.json").write_text(json.dumps(parts))
print({k: len(v) if isinstance(v, str) else v if isinstance(v, int) else "" for k, v in parts.items()})
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {-TOP} {W} {H + TOP}"><rect y="{-TOP}" width="{W}" height="{H + TOP}" fill="#171516"/>'
       f'<g fill="#fff" fill-rule="evenodd"><path d="{parts["body"]}"/>'
       + "".join(f'<path fill="#7cf" d="{e["ball"]}"/><path fill="#f66" d="{e["lid"]}"/>' for e in parts["eyes"].values()) + "</g></svg>")
(HERE / "trace-check.svg").write_text(svg)
