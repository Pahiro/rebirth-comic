#!/usr/bin/env python3
"""Contact sheet of a run of panels, for checking a whole scene's consistency at a glance.

  contact.py COMIC PART p24-p59 [--out FILE] [--width 300] [--cols 6] [--per 18]

Writes one or more PNGs (PER panels each) with every panel labelled, scaled to the same width.
Use it after every pull of a scene, and before deciding which panels to redraw: a rule fixed in
the prompts only helps the panels drawn after it, so review all of them side by side.
"""
import argparse
import re
from pathlib import Path

from PIL import Image, ImageDraw


def panel_ids(spec):
    out = []
    for part in spec.split(","):
        m = re.fullmatch(r"p?(\d+)(?:-p?(\d+))?", part.strip())
        if not m:
            raise SystemExit(f"bad panel range: {part}")
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        out += [f"p{n:02d}" for n in range(a, b + 1)]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comic", type=Path)
    ap.add_argument("part", type=int)
    ap.add_argument("panels", help="e.g. p24-p59 or p26,p30,p36")
    ap.add_argument("--out", type=Path, help="output file (default COMIC/maps/contact-NN-<first>-<last>.png)")
    ap.add_argument("--width", type=int, default=300)
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--per", type=int, default=18, help="panels per sheet")
    a = ap.parse_args()

    ims = []
    for pid in panel_ids(a.panels):
        f = a.comic / "panels" / f"{a.part:02d}-{pid}.png"
        if not f.exists():
            print(f"{pid}: no art yet, skipped")
            continue
        im = Image.open(f).convert("RGB")
        im.thumbnail((a.width, a.width * 2))
        ims.append((pid, im))
    if not ims:
        raise SystemExit("no panels found")

    out = a.out or a.comic / "maps" / f"contact-{a.part:02d}-{ims[0][0]}-{ims[-1][0]}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    for n in range(0, len(ims), a.per):
        chunk = ims[n:n + a.per]
        rows = -(-len(chunk) // a.cols)
        cell_h = max(i.size[1] for _, i in chunk) + 24
        sheet = Image.new("RGB", (a.cols * a.width, rows * cell_h), "white")
        d = ImageDraw.Draw(sheet)
        for k, (pid, im) in enumerate(chunk):
            x, y = (k % a.cols) * a.width, (k // a.cols) * cell_h
            sheet.paste(im, (x, y + 24))
            d.text((x + 5, y + 5), f"{a.part:02d}-{pid}", fill="black")
        path = out if len(ims) <= a.per else out.with_name(f"{out.stem}-{n // a.per + 1}{out.suffix}")
        sheet.save(path)
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
