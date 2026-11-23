# Comic Handoff: Rebirth Comic

Shared folder between Claude Code (planning, continuity, lettering, the editor app) and Instinct (artwork).
Bennet triggers each batch with one WhatsApp message to Instinct: "new requests in Comic Handoff / Rebirth Comic".

## Folders
- `requests/`   one JSON file per image request, written by Claude Code / the editor. Never edited by Instinct.
- `references/` reference sheets (characters, props, locations) the requests point at. Versioned names, e.g. `alex-v5.png`.
- `results/`    images from Instinct.

## Request file: `requests/<request_id>.json`
```json
{
  "request_id": "r-0001",
  "panel": "p30",
  "version": 2,
  "aspect": "portrait | wide | tall | square",
  "prompt": "full image prompt: composition first, then style, setting, characters, action, lighting",
  "attach": ["references/mother-v1.png", "references/loc-boys_room-v1.png"],
  "change": "optional: what must differ from the previous version",
  "no_text": true
}
```
Attach every listed reference image when generating. They show what people, objects and places look like,
never how to frame the picture: follow the prompt's composition.

## Results
Save the ORIGINAL full-resolution image (not a preview or screenshot) as:
`results/<request_id>_<panel>.png` (or .jpg if that's the native format), e.g. `results/r-0001_p30.png`

If a request fails or is blocked, write `results/<request_id>_<panel>.failed.txt` with the reason instead.
Never put text, captions or speech bubbles in the image: lettering is added afterwards.

## Done marker
After finishing a batch, write `results/batch-<first_id>-<last_id>.done` (empty file).

## Reference-sheet requests (kind: "sheet")
Requests with `"kind": "sheet"` ask for a NEW reference sheet, with nothing attached.
This is a NEW, original comic: design each character, object or place fresh from the prompt. The art style is dark, gritty Korean manhwa, as each prompt describes. The first sheet (cassian-v1) sets the look for the whole comic: once it exists, other sheets attach it as a style reference — match its art style exactly.
If a request has `based_on`, it is a later look of the same person as that earlier request. Keep everything identical to the earlier sheet except what the prompt changes, and draw the `based_on` request first.
Save each one as results/<request_id>_<name>.png at the original resolution.

## Redo requests
A request with a non-empty `change` is a redo. Your previous attempt is attached from references/ (named <name>.<old request id>.png). Keep what is right in it, change what `change` says, and save the result under the NEW request id.

## Panels queued before their sheets
Some panel requests list attachments under `results/` instead of `references/`: those are your own
reference-sheet results (e.g. `results/r-0005_rook-v1.png`). Finish the sheet requests they name first,
then attach those files to the panel. If you saved a sheet as .jpg, use the .jpg.

## Audio (full-cast audiobook)
Audio requests live in their own subfolder, `audio/`, with their own README, cast and results. They have
nothing to do with the image requests here: Bennet triggers them separately ("new audio requests in Comic
Handoff / Rebirth Comic / audio"), and image batches should ignore that folder.
