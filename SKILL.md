---
name: blogbuster
description: BlogBuster (formerly Article Flyover) turns a blog post or Medium article into a vertical (1080x1920) voice-over video where a camera flies over the actual article page, highlights each narrated word as it is spoken, zooms in on key lines, and pops out code-drawn visual explanations and the article's own images. Narration is built from the article's own sentences and voiced with ElevenLabs. Use this whenever the user gives an article/blog/Medium link or text and asks for a short video, reel, short, TikTok, voice-over, "read-along", "fly over the article", "animate my post", or "make a video from my blog", even if they don't name this skill. Not for editing filmed footage, and not for explainer reels that don't show the article itself (use wordreel for those).
---

# BlogBuster

One article in, one finished vertical video out: `reel/out/<slug>.mp4` (H.264 + AAC, 30 fps), `cover.jpg`,
`contact_sheet.jpg`, a per-sentence QA sheet, and an editable scene.

The idea: the article page is the set. A virtual camera (position + zoom, spring-smoothed, precomputed so every
frame is a pure function of time) follows the word being narrated. Spoken words get a marker sweep on the page,
so the page itself is the caption. Ideas the page can't show rise as pop-out cards below the reading line.
At the end the camera pulls out to the whole article with every narrated line lit.

Everything renders locally: headless Chromium screenshots each frame, ffmpeg encodes. No AI video, no stock.

## Initialization — mandatory gate before production

Do this at the start of **every** new video. Do not write the narration, build custom scenes, download all assets, or start a render while any required gate is unresolved. A lightweight scaffold or access probe is fine. Report one compact checklist (PASS / BLOCKED / user input needed), including exact remediation, and resolve all blockers before continuing. Do not discover missing credentials only after building the scene.

1. **Article access:** find an available authorized browser (built-in, browser MCP, Chrome control, etc.) and open the actual URL. Verify full body, ending, and figures, not just a preview. If inaccessible, ask the user to connect/open a browser with access, sign in, share an author-provided friend link, or supply complete article and assets. See `references/article-extraction.md`.
2. **Voice access and credits:** ask for a chosen voice (default Adam) and a private ElevenLabs key in a project `.env` or environment variable. If needed, create only the empty private file first and open it for the user; never ask them to paste the key into chat. With explicit permission, reuse an existing credential file without printing it. Run the preflight helper below; verify sufficient credits for at least one take (default estimate 1,800). A key may be restricted to TTS, so missing permissions on read-only endpoints are not proof of an invalid key. Ask the user to confirm the credit balance if it cannot be read. Verify the actual selected voice/model with a short **user-approved** billable probe, or document recent successful synthesis using the same key, voice and model. Never spend credits on repeated tests without approval.
3. **Runtime:** check Node.js 20+, npm/npx, Python 3.9+, NumPy, Bash, curl, FFmpeg and ffprobe, required encoders/filters, font and working disk. Install Playwright and its headless Chromium and smoke-test a 1080x1920 screenshot. Check all missing dependencies before custom production; see `references/prerequisites.md`.
4. **Ending style:** for article trailers intended for social publishing, default to the spoken closing line "Check out the full article. The link is in the comment." and visible CTA "Read the full article — link in the comment". Include this default in every proposed narration draft; do not make the user choose the default again if already agreed. Confirm the destination and original article title/URL at initialization alongside the voice choice. A personal sign-off can precede the CTA if requested; never invent identity or credentials. Respect an explicit alternate CTA or no-CTA choice. If the intended destination cannot support a reader-accessible comment link, agree on a truthful alternate CTA before synthesis. A comment CTA is a commitment to prepare and, when authorized, post the article-link comment; do not claim it is already posted.
5. **Narration review mode:** ask alongside the voice and ending preferences ("make your own take" or "do it yourself" is not an explicit Automatic choice; still ask): "Would you like to choose from three narration drafts before I generate the voice, or should I choose the strongest script and produce the video directly?" Offer **Review (recommended)** and **Automatic**. Reuse an explicit choice already made for this video. If unspecified, use Review; a generic "go" is not a request to skip script review.
6. **Confirm** the readiness checklist, agreed closing line and narration mode. Only proceed when browser/source, runtime, voice access/allowance, ending and review mode are resolved. Record the access method, checks, closing choice and mode in README, never credentials.

