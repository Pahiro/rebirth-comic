#!/usr/bin/env python3
"""Split a prose chapter (prose/chapters/ch-NN.md) into narration and dialogue segments.

The prose stays verbatim: the audio script only says who reads each piece and how.

    segment.py view ch-20      # print the chapter with numbered quotes (q1, q2...) for labelling
    segment.py json ch-20      # print the raw segments as JSON

Quotes are straight double quotes. A paragraph that ends inside an open quote continues the quote
into the next paragraph (standard prose convention, the next paragraph reopens with a quote mark).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "prose" / "chapters"
REWRITE = ROOT / "prose" / "rewrite"


def source(chapter):
    """ch-NN is canon (prose/chapters); rw-NN is the rewrite's draft of new chapter NN (prose/rewrite/ch-NN.md)."""
    if chapter.startswith("rw-"):
        return REWRITE / f"ch-{chapter[3:]}.md"
    return SOURCE / f"{chapter}.md"


def paragraphs(text):
    paras, cur = [], []
    for line in text.splitlines():
        if line.strip():
            cur.append(line.strip())
        elif cur:
            paras.append(" ".join(cur))
            cur = []
    if cur:
        paras.append(" ".join(cur))
    return paras


def segment(chapter):
    text = source(chapter).read_text(encoding="utf-8")
    segs = []
    qn = 0
    for pi, para in enumerate(paragraphs(text)):
        if para.startswith("#"):
            segs.append({"kind": "title", "text": para.lstrip("#").strip(), "para": pi})
            continue
        if re.fullmatch(r"-{3,}|\*{3,}", para):
            segs.append({"kind": "break", "text": "", "para": pi})
            continue
        # Dragon speech is set in bold: **"..."**. Mark it, then drop the bold markers.
        para = para.replace('**"', '"\x01').replace('"**', '"')
        # Split on quote marks. Even pieces are narration, odd pieces are inside quotes.
        parts = para.split('"')
        for k, piece in enumerate(parts):
            inside = k % 2 == 1
            if not piece.strip():
                continue
            if inside:
                qn += 1
                seg = {"kind": "quote", "id": f"q{qn}", "text": f'"{piece.lstrip(chr(1))}"', "para": pi}
                if piece.startswith("\x01"):
                    seg["bold"] = True
                # The closing quote may be missing when the speech runs on into the next paragraph.
                segs.append(seg)
            else:
                segs.append({"kind": "narration", "text": piece.strip(), "para": pi})
    return segs


def view(chapter):
    segs = segment(chapter)
    by_para = {}
    for s in segs:
        by_para.setdefault(s["para"], []).append(s)
    out = []
    for pi in sorted(by_para):
        row = by_para[pi]
        if row[0]["kind"] == "title":
            out.append(f"## {row[0]['text']}")
        elif row[0]["kind"] == "break":
            out.append("---")
        elif not any(s["kind"] == "quote" for s in row):
            t = row[0]["text"]
            out.append(f"  . {t[:110]}{'…' if len(t) > 110 else ''}")
        else:
            out.append(" ".join(
                (f"[{s['id']}{'*' if s.get('bold') else ''}]{s['text']}" if s["kind"] == "quote" else s["text"])
                for s in row))
    return "\n".join(out)


if __name__ == "__main__":
    mode, chapter = sys.argv[1], sys.argv[2]
    if mode == "view":
        print(view(chapter))
    else:
        print(json.dumps(segment(chapter), ensure_ascii=False, indent=1))
