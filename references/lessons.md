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
- The wordreel synthetic pad (sine chord at 117–466 Hz, ~20 dB under the voice) adds intensity nobody notices while
  the voice plays, but it used to fade only in the last second, so it hummed alone under the ~4 s end card and that
  is what got noticed. `PAD=1` now starts fading 0.8 s before the last word ends, over 1.6 s, so it slips away with the voice
  instead of being left behind. Music now comes only from a real track: `MUSIC=track.mp3` mixes it 12 LU under the voice (the author's
  own mix of this video put the music ~10–12 dB under the narration) and lets it fade out under the end card.
- A mix made outside (e.g. voice + music exported as MP3) arrived 65 ms late — MP3 encoder delay. Measure with
  `tools/av_lag.py` and trim with `-ss` on the audio input before muxing, then re-measure (target 0 ms).
- Render time on an M-series Mac: ~1 s per second of video with 5 workers.
