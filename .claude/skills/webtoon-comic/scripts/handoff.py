#!/usr/bin/env python3
"""Hand image requests to an external generator (Instinct) through a shared Drive folder.

The folder (an rclone remote path) holds:
  requests/<request_id>.json   written here, one per image
  references/                  images the requests attach
  results/<request_id>_<name>.png   written by the generator
The user triggers each batch with one message to the generator. See the folder's README.md.

  handoff.py COMIC PART sheets [--only alex,loc:yard_a | --image refsheets/alex-v4.png] [--change "..."]
                                [--note "..."] [--dry-run]
  handoff.py COMIC PART panels [--only p30,p45] [--change "..."]      (needs sheets in refsheets/)
  handoff.py COMIC PART cancel --only r-0188,r-0190                 (withdraw requests still waiting)
  sheets/panels ... --replace r-0188,r-0190   rebuild waiting requests in place: same ids, the request files on
                                              Drive overwritten (for requests the generator hasn't started)
  handoff.py COMIC PART pull        # fetch results, file them under refsheets/ or panels/
  handoff.py COMIC PART status

Every request is recorded in COMIC/handoff.json (request id -> kind, target path, state),
so a result always lands on the sheet or panel it was made for. Only images the generator made
itself (received through this handoff) are ever attached: a redo attaches its previous attempt,
a later look of a character attaches the approved earlier sheet, a panel attaches its sheets.
"""
import argparse
import os
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import check_script as cs  # noqa: E402

# The Drive folder is "comics:Comic Handoff/<handoff_folder>" (handoff_folder, else title, from bible.yaml).
# Override with --remote or the COMIC_HANDOFF_REMOTE environment variable.
REMOTE_ROOT = "comics:Comic Handoff"


def handoff_folder(comic):
    bible = cs.load(comic / "bible.yaml") or {}
    return bible.get("handoff_folder") or bible.get("title") or comic.name


def default_remote(comic):
    return os.environ.get("COMIC_HANDOFF_REMOTE") or f"{REMOTE_ROOT}/{handoff_folder(comic)}"


def original_note(bible):
    """Optional bible.original_art_note: tells the generator to reuse earlier art it made for this story."""
    n = bible.get("original_art_note")
    return f" {n}" if n else ""


def rclone(*args, quiet=True):
    cmd = ["rclone", *args] + (["-q"] if quiet else [])
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"rclone {' '.join(args[:2])} failed: {r.stderr.strip()[-500:]}")
    return r.stdout


# Several handoff runs can overlap (a long pull or cancel from the editor while another command sends
# requests). Each run loads the ledger at its start, so a plain overwrite at the end used to wipe the
# other run's requests and wind "next" back, and the next request then reused an id (and overwrote
# its request file on Drive). Now saves merge with the file on disk, and ids are reserved on disk
# the moment they are handed out.
_LEDGER_PATH = None
_DRY_RUN = False     # a dry run hands out ids in memory only and reserves nothing on disk


def _read_ledger(p):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"next": 1, "requests": {}}


def _locked(p):
    import fcntl
    f = open(p.with_suffix(".json.lock"), "w")
    fcntl.flock(f, fcntl.LOCK_EX)
    return f


def load_ledger(comic):
    global _LEDGER_PATH
    _LEDGER_PATH = comic / "handoff.json"
    return _read_ledger(_LEDGER_PATH)


def _write(p, led):
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(led, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)


def save_ledger(comic, led):
    """Merge into the ledger on disk: a request only one side knows is kept, and for the same id a
    settled state (received/failed/cancelled) beats a stale "requested"."""
    p = comic / "handoff.json"
    with _locked(p):
        disk = _read_ledger(p)
        for rid, q in led["requests"].items():
            d = disk["requests"].get(rid)
            if d is None or q.get("state") != "requested" or d.get("state") == "requested":
                disk["requests"][rid] = q
        disk["next"] = max(disk.get("next", 1), led.get("next", 1))
        _write(p, disk)
    led.update(disk)


