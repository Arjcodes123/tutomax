"""Draws the Tutomax app icons (S2-13): an indigo rounded square with a white letter T made of two bars.
No photo, no person. Run from app/frontend:  python scripts/make-icons.py   (needs Pillow)."""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "public" / "icons"
BRAND = (79, 70, 229, 255)  # --color-brand-600 #4f46e5
WHITE = (255, 255, 255, 255)


def icon(size: int, maskable: bool = False) -> Image.Image:
    s = size * 4  # draw large, shrink for smooth edges
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if maskable:
        d.rectangle([0, 0, s, s], fill=BRAND)  # full bleed: the OS crops its own shape
        scale = 0.62  # keep the T inside the 80 percent safe zone
    else:
        d.rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.22), fill=BRAND)
        scale = 0.74
    w = s * scale
    left, top = (s - w) / 2, (s - w) / 2 + s * 0.02
    bar = w * 0.22
    d.rounded_rectangle([left, top, left + w, top + bar], radius=bar / 3, fill=WHITE)  # top bar of the T
    d.rounded_rectangle([left + (w - bar) / 2, top, left + (w + bar) / 2, top + w * 0.9], radius=bar / 3, fill=WHITE)  # stem
    return img.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, size, maskable in (("icon-192.png", 192, False), ("icon-512.png", 512, False),
                                 ("icon-maskable-512.png", 512, True), ("apple-touch-icon.png", 180, False),
                                 ("favicon-48.png", 48, False)):
        icon(size, maskable).save(OUT / name)
        print("wrote", OUT / name)
