# Untitled Rebirth: working notes for Claude

An original dark-fantasy webtoon. Cassian, a mercenary hero, dies at the Throat and is reborn as
Wren Ashgrove, the Ninth Grade younger daughter of a baron's house. The story plan is in `prose/story/`,
the finished prose is in `prose/chapters/`, and the comic pipeline is the `webtoon-comic` skill in
`.claude/skills/` (also rsynced to `~/.claude/skills/`). Bennet owns the story; anything not yet
decided is a proposal for him to sign off.

**Workflow:** `docs/framework.md` is the order of work for a new chapter, a prose change, or the end of an arc
(plan → draft → housekeeping → review → **audio** → prose sign-off → separate comic go → **comic**). Run
`python prose/story/tools/pipeline.py status` and `changed` per that doc before starting anything.
Audio is requested as soon as a chapter is reviewed, so Bennet can review it by ear before approving (2026-12-17: his
go to push stands for reviewed chapters). The comic only after Bennet's own go. Never push audio for unreviewed prose, and never push comic requests
without his say-so for that batch.

## Project map

| Path | What it is |
|---|---|
| `prose/story/` | The story bible: plan, world and lore (indexed below). |
| `prose/chapters/ch-NN.md` | Finished prose, one file per chapter. **Canon.** The comic is planned from these. |
| `comic/parts/part-NN.yaml` | The panel script for one chapter: panels, blocking, lettering. Part N = chapter N. |
| `comic/parts/part-NN.status.json` | Pipeline status for that part (generated). |
| `comic/bible.yaml` | Art bible: style, character looks, places, props, dragon balloon styles. |
| `comic/state.yaml` | Continuity ledger: injuries, outfits, what people hold, time and weather, by panel. |
| `comic/refsheets/`, `refsheets.yaml` | Character and place reference sheets. |
| `comic/panels/NN-pMM.png` | Generated panel art (part NN, panel MM). |
| `comic/out/`, `comic/site/` | Lettered output and the reader site. |
| `comic/handoff.json`, `handoff-inbox/` | The Instinct image-generation hand-off (via `handoff.py`). |
| `prose/rewrite/` | Drafts of the edition 3 rewrite, under **new** chapter numbers (1-57). Not canon until an arc is approved and swapped into `prose/chapters/`. |
| `prose/archive/` | `edition-2-2026-12-22/` is the full 58-chapter edition (prose, bible, audio and comic scripts) saved before the rewrite. Also earlier and alternative editions of the prose (`source-v1-2026-11-19/`, `source-instinct/`). Not canon. The Instinct edition was adopted as canon 2026-11-20 (its chapters are now `prose/chapters/`); keep its `README-source-instinct.md` (decisions for Bennet), `PROTOCOL-source-instinct.md` (the tightened review protocol) and `reviews/ch-NN.md` (every edit and why) as the record. Edit `prose/chapters/`, not the archive copies. |
| `docs/comic-handoff.md` | The Drive hand-off folder protocol for image requests. |
| `prose/story/samples/` (if present) | Older pipeline samples. Not canon. |
| `audio/` | The full-cast audiobook. `cast.yaml` (voices), `labels/ch-NN.txt` (who reads each quote), `scripts/ch-NN.json` (built by `tools/build.py`; prose verbatim), `labels/rw-NN.txt` and `scripts/rw-NN.json` (the edition 3 rewrite, new numbers), `tools/carry_labels.py` (copies labels from the old chapter), `tools/handoff_queue.py` (`--rewrite --reuse auto` for the rewrite), `tools/samples.py` (sends chapters to Instinct via `Comic Handoff/<folder>/audio/`), `queue.json` (what's been sent), `tools/casting.py` (builds the casting page from `casting/template.html` and `casting/voices.json`, published as the "Seven Held the World Casting" artifact; Bennet's A/B picks are in its database and get applied with `samples.py --approve`). `tools/shelf.py --watch` moves finished chapters from Drive to the AudiobookShelf library (Proxmox host `root@192.168.1.199`, `/media/shared/usb/downloads/audiobooks/Bennet/Seven Held the World/`, `NN - Title.mp3`); `shelf.json` records which request each shelf file came from. The rewrite goes to "Seven Held the World (rewrite)" (`shelf-rewrite.json`), delivered by the systemd user service `rebirth-shelf` (`shelf.py --watch --only rw`, every 5 minutes; log: `journalctl --user -u rebirth-shelf`). Don't run a second copy for `rw` while it is active. `audio/reviews/*.md` are listening scripts of arc reviews and plans for Bennet, rendered to MP3 locally by `tools/review_tts.sh` (soundstage's Qwen3-TTS on the GPU, not Instinct). After editing a chapter's prose, rebuild its script: a new quote changes the numbering, and the build fails until the labels are fixed. Re-queues are patches: lines carry a content-hash `id`, unchanged ones are marked `keep`, and Instinct reuses them from its line store on Drive (`results/lines/`), rendering only the changed lines (see `audio/drive-README.md`). |

