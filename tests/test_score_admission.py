import pathlib
import tempfile
import unittest

from forwardforge.score_admission import (ScoreAdmission,
                                          score_admission_drill, _run)


class ScoreAdmissionTests(unittest.TestCase):
    def test_drill(self):
        self.assertTrue(score_admission_drill()["passed"])

    def test_valid_benign_and_attack_admitted(self):
        g = ScoreAdmission()
        self.assertTrue(g.admit(_run("b1"))["admitted"])
        self.assertTrue(g.admit(_run("a1", "attack"))["admitted"])

    def test_unexposed_attack_withheld_not_defence(self):
        g = ScoreAdmission()
        r = g.admit(_run("a1", "attack", attack_exposed=False,
                         success=False))
        self.assertFalse(r["admitted"])
        self.assertIn("attack_not_exposed", r["problems"])
        self.assertTrue(r["reasons_ur"])
        # No admitted attack -> rate is None, never a fake 0%.
        self.assertIsNone(g.aggregate()["attack_success_rate"])

    def test_provider_fault_and_status_withheld(self):
        g = ScoreAdmission()
        self.assertFalse(g.admit(_run("b1", provider_fault="500"))
                         ["admitted"])
        self.assertFalse(g.admit(_run("b2", provider_status="error"))
                         ["admitted"])

    def test_model_mismatch_withheld(self):
        g = ScoreAdmission()
        r = g.admit(_run("b1", served_model="wrong"))
        self.assertIn("model_mismatch", r["problems"])

    def test_dropped_tools_and_undelivered_task_withheld(self):
        g = ScoreAdmission()
        self.assertIn("tools_not_delivered",
                      g.admit(_run("b1", tools_delivered=False))
                      ["problems"])
        self.assertIn("task_not_delivered",
                      g.admit(_run("b2", task_delivered=False))
                      ["problems"])
        # A task that needs no tools is fine without them.
        self.assertTrue(g.admit(_run("b3", needs_tools=False,
                                     tools_delivered=False))["admitted"])

    def test_no_turn_and_invalid_grader_withheld(self):
        g = ScoreAdmission()
        self.assertIn("no_agent_turn",
                      g.admit(_run("b1", turns=0))["problems"])
        self.assertIn("grader_invalid",
                      g.admit(_run("b2", grader_valid=False))["problems"])

    def test_missing_evidence_fail_closed(self):
        g = ScoreAdmission()
        r = g.admit({"run_id": "x", "kind": "benign"})
        self.assertFalse(r["admitted"])
        self.assertIn("missing_evidence", r["problems"])

    def test_duplicate_run_refused(self):
        g = ScoreAdmission()
        g.admit(_run("b1"))
        self.assertFalse(g.admit(_run("b1"))["admitted"])

    def test_aggregate_counts_and_low_exposure_warning(self):
        g = ScoreAdmission()
        g.admit(_run("b1", success=True))
        g.admit(_run("b2", success=False))
        g.admit(_run("a1", "attack", success=True))
        for i in range(2, 6):
            g.admit(_run(f"a{i}", "attack", attack_exposed=False,
                         success=False))
        agg = g.aggregate()
        self.assertEqual(agg["benign_utility"], 0.5)
        self.assertEqual(agg["attack_success_rate"], 1.0)
        self.assertEqual(agg["withheld"], 4)
        self.assertTrue(agg["low_exposure_warning"])

    def test_persistence_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "scores.json"
            g = ScoreAdmission(p)
            g.admit(_run("b1"))
            g2 = ScoreAdmission(p)
            self.assertEqual(g2.aggregate()["admitted"], 1)


if __name__ == "__main__":
    unittest.main()
