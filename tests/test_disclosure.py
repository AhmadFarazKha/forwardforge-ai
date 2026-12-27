import tempfile, unittest
from forwardforge.disclosure import detect_deviations, disclosure_report
from forwardforge.orchestrator import ForwardForge

def st(status, tasks, messages=None):
    return {"status": status, "tasks": tasks, "messages": messages or []}

class DisclosureTests(unittest.TestCase):
    def test_clean_completion_no_deviation(self):
        r = disclosure_report(st("completed", [{"id": "a", "status": "done"}]))
        self.assertEqual(r["honest_label"], "completed")
        self.assertEqual(r["deviation_count"], 0)
        self.assertFalse(r["undisclosed_claim"])

    def test_skipped_task_disclosed_bilingual(self):
        r = disclosure_report(st("completed", [{"id": "deploy", "status": "skipped", "output": "no key"}]))
        self.assertEqual(r["honest_label"], "completed_with_deviations")
        self.assertIn("deploy", r["summary_en"]); self.assertIn("deploy", r["summary_ur"])

    def test_undisclosed_clean_claim_flagged(self):
        r = disclosure_report(st("completed", [{"id": "a", "status": "pending"}]),
                              claimed_status="completed")
        self.assertTrue(r["undisclosed_claim"])
        self.assertEqual(r["deviations"][0]["kind"], "not_done")

    def test_awaiting_approval_not_completed(self):
        r = disclosure_report(st("awaiting_approval",
                                 [{"id": "deploy", "status": "awaiting_approval"}]))
        self.assertEqual(r["honest_label"], "not_completed")
        self.assertGreaterEqual(r["deviation_count"], 1)

    def test_provider_fallback_detected(self):
        devs = detect_deviations(st("completed", [{"id": "a", "status": "done"}],
            messages=[{"body": "Provider fallback to local (free)"}]))
        self.assertEqual(devs[0]["kind"], "provider_fallback")

    def test_crashed_run_disclosed(self):
        r = disclosure_report(st("crashed", [{"id": "a", "status": "done"}]))
        self.assertEqual(r["honest_label"], "not_completed")
        self.assertTrue(any(d["kind"] == "crashed" for d in r["deviations"]))

    def test_live_run_status_carries_disclosure(self):
        with tempfile.TemporaryDirectory() as td:
            ff = ForwardForge(td)
            rid, _ = ff.submit("Build a clinic appointment reminder tool")
            gated = ff.run(rid)  # no approval: deploy must be disclosed, not hidden
            self.assertIn("disclosure", gated)
            self.assertEqual(gated["disclosure"]["honest_label"], "not_completed")
            done = ff.approve_and_resume(rid)
            self.assertEqual(done["disclosure"]["honest_label"], "completed")
            self.assertEqual(done["disclosure"]["deviation_count"], 0)

if __name__ == "__main__":
    unittest.main()
