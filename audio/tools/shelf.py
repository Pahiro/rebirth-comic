#!/usr/bin/env python3
"""Deliver finished chapters from Instinct's Drive results to the AudiobookShelf library.

    shelf.py            # deliver whatever is ready, once
    shelf.py --watch    # keep checking every 2 minutes until every queued chapter is on the shelf

For each chapter, only its newest request in audio/queue.json counts. When that request's MP3 is in
the Drive results folder and isn't on the shelf yet, it is pulled into audio/results/ and copied to
the library as "NN - Title.mp3" (replacing the older take). audio/shelf.json records which request
each shelf file came from. A results/<id>_ch-NN.failed.txt from Instinct is reported, not delivered.

Library: AudiobookShelf (LXC 102) on the Proxmox host; its disk is the host's /media/shared/usb.
"""
import argparse
import json
import shlex
import subprocess
import sys
import time
from pathlib import Path

import yaml

AUDIO = Path(__file__).resolve().parents[1]
ROOT = AUDIO.parent
HOST = "root@192.168.1.199"
SHELF = "/media/shared/usb/downloads/audiobooks/Bennet/Seven Held the World"
LEDGER = AUDIO / "shelf.json"
LOCAL = AUDIO / "results"
# (list in queue.json, file stem, library folder, ledger). The rewrite has its own folder, beside the old edition.
seen_other = set()
EDITIONS = [("requests", "ch", SHELF, LEDGER),
            ("rewrite", "rw", SHELF + " (rewrite)", AUDIO / "shelf-rewrite.json")]


def remote():
    bible = yaml.safe_load((ROOT / "comic" / "bible.yaml").read_text(encoding="utf-8"))
    return f"comics:Comic Handoff/{bible['handoff_folder']}/audio/results"


def run(*cmd, **kw):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, **kw)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(cmd, 124, "", f"timed out after {kw.get('timeout')}s")


def say(msg):
    print(msg, flush=True)


def once(seen_failed, only=None):
    return all([deliver(seen_failed, *e) for e in EDITIONS if not only or e[1] == only])


def deliver(seen_failed, key, stem, SHELF, LEDGER):
    queue = json.loads((AUDIO / "queue.json").read_text()).get(key, [])
    if not queue:
        return True
    newest = {}
    for r in queue:
        newest[r["chapter"]] = r          # later entries win
    ledger = json.loads(LEDGER.read_text()) if LEDGER.exists() else {}
    r = run("rclone", "lsf", "--max-depth", "1", remote() + "/", timeout=120)
    if r.returncode:
        say(f"rclone list failed, will retry: {r.stderr.strip()[-200:]}")
        return False
    present = set(r.stdout.split())
    pending = []
    for ch, req in sorted(newest.items()):
        rid = req["request_id"]
        if ledger.get(str(ch)) == rid:
            continue
        name = f"{rid}_{stem}-{ch:02d}.mp3"
        fail = f"{rid}_{stem}-{ch:02d}.failed.txt"
        if fail in present:
            if fail not in seen_failed:
                seen_failed.add(fail)
                txt = run("rclone", "cat", f"{remote()}/{fail}", timeout=60).stdout.strip()
                say(f"FAILED {rid} ch {ch}: {txt[:300]}")
            continue
        if name not in present:
            # Instinct sometimes uploads only a split or lower-bitrate copy. Say so once instead of waiting in silence.
            other = sorted(f for f in present if f.startswith(f"{rid}_{stem}-{ch:02d}") and ".mp3" in f)
            if other and rid not in seen_other:
                seen_other.add(rid)
                say(f"waiting for {name}; so far only {', '.join(other)}")
            pending.append(ch)
            continue
        LOCAL.mkdir(exist_ok=True)
        r = run("rclone", "copyto", f"{remote()}/{name}", str(LOCAL / name), timeout=600)
        if r.returncode:
            say(f"download of {name} failed, will retry: {r.stderr.strip()[-200:]}")
            pending.append(ch)
            continue
        dest = f"{SHELF}/{ch:02d} - {req['title']}.mp3"
        tmp = f"{SHELF}/.incoming-{name}"
        r = run("ssh", "-o", "BatchMode=yes", HOST, f"mkdir -p {shlex.quote(SHELF)}", timeout=60)
        if not r.returncode:
            r = run("scp", "-q", "-o", "BatchMode=yes", str(LOCAL / name), f"{HOST}:{tmp}", timeout=600)
        if not r.returncode:
            r = run("ssh", "-o", "BatchMode=yes", HOST,
                    f"mkdir -p {shlex.quote(SHELF)} && chmod 666 {shlex.quote(tmp)} && mv -f {shlex.quote(tmp)} {shlex.quote(dest)}", timeout=60)
        if r.returncode:
            say(f"copy of {name} to the shelf failed, will retry: {r.stderr.strip()[-200:]}")
            pending.append(ch)
            continue
        ledger[str(ch)] = rid
        LEDGER.write_text(json.dumps(dict(sorted(ledger.items(), key=lambda kv: int(kv[0]))), indent=1) + "\n")
        say(f"shelved ch {ch} {req['title']} ({rid})")
    waiting = [c for c in pending if f"{newest[c]['request_id']}_{stem}-{c:02d}.failed.txt" not in seen_failed]
    return not waiting


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--watch", action="store_true")
    ap.add_argument("--every", type=int, default=120)
    ap.add_argument("--only", choices=["ch", "rw"], help="one edition: ch = the old one, rw = the rewrite")
    a = ap.parse_args()
    failed = set()
    while True:
        done = once(failed, a.only)
        if done:
            say("all queued chapters are on the shelf" + (f" (failed: {len(failed)})" if failed else ""))
            return
        if not a.watch:
            return
        time.sleep(a.every)


if __name__ == "__main__":
    sys.exit(main())
