---
name: webtoon-comic
description: Adapt prose (fanfic, short stories, chapters) into a vertical webtoon-style comic with consistent characters and continuity. Plans every panel before any art exists, locks each character's look (family members share ethnicity/skin tone), tracks world state (power outages, time of day, injuries, outfits) in a ledger, builds copy-paste prompts for an external image generator, reviews the returned images for drift, and letters the result with speech/thought balloons and narration. Use when someone wants to make a comic or webtoon from a story, plan comic panels, write image prompts for comic panels, check generated comic art for consistency, or add speech bubbles to panels.
---

# Webtoon comic pipeline

The art comes from an image generator Claude can't drive (e.g. a WhatsApp AI). Claude's job is everything around it:
- **before**: plan the panels, lock the characters, track continuity, build the prompts
- **after**: review the returned art, then letter it

Most consistency failures in AI comics come from improvised prompts: the race swaps, rooms that turn into streets, lights that come back on after a blackout. **This pipeline never lets a prompt be improvised.** Prompts are assembled by `scripts/check_script.py` from structured data.

Scripts are in this skill's `scripts/` directory; run them with `python3` (they need PyYAML and Pillow). All comic data lives in a project folder the user picks (e.g. `~/Comics/<title>/`), never in the skill:

```
<comic>/
  ../prose/chapters/ch-NN.md      prose, one file per chapter
  bible.yaml             style, families, characters, locations, constraints
  refsheets.yaml         versions of each character's look; refsheets/<char>-vN.png
  state.yaml             continuity ledger
  parts/part-NN.yaml     panel script
  parts/part-NN.prompts.md   generated, for pasting into the image AI
  parts/part-NN.review.md    Claude's review of the returned art
  panels/NN-pXX.png      art returned by the user
  out/part-NN/           lettered strip.png + slice-NN.jpg
```

