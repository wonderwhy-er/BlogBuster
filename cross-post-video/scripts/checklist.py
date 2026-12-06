#!/usr/bin/env python3
"""Resume checklist for browser publishing; local bookkeeping, never posts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import plan
from xplib import die, read_json, write_json, guard

PREP = {
    "account": "Verify account, destination and existing posts",
    "approval": "Verify approved file, rights, settings and public submission",
    "upload": "Verify upload and full video preview",
    "cover": "Set or confirm cover",
    "metadata": "Verify caption, title, tags and links in composer",
    "disclosure": "Verify AI and promotion settings",
    "audience": "Verify audience, interactions and schedule",
    "crossshare": "Verify cross-sharing destinations (including existing preferences)",
}
FOLLOWUP = {
    "submit": "Submit once, with browser_state begin before the click",
    "visibility": "Verify actual public/scheduled status or review hold",
    "url": "Capture direct post URL",
    "saved_caption": "Verify saved caption and intended links",
    "comment": "Post and verify full article-link comment",
    "pin": "Pin the verified comment where supported",
}
DONE = {"done", "not_requested", "unavailable"}
MARK_STATES = ("done", "pending", "blocked", "unavailable")
# Unavailable is a documented platform limitation, not a way to skip
# approvals, account checks, video attachment or metadata.
OPTIONAL_PREP = {"cover", "disclosure", "crossshare"}

def targets(job):
    for v in job["videos"]:
        for a in job["accounts"]:
            if a.get("delivery") == "browser" and (
                v.get("accounts") is None or a["name"] in v["accounts"]
            ):
                yield v, a

def key(v, a):
    handle = (a.get("handle") or "").strip().lstrip("@").casefold()
    return f"{v['id']}|browser:{a['platform'].upper()}:{handle}"

def load_progress(root):
    p = root / "publishing-progress.json"
    if not p.exists():
        return {}
    result = read_json(str(p))
    if not isinstance(result, dict):
        die("publishing-progress.json must be an object; repair it, do not erase it")
    return result

def fingerprint(root, job, v, a):
    # Preparation evidence must be rechecked if the target or intended file changes.
    # The submission ledger independently stores the actual SHA-256 of the video.
    path = (root / v["file"]).resolve()
    stat = path.stat() if path.is_file() else None
    data = [v, a, job.get("defaults"), job.get("timezone"),
            str(path), [stat.st_size, stat.st_mtime_ns] if stat else None]
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()

def rows(root, job, posted, progress):
    for v, a in targets(job):
        k = key(v, a)
        prep_record = progress.get(k, {})
        prep = prep_record.get("steps", {}) if prep_record.get("fingerprint") == fingerprint(root, job, v, a) else {}
        r = plan.record_for(posted, v["id"], a) or {}
        state = r.get("browserState", "")
        comment = r.get("commentState", "pending")
        pin = r.get("pinState", "pending")
        steps = {}
        for step in PREP:
            x = prep.get(step, {})
            steps[step] = (x.get("state", "pending"), x.get("note", ""))
        steps["submit"] = (
            "done" if state in ("submitted", "under_review", "scheduled", "live") else
            "blocked" if state in ("submitting", "unknown", "failed") else "pending",
            ("Reconcile original submission; never click again blindly." if state in
             ("submitting", "unknown", "failed") else state))
        steps["visibility"] = (
            "done" if state in ("live", "scheduled") else
            "blocked" if state == "under_review" else "pending",
            "Platform review; recheck later, do not repost." if state == "under_review" else state)
        steps["url"] = ("done" if r.get("postUrl") else "pending", r.get("postUrl", ""))
        steps["saved_caption"] = ("done" if r.get("captionState") == "verified" else "pending",
                                  r.get("captionState", ""))
        steps["comment"] = (
            "not_requested" if not v.get("article_comment") else
            "done" if comment == "posted" else "blocked" if comment == "unavailable" else "pending",
            comment if v.get("article_comment") else "")
        steps["pin"] = (
            "not_requested" if not v.get("article_comment") or not v.get("pin_article_comment", True) else
            "done" if pin == "pinned" and comment == "posted" else
            "unavailable" if pin == "unavailable" and comment == "posted" else "pending",
            pin if v.get("article_comment") else "")
        yield v, a, r, steps

def refresh(job_path, *, emit=True):
    path = Path(job_path).resolve()
    root = path.parent
    job = read_json(str(path))
    posted = plan.load_posted(str(root))
    progress = load_progress(root)
    lines = ["# Publishing checklist", "", "Generated from crosspost.json, publishing-progress.json and posted.json.",
             "Do not edit this view. Reopen existing posts; never retry an uncertain submission.", ""]
    next_actions = []
    pending = 0
    count = 0
    for v, a, record, steps in rows(root, job, posted, progress):
        count += 1
        label = f"{v['id']} / {a['name']}"
        lines += [f"## {label} ({a['platform']})", ""]
        for step, title in {**PREP, **FOLLOWUP}.items():
            state, note = steps[step]
            checked = state in DONE
            detail = f" — {note.replace(chr(10), ' ')}" if note else ""
            lines.append(f"- [{'x' if checked else ' '}] {title} ({state}){detail}")
            pending += not checked
        lines.append("")
        # Once a submission exists, prioritize reconciliation and follow-up
        # rather than telling the agent to re-upload an already created post.
        state = record.get("browserState")
        if state in ("submitting", "unknown", "failed"):
            next_actions.append(f"{label}: reconcile original submission (no second click)")
        elif state in ("submitted", "under_review", "scheduled", "live"):
            order = ("url", "saved_caption", "comment", "pin", "visibility", *PREP)
            for step in order:
                status, note = steps[step]
                if status not in DONE and status != "blocked":
                    next_actions.append(f"{label}: {({**PREP, **FOLLOWUP})[step]}" + (" — verify from the existing post or saved evidence; do not re-upload" if step in PREP else ""))
                    break
            else:
                for step in order:
                    if steps[step][0] == "blocked":
                        next_actions.append(f"{label}: BLOCKED — {steps[step][1]}")
                        break
        else:
            for step in (*PREP, *FOLLOWUP):
                status, note = steps[step]
                if status not in DONE:
                    next_actions.append(f"{label}: " + (f"BLOCKED — {note}" if status == "blocked" else
                                                         ({**PREP, **FOLLOWUP})[step]))
                    break
    lines += ["## Next actions", ""]
    if pending:
        lines += [f"CONTINUE: {pending} unfinished items across {count} browser targets.",
                  "Work on another authorized target if one is blocked. Stop only for a real blocker,",
                  "an explicit user stop, or all requested actions verified.", ""]
        lines += [f"- {x}" for x in next_actions]
    else:
        lines.append("All browser checklist items resolved." if count else "No browser targets in this job.")
    out = root / "publishing-checklist.md"
    tmp = out.with_suffix(".md.tmp")
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.replace(tmp, out)
    if emit:
        print(f"Checklist: {out.name} — {pending} unfinished items")
        if pending:
            print("CONTINUE — next actions:")
            for action in next_actions:
                print(f"  {action}")
        else:
            print("All browser checklist items resolved." if count else "No browser targets.")
    return pending

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("job")
    p.add_argument("action", choices=("show", "mark", "check"), nargs="?", default="show")
    p.add_argument("video", nargs="?")
    p.add_argument("account", nargs="?")
    p.add_argument("step", choices=tuple(PREP), nargs="?")
    p.add_argument("--state", choices=MARK_STATES)
    p.add_argument("--note")
    a = p.parse_args()
    root = Path(a.job).resolve().parent
    if a.action == "mark":
        if not all((a.video, a.account, a.step, a.state, a.note)):
            die("mark requires VIDEO ACCOUNT STEP --state STATE --note OBSERVED_EVIDENCE")
        if a.state == "unavailable" and a.step not in OPTIONAL_PREP:
            die("required preparation cannot be waived; record a blocker instead")
        job = read_json(str(Path(a.job).resolve()))
        matches = [(v, acc) for v, acc in targets(job) if
                   v["id"] == a.video and acc["name"] == a.account]
        if len(matches) != 1:
            die("identify exactly one browser video/account target")
        v, acc = matches[0]
        progress = load_progress(root)
        k = key(v, acc)
        stamp = fingerprint(root, job, v, acc)
        if progress.get(k, {}).get("fingerprint") != stamp:
            progress[k] = {"fingerprint": stamp, "steps": {}}
        progress[k]["steps"][a.step] = {
            "state": a.state, "note": a.note, "at": plan.now_text()
        }
        write_json(str(root / "publishing-progress.json"), progress)
    remaining = refresh(a.job)
    if a.action == "check" and remaining:
        raise SystemExit(2)

if __name__ == "__main__":
    guard(main)
