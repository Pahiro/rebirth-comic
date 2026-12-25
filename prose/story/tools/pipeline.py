#!/usr/bin/env python3
"""Pipeline tracker for Untitled Rebirth: what stage is each chapter at, and what to do next.

Run from anywhere:  python3 prose/story/tools/pipeline.py <command> [SPEC ...]

SPEC is a chapter, a range or an arc: 30  |  30-44  |  arc3  |  all   (several allowed).

  status [SPEC]           one row per chapter: digest, review, approval, audio, comic
  changed                 chapters whose prose differs from what was reviewed/approved/queued, and the follow-ups
  review-plan SPEC        which review agents to run for these chapters (from presence), as batch prompts
  mark SPEC reviewed      record that the review round is finished (fixes applied) for the current prose
  approve SPEC            Bennet signed off the prose (after listening to its audio)
  approve SPEC --comic    Bennet gave the go for the comic (needs the prose approved first)
  approve SPEC --baseline grandfather chapters already produced before this tracker existed
  audio SPEC [--push]     gated: build scripts, stage the audio requests, upload with --push (dry run otherwise)
  comic SPEC              gated: checks the comic gate and prints the steps for the part script
  arc-end N               end-of-arc checks and the manual checklist
  refresh                 rebuild presence.md and check digests

State lives in prose/story/working/pipeline.json (hashes of the prose at each stage). Never edit by hand.
The rules behind all this are in docs/framework.md.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_presence as bp  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
CH = ROOT / "prose" / "chapters"
WORK = ROOT / "prose" / "story" / "working"
STATE = WORK / "pipeline.json"
AUDIO = ROOT / "audio"
COMIC = ROOT / "comic"

DEFAULT_ARCS = {"1": [1, 14], "2": [15, 29], "3": [30, 44]}


# ---------- state ----------

def load():
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf8"))
    return {"arcs": DEFAULT_ARCS, "chapters": {}}


def save(st):
    STATE.write_text(json.dumps(st, indent=1, sort_keys=True) + "\n", encoding="utf8")


def chapter_path(n):
    return CH / f"ch-{n:02d}.md"


def all_chapters():
    return sorted(int(re.search(r"(\d+)", p.stem).group(1)) for p in CH.glob("ch-*.md"))


def digest_hash(n):
    return hashlib.sha1(chapter_path(n).read_bytes()).hexdigest()[:10]


def parse_spec(specs, st):
    if not specs:
        return all_chapters()
    out = []
    for s in specs:
        s = s.lower()
        if s == "all":
            out += all_chapters()
        elif s.startswith("arc"):
            a, b = st["arcs"][s[3:]]
            out += range(a, b + 1)
        else:
            a, _, b = s.partition("-")
            out += range(int(a), int(b or a) + 1)
    have = set(all_chapters())
    missing = [n for n in out if n not in have]
    if missing:
        sys.exit(f"no prose for chapter(s) {missing}")
    return sorted(set(out))


def rec(st, n):
    return st["chapters"].setdefault(str(n), {})


def fresh(r, key, h):
    """'-' not done, 'ok' done on the current prose, 'OLD' done on earlier prose."""
    if not r.get(key):
        return "-"
    return "ok" if r[key] == h else "OLD"


# ---------- derived facts ----------

def digest_state(n):
    d = WORK / "digests" / f"ch-{n:02d}.md"
    if not d.exists():
        return "MISSING"
    m = re.search(r"\((\d+) lines\)", d.read_text(encoding="utf8")[:400])
    lines = len(chapter_path(n).read_text(encoding="utf8").splitlines())
    return "ok" if m and int(m.group(1)) == lines else "STALE"


def script_state(n):
    s = AUDIO / "scripts" / f"ch-{n:02d}.json"
    if not (AUDIO / "labels" / f"ch-{n:02d}.txt").exists():
        return "no labels"
    if not s.exists():
        return "not built"
    return "ok" if s.stat().st_mtime >= chapter_path(n).stat().st_mtime else "OLD"


def queued_requests():
    q = AUDIO / "queue.json"
    out = {}
    if q.exists():
        for r in json.loads(q.read_text())["requests"]:
            out[r["chapter"]] = r["request_id"]
    return out


def shelved():
    s = AUDIO / "shelf.json"
    return json.loads(s.read_text()) if s.exists() else {}


# ---------- commands ----------

def cmd_status(st, chs):
    q, shelf = queued_requests(), shelved()
    print("ch  digest   review  prose-ok  script     audio-queued  shelved  comic-go  part")
    for n in chs:
        r, h = rec(st, n), digest_hash(n)
        audio = r.get("audio", {})
        aq = "-"
        if audio.get("hash"):
            aq = f"{audio['request']} " + ("ok" if audio["hash"] == h else "OLD")
        elif n in q:
            aq = f"{q[n]} ?"
        part = "yes" if (COMIC / "parts" / f"part-{n:02d}.yaml").exists() else "-"
        print(f"{n:<3} {digest_state(n):<8} {fresh(r, 'reviewed', h):<7} {fresh(r, 'approved', h):<9} "
              f"{script_state(n):<10} {aq:<13} {'yes' if str(n) in shelf else '-':<8} "
              f"{fresh(r, 'comic_approved', h):<9} {part}")
    print("\nok = matches current prose; OLD = done on earlier prose (redo); ? = queued, no hash recorded")


def cmd_changed(st):
    found = False
    for n in all_chapters():
        r, h = rec(st, n), digest_hash(n)
        stale = [k for k in ("reviewed", "approved", "comic_approved") if r.get(k) and r[k] != h]
        if r.get("audio", {}).get("hash") and r["audio"]["hash"] != h:
            stale.append("audio")
        if digest_state(n) == "STALE":
            stale.append("digest")
        if not stale:
            continue
        found = True
        print(f"ch {n}: stale -> {', '.join(stale)}")
        if "digest" in stale:
            print("   regenerate the digest; rerun refresh")
        if "audio" in stale:
            print(f"   audio: build.py ch-{n:02d} (fix labels if a quote moved), then `audio {n} --push` requeues it")
        if "comic_approved" in stale and (COMIC / "parts" / f"part-{n:02d}.yaml").exists():
            print(f"   comic: copy the change into part-{n:02d}.yaml (or the reverse), renumber panels if scenes moved")
        if "approved" in stale:
            print("   re-review the change, then `approve` again")
    if not found:
        print("nothing changed since the last recorded stage")


def cmd_review_plan(st, chs):
    texts = {n: chapter_path(n).read_text(encoding="utf8") for n in chs}
    present, weak_only = {}, {}
    for agent, (strong, weak) in bp.CAST.items():
        s = [n for n in chs if bp.count(strong, texts[n])]
        w = [n for n in chs if not bp.count(strong, texts[n]) and weak and bp.count(weak, texts[n])]
        if s:
            present[agent] = s
        elif w:
            weak_only[agent] = w
    span = f"{chs[0]}-{chs[-1]}" if len(chs) > 1 else str(chs[0])
    print(f"Review plan for ch {span}. Run each as ONE batch over its chapters.\n")
    print(f"1. first-reader: range {span}")
    print(f"2. repeat-checker: range {span}")
    print("3. Characters present (agent: chapters it is named in):")
    agents = {a: c for a, c in present.items() if (ROOT / '.claude' / 'agents' / f'{a}.md').exists()}
    for a, c in sorted(agents.items()):
        print(f"   {a}: {', '.join(map(str, c))}")
    skip = sorted(set(bp.CAST) - set(present))
    print(f"   no agent file yet: {', '.join(sorted(set(present) - set(agents))) or 'none'}")
    print(f"   skip (absent): {', '.join(skip)}")
    if weak_only:
        print("   optional (only kin/role words): " + "; ".join(f"{a} {c}" for a, c in sorted(weak_only.items())))
    print("\nSift the findings into prose/story/characters/reviews/, fix the prose, update the ledgers, then:")
    print(f"   pipeline.py refresh && pipeline.py mark {span} reviewed")


def cmd_mark(st, chs, what):
    for n in chs:
        rec(st, n)[what] = digest_hash(n)
    save(st)
    print(f"marked {what}: ch {chs[0]}-{chs[-1]}" if len(chs) > 1 else f"marked {what}: ch {chs[0]}")


def cmd_approve(st, chs, comic, baseline):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    for n in chs:
        r, h = rec(st, n), digest_hash(n)
        if comic:
            if r.get("approved") != h and not baseline:
                sys.exit(f"ch {n}: approve the prose first (it is unapproved or changed since approval)")
            r["comic_approved"], r["comic_at"] = h, now
        else:
            if r.get("reviewed") != h and not baseline:
                sys.exit(f"ch {n}: not marked reviewed on the current prose; run review-plan, then mark ... reviewed")
            r["approved"], r["approved_at"] = h, now
            if baseline:
                r["reviewed"] = h
                r["baseline"] = True
                if n in queued_requests():
                    r["audio"] = {"request": queued_requests()[n], "hash": h, "at": now, "baseline": True}
    save(st)
    print(("comic go" if comic else "prose approved") + f": ch {chs[0]}-{chs[-1]}")


def run(*args):
    return subprocess.run([sys.executable, *map(str, args)], cwd=ROOT).returncode


def cmd_audio(st, chs, push):
    import yaml
    cast = yaml.safe_load((AUDIO / "cast.yaml").read_text(encoding="utf8"))["voices"]
    q = queued_requests()
    new, redo, blocked = [], [], []
    for n in chs:
        r, h = rec(st, n), digest_hash(n)
        # Audio is Bennet's way of reviewing a chapter (2026-12-17): it unlocks on review, before approval.
        if h not in (r.get("approved"), r.get("reviewed")):
            blocked.append((n, "prose not reviewed on its current text (`mark N reviewed` first)"))
            continue
        if script_state(n) == "no labels":
            blocked.append((n, "no audio/labels file: write it (who reads each quote), then build"))
            continue
        if run(AUDIO / "tools" / "build.py", f"ch-{n:02d}"):
            blocked.append((n, "build.py failed: fix the labels (quotes moved or new)"))
            continue
        script = json.loads((AUDIO / "scripts" / f"ch-{n:02d}.json").read_text(encoding="utf8"))
        pending = [v for v in script["voices"] if not cast.get(v, {}).get("approved")]
        if pending:
            blocked.append((n, f"voices not approved: {', '.join(pending)} (samples.py, then Bennet's A/B pick)"))
            continue
        audio = r.get("audio", {})
        if audio.get("hash") == h:
            print(f"ch {n}: already queued as {audio['request']} on this prose, skipped")
        elif n in q and audio.get("hash") not in (None, h):
            redo.append(n)
        elif n in q and not audio:
            print(f"ch {n}: queued as {q[n]} with no hash on record; run `approve {n} --baseline` if it is current")
        else:
            new.append(n)
    for n, why in blocked:
        print(f"BLOCKED ch {n}: {why}")
    for group, extra in ((new, []), (redo, ["--requeue"])):
        if not group:
            continue
        specs = [str(n) for n in group]
        if run(AUDIO / "tools" / "handoff_queue.py", *specs, *extra, *(["--push"] if push else [])):
            sys.exit("handoff_queue.py failed")
    if push and (new or redo):
        q2, now = queued_requests(), datetime.now().strftime("%Y-%m-%d %H:%M")
        for n in new + redo:
            rec(st, n)["audio"] = {"request": q2[n], "hash": digest_hash(n), "at": now}
        save(st)
        print("\nNow send Bennet's WhatsApp trigger to Instinct: "
              "\"new audio requests in Comic Handoff / Rebirth Comic / audio\"")
    elif new or redo:
        print("\nDry run: nothing uploaded. Add --push to upload and record.")


def cmd_comic(st, chs):
    ok = True
    for n in chs:
        r, h = rec(st, n), digest_hash(n)
        if r.get("approved") != h:
            print(f"BLOCKED ch {n}: prose not approved on its current text")
            ok = False
        elif r.get("comic_approved") != h:
            print(f"BLOCKED ch {n}: no comic go (`approve {n} --comic` once Bennet says so)")
            ok = False
    if not ok:
        return
    span = f"{chs[0]}-{chs[-1]}" if len(chs) > 1 else str(chs[0])
    print(f"Comic gates open for ch {span}. For each chapter, in order:")
    print("  1. Write comic/parts/part-NN.yaml, its ledger events (state.yaml), bible entries and sheet lists")
    print("     (read the chapter's digest + the previous part's ledger state; follow the webtoon-comic skill).")
    print("  2. check_script.py COMIC NN until clean; then --write (sheets first, then panels).")
    print("  3. Request via handoff.py (sheets, then panels); Bennet sends the WhatsApp trigger to Instinct:")
    print("     \"new requests in Comic Handoff / Rebirth Comic\".")
    print("  4. Review returned art, letter, publish (SKILL.md steps 6-7).")


def cmd_arc_end(st, n):
    a, b = st["arcs"][str(n)]
    chs = list(range(a, b + 1))
    print(f"Arc {n} (ch {a}-{b}) end-of-arc checks\n")
    bad = 0
    for label, test in (
        ("digests current", lambda c: digest_state(c) == "ok"),
        ("reviewed on current prose", lambda c: rec(st, c).get("reviewed") == digest_hash(c)),
        ("approved on current prose", lambda c: rec(st, c).get("approved") == digest_hash(c)),
    ):
        miss = [c for c in chs if not test(c)]
        bad += bool(miss)
        print(f"  [{'x' if not miss else ' '}] {label}" + (f": missing/stale {miss}" if miss else ""))
    print("\nManual (see docs/framework.md, 'End of an arc'):")
    for item in ARC_END:
        print(f"  [ ] {item}")
    print("\nThen: approve arc%d, then `audio arc%d` (new voices need samples first), then the comic go." % (n, n))


ARC_END = [
    "first-reader range run over the whole arc, then repeat-checker range run; findings sifted into characters/reviews/",
    "character agents batch-run over the arc (present only); every ledger row up to the arc's last chapter written",
    "continuity pass: timeline and ages (ending-and-arcs.md), who-knows-what, villain fates, callback ledger in pacing-review.md",
    "threads.md updated for every chapter; repeats-register.md updated",
    "outline-arcN.md and ending-and-arcs.md match the prose as written; lore settled in the arc is in the bible and indexed in CLAUDE.md",
    "list for Bennet: what the arc plants, what it pays, what the prose invented, what he may want to override",
    "audio: labels for every chapter, new voices in cast.yaml with sample requests (samples.py) sent before the chapters",
    "comic: arc map/bible additions identified (new places, characters, props) so sheets can be queued early",
]


def cmd_refresh():
    return run(Path(__file__).resolve().parent / "build_presence.py")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["status", "changed", "review-plan", "mark", "approve", "audio",
                                        "comic", "arc-end", "refresh"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--push", action="store_true")
    ap.add_argument("--comic", action="store_true")
    ap.add_argument("--baseline", action="store_true")
    a = ap.parse_args()
    st = load()
    c = a.command
    if c == "refresh":
        sys.exit(cmd_refresh())
    if c == "changed":
        return cmd_changed(st)
    if c == "arc-end":
        return cmd_arc_end(st, int(a.args[0].lower().replace("arc", "")))
    if c == "mark":
        if not a.args or a.args[-1] != "reviewed":
            sys.exit("usage: mark SPEC reviewed")
        return cmd_mark(st, parse_spec(a.args[:-1], st), "reviewed")
    chs = parse_spec(a.args, st)
    if c == "status":
        cmd_status(st, chs)
    elif c == "review-plan":
        cmd_review_plan(st, chs)
    elif c == "approve":
        cmd_approve(st, chs, a.comic, a.baseline)
    elif c == "audio":
        cmd_audio(st, chs, a.push)
    elif c == "comic":
        cmd_comic(st, chs)


if __name__ == "__main__":
    main()
