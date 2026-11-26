#!/usr/bin/env python3
"""Queue audio scripts for Instinct through the shared Drive folder.

    handoff_queue.py 20-29 1-19         # queue these chapters, in this order (dry run: writes locally only)
    handoff_queue.py 20-29 1-19 --push  # ...and upload them, with cast.json and the README

Requests get the next free ids (a-0001, a-0002...) in the order given, and are recorded in
audio/queue.json so a chapter is never queued twice by accident (--requeue to force it).
Every line carries an `id` (a hash of its voice, role, direction, text, stress and effects). On a requeue the
lines are compared with the chapter's previous request, and unchanged ones get a `keep` marker so Instinct reuses
the audio it already has and renders only the changed lines. See audio/drive-README.md, "Line store".
Remote: <COMIC_HANDOFF_REMOTE or "comics:Comic Handoff/<handoff_folder>">/audio/
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import yaml

AUDIO = Path(__file__).resolve().parents[1]
ROOT = AUDIO.parent
STAGE = AUDIO / "handoff"
QUEUE = AUDIO / "queue.json"


def chapters(specs):
    out = []
    for spec in specs:
        a, _, b = spec.partition("-")
        out += list(range(int(a), int(b or a) + 1))
    return out


def remote():
    bible = yaml.safe_load((ROOT / "comic" / "bible.yaml").read_text(encoding="utf-8"))
    base = os.environ.get("COMIC_HANDOFF_REMOTE") or f"comics:Comic Handoff/{bible['handoff_folder']}"
    return f"{base}/audio", bible


def line_id(line):
    """Content hash of everything that changes how a line sounds (not its number or the pause after it)."""
    key = json.dumps([line.get("voice"), line.get("role"), line.get("direction", ""), line["text"],
                      line.get("stress", []), line.get("effects", [])], ensure_ascii=False)
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]


def git(*args):
    r = subprocess.run(["git", "-c", "safe.directory=*", "-c", "core.fileMode=false", "-C", str(ROOT), *args],
                       capture_output=True, text=True, encoding="utf-8")
    return r.stdout if r.returncode == 0 else ""


def baseline(chapter, queue):
    """(request_id, [line ids in order]) of the newest earlier request for this chapter, or None.
    Newer requests record their ids. Older ones are rebuilt from the script as committed alongside the request,
    and only trusted if the line count matches what the queue recorded."""
    prior = [r for r in queue["requests"] if r["chapter"] == chapter]
    if not prior:
        return None
    last = prior[-1]
    if last.get("line_ids"):
        return last["request_id"], last["line_ids"]
    commits = git("log", "--format=%H", f'-S"request_id": "{last["request_id"]}"', "--", "audio/queue.json").split()
    if not commits:
        return None
    old = git("show", f"{commits[-1]}:audio/scripts/ch-{chapter:02d}.json")
    if not old:
        return None
    lines = json.loads(old)["lines"]
    if len(lines) != last["lines"]:
        return None
    return last["request_id"], [line_id(l) for l in lines]


def rclone(*args):
    r = subprocess.run(["rclone", *args, "-q"], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"rclone {' '.join(args[:2])} failed: {r.stderr.strip()[-500:]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("chapters", nargs="+")
    ap.add_argument("--push", action="store_true")
    ap.add_argument("--requeue", action="store_true")
    a = ap.parse_args()

    dest, bible = remote()
    cast = yaml.safe_load((AUDIO / "cast.yaml").read_text(encoding="utf-8"))["voices"]
    queue = json.loads(QUEUE.read_text()) if QUEUE.exists() else {"requests": []}
    done = {r["chapter"] for r in queue["requests"]}
    next_id = max([int(r["request_id"][2:]) for r in queue["requests"]] or [0]) + 1

    reqdir = STAGE / "requests"
    reqdir.mkdir(parents=True, exist_ok=True)
    for old in reqdir.glob("*.json"):
        old.unlink()
    new = []
    for ch in chapters(a.chapters):
        if ch in done and not a.requeue:
            print(f"ch {ch}: already queued, skipped (--requeue to force)")
            continue
        script = json.loads((AUDIO / "scripts" / f"ch-{ch:02d}.json").read_text(encoding="utf-8"))
        rid = f"a-{next_id:04d}"
        next_id += 1
        base = baseline(ch, queue)
        old_n = {}
        if base:
            for i, lid in enumerate(base[1]):
                old_n.setdefault(lid, []).append(i + 1)
        lines, kept = [], 0
        for l in script["lines"]:
            lid = line_id(l)
            l = {"n": l["n"], "id": lid, **{k: v for k, v in l.items() if k != "n"}}
            if old_n.get(lid):
                l["keep"] = {"request": base[0], "n": old_n[lid].pop(0)}
                kept += 1
            lines.append(l)
        req = {
            "request_id": rid,
            "kind": "audiobook_chapter",
            "book": bible["title"],
            "chapter": ch,
            "title": script["title"],
            "output": f"results/{rid}_ch-{ch:02d}.mp3",
            "tags": {"title": f"Chapter {ch}: {script['title']}", "album": bible["title"],
                     "artist": bible.get("author", ""), "track": ch},
            "voices": {v: cast[v] for v in script["voices"]},
            "line_store": "results/lines/",
            "lines": lines,
        }
        if base:
            req["patch_of"] = base[0]
        (reqdir / f"{rid}.json").write_text(json.dumps(req, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
        new.append({"request_id": rid, "chapter": ch, "title": script["title"], "lines": len(lines),
                    "line_ids": [l["id"] for l in lines]})
        if base:
            print(f"{rid}: ch {ch} {script['title']} ({len(lines)} lines: {kept} unchanged from {base[0]}, "
                  f"{len(lines) - kept} to render)")
        else:
            print(f"{rid}: ch {ch} {script['title']} ({len(lines)} lines, all to render: no baseline)")

    (STAGE / "cast.json").write_text(json.dumps(cast, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    (STAGE / "README.md").write_text((AUDIO / "drive-README.md").read_text(encoding="utf-8"), encoding="utf-8")

    if not a.push:
        print(f"dry run: staged in {STAGE}; nothing uploaded")
        return
    if not new:
        print("nothing new to queue")
        return
    rclone("copy", str(STAGE / "README.md"), f"{dest}/")
    rclone("copy", str(STAGE / "cast.json"), f"{dest}/")
    rclone("copy", str(reqdir), f"{dest}/requests/", "--transfers", "8")
    rclone("mkdir", f"{dest}/results")
    queue["requests"] += new
    QUEUE.write_text(json.dumps(queue, indent=1) + "\n")
    print(f"pushed {len(new)} requests to {dest}/requests/")


if __name__ == "__main__":
    main()
