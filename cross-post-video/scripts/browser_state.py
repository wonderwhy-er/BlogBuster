#!/usr/bin/env python3
"""Local submission ledger only. Never controls a browser or sends network requests."""
import argparse
import os
import re
from pathlib import Path
from urllib.parse import urlparse
import plan
from xplib import die, read_json, write_json, guard

STATES = ("submitting", "submitted", "under_review", "scheduled", "live", "unknown", "failed")
COMMENT = ("not_requested", "pending", "posted", "unverified", "unavailable")
PIN = ("not_requested", "pending", "pinned", "unverified", "unavailable")
HOSTS = {
    "TIKTOK": ("tiktok.com",),
    "INSTAGRAM": ("instagram.com",),
    "YOUTUBE": ("youtube.com", "youtu.be"),
    "LINKEDIN": ("linkedin.com",),
    "LINKEDIN_PAGES": ("linkedin.com",),
    "X": ("x.com", "twitter.com"),
    "FACEBOOK": ("facebook.com", "fb.watch"),
    "THREADS": ("threads.net", "threads.com"),
    "PINTEREST": ("pinterest.com", "pin.it"),
    "BLUESKY": ("bsky.app",),
}

def validate_url(url, platform):
    u = urlparse(url)
    host = u.hostname or ""
    if u.scheme != "https" or u.username or u.password or not u.path.strip("/") or not any(
        host == h or host.endswith("." + h) for h in HOSTS.get(platform, ())
    ):
        die("use the actual HTTPS post URL on the destination platform, not a local or unrelated URL")
    if platform == "TIKTOK" and not re.search(r"/video/\d+", u.path):
        die("use the direct TikTok video URL")
    if platform == "INSTAGRAM" and not re.search(r"/(?:reel|p)/[^/]+", u.path):
        die("use the direct Instagram reel or post URL")
    return url

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("job")
    p.add_argument("action", choices=("show", "begin", "result", "adopt"))
    p.add_argument("video", nargs="?")
    p.add_argument("account", nargs="?")
    p.add_argument("--state", choices=STATES[1:])
    p.add_argument("--url")
    p.add_argument("--caption", choices=("verified", "missing", "unverified"))
    p.add_argument("--comment", choices=COMMENT)
    p.add_argument("--pin", choices=PIN)
    p.add_argument("--comment-url")
    p.add_argument("--note")
    a = p.parse_args()
    job_path = Path(a.job).resolve()
    job = read_json(str(job_path))
    directory = str(job_path.parent)
    posted = plan.load_posted(directory)
    if a.action == "show":
        import json
        print(json.dumps(posted, ensure_ascii=False, indent=2))
        from checklist import refresh
        refresh(job_path)
        return
    if not a.video or not a.account:
        die("specify video id and account name from crosspost.json")
    accounts = [x for x in job["accounts"] if x.get("name") == a.account]
    videos = [x for x in job["videos"] if x.get("id") == a.video]
    if len(accounts) != 1 or len(videos) != 1:
        die("account name and explicit video id must each identify one job entry")
    account, video = accounts[0], videos[0]
    if account.get("delivery") != "browser" or account.get("socialAccountId"):
        die("this helper records browser delivery only")
    platform = account["platform"].upper()
    handle = (account.get("handle") or "").strip().lstrip("@").casefold()
    if not handle or "|" in handle:
        die("verify the actual account identifier before recording")
    if video.get("accounts") is not None and a.account not in video["accounts"]:
        die("account is not a target for this video")
    key = f"{a.video}|browser:{platform}:{handle}"
    path = (job_path.parent / video["file"]).resolve()
    digest, size = plan.file_print(str(path))
    target = os.path.join(directory, "posted.json")
    if a.action in ("begin", "adopt"):
        if plan.record_for(posted, a.video, account):
            die("submission already recorded; inspect its actual status, do not click again")
        for record in posted.values():
            if record.get("sha256") == digest and record.get("platform") == platform and (
                record.get("handle", "").lstrip("@").casefold() == handle or record.get("account") == a.account
            ):
                die("same file already recorded for this destination; inspect existing post")
        if a.action == "adopt" and (a.state not in ("live", "under_review", "scheduled", "submitted") or not a.url or not a.note):
            die("adopt requires observed direct post URL, actual state and evidence in --note")
        if a.action == "adopt":
            validate_url(a.url, platform)
        posted[key] = {"postId": "browser-submission-pending", "video": a.video,
                       "account": a.account, "platform": platform, "handle": handle,
                       "file": video["file"], "sha256": digest, "size": size,
                       "browserState": "submitting", "recorded": plan.now_text(),
                       "captionState": "unverified",
                       "commentState": "pending" if video.get("article_comment") else "not_requested",
                       "pinState": "pending" if video.get("article_comment") and video.get("pin_article_comment", True) else "not_requested"}
    if a.action != "begin":
        record = posted.get(key)
        if not record:
            die("no recorded submission; use begin before the click, or adopt an independently verified existing post")
        if record.get("sha256") != digest:
            die("video differs from the recorded submission")
        if not any((a.state, a.url, a.caption, a.comment, a.pin, a.comment_url, a.note)):
            die("supply the observed result")
        if a.state == "failed" and not a.note:
            die("record evidence of definitive failure in --note; uncertainty is unknown")
        if a.state == "failed" and record.get("browserState") == "live":
            die("a live post cannot be marked failed merely to retry submission")
        if a.url:
            url = validate_url(a.url, platform)
            if record.get("postUrl") and record["postUrl"] != url:
                die("post URL already recorded; reconcile the original post, do not replace it")
            record["postUrl"] = url
            record["postId"] = url
        if a.state in ("live", "under_review", "scheduled") and not record.get("postUrl"):
            die("record the observed direct post URL, or keep the submission unverified")
        if a.state:
            record["browserState"] = a.state
        if a.caption:
            record["captionState"] = a.caption
        if a.comment:
            record["commentState"] = a.comment
        if a.pin:
            if a.pin == "pinned" and record.get("commentState") != "posted":
                die("verify the actual comment before recording a pin")
            record["pinState"] = a.pin
        if a.comment_url:
            record["commentUrl"] = validate_url(a.comment_url, platform)
        if a.note:
            record.setdefault("observations", []).append({"at": plan.now_text(), "note": a.note})
        record["updated"] = plan.now_text()
    write_json(target, posted)
    import json
    print(json.dumps(posted[key], ensure_ascii=False, indent=2))
    from checklist import refresh
    refresh(job_path)

if __name__ == "__main__":
    guard(main)
