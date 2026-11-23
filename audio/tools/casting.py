#!/usr/bin/env python3
"""Build the casting page, where Bennet picks a take (A/B) for each voice from Instinct's samples.

    casting.py              # update audio/casting/voices.json, write audio/casting/index.html
    casting.py --decisions decisions.json --approve
                            # apply picks read from the page's database (see below)

Inputs:
  audio/casting/voices.json        every voice ever sampled: brief, lines read, takes, approval (kept in git)
  audio/casting/template.html      the page; __VOICES__ is replaced with voices.json
  audio/cast.yaml                  the truth for approvals (approved.engine_voice / approved.sample)
  audio/handoff/samples/requests/  newly queued sample requests (staging, rebuilt by samples.py)
  audio/results/samples/           takes pulled from Drive (not in git):
      rclone copy "comics:Comic Handoff/Rebirth Comic/audio/results/samples/" audio/results/samples/

Output:
  audio/casting/index.html         publish it as the "Seven Held the World Casting" artifact
                                   (https://claude.ai/artifact/UaTL1wMsG1WyaUfKz9iN3N), with each
                                   undecided take as a supporting file: published path samples/<name>,
                                   source audio/results/samples/<name>. The script prints that list.
                                   Approved takes are already published there and are kept.

Picks: the page saves each choice to its database, collection "decisions", one doc per voice:
{voice, request, choice: "A" | "B" | "redo" | null, engine, file, note}. Read them with the
ArtifactData tool (list "decisions"), save the docs as a JSON list, and run --decisions FILE: it
prints what it would do; with --approve it runs samples.py --approve for each A/B pick (which
writes cast.yaml and re-sends cast.json). "redo" picks go back to samples.py with --notes.
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import yaml

AUDIO = Path(__file__).resolve().parents[1]
CAST = AUDIO / "casting"
SAMPLES = AUDIO / "results" / "samples"
ARTIFACT = "https://claude.ai/artifact/UaTL1wMsG1WyaUfKz9iN3N"


def load(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def chapters_by_voice():
    out = {}
    for p in sorted((AUDIO / "scripts").glob("ch-*.json")):
        s = json.loads(p.read_text(encoding="utf-8"))
        for v in s["voices"]:
            out.setdefault(v, []).append(s["chapter"])
    return out


def takes_for(req, voice, files):
    out = []
    for f in files:
        m = re.match(rf"{re.escape(req)}_{re.escape(voice)}_([AB])_(\w+)\.mp3$", f)
        if m:
            out.append({"take": m.group(1), "engine": m.group(2).capitalize(), "file": "samples/" + f})
    return out


def build():
    voices = load(CAST / "voices.json", [])
    by_id = {v["id"]: v for v in voices}
    cast = yaml.safe_load((AUDIO / "cast.yaml").read_text(encoding="utf-8"))["voices"]
    chs = chapters_by_voice()
    files = sorted(os.listdir(SAMPLES)) if SAMPLES.exists() else []

    # New or re-sampled voices from the staged requests.
    for p in sorted((AUDIO / "handoff" / "samples" / "requests").glob("s-*.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        vid, b = r["voice"], r["brief"]
        v = by_id.get(vid)
        if v is None:
            v = {"id": vid, "main": False}
            voices.insert(0, v)
            by_id[vid] = v
        elif v.get("req") != r["request_id"] and v.get("takes"):
            v["tried"] = sorted({*v.get("tried", []), *(t["engine"] for t in v["takes"])})
        v.update({"req": r["request_id"], "who": b["who"], "age": str(b.get("age", "")), "brief": b["voice"],
                  "lines": [{"ch": l.get("chapter"), "dir": l.get("direction", ""), "text": l["text"]}
                            for l in r.get("lines", [])]})
        v.pop("approved", None)

    publish = []
    for v in voices:
        v["chapters"] = chs.get(v["id"], v.get("chapters", []))
        found = takes_for(v["req"], v["id"], files)
        if found:
            v["takes"] = found
        v.setdefault("takes", [])
        a = cast.get(v["id"], {}).get("approved")
        if a:
            v["approved"] = {"engine": a["engine_voice"], "file": a["sample"].replace("results/", "", 1)}
            v.pop("tried", None)
            v.pop("why", None)
        else:
            v.pop("approved", None)
            publish += [t["file"] for t in v["takes"]]

    (CAST / "voices.json").write_text(json.dumps(voices, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    page = (CAST / "template.html").read_text(encoding="utf-8")
    data = json.dumps(voices, ensure_ascii=False).replace("</", "<\\/")
    (CAST / "index.html").write_text(page.replace("__VOICES__", data), encoding="utf-8")

    open_ = [v for v in voices if not v.get("approved")]
    print(f"{len(voices)} voices, {len(open_)} to decide: "
          + ", ".join(f"{v['id']} ({len(v['takes'])} takes)" for v in open_))
    print(f"wrote {CAST / 'index.html'}; publish to {ARTIFACT} with these files:")
    print(json.dumps({f: f"audio/results/{f}" for f in publish}, indent=1))


def apply(decisions_file, go):
    voices = {v["id"]: v for v in load(CAST / "voices.json", [])}
    notes = {}
    for d in json.loads(Path(decisions_file).read_text(encoding="utf-8")):
        d = d.get("data", d)
        vid, choice = d.get("voice"), d.get("choice")
        v = voices.get(vid)
        if not v or v.get("approved") or not choice:
            continue
        if choice in ("A", "B"):
            t = next((t for t in v["takes"] if t["take"] == choice), None)
            if not t:
                print(f"{vid}: take {choice} not found, skipped")
                continue
            cmd = [sys.executable, str(AUDIO / "tools" / "samples.py"), "--approve", vid, t["engine"],
                   "results/" + t["file"]]
            print(" ".join(cmd[1:]))
            if go:
                subprocess.run(cmd, check=True)
        elif choice == "redo":
            notes[vid] = {"note": d.get("note", ""), "tried": [t["engine"] for t in v["takes"]]}
    if notes:
        print("redo (samples.py VOICES --notes FILE --push):", json.dumps(notes, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--decisions")
    ap.add_argument("--approve", action="store_true")
    a = ap.parse_args()
    if a.decisions:
        apply(a.decisions, a.approve)
    else:
        build()
