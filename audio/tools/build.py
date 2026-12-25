#!/usr/bin/env python3
"""Build the audio script for a chapter from its prose and its voice labels.

    build.py ch-20          # check and write audio/scripts/ch-20.json
    build.py rw-11          # new chapter 11 of the rewrite (prose/rewrite/ch-11.md, labels/rw-11.txt)
    build.py all            # every chapter that has a labels file

Inputs:
  prose/chapters/ch-NN.md       the prose (canon, read verbatim)
  audio/labels/ch-NN.txt      who reads each quote, plus directives
  audio/cast.yaml             the voices

Labels file:
  @narrator VOICE                         narrator for the chapter (default WREN_NARRATOR)
  @switch "exact text" VOICE              the narrator becomes VOICE from this text on (it may sit
                                          mid-paragraph; the segment is split there)
  @line "exact text" VOICE | direction    a phrase inside the narration read by VOICE (italic
                                          remembered speech, a song...). Asterisks are ignored.
  @para "opening words" VOICE | direction a whole narration paragraph starting with these words
                                          read by VOICE (a letter, a document read aloud).
  qN VOICE | direction                    one quote
  qA-B VOICE | direction                  a run of quotes
  NARRATOR as a voice means "whoever is narrating here".
Every quote must be labelled; the build stops otherwise.
"""
import json
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from segment import segment  # noqa: E402

AUDIO = Path(__file__).resolve().parents[1]
ROOT = AUDIO.parent
PAUSE_PARA = 0.5
PAUSE_SCENE = 2.0
PAUSE_TITLE = 1.5


def parse_labels(path):
    narrator, switches, lines, quotes = "WREN_NARRATOR", [], [], {}
    paras = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        head, _, direction = line.partition("|")
        head, direction = head.strip(), direction.strip()
        if head.startswith("@narrator"):
            narrator = head.split()[1]
        elif head.startswith("@para"):
            m = re.match(r'@para\s+"(.+)"\s+(\S+)$', head)
            if not m:
                sys.exit(f"{path.name}: bad directive: {raw}")
            paras.append({"text": m.group(1), "voice": m.group(2), "direction": direction})
        elif head.startswith("@switch") or head.startswith("@line"):
            m = re.match(r'@(switch|line)\s+"(.+)"\s+(\S+)$', head)
            if not m:
                sys.exit(f"{path.name}: bad directive: {raw}")
            (switches if m.group(1) == "switch" else lines).append(
                {"text": m.group(2), "voice": m.group(3), "direction": direction})
        else:
            m = re.match(r"q(\d+)(?:-(\d+))?\s+(\S+)$", head)
            if not m:
                sys.exit(f"{path.name}: bad label: {raw}")
            a = int(m.group(1))
            b = int(m.group(2) or a)
            for n in range(a, b + 1):
                if f"q{n}" in quotes:
                    sys.exit(f"{path.name}: q{n} labelled twice")
                quotes[f"q{n}"] = {"voice": m.group(3), "direction": direction}
    return narrator, switches, lines, quotes, paras


def plain(text):
    return text.replace("*", "")


def stressed(text):
    return [w for w in re.findall(r"\*([^*]+)\*", text.replace("**", ""))]


def split_at(segs, needle, make):
    """Split the narration segment containing needle (ignoring asterisks) into before/needle/after."""
    for i, s in enumerate(segs):
        if s["kind"] != "narration":
            continue
        txt = s["text"]
        # Map positions in the asterisk-free text back to the original.
        keep = [j for j, ch in enumerate(txt) if ch != "*"]
        flat = "".join(txt[j] for j in keep)
        k = flat.find(needle)
        if k < 0:
            continue
        start = keep[k]
        end = keep[k + len(needle) - 1] + 1
        while end < len(txt) and txt[end] == "*":
            end += 1
        while start > 0 and txt[start - 1] == "*":
            start -= 1
        before, mid, after = txt[:start].rstrip(), txt[start:end], txt[end:].lstrip()
        new = []
        if before:
            new.append({**s, "text": before})
        new.append(make({**s, "text": mid}))
        if after:
            new.append({**s, "text": after})
        segs[i:i + 1] = new
        return
    sys.exit(f"text not found in narration: {needle!r}")


