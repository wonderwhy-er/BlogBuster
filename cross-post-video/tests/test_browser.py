"""Offline regression tests. Uses synthetic local video, never uploads or posts."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"

class BrowserPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="crosspost-browser-test-")
        cls.root = Path(cls.tmp.name)
        cls.video = cls.root / "sample.mp4"
        subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=c=blue:s=360x640:r=30",
                        "-f","lavfi","-i","anullsrc=r=48000:cl=stereo","-t","4","-c:v","libx264",
                        "-pix_fmt","yuv420p","-c:a","aac","-movflags","+faststart",str(cls.video)],check=True)
    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.dir = self.root / self._testMethodName
        self.dir.mkdir()
        self.job = {
            "accounts":[{"name":"Reels","platform":"INSTAGRAM","delivery":"browser","handle":"@fixture"},
                        {"name":"TikTok","platform":"TIKTOK","delivery":"browser","handle":"@fixture",
                         "privacyLevel":"PUBLIC_TO_EVERYONE","allowComment":True,"allowDuet":False,"allowStitch":False},
                        {"name":"Shorts","platform":"YOUTUBE","delivery":"manual","handle":"@fixture",
                         "privacy":"unlisted","madeForKids":False}],
            "defaults":{"own_video":True,"audio":"original","ai_generated":False,"promotional":"no"},
            "videos":[{"id":"sample","file":"../sample.mp4","when":"now","text":{
                "INSTAGRAM":"A synthetic blue test image. #Test",
                "TIKTOK":"Testing a local video. #Test",
                "YOUTUBE":{"title":"Local video test","description":"An offline test.","tags":["test"]}},
                "article_comment":"Full article: Fixture article\nhttps://example.com/article","pin_article_comment":True}]
        }
        self.save()

    def save(self):
        (self.dir/"crosspost.json").write_text(json.dumps(self.job),encoding="utf-8")

    def run_script(self, script, *args, ok=True):
        r=subprocess.run([sys.executable,str(SCRIPTS/script),"crosspost.json",*args],cwd=self.dir,
                         text=True,capture_output=True)
        self.assertEqual(r.returncode==0,ok,r.stdout+r.stderr)
        return r.stdout+r.stderr

    def test_browser_plan_and_ledger(self):
        self.run_script("plan.py")
        md=(self.dir/"plan.md").read_text()
        html=(self.dir/"plan.html").read_text()
        self.assertIn("2 via existing browser",md)
        self.assertIn("Article comment after publication",md)
        self.assertIn("https://example.com/article",html)
        self.assertFalse((self.dir/"requests").exists())
        self.run_script("browser_state.py","begin","sample","Reels")
        self.run_script("browser_state.py","begin","sample","Reels",ok=False)
        self.run_script("plan.py","--failed","sample","Reels",ok=False)
        self.run_script("browser_state.py","result","sample","Reels","--state","under_review","--url","https://www.instagram.com/reel/fixture/")
        self.run_script("plan.py")
        self.assertIn("under review",(self.dir/"plan.md").read_text())
        self.run_script("browser_state.py","result","sample","Reels","--state","live","--caption","missing","--comment","posted","--pin","pinned")
        self.run_script("plan.py")
        self.assertIn("browser: live",(self.dir/"plan.md").read_text())
        self.run_script("plan.py","--failed","sample","Reels",ok=False)
        ledger=json.loads((self.dir/"posted.json").read_text())
        e=ledger["sample|browser:INSTAGRAM:fixture"]
        self.assertEqual(e["pinState"],"pinned")
        self.assertEqual(e["captionState"],"missing")
        self.assertIn("sha256",e)

    def test_resume_checklist_and_completion_gate(self):
        out = self.run_script("plan.py")
        self.assertIn("CONTINUE", out)
        check = self.dir / "publishing-checklist.md"
        self.assertIn("upload", check.read_text().lower())
        self.run_script("checklist.py", "check", ok=False)
        self.run_script("checklist.py", "mark", "sample", "Reels", "upload",
                        "--state", "unavailable", "--note", "fixture", ok=False)
        for step in ("account", "approval", "upload", "cover", "metadata", "disclosure", "audience", "crossshare"):
            self.run_script("checklist.py", "mark", "sample", "Reels", step,
                            "--state", "done", "--note", "observed fixture")
        self.run_script("browser_state.py", "begin", "sample", "Reels")
        self.assertIn("reconcile original submission", check.read_text().lower())
        self.run_script("browser_state.py", "result", "sample", "Reels", "--state", "live",
                        "--url", "https://www.instagram.com/reel/fixture/", "--caption", "verified",
                        "--comment", "posted", "--pin", "pinned")
        self.assertIn("Pin the verified comment where supported (done)", check.read_text())
        self.assertIn("CONTINUE", check.read_text())  # second target is still unfinished
        for step in ("account", "approval", "upload", "cover", "metadata", "disclosure", "audience", "crossshare"):
            self.run_script("checklist.py", "mark", "sample", "TikTok", step,
                            "--state", "done", "--note", "observed fixture")
        self.run_script("browser_state.py", "adopt", "sample", "TikTok", "--state", "under_review",
                        "--url", "https://www.tiktok.com/@fixture/video/123", "--note", "verified existing fixture",
                        "--caption", "verified", "--comment", "posted", "--pin", "unavailable")
        self.run_script("checklist.py", "check", ok=False)
        self.assertIn("Platform review", check.read_text())
        self.run_script("browser_state.py", "result", "sample", "TikTok", "--state", "live")
        self.assertIn("0 unfinished items", self.run_script("checklist.py", "check"))
        self.job["videos"][0]["text"]["INSTAGRAM"] = "Changed caption"
        self.save()
        self.run_script("checklist.py", "check", ok=False)
        self.assertIn("Verify upload and full video preview (pending)", check.read_text())
        self.run_script("browser_state.py", "begin", "sample", "Reels", ok=False)

    def test_adopt_requires_evidence_and_blocks_duplicates(self):
        self.run_script("browser_state.py", "adopt", "sample", "Reels",
                        "--state", "live", "--url", "https://www.instagram.com/reel/fixture/", ok=False)
        self.run_script("browser_state.py", "adopt", "sample", "Reels",
                        "--state", "live", "--url", "https://example.com/reel/fixture/", "--note", "fixture", ok=False)
        self.run_script("browser_state.py", "adopt", "sample", "Reels",
                        "--state", "live", "--url", "https://www.instagram.com/reel/fixture/", "--note", "verified fixture")
        self.run_script("browser_state.py", "begin", "sample", "Reels", ok=False)
        self.run_script("browser_state.py", "adopt", "sample", "Reels",
                        "--state", "live", "--url", "https://www.instagram.com/reel/other/", "--note", "fixture", ok=False)

    def test_missing_browser_settings_block(self):
        del self.job["accounts"][1]["privacyLevel"]
        self.save()
        self.run_script("plan.py",ok=False)

    def test_failure_release_requires_evidence(self):
        self.run_script("browser_state.py","begin","sample","TikTok")
        self.run_script("browser_state.py","result","sample","TikTok","--state","failed",ok=False)
        self.run_script("browser_state.py","result","sample","TikTok","--state","failed","--note","Synthetic fixture: no submission occurred.")
        self.run_script("plan.py","--failed","sample","TikTok")
        self.run_script("browser_state.py","begin","sample","TikTok")

    def test_optional_api_and_manual_routes(self):
        self.job["accounts"][0]["delivery"]="woopsocial"
        self.job["accounts"][0]["socialAccountId"]="fixture-social-account-001"
        self.job["accounts"][1]["delivery"]="manual"
        self.save()
        self.run_script("plan.py")
        req=json.loads((self.dir/"requests"/"sample.json").read_text())
        self.assertEqual(len(req["socialAccounts"]),1)
        self.run_script("plan.py","--posted","requests/sample.json","fixture-post-001")
        self.run_script("plan.py","--posted-by-hand","sample","TikTok")
        self.run_script("plan.py")
        self.assertFalse((self.dir/"requests"/"sample.json").exists())

    def test_duplicate_destination_and_invalid_route(self):
        self.job["accounts"].append(dict(self.job["accounts"][0], name="Another reel"))
        self.save()
        self.run_script("plan.py",ok=False)
        self.job["accounts"].pop()
        self.job["accounts"][0]["socialAccountId"]="fixture-id"
        self.save()
        self.run_script("plan.py",ok=False)

if __name__ == "__main__":
    unittest.main(verbosity=2)
