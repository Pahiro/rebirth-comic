#!/usr/bin/env python3
"""Queue voice samples: one request per voice, with real lines from that voice's chapters.

    samples.py                      # every voice that isn't approved yet (dry run)
    samples.py WREN_YOUNG ROOK_CHILD --push
    samples.py --approve WREN_YOUNG Aoede results/samples/s-0003_WREN_YOUNG_A_aoede.mp3

Each request asks for two takes on different engine voices (A and B) so Bennet can pick. When he
approves one, --approve writes it into cast.yaml (engine voice locked) and re-sends cast.json.
"""
import argparse
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from handoff_queue import remote, rclone  # noqa: E402

AUDIO = Path(__file__).resolve().parents[1]
STAGE = AUDIO / "handoff" / "samples"
LOG = AUDIO / "samples.json"

# Who to hear first: the main cast, then the rest in cast.yaml order.
PRIORITY = ["WREN_NARRATOR", "CASSIAN", "WREN_NOVICE", "WREN_YOUNG", "WREN_GIRL", "WREN_CHILD",
            "ROOK_CHILD", "ROOK_TEEN", "VHAROTH", "MARIBEL", "MARIBEL_GIRL", "MARIBEL_CHILD",
            "RUSK", "GAGE", "TAM", "DAGNY", "BRAM", "CORIN", "ODO", "ISOLDE", "EDRIC", "QUILL",
            "HILD", "AGNET", "HALDEN_YOUNG", "HALDEN", "MARTA_FENN", "BRENNA", "CRANE", "CRANE_YOUNG",
            "MERROW", "HOB"]
WORDS = 90        # rough length of a sample, per take
NARRATOR_WORDS = 130


def candidates(voice):
    """All lines this voice speaks, with their chapter, longest first within each direction."""
    out = []
    for f in sorted((AUDIO / "scripts").glob("ch-*.json")):
        s = json.loads(f.read_text(encoding="utf-8"))
        for ln in s["lines"]:
            if ln["voice"] == voice and ln["role"] != "title":
                out.append({"chapter": s["chapter"], **{k: ln[k] for k in ("text", "direction", "stress") if k in ln}})
    return out


