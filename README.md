# BlogBuster

**Movies have trailers. Why shouldn't blogs?**

Turn a blog post into a cinematic, narrated vertical video that flies over the article itself.

An agent skill for turning an existing article into a 30–60 second article trailer or a 60–90 second read-along explainer. The camera follows the narration, highlights words as they are spoken, and reveals code-drawn diagrams or the article's own illustrations. At the end it pulls back to reveal the whole article and a call to action.

The agent reads the instructions in [SKILL.md](SKILL.md), adapts the script and scene to the article, and runs a local browser-based renderer. No generative video model is required.

## Watch real examples

<table>
<tr>
<td align="center" width="50%">

**Software Was Always a Compromise. AI Just Broke It.**

[![Watch the Software Compromise Short on YouTube](https://i.ytimg.com/vi/qKkUfG5iX1A/hqdefault.jpg)](https://www.youtube.com/shorts/qKkUfG5iX1A)

[Watch video](https://www.youtube.com/shorts/qKkUfG5iX1A) · [Read original article](https://wonderwhy-er.medium.com/software-was-always-a-compromise-ai-just-broke-it-13b22df1cabf)

Animated comparisons, original article illustrations, word-by-word highlights and a spoken sign-off.

</td>
<td align="center" width="50%">

**TypeSafe/Jev Won’t Train on Your Data. It Can Still Learn From It.**

[![Watch the TypeSafe/Jev Short on YouTube](https://i.ytimg.com/vi/lBXA9Vi3S9c/hqdefault.jpg)](https://www.youtube.com/shorts/lBXA9Vi3S9c)

[Watch video](https://www.youtube.com/shorts/lBXA9Vi3S9c) · [Read original article](https://medium.com/humanai/typesafe-jev-wont-train-on-your-data-it-can-still-learn-from-it-563f0ad591b6)

An 85-second explainer with three diagrams built specifically for the article.

</td>
</tr>
</table>

The second video was also submitted through the bundled publishing workflow to [Instagram](https://www.instagram.com/eduardruzga/reel/DglNzT5StSk/), [TikTok](https://www.tiktok.com/@wonderwhyer/video/7715930649575673110), [YouTube](https://www.youtube.com/shorts/lBXA9Vi3S9c), [LinkedIn](https://www.linkedin.com/feed/update/urn:li:activity:7535106163655196672/) and [X](https://x.com/wonderwhy_er/status/2129335451773272147). Creator comments linking to the original article were verified on all five. Pins were verified on Instagram, YouTube and LinkedIn; the tested TikTok and X web interfaces did not offer comment pinning. TikTok public visibility after its review hold was not independently confirmed.

Want to inspect the rendering pipeline without generating paid narration? A self-contained synthetic example is included in [examples/demo](examples/demo).

## How it works

1. **Preflight:** verify access to the actual article, ElevenLabs credentials and credits, and rendering dependencies before doing complex work.
2. **Choose the narration:** in review mode, the agent proposes three full scripts with different angles. Pick one, edit it, or combine passages. Automatic mode is also available.
3. **Choose your ending:** article trailers default to the spoken CTA "Check out the full article. The link is in the comment." with a matching end card. A personal sign-off, alternate destination or no CTA remains possible. The outro is separate from the article text.
4. **Build the scene:** reconstruct the article, align the selected narration to its words, define camera beats and custom diagrams. Placeholder timings allow free visual previews.
5. **Generate voice:** ElevenLabs supplies audio and character timings; only the chosen script is synthesized.
6. **Render and verify:** Chromium renders frames, FFmpeg encodes video and masters audio, and the agent inspects visual and audio QA. The default calm mix uses processed narration and a quiet, story-following synthetic music bed; opt-in micro-effects follow the scene.

The output includes an editable scene, a 1080 × 1920 MP4 (H.264 + AAC, 30 fps), cover image and contact sheet. For comment-based CTAs, the agent also prepares `reel/out/article-comment.txt` with the original title and full reader-facing URL. Publishing is optional: when authorized, the agent can use an existing compatible browser or publishing integration, verify the resulting post, add the article comment and pin it where supported. The rendering workflow does not require social accounts or a publishing service. The bundled [Cross Post Video skill](cross-post-video/SKILL.md) can also be used independently to prepare and publish existing videos. It reuses compatible browser integrations, retains optional API/manual routes, and tracks preparation, publication, comments and pinning in a persistent checklist. Every update nudges the agent to continue with the next unfinished action, so a resumed session can pick up without duplicate submissions. All five browser publishing and comment routes were live-tested; Instagram, YouTube and LinkedIn pins were verified, TikTok and X pinning was unavailable in the tested web UI. See [third-party attribution](cross-post-video/NOTICE.md).

## Install the skill

Clone the repository into a folder where your agent can read it. For example, with Desktop Commander:

```bash
git clone https://github.com/wonderwhy-er/blogbuster.git \
  ~/.desktop-commander/skills/blogbuster
```

If your agent uses another skills directory, place the repository there instead, or tell the agent the path to its SKILL.md. Do not overwrite an existing skill without checking your local changes.

Example prompt:

> Read the BlogBuster skill and make a short video from this article: [URL]. Show me three narration options before generating the voice.

To publish the result, ask:

> Use the bundled Cross Post Video skill. Prepare captions for YouTube Shorts, TikTok, Instagram, LinkedIn and X. Show me the plan for approval, then use my existing signed-in browser to publish the video and add an article-link comment. Pin the comment where supported and return the actual post links.

You need an agent that can operate a terminal on the rendering machine and access an authorized browser that can read the complete article. This can be a built-in browser, a browser MCP, a local Chrome automation tool, or a connected computer through [Desktop Commander](https://dc.app/). You may also provide the full article and images yourself.

## Requirements

| Requirement | Purpose |
| --- | --- |
| Node.js 20+, npm/npx | Playwright and rendering |
| Python 3.9+, NumPy | TTS, word timing and audio processing |
| Bash, curl | Project setup and image retrieval |
| FFmpeg, ffprobe | H.264/AAC encoding and audio mastering |
| Playwright-core 1.64.1 + Chromium headless shell | Frame capture |
| An authorized browser or article content | Source access |
| ElevenLabs API key and credits | Narration with timestamps |
| System fonts, writable folder, ~2 GiB free disk | Rendering and temporary output |

macOS is the tested environment. See [the full prerequisites and troubleshooting guide](references/prerequisites.md). On other platforms, you may need additional browser libraries and to set FLYOVER_FONT to an existing font for the contact sheet.

## Try it without spending voice credits

Run the synthetic demo from a terminal. No article login or ElevenLabs account is needed for placeholder QA.

```bash
bash scripts/new_project.sh /tmp/blogbuster-demo --example demo
cd /tmp/blogbuster-demo
python3 tools/placeholder_words.py
node tools/render.mjs --qa
```

Open reel/qa_sheet.jpg to inspect one frame per narrated sentence. To generate silent preview video:

```bash
node tools/render.mjs --workers 2
```

The silent preview is reel/out/video_only.mp4. The project directory must not already exist. For a real article, ask your agent to follow SKILL.md instead.

## Full voice and render pipeline

Configure ELEVENLABS_API_KEY privately in the project's .env or environment. Never paste the key into a chat. Run the preflight from the project directory; read-only account/voice checks can be restricted by your key permissions. The prerequisites guide explains how to verify credits and actual synthesis access.

```bash
python3 tools/preflight.py --project "$PWD"
# Add --probe-tts only when you agree to a small billable test.
# For restricted keys see references/prerequisites.md in the skill.

bash tools/voice.sh # optional: pass a voice ID
node tools/render.mjs --qa
node tools/render.mjs --workers 5
bash tools/finish.sh
python3 tools/sound/qa.py reel/out/<slug>.mp4
```

Omit the voice ID to use the default voice (Adam). The engine uses ElevenLabs' timestamped text-to-speech API. Article text is processed by the selected agent and the chosen script is sent to ElevenLabs; rendering takes place locally. Use only material you are authorized to process and publish. The default audio mix includes a synthesized score and narration processing; use `BED=none` for voice only or the opt-in micro-effects workflow in [sound design](references/sound-design.md). Optional external music must be owned or licensed by you.

## Tested with

- **ChatGPT GPT-6.2:** used via Remote Desktop Commander for an end-to-end article video and subsequent skill improvements.
- **Claude Opus:** used in the original workflow according to the author; exact model version not independently verified.
- **macOS on Apple Silicon:** original production videos verified; the public package uses system fonts rather than the original prototype's bundled font files. The renamed package passed runtime preflight and the synthetic demo's placeholder-timing visual QA on December 5, 2026. A fresh narrated production render of this exact package has not yet been run.

This is an experimental skill, not a hosted service. Different articles require different scenes and QA. Windows and Linux are not yet verified.

## Repository layout

- [SKILL.md](SKILL.md): agent workflow and production gates
- [engine/](engine/): deterministic camera, text alignment, rendering runtime and TTS
- [scripts/](scripts/): scaffold, preflight, timings, render and finish
- [template/](template/): starting scene
- [examples/demo/](examples/demo/): self-contained sample
- [references/](references/): article extraction, prerequisites and QA lessons

## License

[MIT](LICENSE) for the original code and documentation in this repository. System fonts and externally installed dependencies retain their own licenses. Source articles, images, voices, and generated videos are not automatically licensed under MIT. This repository does not include credentials, original article assets, or the production videos.
