#!/usr/bin/env python3
"""Build a style-LoRA training set from the comic's approved panels.

Every drawn panel (panels/NN-pXX.png, never local test images such as .klein*.png) is copied
into OUT with a caption .txt beside it. Captions start with the trigger word and describe
only the content (shot, action, place, people, light), never the look, so the trigger word
absorbs the comic's art style. The captions come from the panel jobs check_script.py writes,
so rerun `check_script.py --write` first if a part changed.

    lora_dataset.py COMIC_DIR OUT [--trigger rbcstyle] [--parts 1,2,3] [--sheets]
"""
import argparse
import json
import re
import shutil
from pathlib import Path


def field(prompt, label):
    m = re.search(rf"{label}: (.+?)\. (?=[A-Z])", prompt)
    return m.group(1).strip() if m else ""


def people(prompt):
    """Who or what is in the panel: name, gender, age and hair only (the look comes from the LoRA)."""
    m = re.search(r"Featuring (.+?)\. (?:Action|Positions|Time|Weather|Lighting):", prompt)
    if not m:
        return ""
    head, sep, rest = m.group(1).partition(": ")
    if not sep:                      # e.g. "a fallen soldier's hand and helmet half buried in ash"
        return m.group(1)
    who = []
    for p in rest.split(" | "):
        name, _, desc = p.partition(": ")
        bits = [b.strip() for b in desc.split(",")]
        short = ", ".join(b for b in bits[2:4] if b)   # identity strings start heritage, skin, gender, age
        hair = re.search(r"hair: ([^;|]*?\bhair\b)", p)
        who.append(f"{name} ({short}" + (f", {hair.group(1)}" if hair else "") + ")" if desc else name)
    extra = re.sub(r"^(?:exactly \d+ people|one person|one creature|\d+ creatures?)\s*", "", head)
    return "; ".join(who) + (f"; {extra}" if extra else "")


def place(prompt):
    m = re.search(r"(?:INTERIOR|EXTERIOR) scene, (?:indoors|outdoors): ([^:]+)", prompt)
    return re.sub(r"\.?\s*Fixed layout$", "", m.group(1).strip()) if m else ""


def caption(job, trigger):
    p = job["prompt"]
    comp = re.search(r"Composition: (.+?), framed exactly like this: (.+?)\. [A-Z]", p)
    parts = [trigger]
    if comp:
        parts.append(f"{comp.group(1)}: {comp.group(2)}")
    if (where := place(p)):
        parts.append(f"Setting: {where}")
    if (who := people(p)):
        parts.append(f"People: {who}")
    for label in ("Time", "Lighting"):
        if (v := field(p, label)):
            parts.append(f"{label}: {v}")
    return ". ".join(x.rstrip(".") for x in parts) + "."


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comic_dir", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--trigger", default="rbcstyle")
    ap.add_argument("--parts", help="comma-separated part numbers (default: all)")
    a = ap.parse_args()

    files = sorted((a.comic_dir / "parts").glob("part-*.panel-jobs.json"))
    if a.parts:
        want = {int(x) for x in a.parts.split(",")}
        files = [f for f in files if int(f.name[5:7]) in want]
    a.out.mkdir(parents=True, exist_ok=True)
    n = missing = 0
    for f in files:
        for job in json.loads(f.read_text(encoding="utf-8")):
            img = a.comic_dir / job["out"]
            if not img.exists():
                missing += 1
                continue
            shutil.copy2(img, a.out / img.name)
            (a.out / img.with_suffix(".txt").name).write_text(caption(job, a.trigger) + "\n", encoding="utf-8")
            n += 1
    print(f"{n} images with captions in {a.out} ({missing} panels not drawn yet)")


if __name__ == "__main__":
    main()
