---
name: cross-post-video
description: Cross-post a finished video or batch to social accounts with platform-specific captions, covers, disclosures, approval and duplicate protection. Reuse an existing authorized browser or publishing integration; no new browser extension, service or session required. Supports BlogBuster article trailers and any other original video. Use for preparing, uploading, publishing, scheduling, verifying or adding source-link comments to social videos.
license: MIT
metadata:
  version: 1.2.0-browser
---

# Cross Post Video — browser-first edition

Adapted from Cross Post Video Skill v1.0.0; retain its MIT notice (LICENSE, NOTICE.md). This skill is independently usable. Read only the reference for each chosen platform.

## 0. Discover capabilities and destination

Use the user's existing authorized browser/computer-use/CLI/MCP, or an already connected publishing integration. Discover its actual capabilities: explicit tab targeting, page observation, clicking, file attachment, native text/keyboard input, and result verification. Do not prescribe a browser vendor or require a new service, extension, separate profile or login. Reuse authenticated tabs when safe. Confirm the account identity, target video and requested destination, and check recent posts/drafts and the project ledger. Do not read credentials or change security settings. For missing file authorization, request the narrowest necessary approved folder; do not broaden it yourself.

Choose one delivery route per account in crosspost.json: browser, woopsocial (only if already available and wanted), or manual. Do not invent API account IDs. If no adapter can attach the file or a required UI is unavailable, prepare the remaining materials and hand off that step. Do not bypass login, bot checks, moderation, upload restrictions or platform rules. See references/browser-control.md.

## 1. Collect only unresolved decisions

In one compact message confirm original export and rights (including audio and narration), accounts and handles, now/schedule/time zone, audience, promotion and AI disclosure (realistic synthetic voice counts), TikTok interactions and YouTube made-for-kids. Reuse explicitly agreed settings; never guess legal declarations. Preserve the user's privacy, audience and existing cross-sharing preferences. Inspect linked destinations (e.g. Instagram → Facebook) and include each intended destination in the approved plan/checklist. Do not silently disable an established cross-share or silently add an unapproved destination. Resolve any ambiguity before submission; never change global settings for a single post. Confirm whether to use the chosen cover or platform default. For article trailers, read the approved narration, original title and reader-facing URL; use the article comment supplied by BlogBuster. Never expose a private friend link without permission.

## 2. Prepare locally

Run from the user's project folder, not this skill directory:
- `python3 <skill>/scripts/check_setup.py`
- `python3 <skill>/scripts/check_video.py <video> --platforms TIKTOK,INSTAGRAM,YOUTUBE,LINKEDIN,X` (list only requested platforms). Account-specific rules may differ. The existing checker is a conservative API-oriented baseline, not a guarantee of browser acceptance. Trust current platform UI. Use --fix only to make a separate compliant copy, review it and never change duration/shape without consent.
- Use `cover.py <video>` for a sheet and `cover.py <video> --at <seconds>` for the chosen frame. Inspect grid crop. Preserve original 9:16 framing.
- Write distinct captions from the actual narration. YouTube has title/description/tags; others generally have captions. Follow references/writing.md. Include original article title and URL where useful and allowed. Do not claim URLs are clickable without verification. Provide a usable article-link comment whenever the CTA promises it, or agree on an alternate destination. Do not invent claims, handles or reach promises.

## 3. Plan and approve

Save crosspost.json using references/job-file.md and references/browser-job.md. Browser accounts use delivery: browser and a verified handle/account identifier, with no socialAccountId. API accounts require a real ID and explicit delivery: woopsocial. Manual is valid. Use a unique video ID and keep the original file path. Put optional article_comment on the video (exact comment text); pin_article_comment controls requested pinning (default true when comment supplied).

Run `python3 <skill>/scripts/plan.py crosspost.json`. Read all errors, missing answers and warnings. Resolve all relevant blocking errors; confirm warnings, not just a successful exit. Review plan.md or plan.html, including exact account, route, time, captions, cover, settings and article comment. Get explicit approval for upload destinations (file attachment may transmit immediately) and for public submission/schedule. Approval can cover both if clear. Prepare-only is not publish approval. A material change requires renewed approval.

## 3a. Persistent completion checklist — mandatory for browser jobs

The plan creates `publishing-checklist.md`. This is a generated view of `crosspost.json`, `publishing-progress.json` (preparation evidence) and `posted.json` (actual submission and verification evidence). Keep all three source files in the job directory, not the skill. Start/resume with:

```bash
python3 <skill>/scripts/checklist.py crosspost.json show
python3 <skill>/scripts/checklist.py crosspost.json mark VIDEO ACCOUNT upload --state done --note "Observed full video preview and upload complete"
```

