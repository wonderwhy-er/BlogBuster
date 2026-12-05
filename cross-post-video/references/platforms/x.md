# X video — live-tested browser route

Verified Dec 5–6, 2026 on an existing authenticated Chrome CLI session on macOS: original vertical 56.8 MB MP4, 84.6 s, accepted, processed, published with its article link and Made with AI label; creator article-link reply also posted. The reply displayed a Medium link card. The reply menu offered Pin to your profile, not pinning under the video. No profile pin was changed. Scheduling and custom cover remain untested.

## Upload recovery

1. Confirm signed-in account and intended audience, recent posts/drafts and job ledger. Verify no duplicate before preparing or retrying. Open the normal post composer.
2. On the first test, native attachment to the home-feed input succeeded while the Mac was locked, but X remained on Preparing media... without a preview. The Post button stayed disabled. Unlocking alone did not recover that already-stalled composer.
3. After confirming no matching published post and no submission attempt from that composer, open a fresh foreground composer at https://x.com/compose/post on the unlocked machine. Confirm document.visibilityState is visible and the account is correct. The page can contain both an underlying home editor and a modal composer; scope to the modal. The tested unique input was `[role=dialog] input[data-testid=fileInput]`. Attach the approved original file using the existing supported native adapter. Do not retry if a submission might have occurred. Leave the old stalled composer unsubmitted.
4. Inspect the actual modal: Preparing media... → filename Processing → filename Ready, with a video preview of the intended duration. Wait for bounded checks; native file input success alone is not readiness. The fresh visible composer succeeded with the exact same file, without re-encoding. Foreground/unlock is an observed recovery, not proof of the underlying cause.

## Compose and publish

5. Focus the unique modal `[role=dialog] [data-testid=tweetTextarea_0]` Draft.js editor, verify focus, then type natively. Read back the full approved caption including article URL, using the platform's weighted character counter. Verify audience and replies; don't change defaults unless authorized.
6. If needed, use the Content disclosure button (tested data-testid=contentDisclosureButton) inside the modal. Inspect the switches and their containing labels. Set Made with AI according to actual generated content and owner approval; paid partnership only if applicable and approved. Click Done and verify the composer shows the intended label. Recheck that the attachment survived opening the disclosure dialog.
7. Just before publishing confirm correct account, exact text, correct duration, filename Ready, and unique enabled modal Post (tested `[role=dialog] [data-testid=tweetButton]`). Record submission intent with browser_state.py and submit once. Never submit the earlier stalled composer.
8. Inspect the resulting post in the feed and independently open the actual status URL. Verify creator, video playback/duration, caption and disclosure. X renders source URLs as t.co links and may visually split/truncate the URL; verify the saved link text or normal link preview and intended destination, not a guessed raw URL. Record actual post URL/state.

## Article reply and pin

9. Open the exact published status URL, confirm target and no existing equivalent reply. Focus the normal reply editor (tested `[data-testid=tweetTextarea_0]`), type the approved article title plus URL natively, verify full text and enabled Reply (tested data-testid=tweetButtonInline). Submit once. Verify the creator's actual reply and its status URL; a link card can replace the displayed raw URL. Record the observed reply and link.
10. Inspect More on that exact reply, scoped by reply URL and content. The tested menu offered Pin to your profile only, not pinning the reply beneath this post. Do not use profile pinning or Highlights as a substitute. Report reply posted, pin unavailable, and preserve the profile's existing pin. If a future UI offers real reply pinning, use it only if authorized and verify persistence.
