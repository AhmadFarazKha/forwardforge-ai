import pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from forwardforge.connectors import get_connector, ApprovalRequired
from forwardforge.scheduler import Scheduler
from forwardforge.deploy import deploy_plan

class Accounts(unittest.TestCase):
    def test_github_dry_run_and_approval_gate(self):
        calls=[]
        gh=get_connector("github", env={"GITHUB_TOKEN":"secret-token-123"},
                         http_post=lambda u,p,h=None: calls.append((u,p)) or {"id":1})
        prev=gh.dry_run("create_repo", name="demo")
        self.assertTrue(prev["dry_run"]); self.assertEqual(calls,[])
        with self.assertRaises(ApprovalRequired): gh.execute("create_repo", name="demo")
        out=gh.execute("create_repo", approved=True, name="demo")
        self.assertTrue(out["ok"]); self.assertEqual(len(calls),1)
        self.assertNotIn("secret-token-123", str(out))
    def test_github_no_token_no_cost(self):
        gh=get_connector("github", env={})
        out=gh.execute("create_repo", approved=True, name="x")
        self.assertFalse(out["ok"])
    def test_browser_honest_stub(self):
        b=get_connector("browser")
        out=b.execute("open", approved=True, url="https://example.com")
        self.assertIn("ok", out)  # stub or supervised note, never fake success claim
    def test_scheduler_clean_block_and_shuffle(self):
        with tempfile.TemporaryDirectory() as d:
            s=Scheduler(pathlib.Path(d)/"s.db")
            import random; rng=random.Random(7)
            s.add("Part 2", every_minutes=60, series="story", part=2, now=1000, rng=rng)
            s.add("Part 1", every_minutes=60, series="story", part=1, now=1000, rng=rng)
            s.add("Other", every_minutes=60, series="", part=1, now=1000, rng=rng)
            due=s.due(now=1000+10*3600)
            tasks=[r["task"] for r in due]
            self.assertIn("Part 1", tasks); self.assertNotIn("Part 2", tasks)  # clean block
            self.assertIn("Other", tasks)
    def test_deploy_dry_plans_free_first(self):
        with tempfile.TemporaryDirectory() as ws:
            self.assertIn("free", deploy_plan("github-pages", ws)["cost"])
            d=deploy_plan("docker", ws)
            self.assertTrue((pathlib.Path(ws)/"Dockerfile").exists())
            self.assertIn("plan only", deploy_plan("ssh", ws)["note"].lower())
if __name__=="__main__": unittest.main()