def build(chapter):
    cast = yaml.safe_load((AUDIO / "cast.yaml").read_text(encoding="utf-8"))["voices"]
    narrator, switches, lines, quotes, paras = parse_labels(AUDIO / "labels" / f"{chapter}.txt")
    segs = segment(chapter)
    for pa in paras:
        hits = [s for s in segs if s["kind"] == "narration" and plain(s["text"]).startswith(pa["text"])]
        if len(hits) != 1:
            sys.exit(f"{chapter}: @para {pa['text']!r} matched {len(hits)} paragraphs")
        hits[0].update(voice=pa["voice"], direction=pa["direction"])

    missing = [s["id"] for s in segs if s["kind"] == "quote" and s["id"] not in quotes]
    extra = set(quotes) - {s["id"] for s in segs if s["kind"] == "quote"}
    if missing or extra:
        sys.exit(f"{chapter}: unlabelled {missing} / labels for missing quotes {sorted(extra)}")

    for ln in lines:
        split_at(segs, ln["text"], lambda s, ln=ln: {**s, "voice": ln["voice"], "direction": ln["direction"]})
    for sw in switches:
        split_at(segs, sw["text"], lambda s, sw=sw: {**s, "switch": sw["voice"]})

    out, current = [], narrator
    for s in segs:
        if "switch" in s:
            current = s["switch"]
        if s["kind"] == "break":
            if out:
                out[-1]["pause_after"] = PAUSE_SCENE
            continue
        if s["kind"] == "title":
            m = re.match(r"Chapter (\d+):\s*(.+)", s["text"])
            out.append({"voice": current, "role": "title", "text": f"Chapter {int(m.group(1))}. {m.group(2)}."
                        if m else s["text"], "pause_after": PAUSE_TITLE, "para": s["para"]})
            continue
        if s["kind"] == "quote":
            q = quotes[s["id"]]
            voice = current if q["voice"] == "NARRATOR" else q["voice"]
            line = {"voice": voice, "role": "dialogue" if q["voice"] != "NARRATOR" else "narration",
                    "text": s["text"], "direction": q["direction"], "quote": s["id"], "para": s["para"]}
        else:
            voice = s.get("voice", current)
            line = {"voice": voice, "role": "narration" if voice == current else "dialogue",
                    "text": s["text"], "direction": s.get("direction", ""), "para": s["para"]}
        if voice not in cast:
            sys.exit(f"{chapter}: unknown voice {voice}")
        if cast[voice].get("effects"):
            line["effects"] = cast[voice]["effects"]
        prev = out[-1] if out else None
        # Merge with the previous line when it's the same voice in the same paragraph, same direction.
        if (prev and prev["voice"] == line["voice"] and prev["role"] == line["role"]
                and prev["para"] == line["para"] and prev.get("direction", "") == line.get("direction", "")
                and "pause_after" not in prev):
            prev["text"] = f"{prev['text']} {line['text']}"
            prev.setdefault("quotes", [prev.pop("quote")] if "quote" in prev else [])
            if "quote" in line:
                prev["quotes"].append(line["quote"])
            continue
        if prev and prev["para"] != line["para"] and "pause_after" not in prev:
            prev["pause_after"] = PAUSE_PARA
        out.append(line)

    for i, ln in enumerate(out, 1):
        ln["n"] = i
        ln["text"] = ln["text"].replace("  ", " ").strip()
        ln["stress"] = [w for w in stressed(ln["text"]) if w.strip(' "') != plain(ln["text"]).strip(' "')]
        ln["text"] = plain(ln["text"])
        ln.pop("para", None)
        if not ln.get("direction"):
            ln.pop("direction", None)
        if not ln["stress"]:
            ln.pop("stress")
        ln.setdefault("pause_after", 0.25)
    num = int(chapter.split("-")[1])
    title = re.match(r"Chapter \d+\.\s*(.+)\.", out[0]["text"]).group(1) if out[0]["role"] == "title" else ""
    voices = sorted({ln["voice"] for ln in out})
    script = {"chapter": num, "title": title, "voices": voices, "lines": [
        {k: ln[k] for k in ("n", "voice", "role", "text", "stress", "direction", "effects", "pause_after")
         if k in ln} for ln in out]}
    dest = AUDIO / "scripts" / f"{chapter}.json"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(script, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    words = sum(len(ln["text"].split()) for ln in out)
    print(f"{chapter}: {len(out)} lines, {words} words, voices: {', '.join(voices)}")


if __name__ == "__main__":
    targets = sys.argv[1:]
    if targets == ["all"]:
        targets = sorted(p.stem for p in (AUDIO / "labels").glob("ch-*.txt"))
    for t in targets:
        build(t)
