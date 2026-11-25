# Seven Held the World

An original dark-fantasy manhwa-style webtoon, built on the pipeline from *After the Apocalypse*.
Cassian, a mercenary hero, dies at the Throat and is reborn as Wren Ashgrove, a baron's younger daughter.

## Layout

| Path | What it is |
|---|---|
| `prose/chapters/ch-NN.md` | The finished story, one file per chapter. **Canon.** The comic and the audiobook are both made from it. |
| `prose/story/` | The story bible: `plan/` (premise, arc outlines, ending and timeline, pacing rules, threads), `world/` (lore: geography, court, power and the seal, antagonists, cast, logistics), `characters/` (one file per character, review protocol and chapter reviews) and `working/` (audits and revision notes, not lore). |
| `prose/archive/` | Earlier and alternative prose editions. Not canon. |
| `comic/` | The comic: `bible.yaml` (art bible), `state.yaml` (continuity ledger), `parts/` (panel scripts), `refsheets/`, `panels/`, `out/`, `maps/` and `handoff.json` (image hand-off state). |
| `audio/` | The full-cast audiobook: `cast.yaml`, `labels/`, `scripts/`, `tools/`, `queue.json`. |
| `docs/framework.md` | The production framework: what to do for a new chapter, a prose change or the end of an arc, then audio, then comic. Tracked by `prose/story/tools/pipeline.py`. |
| `docs/comic-handoff.md` | Protocol for the Drive hand-off folder (image requests). The audio equivalent is `audio/drive-README.md`. |
| `CLAUDE.md` | Working notes and rules for Claude Code; indexes the story bible. |
| `install.py`, `requirements.txt`, `start-editor.sh` / `.cmd` | Setup and editor launchers. |

The comic pipeline lives in the `webtoon-comic` skill at `.claude/skills/webtoon-comic/`; the review agents are in `.claude/agents/`.

## Setup

1. `python install.py` installs the Python packages and checks for `rclone`.
2. Configure an rclone remote named `comics:` for Google Drive (or set `COMIC_HANDOFF_REMOTE`).
   Hand-off goes through `Comic Handoff/<handoff_folder from bible.yaml>`.
3. `./start-editor.sh` (Windows: `start-editor.cmd`), then open http://127.0.0.1:8780.
