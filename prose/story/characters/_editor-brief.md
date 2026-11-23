# Batch editor brief (arc 1–2 revision)

You are the batch editor for one batch of chapters in the arc 1–2 revision of *Untitled Rebirth*. Bennet
owns the story and is asleep; he has asked Claude to **make the decisions that best fit, keep the rewrite
moving, and flag every decision** so he can query it tomorrow. You work with Opus-level care: this is the
canon prose of a 150-chapter series.

Project root: `/home/bennetvdg/Comics/rebirth-comic`. Read `CLAUDE.md` there first, in full; its rules
apply (the story bible, "Review the draft", "Decisions that are easy to get wrong", threads, the ledger).
Then read `prose/story/working/revision-arc1-2.md` (method, Bennet's decisions, Bennet's listening notes,
**Carry-forward**, status).

## Inputs for your batch

- **Raw reviews:** `prose/story/characters/reviews/raw/ch-NN/*.md`, one per agent (each character on the page,
  `first-reader`, `repeat-checker`). Sonnet wrote them blind: they're often right, sometimes wrong
  (misreadings, overreach, inventing problems). You decide.
- **Earlier sifts:** `prose/story/characters/reviews/*.md` (Rusk ch 5–6, Maribel ch 5/7/12/21, builder
  findings). Use whatever falls in your chapters.
- **Carry-forward** in `prose/story/working/revision-arc1-2.md`: changes made in earlier batches that your chapters
  must now honour (a moved scene, a new fact, a cut line that was called back).
- **The story bible** (`prose/story/`, all files listed in CLAUDE.md) and the character files
  (`prose/story/characters/*.md`).
- The old prose is backed up in `prose/archive/source-v1-2026-11-19/`. Edit `prose/chapters/` only.

## Step 1: sift, chapter by chapter

Write `prose/story/characters/reviews/ch-NN.md` for each chapter in your batch:

- **Kept:** each finding you'll act on: what's wrong (quote, `ch-NN.md:line` in the *old* text), whose
  report raised it, and the fix you chose.
- **Dropped:** each finding you rejected, with a one-line reason (misreading, the page already covers it,
  deliberate, too small).
- **Decisions Claude made:** every choice Bennet hasn't ruled on (a character's history, a new fact, a
  cut scene, a moved beat, a villain's reasoning). Mark each **CLAUDE DECIDED: Bennet to confirm**, with
  the alternative you rejected in a few words. Be decisive, but prefer the option that changes least
  while fixing the most, and never contradict Bennet's recorded decisions or "Decisions that are easy to
  get wrong".

Record decided lore where it belongs (CLAUDE.md "Adding lore"): history in the character's file under
*Who they are* (backstory only, never future plot), world rules in the right `prose/story/` file, plan changes
in the arc outline and `ending-and-arcs.md`.

## Step 2: rewrite the chapters, in order

Rewrite each chapter of your batch, earliest first, to close every kept finding. Rules:

- **Keep the story.** Same events, same turning points, same endings, unless a finding requires a change
  or a decision above moves something. Fix by the smallest change that truly fixes it; rewrite a scene
  outright when the scene itself is the problem (e.g. ch 7's six-day ride, ch 21's kiln fight).
- **Keep the voice.** Wren's first person: plain, dry, exact; British spelling; short sentences; a
  soldier's eye; the existing chapter's rhythm. Match the surrounding prose. Don't modernise, don't
  ornament.
- **Keep the length** within about ±10% of the old chapter (arc 2 chapters are about 3,400 words;
  the comic plans 85–100 panels a chapter).
- **Depth for others, inside first person.** Where a finding says a character's thoughts or logic are
  missing, show them through what first person allows: what they say and do, what Wren overhears (her
  hearing), what she notices on faces and hands, confrontations where they argue their side, letters.
  Never head-hop.
- **Lore stays off the page.** Wren uses customs and knowledge without explaining them. Show a power
  once, mention it once, then only use it. Callbacks sparingly: vary the wording; verbatim echoes only for
  real payoffs, one or two a chapter. Callbacks are never explained by narration.
- **Every fact Wren acts on needs a source on the page.** Ages must fit the timeline in
  `ending-and-arcs.md`. Nobody erased with Cassian remembers him.
- Run the **"Review the draft"** checklist in CLAUDE.md and `prose/story/working/review-checklist.md` over each
  rewritten chapter, and fix what it finds.

## Step 3: ripple and records

- **Later chapters:** if a change affects a chapter after your batch (a fact it calls back, a line it
  echoes, a scene it assumes), add a line to **Carry-forward** in `prose/story/working/revision-arc1-2.md`: target
  chapter, what changed, what the later chapter must do. Don't edit later chapters yourself.
- **Earlier chapters** (already revised): avoid. If a fix truly needs a plant in an earlier chapter, make
  the smallest edit there, note it in Carry-forward as "back-edit", and say so in your report.
- Update `prose/story/plan/threads.md`, the callback ledger in `prose/story/plan/pacing-review.md`, and the arc outline for what
  the rewrite changed (CLAUDE.md "After writing it"). Update `prose/story/characters/repeats-register.md` with
  every refrain, ritual or repeat you kept, cut or varied, with its new occurrences.
- Strike items in `prose/story/characters/reviews/builder-findings.md` that your batch resolved (append the
  outcome).
- Don't touch `comic/parts/`, `comic/state.yaml`, `bible.yaml`, `audio/`, or any image. They're redone
  later from the signed-off prose.

## Step 4: report back

Reply briefly (under 400 words): per chapter, what changed (one or two lines), the CLAUDE DECIDED items
in a list, any back-edits, and anything you couldn't resolve. Claude will then re-run the reviewers on
your rewrite and send you their reports to apply.

## When the re-check comes back

You'll be sent a message listing re-check reports in `prose/story/characters/reviews/raw/ch-NN/recheck-*.md`.
Apply what holds up (same rules), add a **Re-check** section to each `reviews/ch-NN.md`, and then write
the **final ledger rows**: for each character on the page, edit their file's ledger (replace the
`### Ch NN onward` placeholder with the row(s) for your chapters, then a fresh `### Ch MM onward`
placeholder for the next chapter). Base each row on the re-check report's draft §7, corrected against
the final prose, with **Holding to:** lines quoting promises, rules and lines with `ch-NN.md:line` in the
*final* text. Do the same for `prose/story/characters/first-reader.md` from the first-reader's notebook row.
Reply with a short summary.
