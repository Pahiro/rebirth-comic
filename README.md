# Seven Held the World

An original dark-fantasy manhwa-style webtoon, built on the pipeline from *After the Apocalypse*.
Cassian, a mercenary hero, dies at the Throat and is reborn as Wren Ashgrove, a baron's younger daughter.

## Layout

| Path | What it is |
|---|---|
| `story/plan/` | Premise, arc outlines, ending and timeline, pacing rules, threads and callback ledger. |
| `story/world/` | Lore: geography, court and ranks, power and the seal, mana visuals, antagonists, supporting cast, wartime logistics. |
| `story/characters/` | One file per character, plus the review protocol and sifted chapter reviews (`reviews/`, raw reports in `reviews/raw/`). |
| `story/working/` | Working notes: chapter audit, review checklist, arc 1–2 revision log. Not lore. |
| `comic/source/ch-NN.md` | Finished prose, one file per chapter. **Canon.** |
| `comic/parts/` | Panel script and status for each chapter (`part-NN.yaml`, `part-NN.status.json`). |
| `comic/bible.yaml`, `comic/state.yaml` | Art bible and continuity ledger. |
| `comic/refsheets/`, `comic/refsheets.yaml`, `comic/panels/`, `comic/out/`, `comic/maps/` | Reference sheets, generated panel art, lettered output, maps. |
| `comic/handoff.json` | State of the image-generation hand-off to Instinct. |
| `comic/archive/` | Earlier and alternative prose editions. Not canon. |
| `audio/` | Full-cast audiobook: `cast.yaml`, `labels/`, `scripts/`, `tools/`, `queue.json`. |
| `docs/comic-handoff.md` | Protocol for the Drive hand-off folder (image requests). The audio equivalent is `audio/drive-README.md`. |
| `CLAUDE.md` | Working notes and rules for Claude Code; indexes the story bible. |
| `install.py`, `requirements.txt`, `start-editor.sh` / `.cmd` | Setup and editor launchers. |

The comic pipeline lives in the `webtoon-comic` skill at `.claude/skills/webtoon-comic/`; the review agents are in `.claude/agents/`.

## Setup

1. `python install.py` installs the Python packages and checks for `rclone`.
2. Configure an rclone remote named `comics:` for Google Drive (or set `COMIC_HANDOFF_REMOTE`).
   Hand-off goes through `Comic Handoff/<handoff_folder from bible.yaml>`.
3. `./start-editor.sh` (Windows: `start-editor.cmd`), then open http://127.0.0.1:8780.