def pick(voice, lines):
    narrator = voice in ("WREN_NARRATOR", "CASSIAN") and any(l.get("direction") is None for l in lines)
    budget = NARRATOR_WORDS if narrator else WORDS
    if narrator:
        # A narration paragraph of a good length, then the character's best dialogue.
        pool = sorted([l for l in lines if 40 <= len(l["text"].split()) <= 90],
                      key=lambda l: -len(l["text"].split()))[:1]
        rest = [l for l in lines if l.get("direction")]
    else:
        pool, rest = [], lines
    # Prefer varied directions (different emotions), longer lines, spread over chapters.
    seen_dir, seen_ch = set(), set()
    for l in sorted(rest, key=lambda l: -len(l["text"].split())):
        n = len(l["text"].split())
        if n < 4 or n > 45 or not l["text"].lstrip('"').strip()[:1].isupper():
            continue
        d = (l.get("direction") or "").split(",")[0]
        if d in seen_dir and len(pool) > 1:
            continue
        if sum(len(x["text"].split()) for x in pool) + n > budget:
            continue
        pool.append(l)
        seen_dir.add(d)
        seen_ch.add(l["chapter"])
    if not pool:  # tiny parts: take whatever there is
        pool = lines[:4]
    return sorted(pool, key=lambda l: l["chapter"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("voices", nargs="*")
    ap.add_argument("--push", action="store_true")
    ap.add_argument("--approve", nargs=3, metavar=("VOICE", "ENGINE", "SAMPLE"))
    ap.add_argument("--notes", help="JSON {VOICE: {note, tried: [engines]}}: Bennet's feedback for a redo")
    a = ap.parse_args()
    dest, _ = remote()
    cast_path = AUDIO / "cast.yaml"
    cast = yaml.safe_load(cast_path.read_text(encoding="utf-8"))["voices"]

    if a.approve:
        voice, engine, sample = a.approve
        text = cast_path.read_text(encoding="utf-8")
        line = f"    approved: {{engine_voice: {engine}, sample: {sample}, date: {date.today()}}}\n"
        m = re.search(rf"^  {voice}:\n(    who:.*\n(?:      .*\n)*)", text, re.M)
        if not m:
            sys.exit(f"{voice} not found in cast.yaml")
        text = re.sub(rf"^(  {voice}:\n(?:    who:.*\n(?:      .*\n)*))(    approved:.*\n)?", rf"\g<1>{line}",
                      text, count=1, flags=re.M)
        cast_path.write_text(text, encoding="utf-8")
        cast = yaml.safe_load(text)["voices"]
        (AUDIO / "handoff").mkdir(exist_ok=True)
        (AUDIO / "handoff" / "cast.json").write_text(json.dumps(cast, ensure_ascii=False, indent=1, default=str) + "\n")
        rclone("copy", str(AUDIO / "handoff" / "cast.json"), f"{dest}/")
        print(f"{voice}: approved {engine}; cast.json re-sent")
        return

    notes = json.loads(Path(a.notes).read_text()) if a.notes else {}
    chapters = {}
    for f in (AUDIO / "scripts").glob("ch-*.json"):
        sc = json.loads(f.read_text(encoding="utf-8"))
        for v in sc["voices"]:
            chapters.setdefault(v, set()).add(sc["chapter"])

    def family(v):
        return v if v in ("WREN_NARRATOR", "CASSIAN") else v.split("_")[0]

    def avoid(voice):
        """Engines already locked to a different character who speaks in the same chapters."""
        out = {}
        for k, c in cast.items():
            if k != voice and c.get("approved") and family(k) != family(voice):
                shared = chapters.get(k, set()) & chapters.get(voice, set())
                if shared:
                    out.setdefault(c["approved"]["engine_voice"], []).append(k)
        return out

    log = json.loads(LOG.read_text()) if LOG.exists() else {"requests": []}
    next_id = max([int(r["request_id"][2:]) for r in log["requests"]] or [0]) + 1
    want = a.voices or ([v for v in PRIORITY if v in cast] + [v for v in cast if v not in PRIORITY])
    reqdir = STAGE / "requests"
    reqdir.mkdir(parents=True, exist_ok=True)
    for old in reqdir.glob("*.json"):
        old.unlink()
    new = []
    for voice in want:
        if cast[voice].get("approved"):
            print(f"{voice}: approved ({cast[voice]['approved']['engine_voice']}), skipped")
            continue
        lines = candidates(voice)
        if not lines:
            print(f"{voice}: no lines in any script, skipped")
            continue
        rid = f"s-{next_id:04d}"
        next_id += 1
        req = {
            "request_id": rid,
            "kind": "voice_sample",
            "voice": voice,
            "brief": cast[voice],
            "related": {} if voice.endswith("NARRATOR") else {
                k: v["approved"] for k, v in cast.items()
                if v.get("approved") and k.split("_")[0] == voice.split("_")[0]},
            "avoid_engines": avoid(voice),
            "feedback": notes.get(voice, {}),
            "takes": [
                {"take": "A", "engine_voice": "your first choice for this brief"},
                {"take": "B", "engine_voice": "a clearly different engine voice that also fits"},
                {"rule": "Never reuse an engine in feedback.tried. Avoid every engine in avoid_engines (taken by another character in the same chapters); if nothing else fits, use the one whose listed characters share the fewest scenes with this voice, and say which in voice-map notes."},
            ],
            "output": f"results/samples/{rid}_{voice}_<take>_<engine voice, lower case>.mp3",
            "lines": pick(voice, lines),
        }
        (reqdir / f"{rid}.json").write_text(json.dumps(req, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
        words = sum(len(l["text"].split()) for l in req["lines"])
        new.append({"request_id": rid, "voice": voice})
        print(f"{rid}: {voice} ({len(req['lines'])} lines, {words} words)")
    if not a.push:
        print(f"dry run: staged in {reqdir}")
        return
    rclone("copy", str(reqdir), f"{dest}/samples/requests/", "--transfers", "8")
    rclone("mkdir", f"{dest}/results/samples")
    log["requests"] += new
    LOG.write_text(json.dumps(log, indent=1) + "\n")
    print(f"pushed {len(new)} sample requests")


if __name__ == "__main__":
    main()