def new_id(led):
    """Hand out the next id and reserve it on disk at once, so an overlapping run can't take it too."""
    p = _LEDGER_PATH
    if p is None or _DRY_RUN:
        rid = f"r-{led['next']:04d}"
        led["next"] += 1
        return rid
    with _locked(p):
        disk = _read_ledger(p)
        n = max(led.get("next", 1), disk.get("next", 1))
        disk["next"] = led["next"] = n + 1
        _write(p, disk)
    return f"r-{n:04d}"


def take_id(a, led, target):
    """The id for a new request: with --replace, the waiting request for this same target is overwritten in
    place (same id, same file on Drive) instead of cancelled and re-sent."""
    for rid in (getattr(a, "replace", None) or "").split(","):
        q = led["requests"].get(rid)
        if q and q.get("target") == target:
            if q["state"] != "requested":
                sys.exit(f"{rid} is {q['state']}, not waiting: it can't be replaced")
            return rid
    return new_id(led)


def made_here(led, target):
    """Request id that produced the current file at target through this handoff, or None."""
    got = [r for r, q in led["requests"].items() if q.get("target") == target and q["state"] == "received"]
    return got[-1] if got else None


def _runs(rids):
    """r-0830, r-0831, r-0832, r-0840 -> 'r-0830 to r-0832, r-0840'"""
    nums = sorted(int(r[2:]) for r in rids)
    out, start = [], None
    for i, n in enumerate(nums):
        start = n if start is None else start
        if i + 1 == len(nums) or nums[i + 1] != n + 1:
            out.append(f"r-{start:04d}" if start == n else f"r-{start:04d} to r-{n:04d}")
            start = None
    return ", ".join(out)


def message(led, folder):
    """The text for Instinct: every request still waiting, not only the batch just sent,
    so one message covers redraws asked for one at a time."""
    rids = sorted((r for r, q in led["requests"].items() if q.get("state") == "requested"), key=lambda r: int(r[2:]))
    if not rids:
        return ""
    what = ", ".join(led["requests"][r]["key"] for r in rids)
    n = f"{len(rids)} request{'s' if len(rids) != 1 else ''}"
    return (f"{n} waiting in Comic Handoff / {folder} / requests: {_runs(rids)} ({what}). Follow README.md: "
            f"use each prompt, attach the listed references, save the full-resolution originals to "
            f"results/ as <request_id>_<name>.png, and add results/batch-{rids[0]}-{rids[-1]}.done when finished.")


def part_state(comic, part):
    bible = cs.load(comic / "bible.yaml")
    ledger = cs.load(comic / "state.yaml")
    errors, _, entries = cs.check(comic, part)
    if errors:
        sys.exit("check_script errors; fix them first:\n  " + "\n  ".join(errors))
    manifest, per_panel, _ = cs.resolve_sheets(comic, bible, ledger, part, entries)
    return bible, entries, manifest, per_panel


