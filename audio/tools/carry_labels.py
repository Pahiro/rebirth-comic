#!/usr/bin/env python3
"""Carry voice labels from an old chapter to a rewrite chapter (matching quotes by text).

    carry_labels.py NN [NN...]     # writes audio/labels/rw-NN.todo.txt: carried labels, plus new quotes marked TODO

Old chapters come from the numbering map below. A quote is carried only when its text is identical; the rest are
listed as `qN TODO` for labelling by hand. @directives whose text still exists are carried too.
"""
import difflib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import parse_labels, plain  # noqa: E402
from segment import segment  # noqa: E402

LABELS = Path(__file__).resolve().parents[1] / "labels"


def old_for(n):
    """Old chapters whose quotes chapter n of the rewrite may reuse."""
    if n <= 10:
        return [n]
    if n in (11, 12):
        return [11]
    if n <= 30:
        return [n - 1] if n != 13 else [12, 11]
    if n <= 33:
        return [30, 31, 32, 33, 34]
    return [n + 1]


def carry(n):
    new = segment(f"rw-{n:02d}")
    qs = [s for s in new if s["kind"] == "quote"]
    narr = [plain(s["text"]) for s in new if s["kind"] == "narration"]
    got, directives, narrator = {}, [], None
    for old in old_for(n):
        ch = f"ch-{old:02d}"
        nar, sw, ln, quotes, paras = parse_labels(LABELS / f"{ch}.txt")
        narrator = narrator or nar
        oq = [s for s in segment(ch) if s["kind"] == "quote"]
        sm = difflib.SequenceMatcher(None, [s["text"] for s in oq], [s["text"] for s in qs], autojunk=False)
        for a, b, size in sm.get_matching_blocks():
            for k in range(size):
                got.setdefault(qs[b + k]["id"], quotes[oq[a + k]["id"]])
        for tag, items in (("switch", sw), ("line", ln), ("para", paras)):
            for it in items:
                if any(it["text"] in t for t in narr):
                    directives.append(f'@{tag} "{it["text"]}" {it["voice"]}' + (f' | {it["direction"]}' if it["direction"] else ""))
                else:
                    directives.append(f'# LOST @{tag} "{it["text"]}" {it["voice"]} | {it["direction"]}')
    out = [f"@narrator {narrator}"] + directives
    todo = 0
    for s in qs:
        q = got.get(s["id"])
        if q:
            out.append(f'{s["id"]} {q["voice"]}' + (f' | {q["direction"]}' if q["direction"] else ""))
        else:
            out.append(f'{s["id"]} TODO')
            todo += 1
    dest = LABELS / f"rw-{n:02d}.{'todo.' if todo else ''}txt"
    dest.write_text("\n".join(out) + "\n", encoding="utf-8")
    lost = sum(d.startswith("# LOST") for d in directives)
    print(f"{n}: {len(qs)} quotes, {todo} to label, {lost} directives lost")


if __name__ == "__main__":
    for a in sys.argv[1:]:
        carry(int(a))