Record each preparation step as soon as independently observed: account, approval, upload, cover, metadata, disclosure, audience, crossshare. Use `blocked` with a concrete reason, or `unavailable` only for an actually unsupported optional preparation control. For a cross-share, explicitly record destination and audience; maintain an approved follow-up target for any extra platform. Submission, direct URL, visibility, saved caption, comment and pin are derived from browser_state.py, not hand-checked. On a recovered already-published video, record the verified evidence with `browser_state.py ... adopt`; do not invent a fresh submission.

Every checklist/ledger update prints **CONTINUE — next actions** when work remains. Run it at the start of every resumed turn, after each platform milestone, and immediately before answering that publishing is complete. Follow the next actionable item without requiring the user to say “go” again. A platform processing or review hold is not a reason to stop the other platforms. Rotate to the next authorized target, then recheck the waiting target. For a real blocker, preserve evidence and explain exactly what is needed; do not loop forever, re-upload, duplicate a comment or bypass approvals/platform restrictions. Only end when all requested tasks are resolved, the user explicitly stops, or no remaining authorized task can proceed. `python3 <skill>/scripts/checklist.py crosspost.json check` returns exit 2 for unfinished browser items. This is a local reminder, not a background agent or a guarantee the host will continue a turn. See references/browser-job.md.

## 4. Execute the chosen route

**Browser:** read references/browser-control.md and the platform reference in references/platforms/. Bind to the confirmed tab/account, attach only the approved file, verify acceptance and upload progress, preserve aspect ratio, set the agreed cover/metadata/disclosures/visibility. Prefer native input; independently verify full text and app counter/preview. Resolve overlays and unexpected dialogs carefully; never accept an unapproved extra destination or global setting change. Keep the checklist current; after submitting, check the next actionable task rather than ending the run. Record submission intent immediately before the final Post/Share/Publish/Schedule click using browser_state.py. Click once. On ambiguity, inspect the account and recent posts before retrying. Record the observed result and URL, distinguish under-review/processing/scheduled from public/live. See references/browser-job.md for state commands.

**WoopSocial:** optional only; read references/upstream-workflow.md steps 5–8 and references/woopsocial.md. Use the existing request/validation pipeline after approval. Do not route a browser account through this service.

**Manual:** provide the generated by-hand page, checked video, cover, and exact article comment. Record user-confirmed completion; never pretend the agent published it.

## 5. Verify, then article comment

Open the actual created post or independently inspect its account listing. Confirm correct account, exact video, visible caption, article URL, AI/promotion labels and publication state. Composer read-back and a click-success result are not proof of persistence. A caption link may be dropped by the site's editor or truncated by the list view. Inspect expanded caption before deciding it is missing. If omitted, use the normal edit UI if appropriate; verify the saved result and report any failure. Do not create a replacement post merely to fix a caption.

If article_comment is present and the user authorized publication and the comment, find the actual post, check for the exact existing comment, then submit it once using the site's normal comment composer. Confirm full title/URL under the creator account and record the comment status. Some editors submit on Enter (Instagram textarea observed): use a single-line title + space + URL if needed, inspect actual posted comments after any partial/native-fill error, and never retry blindly. Use Pin comment where supported and requested; verify the pinned indicator or Unpin menu on the correct comment. If unavailable, leave the comment and report not pinned. Do not delete/repost to force pinning. For review holds or disabled comments, report the pending action instead of retrying blindly. Link the reader to the article via a supported profile or other path when the platform does not allow clickable comment URLs; do not silently change a published CTA.

Before the final response run the checklist completion check and act on any remaining authorized actionable item. Return one line per account with direct post URL, actual visibility/status, caption verification, comment and pin status, and blockers. Preserve crosspost.json, plan, posted.json, publishing-progress.json, publishing-checklist.md and the original video. For follow-up, resume verification or comments on the existing post; never submit again just because it is not public yet.

## References

- references/browser-control.md — portable adapter requirements and tested Chrome CLI example.
- references/browser-job.md — added job fields, submission/verification ledger.
- references/platforms/instagram.md, tiktok.md — real account browser tests, Dec 5 2026.
- references/platforms/youtube.md — live-tested upload/draft recovery, public publishing, comments and pinning; visible-tab recovery.
- references/platforms/x.md — live-tested publishing and article-link reply; foreground upload recovery; no reply pin option observed.
- references/platforms/linkedin.md — live-tested upload recovery, video publishing, article comment and persistent pin; dynamic picker fallback.
- references/platforms.md, writing.md, job-file.md — inherited validation rules and preparation.
- references/upstream-workflow.md, woopsocial.md — optional original API route.
