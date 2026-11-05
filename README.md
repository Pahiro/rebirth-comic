# Untitled rebirth comic (working title)

An original dark-fantasy manhwa-style webtoon, built on the pipeline from *After the Apocalypse*.

| Path | What it is |
|---|---|
| `story/` | Story development: concept, outline, world notes. |
| `comic/source/ch-NN.md` | Finished prose, one file per chapter. The comic is planned from these. |
| `comic/` | Comic data: `bible.yaml` (style, characters, places, props), `state.yaml` (continuity ledger), `parts/`, `refsheets/`, `panels/`, `out/`. |
| `.claude/skills/webtoon-comic/` | The Claude Code skill, scripts and editor. Loaded automatically when Claude Code starts here. |

Setup: `python install.py`, then `./start-editor.sh` and open http://127.0.0.1:8780.
Instinct hand-off goes through the Drive folder `Comic Handoff/<handoff_folder from bible.yaml>`
via the rclone remote `comics:` (override with `COMIC_HANDOFF_REMOTE`).
