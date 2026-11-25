#!/usr/bin/env python3
"""Review preparation: the per-chapter review round, made cheap. (Stage tracking is pipeline.py.)

    chapter.py prepare N [--also a,b]  rebuild presence, check the digest, write the repeat candidates and
                                       each character's witness slice, and print who to run, how, and why
    chapter.py arc N                   end-of-arc review plan: batch runs per character, arc-level checks,
                                       compaction
    chapter.py ledgers [A-B]           which characters' ledgers lack rows for chapters they're in

The lifecycle (what to do after each chapter, at the end of an arc, then audio and comic) is in
docs/framework.md. Outputs are derived files under prose/story/working/ (slices/, repeats/): rebuild, don't edit.
"""
import argparse
import contextlib
import hashlib
import io
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import yaml

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import build_presence  # noqa: E402  (the CAST of reviewable characters and their aliases)
import repeats  # noqa: E402

ROOT = TOOLS.parents[2]
STORY = ROOT / "prose" / "story"
CHAPTERS = ROOT / "prose" / "chapters"
WORKING = STORY / "working"
STATE_FILE = WORKING / "pipeline.json"
SLICES = WORKING / "slices"
DIGESTS = WORKING / "digests"
CHARS = STORY / "characters"
RAW = CHARS / "reviews" / "raw"
AGENTS = ROOT / ".claude" / "agents"

# --- config and files ------------------------------------------------------------------------------


def cfg():
    return yaml.safe_load((TOOLS / "pipeline.yaml").read_text(encoding="utf8"))


def ch_path(n):
    return CHAPTERS / f"ch-{n:02d}.md"


def chapter_numbers():
    return sorted(int(re.search(r"(\d+)", p.stem).group(1)) for p in CHAPTERS.glob("ch-*.md"))


def text_of(n):
    return ch_path(n).read_text(encoding="utf8").replace("\r\n", "\n")


def digest_of(n):
    return hashlib.sha1(text_of(n).encode("utf8")).hexdigest()[:10]


def parse_range(spec, default):
    if not spec:
        return default
    m = re.fullmatch(r"(\d+)(?:-(\d+))?", spec)
    if not m:
        sys.exit(f"bad range {spec!r} (use N or A-B)")
    a = int(m.group(1))
    b = int(m.group(2) or a)
    return [n for n in default if a <= n <= b] or list(range(a, b + 1))


def arc_of(n, arcs):
    return max((a for a, start in arcs.items() if start <= n), default=None)


def arc_range(a, arcs, last):
    starts = sorted(arcs.items())
    for i, (k, s) in enumerate(starts):
        if k == a:
            end = starts[i + 1][1] - 1 if i + 1 < len(starts) else last
            return s, min(end, last)
    sys.exit(f"arc {a} is not in pipeline.yaml")


# --- scenes, paragraphs, character hits -------------------------------------------------------------


def paragraphs(lines):
    """[(first_line, last_line, joined text)] using 1-based file line numbers."""
    out, cur, start = [], [], 0
    for i, line in enumerate(lines, 1):
        if line.strip():
            if not cur:
                start = i
            cur.append(line.strip())
        elif cur:
            out.append((start, i - 1, " ".join(cur)))
            cur = []
    if cur:
        out.append((start, len(lines), " ".join(cur)))
    return out


def scenes(lines):
    """[(first_line, last_line)] split on --- / *** lines (the separators belong to no scene)."""
    out, start = [], 1
    for i, line in enumerate(lines, 1):
        if re.fullmatch(r"\s*(-{3,}|\*{3,})\s*", line):
            if i - 1 >= start:
                out.append((start, i - 1))
            start = i + 1
    if start <= len(lines):
        out.append((start, len(lines)))
    return out


def pattern(word):
    if word in ("Mother", "Father"):  # "Mother Hild", "Father Odo" are someone else
        return rf"\b{word}\b(?! [A-Z][a-z])"
    return rf"\b{re.escape(word)}\b"


