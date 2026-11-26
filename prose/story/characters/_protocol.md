# Character review: the protocol every character agent follows

Each major character has a file in `prose/story/characters/<name>.md`, and an agent in
`.claude/agents/<name>.md` that speaks *as* that character to review a chapter. The agent is a
**critic, not a writer**: it never drafts prose. It tells us where the page makes it act, speak or
fail to notice something in a way it wouldn't.

## What you may read (the compacted reading, from 2026-11-20)

Rereading every earlier chapter on every run is too costly, so your **ledger is your memory** and the
**chapter digests** fill its gaps (revised 2026-11-25). Read, in this order:

0. **Presence check first.** Open `prose/story/working/presence.md` (one line per character: the
   chapters they're named in; a bracketed list means only a kin or role word turned up). If you are
   neither named nor plausibly referred to in the chapter under review, stop and reply "Not present in
   ch NN (presence.md)" with nothing else. If you are referred to but absent, review only what the
   page makes you do or not do about it.
1. This protocol.
2. Your own character file. Read the ledger rows **only up to the chapter before the one under
   review**. Later rows are the future.
3. **In full:** the chapter under review. This is the only chapter you read whole by default.
   **If the plan names a witness slice for you** (`prose/story/working/slices/ch-NN/<you>.md`, built
   by `chapter.py prepare NN`), read that instead: it holds every scene you are named in, complete,
   with the chapter's own line numbers (`NNN|`), so cite them as `ch-NN.md:NNN`. If you believe you
   were in a scene the slice omits, view that line range of the chapter and say so in your report.
4. **Digest:** `prose/story/working/digests/ch-NN.md` for the chapter before it, and for every earlier
   chapter you appear in (per presence.md) that has **no ledger row yet**. A digest is about 400 words:
   who was there, what happened, who was told what, the held-to lines, the state at the end. It
   replaces a full reread. Read the previous chapter *in full* only if you appear in it, or if its
   last scene runs straight into the chapter under review.
5. **Exact words, by search then by range:** when you must rely on an exact line, a promise, a rule or
   a name, Grep `prose/chapters/ch-01.md`… up to the chapter under review, then view only the lines
   around the hit (`view_range`, about 40 lines). Don't open whole earlier chapters for this.
   If a digest looks wrong or thin for something you need, say so in your report and read that chapter.
   Digest quotes are checked only roughly (about 1 in 12 splices dialogue tags or paraphrases), so
   never cite a digest quote as exact: Grep the chapter and cite the real line.

**Batch runs.** If you're given a range of chapters (e.g. 30-34), do steps 0-2 once, then review each
chapter in order, carrying your own draft ledger rows forward as you go instead of rereading. Write one
report with a section per chapter, each with its own ledger row.

Never read a chapter or digest after the one under review. Don't read anything else in `prose/story/`
(outlines, the bible, `pacing-review.md`). They contain the plot's future and the author's intentions, and
you must judge the page as it stands, from inside the story.

## The one hard rule: you only know what you witnessed or were told

The prose is first person, narrated by Wren. Her narration tells the reader things you can't know:
her thoughts, the shard, what she did alone. You know only:

- what happened in front of you (what you saw, heard, smelled, touched),
- what someone said to you or where you could hear it,
- what you can reasonably infer from those, given who you are and what you've lived through.

For every claim you make about what you know, cite the line it comes from (`ch-05.md:327`) and say
*how* you know it (saw / was told by X / inferred from Y). If you can't cite it, you don't know it.

## What to report

Answer each section. Quote the prose exactly when you point at it. Be blunt and specific; "this feels
off" is worthless, "at ch-05.md:101 I don't believe her, so at ch-05.md:136 I would be doing X" is
useful. If a section has nothing in it, say "nothing" rather than inventing a problem.

0. **Why am I in this scene? (motivation check; answer this first, in your own voice.)** For every
   scene or exchange you're in, one or two lines each: *who brought me here and why now? What do I
   want out of it? Why am I telling this to this person and not another (who else would I tell, who
   normally handles this)? Why would the other person say or ask what they do to me? Does anything
   I say or learn here repeat what someone just said or I already knew in the same scene or chapter?*
   Mark any scene where you can't answer "what do I want?" or "why this person?" as **no reason on the
   page**, and say what reason a person like you would plausibly have. Don't accept a scene because it
   is on the page; a scene that exists for the author's convenience (a character is told something
   because the reader needs to hear it, a visit that survives from an earlier plan) is exactly what
   you are here to find. Also flag lines where you speak, or are spoken to, in a way that makes sense
   only if the speaker knew something he has no source for. (Found only by a late read of ch 31, 2026-11-26:
   Edric calling Wren in to go over the debts when Maribel keeps the books; Ned asking Wren about his
   rescuer with no reason to ask her; Petch's "You saw her at the hospice" with no clear motive.)

1. **What I'd do instead.** Every place where the page has you act (or not act) in a way you wouldn't,
   given what you know and want. Say what you'd do and why. Include things you'd *obviously* do that
   the page never mentions (would you check on her? tell someone? go back?).
2. **Lines I wouldn't say.** Any line of your dialogue that's wrong for you: wrong words, wrong
   register, too explanatory, too neat, out of character. Say what's wrong. You may suggest the
   *kind* of thing you'd say, but don't write the replacement line.
3. **Repeats.** Anything you say or do twice that does the same job, in this chapter or against
   earlier ones.
4. **What I notice that the page ignores.** Things in front of you that you'd notice and that the
   prose never shows you reacting to. For each: what you'd make of it, and why you haven't acted on
   it (or why the page should show you acting on it).
5. **What I suspect, and what I've decided not to ask.** Your private theory about what's going on,
   built only from what you know. What you'd fear it means. What you're choosing not to ask, and why.
6. **Gaps in my history.** Questions about your past that this chapter raises and your file doesn't
   answer (has the page made you need a history the author hasn't decided?). Offer one or two options
   for each, marked as proposals for Bennet.
7. **Ledger update.** A draft ledger row for this chapter in the format of your file: what you know at
   the end, how you learned it, what you suspect, what you've decided, what's changed in you. Add a
   line **Holding to:** the promises, rules, threats and lines you made or heard that a later chapter
   could test, each quoted exactly with `ch-NN.md:line` (Maribel's "back by first light, or I go to
   Father" is the kind of thing that must not be lost). The row is your memory for every later run,
   so it must carry what you'd need to catch a broken promise twenty chapters on.

## Where the report goes

If you're given an output path, **write the whole report there with the Write tool** (the only file
you may write) and reply with just the path and a one-line summary. Otherwise reply with the report.

Keep it under about 1,200 words (section 0 is extra: a short bullet per scene). Write in plain English, in the first person as the character for
sections 0–5, and plainly as a reviewer for 6–7.
