# Orchestration queue (Claude's working state for the overnight run)

Limit: 20 concurrent subagents. Reports land in raw/ch-NN/<agent>.md.

## Batch 1 (ch 1–4)
All ch 1–4 raw reports saved. Batch 1 editor DONE (prose rewritten). 20 re-checks RUNNING (prompt template: scratchpad/recheck.txt). Next: on its report → launch re-checks
(characters on page + first-reader per chapter, recheck-<name>.md) → SendMessage editor (to its agent id,
see conversation) to apply and write ledger rows → batch 2.
Next: when all ch1–4 raw reports exist → spawn Opus batch editor (general-purpose, model opus) with
prose/story/characters/_editor-brief.md for ch 1–4 → re-check runs (recheck-<agent>.md) → SendMessage editor
to apply + write ledger rows → update status in prose/story/working/revision-arc1-2.md → batch 2 (ch 5–7).

## Batch plan
2: 5–7 · 3: 8–10 · 4: 11–12 · 5: 13–14 · 6: 15–17 · 7: 18–20 · 8: 21–23 · 9: 24–26 · 10: 27–29
Cast per chapter: grep names + "my mother"/"my father"/Nurse; old life ch 1–2.

## How to launch a reviewer (named agent types lack Write in this session)
Agent(subagent_type=general-purpose, model=sonnet, background): "Working directory: /home/bennetvdg/Comics/rebirth-comic.
Read .claude/agents/<name>.md and act as that agent exactly (its body is your instructions; ignore its frontmatter).
Follow prose/story/characters/_protocol.md, including its compacted reading rules. Review chapter N (prose/chapters/ch-NN.md).
Do not edit any file except your report. Write your full report to prose/story/characters/reviews/raw/ch-NN/<name>.md and
reply with only the path and a one-line summary."  Re-check: same, output recheck-<name>.md, "review the REWRITTEN chapter".
- Original ch1 rook, ch1 dagny, ch2 rook, ch3 crane reports were never written (agents lacked Write). The recheck runs for rook/crane serve as their first review; dagny ch1 (dead, no lines) skipped.

## Batch 2 (ch 5–7) — BATCH 1 COMPLETE; all 21 batch 2 reviews in; batch 2 editor DONE (prose rewritten); 20 re-checks RUNNING (resumed after rate limit); still to launch: ch7 nurse, ch7 edric, ch6 nib done-as-recheck? (nib included). Missing from wave: ch7 nurse, ch7 edric, ch7 first-reader
- ch5: isolde edric roderic hob nurse first-reader repeat-checker (rusk + maribel covered by rusk-ch05-06.md / maribel-ch05-07-12-21.md sifts)
- ch6: maribel quill hob nib edric first-reader repeat-checker (rusk covered by sift)
- ch7: isolde edric rusk hob nurse first-reader repeat-checker (maribel covered by sift)
- Editor gets: the two earlier sifts, builder-findings, Carry-forward, Bennet's notes (ch 6 doubled Rusk line, hearing 5:379 6:119 6:156, cold in ch 6/7, ch 7 Quill rewrite with Lessing).

## Batch 3 (ch 8–10) — BATCH 2 COMPLETE. All 28 reviews in; batch 3 Opus editor RUNNING
- ch8: maribel isolde edric rusk nurse halden merrow first-reader repeat-checker
- ch9: maribel isolde edric roderic rusk halden crane first-reader repeat-checker
- ch10: maribel isolde edric quill nib nurse merrow fane first-reader repeat-checker
(28: wave of 20, then 8)