Run `python3 <skill>/scripts/preflight.py --env-file /path/to/.env [--voice-id ID]` for early checks, then `python3 tools/preflight.py --project <project> [--voice-id ID]` after lightweight setup. For restricted keys add `--confirmed-credits N` based on the user's stated allowance; add `--probe-tts` only with approval or `--confirmed-tts` for documented recent successful synthesis. The helper does not test the actual article browser or collect ending preferences; these remain mandatory manual gates. See the prerequisites reference for details.

## Workflow

Work on the user's machine (Desktop Commander shell); the sandbox usually has no network or ElevenLabs key.

1. **Scaffold a new project folder** (never overwrite an existing version):
   `bash <skill>/scripts/new_project.sh <experiments>/<slug>/flyover`
   This copies the engine, tools and template, installs playwright-core, creates `.env` + `.gitignore`, and runs runtime smoke checks. Complete the initialization gate before complex work.
   To study a finished scene: `--example demo`.
2. **Get the article** into `reel/page.js` (verbatim, one entry per block) and its images into `reel/assets/`.
   **Require access to the complete article before proceeding.** Use any available, authorized browser that can read it: built-in browser, browser MCP/connector, Claude in Chrome, local Chrome control (e.g. `chrome-control` / `chrome-cli-2`), or another browser the user can connect. Prefer a browser with an existing authorized session if the public view is incomplete. If none can access the full article, ask the user to connect/open an appropriate browser, sign in themselves, provide a friend link, or supply the complete article and images. Never treat a paywall preview as the full article. Exact steps: `references/article-extraction.md`.
3. **Write `reel/script.txt`** — 60–90 s, mostly the article's own sentences in page order (so they light up),
   shaped as hook → reward beats. For a trailer, 30–60 s is also a valid target if it gives a satisfying taste without giving away the article. Rules and why: `references/article-extraction.md` → "Writing script.txt".
   Append the agreed spoken sign-off and article-link CTA as the final paragraph (unless the user opted out). For social trailers, use the comment CTA from initialization by default. Put the exact final paragraph in `window.META.outro` and the short visible CTA in `META.cta`; never insert the sign-off into the verbatim article. Budget its duration inside the target length, including shorter trailers.
   - **Review mode:** propose three complete, genuinely different narration drafts, each with a short explanation of its angle, estimated speaking time and estimated voice cost. Always include **A — Article trailer**: give a concrete, valuable taste of the article while deliberately leaving a central question, explanation or payoff for the reader to discover in the full piece. B can be a self-contained explainer; C can emphasize personal insight or implications. Adapt B and C to the article. The trailer is not a condensed summary or misleading clickbait. Recommend A when the goal is to drive readers to the article. Recommend one, but let the user choose A/B/C, edit any draft or mix passages from different versions. Present all words that will actually be spoken, including the sign-off, not just outlines. Stop at this checkpoint; do not generate narration or build a custom scene before the final script is agreed. An unambiguous selection of an unchanged draft is approval. For a mix or substantive edit, show the exact merged script and obtain approval before synthesis; the user may explicitly approve an exact edit without another round.
   - **Automatic mode:** when explicitly selected, choose the strongest draft yourself, save the complete script, and continue without an additional review turn. If the goal is promotion or article discovery, favor the trailer; if the user requests a self-contained explanation, favor an explainer. Report the chosen angle and script in the deliverables.
   - Keep all variants faithful to the source and compatible with the page aligner. The body must follow article order; only the separate outro may be newly written. Recheck duration, source alignment and credits after edits. Save only the final agreed narration as `reel/script.txt`, and record the selected variant/mode in README. See `references/article-extraction.md` → "Optional narration review".
