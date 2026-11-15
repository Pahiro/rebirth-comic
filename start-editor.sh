#!/bin/sh
# Start the comic editor on this repo's comic, then open http://127.0.0.1:8780 in a browser.
# Remote use: ./start-editor.sh --host 0.0.0.0   (LAN + tailnet)
#         or: ./start-editor.sh --host <tailscale-ip>   (tailnet only)
# Set COMIC_HANDOFF_REMOTE first if your rclone remote isn't called "comics".
HERE="$(cd "$(dirname "$0")" && pwd)"
DIR="$HERE/comic"
case "$1" in
  ""|-*) ;;
  *) DIR="$1"; shift ;;
esac
exec python3 "$HERE/.claude/skills/webtoon-comic/app/server.py" "$DIR" --port 8780 "$@"
