"""Cut the site icons and the avatar from brand/loris.png."""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
art = Image.open(ROOT / "brand/loris.png").convert("RGB")
H = art.height
FACE = (615 - H // 2, 0, 615 - H // 2 + H, H)
MASK = (285, 130, 965, 810)

face = art.crop(FACE)
mask = art.crop(MASK)
face.resize((1024, 1024), Image.LANCZOS).save(ROOT / "brand/avatar-1024.png")
face.resize((512, 512), Image.LANCZOS).save(ROOT / "icon-512.png")
face.resize((180, 180), Image.LANCZOS).save(ROOT / "apple-touch-icon.png")
mask.resize((32, 32), Image.LANCZOS).save(ROOT / "favicon-32.png")
mask.resize((48, 48), Image.LANCZOS).save(ROOT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