4. **Placeholder timings** so you can build without the voice: `python3 tools/placeholder_words.py`, then
   `node tools/render.mjs --align` (lists narrated words that are not on the page — e.g. Medium's non-breaking spaces; fix before voicing).
5. **Scene**: edit `reel/scene.js` (template has the four sections). Write the beat sheet as a comment first:
   narrated sentence → camera shot → pop-out. Then:
   - `B`: beats by phrase, `P('phrase', n)` (n = which occurrence; repeated phrases are the classic bug).
   - `SH`: shots `[from, zoom, readingLineY]`, plus `{img}` to frame a page image and `'map'` at the end. The engine
     caps zoom so the block being read always fits on screen; zoom ≥ 1.2 also dims the rest of the page (punchlines).
   If an outro is configured, the engine automatically pulls out at `FLY.OUTRO_START`, reveals the end card during the spoken CTA and excludes the CTA from page alignment. End other pop-outs before that beat. `FLY.ARTICLE_END` is the end of article narration; `FLY.END` is the end of all speech.
   - `TR`: one track per pop-out element (`pop(in, out)` = rise below the line, fade + blur out), `endCard`.
   - `frame(t)`: draw pop-out contents (SVG strings, counters, ticks). Pure function of t, no state.
   - `window.__sfx` (template section 5): times of on-screen events (card in, fills, nodes, steps, counters, checkmarks, question, emotional beats). Fill it even for the calm mix: `punch` drives the music dip before emotional lines.
   The engine dims and blurs the page below the reading band whenever a `.pop` is visible (`#dim`); set `window.__dimByScene = true` to control it yourself.
   Pop-out DOM goes in `reel/index.html`, its styles in `reel/scene.css`. Study `examples/demo/scene.js` for a simple pop-out pattern; extend it with bars, image regions or diagrams. Draw explanations in code; only real images from the article. For a trailer, ensure the diagrams, highlighted passages and final overview do not accidentally reveal the withheld payoff; visual intrigue should support, not replace, the genuine value delivered in the narration.
6. **QA, then fix**: `node tools/render.mjs --qa` → `reel/qa_sheet.jpg` (one still per sentence, 0.4 s in) and
   `--stills 12.5,40` for specific moments. Check: the highlighted words are the narrated ones (console warns
   about unaligned sentences / missing words), the reading line is not cropped, pop-outs don't cover the line,
   images are framed, nothing stays after its beat. Check the spoken sign-off begins on the end-card transition, has no false page highlights, is readable, and the final link CTA is visible. `references/lessons.md` lists the failure modes already seen.
7. **Voice**: use the already verified key and chosen voice from initialization. In Review mode confirm the exact current script is approved; in Automatic mode confirm that skipping review was explicitly selected. Recheck the script's actual length against available credits. Generate only the chosen script, never all three variants; do not regenerate after a substantive change without renewed approval in Review mode. Never print the key.
   `bash tools/voice.sh [voice_id]` → `reel/voice.wav` + real `reel/words.js`. ~1,500 characters per 90 s take.
   **Delivery (avoid monotone):** the default model is Eleven v4 (`TTS_MODEL`; `eleven_multilingual_v2` still works,
   tags are then stripped). v4 billed 1 credit per character in testing, tags included. The script may carry inline delivery
   tags before a line — `[excited] And my jaw dropped.`, `[curious]`, `[thoughtful]`, `[warmly]`; ellipses add a beat,
   CAPITALS add emphasis. Tags are removed from the word timings, so alignment is unaffected (older models get them
   stripped before synthesis). Use few tags (emotional beats, the hook, the question), matched to the voice's
   character. Propose them with the narration drafts (the author preferred the tagged take in an A/B test: emotional
   lines lifted ~50 Hz instead of sinking, pitch range 15.5 vs 12.8 semitones). Check credits before the take: ElevenLabs
   refuses a request larger than the remaining quota (HTTP 401 quota_exceeded). `TTS_SPEED` defaults to 1.0 (read-along); `TTS_STABILITY` lower = more expressive.
   tighten_soft.py: sentence breath 0.32 s, paragraph 0.5 s, LEAD 0.6 s, TAIL 1.6 s; `SKIP_WORDS=N` drops a title
   read aloud so the video opens on the tension. Re-run step 6 on the real timings.
8. **Render and finish**: `node tools/render.mjs --workers 5` then `bash tools/finish.sh [coverSecond]`.
   Two audio mixes (rules, numbers, arsenal: `references/sound-design.md`):
   - **Calm (default):** voice + story pad, no effects. Add `BED_DIPS=<first word of each emotional beat>` to dip the music before it.
   - **Micro-effects (opt-in):** `node tools/render.mjs --events && python3 tools/sound/design.py`, then
     `SFX=reel/out/audio/sfx.wav SFX_DB=-2 bash tools/finish.sh`. Quiet sounds tied only to on-screen events, every render
     varied, no impacts/risers/booms. Map extra cue types to sounds in `reel/palette.json`; audition the arsenal with
     `python3 tools/sound/audition.py`. When unsure, render both and let the user compare.
   finish.sh runs `tools/podcast_mix.py`: a processed voice (EQ, de-esser, compression, small room) over a quiet
   pad that follows the script's paragraphs (minor setup → darker problem → suspense → brighter turn → resolves on
   the sign-off), ~19 dB under the voice, fading out with the last word; mastered to −14 LUFS. Options: `BED=none`
   (voice only), `MUSIC=/path/track.mp3` (a track the user owns or licenses instead of the pad), `BED_DB=`, `TURN=<paragraph>`
   (where the story turns, default ~2/3 in), `AUDIO=plain` (unprocessed voice). Keep the audio calm and
   ADHD-friendly: no impacts, booms, risers or riser-drop hooks, no sudden silences or lyrics; every change is
   slow; effects only in the opt-in micro-effects mix. If the user supplies a finished mix instead, check its sync with `python3 tools/av_lag.py <mix> reel/voice.wav`
   (MP3 adds ~40–70 ms) and trim that.
