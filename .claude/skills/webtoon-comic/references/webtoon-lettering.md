# Webtoon pacing and lettering

## Pacing (adapting prose to panels)
- **One beat per panel.** One action, one reaction or one line of dialogue that changes something. If a paragraph has three verbs, it may need three panels.
- A typical prose chapter of 2–4k words becomes 25–45 panels. Dialogue-heavy chapters need more panels, not bigger balloons.
- **Open every scene with a wide establishing shot.** This fixes the location, interior or exterior, time and lighting before any close-ups.
- **Vary the shots**: wide → medium → close → reaction. Don't put three close-ups of the same face in a row unless that's the point.
- **Use silent panels for weight.** An empty panel after a reveal lets the reader feel it. Webtoons scroll, and white space is a pacing tool.
- **Mark scene breaks** with `scene_break: true`, which gives a long gutter. Use it whenever time or place jumps.
- **Compose each scene, don't stack identical boxes** (manhwa layout, set per panel with `frame` and `gap`):
  - action → `wide` strips with `tight` gaps, some with `tilt`; two quick beats → a pair of `half`
  - reactions → `inset` close-ups, often with `overlap` so they sit on the panel that caused them
  - suspense → a `pause` gap, then a `tall` reveal; a shock → `bleed`
  - dialogue → `full` panels with headroom; never cram a conversation into `half` panels
  - vary it: three panels of the same frame in a row reads like a slideshow

## Balloons
- **One speaker per balloon. About 25 words at most**, and fewer is better. Split longer speeches into two balloons on consecutive panels or stacked.
- **Order from top to bottom**: whoever speaks first sits highest. The letterer enforces this inside a panel.
- **Tails point at the mouth.** Set `to: [x, y]`. Off-panel speakers use `speaker: offpanel` (no tail) or a balloon in the gutter.
- **Keep balloons off faces and key action.** Give panels headroom: compose shots with empty sky, wall or ceiling at the top. Put "leave empty space at the top of the frame" in `action` if needed.
- **Balloons and captions live inside the panels** by default, and can break the border (`break: true`) to bridge two panels. Gutter placement (`pos: above` / `below`) is for an off-panel voice or overflow, not the norm.
- **Pick the balloon by type**:
  - `thought`: cloud with a trail of bubbles; the character's internal voice
  - `whisper`: dashed outline
  - `shout`: spiky burst; use sparingly
  - `narration`: caption box, top-left inside the panel it introduces; keep it short
  - `sfx`: big coloured lettering placed on the art, kept to a word or two

## Narration carries only what the picture can't
The prose is a source, not a caption track. When a line of prose becomes a panel, the picture has
already said everything it describes, so cut those words from the caption. Keep a caption only for:
- **what's inside her head:** a judgement, a decision, a memory, what she knows that the people around her don't
- **what can't be drawn:** time passing ("Six days."), a sound or smell offstage, a number, a name the reader needs
- **the voice:** the one dry line that is Wren, kept short ("He'd never been able to do an A.")

Cut, every time:
- setting and appearance ("a low stone place with a slate roof"): that's the panel
- action and blocking ("He came and leaned on the parapet"; "Dagny bellowed from the water"): that's the panel, and the balloon's tail
- speech tags and stage directions ("he said, not looking round")
- feelings the face already shows, and feelings at a beat (comic rule 4)
- explanations of lore, customs or callbacks

**Budget:** most panels carry no caption. A part averages under 10 narration words a panel (about
1,000 for a 100-panel part; parts 16–18 ran 23–36). One caption to a panel, rarely two; a run of silent
panels is the point, not a gap. Shorten what you keep: "Six days to Tollard, and the snow behind us all the
way" becomes "Six days. The snow came after us." `check_script.py` warns when a part runs over the budget.

## What never goes in an image prompt
Dialogue, captions, signs with words, sound effects. Image models garble text, and baked-in text can't be fixed. Describe a sign as "a hand-painted warning sign" and letter it as `sfx` if the words matter.

## Special voice balloons (`style:`)
A balloon style says *whose voice this is*, so readers take a new style as a new speaker. Use them sparingly.
- A character's default goes in the bible (`balloon: dragon`); a single line takes `style: <name>` and
  `ornate: true` for its impact moment (a shout always gets the ornament).
- `dragon`: a non-human voice (Vharoth): near-black, charred edge, ember text and glow; jagged when it
  roars; sparks on ornate lines. The other Elders have their own (`storm`, `grove`, `tide`, `rot`, `shade`, `dawn`).
- `ember`: a *human* speaker whose control slips, so draconic power cracks through her voice (Wren).
  Still a pale balloon, so it reads as hers, but scorched at the edge and smouldering; jagged on a shout.
  Reserve it for the rare beats where her power shows in front of someone (two or three a season). Everyday
  channelling keeps her normal balloon and lets the art carry the power.

## Singing (`type: song`)
A wavy-edged balloon in italic with two or three ink music notes (white-outlined, so they read on dark
art) drifting off its upper rim. Use it for any sung line; keep the lyric short, and let a caption carry
the commentary ("with all the wrong words").
