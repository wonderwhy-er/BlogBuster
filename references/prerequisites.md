# Initialization and prerequisites

The article browser and the rendering browser are separate requirements. A working Chromium renderer does **not** establish that the agent can read the user's article. Check both, plus ElevenLabs, before custom scene work.

## Requirements

| Requirement | Why / verification |
| --- | --- |
| Authorized browser with access to the actual article | Browser MCP, built-in browser, local Chrome control or equivalent. Confirm full body, final paragraph, figures and image access; user-provided full text/assets is an alternative. |
| ElevenLabs API key and network | Private .env or environment variable, HTTPS access to api.elevenlabs.io, usable TTS permission for selected voice and eleven_multilingual_v2 with timestamps. Verify balance for script length and any approved probe. |
| Bash, curl | Scaffold, voice and finish scripts; image download. |
| Node.js >=20 and npm/npx | Playwright 1.64.1 requires Node 20+. |
| Python >=3.9 and NumPy | TTS, timings, audio processing and preflight. Use a virtual environment if package installation is restricted. No ElevenLabs Python SDK is required. |
| Playwright-core 1.64.1 and Chromium headless shell | npm install playwright-core@1.64.1; npx -y playwright@1.64.1 install chromium-headless-shell; Linux may need Playwright system libraries. Launch and capture a test screenshot. |
| FFmpeg and ffprobe | libx264 and AAC encoders; drawtext, loudnorm, ebur128, acompressor, tile, scale, apad, amix, deesser, equalizer, bass, treble, highpass, alimiter, aresample filters. Smoke encode and inspect output. |
| Fonts | System fonts (Arial/sans-serif, Courier New/monospace; body uses Charter, Georgia or serif fallback). Contact sheet uses macOS Arial by default; set FLYOVER_FONT to an existing font path on other systems. |
| Writable project folder and disk | At least 2 GiB free recommended, more for long videos; do not overwrite existing project. Rendering uses multiple Chromium workers; reduce workers on low-memory systems. |
| Network to npm/Playwright distribution and image hosts | Needed for first-time setup/downloads. Already installed dependencies can render offline; voice synthesis still needs ElevenLabs. |

macOS is the tested environment. Example install commands on macOS: brew install node python ffmpeg; python3 -m pip install numpy (prefer a venv if needed). Verify actual tool availability rather than assume Homebrew or install software without user authorization. Linux/Windows may need Bash, platform font paths and browser dependencies; validate their setup before production. Optional music requires a user-owned/licensed local file.

## Run the gates

1. Discover the browser and verify the actual article. Ask for help if unavailable. Confirm the user's ending style, voice choice and narration review mode (three drafts for review by default, or explicit Automatic mode).
2. Run `python3 <skill>/scripts/preflight.py --env-file /path/to/.env` before expensive work. It checks executable paths, versions, NumPy, encoders/filters, a smoke encode, fonts, disk, and ElevenLabs read-only endpoints. If the project does not exist, lightweight scaffold is allowed to create .env and dependencies. Never put credentials in chat.
3. Run `python3 tools/preflight.py --project /path/to/project` after setup to additionally launch Chromium and capture a screenshot.
4. The helper defaults to a 1,800-credit estimate for a single take; use `--estimate N` for a known length and allow for the approved test. Select `--voice-id ID` if not using default Adam.
5. ElevenLabs keys may have only TTS permission. A read-only HTTP 401 with missing_permissions is a warning, not proof the key is invalid. If balance cannot be queried, ask the user for their allowance and use `--confirmed-credits N`. Other authentication/network errors must be resolved. Read-only success does not prove synthesis permission: with user approval, run `--probe-tts` (a short "Hello." synthesis on the selected voice/model using the exact timestamps endpoint; may consume credits). Alternatively, document recent successful synthesis with the same credential, voice and model and use `--confirmed-tts`. Never use the flags to pretend a check passed. A key need not be broadened merely to enable metadata checks.
6. If any gate is missing, report all missing items in one message and stop before article extraction beyond the access probe, custom script/scene, or full production. Record PASS/BLOCKED and the source of credit/voice evidence in README. The helper's exit status only covers automated checks; actual article access, ending preference and narration review mode are always manual gates. `--runtime-only` is for lightweight setup and is not full readiness.

The preflight prints no keys or arbitrary API response bodies. It never uses billable TTS without the explicit --probe-tts option.