9. **Verify before claiming done**: read the ffprobe output (1080x1920, 30/1, yuv420p, AAC 48 kHz, duration =
   last word + ~1.6 s), open `contact_sheet.jpg` and a few full-size decoded frames, and run
   `python3 tools/sound/qa.py reel/out/<slug>.mp4 [--sfx reel/out/audio/sfx.wav]` — loudness, start (no dip, no entry
   from silence), voice attack, tail, clicks vs the raw take, joins, pacing, music pumping/level, and for effects:
   level per role, masking of word attacks, repetition, density, phone translation. Fix every FAIL; explain WARNs.
10. **Deliver**: the mp4 path, what the video does in a few lines, and the remaining weak spots. Write a short
    README in the project with the commands to re-render after editing the script. For a comment-based CTA, also write `reel/out/article-comment.txt` containing `Full article: <exact original title>` followed by the full reader-facing article URL on its own line. Verify the destination; use a friend/share link only if the author explicitly approves it for public sharing. Include the comment file in the deliverables even if no publishing tool is available.
11. **Optional publishing handoff**: ask whether the user wants to publish or only receive the video and prepared comment. If publishing is requested, discover an existing authorized browser or publishing integration; do not require a new browser session, service or extension. Confirm the platforms, account, final captions, audio/media rights, disclosures and audience before public submission. After each confirmed publication, verify the post link and saved caption, then post the article-title-and-URL comment exactly once and pin it where the platform supports pinning. Reopen or independently inspect the post and comment to verify persistence; report missing URL, unconfirmed edits, platform review holds and unavailable pin controls separately. Never silently duplicate posts or comments. If automation is unavailable, provide the same prepared text and manual steps. Use the bundled standalone [Cross Post Video skill](cross-post-video/SKILL.md) for all platform-specific preparation, approval, browser/API/manual routing, submission tracking and comment/pin verification. Read its SKILL.md and only the needed platform references. Pass the rendered MP4, approved narration, original article title/URL, cover and article-comment.txt; create crosspost.json in the video project (not in the skill). Use the persistent publishing checklist and next-action nudge at every milestone and on resume; a submitted video alone is not a finished publishing job. Do not require a separate installation or account. All five browser publishing routes (Instagram, TikTok, YouTube, X and LinkedIn) have been live-tested; platform-specific limitations are documented. Treat a missing delivery capability as a manual handoff, not a rendering blocker.

## Files
- `engine/flyover.js` — page typesetting, narration↔page alignment, camera, highlights, `FLY.run()`. Read it if
  you need to change behaviour shared by every video (e.g. highlight colour, spring stiffness).
- `engine/flyover.css` — page typography (Charter/Georgia body, system sans-serif headings) and pop-out card look.
- `engine/runtime.js`, `kit.js`, `base.css` — the wordreel runtime (tracks, enter/exit, selection boxes).
- `engine/tts.py` — ElevenLabs with character timestamps (reads `<project>/.env`).
- `scripts/sound/` — `synth.py` (the synthesized arsenal), `design.py` (scene events → varied, role-levelled effects
  stem), `palette.json` (cue type → sound), `qa.py` (algorithmic sound QA), `audition.py` (listen to every sound).
- `references/sound-design.md` — philosophy, start rules, numbers, arsenal; `references/lessons.md` — failures seen.
- `scripts/` — `new_project.sh`, `render.mjs` (parallel, `--qa`, `--stills`, `--align`, `--events`), `placeholder_words.py`,
  `tighten_soft.py` (read-along pacing), `voice.sh`, `finish.sh`, `podcast_mix.py` (voice processing, story pad,
  mastering), `av_lag.py` (sync check), `preflight.py` (runtime and ElevenLabs readiness).
- `template/` — starting `index.html`, `page.js`, `script.txt`, `scene.js`, `scene.css`.
- `examples/demo/` — a self-contained synthetic example (no external article needed).
