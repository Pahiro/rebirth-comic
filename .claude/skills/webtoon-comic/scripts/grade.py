#!/usr/bin/env python3
"""Colour-grade generated panels toward a warm, dark, high-contrast film look.

  grade.py IN.png [IN2.png ...] [--out-suffix .graded] [--strength 1.0]

Diffusion output tends to come out evenly lit and clean; a fixed grade applied to
every panel also makes a part look like one consistent piece. The grade: a gentle
S-curve, shadows pushed to brown and highlights to orange-gold, a touch more
saturation, a soft vignette, and a clarity pass for texture.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


def grade(im, k=1.0):
    a = np.asarray(im.convert("RGB")).astype(np.float32) / 255.0
    w8 = np.array([0.299, 0.587, 0.114], dtype=np.float32)
    # gentle S-curve for contrast, no overall darkening (the target is warm, not murky)
    s = a * a * (3 - 2 * a)
    a = a + (s - a) * 0.35 * k
    # split tone toward amber: brown shadows, orange-gold highlights, applied as a colour multiply
    lum = (a @ w8)[..., None]
    shadow = np.array([0.92, 0.80, 0.66], dtype=np.float32)
    high = np.array([1.10, 0.95, 0.70], dtype=np.float32)
    tint = shadow * (1 - lum) + high * lum
    a = a * (1 + (tint - 1) * k)
    # a little extra saturation so the warm cast reads as amber rather than sepia
    lum = (a @ w8)[..., None]
    a = lum + (a - lum) * (1 + 0.15 * k)
    # soft vignette
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    a *= (1 - 0.25 * k * np.clip(r - 0.6, 0, 1) ** 1.5)[..., None]
    out = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    # clarity: wide-radius unsharp mask lifts local contrast in textures (grain, grime, hatching)
    return out.filter(ImageFilter.UnsharpMask(radius=max(4, w // 160), percent=int(70 * k), threshold=2))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("images", nargs="+", type=Path)
    ap.add_argument("--out-suffix", default=".graded")
    ap.add_argument("--strength", type=float, default=1.0)
    a = ap.parse_args()
    for p in a.images:
        out = p.with_name(p.stem + a.out_suffix + p.suffix)
        grade(Image.open(p), a.strength).save(out)
        print(f"graded {p.name} -> {out.name}")


if __name__ == "__main__":
    main()