def analyse(n):
    """Per reviewable character: paragraphs that name them, by scene, with dialogue noted."""
    lines = text_of(n).splitlines()
    paras = paragraphs(lines)
    scs = scenes(lines)
    result = {}
    for agent, (strong, weak) in build_presence.CAST.items():
        sre = re.compile("|".join(pattern(w) for w in strong)) if strong else None
        wre = re.compile("|".join(pattern(w) for w in weak)) if weak else None
        hits = []
        for a, b, text in paras:
            s = len(sre.findall(text)) if sre else 0
            w = len(wre.findall(text)) if wre else 0
            if s or w:
                hits.append({"a": a, "b": b, "strong": s, "weak": w, "quote": '"' in text})
        scene_ids = sorted({i for h in hits for i, (sa, sb) in enumerate(scs) if sa <= h["a"] <= sb})
        covered = sum(scs[i][1] - scs[i][0] + 1 for i in scene_ids)
        result[agent] = {"hits": hits, "scenes": scene_ids, "covered": covered}
    return lines, scs, result


def classify(info, total_lines, c):
    hits = info["hits"]
    if not hits:
        return "absent"
    quoted = any(h["quote"] for h in hits)
    if len(hits) <= c["review"]["mention_max_paragraphs"] and not quoted:
        return "mention"
    if info["covered"] / max(total_lines, 1) >= c["review"]["full_read_fraction"]:
        return "full"
    return "slice"


def write_slice(n, agent, lines, scs, info):
    d = SLICES / f"ch-{n:02d}"
    d.mkdir(parents=True, exist_ok=True)
    out = [
        f"# Witness slice: ch-{n:02d}.md for {agent}",
        "",
        f"Built by `chapter.py` from ch-{n:02d}.md ({len(lines)} lines, text hash {digest_of(n)}). These are the",
        "scenes where you are named or referred to, complete, with the chapter's own line numbers",
        f"(`NNN|`), so cite them as `ch-{n:02d}.md:NNN`. Scenes you aren't named in are left out; if you",
        f"believe you were in one, view that range of `prose/chapters/ch-{n:02d}.md` and say so.",
        "",
    ]
    skipped = []
    for i, (a, b) in enumerate(scs):
        if i not in info["scenes"]:
            skipped.append(f"{a}-{b}")
            continue
        if skipped:
            out.append(f"[omitted, you aren't in it: lines {', '.join(skipped)}]")
            out.append("")
            skipped = []
        out.append(f"## Scene {i + 1} (lines {a}-{b})")
        out.append("")
        out.extend(f"{ln}| {lines[ln - 1]}" for ln in range(a, b + 1) if lines[ln - 1].strip())
        out.append("")
    if skipped:
        out.append(f"[omitted, you aren't in it: lines {', '.join(skipped)}]")
    (d / f"{agent}.md").write_text("\n".join(out) + "\n", encoding="utf8")
    return d / f"{agent}.md"


# --- digests, agents, ledgers ------------------------------------------------------------------------


def digest_state(n):
    d = DIGESTS / f"ch-{n:02d}.md"
    if not d.exists():
        return "missing"
    m = re.search(r"\((\d+) lines\)", d.read_text(encoding="utf8")[:400])
    return "ok" if m and int(m.group(1)) == len(text_of(n).splitlines()) else "STALE"


def has_agent(name):
    return (AGENTS / f"{name}.md").exists()


def tier_of(name, c):
    for t, names in c["tiers"].items():
        if name in names:
            return t
    return "minor"


def ledger_chapters(name):
    f = CHARS / f"{name}.md"
    if not f.exists():
        return None
    seen = set()
    for m in re.finditer(r"\bCh(?:apters?)?\.? ?(\d+)(?:\s*[-\u2013]\s*(\d+))?", f.read_text(encoding="utf8"), re.I):
        a = int(m.group(1))
        b = int(m.group(2) or a)
        seen.update(range(a, b + 1) if b - a < 40 else [a, b])
    return seen


# --- stamps and status -------------------------------------------------------------------------------


# --- prepare: one chapter's review round -------------------------------------------------------------

PRODUCER = """\
Producer's own pass (you, not an agent): the checklist in prose/story/working/review-checklist.md
(canon, clock, bodies and power, mechanics, everyone accounted for), the callback ledger in
pacing-review.md, threads.md. Then sift the reports into characters/reviews/ch-{n:02d}.md, fix the
prose, run `chapter.py prepare {n}` again and give the diff pass only to what the edits touched."""


