#!/usr/bin/env bash
# Generates a synthetic 1080x1920 test clip into media/ (gitignored). No real content, no cost.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p media/example
ffmpeg -y -v error -f lavfi -i "testsrc=size=1080x1920:rate=30:duration=8" \
  -f lavfi -i "sine=frequency=330:duration=8" -af volume=0.3 \
  -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest media/example/sample.mp4
echo "wrote media/example/sample.mp4"
