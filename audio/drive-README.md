# Audio Handoff: Seven Held the World (full-cast audiobook)

Shared folder between Claude Code (the scripts) and Instinct (voice production). It lives at
`Comic Handoff/Rebirth Comic/audio/` and is separate from the image requests one level up. Never
mix the two.
Bennet triggers each batch with one WhatsApp message to Instinct: "new audio requests in Comic Handoff / Rebirth Comic / audio".

## Folders and files
- `cast.json`: every voice: who it is, age, a voice brief, and any effects. The same for every chapter.
- `requests/`: one JSON file per chapter, written by Claude Code. Never edited by Instinct.
- `results/`: the finished audio from Instinct, plus `voice-map.json` (see "Keep the voices").

## Rule: no pitch shifting
Never change a voice's pitch or speed in post (no asetrate, rubberband or similar). It wrecks the
voice. Ages and disguises come from choosing the right engine voice and from the delivery only.
The only post effect allowed is VHAROTH's reverb and sub-bass layer. A voice with `approved` in
`cast.json` is locked to that engine voice. Update `voice-map.json` to match it.

## Voice samples first (`samples/requests/`)
Voices with `approved` in `cast.json` are locked to `approved.engine_voice`; make
`results/voice-map.json` match those engines exactly. Arc 3 (chapters 30-42) adds new voices that
are not approved yet. Do any open sample requests first, in `request_id` order.
**Don't produce a chapter request that uses a voice without `approved` in `cast.json`.** Bennet
approves from the samples, and a fresh `cast.json` lands here when he does; then those chapters
are clear to make. Produce every other request meanwhile.
- Each `samples/requests/s-NNNN.json` names one `voice`, its `brief`, any approved `related` voices
  (the same person at another age or in another guise: match them), and real `lines` from the
  chapters, with directions.
- Record two takes, A and B, on two different engine voices that fit the brief. Read all the lines
  in each take, in order, with about 0.6 s between them. No pitch or speed changes.
- Save each take as `results/samples/<request_id>_<VOICE>_<A|B>_<engine voice in lower case>.mp3`,
  e.g. `results/samples/s-0003_WREN_NOVICE_A_aoede.mp3`.
- Write `results/samples/batch-<first_id>-<last_id>.done` when a batch is finished.

## Order
Produce the requests in `request_id` order. Earlier chapter requests (a-0001 to a-0029) were
withdrawn and must not be produced. When a chapter has been queued more than once, only its newest
request counts: skip an older one you haven't made yet, and don't remake one you have.

**Rewrite requests** (`"edition": "rewrite"`, output `results/a-NNNN_rw-NN.mp3`) are a second edition with its own chapter
numbers. They never replace the ordinary request with the same chapter number, and are never replaced by one. Everything
else, including `keep` and the line store, works the same way.

## Request file: `requests/<request_id>.json`
```json
{
  "request_id": "a-0001",
  "kind": "audiobook_chapter",
  "book": "Seven Held the World",
  "chapter": 20,
  "title": "Tollard",
  "output": "results/a-0001_ch-20.mp3",
  "tags": {"title": "Chapter 20: Tollard", "album": "Seven Held the World", "artist": "Bennet", "track": 20},
  "voices": {"WREN_NARRATOR": {"who": "...", "voice": "..."}, "...": {}},
  "line_store": "results/lines/",
  "patch_of": "a-0061",
  "lines": [
    {"n": 1, "id": "eb2d5c2adba0", "voice": "WREN_NARRATOR", "role": "title", "text": "Chapter 20. Tollard.", "pause_after": 1.5,
     "keep": {"request": "a-0061", "n": 1}},
    {"n": 2, "id": "74b81320dc96", "voice": "VALE_MOTHER", "role": "dialogue", "text": "\"Want something, love?\"",
     "direction": "coming out with a bucket, friendly", "pause_after": 0.25},
    {"n": 3, "id": "1183b06d0f66", "voice": "VHAROTH", "role": "dialogue", "text": "\"...\"", "stress": ["Yes"],
     "effects": ["large cavernous reverb with a long tail"], "pause_after": 0.5}
  ]
}
```
`id`, `keep`, `line_store` and `patch_of` are described under "Line store" below. `patch_of` and `keep` appear only
on a re-request of a chapter you have already made.

A request may carry `"note"`: a free-text instruction from Bennet for that request (for example, a preview
to send him on WhatsApp as well). Do what it says in addition to the usual result file.

