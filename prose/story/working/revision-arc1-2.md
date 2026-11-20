# Arc 1–2 revision (from 2026-11-19)

Bennet listened to the audiobook and heard holes in consistency and depth. This file tracks the full
review and rewrite of ch 1–29. The audiobook scripts and comic parts get redone afterwards, from the
signed-off prose, not alongside it.

## Method

- **Character agents.** Each character has `prose/story/characters/<name>.md` (history, voice, a knowledge
  ledger by chapter) and `.claude/agents/<name>.md` (Sonnet). All follow
  `prose/story/characters/_protocol.md`: blind to later chapters and to the bible; they know only what they
  witnessed or were told; they critique and never write prose.
- **Two more agents:** `first-reader` (a cold reader: what's unclear, unearned, explained away) and
  `repeat-checker` (lines, explanations, beats, scene shapes).
- **Batches of about three chapters, in order.** For each chapter: run every character on the page,
  plus `first-reader` and `repeat-checker`. Claude sifts the reports into
  `prose/story/characters/reviews/ch-NN.md`: kept if the page supports it, dropped (with the reason) if not.
  Bennet rules on the findings and any history questions.
- **Then fix the batch's prose**, run the review checklist, and re-run the same agents on the rewrite to
  confirm the holes are closed. Approved ledger rows go into each character file.

## Decisions so far (Bennet, 2026-11-19)

1. **Rusk** once served with a knight who ate hearts and was never right again; the Church took him.
   (`characters/rusk.md`, `supporting-cast.md`)
2. **What the world knows about hearts**: desperate men eat them and are ruined; the Church forbids it
   and buys every heart; nobody has heard of one turning to ash. (`power-and-seal.md`)
3. **Mana colour is common knowledge**: white, Church white-gold. Ember would be noticed. Plant before
   ch 9. (`power-and-seal.md`, `mana-visuals.md`)
4. **Coring age**: most knights core at 17–18, if ever. (`power-and-seal.md`)
5. **Maribel wants to be needed by Wren**; the good match is the respectable cover. Her "I don't want to
   know" is about *what* Wren is, never what she does. (`characters/maribel.md`)
6. **Isolde is as formal with Maribel as with Wren**, and isn't oblivious to the nights; her agent works
   out what she suspects. (`supporting-cast.md`)
7. **Ch 7: no six-day ride.** Wren asks Quill to search for pale-eyed babies. (`outline-arc1.md`)
8. **The Church is slow in arcs 1–2** because young Crane collects instead of reporting, and the war
   sends the Church east from ch 13. Crane gets an agent. (`antagonists.md`)

## Findings so far

- `characters/reviews/rusk-ch05-06.md`
- `characters/reviews/maribel-ch05-07-12-21.md`
- From Bennet's listening (2026-11-19), to fold into the batches:
  - Rusk's "you'll have me to look after as well" is said twice (ch 6:52, 6:67).
  - Her senses are explained too often: hearing (ch 5:379, 6:119, 6:156), the cold (ch 6 three times,
    ch 7, ch 10), "It wasn't dark to me" (ch 11, 21, 24, 25).
  - The forms read as a girls' event; add that sons do them too.
  - Her strength against the Iron Company: nobody remarks on it. The company should have its own theory.
  - **The kilns (ch 21)**: she should struggle, desperate to save Bram. Corin's bolt saves *her*.
  - Core, shard and heart: say once, after the first heart, how they connect.
  - `wartime-logistics.md` contradicted ch 9 on the dowry (fixed 2026-11-19).

## Carry-forward

Changes made in earlier batches that later chapters must honour.

From batch 1 (ch 1–4, 2026-11-20):

- **Ch 7: where Cassian found Rook is Lessing, not Lantern Hill.** Ch 2 has "Found unburnt in the ashes
  of Lessing"; Lessing is the borderfolk farm village under the eastern ridges where she was a field hand
  from four, burned in the war's fifth year. Ch-07.md:157–160 ("What I did know was where I'd found her
  ... Lantern Hill") must say Lessing. Wren knows nothing of where Rook was born; Quill's search goes
  along the ridge villages above Lessing, and Lantern Hill reaches Wren, if at all, only in his report.
- **Ch 11:** the ledger's "Lantern Hill" (ch-11.md:269) is Rook's birth village, a name Wren never had
  from Cassian. Ch-11.md:272 ("Four years ago I'd watched the headwoman's face close") must fit the
  revised ch 7 (Quill's report, not Wren's own visit).
- **Ch 7:354** (Maribel: the midwife told Isolde at the birth) now carries the decided fact; keep it.
- **Ch 8: Cassian joined the Iron Company at 18.** Decided by Bennet 2026-11-20, superseding the
  earlier 21 in this note. The book's arithmetic forces 18: Cassian "should have been six" when Wren
  was born (ch 3) with the war fifteen years away; Millbeck, the first war summer (Wren 15), is his
  21st year; the war runs twelve years to his death at 33 (ch 1's ash); Wyle Crossing, the same
  calendar date in both lives (this-life Wren 12), is his 18th year. The sword at nineteen "before the
  war" (ch 1) and Tollard's "twenty-one-year-old smith's son" in the war's first winter (ch 23) both
  stand. "Eighteen" at Wyle Crossing (ch-08.md:106–111) stays.
- **Ch 5 on:** Isolde took the oak practice sword out of the armoury (ch 4); the armoury itself is not
  locked (ch 5:149 still works). Isolde stood at the yard gate twice in Rusk's first month and saw only a
  clumsy girl. She has spoken more in ch 3–4 ("Who taught you that?"), so ch-05.md:387 "She never did"
  needs rewording.
- **Ch 5 on:** Edric hires and pays Rusk; Isolde gave him the "something pretty" brief. Nobody says
  "your lady mother is paying".
- **Ch 5 on:** the bell tower has a beam Wren hangs from (no bell rope at age four; ch 13's rope that
  rings is fine).
- **Ch 5 on:** Maribel's cold feet are named once in ch 3; ch 3's second visit and ch 4's have none.
  Later visits should name them only when they do something.
- **Ch 10:** Nurse lost Wren once already at a fair, buying ribbons (ch 3), and was shouted at for it.
  When Wren sends her to the sweet-seller, Nurse should hesitate or say so.
- **Ch 6 on:** "show a power once": the shard's "slow and hot" is gone from ch 3's Kindling and ch 4;
  don't bring the adjectives back.
- **Comic (later):** bible.yaml:301 makes Nurse the wet nurse; she isn't (a carter's wife from the
  village was). Part 3–4 scripts are to be redone from the new prose anyway.
- **Ch 8 (Wat Fenner's inn in Varn) and anywhere else:** Halden's old-life river rescue is now at
  Ostley, not Varn; Varn is Pell's gutter only.
- **Forty-one went up the Throat, two came down** (ch 1–2). Later recalls of the count should match.
- **Ch 5 on:** Isolde gave Rusk the oak practice sword; Edric agreed to the lessons at supper (not
  overheard). Maribel does her own hair; Isolde braids only Wren's.
- **Ch 3 new plants:** "why here" (Wren's wrong theory, for Hesk in arc 6); "There were other names,
  too ... I was keeping them"; "My captain's first, because he would be the first to go" (Gage, ch 13).
  Ch 14:276 and ch 27:262 still quote the six names, unchanged.

From batch 2 (ch 5–7, 2026-11-20):

- **Ch 7 has no ride (decision 7).** Wren never went east, never saw Lantern Hill, the headwoman, the
  loft boy or the farm wife; Quill's unnamed ridge-road tinker did, and Quill read her his report. Rusk
  never left Ashgrove; there was no Haskett, no "summer fever" cover, no six nights.
- *(Superseded 2026-11-20: the ridge night and the lie count are cut; "I will" in ch 13 is the only lie.
  See the status section at the end.)* **Ch 9:117** "I'd told him one lie before, on the ridge road, the year I looked for Rook": the first lie
  is still to Rusk (the false drake over the ridge, ch 7: "the first lie I'd ever told him in words"), told
  in the tack room; the night was on the ridge above the Greywood, not the ridge road. Say "on the ridge".
  Ch 5's "I know" is gone (she says nothing; "He took my silence for a yes"), so the count (ch 9 second,
  ch 13 third) stands. A later chapter may call ch 5's silence a lie of sorts, but shouldn't count it.
- **Ch 11:272–273** "Four years ago I'd watched the headwoman's face close like a door, because she'd
  thought I was the Church": now second-hand. E.g. "Four years ago Quill's tinker had watched the
  headwoman's face shut like a door, because she'd thought he was the Church's man." *(Optional, flagged
  only: the tinker's asking may be what frightened her into giving the child to the kind man.)*
- **Ch 11:355–364** ("He'd guessed there was a she, four years ago on the ridge... somebody I owed")
  still works: Rusk asked on the ridge night, sourced by her looking in every Wendle cradle.
- **Ch 10:42–45** ("For two years he'd told me every month"): she met Quill the spring she was ten, and
  at eleven added the pale-eyed search (ch 7). Ch 10 could let Quill's knowledge of the grey wagon
  grow from that search ("There's people pay for children like that... I'd as soon not", ch 7), and
  "five years of drake scales" (ch-10.md:133) is right.
- **Ch 11 (Rusk goes to Quill first) is now planted** in ch 6: "Quill gives a fair weight, for a thief.
  Count your change." Rusk knows Quill by repute and knows where she goes on market days.
- **Ch 12:11–13** "a carter I'd trust with my own mother... goes up the ridge road": a different man.
  Quill's tinker won't go up again ("Ask twice... they hide them somewhere you'll never see", ch 7), and
  Wren knows a second asking frightens the ridge.
- **Ch 12:208** "the angry kind that doesn't make any noise" is verbatim from ch 7:31 (kept there, first
  use). Vary it in ch 12.
- **Ch 8 on: Hob** is kept on at the yard gate and in the tack room at half a groom's wage, one-armed,
  and Wren pays the other half. He doesn't do full groom's work; he's at the gate seeing who rides in.
- **Ch 8 on: Nurse** sleeps across the nursery passage (from Maribel at eleven) and looks in with a
  candle. The sisters still share the nursery bed.
- **Ch 8 on: the red ribbon** is in Maribel's box (she washed it after the drake). The braid uses "the
  everyday black ribbon". Arc 5's spear cloth comes from Maribel's box.
- **Ch 9 on: mana colour is planted** (ch 5, at the pool: white for a knight's edge, white-gold for a
  priest's, ember only on Cassian's chest at the Sun Altar). Ch 9's silk at noon can lean on it. *(Superseded 2026-11-20: she cuts with no edge.)*
- **Ch 8 on: her stage** is named once on the page: Tempered, at eight (ch 5).
- **Ch 9 on: Rusk's heart-eater knight** is on the page (ch 6, unnamed, told to the moon), so his fear
  of the Church taking her has a source.
- **Ch 9 on: Isolde's window** looks over the orchard (ch 7); she stood outside the closed nursery door
  one night and talked to Maribel through it, ending "Goodnight, Maribel". She gives no instruction
  (decision 6). Not six nights.
- **Ch 12** (Edric: "after I'd spoken to you, they did") still matches ch 6; Edric never says *thief* in
  ch 6 either.
- **"Something with jewels in it"** is now said the night of Isolde's door (ch 7), not before a journey.
  Still owed at Maribel's wedding (arc 3).
- **Cael Morrow is one thing**: a battlefield in the last year of the war (ch 1 "seven months ago"; ch 2
  now "This last year he had carried me off the field at Cael Morrow"; ch 5 a drake through the baggage
  lines; ch 6 its hide sold "the last winter of the war"). Back-edit to ch 2 only.
- **Ch 8 on: Quill knows of Tarrow** (a pale-eyed boy hidden in a loft) and that Lantern Hill hides
  something. Wren was relieved it was a boy and is ashamed of it.
- **Ch 8 on: Rusk asked once** ("Who is she?", his first question since *Where's the heart?*). Hob takes
  the grey at the gate and doesn't ask. Maribel briefed Rusk on the apple-tree story.
- **Ch 8 on: the sword** is kept in the nursery window seat under the winter blankets (not under a hearth
  board). Rusk's wait spot is the tack room, not the water trough.
- **Hearing, the cold, "two floors down"**: shown once in ch 5–6 and now only used. Later chapters
  shouldn't explain them again (ch 10's slush and ch 11's "It wasn't dark to me" are Bennet's list).

## Status

| Batch | Chapters | Reviewed | Bennet ruled | Prose fixed | Re-checked |
|---|---|---|---|---|---|
| 1 | 1–4 | yes (2026-11-20) | Claude decided, Bennet to confirm | yes (2026-11-20) | yes (2026-11-20) |
| 2 | 5–7 | yes (2026-11-20) | Claude decided, Bennet to confirm | yes (2026-11-20) | yes (2026-11-20) |
| 3 | 8–10 | | | | |
| 4 | 11–12 | | | | |
| 5 | 13–14 | | | | |
| 6 | 15–17 | | | | |
| 7 | 18–20 | | | | |
| 8 | 21–23 | | | | |
| 9 | 24–26 | | | | |
| 10 | 27–29 | | | | |

## Status: the Instinct edition is canon (2026-11-20)

Bennet adopted the Instinct edition (`comic/source-instinct/`) as the canon prose on 2026-11-20: its
29 chapters were copied over `comic/source/` and published to the site. That edition ran the remaining
character reviews for ch 1–29 in one pass and logged every edit, with its reasons, in
`comic/source-instinct/reviews/ch-NN.md`. Its decisions for Bennet are listed in
`comic/source-instinct/README-source-instinct.md` (the join age is decided: 18).

Bible files updated to match (2026-11-20): `outline-arc1.md` (ch 7, 9, 13), `outline-arc2.md` (ch 24,
27, 29), `power-and-seal.md` (the unedged silk cut; hearts heal through the breakthrough), `concept.md`,
`antagonists.md`, `ending-and-arcs.md` (calendar anchors), `pacing-review.md`, `threads.md`, and the ch 6–8
ledgers in `characters/` (Rusk, Hob, Isolde, Maribel, Edric, first-reader, Old Tam). The ledgers for ch 9
onward haven't been written yet; write them from the new prose.

**Changes that cut across chapters:**
- Ch 7: no ridge night and no lie. Rusk asks "Who is she?" on the road home from Wendle; the shard
  attempt is from the bell tower.
- Ch 9: the forms are won on skill alone: no edge, a dark stone, 29 to 27. No lie; Halden casts no
  deciding mark.
- Ch 13: "I will" is the only lie she ever tells Rusk.
- Ch 29: Rook doesn't ask "Are you coming back?"; "Twenty days" and a nod.

**Prose left over from the cut ridge night and the deciding mark (fixed 2026-11-20, Bennet approved):**
- `ch-10.md:45` "After the ridge" → "After the tinker's report".
- `ch-11.md:369` "four years ago on the ridge" → "four years ago on the Wendle road".
- `ch-09.md:449` "he'd given a Ninth Grade girl the last mark" → "he'd liked a Ninth Grade girl winning".

