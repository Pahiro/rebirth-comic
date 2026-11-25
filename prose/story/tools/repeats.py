#!/usr/bin/env python3
"""Mechanical repeat prefilter: find verbatim phrases in chapter N that also occur earlier.

    python3 prose/story/tools/repeats.py 44            # write working/repeats/ch-44.md
    python3 prose/story/tools/repeats.py 44 --min-words 7

It finds exact repeats only (a run of words shared with an earlier chapter, or an earlier place in the
same chapter). Judging them (a ritual, a callback, a tic or a slip) is the `repeat-checker` agent's job.
It reads this file instead of searching for each phrase itself, and spends its effort on repeats of
*meaning*, which no script can find. Cost here is flat: one pass over the prose, no model.
"""
import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CHAPTERS = ROOT / "prose" / "chapters"
OUT_DIR = ROOT / "prose" / "story" / "working" / "repeats"
REGISTER = ROOT / "prose" / "story" / "characters" / "repeats-register.md"

SHINGLE = 5
STOP = set(
    "the a an and of to in on at it was he she i you her his my me we they them that this with for as but "
    "not had have is be were by from or so if there then than what when who which would could said up out "
    "no all one its our your their him do did are been into over like just now".split()
)


def tokenize(text):
    """[(word, line_no)] with curly quotes and markdown asterisks removed."""
    text = text.replace("\u2019", "'").replace("\u2018", "'").replace("*", "")
    out = []
    for ln, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("#"):
            continue
        for m in re.finditer(r"[A-Za-z']+", line):
            out.append((m.group(0).lower().strip("'"), ln))
    return [t for t in out if t[0]]


def chapter_no(path):
    return int(re.search(r"(\d+)", path.stem).group(1))


def load(upto):
    chapters = {}
    for p in sorted(CHAPTERS.glob("ch-*.md")):
        n = chapter_no(p)
        if n <= upto:
            chapters[n] = tokenize(p.read_text(encoding="utf8"))
    return chapters


def find_runs(chapters, n, min_words):
    cur = chapters[n]
    words = [w for w, _ in cur]
    index = defaultdict(list)  # shingle -> [(chapter, token position)]
    for c, toks in chapters.items():
        ws = [w for w, _ in toks]
        for i in range(len(ws) - SHINGLE + 1):
            if c < n or c == n:
                index[tuple(ws[i : i + SHINGLE])].append((c, i))
    active = {}  # (chapter, diagonal) -> (start index i, earlier start pos)
    runs = []  # (i_start, i_end_exclusive_of_shingle, chapter, earlier_pos_start)
    for i in range(len(words) - SHINGLE + 1):
        seen = set()
        for c, pos in index[tuple(words[i : i + SHINGLE])]:
            if c == n and pos > i - SHINGLE:  # only earlier places in the same chapter
                continue
            key = (c, pos - i)
            seen.add(key)
            if key not in active:
                active[key] = (i, pos)
        for key in [k for k in active if k not in seen]:
            start, pos = active.pop(key)
            runs.append((start, i - 1, key[0], pos))
    last = len(words) - SHINGLE
    for key, (start, pos) in active.items():
        runs.append((start, last, key[0], pos))
    return runs


def build(n, min_words):
    chapters = load(n)
    if n not in chapters:
        sys.exit(f"ch-{n:02d}.md not found")
    cur = chapters[n]
    grouped = defaultdict(list)
    for start, end, c, pos in find_runs(chapters, n, min_words):
        length = end - start + SHINGLE
        span = [w for w, _ in cur[start : start + length]]
        content = [w for w in span if w not in STOP]
        if length < min_words or len(content) < 3 or len(content) / length < 0.35:
            continue
        grouped[(start, length)].append((c, chapters[c][pos][1]))
    register = REGISTER.read_text(encoding="utf8").lower() if REGISTER.exists() else ""
    items = []
    for (start, length), occ in grouped.items():
        phrase = " ".join(w for w, _ in cur[start : start + length])
        items.append(
            {
                "phrase": phrase,
                "lines": (cur[start][1], cur[start + length - 1][1]),
                "words": length,
                "occ": sorted(set(occ)),
                "known": phrase in register,
            }
        )
    items.sort(key=lambda x: (-len(x["occ"]), -x["words"], x["lines"]))
    return items


def merge_overlaps(items):
    """Drop a phrase wholly contained in a longer one at the same place with the same occurrences."""
    keep = []
    for it in items:
        if any(
            o is not it
            and it["phrase"] in o["phrase"]
            and set(it["occ"]) <= set(o["occ"])
            and o["lines"][0] <= it["lines"][0]
            and it["lines"][1] <= o["lines"][1]
            for o in items
        ):
            continue
        keep.append(it)
    return keep


def render(n, items, min_words):
    lines = [
        f"# Repeat candidates for ch {n:02d} (generated)",
        "",
        f"Generated by `prose/story/tools/repeats.py`. Exact word runs of {min_words}+ words (mostly content",
        "words) that also occur earlier, as `ch-NN.md:line`. Candidates only: many are tags, ritual",
        "refrains or deliberate callbacks. `(register)` marks a phrase already in `repeats-register.md`.",
        "Repeats of *meaning* (same beat, same image in other words) are not here; that is your job.",
        "",
    ]
    if not items:
        lines.append("None.")
    for it in items[:80]:
        a, b = it["lines"]
        where = f"ch-{n:02d}.md:{a}" + (f"-{b}" if b != a else "")
        tag = " (register)" if it["known"] else ""
        occ = ", ".join(f"ch-{c:02d}.md:{ln}" for c, ln in it["occ"][:8])
        more = f" (+{len(it['occ']) - 8} more)" if len(it["occ"]) > 8 else ""
        lines.append(f"- \"{it['phrase']}\"{tag}: {where} also at {occ}{more}")
    if len(items) > 80:
        lines.append(f"\n({len(items) - 80} more, lower ranked, not listed.)")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("chapter", type=int)
    ap.add_argument("--min-words", type=int, default=6)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    items = merge_overlaps(build(a.chapter, a.min_words))
    out = Path(a.out) if a.out else OUT_DIR / f"ch-{a.chapter:02d}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(a.chapter, items, a.min_words), encoding="utf8")
    print(f"{out.relative_to(ROOT) if ROOT in out.parents else out}: {len(items)} candidates")
    return len(items)


if __name__ == "__main__":
    main()