def push(remote, files, requests, dry):
    """Stage the batch locally and send it in two rclone runs (references, then requests), with
    parallel transfers. One rclone call per file costs seconds of start-up and Drive lookups each;
    --checksum skips references already on Drive with the same content."""
    import shutil
    import tempfile
    if dry:
        return
    stage = Path(tempfile.mkdtemp(prefix="handoff-"))
    try:
        refs, reqs = stage / "references", stage / "requests"
        refs.mkdir(); reqs.mkdir()
        for f, name in files:
            shutil.copy2(f, refs / name)
        for rid, body in requests:
            (reqs / f"{rid}.json").write_text(json.dumps(body, indent=1, ensure_ascii=False), encoding="utf-8")
        fast = ["--transfers", "8", "--checkers", "16", "--drive-chunk-size", "32M"]
        if files:   # references first, so no request is visible before its attachments
            rclone("copy", str(refs), f"{remote}/references/", "--checksum", *fast)
        if requests:
            rclone("copy", str(reqs), f"{remote}/requests/", *fast)
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def cmd_sheets(a, comic):
    bible, entries, manifest, per_panel = part_state(comic, a.part)
    used = {}
    for pid, *_ in entries:
        for e in per_panel.get(pid, []):
            used.setdefault(e["image"], e)
    keys = {img: next(k for k, vs in manifest.items() if any(v["image"] == img for v in vs)) for img in used}
    only = set(a.only.split(",")) if a.only else None
    images = set(a.image or [])
    led = load_ledger(comic)
    # sheets already asked for (by an earlier part's batch) and not back yet: never ask twice
    waiting = {q["target"]: r for r, q in led["requests"].items()
               if q.get("kind") == "sheet" and q.get("state") == "requested"}
    # one request per sheet; a later look of the same character points at the earlier request
    by_key, reqs, files = {}, [], set()
    def order(kv):   # characters first; a character's looks in version order (v9 before v10, not by string)
        m = re.match(r"(.*)-v(\d+)\.png$", kv[0])
        return (not kv[0].startswith("refsheets/") or "loc-" in kv[0] or "prop-" in kv[0],
                m.group(1) if m else kv[0], int(m.group(2)) if m else 0)
    for img, e in sorted(used.items(), key=order):
        key = keys[img]
        if only and key not in only and key.split(":")[-1] not in only:
            continue
        if images and img not in images:
            continue
        if (comic / img).exists() and not a.change and not images:
            continue    # already drawn (approved or awaiting review): redo it only with --change or --image
        if img in waiting and not a.change and not images and not getattr(a, "replace", None):
            by_key[key] = waiting[img]   # a later look in this batch points at that waiting request
            print(f"{waiting[img]}  sheet {key:<22} -> {img}  (already requested, waiting)")
            continue
        rid = take_id(a, led, img)
        prompt = cs.sheet_prompt(bible, e["look"], None, None) + original_note(bible)
        attach = []
        prev = by_key.get(key)
        versions = manifest[key]
        idx = next(i for i, v in enumerate(versions) if v["image"] == img)
        earlier = cs.closest_prev(comic, versions, versions[idx])   # the nearest look, not just v-1
        if not prev and earlier and earlier["image"] in waiting and earlier["image"] != img:
            prev = waiting[earlier["image"]]   # its earlier look was asked for in another part's batch, or is being redrawn
        if earlier and earlier["look"].get("injury") and not e["look"].get("injury"):
            prompt += " " + cs.HEALED + "."
        if prev:
            prompt += (f" This is a later look of the same {('person' if ':' not in key else 'thing')} as request "
                       f"{prev}: keep everything identical to that sheet except what the description changes.")
        elif earlier and (comic / earlier["image"]).exists() and made_here(led, earlier["image"]):
            # Attach the earlier version even before it is approved: it is a reference, not an approval.
            attach.append((comic / earlier["image"], f"{Path(earlier['image']).stem}.png"))
            prompt += (f" The attached {Path(earlier['image']).stem}.png is your earlier sheet of the "
                       f"same {('person' if ':' not in key else 'thing')}: keep everything identical to it except "
                       f"what the description changes.")
        # `details`: approved images of things this sheet must draw exactly the same way. For a character,
        # close-up crops of art a sheet can't hold (a maimed hand). For a place or prop, another approved
        # sheet of something in it (the barn and the inside of a pen draw the pens from the pens sheet).
        kind, _, name = key.rpartition(":")
        section = {"": "characters", "loc": "locations", "prop": "props"}.get(kind, "characters")
        for d in (bible.get(section) or {}).get(name, {}).get("details") or []:
            if (comic / d["image"]).exists() and d["image"] != img:
                attach.append((comic / d["image"], Path(d["image"]).name))
                if section == "characters":
                    prompt += (f" The attached {Path(d['image']).name} is a close-up of this character's {d['note']}: "
                               f"draw it exactly like that close-up in every view where it shows, and add one "
                               f"close-up view of it on the sheet.")
                elif d.get("instruction"):   # the default "same fittings" copied an outside lock onto the inside of a pen
                    prompt += f" The attached {Path(d['image']).name} shows {d['note']}: {d['instruction']}"
                else:
                    prompt += (f" The attached {Path(d['image']).name} shows {d['note']}: wherever it appears on "
                               f"this sheet, draw it exactly like that image, with the same construction and the "
                               f"same fittings, never a variation of it.")
        style = bible.get("style_reference")
        if style and style != img and (comic / style).exists() and made_here(led, style):
            # the README promises it: every sheet after the first is drawn with the style sheet attached
            attach.append((comic / style, Path(style).name))
            prompt += (f" The attached {Path(style).name} is the style reference: match its art style exactly "
                       f"(linework, shading, palette, rendering), not its subject.")
        if kind == "loc" and (bible.get("locations") or {}).get(name, {}).get("map"):
            # the battle map: a top-down plan, so every view of the sheet agrees with the panels' cameras
            plan = comic / "maps" / f"{name}.png"
            plan.parent.mkdir(exist_ok=True)
            cs.cam.draw_map(bible["locations"][name]["map"], plan, title=name)
            attach.append((plan, plan.name))
            prompt += (f" The attached {plan.name} is a top-down plan diagram of this place: use it only to place "
                       f"the structures relative to each other. Do not draw the diagram itself.")
        last = made_here(led, img)
        if a.change and last and (comic / img).exists():
            attach.append((comic / img, f"{Path(img).stem}.{last}.png"))
            prompt += (f" The attached {Path(img).stem}.{last}.png is your previous attempt at this sheet: "
                       f"keep what is right in it and change this: {a.change}")
        elif a.change:
            prompt += f" Make sure of this: {a.change}"
        if a.note:
            prompt += " " + a.note
        name = Path(img).stem
        files |= set(attach)
        body = {"request_id": rid, "kind": "sheet", "sheet": key, "name": name, "aspect": "wide",
                "prompt": prompt, "attach": [f"references/{n}" for _, n in attach], "based_on": prev,
                "change": a.change or "", "no_text": True}
        led["requests"][rid] = {"kind": "sheet", "key": key, "target": img, "state": "requested"}
        reqs.append((rid, body))
        by_key[key] = rid
        print(f"{rid}  sheet {key:<22} -> {img}")
    push(a.remote, sorted(files), reqs, a.dry_run)
    if not a.dry_run:
        save_ledger(comic, led)
    print(f"\n{len(reqs)} sheet request(s) {'prepared (dry run)' if a.dry_run else 'uploaded'}.")
    print("MESSAGE: " + message(led, handoff_folder(comic)))


