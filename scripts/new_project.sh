#!/bin/bash
# Scaffold an article fly-over project.  usage: bash new_project.sh <project-dir> [--example demo]
# Layout:  <dir>/engine (renderer runtime, tts)  <dir>/tools (render, voice, finish)  <dir>/reel (the scene)
set -euo pipefail
# Initialization is lightweight. Run article + ElevenLabs gates before production.
SKILL="$(cd "$(dirname "$0")/.." && pwd)"
DIR="${1:?usage: new_project.sh <project-dir> [--example name]}"
[ -e "$DIR" ] && { echo "$DIR already exists; pick a new folder (never overwrite an existing version)"; exit 1; }
for cmd in bash node npm npx python3 ffmpeg ffprobe curl; do
  command -v "$cmd" >/dev/null || { echo "Missing required command: $cmd"; exit 1; }
done
node -e 'if (+process.versions.node.split(".")[0] < 20) process.exit(1)' || { echo "Node.js 20+ required"; exit 1; }
python3 -c 'import sys; assert sys.version_info >= (3,9)' || { echo "Python 3.9+ required"; exit 1; }
mkdir -p "$DIR"/{engine,tools,reel/assets,reel/out}
DIR="$(cd "$DIR" && pwd)"
cp -R "$SKILL/engine/." "$DIR/engine/"
cp "$SKILL"/scripts/{render.mjs,placeholder_words.py,tighten_soft.py,voice.sh,finish.sh,podcast_mix.py,av_lag.py,preflight.py,estimate_length.py,subtitles.py} "$DIR/tools/"
cp -R "$SKILL/scripts/sound" "$DIR/tools/sound"
if [ "${2:-}" = "--example" ]; then cp -R "$SKILL/examples/${3:?example name}/." "$DIR/reel/"; else cp -R "$SKILL/template/." "$DIR/reel/"; fi
printf 'ELEVENLABS_API_KEY=\n' > "$DIR/.env"; chmod 600 "$DIR/.env"; printf '.env\nnode_modules/\nreel/out/\n' > "$DIR/.gitignore"
cd "$DIR"
printf '{"name":"blogbuster-project","private":true,"type":"module"}\n' > package.json
npm install --silent playwright-core@1.64.1 >/dev/null
ls "$HOME/Library/Caches/ms-playwright" 2>/dev/null | grep -q chromium_headless_shell || ls "$HOME/.cache/ms-playwright" 2>/dev/null | grep -q chromium_headless_shell \
  || npx -y playwright@1.64.1 install chromium-headless-shell
python3 -c "import numpy" 2>/dev/null || python3 -m pip install --user --quiet numpy
python3 tools/preflight.py --project "$DIR" --runtime-only
echo "Project ready: $DIR"
echo "Before production, verify full article access and run tools/preflight.py with the configured .env, voice and credit/probe options."
echo "Next: put the article in reel/page.js + images in reel/assets/, write reel/script.txt, then:"
echo "  python3 tools/placeholder_words.py && node tools/render.mjs --qa"