def cmd_prepare(a):
    c = cfg()
    n = a.chapter
    if not ch_path(n).exists():
        sys.exit(f"{ch_path(n).name} not found")
    # Derived files first: the presence index from build_presence, then the repeat candidates.
    with contextlib.redirect_stdout(io.StringIO()):
        build_presence.main()
    ds = digest_state(n)
    nrep = repeats.main([str(n)])
    lines, scs, res = analyse(n)
    total = len(lines)
    forced = set(filter(None, (a.also or "").split(",")))
    plan = {"full": [], "slice": [], "mention": [], "absent": [], "no-agent": []}
    for agent, info in res.items():
        mode = classify(info, total, c)
        if agent in forced and mode in ("absent", "mention"):
            mode = "full"
        if mode in ("full", "slice") and not has_agent(agent):
            plan["no-agent"].append(agent)
            continue
        plan[mode].append(agent)
    raw = f"prose/story/characters/reviews/raw/ch-{n:02d}"
    out = [f"# Review plan for ch {n:02d} (generated {datetime.now():%Y-%m-%d %H:%M})", ""]
    out.append(f"Chapter text hash {digest_of(n)}, {total} lines, {len(scs)} scenes. Digest: {ds}. Repeat candidates: {nrep}.")
    if ds != "ok":
        out.append(f"**Digest {ds}: write `prose/story/working/digests/ch-{n:02d}.md` first (later reviewers read it).**")
    out += ["", "## Run these (each writes its report to the path shown)", ""]
    for name in c["always"]:
        extra = f" Read `prose/story/working/repeats/ch-{n:02d}.md` first." if name == "repeat-checker" else ""
        out.append(f"- **{name}** [{tier_of(name, c)}]: review ch {n}.{extra} Report: `{raw}/{name}.md`")
    for mode in ("full", "slice"):
        for agent in sorted(plan[mode], key=lambda x: (tier_of(x, c) != "major", x)):
            info = res[agent]
            share = info["covered"] * 100 // max(total, 1)
            where = (
                f"read the whole chapter ({share}% of it is you)"
                if mode == "full"
                else f"read your slice `{SLICES.relative_to(ROOT).as_posix()}/ch-{n:02d}/{agent}.md` instead of the chapter ({share}% of the lines)"
            )
            if mode == "slice":
                write_slice(n, agent, lines, scs, info)
            strong = sum(h["strong"] for h in info["hits"])
            out.append(
                f"- **{agent}** [{tier_of(agent, c)}]: review ch {n} per _protocol.md; {where}. "
                f"{len(info['scenes'])} scene(s), {strong} named. Report: `{raw}/{agent}.md`"
            )
    if plan["mention"]:
        out += ["", "## Mentioned only: no agent run (check the lines yourself, or add with --also)", ""]
        for agent in plan["mention"]:
            hs = ", ".join(f"{h['a']}" for h in res[agent]["hits"])
            out.append(f"- {agent}: ch-{n:02d}.md line(s) {hs}")
    if plan["no-agent"]:
        out += ["", "## In the chapter but no `.claude/agents` file yet (write one, or note them from the page)", ""]
        out.append("- " + ", ".join(plan["no-agent"]))
    out += ["", "## Not in the chapter", "", "- " + (", ".join(plan["absent"]) or "none"), "", PRODUCER.format(n=n)]
    d = SLICES / f"ch-{n:02d}"
    d.mkdir(parents=True, exist_ok=True)
    (d / "PLAN.md").write_text("\n".join(out) + "\n", encoding="utf8")
    print("\n".join(out))
    print(f"\n(plan saved to {(d / 'PLAN.md').relative_to(ROOT).as_posix()}; when the round is done and the fixes are in: pipeline.py mark {n} reviewed)")


# --- ledgers and arc ---------------------------------------------------------------------------------