def cmd_panels(a, comic):
    # rebuild the prompts from the current script, so edits to shot/action/lighting are included
    bible, entries, manifest, per_panel = part_state(comic, a.part)
    cs.write_prompts(comic, bible, a.part, entries, per_panel)
    jobs = {j["id"]: j for j in json.loads((comic / "parts" / f"part-{a.part:02d}.panel-jobs.json").read_text(encoding="utf-8"))}
    only = a.only.split(",") if a.only else list(jobs)
    led = load_ledger(comic)
    files, reqs = set(), []
    for pid in only:
        j = jobs[pid]
        refs = [x for x in j["attach"] if "style-swatch" not in x]
        local = [x for x in refs if not made_here(led, x) and not x.startswith("refsheets/details/")]   # details are crops of the generator's own art
        if local:
            print(f"skip {pid}: {', '.join(local)} not made by the generator yet (request and approve the sheets first)")
            continue
        pairs = [(comic / x, Path(x).name) for x in refs]
        prompt = j["prompt"]
        last = made_here(led, j["out"])
        if a.change and last and (comic / j["out"]).exists() and not a.fresh:
            pairs.append((comic / j["out"], f"{pid}.{last}.png"))
            prompt += (f" The attached {pid}.{last}.png is your previous attempt at this panel: keep what is "
                       f"right in it and change this: {a.change}")
        elif a.change:
            prompt += f" Make sure of this: {a.change}"
        files |= set(pairs)
        rid = take_id(a, led, j["out"])
        body = {"request_id": rid, "kind": "panel", "panel": pid, "name": pid, "aspect": j["aspect"],
                "prompt": prompt, "attach": [f"references/{n}" for _, n in pairs],
                "change": a.change or "", "no_text": True}
        led["requests"][rid] = {"kind": "panel", "key": pid, "target": j["out"], "state": "requested"}
        reqs.append((rid, body))
        print(f"{rid}  panel {pid} ({len(refs)} refs)")
    push(a.remote, sorted(files), reqs, a.dry_run)
    if not a.dry_run:
        save_ledger(comic, led)
    print(f"\n{len(reqs)} panel request(s) {'prepared (dry run)' if a.dry_run else 'uploaded'}.")
    print("MESSAGE: " + message(led, handoff_folder(comic)))



