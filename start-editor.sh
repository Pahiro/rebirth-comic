#!/bin/sh
# Start the comic editor on this repo's comic, then open http://127.0.0.1:8780 in a browser.
# Set COMIC_HANDOFF_REMOTE first if your rclone remote isn't called "comics".
HERE="$(cd "$(dirname "$0")" && pwd)"
exec python3 "$HERE/.claude/skills/webtoon-comic/app/server.py" "${1:-$HERE/comic}" --port 8780
