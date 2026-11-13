# Panel review checklist

Open every returned image with Read, alongside its panel entry and the state in force at that panel (`check_script.py DIR PART --show pXX` prints both). Check each image against the list below. Any failed item means **REDO**.

1. **Headcount.** The number of people matches `characters` (+ `extras`). Nobody is missing and nobody extra appears.
2. **Identity.** For each character, check against their lock string:
   - skin tone and ethnicity match their **family heritage**, and family members match each other
   - hair colour, length and texture
   - age and build
   - permanent marks (scars, glasses)
   - the current outfit, from the ledger if it has changed
   
   Compare with that character's last approved panel, not just the text.
3. **Setting.** Interior vs exterior matches the location. Check for sky visible in a room, or walls and ceiling in an outdoor shot.
4. **Lighting and world state.** Lighting is consistent with the ledger:
   - power off: no lit bulbs, lamps, screens or streetlights
   - time of day
   - weather
   - injuries and bandages present
5. **Continuity props.** Objects a character is holding or has lost, damage to the location, and positions carried over from the previous panel.
   - **The background matches the scene so far.** Put the panel beside the earlier panels at the same place. Everything established there is still in view: barricades, crowds, wreckage, bodies, a door broken in, ash or snow lying. If it's missing from the art, check that the ledger and `blocking` carry it before asking for a redraw.
   - **Nothing is doubled.** No second bridge, gate or doorway behind the one the characters are standing on or in.
   - **Props match their sheet**: shape, length and parts. A straight poker stays straight, never a blade. A prop seen in several panels with no sheet is a reason to make one.
6. **Art style.** Compare against the `style_reference` panel and the previous approved panel:
   - line weight
   - shading (flat cel vs gradients)
   - palette
   - proportions and face style
   - background treatment
   
   Drift toward photo-real, a different anime look or painterly rendering is a REDO.
7. **Outfit details.** Every garment's colour and material is as described. Prints and logos appear only on the side they're pinned to: a back view shows `outfit.back` with no front print bleeding through, and a front view shows the front print.
8. **Shot.** Framing roughly matches `shot`, and there is headroom for the balloons this panel needs.
9. **No text.** No garbled letters, fake signage words or generated speech bubbles.
10. **Anatomy and artefacts.** Hands, extra limbs, melted faces.
    - Count the thumbs and fingers on every hand that holds something (a sword hand came back with two thumbs).
    - Creatures keep their body plan and leg count: a four-legged beast stays low on four legs, and every leg joins the body where it should.
11. **Physical sense.** People stand where they can: on the roadway, not on top of a 80 cm parapet. Sizes, heights and sides match the map and the previous panel.
12. **Dead or spent things look it.** No glow on a dead creature, and no power light once the power has gone.
13. **Power at the right strength.** Effects match the stage and direction in the project's mana rules: gathering flows in, striking flows out, and the tell (ember eyes) appears where the script asks. Eyes are their sheet colour when they aren't lit.

## Review file format (`parts/part-NN.review.md`)
```
## p04 — REDO
- Tunde rendered with light skin; family okafor heritage is "Nigerian, deep brown skin" (matches Mara in p02)
- ceiling light is on; ledger power = off since 1/p09
Fix: regenerate with the prompt below (heritage + no-power clause moved to the front)
    <tightened prompt>

## p05 — PASS
```

When writing a tightened prompt, **change the structured fields** (`action`, `lighting`, `shot`) and re-run `check_script.py --write`. Don't hand-edit the prompts file, or the next run overwrites the fix. If the generator keeps getting a trait wrong, move that trait earlier: put it in `identity`, or front-load the heritage. The same failure three times in a row is worth reporting back to the user. It may be a limitation of the generator, and they may want to use a reference image or regenerate from the last approved panel.

## Reference sheets
Check each returned sheet before running `--approve`:
1. **Layout.** It shows one person in four full-body views (front, three-quarter, side, back) plus a face close-up, on a plain background, with no labels or text.
2. **Consistency within the sheet.** All five views are clearly the same person: face, skin tone, build and proportions.
3. **Heritage.** Skin tone and ethnicity match the family heritage, and sit alongside approved sheets of their relatives without clashing.
4. **Outfit.** Every garment matches the description. The front print appears only in the front-facing views, and the back view shows `outfit.back`.
5. **Changes.** For a new version, compare it side by side with the previous sheet. **Only** the listed changes differ, and each change is visible in the views where it should be (a left-forearm bandage shows in the front and side views).
6. **Style.** It matches `style_reference`.

A rejected sheet gets a REDO with a tightened field in the bible or ledger. Never approve "close enough": every panel that character appears in inherits that sheet's mistakes.
