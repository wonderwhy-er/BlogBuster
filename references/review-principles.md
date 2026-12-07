# Review principles (reverse-engineered from viewer feedback)

Each principle came from a real reaction to a BlogBuster video (Dec 2026). Every one has a measurable rule and an
automatic check, so the next video is fixed before anyone has to say it again. Run all checks before delivering:
`node tools/render.mjs --align --framing` (picture) and `python3 tools/sound/qa.py <mp4> [--sfx ...]` (sound).

## 1. The first seconds are the thumbnail
Reaction: "the top half of the headline is sliced off for the first 4 seconds — looks accidental"; "reading the title
aloud is a passive hook".
- Open on the page's top edge (`[0, 1.0, 0, 'top']` shot) so the headline is whole; stay there through the hook line.
- Speak the tension, not the title; the title is on screen anyway (SKIP_WORDS or script).
- Check: `render.mjs --framing` — no top-four block sliced by the top edge in the opening; every narrated line fully on screen.

## 2. Sound must agree with the voice, or stay out of its way
Reaction: "the music cut under 'And my jaw dropped' draws attention to how unimpressed the voice sounds; the hard cut
back in is jarring".
- Fix the performance first: delivery tag (`[excited]`), an ellipsis beat ("And my jaw... dropped."), Eleven v4.
- Only dip the music if the line actually lifts (median pitch >= +1 semitone over the voice); otherwise no dip.
- A dip is never a mute: at most -6 dB, eased in over ~0.5 s, back over >= 1.4 s. No hard returns.
- Check: qa.py `emotional beats` (pitch lift per `__sfx.punch` line) and `bed movement` (no 50 ms jump > 3 dB).

## 3. Variety is perceptual, not technical
Reaction: "the exact same airy whoosh 7 times" — even though every render was technically different (correlation < 0.9).
Listeners group sounds by timbre, so seven airy whooshes are "the same whoosh".
- Budget transitions: only real section flights, biggest first, >= 6 s apart, <= 4 per minute.
- Consecutive transitions come from clearly different families (air -> paper -> swipe -> breath), each pitched +-2.5 st.
- Tighter pacing makes repetition more noticeable: re-check the budget whenever the duration shrinks.
- Check: qa.py `transitions` (count/min, closest gap, back-to-back same family) and `repetition`.

## 4. Importance decides loudness
Reaction: "the counter ticks and the big ? reveal sit too quiet under the narration".
- Punchline visuals (numbers rolling up, the open question, cards with the key insight) get support/accent level;
  decoration stays background. Fewer, clearer ticks beat many faint ones (8 per counter).
- Check: qa.py `key moments` — the strongest cue of each punchline sound must be >= voice -30 dB; `sfx vs voice`
  keeps everything under its role ceiling.

## 5. Nothing may startle (from the author)
Reaction: "the voice starts hard", "a cut before the voice", "every effects version feels distracting".
- Music fades in and holds before the first word; room tone under the voice; LEAD ~0.6 s; no booms, risers or drops.
- Calm mix is the default; effects only on request, only on on-screen events.
- Check: qa.py `start`, `voice attack`, `tail`, `clicks`.

## 6. Pace for reading, not for racing
Reaction: "kinda intense" at 191 wpm; later "pauses a beat too long" at 0.7 s paragraph gaps.
- 150-185 wpm, sentence breath ~0.32 s, paragraph ~0.5 s, TTS speed 1.0.
- Check: qa.py `pacing`.

## 7. Focus follows the diagram
Reaction: "article text behind the cards competes for attention".
- In vertical and square layouts, the page dims and blurs below the reading band while a card is up. In landscape, keep the article fully visible and put the card in a bottom-right inset with the reading line above it; no veil or dark overlay.
- Check: look at `render.mjs --qa` stills of every card.

## 8. End on a resolve, not on silence
Reaction: "4 s of dead air at the end tanks completion".
- Tail ~1.6 s; the music resolves into the last frame.
- Check: qa.py `tail`.

## How to add the next principle
When feedback arrives: (1) name the reaction in the viewer's words, (2) find the measurable cause (render a still,
measure the audio), (3) write the rule with a number, (4) add the check to `render.mjs` or `qa.py`, (5) confirm the
check fails on the old version and passes on the fixed one, (6) add it here and to `lessons.md`.
