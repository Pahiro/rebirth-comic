#!/usr/bin/env bash
# Render review listening scripts with the local soundstage Qwen3-TTS. Usage: review_tts.sh FILE.md [more.md ...]
set -euo pipefail
export HF_HOME=/mnt/games_nvme/ai/soundstage/models/huggingface HF_HUB_CACHE=/mnt/games_nvme/ai/soundstage/models/huggingface/hub
export TORCHINDUCTOR_CACHE_DIR=/mnt/games_nvme/ai/soundstage/uv-cache/inductor TRITON_CACHE_DIR=/mnt/games_nvme/ai/soundstage/uv-cache/triton
export HF_HUB_OFFLINE=1
HERE="$(cd "$(dirname "$0")" && pwd)"
for f in "$@"; do
  "$HOME/Projects/soundstage/alexandria/app/env/bin/python" -u "$HERE/review_tts.py" "$(realpath "$f")"
done
