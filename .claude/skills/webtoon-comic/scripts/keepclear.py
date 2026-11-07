#!/usr/bin/env python3
"""Find what lettering must not cover in each panel: faces, hands, and the figures themselves.

    keepclear.py COMIC PART [--only p03,p07] [--force] [--sheet out.png]

Writes, per panel image panels/NN-pXX.png:
  panels/clear/NN-pXX.json   {"w", "h", "faces": [[x0,y0,x1,y1,conf]...], "hands": [...], "people": [...]}
                             boxes as fractions of the image
  panels/clear/NN-pXX.png    a small weight map (255 face, 170 hand, 80 figure, 0 free) that
                             letter.py's balloon placement scores candidate spots against
Panels whose image hasn't changed since the last run are skipped (the json records the image size
and mtime). --sheet draws every panel with its map tinted on top, for checking the detector.

Needs ultralytics + torch. It runs under ComfyUI's Python (which has a GPU torch) with ultralytics
installed beside it, not inside it:  see detect_python() / the `keepclear` wrapper.
Models (Bingsu/adetailer, trained on anime and real images) live in ~/.local/share/webtoon-detect/models.
"""
import argparse
import json
import os
import sys
from pathlib import Path

HOME = Path.home() / ".local/share/webtoon-detect"
MODELS = HOME / "models"
MAP_W = 160            # weight-map width; height follows the image ratio
WEIGHTS = {"face": 255, "hand": 170, "person": 80}


def run(comic, part, only=None, force=False, sheet=None):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    from ultralytics import YOLO

    panels = sorted((comic / "panels").glob(f"{part:02d}-p*.png"))
    if only:
        panels = [p for p in panels if p.stem.split("-")[1] in only]
    out = comic / "panels" / "clear"
    out.mkdir(exist_ok=True)
    models = None
    done = []
    for img_path in panels:
        js = out / f"{img_path.stem}.json"
        st = img_path.stat()
        if js.exists() and not force:
            old = json.loads(js.read_text())
            if old.get("mtime") == int(st.st_mtime) and old.get("bytes") == st.st_size:
                done.append(img_path)
                continue
        if models is None:
            models = {k: YOLO(str(MODELS / f)) for k, f in
                      (("face", "face_yolov8m.pt"), ("hand", "hand_yolov8s.pt"), ("person", "person_yolov8m-seg.pt"))}
        im = Image.open(img_path).convert("RGB")
        W, H = im.size
        mh = max(1, round(MAP_W * H / W))
        wmap = np.zeros((mh, MAP_W), dtype=np.uint8)
        rec = {"w": W, "h": H, "mtime": int(st.st_mtime), "bytes": st.st_size}
        for kind in ("person", "hand", "face"):        # later kinds paint over earlier ones
            res = models[kind].predict(im, conf={"face": 0.30, "hand": 0.35, "person": 0.30}[kind],
                                       verbose=False)[0]
            boxes = []
            for b in res.boxes:
                x0, y0, x1, y1 = (float(v) for v in b.xyxy[0])
                boxes.append([round(x0 / W, 4), round(y0 / H, 4), round(x1 / W, 4), round(y1 / H, 4),
                              round(float(b.conf[0]), 3)])
            rec[kind + ("s" if kind != "person" else "")] = boxes
            layer = Image.new("L", (MAP_W, mh), 0)
            d = ImageDraw.Draw(layer)
            if kind == "person" and res.masks is not None:
                for poly in res.masks.xyn:              # figure outlines, normalised
                    if len(poly) >= 3:
                        d.polygon([(float(x) * MAP_W, float(y) * mh) for x, y in poly], fill=WEIGHTS[kind])
            else:
                for x0, y0, x1, y1, _ in boxes:
                    if kind == "face":                  # pad faces: hair, chin and a little air around them
                        px, py = (x1 - x0) * 0.25, (y1 - y0) * 0.2
                        x0, y0, x1, y1 = x0 - px, y0 - py * 1.5, x1 + px, y1 + py
                    d.rectangle((x0 * MAP_W, y0 * mh, x1 * MAP_W, y1 * mh), fill=WEIGHTS[kind])
            wmap = np.maximum(wmap, np.array(layer))
        rec["people"] = rec.pop("person", [])
        Image.fromarray(wmap).filter(ImageFilter.MaxFilter(3)).save(out / f"{img_path.stem}.png")
        js.write_text(json.dumps(rec))
        done.append(img_path)
        print(f"{img_path.stem}: {len(rec['faces'])} face(s), {len(rec['hands'])} hand(s), "
              f"{len(rec['people'])} figure(s)")
    if sheet:
        draw_sheet(done, out, sheet)
    return done


def draw_sheet(paths, out, dest, cell=300, cols=4):
    from PIL import Image, ImageDraw
    rows = (len(paths) + cols - 1) // cols
    canvas = Image.new("RGB", (cell * cols, rows * (cell + 18)), "white")
    tints = {255: (255, 40, 40), 170: (255, 200, 0), 80: (60, 140, 255)}
    for i, p in enumerate(paths):
        im = Image.open(p).convert("RGB")
        im.thumbnail((cell, cell))
        wm = Image.open(out / f"{p.stem}.png").resize(im.size, Image.NEAREST)
        over = Image.new("RGB", im.size)
        px, wp = over.load(), wm.load()
        for y in range(im.height):
            for x in range(im.width):
                v = wp[x, y]
                px[x, y] = tints.get(v, (0, 0, 0)) if v else (0, 0, 0)
        mask = wm.point(lambda v: 110 if v else 0)
        im.paste(over, (0, 0), mask)
        x, y = (i % cols) * cell, (i // cols) * (cell + 18)
        canvas.paste(im, (x + (cell - im.width) // 2, y))
        ImageDraw.Draw(canvas).text((x + 4, y + cell + 2), p.stem, fill="black")
    canvas.save(dest)
    print(f"wrote {dest}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comic")
    ap.add_argument("part", type=int)
    ap.add_argument("--only")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--sheet")
    a = ap.parse_args()
    run(Path(a.comic), a.part, set(a.only.split(",")) if a.only else None, a.force, a.sheet)


if __name__ == "__main__":
    main()
