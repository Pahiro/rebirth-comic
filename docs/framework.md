# Production framework

What to do when you write a chapter, change approved prose, or finish an arc. The order is fixed:

```
Plan → Draft → Housekeeping → Review → AUDIO (Bennet listens) → Bennet signs off the prose → Bennet's comic go → COMIC
```

Bennet reviews chapters by listening (2026-12-17): audio is requested as soon as a chapter is reviewed, and he
approves the prose after hearing it. Any change he asks for is a patch re-queue (only changed lines re-render).
The comic waits for a separate go from Bennet, and nothing for the comic is built from prose that isn't approved
on its **current text**.

The tracker is `python prose/story/tools/pipeline.py` (use `python` on Windows). It hashes each chapter at each
stage, so any later edit shows up as `OLD`. State: `prose/story/working/pipeline.json` (never hand-edit).
`SPEC` = `30`, `30-44`, `arc3`, `all`.

| Command | Use |
|---|---|
| `status [SPEC]` | One row per chapter: digest, review, prose-approved, audio script, audio queued, shelved, comic go, part script. |
| `changed` | Chapters whose prose moved since a stage was recorded, with the follow-ups each needs. |
| `review-plan SPEC` | Which review agents to run (present characters only), as batches. |
| `mark SPEC reviewed` | Review round finished and fixes applied, on the current prose. |
| `approve SPEC` | Bennet signed off the prose. Needs `reviewed`. Unlocks audio. |
| `audio SPEC [--push]` | Gated. Builds scripts, checks voices, stages requests. Dry run without `--push`. |
| `approve SPEC --comic` | Bennet's go for the comic. Needs prose approved. |
| `comic SPEC` | Checks both gates, then prints the comic steps. |
| `arc-end N` | End-of-arc checks and the manual checklist. |
| `refresh` | Rebuild `presence.md`, report missing/stale digests. |
| `approve SPEC --baseline` | Grandfather chapters produced before the tracker (used once for ch 1-29). |

---

**The rewrite (from 2026-12-22).** Parts of Season 1 and arc 4 are being rewritten (57 chapters): `prose/story/plan/rewrite-framework.md`. Drafts go
in `prose/rewrite/` under new numbers. `pipeline.py` only knows `prose/chapters/`
and its old numbers. Audio for a rewritten chapter: `audio/labels/rw-NN.txt`, `build.py rw-NN`, then `handoff_queue.py NN --rewrite [--reuse OLD] --push`.
It gets its own request list and shelf folder, so it never replaces an old chapter. Digests go in `prose/rewrite/digests/`.

## 1. A new chapter

**A. Plan** (CLAUDE.md "Before writing a new chapter"): read the reading set (`plan/series-map.md`,
`characters/voices.md`, the arc outline, the files of the characters on the page, the previous chapter; grep the
rest of the bible for the rules the chapter touches) and the callback ledger; write the **wants** (one line per
person on the page), then the scene list and the timeline / who-knows-what into the arc outline. **Gate: Bennet
signs off the scene list.** No prose before that. For a pilot, a new chapter or a risky one, run `story-judge` on the scene
list first and show Bennet its verdict with it.

**B. Draft** `prose/chapters/ch-NN.md`.

**C. Housekeeping** (same piece of work as the draft, CLAUDE.md "After writing it"):
1. Digest `working/digests/ch-NN.md`, then `pipeline.py refresh`.
2. `threads.md` (new and recurring threads); `pacing-review.md` ledger (`planted ch NN` / `paid ch NN`).
3. Outline and `ending-and-arcs.md` if the prose changed the plan; new lore into the bible and the CLAUDE.md table.
4. Audio labels can wait until approval, but if the chapter introduces a **new speaking character**, add them to
   `audio/cast.yaml` now so voice samples can start early (see §4).

**D. Review.** Per chapter (from 2026-12-17, to save usage): Claude runs CLAUDE.md "Review the draft" and
`working/review-checklist.md` itself, with no agents, then `pipeline.py mark N reviewed`. The agent round below
runs **once per arc, at the arc's end** (§3), in batch; per chapter only if Bennet asks, or `first-reader` on a
climax chapter. Steps for an agent round (cheap by design, see `characters/_protocol.md`):
1. `pipeline.py review-plan N` lists the agents to run. Absent characters are skipped, not run. Then
   `python prose/story/tools/chapter.py prepare N` (`prepare` = the review prep): it writes the mechanical repeat
   candidates (`working/repeats/ch-NN.md`) and, for each present character, a **witness slice**
   (`working/slices/ch-NN/<agent>.md`: only the scenes they're in, with the chapter's own line numbers), and prints
   `slices/ch-NN/PLAN.md` with the exact prompt, slice and report path per agent. It also separates "mentioned
   only" characters (no run) from those who need one. Agents can't run scripts, so these files are what they read.