## How to read a line
- **`text` is read exactly as written, every word, in order.** It's the finished prose. Don't
  paraphrase, shorten, skip or add anything. Don't read the quotation marks aloud.
- **`voice`** is the voice id. `voices` in the request (and `cast.json`) describes it.
- **`role`**: `title` is the chapter announcement. `narration` is the narrator, in the narrator's
  voice and pace. `dialogue` is a character speaking in scene.
- **`direction`** says HOW to say the line (emotion, volume, pace). Act it. **Never read it aloud.**
- **`stress`** lists words or phrases that are italic in the prose. Give them emphasis. Never read
  it aloud.
- **`effects`** are post-processing for that voice. Vharoth must sound colossal: deep, with a large
  cavernous reverb and a long tail. A line marked "memory" or "imagined" in its direction should
  sound distant and faint, as remembered.
- **`pause_after`** is the silence in seconds after the line: 0.25 between lines in a paragraph,
  0.5 between paragraphs, 1.5 after the title and 2.0 at a scene break.
- Narration and dialogue in one paragraph run on naturally, the way an audiobook narrator moves
  between "she said" and the speech.

## Keep the voices
The same voice id must sound the same in every chapter. Repeated lines ("Foxes.", "Frost by
morning.", "Come back.") only work if they do.
- On the first batch, choose a voice for every id in `cast.json` and write the choices to
  `results/voice-map.json`: `{"VOICE_ID": {"engine_voice": "...", "settings": {...}, "notes": "..."}}`.
- On every later batch, read `voice-map.json` and reuse it. Never reassign a voice. Add only the
  new ids.
- Related voices are meant to be heard as related, so pick them together:
  - CASSIAN and WREN_NARRATOR should feel like the same person in a different throat.
  - WREN_CHILD, WREN_GIRL, WREN_YOUNG and WREN_ASH are one girl ageing. WREN_ASH is WREN_YOUNG
    in the same engine voice, roughened by delivery only, passing as a boy (no pitch shift).
  - CRANE_YOUNG is a younger CRANE.
  - HALDEN_YOUNG is a younger HALDEN.
  - BRAM and CORIN are twins. Corin has a faint whistle on his s's.
  - ROOK_CHILD grows into ROOK_TEEN.

## Line store: render each line once, patch the rest
Chapters are made line by line, so a retcon should cost only the lines it changed. Keep every rendered
line in a shared store on Drive and build chapters from it.
- **Store:** `results/lines/<id>.mp3`, one file per line `id`. The `id` is a hash of the line's voice, role,
  direction, text, stress and effects, so the same id always means the same words, voice and delivery.
  Identical lines in different chapters share a file. Save each line **before** any chapter-level
  assembly, with no pause baked in (`pause_after` is added when assembling) and no post effects other than
  the line's own `effects`.
- **For every line in a request:**
  1. If `results/lines/<id>.mp3` exists, reuse it. Don't re-render it.
  2. Otherwise, if the line has `keep` (`{"request": "a-0061", "n": 17}`) and you still hold the audio you made
     for that line of that earlier request, copy it into the store as `<id>.mp3` and reuse it.
  3. Otherwise render it, and save it to the store.
  A `keep` marker only means "this line is word-for-word unchanged from that request". If you can't find the
  audio, just render it.
- **Assemble** the chapter MP3 from the line files in `n` order with each line's `pause_after`. The `lines`
  array of a request with `patch_of` is the whole chapter, not only the changed lines: the chapter file is
  always complete.
- **Report:** write `results/<request_id>_ch-NN.lines.json`, a list of `{"n", "id", "reused": true|false}`,
  so we can see what was rendered and what was reused.
- **Never delete or overwrite** a file in `results/lines/`. A changed line has a new id, so it makes a new
  file. We prune stale ones ourselves.
- **Don't change a stored line to "improve" it**, and don't re-render a line you already have because the
  voice map changed. If a voice is reassigned, Bennet will say so and the affected lines get new ids.

## Results
- One MP3 per request at the request's `output` path: 44.1 kHz, mono is fine, at least 96 kbps.
  The whole chapter is one file, in line order, built from the line store.
- Write the `tags` into the MP3's ID3 tags (title, album, artist, track) and use cover.jpg if
  there is one in this folder.
- If a request fails or is blocked, write `results/<request_id>_ch-NN.failed.txt` with the reason
  instead.
- After finishing a batch, write `results/batch-<first_id>-<last_id>.done` (an empty file).
