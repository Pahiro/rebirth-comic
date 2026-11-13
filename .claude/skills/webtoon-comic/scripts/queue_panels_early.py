#!/usr/bin/env python3
"""Queue later sheet rounds and panels before their sheets come back (the user chose not to wait).

  queue_panels_early.py COMIC PART [PART...] [--dry-run]
  queue_panels_early.py COMIC PART --only p38,p42 [--change "..."]   just these panels (redraws against a
                                                                    pending sheet); the note goes in as a plain instruction

For every sheet or panel these parts still need, each reference is attached one of two ways:
  - a sheet that already exists here (approved or awaiting review): uploaded to references/ as usual;
  - a sheet still waiting at the generator: pointed at the generator's own result for that request,
    results/<request_id>_<name>.png, with an instruction to finish that request first.
Chained sheets (gage v2 drawn from gage v1) are queued the same way, so a whole part can go in one batch.
Panels whose sheet has no request at all are skipped and listed.

The risk is the user's to take: if a sheet comes back wrong, every request built on it has to be redone
after the sheet is fixed (cancel them with `handoff.py COMIC PART cancel --only ...`)."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import check_script as cs  # noqa: E402
import handoff as ho  # noqa: E402


def pending_sheets(led):
    """target -> request id, for sheet requests still waiting at the generator (latest wins)."""
    out = {}
    for rid, q in sorted(led["requests"].items(), key=lambda kv: int(kv[0][2:])):
        if q["kind"] == "sheet" and q["state"] == "requested":
            out[q["target"]] = rid
    return out


def ref_for(comic, led, waiting, path):
    """('upload', (file, name)) | ('result', rid, 'results/..') | None"""
    if path in waiting:
        rid = waiting[path]
        return ("result", rid, f"results/{rid}_{Path(path).stem}.png")
    if (comic / path).exists():
        return ("upload", (comic / path, Path(path).name))
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comic_dir", type=Path)
    ap.add_argument("parts", type=int, nargs="+")
    ap.add_argument("--remote")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", help="panels: just these ids (p38,p42); sheets: only the ones these panels use")
    ap.add_argument("--change", help="with --only: an instruction added to each panel prompt")
    a = ap.parse_args()
    comic = a.comic_dir
    ho._DRY_RUN = a.dry_run
    remote = a.remote or ho.default_remote(comic)
    led = ho.load_ledger(comic)
    files, reqs, skipped = set(), [], []
    only = {x.strip() for x in a.only.split(",")} if a.only else None

    def finish_note(rids):
        ids = ", ".join(sorted(set(rids), key=lambda r: int(r[2:])))
        return (f" Some references are your own results for earlier requests ({ids}), in results/ (use .jpg if "
                f"that is how you saved them). Finish those requests before this one.")

    # 1. later sheet rounds: looks drawn from a sheet that is still waiting
    for part in a.parts:
        bible, entries, manifest, per_panel = ho.part_state(comic, part)
        used = {}
        for pid, *_ in entries:
            if only and pid not in only:
                continue
            for e in per_panel.get(pid, []):
                used.setdefault(e["image"], e)
        for img, e in used.items():
            waiting = pending_sheets(led)
            if (comic / img).exists() or img in waiting:
                continue
            key = next(k for k, vs in manifest.items() if any(v["image"] == img for v in vs))
            versions = manifest[key]
            prev = cs.closest_prev(comic, versions, e)
            if not prev or prev["image"] not in waiting:
                skipped.append(f"sheet {img}: nothing to draw it from yet (queue its sheet with handoff.py first)")
                continue
            rid = ho.new_id(led)
            prid = waiting[prev["image"]]
            src = f"results/{prid}_{Path(prev['image']).stem}.png"
            what = "person" if ":" not in key else "thing"
            prompt = (cs.sheet_prompt(bible, e["look"], None, None) + ho.original_note(bible)
                      + f" This is a later look of the same {what} as request {prid}: the attached {Path(src).name} is "
                        f"your result for it. Keep everything identical to that sheet except what the description "
                        f"changes." + finish_note([prid]))
            attach = [src]
            style = bible.get("style_reference")
            if style and style != img and (comic / style).exists():
                files.add((comic / style, Path(style).name))
                attach.append(f"references/{Path(style).name}")
                prompt += (f" The attached {Path(style).name} is the style reference: match its art style exactly "
                           f"(linework, shading, palette, rendering), not its subject.")
            if key.startswith("loc:") and bible["locations"][key[4:]].get("map"):
                plan = comic / "maps" / f"{key[4:]}.png"
                cs.cam.draw_map(bible["locations"][key[4:]]["map"], plan, title=key[4:])
                files.add((plan, plan.name))
                attach.append(f"references/{plan.name}")
                prompt += (f" The attached {plan.name} is a top-down plan diagram of this place: use it only to place "
                           f"the structures relative to each other. Do not draw the diagram itself.")
            body = {"request_id": rid, "kind": "sheet", "sheet": key, "name": Path(img).stem, "aspect": "wide",
                    "prompt": prompt, "attach": attach, "based_on": prid, "change": "", "no_text": True}
            led["requests"][rid] = {"kind": "sheet", "key": key, "target": img, "state": "requested"}
            reqs.append((rid, body))
            print(f"{rid}  sheet {key:<22} -> {img}  (from {prid})")

    # 2. panels
    for part in a.parts:
        bible, entries, manifest, per_panel = ho.part_state(comic, part)
        cs.write_prompts(comic, bible, part, entries, per_panel)
        jobs = json.loads((comic / "parts" / f"part-{part:02d}.panel-jobs.json").read_text(encoding="utf-8"))
        waiting = pending_sheets(led)
        for j in jobs:
            if only and j["id"] not in only:
                continue
            refs = [x for x in j["attach"] if "style-swatch" not in x]
            got = [ref_for(comic, led, waiting, x) for x in refs]
            missing = [x for x, g in zip(refs, got) if g is None]
            if missing:
                skipped.append(f"part {part} {j['id']}: no sheet or request for {', '.join(missing)}")
                continue
            attach, rids = [], []
            for g in got:
                if g[0] == "upload":
                    files.add(g[1])
                    attach.append(f"references/{g[1][1]}")
                else:
                    rids.append(g[1])
                    attach.append(g[2])
            prompt = j["prompt"] + (f" Make sure of this: {a.change}" if a.change else "") + (finish_note(rids) if rids else "")
            rid = ho.new_id(led)
            body = {"request_id": rid, "kind": "panel", "panel": j["id"], "part": part, "name": f"{part:02d}-{j['id']}",
                    "aspect": j["aspect"], "prompt": prompt, "attach": attach, "change": a.change or "", "no_text": True}
            led["requests"][rid] = {"kind": "panel", "key": j["id"], "target": j["out"], "state": "requested"}
            reqs.append((rid, body))
            if only:
                print(f"{rid}  panel {j['id']}" + (f"  (waits for {', '.join(rids)})" if rids else ""))
        print(f"part {part}: panels queued")

    ho.push(remote, sorted(files), reqs, a.dry_run)
    if not a.dry_run:
        ho.save_ledger(comic, led)
    for s in skipped:
        print("SKIPPED", s)
    print(f"\n{len(reqs)} request(s) {'prepared (dry run)' if a.dry_run else 'uploaded'}.")
    if reqs:
        print("MESSAGE: " + ho.message(led, ho.handoff_folder(comic)))


if __name__ == "__main__":
    main()