def pasted_over(comic, req):
    """True when the target was replaced by art pasted in the editor (Gemini, ChatGPT, a paint-over)."""
    import json
    tgt = req.get("target", "")
    if req.get("kind") == "sheet":
        p = comic / "refsheets" / "pasted.json"
        return p.exists() and tgt in json.loads(p.read_text(encoding="utf-8"))
    m = re.match(r"panels/(\d+)-(p\w+)\.png$", tgt)
    if m:
        p = comic / "parts" / f"part-{int(m.group(1)):02d}.status.json"
        st = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        return "pasted" in (st.get(m.group(2)) or {}).get("note", "")
    return False


def cmd_pull(a, comic):
    led = load_ledger(comic)
    inbox = comic / "handoff-inbox"
    inbox.mkdir(exist_ok=True)
    rclone("copy", f"{a.remote}/results/", str(inbox))
    got = 0
    # One result per request: the newest image. A retry leaves the old .failed.txt (or a rejected .jpg) beside
    # the accepted file; reading both flipped the request and refiled the same art as new on every pull.
    newest = {}
    for f in inbox.iterdir():
        if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
            rid = f.name.split("_", 1)[0]
            if rid not in newest or f.stat().st_mtime > newest[rid].stat().st_mtime:
                newest[rid] = f
    for f in sorted(inbox.iterdir()):
        rid = f.name.split("_", 1)[0]
        req = led["requests"].get(rid)
        if not req or req["state"] == "cancelled":   # a cancelled result is never filed
            continue
        if newest.get(rid, f) != f:
            continue
        if req["state"] == "received":
            # the generator may redo a result in place (same file name). Refile it only when the Drive
            # file's size differs from the one we filed; older entries just record a baseline.
            size = f.stat().st_size
            if req.get("bytes") in (None, size):
                req["bytes"] = size
                continue
            if pasted_over(comic, req):
                # Bennet pasted his own art after this result: keep his, file the redo beside it as a version
                keep = comic / req["target"]
                (keep.parent / "replaced").mkdir(exist_ok=True)
                from PIL import Image
                Image.open(f).save(keep.parent / "replaced" / f"{keep.stem}.redone-{rid}.png")
                req["bytes"] = size
                print(f"{rid}  redone on Drive, but the art was pasted in the editor: kept the pasted art, redo in replaced/")
                continue
            print(f"{rid}  redone on Drive, refiling")
        if req["state"] == "failed" and f.suffix == ".txt":       # already reported
            continue
        if f.suffix == ".txt":
            req["state"] = "failed"
            req["reason"] = f.read_text(encoding="utf-8", errors="replace")[:500]
            print(f"{rid}  FAILED  {req['key']}: {req['reason'][:120]}")
            continue
        if f.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
            continue
        target = comic / req["target"]
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():   # keep what it replaces
            old = target.parent / "replaced"
            old.mkdir(exist_ok=True)
            target.rename(old / f"{target.stem}.before-{rid}{target.suffix}")
        from PIL import Image
        Image.open(f).save(target.with_suffix(".png"))
        req["state"], req["file"], req["fresh"], req["bytes"] = "received", f.name, True, f.stat().st_size
        got += 1
        print(f"{rid}  received {req['key']:<22} -> {req['target']}")
    save_ledger(comic, led)
    received = {q["target"] for q in led["requests"].values() if q["kind"] == "sheet" and q.get("fresh")}
    if received:     # a new sheet needs looking at before panels may use it
        manifest = cs.load(comic / "refsheets.yaml")
        for vs in manifest.values():
            for v in vs:
                if v["image"] in received:
                    v["approved"] = False
        (comic / "refsheets.yaml").write_text(cs.yaml.safe_dump(manifest, sort_keys=False), encoding="utf-8")
        for q in led["requests"].values():
            q.pop("fresh", None)
        save_ledger(comic, led)
    waiting = [r for r, q in led["requests"].items() if q["state"] == "requested"]
    print(f"\n{got} new result(s); {len(waiting)} still waiting.")
    import shutil
    if got and shutil.which("keepclear"):      # keep-clear maps for automatic balloon placement
        r = subprocess.run(["keepclear", str(comic), str(a.part)], capture_output=True, text=True)
        n = sum(1 for l in r.stdout.splitlines() if "face(s)" in l)
        print(f"keep-clear maps: {n} panel(s) updated" if r.returncode == 0 else
              f"keepclear failed: {(r.stderr or r.stdout).strip().splitlines()[-1:]}")


