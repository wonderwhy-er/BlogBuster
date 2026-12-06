# Browser job additions

Use the original job schema in job-file.md plus these fields. All files are local to the job project.

- Account `delivery`: `browser`, `woopsocial`, `manual`. Old jobs infer woopsocial only from a real socialAccountId; otherwise manual. Only WoopSocial accounts have socialAccountId. Browser accounts require a verified handle or stable account identifier, not a guess. Keep account identity stable when changing delivery route; review any orphaned ledger record before continuing.
- Video `article_comment`: optional exact approved comment, e.g. "Full article: Original title\nhttps://example.com/article". Copy the BlogBuster article-comment.txt content; omit for unrelated videos. `pin_article_comment` is a boolean, default true when comment supplied.
- Browser accounts are treated as automated for validation; file/setting errors block them. Original API-oriented numeric limits remain conservative. Inspect current actual UI/account-specific restrictions; resolve any discrepancies instead of treating the checker as authoritative.
- plan.md / plan.html show delivery route and article comment. by-hand/ pages also serve as portable preparation/fallback instructions. Only actual WoopSocial accounts generate API requests.

Example (illustrative, not owner defaults):
```json
{
  "accounts": [
    {"name":"Reels","platform":"INSTAGRAM","delivery":"browser","handle":"@example"},
    {"name":"Shorts","platform":"YOUTUBE","delivery":"manual","handle":"@example"}
  ],
  "defaults":{"own_video":true,"audio":"licensed","ai_generated":true,"promotional":"no"},
  "videos":[{"id":"article-2026-12-05","file":"trailer.mp4","when":"now",
    "text":{"INSTAGRAM":"A concrete insight from the video. #AI", "YOUTUBE":{"title":"A concrete insight","description":"The video explained.","tags":["AI"]}},
    "article_comment":"Full article: Original title\nhttps://example.com/article","pin_article_comment":true}]
}
```
Fill all required owner choices, including YouTube visibility/madeForKids, before approval. The example deliberately leaves those unresolved.

## Submission ledger

Use the inherited posted.json plus browser_state.py. It is a local bookkeeping helper, not a browser driver or approval mechanism. One agent should write a job's ledger at a time. Never write into the skill directory. Keep a stable video ID, file hash, account and handle. Always inspect the ledger and actual account history, including when a job was renamed or moved.

After the user has approved the exact post and just before a final click:
```bash
python3 <skill>/scripts/browser_state.py crosspost.json begin VIDEO ACCOUNT
```
This records submitting and refuses a repeat for the known file/account. Click once only if begin succeeds. If the operation is interrupted, the record prevents a new submission; reconcile it rather than deleting the ledger.

When a platform creates a post:
```bash
python3 <skill>/scripts/browser_state.py crosspost.json result VIDEO ACCOUNT --state under_review --url 'https://www.tiktok.com/@example/video/123'
python3 <skill>/scripts/browser_state.py crosspost.json result VIDEO ACCOUNT --state live --caption verified
python3 <skill>/scripts/browser_state.py crosspost.json result VIDEO ACCOUNT --comment posted --pin unavailable
python3 <skill>/scripts/browser_state.py crosspost.json show
```
Use actual observed URLs/states, never these example values. States: submitted (no verified live status), under_review, scheduled, live, unknown, failed. A review hold is not a failed post. Use unknown if there is ambiguity. Record caption missing or unverified separately, and comment/pin status only when observed. An optional --note records observations. A definitive failure requires evidence in --note, then use inherited plan.py --failed VIDEO ACCOUNT only after confirming the old post was not created and the user wants a retry. The planner refuses to release unresolved or live browser submissions. Plan and approve again before resubmitting. For manual/API routes, retain the original ledger commands. Never fake an API id for browser use.

The tracker is not a universal dedupe across projects or unknown account aliases. Check remote history and mismatched/orphaned records. Do not change video id or account name to avoid a recorded submission.

## Resume checklist and recovery

The planner and browser ledger automatically regenerate the human-readable `publishing-checklist.md` and print a next-action nudge. Preparation evidence lives in `publishing-progress.json`, scoped to the exact video/account plan and file metadata; changed plans reset preparation checkpoints, never the submission ledger. Mark only observed steps, with a concise evidence note:

```bash
python3 <skill>/scripts/checklist.py crosspost.json show
python3 <skill>/scripts/checklist.py crosspost.json mark VIDEO ACCOUNT cover --state done --note "Approved cover visible in composer"
python3 <skill>/scripts/checklist.py crosspost.json mark VIDEO ACCOUNT upload --state blocked --note "Browser says processing stalled while screen locked"
python3 <skill>/scripts/checklist.py crosspost.json check
```

Preparation steps: account, approval, upload, cover, metadata, disclosure, audience, crossshare. Only cover, disclosure and crossshare allow unavailable (with evidence). The separate ledger supplies submission/visibility/URL/caption/comment/pin status. A review hold or unverified comment is not complete; an observed unavailable pin is resolved only once the comment is posted. The check command exits 2 while any requested browser items remain. Recheck on resume and before ending. Do not alter the underlying ledger to make the view green. Other routes still use their own tracking and manual handoff.

If a post was independently verified but has no ledger entry (e.g. it predates the job), adopt it without another submission:

```bash
python3 <skill>/scripts/browser_state.py crosspost.json adopt VIDEO ACCOUNT --state live --url 'https://www.instagram.com/reel/example/' --note "Verified creator, original video and direct post in account history"
```

Adopt rejects existing records and requires evidence and a destination URL. It never clicks or uploads anything. Use result to verify the rest. Do not use adopt to override an uncertain recorded submission.
