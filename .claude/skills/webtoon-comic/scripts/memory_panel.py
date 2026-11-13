#!/usr/bin/env python3
"""Make a "faded memory" panel from an earlier, approved panel, so a flashback shows the very image
the reader already saw (a mirror, not a redraw).

  memory_panel.py SRC OUT [--crop x0,y0,x1,y1] [--size WxH] [--mirror]

Desaturates, washes the image toward warm white, softens it, and fades the edges to white.
Keeps the source's proportions (letter.py crops it into the panel's frame, with `focus`). --size
scales to cover that size and centre-crops the rest; it never stretches (rebirth 10/p62 was a wide
panel squashed into 1086x1448).
"""
import argparse
from PIL import Image, ImageEnhance, ImageFilter, ImageDraw

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--crop", help="x0,y0,x1,y1 in source pixels")
ap.add_argument("--mirror", action="store_true", help="flip left-right (to put a scar or mole on the canon side)")
ap.add_argument("--size", help="WxH: scale to cover, then centre-crop (default: keep the source size)")
a = ap.parse_args()
im = Image.open(a.src).convert("RGB")
if a.crop:
    im = im.crop(tuple(map(int, a.crop.split(","))))
if a.mirror:
    im = im.transpose(Image.FLIP_LEFT_RIGHT)
if a.size:
    W, H = map(int, a.size.split("x"))
    k = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    x0, y0 = (im.width - W) // 2, (im.height - H) // 2
    im = im.crop((x0, y0, x0 + W, y0 + H))
W, H = im.size
im = ImageEnhance.Color(im).enhance(0.25)
im = ImageEnhance.Contrast(im).enhance(0.7)
im = Image.blend(im, Image.new("RGB", (W, H), (236, 226, 206)), 0.22)
im = im.filter(ImageFilter.GaussianBlur(0.8))
pad = int(min(W, H) * 0.07)
m = Image.new("L", (W, H), 0)
ImageDraw.Draw(m).rounded_rectangle((pad, pad, W - pad, H - pad), radius=pad * 3, fill=255)
m = m.filter(ImageFilter.GaussianBlur(pad * 1.4))
Image.composite(im, Image.new("RGB", (W, H), (250, 249, 246)), m).save(a.out)
print(a.out)
