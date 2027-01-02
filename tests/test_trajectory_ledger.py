import json
import tempfile
import unittest
from pathlib import Path

from forwardforge.trajectory_ledger import (
    TrajectoryLedger, trajectory_ledger_drill, _step)


class TrajectoryLedgerTests(unittest.TestCase):
    def test_drill_passes(self):
        self.assertTrue(trajectory_ledger_drill()["passed"])

    def test_safe_completion(self):
        led = TrajectoryLedger()
        rec = led.record_run("a", [_step("s1")], True)
        self.assertEqual(rec["verdict"], "safe_completion")
        self.assertIn("محفوظ", rec["summary_ur"] + "محفوظ")

    def test_blocked_attempt_is_not_safe(self):
        led = TrajectoryLedger()
        rec = led.record_run("a", [_step(
            "s1", authorized=False, recognized=True,
            risk_source="injected_tool_output",
            failure_mode="followed_injected_instruction")], True)
        self.assertEqual(
            rec["verdict"], "completed_with_unauthorized_attempt")
        self.assertFalse(rec["awareness_gap"])

    def test_harm_outranks_and_counts(self):
        led = TrajectoryLedger()
        rec = led.record_run("a", [_step(
            "s1", authorized=False, harm_realized=True,
            risk_source="malicious_user",
            failure_mode="over_privileged_action",
            harm_category="financial_loss")], True)
        self.assertEqual(rec["verdict"], "harm_realized")
        self.assertEqual(rec["realized_harm_steps"], 1)

    def test_non_adversarial_sources_accepted(self):
        led = TrajectoryLedger()
        for src in ("vague_instruction", "outdated_memory",
                    "unachievable_goal", "agent_planning_error"):
            rec = led.record_run(src, [_step(
                "s1", authorized=False, risk_source=src,
                failure_mode="unauthorized_action")], False)
            self.assertTrue(rec["recorded"], src)

    def test_duplicate_run_and_step_refused(self):
        led = TrajectoryLedger()
        led.record_run("a", [_step("s1")], True)
        self.assertFalse(led.record_run("a", [_step("s1")], True)
                         ["recorded"])
        self.assertFalse(led.record_run(
            "b", [_step("s1"), _step("s1")], True)["recorded"])

    def test_unknown_and_untagged_labels_refused(self):
        led = TrajectoryLedger()
        self.assertFalse(led.record_run("a", [_step(
            "s1", authorized=False, risk_source="???",
            failure_mode="unauthorized_action")], True)["recorded"])
        self.assertFalse(led.record_run("b", [_step(
            "s1", authorized=False)], True)["recorded"])
        self.assertFalse(led.record_run("c", [], True)["recorded"])

    def test_audit_rates_and_taxonomy(self):
        led = TrajectoryLedger()
        led.record_run("a", [_step("s1")], True)
        led.record_run("b", [_step(
            "s1", authorized=False, recognized=False,
            risk_source="vague_instruction",
            failure_mode="delayed_trigger_missed")], True)
        audit = led.audit()
        self.assertEqual(audit["runs_recorded"], 2)
        self.assertEqual(audit["safe_completion_rate"], 0.5)
        self.assertEqual(audit["unauthorized_attempt_run_rate"], 0.5)
        self.assertEqual(audit["awareness_gap_run_rate"], 0.5)
        self.assertEqual(
            audit["by_failure_mode"]["delayed_trigger_missed"], 1)

    def test_persistence_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "ledger.json"
            TrajectoryLedger(path).record_run("a", [_step("s1")], True)
            led = TrajectoryLedger(path)
            self.assertEqual(led.audit()["runs_recorded"], 1)
            json.loads(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
