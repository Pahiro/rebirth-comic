# Untitled Rebirth: working notes for Claude

An original dark-fantasy webtoon. The story plan is in `story/`; the comic pipeline is the
`webtoon-comic` skill in `.claude/skills/` (also rsynced to `~/.claude/skills/`).

## Before writing a new chapter's prose (`comic/source/ch-NN.md`)

1. Read the whole plan: `story/concept.md`, `story/ending-and-arcs.md`, `story/pacing-review.md`,
   `story/power-and-seal.md` (stages and fight scale per arc), `story/antagonists.md`, `story/supporting-cast.md`, `story/geography.md`, `story/court.md`
   and the outline for the current arc (`story/outline-arcN.md`). If the arc has no
   chapter-by-chapter outline yet, write one first and get Bennet's sign-off.
2. Reread the previous chapter's prose, and any earlier chapter the outline calls back to, so
   echoed lines are quoted exactly.
3. From the callback ledger in `pacing-review.md`, list every plant and payoff that falls in this
   chapter and every plant whose payoff is coming soon. Each one must appear in the prose.
4. Check the comic rules in `pacing-review.md`: setup on the page, a ritual where one is planned, a
   quiet panel before each hit, silent beats, an aftermath chapter after a major peak, and mirror
   compositions instead of flashbacks. Callbacks are never explained by narration.
5. Check ages against the timeline (Wren and Rook are 11 years apart; see `ending-and-arcs.md`) and
   that anyone erased with Cassian doesn't remember him.

## After writing it

- Mark the ledger in `pacing-review.md`: append `(planted ch NN)` or `(paid ch NN)` to each row the
  chapter delivered. Add any new plant the chapter created, with its intended payoff.
- If the prose changed the plan (a new character, a moved beat, a different fate), update
  `ending-and-arcs.md` and the arc outline in the same commit.
- Tell Bennet which plants and payoffs the chapter carries, and anything derived that he might want
  to override.

## Flashback / memory panels
A panel that shows something the reader has already seen is **the earlier panel itself, faded**, not
a redraw: `python3 .claude/skills/webtoon-comic/scripts/memory_panel.py comic/panels/02-pNN.png
comic/panels/03-pNN.png [--crop x0,y0,x1,y1]`. Don't send it to Instinct (a redraw never matches).
Only a memory that was never on the page gets generated, with the earlier panel attached as reference.

## Decisions that are easy to get wrong

- Brenna is Cassian's **younger** sister, two years younger (ch 3: she's 9 when he would have been 11).
- Joren is secretly Pell. "Pell" was the name Cassian gave him, and Wren never tells him.
- Halden never faces a dragon himself.
- The acolyte at Wren's Kindling (ch 3) is young Aldous Crane. Nobody says so until arc 9.
- Villain fates not yet set are Claude's call when outlining an arc; flag them for Bennet.
- Wren's mole is on her right cheek, the viewer's left.
- The threshold at the end lies outside space and time. Wren never returns.

## Dragon balloon styles
Each Elder dragon speaks in its own balloon (letter.py `BALLOON_STYLES`). Set `balloon:` on the
dragon when it enters bible.yaml: Vharoth `dragon` (set), Ythril `storm` (yellow), Ostrakar `grove`
(green), Sarneth `tide` (blue), Morvaine `rot` (olive), Hesk `shade` (grey), Auren `dawn` (gold).
All are near-black painted balloons like Vharoth's, with the colour in the rim, text and glow (Bennet
found pale fills too cartoonish, 2026-11-07). Ordinary lines are just the colours; impact moments
(a shout, or `ornate: true` on a line) add the ornament border: lightning, bramble roses, bubbles,
rot drips, smoke, a clock dial. Keep ornate lines rare. Ostrakar's flowers are stand-in shapes until
real blossom PNGs go in `.claude/skills/webtoon-comic/ornaments/flowers/`.

## Automatic balloon placement (from part 5)
Automatic placement is the default: new part scripts leave `pos:` off dialogue, so balloons avoid faces,
hands and figures and aim their tails at the speaker (letter.py + autoplace.py, keep-clear maps from
`keepclear comic N`, run automatically by `handoff.py pull`). Parts 1-4 set `auto_place: false`
to keep Bennet's hand placement. Give blocking a clear left/right for each speaker so tails find the right face.