`*.yaml.bak` files are backups. Never read lore from them.

## The story bible (`prose/story/`)

Lore lives here so that the prose never has to explain it. Read **all** of these when **outlining an arc**.
For a single chapter, the reading set in "Before writing" below is enough.

| File | What it settles |
|---|---|
| `plan/rewrite-framework.md` | **Read first (from 2026-12-22).** Which chapters of arcs 1-4 are rewritten, revised or left alone (57 chapters), old-to-new numbers, what keeps a reader reading, the cliffhanger rules, the rules for Wren, drakes and power, order of work. Wins over the series map and old outlines for these arcs. |
| `plan/edition3-as-written.md` | What the edition 3 drafts in `prose/rewrite/` change, chapter by chapter, with inventions Bennet hasn't approved marked (P). |
| `plan/series-map.md` | Read second. Arcs 4–10 built from the characters: each arc's engine (one chain of causes), what everyone wants, the two-sentence solution and its cost, chapter one-liners. Also the tests every arc and chapter must pass (§2) and why arc 3's plot went wrong (§1). Proposal from 2026-12-17, awaiting Bennet's sign-off. |
| `characters/voices.md` | The voice sheet: how each speaker talks, what they never say, the rules for every conversation, and which in-world words each person would really use. Keep it open while writing dialogue. |
| `plan/concept.md` | The premise, Wren's life stage by stage, the Grades and the Kindling Rite, the open questions. |
| `plan/ending-and-arcs.md` | The ending, the Seven Elder dragons, the series arcs and **the timeline and ages**. |
| `plan/outline-arcN.md` | Chapter-by-chapter outline for arc N. Arcs 1 and 2 exist; arc 3 ("The Examination", rebuilt 2026-11-25) has signed-off scene lists and drafted prose (ch 30-44), revised after a continuity review and the Maribel/Edric/Isolde passes (2026-11-25, `prose/story/characters/reviews/arc3-*.md`), awaiting Bennet's review. Arc 4 ("The Drowned Queen", ch 45–58): shape signed off 2026-12-17; `outline-arc4.md` v0.1 has wants, scene lists and timeline, awaiting sign-off. |
| `plan/pacing-review.md` | The comic rules and the **callback ledger** (every plant and its payoff). |
| `world/power-and-seal.md` | Power stages, the rules of the seal, the fight scale per arc. |
| `world/mana-visuals.md` | How mana looks on the page (colour, light, direction). Accepted. |
| `world/antagonists.md` | Every villain: crime, how they're caught, and their fate. |
| `world/supporting-cast.md` | Allies and family: roles, rituals, stages, paths through the series. |
| `world/geography.md` | The map: regions, the King's Road, the Throat, which arc happens where. |
| `world/court.md` | Ranks (dukes, earls, barons; the Church of the Dawn), the nine curtsies, men's bows. |
| `plan/threads.md` | Everything on the page that could be called back: loose plants, repeated lines, habits, objects, the narrator's voice. |
| `world/wartime-logistics.md` | Wartime money and duty: the levy and crown compensation, King's Road supply, Church novice pay, dowries in a crisis, and the coinage (12 coppers to the silver, 20 silver to the gold) with every price on the page. |
| `world/factions-and-the-war.md` | The human side of the war: the Compact of great houses (Tarrow), the Crown's game, free companies, early Ardent probing, and where each shows in arcs 2–9. Draft, proposal. |
| `world/old-life.md` | Cassian's erased life: the Iron Company before and through the twelve-year war, year by year, with ages; why this life drifts (Cassian's absence, Wren's changes, the shard's pull); what Wren's memory can and can't be trusted for. Background only, never on the page. Partly a proposal. |
| `world/bestiary.md` | Drakes and their kinds: each land's drakes take after its Elder (Cinderlands: ash-drake, slag-back, cinder-kite), which ones spit tar (only true dragons and Elders breathe fire), body plans for the comic, sketches for later arcs. Cinderlands kinds canon (ch 25–26); other lands are sketches. |
| `working/review-checklist.md` | The expanded chapter review checklist (a superset of "Review the draft" below); use it before any part script. |
| `working/chapter-audit.md` | The ch 1–29 audit (2026-11-13): findings, callback-density verdicts, exposition flags for the comic. Working notes, not lore. |
| `characters/` | One file per character: history, voice, and a **knowledge ledger by chapter** (what they know, how, what they suspect). Each has a review agent in `.claude/agents/` (Sonnet) that reads a chapter *as* that character, following `characters/_protocol.md`. Sifted findings go in `characters/reviews/`. **When to run them (Bennet, 2026-12-17, to save usage):** not per chapter. Run them once per arc, in batch, at the arc's end (framework §3), plus `first-reader` on an arc's climax chapters if wanted. `story-judge` (Opus 5.6; is it a good story?) runs on a scene list before sign-off when a chapter is new or risky, and once per arc. While drafting, the character files and `voices.md` do their job. |
| `working/revision-arc1-2.md` | The arc 1–2 revision (from 2026-11-19): method, Bennet's decisions, findings, status by batch. |
| `working/digests/ch-NN.md` | One ~400-word neutral digest per chapter (who's present, what happens, who learns what, held-to lines, end state), written from the prose only. Review agents read these for earlier chapters instead of the full text. Regenerate a chapter's digest whenever its prose changes; `tools/build_presence.py` warns about stale ones (line count in the header no longer matches). |
| `working/presence.md` | Generated index of which chapters each character is named in. Agents check it first and skip chapters they're not in. Rebuild with `python3 prose/story/tools/build_presence.py` after prose changes. |
| `working/slices/ch-NN/`, `working/repeats/ch-NN.md` | Derived by `python3 prose/story/tools/chapter.py prepare NN` (gitignored; rebuild, never edit). `<agent>.md` is a character's witness slice (their scenes only, with real line numbers); `PLAN.md` is the run list with prompts and report paths; `repeats/` holds the repeat-checker's mechanical candidates. `chapter.py arc N` and `chapter.py ledgers` do the arc-level batch plan and ledger lint. Lifecycle: `docs/framework.md` (§7 is the scaling rules). |

**Adding lore:** when a question of world-building gets settled (titles, customs, money, the
calendar...), put it in the file it belongs to, or a new file in `prose/story/` if none fits, and **add a
row to this table**. A lore file that isn't listed here won't be read.

**Updating threads:** whenever you notice a thread, update `threads.md` in the same piece of work.
That applies while writing prose, reviewing it, editing a part script or lettering, not only after a
chapter is written. A thread is a line, habit, object or minor character a later chapter could call
back to, or a new use of one already listed. Add new ones with their chapter. Add the chapter to
threads that recur. Move a thread to the ledger in `pacing-review.md` once it has a payoff.

**What wins:** published prose (`prose/chapters/`) beats the plan. If a plan file contradicts a written
chapter, fix the plan, or raise it with Bennet if the chapter looks wrong. Check new lore against
earlier chapters before writing it down (ch 4 had already fixed that there are nine curtsies, and
which one is the third).

## Before writing a new chapter's prose (`prose/chapters/ch-NN.md`)

1. Read the **reading set**: `plan/rewrite-framework.md`, `plan/series-map.md` (the arc's section and §2), `characters/voices.md`, the
   outline for the current arc (`prose/story/plan/outline-arcN.md`), the file of every character on the page,
   and the previous chapter. Then grep the rest of the bible for each rule, place or custom the chapter
   touches. If the arc has no chapter-by-chapter outline yet, read the whole bible, write the outline from the
   arc's section of the series map, and get Bennet's sign-off.
1b. **Wants before scenes.** Under the chapter's entry, one line per person on the page: what they want in this
   chapter, and what they'd do about it if Wren weren't there. The scenes follow from those wants. If a scene
   needs someone to act against theirs, change the scene.
2. Reread the previous chapter's prose, and any earlier chapter the outline calls back to, so
   echoed lines are quoted exactly.
3. From the callback ledger in `pacing-review.md`, list every plant and payoff that falls in this
   chapter and every plant whose payoff is coming soon. Each one must appear in the prose. Then
   scan `threads.md` for loose threads this chapter could pick up, and offer Bennet the best ones.
4. Check the comic rules in `pacing-review.md`: setup on the page, a ritual where one is planned, a
   quiet panel before each hit, silent beats, an aftermath chapter after a major peak, and mirror
   compositions instead of flashbacks. Callbacks are never explained by narration.
5. Check ages against the timeline (Wren and Rook are 11 years apart; see `ending-and-arcs.md`) and
   that anyone erased with Cassian doesn't remember him.
6. Wren is a grown man's mind in a girl's life. Narration that compares her to her younger self
   should be about what she saw differently, not what she was too young to grasp.
7. Lore stays off the page. Wren uses a custom (the sixth curtsy, a form of address) without
   explaining it; the explanation lives in `prose/story/`.
8. **Scene list, signed off before any prose.** Put a table in the arc outline under the chapter's
   entry, one row per scene: *what changes* (what someone learns, decides, loses or gains), *what it
   adds*, *what's lost if it's cut*. A scene that changes nothing is cut. Two scenes that change the
   same thing are merged (ch 10 had two Quill visits and two bedtime nights). Each scene must follow
   from the one before by "because" or "therefore", not "and then". Check the list against earlier
   chapters too, so a scene the reader has already had isn't repeated.
9. **Timeline and who-knows-what.** Under the scene list, give the chapter's days in order: where each
   character is, and what each one knows and from whom. Keep gaps tight; a "three weeks later" needs a
   reason. Every fact or expectation Wren acts on needs a source on the page (ch 10: she knew she'd
   lose the braid only once Quill had said the brothers take the hair).

Get Bennet's sign-off on 8 and 9 before writing the chapter.

## Review the draft (before anything else is built from it)

Run this over the finished prose, fix what it finds, then show Bennet:

- **Logic before detail** (`series-map.md` §2): each problem is solved by someone's in-character choice, not by
  a rule or a procedure; the chapter rests on at most the arc's one mechanism; nobody acts against their want.
- **Dialogue:** the rules at the top of `characters/voices.md`. No procedure spoken aloud, no one telling the
  listener what they know, no speech over ~60 words unless it's a reading or a story, world words only from
  people who'd use them.
- **Fixing a hole:** when a check below finds a "how?" or "why?", fix it by simplifying the plot, then by an
  object or act, then by leaving it unsaid. A line of explanation is the last resort, and never a speech
  (arc 3 got heavier with every explanatory fix).
- **Repeats:** does any scene, beat or line do the same job as another, in this chapter or an earlier one?
- **Sources:** does everything Wren knows, expects or plans for come from the page?
- **Cost to others:** when Wren acts, who else is affected (family, servants, Rusk, the people she
  leaves waiting), and does she weigh it? (Ch 10: Nurse on the market cross, her father waiting for a
  ransom letter.)
- **The other side's logic:** do villains and bystanders act sensibly from where they stand? Why
  don't they notice, recognise or suspect her? (Fane didn't know her: the bruised face, the cropped
  hair, her face turned away.)
- **Canon:** search `prose/story/` for the rules the chapter touches (hearts, the seal, ranks, customs,
  what each character has been told) and check the prose against them and against earlier chapters.
  (Ch 12 had Edric say "not one heart", contradicting ch 6, where Wren leaves the Greywood hearts.)
- **Voice:** would this character say this, in these words? Edric never says a hard thing straight
  out; he comes at it sideways and chooses not to know.
- **The clock:** does each action take a believable time, given what's going on around it? Nobody
  sits down to read a ledger with thirty children crying and the house across the yard (ch 11: she
  scans it standing). Account for every gap: Rusk had the news at nine but met her before dawn,
  because Quill told him to wait.
- **Bodies and power:** can this body do this, at this stage? Check `power-and-seal.md` for what she
  has. A girl doesn't drag a man twice her size; she drops him (the kick). If she does something only
  her power explains (seeing in the dark), say so once on the page, without showing the power.
- **Mechanics of things:** walk through doors, locks, pegs and bars step by step. If she breaks out
  of a pen, the pen she later locks someone in has to still lock (ch 11: the forced door, a peg from
  the next pen).
- **Everyone accounted for:** at the end of a scene, where is every person who was in it, or near
  it? Who finds the aftermath, when, and how the authorities hear (Fane's man; the Duke found at first
  light; the Church's man from the inn).
- **Who knows whom:** relationships the action depends on must be possible. Rusk and Quill know
  each other through years of her scales; Quill, who thinks she's helpless, wants her to have backup.
- **Ordinary behaviour:** do people do the obvious, sensible thing? Nurse waits until dark, then goes
  home and tells Edric. Edric sends Rusk, and his men search the roads.

## No part script until the prose is signed off

Don't write `part-NN.yaml`, its ledger events, bible entries or sheet lists until Bennet has approved
the chapter's prose. Every prose change after the script exists means renumbering panels, re-keying
`state.yaml`, regenerating the refsheet entries and moving memory panels. Build each part once.

## After writing it

- Mark the ledger in `pacing-review.md`: append `(planted ch NN)` or `(paid ch NN)` to each row the
  chapter delivered. Add any new plant the chapter created, with its intended payoff.
- Write the chapter's digest (`prose/story/working/digests/ch-NN.md`, format as in the existing ones) and
  rerun `python3 prose/story/tools/build_presence.py`. Review agents depend on both. When running
  the character agents, skip any whose presence.md line shows they're absent from the chapter, and give
  a stretch of chapters to one agent in a single batch run instead of one run per chapter.
- If the prose changed the plan (a new character, a moved beat, a different fate), update
  `ending-and-arcs.md` and the arc outline in the same commit.
- Add the chapter's new threads to `threads.md`: anything a later chapter could call back to (a
  line, a habit, an object, a minor character). When a thread gets a payoff, move it to the ledger.
- If the prose invented a piece of world-building, write it into the story bible (see **Adding lore**).
- Tell Bennet which plants and payoffs the chapter carries, and anything derived that he might want
  to override.
- Text changed later in a part's script (`part-NN.yaml`) gets copied back into `ch-NN.md`, so the
  prose and the comic agree.

## Decisions that are easy to get wrong

- Brenna is Cassian's **younger** sister, two years younger (ch 3: she's 9 when he would have been 11).
- Joren is secretly Pell. "Pell" was the name Cassian gave him, and Wren never tells him.
- Halden never faces a dragon himself.
- The acolyte at Wren's Kindling (ch 3) is young Aldous Crane. Nobody says so until arc 9.
- Lord Edric Ashgrove is a **baron**. The head of the Church is the **High Luminant**.
- Villain fates not yet set are Claude's call when outlining an arc; flag them for Bennet.
- Wren's mole is on her right cheek, the viewer's left.
- The threshold at the end lies outside space and time. Wren never returns.
- Arc 3 (2026-11-25): Wren does **not** plan to kill Voss; she kills him in self-defence at the Church's Examination. Guest-right was dropped (the Church takes her at once). Maribel is told about the draconic power in ch 40 but **not the rebirth**. Hild is not in the escape. The Drover's pull (not a command) is how she leaves the Lances; six Lances and Sister Aubrey die. Timeline (days from Voss's visit): Voss killed day 55; Wren home day 60; Lisle strikes her name day 65; the gathering night of day 66; Wendle about day 71; Gage's camp about day 75. Voss's black hand reaches for her first. Hild's carts leave for Harrow's End nine days before Wren reaches Wendle; the outcome is unknown. Wren hides, on purpose, that the Greywood pull was hers.

## Comic pipeline notes

### Chapter length and action planning (from arc 2)
Aim for **85–100 panels a chapter** (Bennet, 2026-11-12). The extra length goes into action that is
planned, not padded: every fight location gets a `map` in bible.yaml, every action panel gets
`positions` and `camera`, and each fight gets a beat sheet (who moves where, in order) so frames follow
on from each other (`references/action-staging.md`). Plan this when the chapter's scene list is made,
so the prose carries enough distinct moves.

### Say what is going on (`scene:`)
Every panel is drawn alone, so each scene's first panel gets a `scene:` line: who is doing what to whom, where everyone
in the room is, what glows and why (Bennet, 2026-12-20, after 38/p66). It carries to later panels in the same place; write a
new one when the situation turns. `action` says what is seen in this frame, as plain facts, with no similes copied from the prose.
`check_script.py` lists panels with no scene in force and actions with similes.
In a mapped place, `present:` gives everyone else in the room a spot and a pose (Bennet, 2026-12-20: Clement and Thole vanished
during the Voss fight). Wider shots then include whoever the camera would see. Update it whenever someone moves, falls or leaves.

### Flashback / memory panels
A panel that shows something the reader has already seen is **the earlier panel itself, faded**, not
a redraw: `python3 .claude/skills/webtoon-comic/scripts/memory_panel.py comic/panels/02-pNN.png
comic/panels/03-pNN.png [--crop x0,y0,x1,y1]`. Don't send it to Instinct (a redraw never matches).
Only a memory that was never on the page gets generated, with the earlier panel attached as reference.

### Dragon balloon styles
Each Elder dragon speaks in its own balloon (letter.py `BALLOON_STYLES`). Set `balloon:` on the
dragon when it enters bible.yaml: Vharoth `dragon` (set), Ythril `storm` (yellow), Ostrakar `grove`
(green), Sarneth `tide` (blue), Morvaine `rot` (olive), Hesk `shade` (grey), Auren `dawn` (gold).
All are near-black painted balloons like Vharoth's, with the colour in the rim, text and glow (Bennet
found pale fills too cartoonish, 2026-11-07). Ordinary lines are just the colours; impact moments
(a shout, or `ornate: true` on a line) add the ornament border: lightning, bramble roses, bubbles,
rot drips, smoke, a clock dial. Keep ornate lines rare. Ostrakar's flowers are stand-in shapes until
real blossom PNGs go in `.claude/skills/webtoon-comic/ornaments/flowers/`.

### Automatic balloon placement (from part 5)
Automatic placement is the default: new part scripts leave `pos:` off dialogue, so balloons avoid
faces, hands and figures and aim their tails at the speaker (letter.py + autoplace.py, keep-clear
maps from `keepclear comic N`, run automatically by `handoff.py pull`). Parts 1-4 set
`auto_place: false` to keep Bennet's hand placement. Give blocking a clear left/right for each
speaker so tails find the right face.