2. Run `first-reader` and `repeat-checker` on the chapter, and each present character. For several chapters,
   run each agent **once over the range** (one batch, one report per chapter), never once per chapter.
3. Sift the findings into `characters/reviews/` (what was fixed, what Bennet must decide). Fix the prose.
   Re-run only the agents whose findings touched changed text, on the changed passages.
4. Write each present character's ledger row for the chapter (agents draft them).
5. Any prose edit: update the digest, `refresh`.
6. `pipeline.py mark N reviewed`.

**E. Prose sign-off.** Show Bennet the chapter with: plants and payoffs, what the prose invented, anything he may
want to override, and the open findings. When he approves: `pipeline.py approve N`.

**F. Audio, straight after D** (before E, so Bennet can listen), see §4. Bennet's go to push stands for
reviewed chapters (2026-12-17).

**G. Comic, after a separate go from Bennet**, see §5.

## 2. Changing prose

Prose that is already reviewed or approved can't be changed silently. After any edit run `pipeline.py changed`;
it lists what went stale. Then:

| Chapter was | Do |
|---|---|
| Draft / in review | Update digest, `refresh`; re-run only affected review agents; `mark reviewed` again. |
| Approved, nothing built | Same as above, then Bennet re-approves (`approve N`). Tell him what changed. |
| Audio scripted / queued | Re-approve first. Then `audio/tools/build.py ch-NN`; it fails if a quote moved or is new, so fix `audio/labels/ch-NN.txt`. `pipeline.py audio N --push` detects the stale hash and re-queues (`--requeue`) as a **patch**: the dry run prints "X lines unchanged, Y to render". Unchanged lines are reused from Instinct's line store (`results/lines/` on Drive), so a retcon costs only the changed lines. If it was already shelved, the old MP3 is superseded: say so to Bennet and remove the old shelf file after the new one lands. |
| Comic part exists | Copy the change into `part-NN.yaml` (text changes also flow back into `ch-NN.md`; the two must agree). If a scene is added, moved or cut, panels renumber: re-key `state.yaml`, memory panels, refsheet lists and any already-generated art. Ask Bennet before regenerating art. |
| Comic art generated | Same, and list which panels are affected before touching anything. |

A change to a *different* chapter can also affect this one (a callback or a ledger fact). If a plant, a fact or a
timeline date changes, grep the bible for it and check the callback ledger and digests of later chapters.

Lore decisions are changed in the bible file, not only in the chapter. Published prose beats the plan; if the
plan is what's wrong, fix the plan.

## 3. End of an arc

`pipeline.py arc-end N` prints the status and checklist. In order:

1. **Range reviews:** `story-judge` over the arc first (is it good? fix the story before the details), then `first-reader` over the whole arc, then `repeat-checker` over the arc, then present characters
   in batch (`chapter.py arc N` prints each character's chapter list and the batch prompt; run `chapter.py prepare N`
   for each chapter first so the slices exist; `chapter.py ledgers 30-44` lists missing ledger rows). Sift findings
   into `reviews/arcN-*.md`.
2. **Ledgers:** every character's ledger up to the arc's last chapter (stale ledgers show in the batch runs; the agents
   draft the rows). Extend the first-reader notebook.
3. **Continuity pass:** timeline and ages, who-knows-what, villain fates, callback ledger resolved or carried forward.
4. **Threads and repeats register** updated for the whole arc.
5. **Plan matches prose:** `outline-arcN.md` and `ending-and-arcs.md` as written; new lore indexed in CLAUDE.md.
6. **Arc summary for Bennet, by ear:** plants, payoffs, inventions, decisions he may override, open findings.
   Write it as a listening script in `audio/reviews/` (plain paragraphs, no tables or paths, numbers in words) and
   render it locally: `audio/tools/review_tts.sh audio/reviews/FILE.md` (soundstage Qwen3-TTS on this machine;
   the MP3 lands beside the script). The same goes for a new arc's plan in `plan/series-map.md` before its sign-off.
7. **New characters:** each speaking or recurring one gets a character file, an agent in `.claude/agents/`, a
   `CAST` entry in `build_presence.py`, and a voice in `audio/cast.yaml`.
8. **Sign-off:** `pipeline.py mark arcN reviewed`, Bennet approves, `pipeline.py approve arcN`.
9. **Audio for the whole arc** (§4), then, on Bennet's go, the comic (§5).
10. **Next arc:** check the arc's section of `plan/series-map.md` against what this arc actually wrote (update the
    map if the prose moved anything), then write `outline-arc(N+1).md` from it with wants and scene lists; get
    sign-off before any prose.

## 4. Audio (pushed on review, before approval)

Per approved chapter, run `pipeline.py audio SPEC` (dry run), then `--push`. It does this and refuses otherwise:

1. Prose reviewed (or approved) on its current text.
2. `audio/labels/ch-NN.txt` exists. **You write it** (who reads each quote); `build.py` fails if a quote is unlabelled.
3. `build.py ch-NN` builds `audio/scripts/ch-NN.json`.
4. **Every voice in the script is approved in `audio/cast.yaml`.** A chapter with an unapproved voice must not be produced.
   For new voices: `audio/tools/samples.py` sends sample requests, `tools/casting.py` builds the casting page,
   Bennet picks A/B, `samples.py --approve` applies the picks. Do this at the start of the arc, not at the end.
5. `handoff_queue.py` stages `a-NNNN` requests and uploads to `Comic Handoff/<folder>/audio/`. The tracker records
   the request and the prose hash. Every line carries a content-hash `id`. A re-queue is compared with the chapter's
   previous request and unchanged lines are marked `keep`, so Instinct renders only what changed (line store, see
   `audio/drive-README.md`). Check the dry-run line counts: a small edit that reports many changed lines usually
   means a voice, direction or quote label moved. Keep retcons line-neutral where possible.
6. **Trigger Instinct** with Bennet's WhatsApp message: "new audio requests in Comic Handoff / Rebirth Comic / audio".
7. `audio/tools/shelf.py --watch` moves finished MP3s to AudiobookShelf. Chapters in `queue.json` but not `shelf.json`
   are outstanding.

Nothing is uploaded without `--push`. Don't push without Bennet's go for that batch.

## 5. Comic (after Bennet's separate go)

`pipeline.py approve N --comic`, then `pipeline.py comic N`. Then follow the `webtoon-comic` skill:

1. Part script `comic/parts/part-NN.yaml` (85-100 panels, maps and positions for every fight), ledger events in
   `state.yaml`, bible entries, refsheet lists. Plan from the chapter's digest plus the previous part's ledger state.
2. `check_script.py comic NN` clean, then `--write`: **sheets first, then panels**.
3. `handoff.py` sends requests to Drive; Bennet triggers Instinct ("new requests in Comic Handoff / Rebirth Comic").
4. `handoff.py pull`, review for drift, memory panels with `memory_panel.py`, letter (auto-placed from part 5), publish.

## 6. Quick reference: what triggers what

| Event | Required follow-up |
|---|---|
| Chapter drafted | Digest, `refresh`, threads, ledger in pacing-review, review round |
| Prose edited (any stage) | Digest, `refresh`, `changed`, re-review the change, re-approve if approved |
| Quote added / moved / removed | Audio labels, `build.py`, re-queue if already sent |
| Scene added / moved / cut | Part script panels renumbered, `state.yaml` re-keyed |
| New character | Character file + agent + `CAST` entry + `cast.yaml` voice + samples |
| New lore | Bible file + CLAUDE.md table row |
| Lore or plan contradicts a chapter | Fix the plan (or ask Bennet if the chapter looks wrong) |
| Arc finished | §3, then audio, then comic |
| Chapter reviewed | audio `--push` for Bennet to listen to |
| Bennet approves prose (after listening) | `approve` |
| Bennet gives comic go | `approve --comic`, then comic steps |

---

## 7. Keeping review cost flat to ch 150

Per-agent cost is already flat (ledger + digests + chapter N or a slice). What grows is the cold reads, the ledgers
and the cast. Rules, and what's built:

| Pressure | Rule | Built? |
|---|---|---|
| Agent reads the whole chapter | Witness slice of its scenes only; mention-only characters get no run | `chapter.py prepare` |
| `repeat-checker` rereads everything | Mechanical prefilter finds exact repeated phrases first; the agent only judges them and hunts for non-verbatim repeats (beats, scene shapes) | `repeats.py` |
| Cheap reviewers | `minor` and `mechanical` tiers in `tools/pipeline.yaml` can run on a cheaper model (set `model:` in the agent file) | tiers listed, models not yet set |
| Ledgers grow without bound | At each arc end, each major character's rows are replaced by a `## Current state (as of ch N)` block (~1 KB: knows, suspects, holds to, relationships) above an Archive; agents read the state block and grep the archive. `chapter.py ledgers` warns above 20 KB. | lint only |
| `first-reader` is quadratic | Rolling reader state (~1000 words, lossy on purpose) in its file, updated at arc end; per-chapter run starts from it plus digests | not yet |
| "Holding to" lines scattered over 34 files | One promises register (open/paid), replacing per-character "Holding to"; could merge with the callback ledger | not yet |
| Canon facts re-found by grep | Fact index with `ch:line` references | not yet |
| New cast without agents | clement, crewe, linnet, lisle, voss have no agent file yet (`chapter.py prepare` flags them) | no |

Digests are never the source for an exact quote, and chapter N is always read in-character at full fidelity.
