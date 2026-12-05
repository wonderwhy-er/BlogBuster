# Portable browser adapter

Discover the tools already available in the agent. Prefer an existing authenticated browser with a supported local-file attachment primitive. The production renderer's headless Chromium is not the publishing session. Never create a dedicated profile, install an extension or sign up for a service just because this skill is loaded.

Required operations: inspect current URL and visible DOM/accessibility/screenshot; select an explicit tab; navigate; click a uniquely identified visible control; attach an approved local file; focus editable fields; type/replace/append text and dispatch keys; read back; inspect actual post. Use supported file transfer for a cloud browser, otherwise manual attachment. Do not send video bytes through the LLM, paste base64, or bypass security restrictions. Authorization is destination-specific: attaching a file can immediately upload it.

## Tested Chrome CLI adapter (optional, not a dependency)

These are the locally tested primitives, not a required installation. Discover the installed version and consult its current help/skill first. Substitute any equivalent native browser operation. Verify a unique selector against fresh page state, then use an explicit tab ID.

```bash
node dist/cli.js status
node dist/cli.js get_tabs
node dist/cli.js eval '<small read-only DOM expression>' TAB
node dist/cli.js upload_file '<unique enabled input[type=file] selector>' /absolute/video.mp4 --tab-id TAB
node dist/cli.js upload_via_picker '<unique upload button selector>' /absolute/video.mp4 --tab-id TAB
node dist/cli.js fill_text '<editor>' --text-file caption.txt --tab-id TAB
node dist/cli.js append_text '<editor>' ' extra text' --tab-id TAB
node dist/cli.js type_text 'text' --tab-id TAB
node dist/cli.js press_key Tab --tab-id TAB
node dist/cli.js click_native '<unique selector>' --tab-id TAB
```

The optional newer upload_via_picker command handles a dynamic HTML file chooser when no ordinary input exists. It intercepts the chooser before clicking the unique button; do not click separately. It shares the authorized roots and rejects unsupported chooser types. Verify app preview separately. If a normal input becomes available, use upload_file instead. Local authorization may be restricted by upload-roots.json; use only the authorized file/directory. On the tested Mac native input and file selection worked in locked/inactive tabs, but website processing and lazy loading did not always work. Browser integrations and sites differ. Never switch desktop focus unless needed and agreed.

## Editing gotchas discovered in live tests

- Use native text/keyboard operations; direct DOM mutation, execCommand and synthetic paste broke Draft.js and Lexical selection state, duplicated hashtags and caused a TikTok editor crash. Keep the approved caption in a text file. Do not assume a tool's ok means text is correct.
- Read back all actual text, counter and preview. Tiptap/ProseMirror can represent intended paragraph breaks as extra newlines in innerText; compare actual paragraph structure before declaring a mismatch. A native multiline fill sometimes dropped the first or last line. If verified=false or content differs, inspect; correct only the missing segment with native append or a clean replacement. Avoid repeated uncontrolled inserts.
- If a placeholder covers the editor, click the placeholder or focus the unique actual editor, verify focus, then type natively. This worked for the TikTok comment box.
- Hashtag suggestion popups may obscure other controls. Dismiss them without selecting an unintended tag (Escape then Tab worked in TikTok upload); inspect again. Escape in Instagram edit can close the dialog and discard the edit; don't use it generically there.
- The final composer can show a full caption but save an older value. After submission reopen the actual post, expand text, verify the full URL. Don't trust DOM read-back alone. A follow-up edit may also fail to persist; report it, don't duplicate the video.
- Avoid unintended global settings. A Facebook cross-share switch on Instagram triggered a separate confirmation; use "Don't share this reel", not "Stop sharing all reels".
- If a click or submit times out, the operation might have succeeded. Check the original tab and the account listing independently; never click again until definitive failure. A stuck debugger attachment is an adapter error, not permission to detach other sessions. Use supported cleanup/recovery only.
- When the site reports attachment success but has no preview, inspect the real composer, disabled state, alerts and progress indicators. X accepted the file but remained on Preparing media... in a locked/background composer. Unlocking did not recover that composer; after checking no post was submitted, a fresh visible modal composer accepted and processed the same original file. Wait for actual preview and Ready before submitting. Successful file-input selection was not proof of completed attachment. Do not submit a text-only post as a substitute for the requested video.
- Inspect document.visibilityState and actual visible bounding boxes if a wizard/editor or lazy-loaded comments remain unavailable. A tab can be active but its document hidden on a locked desktop. YouTube comments loaded immediately after the user unlocked the Mac. Request a visible foreground tab/unlock when needed; do not claim a browser must always be unlocked. LinkedIn's first dynamically selected file was stuck on Loading; a fresh visible composer exposed a normal empty input and accepted the same MP4. Preserve old unsubmitted composers and unrelated drafts; never restart an uncertain submission. Recover the existing draft using its known direct edit URL rather than re-uploading.
- Prefer native click on a uniquely identified visible inner control if an outer synthetic click closes a menu without performing the action. Inspect any confirmation dialog and verify its persisted effect.
- Wait for site processing with bounded checks during the task. If still pending, report actual state. Do not claim asynchronous follow-up unless a real scheduled check was configured.

## Comments and pinning

Check author identity, actual post URL and existing comments before posting. Exact title and reader-facing URL should fit the current comment limit; if not, obtain agreement on an alternate short text. No blind truncation or arbitrary shortening services. Verify posted text after submit, not just input. Pin using the menu attached to that exact comment; hover may reveal the menu. Verify pin indicator / Unpin. Multiple mirrored comment panels may display one comment more than once; scope the action to the correct visible panel. Handle a separate confirmation dialog, and obtain owner approval before replacing an existing different pinned comment. If pin is absent, leave comment as-is. On a review hold, disabled comments or unavailable controls, report the limitation.