def presence_by_chapter(nums, c):
    """{agent: [chapters where they're in a scene (slice/full)]}"""
    out = {}
    for n in nums:
        lines, scs, res = analyse(n)
        for agent, info in res.items():
            if classify(info, len(lines), c) in ("slice", "full"):
                out.setdefault(agent, []).append(n)
    return out


def cmd_ledgers(a):
    c = cfg()
    nums = parse_range(a.range, chapter_numbers())
    pres = presence_by_chapter(nums, c)
    print("Characters present in the range whose ledger has no row for the chapter, and file health:\n")
    for agent in sorted(pres):
        f = CHARS / f"{agent}.md"
        if not f.exists():
            print(f"- {agent}: no character file")
            continue
        seen = ledger_chapters(agent) or set()
        missing = [n for n in pres[agent] if n not in seen]
        size = f.stat().st_size
        flags = []
        if missing:
            flags.append("no row for ch " + ",".join(map(str, missing)))
        if size > c["review"]["ledger_warn_bytes"] and "## Current state" not in f.read_text(encoding="utf8"):
            flags.append(f"{size // 1000} KB with no '## Current state' block")
        print(f"- {agent}: {', '.join(flags) if flags else 'ok'}")


def cmd_arc(a):
    c = cfg()
    nums = chapter_numbers()
    first, last = arc_range(a.arc, c["arcs"], nums[-1])
    rng = [n for n in nums if first <= n <= last]
    print(f"# Arc {a.arc} review plan: ch {first}-{last} ({len(rng)} written)\n")
    print("Run `pipeline.py arc-end N` for the status and the sign-off checklist; this is the review-side plan.\n")
    pres = presence_by_chapter(rng, c)
    print("## 1. Batch character reviews (one agent per character, whole range, ledger rows for each chapter)\n")
    for agent in sorted(pres, key=lambda x: (tier_of(x, c) != "major", x)):
        chs = pres[agent]
        note = "" if has_agent(agent) else "  [NO AGENT FILE]"
        print(f"- **{agent}** [{tier_of(agent, c)}]: ch {','.join(map(str, chs))}{note}")
    print("\nPrompt: \"Review ch X-Y per _protocol.md, batch run: do steps 0-2 once, then each chapter in order, "
          "using your witness slices in prose/story/working/slices/ch-NN/<you>.md where they exist. One report "
          "with a section per chapter.\" Run `chapter.py prepare N` for each chapter first so the slices exist.\n")
    print("## 2. Arc-level checks\n")
    print("- first-reader cold read of the arc: from the reader state, using digests for earlier arcs; "
          "report what a reader would have forgotten by now.")
    print("- repeat-checker across the arc: refrains and rituals (update repeats-register.md), scene shapes, tics.")
    print("- Callback ledger (pacing-review.md): every plant in the arc paid, parked or dropped on purpose?")
    print("- threads.md: move every paid thread to the ledger; list the ones still open into the next arc.")
    print("- Timeline and ages (ending-and-arcs.md): do the arc's days and ages still add up?")
    print("- World files (power-and-seal, court, wartime-logistics...): anything the prose settled and the bible lacks.\n")
    print("## 3. Compaction (keeps the per-chapter cost flat)\n")
    cmd_ledgers(argparse.Namespace(range=f"{first}-{last}"))
    print("\n- Each major character: replace the arc's per-chapter ledger rows with a `## Current state (as of ch "
          f"{last})` block (about 1 KB: what they know, suspect, hold to, and their standing relationships) and an "
          "`## Arc N summary` paragraph. Keep the old rows below an 'Archive' heading; reviewers read the "
          "state block and search the archive.")
    print("- first-reader.md: collapse the arc's rows into a reader-state summary (about 1000 words).")
    print("- Move every still-open 'Holding to' line into the promises list; drop the ones that paid.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("chapter", type=int)
    p.add_argument("--also", help="comma list of agents to include even if the chapter barely names them (cost to others)")
    p.set_defaults(fn=cmd_prepare)
    p = sub.add_parser("arc")
    p.add_argument("arc", type=int)
    p.set_defaults(fn=cmd_arc)
    p = sub.add_parser("ledgers")
    p.add_argument("range", nargs="?")
    p.set_defaults(fn=cmd_ledgers)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
