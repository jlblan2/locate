"""Draw the app icons:  python tools/make_icons.py   (needs Pillow)

A red map pin over a lat/long grid on a dark blue square. Everything important sits inside the
middle 80 % so phones can crop it to a circle or rounded square ("maskable")."""
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "icons"))


def icon(size):
    s = size * 4                                  # draw big, shrink for smooth edges
    im = Image.new("RGB", (s, s), (10, 25, 41))
    d = ImageDraw.Draw(im)
    # grid of latitude/longitude lines
    for i in range(1, 6):
        p = s * i / 6
        d.line([(p, 0), (p, s)], fill=(38, 74, 112), width=int(s * 0.012))
        d.line([(0, p), (s, p)], fill=(38, 74, 112), width=int(s * 0.012))
    # the pin: a circle head with a point below
    cx, cy, r = s * 0.5, s * 0.40, s * 0.20
    tip = s * 0.84
    d.polygon([(cx - r * 0.86, cy + r * 0.5), (cx + r * 0.86, cy + r * 0.5), (cx, tip)], fill=(225, 54, 48))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(225, 54, 48))
    d.ellipse([cx - r * 0.42, cy - r * 0.42, cx + r * 0.42, cy + r * 0.42], fill=(255, 255, 255))
    # shadow spot where the pin touches
    d.ellipse([cx - s * 0.07, tip - s * 0.02, cx + s * 0.07, tip + s * 0.02], outline=(140, 196, 255), width=int(s * 0.01))
    return im.resize((size, size), Image.LANCZOS)


os.makedirs(OUT, exist_ok=True)
for n in (192, 512):
    icon(n).save(os.path.join(OUT, f"icon-{n}.png"), optimize=True)
    print("wrote", os.path.join(OUT, f"icon-{n}.png"))
