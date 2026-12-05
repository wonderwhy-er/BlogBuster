# Getting the article text and images

WebFetch on Medium usually returns only the pre-paywall preview (and some sites refuse it). The requirement is access to the **complete article in an authorized browser**, not a particular browser product or tool.

## Browser access (all article sites)
1. Discover the browser capabilities available in the current environment: built-in browser, browser MCP or connector, Claude in Chrome, local browser automation (e.g. `chrome-control` / `chrome-cli-2` via Desktop Commander), or another browser the user has connected. Read the relevant browser skill if present. Select a browser that can actually read the article, preferably an existing authorized user session when necessary.
2. Open the article and use the browser's available page-text or DOM extraction method (`get_page_text`, JavaScript evaluation, or equivalent). Confirm the full article body, ending, and figures are accessible, not just a preview, sign-in screen, or paywall. Wait for lazy-loaded content as needed.
3. If access is missing, try another available authorized browser or an author-provided friend link. If none works, ask the user to connect or open a browser that has access, sign in themselves, provide a friend link, or provide the complete article and original images. Never ask for passwords, session cookies, or tokens; never bypass access controls. Stop article-dependent work until complete source material is available.
4. Record the source URL, access method, and whether the full article was verified in the project README. If reusing an existing extraction, check its provenance and completeness; do not claim a fresh extraction unless one was performed.

## Medium (member-only stories)
1. Open the public URL using any authorized browser as above. If the full story is already accessible, extract it directly.
2. Some authors put a friend link in the post ("Not a Medium member? Read the full article here"). If needed, find it using the browser's DOM evaluation capability:
   ```js
   [...document.querySelectorAll('article a')].filter(a => /sk=/.test(a.href)).map(a => a.href)
   ```
   Open it, allow the full text to load, then extract the article using the selected browser's available tools. Verify completeness again. Use author-provided friend links only for the user's own articles or articles they asked for. If access remains unavailable, follow the user-assistance step above.
3. Image URLs and captions:
   ```js
   [...document.querySelectorAll('article figure')].map(f => ({cap: (f.querySelector('figcaption')||{}).textContent,
     src: f.querySelector('img') && f.querySelector('img').src}))
   ```
   Download the original PNGs on the user's machine (the sandbox shell usually has no network):
   `curl -sfL -o reel/assets/<name>.png "https://miro.medium.com/v2/resize:fit:1400/1*<id>.png"`
   (in zsh, quote URLs that contain `*`). Check sizes with `sips -g pixelWidth -g pixelHeight`.

## Turning it into page.js
- Keep the text verbatim (typos included). Leave out only platform chrome: "Press enter or click to view image",
  paywall link lines, clap counts, responses.
- One entry per block: `['p', text]`, `['h', text]`, `['li', text]` per bullet, `['quote', text]`,
  `['img', name, caption, height/width]`, plus `title`, `sub`, `byline` at the top.
- Avatar: `reel/assets/avatar.jpg` (a real photo of the author is fine; ask if none is at hand).

## Writing script.txt (the narration)
- 60–90 s ≈ 170–250 words at 170 wpm. Build it from the article's own sentences, in page order, so each one
  lights up. You may drop sentences and drop words *inside* a sentence (the aligner skips up to 11 page words
  between two spoken words), but do not reorder, paraphrase or add bridge phrases — words that are not on the
  page simply do not light up, and a sentence that is mostly new text is not aligned at all.
- Follow the author's hook → reward rhythm:
  title as hook, the surprising fact, the mechanism, the human moment (a quote), the closing line.
- ElevenLabs reads punctuation: keep "?" on questions, quotes on quoted speech.

