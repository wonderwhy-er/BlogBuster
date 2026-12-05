#!/bin/bash
# Voice-over: ElevenLabs text-to-speech with character timestamps (engine/tts.py; key in <project>/.env, which the
# user fills in themselves — never ask for the key in chat), then a gentle tighten for read-along pacing.
# usage (from the project folder): bash tools/voice.sh [voice_id]     default voice: Adam (pNInz6obpgDQGcFmaJgB)
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -z "${ELEVENLABS_API_KEY:-}" ]; then
  grep -q '^ELEVENLABS_API_KEY=.\+' .env 2>/dev/null || { echo "ELEVENLABS_API_KEY missing — configure the private .env or environment variable"; exit 1; }
fi
python3 engine/tts.py reel ${1:-}
python3 tools/tighten_soft.py
