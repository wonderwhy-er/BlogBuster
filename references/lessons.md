# Lessons from the first fly-over (software-compromise, Dec 2026)

Problems seen in QA stills and what fixed them — check these before rendering.

| Symptom in stills | Cause | Fix now in the engine / rule |
|---|---|---|
| Wrong words highlighted ("to **build** something" instead of "Build for everyone") | greedy word-by-word alignment grabbed the first matching word | sentence alignment scored 10·hits − gaps (complete and contiguous wins) |
| Highlighted sentence half off-screen at zoom 1.45–1.6 | the viewport (1080/zoom page px) is narrower than the 940 px text column | zoom is capped per frame so the whole block being read fits (1080 / (block width + 90)), centred on the block; full-width lines therefore stay ≈1.05×, short headings and one-line paragraphs can punch in |
| Long headings wrapping off-screen on punch-in shots | fixed zoom ignored the heading's width | same per-block fit; punch shots (zoom ≥ 1.2) dim every other block instead (FOCUS) so emphasis survives |
| Screen-space overlay line crossing body text ("THE CEILING") | a line above the reading line lands on the paragraph's earlier lines | do not draw free lines over the page; put such ideas in a pop-out card |
| Camera arrives after the sentence started, frames blurred at each sentence start | spring lag ~0.5 s | camera targets the word 0.4 s ahead (`lead`), spring ωy = 6 |
| Doubled/ghost text in flights | motion blur too strong | vertical-only SVG blur, capped at 4 px |
| Pop-out overlay drawn under the image instead of over it | SVG inside an image card was in normal flow | absolutely position overlays inside `.pop.img` cards (see example scene.css) |
| Cue/ceiling overlay showing over the wrong thing | screen-space overlay placed before the camera arrived | time screen overlays from the phrase, keep them in the band above/below the reading line |

## Camera grammar that worked
- Reading line at screen y ≈ 700–760 when nothing pops; ≈ 470–520 when a pop-out card sits below (card centre y 1360).
- Zoom 1.0–1.1 for flowing text, 1.25 for a punchline or heading, 0.95–1.0 to show a page image under the line.
- A new shot at each section heading; pop-outs for ideas the page cannot show; page images visited in place when
  they sit right below the narrated line, cloned into a pop-out when they are far from it.
- End on `[END + 0.4, 0, 0, 'map']`: the whole article with every narrated line lit, then the end card.

## Pop-out ideas that fit this format
- A bar or counter that contrasts two quantities (what the computer can do vs. what people use it for).
- The article's own diagram with its parts lit word by word (funnel layers).
- One code-drawn diagram that returns in later sections and changes state (the "who is software built for?" axis:
  ✗ on both ends → the middle crowd → stamps → YOU outside → AI removes the cost wall → the crowd dissolves).
- A quote's speaker photo from the article on the quote's last words.

## Audio
- `tighten_soft.py` keeps short breaths (sentence 0.30 s, comma 0.15 s) and does not speed up: read-along needs
  ~170 wpm, not the 240+ wpm of the wordreel explainer style.
- A bare TTS voice sounds empty: it was recorded in no room. `podcast_mix.py` fixes that with broadcast EQ, a
  de-esser, 3:1 compression and a small-room reverb ~19 dB under the dry voice. The author called the result great.
- Background: the first bed (a static sine chord) was noticed as a hum only once the voice stopped; under the
  words nobody heard it. So every bed fades out from 0.8 s before the last word, and the end card is silent.
  The current pad changes chord with the script's paragraphs (crossfading over 1.4 s) and resolves on the
  sign-off; it sits ~19 dB under the voice and moves at most ~4 dB per 50 ms (slow ducking, no pumping).
- Sound effects were tried and removed: a low impact at 0 s was heard as a distracting "diiishh", plus an impact at
  the story's turn and air whooshes on camera flights. A full drop-out before the turn was a jolt too; it is now a
  gentle 6 dB dip over ~1 s. Rule: the audio must never pull attention from the words (ADHD-friendly).
- A user's own music: `MUSIC=track.mp3` puts it 12 LU under the voice (the author's own mix put music ~10–12 dB
  under the narration), with the same ducking and fade-out.