## Hard rules
1. **Plan before generating.** Don't produce a prompt for a part until its whole panel script exists and `check_script.py` passes.
2. **Lock strings are untouchable.** A character's look is defined once in `bible.yaml` (`heritage` via their family, `identity`, `outfit`). It changes only through a ledger event (`<char>.outfit`, `<char>.injury`) or a deliberate edit to the bible that the user agrees to.
3. **Relatives share a heritage.** Ethnicity and skin tone go in `families.<name>.heritage` and never in `identity`. A character only overrides it with a `heritage_reason` grounded in the text (adopted, mixed parentage).
4. **Every world-state change goes in the ledger** the moment the prose establishes it, and stays in force until the prose undoes it. Examples: the power goes out, night falls, it starts raining, someone is hurt, someone changes clothes. When in doubt, add an event.
5. **One location equals one setting.** Interior and exterior are fixed per location. A scene that moves from the porch to the lounge uses two locations.
6. **No text in images.** Dialogue, captions, SFX and signs are all lettered afterwards.
7. **One art style, stated once.** `bible.style` is detailed: line art, shading, palette and proportions. It goes first in every prompt. Never put medium or style words (anime style, photorealistic, watercolour...) in a panel; the checker rejects them. Once the user approves a panel, record it as `style_reference`. If the generator accepts images, tell the user to attach that panel to every request with "match this art style exactly". During review, compare every panel against it.
8. **Every character has a current reference sheet**, attached to each panel they appear in, and the sheet is regenerated whenever their look changes (see step 5).
9. **Held and recurring objects are props.** Each one is defined once under `props:` with type, colour, shape, materials and wear. Characters hold them only by id, through the ledger (`<char>.holding` / `<char>.carrying`, which never triggers a new character sheet). Loose objects in a scene go in the panel's `props:`. Free-text props are rejected. Key props get `sheet: true`, which gives them an object reference sheet that is attached wherever they appear.
10. **Recurring places have a fixed layout.** Each gets a `layout` with exact counts and positions ("exactly one window, on the wall facing the house"), and `sheet: true` for an environment sheet: a top-down plan plus three views. Changes to a place go in the ledger as `<location>.<attr>` (a door broken in, a fire), which triggers a new location sheet. Panels with two or more characters, or where position matters, get a `blocking` line saying who is where.
11. **Fill gaps by deriving, then lock them in.** When the prose (or canon) doesn't say what someone wears or looks like, choose specific details that fit the story and record them in the bible, with a `# derived` comment. From then on they are canon for the comic. List the derived choices in your summary so the user can override them. Only when the user wants to settle something themselves, mark it `CONFIRM`: sheets with that marker wait, and a panel prompt containing it is refused.
    **Say what is going on.** Each panel is drawn alone, by a generator that has not read the panels round it. Set `scene:` on the first panel of every scene, and again whenever the situation turns: who is doing what to whom, who holds whom and with which hand, where each person is, what glows and why. It carries to every later panel at the same location (cutaways elsewhere don't end it; `scene: none` or `scene_break: true` does) and goes into each prompt. Write it as plain facts for someone who has read nothing. The `action` then says what this frame shows, also as plain facts: no similes, no "the thread" or "the door" for a power, no unnamed "her" who isn't in the frame. If a held wrist runs out of a close-up, say where the arm leaves the frame. Rebirth 38/p66: "the colour comes up in his face like wine poured into a glass", with no word of the fight, came back as a man posing by a lamp with his chin on the hand that was meant to be gripping her wrist.
    **Say who is in the room.** On a location with a `map`, `present:` gives everyone who isn't the subject a place and a pose: `present: {clement: {at: [2.2, 1.0], pose: pressed against the wall behind his desk}}`. It carries like `scene:`; give a person again when they move, `name: null` when they leave. Every wider panel whose camera would see them gets them added in the background, with their sheets (`unseen: [name]` leaves one out of a panel). Rebirth 38: the fight panels listed only the two fighters, so a notary, a steward, an orderly, a strapped-down child and two fallen men vanished and reappeared. A panel added late in a part carries `state_at: pNN`, because the ledger reads the panel number.
12. **Outfits are described down to the details**: colour, fit and material for each garment. Every print, logo, patch or badge is pinned to the side it's on (`outfit.front` / `outfit.back`). Any panel that shows a character from behind sets `facing: {<char>: back}`. Then the prompt describes the back of the outfit and leaves out the front print. Otherwise generators copy a chest print onto the back.
13. **Lessons from earlier image generation** — the prompt builder already handles the first three:
   - Reference sheets drag panels toward the sheet's own composition. Prompts open with `Composition: <shot>, framed exactly like this: <action>`; close, insert, POV and under-something shots drop the place sheet; tight shots state that legs and feet are out of frame.
   - The style swatch leaks its *content* into unrelated scenes (a burning street into deep space): give such panels `style_ref: false`.
   - A panel with no characters attaches no sheet, so it has nothing to copy the style from and comes back soft and flat (rebirth 6/p102). Give it `style_ref: panels/NN-pXX.png`, an approved panel of a similar shot. The bible's `panel_style_reference` sets a default for all panels; a character sheet is never used for this.
   - A body in frame: give the character a `pose` (lying, motionless) so the head count says so. If the model still animates them or swaps roles with the living character, drop them from `characters` and describe the body under `extras`.
   - A story detail the model keeps dropping (a platform's height, a door's position) goes in the panel's `blocking` in plain spatial words, not just the bible.
   - If a location sheet itself got a detail wrong, crop it down to the views that are right, or reject it; the next version is drawn fresh, not from the rejected file.
14. **Lessons from the rebirth comic (2026-11).** Each of these cost a round of redraws:
   - **Anything that must look the same in several panels gets a sheet**, even when it is part of a place: a pyre, a cage, a cart, a throne. Make it a prop with `sheet: true` and list it in the `props:` of every panel where it shows. A phrase such as "a ring of stacked firewood" came back as upright logs, flat stacks and a cone in one scene. Describe it the same way in the location's description/layout too, and say what it is never ("never a cone"): the location sheet draws it as well, and a different version there teaches the model a second design.
   - **Don't bake a state that will change into a location's description.** "A lake of molten fire" stayed molten in every panel after the dragon died, because nothing changed the description. When a big event changes a place (a fire goes out, a wall falls, snow settles), add a `<location>.<attr>` ledger event at that panel, which makes a new location sheet. After writing a scene's climax, walk through every location in it and ask what is different now. Do it for every break-in or break-out too: in rebirth 13/p37 the drake tore the front door out with its frame, and the door came back whole in eight later panels. It also applies to aftermaths that last for days, such as ash, flood or snow. The funeral the day after the Ashfall was drawn green, because the ledger had cleared the ash.
   - **What a scene has set up at a place stays in the background of every later shot there.** That means barricades, a crowd, wreckage, bodies. The generator draws only what the panel names, so put it in `blocking` and `extras`, and put any bodies in `characters:` with a `pose`. Rebirth 13/14: the gate shots lost the carts and the men behind the gates, and Edric on the broken post had an empty gateway behind him, with no Rusk or drake.
   - **A different level of a place is a different location.** A fight on a cliff top, a roof or a wall walk gets its own location and sheet, even when it shares a map with the place below. Rebirth 21: the old drake fight on the quarry rim used the quarry's sheet, and every close shot put the fighters on the quarry floor with kilns behind them. Describe what the new spot can't see ("the quarry floor is hidden below the edge") and give the map the same coordinates so cameras still line up.
   - **Standing on a structure is its own location, even for quiet scenes.** Rebirth 22: every close shot on the Millbeck bridge came back with "the bridge" drawn in the background, because the location text describes the bridge from outside. Give the top of it its own location (`millbeck_parapet`): describe the roadway, the parapets and what is beyond them, say the structure itself is never seen from there, copy the map, and put how someone sits or stands on it in the sheet with a mannequin (which side the legs go, which way they face).
   - **Say whose hand it is.** A hand alone in `extras` comes back as a stranger's (a man's hand holding Wren's carving; an adult hand touching Rook's). List the owner in `characters` with a `pose`, frame it over their shoulder, and describe the hand by its sleeve and age.
   - **A gate, a door or a wall someone is "at" needs a sheet saying inside and outside**, with mannequins placed. Rebirth 22: one gate turned into two, and the two characters switched sides of it from panel to panel.
   - **Never name a landmark as the background of a camera that stands on it.** From the bridge's roadway, "the bridge behind them" came back as a second bridge. Describe what is beyond it instead (the parapet, the river, the bank). The checker's camera error ("mentions the bridge, but from this camera it is out of frame") is a warning about exactly this: move the camera or change the words.
   - **A dead creature needs "dead, no glow" in its `pose` and in `lighting`.** Its identity line ("eyes glowing dull orange, a mouth glowing red-orange") goes into every prompt and wins otherwise. **Creatures keep their body plan:** give a four-legged beast "low on all four legs" and the number of legs in every action pose. Without that it rears up on two legs, or sprouts a leg from its back when it's lying on its side.
   - **A prop held through a sequence needs its sheet before the first panel.** The hall poker was in eleven panels with no sheet and came out as a different object in each, once as a curved glowing blade. And don't script a prop with a sheet to change shape ("the iron bending"): the sheet and the script then disagree.
   - **Power effects go to the stage, concretely** (the project's mana rules, e.g. `prose/story/world/mana-visuals.md`). At a breakthrough, name the eyes, the channels on the face and neck, the aura at the body's edge and the sparks' direction. "Ember lines along her arms" alone came back faint.
   - **Read one assembled prompt (`--show pXX`) for each new mix of characters.** A matcher bug told the generator that Wren "wears headwear" because her hair line says "no cap". It is fixed now with `find_unnegated`; a contradiction like that only shows up in the assembled text.
   - **Pin quantities that drift with a number and a body landmark**, and use the same words everywhere: "rises exactly to his hips and hides his legs completely", not "waist-high" in one panel and "a ring of wood" in the next.
   - **Everyone the action or blocking names goes in `characters:`.** Otherwise the generator invents a stranger (a white-haired captive in place of Rook). The checker warns when a character's name appears in action, blocking, pose or shot but they aren't listed. Don't name someone in a shot ("from Cassian's eye level") who isn't meant to be in it.
   - **A camera behind something solid hides what is on its far side.** From behind a pillar, a man chained with his back to it is invisible, so the generator moves him beside it. Shoot from the front or side; draw `--map pXX` and look. Don't rely on the model to "see through" an object. If you ask for his back against the pillar while the camera sees his back, the generator turns him round to hug the pillar instead.
   - **Hands and arms in contact** (a hand on a head, arms round a spear) are where the generator breaks. When a pose keeps failing, frame the hands out of the shot rather than describing them better.
   - **Some framings come back as multi-panel pages** (a wide aftermath shot, a reaction beat). Re-request them as one tight, single-subject shot with a `pose`.
   - **Sweep the whole scene, not the worst panels.** A rule fixed in the prompts only helps panels drawn after it. After each pull run `scripts/contact.py COMIC PART p24-p59` and look at every panel side by side before choosing what to redraw. Look at the location and prop sheets in the same pass.
   - **A prop that someone stands in or on needs scale and room in its sheet.** Say where the person goes ("a 70 cm gap of bare floor between the logs and the pillar") and add "a plain featureless grey artist's mannequin" in every view; tell the panels not to draw the mannequin. Without it the pyre came back as a solid drum with nowhere to stand. Pin heights in metres on the map landmark ("about 5 m high") so a pillar doesn't shrink to a stump. Describe the room as touch ("the logs almost touching his hips"), not as a gap size: "a 70 cm gap" came back as a corral with doorways in it, and panels then showed a man standing in a tub.
   - **Beds and cots people lie on get a prop sheet with a lying mannequin.** Without one they come back short and square, cutting sleepers off at the knees, and the location sheet bakes that in for every panel (rebirth 16: the novice tent and both wards). Give the length in cm, "long and narrow, never short or square", and a grown-man mannequin lying full length on it; put the same words in the location description, and list the cot in every panel's `props:` that shows one. Panel text alone ("each cot two metres long") didn't fix it.
   - **Identical twins share one sheet:** give the second twin `sheet_as: <first twin id>` and the same identity, hair and outfit text (only the name differs). Panels with either twin, or both, attach the first twin's sheet once (rebirth 17: the Hessel twins). Map coordinates: y runs up the plan (north at the top), so a camera looking toward +y has +x on its right; check `--map` before placing a landmark "on the left".
   - **A held state needs a `pose` in every panel that shows it**, including wide shots. One wide shot without the chained pose had his arms at his sides. Before sending a scene, list the panels where the character has no `pose`.
   - **A later look copies the body of the sheet it is chained to.** Maribel at 8 came back with her toddler sheet's chubby build because the request says "keep everything identical except what the description changes". When a later look is an older age, re-request it with `--note` spelling out what NOT to keep (only hair, eyes, freckles), and compare the result against a sibling's sheet at the same scale before approving.
   - **A new look is drawn from the closest earlier sheet**, not simply the last version: the one with the fewest changed attributes, where a new age or identity counts most (`closest_prev` in check_script, also used by handoff). Sibling looks of a new age (day dress, court gown, nightdress) all chain from the first sheet of that age, so they take two rounds, not one per look. Pin one by hand with `from: N` on the refsheets.yaml entry.
   - **Furniture that comes and goes is a prop, not a location change.** A cradle in the baby years and a bed later are props with sheets, listed in each panel's `props:`. The room keeps one sheet.
   - **Map the table, not just the room.** A meal or council scene cut into close-ups changes what is on the table from frame to frame (rebirth 5/p18-p19: candelabra, jug and bowl moved between two panels; a reader noticed). Before scripting a table scene: (1) give the table setting one prop with `sheet: true` that pins every object, its count and where it stands ("one three-branch candelabra at the lord's end, one pewter jug and one bowl in front of the lady's place, a plate at every seat; nothing else"), and list it in every panel at the table; (2) give the room a `map` with the table as a landmark, each seat as a landmark or viewpoint, and the main table objects as small landmarks (`candelabra`, `jug`); (3) give every panel `positions` for the seated people and a `camera`, so the checker says which side each person and object is on and what is out of frame. Same for a desk, an altar, a workbench.
   - **A creature or prop drawn into another sheet needs its own sheet attached.** Give the prop or location `sheet_refs: [quarry_drake, prop:fallen_drake]`: those approved sheets are attached and the request waits until they exist. Without it, the dead drake in the kiln came back as a generic horned dragon (rebirth 21, 2026-11-19). **Don't stage anything as "half hidden inside, half sticking out of a hole"**: it failed three times, coming back as a small drake perched on the roof. Open the structure up (the roof collapsed to a low ring) so the whole body shows the same way from outside and inside. **A dead beast lies on its side, never on its back**: "on its back, head twisted onto its side" came back with an upside-down face (mouth above the eyes, both eyes on one side) and a belly-up blob with no countable legs. Say "the right way up, the eye above the jaw" and "exactly four legs, limp toward the front".
   - **Move rejected sheets with plain `mv`, then check with `ls`.** `git mv -k` silently skips untracked files, which left a rejected sheet in place to be attached as "your earlier sheet" to its own redo.
   - **Check every view of a location sheet for mirroring**, approved or not: swapped walls (door and fireplace changing sides) or pews facing the wrong way. The sheet layout no longer asks for a reverse angle for this reason. A mirrored approved sheet also poisons every later version chained to it.
   - **Run `check_script.py --write` after a sheet is requested or rejected**, so `refsheets.yaml` records the version. Otherwise an edit to that look reuses the old image file as if it were current. Move a rejected sheet into `refsheets/rejected/` before requesting its replacement.
   - **`--change` attaches the previous attempt**, which anchors its composition. Use it to fix a detail, not to re-stage a shot or fix anatomy (rebirth 6/p70: three redos came back as the same broken arms). `--fresh` sends the change as a plain instruction without the old picture; the editor's redo dialog does that unless "Start from the previous attempt" is ticked: for a new camera or blocking use `--note`, and withdraw a stale request with `handoff.py COMIC PART cancel --only r-NNNN`.

**Rejections from the editor.** Bennet rejects panels and sheets in the editor with a reason instead of sending redraws himself. When he says there are rejections, run `scripts/rejections.py COMIC [PART]`: each one shows the reason and the panel's current fields. Fix the cause where it lives (panel blocking/pose/camera, the ledger, the bible or a sheet), run check_script, then send the new request (`handoff.py COMIC PART panels --only pXX --fresh --change "..."`; for a sheet move the rejected file to refsheets/rejected/ first). Tell him what you changed for each.

## Workflow

### 1. Ingest the prose
For a fanfiction.net story, the chapter URL is `https://m.fanfiction.net/s/<story>/<chapter>/`. FFN is behind a Cloudflare challenge ("Just a moment..."). In a real browser it clears by itself after a few seconds, with no input needed.
- Headless browsers (Obscura) never clear it. Tested 2026-10-30: the page reached "Verification successful. Waiting for m.fanfiction.net to respond" and stayed there through two minutes of waiting and a reload. Don't spend time retrying.
- Use Claude in Chrome, and tell the user that's why. Navigate to the page, then wait until the title no longer contains "Just a moment" before reading it. Fetch one chapter at a time at a normal reading pace.
- If Chrome isn't available, ask the user to paste the chapter text.

Save the clean prose to `prose/chapters/ch-NN.md` (this repo; elsewhere `source/`). Strip the site chrome and author's notes, but keep the story text exactly.

### 2. Build or extend the bible (`bible.yaml`)
Start from `references/bible-template.yaml`. Read the whole chapter first, then fill in the bible:
- **Characters**: everyone who appears. Use the prose, any canon the story is built on, and existing art, in that order. Where all three are silent, derive concrete details yourself and lock them in (rule 11) rather than stopping to ask. Vague descriptions are what cause drift.
- **Families**: who is related to whom.
- **Locations**.
- **Style**: one art style string.

For later chapters, add new entries and never rewrite existing ones silently.

### 3. Update the ledger (`state.yaml`)
Walk the chapter and record every state change, using the panel id where it happens (`at: 3/p12`). The format is shown in `references/panel-schema.yaml`. Add `constraints` to the bible for states that have visual consequences. A power-off rule is in the template.

### 4. Write the panel script (`parts/part-NN.yaml`)
Follow `references/webtoon-lettering.md` for pacing and balloons (and its narration budget: captions carry only what the picture can't show, so don't paste prose into them), and `references/panel-schema.yaml` for the fields. For fights and any use of power, also follow `references/action-staging.md` (pick the beat, move the camera, make the world react, draw the power from a source in a direction). Write `action` and `lighting` as plain visual description. Say what the camera sees; don't quote anyone.

**Lay the scene out as manhwa, not a slideshow.** Give each panel a `frame` (wide / tall / inset / half / full / bleed) and, where pacing needs it, a `gap`: tight wide strips for action, inset close-ups for reactions, a pause and a tall panel for reveals. The frame also sets the shape the generator draws, so pick it before writing prompts. **We compose the page; the generator never does.** Each request is one bare picture with no borders, panels or text.

**Location maps and cameras.** A recurring location with blocking that matters (a yard, a small room) gets a `map` in the bible: a size in metres, `landmarks` (a point, a point with `size`, or a `line`, with `desc`, `aliases`, and `contains` for nesting) and `viewpoints` (named camera spots, with `inside` when the spot is within a landmark and `frame` for foreground framing). Small spaces set `depth_scale`. Panels there use `camera: {at, look_at, lens: tele|normal|wide, height: eye|low|high|overhead}` and `positions: {char: [x, y] | landmark}`. From these the checker computes what's in frame, left or right, and at what depth. It also lists what must NOT appear: anything behind the camera, and the structure the camera is in, so there's no treehouse in a shot from inside it. Shots from the same spot then always agree on left and right. Don't name hidden landmarks in `action`/`blocking`; the checker rejects that. `--map pXX` draws the plan with the view cone into `maps/`, so you can check a shot at a glance. Location sheets get the plan attached.

### 5. Validate, then do the reference sheets, then the panel prompts
```
python3 scripts/check_script.py <comic> <part>              # report
python3 scripts/check_script.py <comic> <part> --show p07   # one panel's state + prompt
python3 scripts/check_script.py <comic> <part> --write      # sheets first, then panels
python3 scripts/check_script.py <comic> <part> --approve mara:2 --write
```
Fix every ERROR by fixing the data, not by working around the checker. Read the WARNs.

**Reference sheets come before any panel**, for characters, key props and recurring locations. Each distinct look of a character gets a versioned turnaround sheet in `refsheets/<char>-vN.png`, tracked in `refsheets.yaml`. A look is made up of heritage, identity, hair, outfit, plus ledger attributes such as injuries. Any change to the look, from the ledger (`mara.injury`, `mara.hair`, `mara.outfit`) or from editing the bible, makes the checker require a new version from that panel onward. While any sheet the part needs is missing or unapproved, `--write` emits `parts/part-NN.sheets.md` and holds back the panel prompts:
- A new version is drawn **from the previous sheet**: that sheet is attached, and the prompt says "same person; only these things change: injury, hair". A successor stays on "Wait" until its predecessor is approved, so generate the sheets in rounds.
- Review each returned sheet with the checklist's *Reference sheets* section. Then run `--approve <char>:<version>`. Never approve a sheet you haven't opened.
- If earlier art exists that the user likes (a pilot, a commission), crop the best image of the lead into `refsheets/` and set `anchor_seed`. It is attached to the lead's first sheet so the series keeps that look. Minor characters (`sheet: false`) get only a text lock.
- Set `style_reference` to the lead character's first sheet. That sheet is generated alone first, and every other sheet waits for it and is drawn with it attached, so all sheets share one style. Panels never get a *sheet* as a style reference, because the model would draw that character into the scene. Once the user loves a finished panel, switch `style_reference` to that panel. From then on it is attached to every panel request as well.


**Not waiting for sheets:** `scripts/queue_panels_early.py COMIC PART` queues a part's later sheet rounds and its panels in one go. Each one points at the generator's own pending result and asks it to finish that request first. For redraws after a place or prop change, add `--only p38,p42 --change "..."`: only those panels and the sheets they use are queued, and the note goes in as a plain instruction. Without `--only` it queues every panel in the part.

Once every sheet is approved, `--write` emits `parts/part-NN.prompts.md`. Each panel lists its **Attach:** images: the sheet versions in force for every character in it, plus the style reference. Tell the user:
- in Instinct, attach exactly those images, then paste the prompt unchanged
- send one panel per request
- save the result as `panels/NN-pXX.png`

### 6. Review the returned art
Work through `references/review-checklist.md`. Open each panel image and compare it with its spec and with the character's earlier approved panels. Write `parts/part-NN.review.md` with a PASS/REDO verdict for each panel. For a REDO:
- change the structured fields
- run `--write` again
- give the user only the prompts that need regenerating

Repeat until every panel passes or the user accepts it.

### 7. Letter
```
python3 scripts/letter.py <comic> <part>    # --slice 0 for one long image, --size 26 for larger text
python3 scripts/letter.py <comic> <part> --pdf --title "Story Title" --credit "Story by Author - fan comic"
                                            # shareable PDF: cover + one page per phone slice
                                            # --fonts animeace|komika|comicneue|system (see Fonts)
```
Open `out/part-NN/strip.png` with Read and check:
- reading order
- tails pointing at the right person
- no balloon covering a face
- NOTE lines about overflow

**Publish a reader site:** `python3 scripts/publish.py <comic> [--deploy root@pve:CTID:/var/www/<name>]` builds `site/` from the lettered slices: a contents page plus one vertical-scroll page per part, phone-width, noindex. Parts that aren't lettered yet show as "coming soon". It's plain static files, so any web server can serve it.

Panels are cropped into their `frame` (`focus` moves the crop), and insets overlap earlier panels. To adjust, change `pos`/`to`/`frame`/`gap` in the script and run it again. Panels with no art yet render as grey placeholders, so lay out the whole part before any art exists. Deliver the slices (≤1280px tall, cut in gutters) for reading on a phone.

### Automatic balloon placement
Balloons can place themselves where they cover the least that matters, inside the frame or spilling into the gutter, with the tail aimed at the speaker's face.
- **Keep-clear maps:** `keepclear COMIC PART` (wrapper in `~/.local/bin`; `scripts/keepclear.py` under ComfyUI's GPU Python, with ultralytics in `~/.local/share/webtoon-detect/lib` and the Bingsu/adetailer face, hand and person-seg models) writes `panels/clear/NN-pXX.{png,json}`. `handoff.py pull` runs it after new results. `--sheet out.png` tints every panel to check the detector.
- **Which balloons:** automatic is the default: any balloon or caption with no `pos` (or `pos: auto`) and not dragged. Write no `pos:` for dialogue; set one only where a line must sit in a fixed spot or a gutter (`above`/`below`). A part lettered by hand opts out with `auto_place: false` (then only `pos: auto` lines are automatic). Dragged balloons (`at:`) are never moved. `letter.py --auto` places every undragged balloon; `--auto all` re-places dragged ones too, for comparing (the script isn't changed).
- **Scoring** (`scripts/autoplace.py`): covering a face is worst, then hands, then figures; other panels' art and blank gutter cost a little; the tail's distance to the speaker counts, as does sitting nearer another face or a tail crossing another balloon. The speaker's face comes from `to:` when set, else the panel's `blocking` ("the old knight stands on the left") matched to characters by name and girl/boy/man/woman words (add `aka: [old knight]` to a character in the bible when blocking names them another way). A note says when a tail had to be guessed.
- **Shape:** short balloons break over up to four lines so they come out round rather than wide (`round_wrap` in letter.py). `wrap:` on a balloon, or dragging its corner in the editor, overrides that.
- **Fixing the detector:** the editor's **Keep clear** view tints the map; drag on the art to add a keep-clear box, Shift-drag to mark an area free (saved as the panel's `clear:` list). **Auto-place** hands every balloon in the panel to the solver.

## Fonts
Lettering presets are bundled in `fonts/` with their licence files: `animeace` (default, Anime Ace 2.0 BB, the classic manga/manhwa translation face; free for independent and non-profit comics only), `komika` (Komika Text, free even commercially), `comicneue` (Comic Neue, OFL). All three use Bangers (OFL) for SFX. Switch to `komika` or `comicneue` if the comic is ever sold. Anime Ace lacks some symbols (·, curly quotes in some cases), so keep cover and caption text to plain ASCII punctuation.

## Editor app and the Instinct handoff
- `app/comic-editor [COMIC_DIR]` (also on PATH as `comic-editor`) starts a local editor on http://127.0.0.1:8780.
  - **Panels**: drag balloons (this pins them with `at:`) and tails (`to:`); edit text, framing and story fields. Each change is rendered by letter.py. You can approve the art or send a redraw.
  - **Sheets**: approve, request or redraw reference sheets.
  - **Instinct**: requests, jobs, and the WhatsApp message to paste.
  - **Preview & PDF**: phone-width strip, the PDF, and `part-NN.png` (the whole part as one long image, cover on top). letter.py's `--pdf` / `--png` do the same from the command line.
  - The Panels view renders the edited panel between its neighbours, as it sits in the strip. The neighbours' balloons show as blue dashed outlines. While you drag, a balloon turns **red** if it overlaps another balloon or would be cut off at the strip edge (the red dashed lines), and **amber** if it has left its own panel. letter.py also pulls a dragged balloon back inside the strip and lists every overlapping pair as a NOTE.
- Edits save in the background when you leave the panel (another panel, part or tab, or the browser tab) or press Ctrl+S, not on every change. Saving rewrites only that panel's block in part-NN.yaml and keeps a `.yaml.bak`.
- `scripts/handoff.py` is the transport: request JSON goes to Drive via rclone, and results come back into refsheets/ and panels/. It records state in COMIC/handoff.json.
- The Drive folder defaults to `comics:Comic Handoff/<handoff_folder>` (from `bible.yaml`, falling back to `title`); set `COMIC_HANDOFF_REMOTE` (or pass `--remote`) to use another rclone remote or folder.
- Only images the generator drew are attached to requests. Local draft art never is.
- Freshly pulled sheets come back unapproved.