### Ending style — agreed at initialization
- Include the user's preferred sign-off and spoken CTA as a final standalone paragraph in `script.txt` (unless explicitly opted out). This is the one intentional exception to the article-only narration rule.
- Default for article trailers intended for social publishing: "Check out the full article. The link is in the comment." Include it in every narration option and use the matching on-screen CTA "Read the full article — link in the comment". A requested personal introduction can precede it. Respect explicit opt-outs or different destinations; do not invent credentials or promise a comment link that cannot be provided.
- Carry the verified source title and reader-facing URL through production. Deliver `reel/out/article-comment.txt` with `Full article: <exact original title>` and the full URL on its own line. If publishing is authorized, post this comment on each relevant video, pin where supported, and verify the actual saved comment and pin state. Also include the URL in the caption where useful; a composer read-back alone is not proof of persistence. A raw URL may not be clickable. For a destination that cannot deliver the promised reader path, agree on an alternate CTA before rendering.
- Keep the article page verbatim. Set `window.META.outro` to the exact final paragraph and `META.cta` to a short on-screen CTA; `META.outro` must match the end of the spoken script. The engine excludes that text from article alignment, transitions to the end card during the sign-off, and keeps the five-second tail. Make sure other pop-outs exit before `FLY.OUTRO_START`. For no sign-off, omit `outro` or use an empty string.

### Optional narration review (recommended)

At initialization, offer Review or Automatic mode. Review is the default when no explicit preference was given. In Review mode, after verifying the full article and before custom scene work or production TTS, present three complete narration options:
- A — **Article trailer (required option):** a compelling preview that makes people want to read the full article. Reveal one valuable insight, but withhold a meaningful explanation, example, implication or conclusion.
- B — Explainer: clearer, more self-contained explanation of the central mechanism and evidence.
- C — Personal perspective: implications, an author observation or a thought-provoking conclusion.

A is always a trailer; adapt B and C to the article and the user’s goal. All three should be usable scripts, substantially different in selected passages and emphasis, with the agreed sign-off included. Preserve source wording and article order so the flyover can highlight the narration. Do not invent claims or rearrange excerpts into misleading sequences. Each option should state its angle, estimated duration (words / 170 × 60 seconds, approximate) and character count as an approximate voice-credit estimate; recommend the best fit.

Invite the user to select A/B/C, request changes, or mix specific passages (e.g. A's opening, B's explanation and C's closing). If mixing or editing, reconstruct a source-aligned final draft, show its exact spoken text and revised duration/cost, then obtain approval unless the user already explicitly approved the exact final edit. Do not call ElevenLabs for candidate scripts. Do not start a bespoke animation scene until the script is agreed. Once approved, save the final text to script.txt, synchronize META.outro, and continue the normal production workflow without asking for approval again unless the spoken text changes.

Automatic mode is explicitly opt-in: select the strongest article-aligned script, save it and proceed directly with the agreed voice and ending. Document the choice. Never interpret silence as approval to synthesize or a generic task request as opting out of review.

### Article trailer — create curiosity, not a substitute for reading

Treat this variant as a movie trailer for an article: the audience should understand why the piece matters, get a real reward for watching, and still have a compelling reason to open the article. A trailer can be 30–60 seconds (roughly 85–170 words at 170 wpm) or longer when needed; include the spoken CTA in the duration.

Before selecting excerpts, identify the article's core promise, one concrete insight worth sharing now, and the most interesting payoff(s) to reserve for the reader. Choose passages in their original order, preserving context and qualifications.

Structure:
1. Hook: open with a real tension, surprising fact or question from the article.
2. Setup: establish enough context for the viewer to understand the stakes.
3. Taste: deliver one substantial insight, example or partial explanation. Do not merely promise value.
4. Escalate: expose a deeper question or consequence that the full article actually resolves. Withhold the specific answer or strongest supporting example, not essential context needed to make earlier claims accurate.
5. Exit: land on an existing article line that leaves curiosity, then the agreed spoken sign-off and link CTA.

Do not falsely imply that an unresolved issue is answered in the article. Do not exaggerate, strip caveats or manufacture suspense. If withholding an answer would mislead, choose a different payoff. Do not introduce invented bridge narration into the article-aligned body; select source passages or use the explicitly agreed separate outro. When proposing A, explain briefly what is revealed and what is reserved, outside the spoken text. Show all the exact words to be narrated.

Carry the same reveal boundary into the visual beat sheet: no pop-out diagram that spoils the answer, no extra highlighted text that reveals it, and no camera shot that dwells on the withheld section. Use a final end-card/overview that does not make the reserved passage readable. Judge the trailer by whether viewers get something worthwhile AND have a specific reason to read the article, rather than by how comprehensively it summarizes the source.
