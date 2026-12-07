# Sound design for BlogBuster

The voice is the product. Music and effects exist to make the words easier to follow, never to fill time.
Two mixes ship: **calm** (default: voice + quiet rhythmic pluck bed, no effects) and **micro-effects** (calm + quiet sounds tied
to on-screen events). Both must pass `tools/sound/qa.py`. Choose micro-effects only when the user asks for it or
the video is busy with diagrams; the author found frequent effects distracting and preferred calm or very subtle.

## Philosophy (research, Dec 2026)
- Subtraction first: clean dialogue, steady room tone, music that ducks under speech; effects come last and do
  the least (Descript). "If we break the silence, it must create more meaning than the silence itself."
- Effects are punctuation for the picture, a family of sounds like an app's UI sounds: a pop when an element
  lands, a swish when the camera moves, a tick when a check appears. Not every movement needs one.
- Hierarchy beats volume: minor < useful < major point. Reserve the biggest sound for the central reveal.
- Never sound every cut; vary repeated effects in sample, pitch, timing, pan, length (identical repeats feel
  mechanical; the first test viewer flagged "the same whoosh seven times").
- Retention editing (loud effect on every cut, no pauses) is fading; MrBeast himself added breathers in 2024.
- Five styles were built and compared: documentary/voice-first, UI feedback, scored (effects tuned to the
  music's key), retention + hook (riser-silence-drop, booms), tactile/ASMR (key thocks). The author's verdict:
  all effect-heavy styles felt the same and distracting; calm was good; micro-effects acceptable when subtle.

## What viral editors actually use (Dec 2026 research) and what BlogBuster takes from it
- Most downloaded by creators (Uppbeat, 3M users): whoosh, meme fail alert, cha-ching register, bell ding, bubble pop,
  censor beep, cheering, laptop typing, swoosh, crickets, camera shutter, heartbeat. Editor starter packs: mouse click,
  keyboard typing, camera shutter, clock ticking, success, riser, whoosh. Epidemic's placement guide: riser/boom on the
  hook, whoosh on cuts, clicks/typing for screen actions, boom on title cards.
- Short-form trend sounds (vine boom, "bruh", ringtones) are memes, mostly copyrighted, and off-brand: not in the arsenal.
- Hormozi style is less SFX-heavy than people think: one breakdown describes clean voice, low music, no transition
  effects — the voice and word-by-word captions carry the energy (BlogBuster's highlight is that caption).
- Techniques taken: pre-lap (let a sound start just before the visual), layered transitions (build + whoosh + a small
  landing transient aligned to the visual hit within tens of ms), randomized variation per instance, and "if a sound
  doesn't change what the viewer understands or feels, skip it".
- Added to the arsenal from this: camera.shutter (image/dashboard reveal), mouse.click (UI action), typing.burst
  (prompt typed), cha.ching (quiet, for money/revenue numbers), clock.tick (time, "a whole day"), whoosh.land
  (transition onto a title card). Booms, risers-into-drops and meme sounds stay out by default.

## The first second (viral start vs. no startle)
- Viewers decide in ~1.5-2.5 s; many start muted, so the visual hook (title on screen, highlighted line) must
  work without sound. Sound should match the picture's mood; a loud intro on the first word hides the hook.
- BlogBuster start: music fades in and HOLDS (no duck before the first word), room tone under the voice, soft
  first-word entry, LEAD 0.6 s. Open on the tension, not on the title read aloud (SKIP_WORDS drops it).
- The riser-silence-drop hook exists (riser 0-1 s, gap, hit with the visual hook); it startled the author. Not default.

## Numbers (checked by qa.py)
| What | Target |
|---|---|
| Master | -14 LUFS integrated, true peak <= -1 dBFS, AAC 48 kHz |
| Music under voice | 14-26 dB below; ducks ~6 dB with a slow follower (no 50 ms change > 3 dB) |
| Start | no level change > 1.5 dB in the 300 ms before the first word; voice never from digital silence |
| Voice edit | 2 ms fades on every join; edit adds no clicks beyond the raw take's rate |
| Pace | 150-185 wpm; sentence breath ~0.32 s, paragraph ~0.5 s, nothing > 1 s |
| Ending | ~1.6 s after the last word, music resolves into the last frame, <= 1 s near-silence |
| Effects (opt-in) | roles bg -36 / support -31 / accent -26 dB peak vs a -14 LUFS voice; while talking: bg <= voice-18, support <= -14, accent <= -8 |
| Effects placement | no transient in a word's first 90 ms; <= 5 cues per 2 s; busiest 10 s <= 8; < 10 % energy below 120 Hz |
| Repetition | no two renders of a sound correlate > 0.9 |

## Emotional beats
Only dip the music when the vocal performance supports it (at most 6 dB, with a slow return; `BED_DIPS=<seconds of the line's first word>`). Use delivery tags sparingly with Eleven v4; an untagged read may sound more natural. No booms.

## The arsenal (`scripts/sound/synth.py`, audition with `python3 tools/sound/audition.py`)
Synthesized, no samples or licences; every render varies; all band-limited ~150 Hz-9 kHz for phones.
| Sound | Role | Use for |
|---|---|---|
| whoosh.air / .paper / .breath / .swipe | bg | camera flights, rotated, scaled to the real flight |
| pop.soft, bubble, snap | support | a card arrives / a small element appears / something locks in place |
| click.soft, click.wood, key.thock | bg | checkmarks, counter settle, typing |
| blip (pentatonic, climbing) | support | diagram nodes and steps |
| fill.rise | bg | a bar fills, an arrow draws |
| ticker (built in for counters) | bg | numbers rolling up: ticks follow the easing, then settle |
| marker.swipe, glass.tap, zoom.in / zoom.out | bg | highlighted line, a pin or number lands, punch-in / pull-out |
| page.turn, riser.soft | bg | new section (announced by the narration) |
| shimmer, ding, success | support | a reveal, a message, something works |
| soft.negative | support | a problem or cost (muted falling half step, never a buzzer) |
| thud.muted + chime.question | accent | an open question lands |
| chime.resolve | support | end card |
| camera.shutter | support | an image, screenshot or dashboard is revealed |
| mouse.click, typing.burst | bg | a UI action; a prompt or text being typed |
| cha.ching (quiet) | support | money, revenue, a number that matters |
| clock.tick | bg | time passing, a long wait |
| whoosh.land | bg | transition onto a title card or new section |

Cue types come from `window.__sfx` in scene.js (pops, fills, nodes, steps, counters, ticks, arc, strips,
question, end, punch). Any other key (e.g. `reveal`, `problem`, `section`, `highlight`, `typing`) is mapped to a
sound by `scripts/sound/palette.json`; a project can override it with `reel/palette.json`.

## Real recordings (optional, never shipped)
Generated sounds are the default and always available. Any sound can instead use real recordings the user downloads:
put them in `~/.blogbuster/sfx/<sound-name>/` with `tools/sound/samples.py add ... --source --url --license`, and
`design.py` rotates through them (no file twice in a row, +-0.8 semitone, small level variation) under the same
level and placement rules. Where to download, which licences are OK, and what to search per sound:
`scripts/sound/SOURCES.md` (Sonniss GDC bundle, Kenney CC0, Mixkit, Pixabay, Freesound CC0 only, YouTube Audio
Library; never CC BY-NC, BBC, or meme rips). Recordings stay out of every repo; downloads need the user's go-ahead.

## Commands
```
node tools/render.mjs --events                    # cue sheet from the scene (reel/sfx_events.json)
python3 tools/sound/design.py                     # -> reel/out/audio/sfx.wav + sfx_cues.json
bash tools/finish.sh                              # calm (default)
SFX=reel/out/audio/sfx.wav SFX_DB=-2 bash tools/finish.sh   # micro-effects
python3 tools/sound/qa.py reel/out/<slug>.mp4 [--sfx reel/out/audio/sfx.wav]
```
Render both mixes when unsure and let the user compare (serve them over a private network page if they are on a phone).

## Sources
Descript (how to sound design a YouTube video; audio levels), OverseerOS (YouTube sound design; music under
voiceover), Motion the Agency (explainer sound design), CapCut (ducking), Creative Bloq / Sonic Minds (silence
principle), Washington Post via Gigazine and Tubefilter (MrBeast slowing down), Uppbeat (sound effects YouTubers
use), Epidemic Sound (YouTube SFX guide), Creator Factory (basic SFX pack), Choppity (Hormozi style breakdown),
Krotos and Pixflow (layering, landing transients), Artlist (pre-lap transitions), Startuprise (three-second audio
problem), Routenote (muted viewing), ElevenLabs docs (audio tags, best practices).