def cmd_cancel(a, comic):
    """Withdraw requests that are still waiting (e.g. sent with the wrong staging): --only r-0188,r-0190."""
    led = load_ledger(comic)
    for rid in (a.only or "").split(","):
        q = led["requests"].get(rid)
        if not q or q["state"] != "requested":
            print(f"{rid}  not waiting, left alone")
            continue
        if not a.dry_run:
            rclone("deletefile", f"{a.remote}/requests/{rid}.json")
            q["state"] = "cancelled"
        print(f"{rid}  cancelled ({q['key']})")
    if not a.dry_run:
        save_ledger(comic, led)


def cmd_status(a, comic):
    led = load_ledger(comic)
    for rid, q in led["requests"].items():
        print(f"{rid}  {q['state']:<9} {q['kind']:<5} {q['key']:<22} -> {q['target']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comic_dir", type=Path)
    ap.add_argument("part", type=int)
    ap.add_argument("what", choices=["sheets", "panels", "pull", "status", "cancel"])
    ap.add_argument("--only")
    ap.add_argument("--image", action="append", help="sheets: just this sheet image (repeatable)")
    ap.add_argument("--note", help="sheets: extra instruction appended to every sheet prompt")
    ap.add_argument("--fresh", action="store_true",
                    help="panels: don't attach the previous attempt (it anchors composition and mistakes); --change goes in as a plain instruction")
    ap.add_argument("--change", help="what must differ from the previous attempt (attached if the generator made it)")
    ap.add_argument("--replace", help="sheets/panels: request ids still waiting to rebuild in place, e.g. r-0188,r-0190")
    ap.add_argument("--remote")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    global _DRY_RUN
    _DRY_RUN = bool(getattr(a, "dry_run", False))
    a.remote = a.remote or default_remote(a.comic_dir)
    {"sheets": cmd_sheets, "panels": cmd_panels, "pull": cmd_pull, "status": cmd_status, "cancel": cmd_cancel}[a.what](a, a.comic_dir)


if __name__ == "__main__":
    main()
