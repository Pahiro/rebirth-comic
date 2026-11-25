# Arc 3 review plan (ch 30-44)

Status as of 2026-11-25. Prose drafted and revised; awaiting the review round, then Bennet's sign-off.
Follows `docs/framework.md` §3 (end of an arc). Track with `python prose/story/tools/pipeline.py status 30-44` and `arc-end 3`.

## Done

- [x] `first-reader` over ch 1-44: `characters/reviews/arc3-first-reader.md` (all findings fixed 2026-11-25; see its "Fixes applied").
- [x] Continuity review and the Maribel, Edric and Isolde passes: `characters/reviews/arc3-*.md`.
- [x] Digests for ch 1-44 and `presence.md`.

## 0. Prep

- [x] Create review agents for Voss, Lisle, Crewe, Clement and Linnet (`.claude/agents/`, 2026-11-25). They load as agent types from the next session; this round ran them as general-purpose Sonnet agents reading those files.
- [ ] Extend the first-reader notebook past ch 8.
- [x] Triage the first-reader report with Bennet (lost me / explained away / unearned / how-does-she-know / rules / pace) and fix the prose; regenerate digests and run `pipeline.py refresh` after each edit.

## 1. Review runs (one batch per agent over its chapters, one report per chapter)

- [ ] `repeat-checker`: range 30-44.
- [ ] Character agents, present chapters only:

| Agent | Chapters |
|---|---|
| hob | 31, 33-40, 43, 44 |
| quill | 32-34, 36-40, 43, 44 |
| nib | 33, 34, 36-40, 43, 44 |
| halden | 30, 31, 41-44 |
| rook | 35, 36, 39, 40, 43, 44 |
| petch | 31, 32, 34, 36, 39-41 |
| mother-hild | 30-32, 34, 36, 43 |
| gage | 30, 41, 43, 44 |
| lem | 30, 31, 34, 43 |
| brenna | 31, 34, 43 |
| rusk | 31, 34, 42 |
| brother-odo, dagny, hessel-twins | 30, 44 |
| fane | 32 |
| merrow | 33 |
| nurse | 36 |
| old-tam | 30 |
| sim-duckett | 37 |
| voss, lisle, crewe, clement, linnet | once their agents exist |

- Skip crane and roderic (absent from the arc). Maribel, Edric and Isolde are optional re-runs after the fixes.
- Regenerate the plan with `pipeline.py review-plan arc3`.
- [ ] Sift findings into `characters/reviews/arc3-*.md`; fix the prose; re-run only agents whose findings touched changed text.

## 2. Ledgers

- [ ] Write ledger rows to the end of arc 3 for the stale characters: brenna (from ch 20), brother-odo (13), crane (9), fane (8), lem (24), nurse (8), old-tam (13), roderic (8), rusk (8), sim-duckett (19), merrow (8).
- [ ] First rows for voss, lisle, crewe, clement, linnet.

## 3. Continuity and records

- [ ] Timeline and ages (`ending-and-arcs.md`), who-knows-what, villain fates, callback ledger in `pacing-review.md`.
- [ ] `threads.md` for every chapter; `repeats-register.md`.
- [ ] `outline-arc3.md` and `ending-and-arcs.md` match the prose as written; new lore indexed in CLAUDE.md.
- [ ] Arc summary for Bennet: plants, payoffs, inventions, decisions he may override, open findings.

## 4. Sign-off, then audio, then comic

- [ ] `pipeline.py mark arc3 reviewed`; Bennet signs off; `pipeline.py approve arc3`.
- [ ] Audio first: samples for the unapproved voices (CREWE, RATHE, AUBREY, DOBB, SERGEANT) and Bennet's A/B picks; then `pipeline.py audio arc3` (dry run), then `--push` on his go. Ch 30-37, 39, 41 and 42 are already queued or shelved without a recorded approval: decide whether to baseline them or re-queue after sign-off. Ch 38, 40, 43, 44 are not shelved.
- [ ] Comic only on Bennet's separate go (`approve arc3 --comic`, then `pipeline.py comic arc3`).