- A mix made outside (e.g. voice + music exported as MP3) arrived 65 ms late — MP3 encoder delay. Measure with
  `tools/av_lag.py` and trim with `-ss` on the audio input before muxing, then re-measure (target 0 ms).
- Render time on an M-series Mac: ~1 s per second of video with 5 workers.

# Lessons from the second fly-over (BlogBuster article, Dec 6 2026)

| Symptom | Cause | Fix now in the skill |
|---|---|---|
| "With AI", "the article", "have one?" never lit up | Medium uses non-breaking spaces; the page split only on spaces | engine normalises U+00A0; `render.mjs --align` lists unlit words before voicing |
| Pace felt intense (191 wpm) | TTS speed 1.15 + 0.30 s breaths for every boundary | TTS_SPEED 1.0, sentence 0.32 s, paragraph 0.5 s, silence added where the take has too little |
| "A cut, then the voice starts too fast" | the music swelled to a peak on the first word and its 120 ms look-ahead duck dipped it just before; the voice entered from digital zero | music holds before the first word, no duck until the voice is in; -66 dB room tone under the voice; soft first-word entry |
| Clicks | the TTS take's own consonant bursts, made sharper by a treble lift (joins were clean) | de-click, less treble, stronger de-ess; 2 ms fades on every join anyway |
| 4-5 s of dead air at the end | fixed 5 s tail in tighten_soft/placeholder | TAIL 1.6 s, music resolves into the last frame |
| Opening read the title aloud (passive hook) | script started with the title | open on the tension (SKIP_WORDS or script), title stays on screen |
| Every effects version "felt the same, distracting"; same whoosh 7x felt mechanical | too many effects, identical waveforms | calm is default; micro-effects rotate families, vary every render, sit 18-38 dB under the voice |
| Diagram cards fought the article text behind them | page fully visible under cards | engine dims + blurs the page below the reading band while any .pop is visible (#dim) |
| Emotional line read flat ("And my jaw dropped") | one take, one setting | music dip before the line (BED_DIPS); Eleven v4 delivery tags |
| Agent skipped the three-draft review because the user said "make your own take" | read as Automatic mode | "your own take" is not an explicit Automatic choice: ask Review vs Automatic |
| Headline sliced by the top edge for the first seconds | first shot framed the hook line, not the page top | `'top'` shot; `render.mjs --framing` |
| Music dip under a flat "And my jaw dropped" exposed the flat read; hard return felt like a glitch | dip ignored the delivery; -10 dB with a 0.7 s return | dip only if the line lifts >= +1 st (qa `emotional beats`); -6 dB, 1.4 s return |
| "Same whoosh 7 times" although every render differed | timbre, not waveform, decides perceived sameness | transition budget (>= 6 s apart, <= 4/min), rotating families, +-2.5 st |
| Counter ticks and the ? reveal too quiet | all micro-sounds at background level | importance decides level: punchline sounds at support/accent; qa `key moments` |

## Dec 7 — aspect ratios, length, voice

| Symptom | Cause | Fix |
|---|---|---|
| 16:9 pop-out drawn half off-screen / too low | `.pop` uses CSS `zoom`, which also scales `left`/`top` | `--cx`/`--cy` are divided by the zoom (`FR.cz`) in flyover.js |
| Length estimate ~20 % too long | assumed 165 wpm plus separate pause terms | one effective rate, 180 wpm incl. breaths (Rory v4 take: 213 words in 73.1 s); estimate 1,255 vs 1,233 characters billed |
| One TTS request can't hold a 10–60 min script | per-request character limit | tts.py chunks whole paragraphs (TTS_CHUNK 2500) and offsets word times by each chunk's decoded length; spend guard over 5,000 characters |
| "And my jaw dropped" sank in pitch with Adam even with [excited] | voice character | Rory (xYo5z1CSHgIA8XSPGcsR) lifted 3 of 4 emotional beats with the same tags; check `qa.py` emotional beats before adding music dips |
| Clipped, swallowed syllables all through the take ("c-puter", "the a-cle", "on You-"), stutter-like sentence starts, a "heh" before the first word | tighten_soft cut at TTS word timestamps with a 20 ms margin; eleven_v4 timestamps ran ~140-170 ms late, so 100 of 184 cuts removed speech; the take opened with an in-breath | tighten_soft now cuts only inside measured silence (≥ 90 ms, 28 dB under speech), keeps 35 ms pause edges, measures and applies the timestamp offset to the highlights, starts at the first loud onset; qa.py `cut content` FAILs any cut that removed speech-level audio |
| 16:9 right half empty between cards | cards only cover the panel briefly | engine-built outline panel (sections, current lit, progress, "in the article" for skipped ones) |
| Music read as somber, droning and muddy under a tech demo; pauses felt long | beatless pad with held chords in the voice's low-mid range | default bed is now `pulse` (pluck arpeggio, shaker, light kick, HPF 160 Hz, low-mid dip, 4 dB ducking); qa judges a rhythmic bed per beat, not per 50 ms |
| Outline panel squeezed into a corner | CSS `zoom` scales `left`/`top` too (same trap as the 16:9 cards) | never `zoom` an absolutely positioned panel; show a window of sections that fits |
| "Piano too loud, mood feels wrong" (pulse v1) | the pluck had piano-like harmonics at full level; it used the story pad's minor chords | major loop I–vi–IV–V, near-sine muted pluck 8 dB under the rhythm, whole bed 21 LU under |
| QA music numbers identical across style tests | qa read stems from reel/out/audio, but podcast_mix writes them next to --out | qa reads the stems beside the mix it checks |
| 11 dB "bed movement" on a steady groove | beat-long windows alternately caught and missed a kick that falls every 2 beats | rhythmic beds are judged over a bar (the repeating pattern) |
| 16:9 with an outline side panel felt worse; empty right half before that | a half-width page leaves dead space; a busy panel competes with the text | the page fills the width (laid out 1600 px); a card makes the camera zoom out and slide the page left; the outline is opt-in |
| Music still "a bit distracting" at 21 LU under | any melodic bed competes with narration at that level | pulse default 25 LU under the voice (qa range 14-30) |
| "And my jaw dropped" too much (Rory, [excited]) | the tag made the line 7 dB louder and ~6 st higher than the narration before it | regenerated only that sentence (3 readings, 86 credits), picked the untagged one (level and breathiness match, small lift), spliced inside silence; qa `emotional beats` now flags > +4 dB / > +6 st vs the line before, and skips octave errors |
| 16:9 side-by-side (page left, card right) still felt small and split | the eye jumps sideways; both halves get half the frame | caption mode: the read line goes to the top like a caption, the card fills the frame below it at maximum scale, the page under it dims |
| Caption mode hid the line being read during the opening | the caption used the shot's reading line, which a 'top' shot pins to the frame centre | the caption follows the actual word being read |
| The 16:9 dim had no effect in one project | that project's index.html carried old inline #dim styles | keep #dim unstyled in index.html; the engine CSS owns it |
| 16:9 card still "huge", grey block under it read as a huge shadow | 82 % scale; the dark dim layer over the lower page | card at 74 % of what fits; paper-coloured veil (rgba(255,253,248,.82) + 4 px blur) instead of a dark dim; the caption zooms to its paragraph's width (≤ 1.15x) |
| 16:9 white veil made it "not look like the article" | any overlay on the page breaks the read-along-the-article look that 9:16 has | no veil or dim in 16:9; the card is an inset at the bottom right (up to 860 px wide); the line being read moves up so the inset never covers it |
| Framing check flagged caption-mode frames | it tested the whole paragraph block; caption mode scrolls a paragraph's earlier lines away on purpose | the check tests the word being read (its line) |
| The ending map of a long article was a thin sliver | the whole page scaled into the frame height | if the page would be narrower than 30 % of the frame, the outro pulls out to a readable overview of the closing section instead |
| Long cut (6.5 min) made in one pass | — | 1,117 words, 3 chunked TTS requests (seamless joins: < 1 dB, natural pitch), 13 cards + 4 article images ≈ one visual per 25 s, never two at once, image shots never overlap a card |
