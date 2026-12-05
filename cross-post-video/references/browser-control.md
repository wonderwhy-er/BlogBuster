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
node dist/cli.js fill_text '<editor>' --text-file caption.txt --tab-id TAB
node dist/cli.js append_text '<editor>' ' extra text' --tab-id TAB
node dist/cli.js type_text 'text' --tab-id TAB
node dist/cli.js press_key Tab --tab-id TAB
node dist/cli.js click_native '<unique selector>' --tab-id TAB
```

Local authorization may be restricted by upload-roots.json; use only the authorized file/directory. On the tested Mac these commands worked with locked screen and inactive tabs. Browser integrations differ: do not promise locked-screen operation for every adapter. Never switch desktop focus unless needed and agreed.

## Editing gotchas discovered in live tests

- Use native text/keyboard operations; direct DOM mutation, execCommand and synthetic paste broke Draft.js and Lexical selection state, duplicated hashtags and caused a TikTok editor crash. Keep the approved caption in a text file. Do not assume a tool's ok means text is correct.
- Read back all actual text, counter and preview. A native multiline fill sometimes dropped the first or last line. If verified=false or content differs, inspect; correct only the missing segment with native append or a clean replacement. Avoid repeated uncontrolled inserts.
- If a placeholder covers the editor, click the placeholder or focus the unique actual editor, verify focus, then type natively. This worked for the TikTok comment box.
- Hashtag suggestion popups may obscure other controls. Dismiss them without selecting an unintended tag (Escape then Tab worked in TikTok upload); inspect again. Escape in Instagram edit can close the dialog and discard the edit; don't use it generically there.
- The final composer can show a full caption but save an older value. After submission reopen the actual post, expand text, verify the full URL. Don't trust DOM read-back alone. A follow-up edit may also fail to persist; report it, don't duplicate the video.
- Avoid unintended global settings. A Facebook cross-share switch on Instagram triggered a separate confirmation; use "Don't share this reel", not "Stop sharing all reels".
- If a click or submit times out, the operation might have succeeded. Check the original tab and the account listing independently; never click again until definitive failure. A stuck debugger attachment is an adapter error, not permission to detach other sessions. Use supported cleanup/recovery only.
- Wait for site processing with bounded checks during the task. If still pending, report actual state. Do not claim asynchronous follow-up unless a real scheduled check was configured.

## Comments and pinning

Check author identity, actual post URL and existing comments before posting. Exact title and reader-facing URL should fit the current comment limit; if not, obtain agreement on an alternate short text. No blind truncation or arbitrary shortening services. Verify posted text after submit, not just input. Pin using the menu attached to that exact comment; hover may reveal the menu. Verify pin indicator / Unpin. If pin is absent, leave comment as-is. On a review hold, disabled comments or unavailable controls, report the limitation.
