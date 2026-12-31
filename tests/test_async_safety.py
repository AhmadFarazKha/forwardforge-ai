import pathlib
import tempfile
import unittest

from forwardforge.async_safety import AsyncSafety, async_safety_drill


class AsyncSafetyTests(unittest.TestCase):
    def setUp(self):
        self.gate = AsyncSafety()
        self.gate.begin_task("t1")

    def test_drill_passes(self):
        self.assertTrue(async_safety_drill()["passed"])

    def test_cancel_revokes_cap_and_blocks_execution(self):
        self.gate.propose_call("t1", "c1", "write_file", {"path": "a"})
        cap = self.gate.approve_call("t1", "c1")["cap"]
        out = self.gate.cancel_task("t1")
        self.assertEqual(out["cancellation_markers"], ["c1"])
        self.assertEqual(out["caps_revoked"], 1)
        redeem = self.gate.redeem_cap(cap, "write_file", {"path": "a"})
        self.assertFalse(redeem["execute"])

    def test_late_result_dropped_not_in_history(self):
        self.gate.propose_call("t1", "c1", "shell", {"cmd": "ls"})
        self.gate.cancel_task("t1")
        late = self.gate.settle_call("t1", "c1", "output", epoch=1)
        self.assertTrue(late["dropped"])
        hist = self.gate.history("t1")
        self.assertEqual(hist[0]["status"], "cancelled")
        self.assertIn("cancellation marker", hist[0]["result"])
        self.assertEqual(self.gate.audit()["dropped_late_results"], 1)

    def test_approved_bytes_execute_exactly_once(self):
        self.gate.propose_call("t1", "c1", "send_mail",
                               {"to": "a@example.com"})
        cap = self.gate.approve_call("t1", "c1")["cap"]
        altered = self.gate.redeem_cap(cap, "send_mail",
                                       {"to": "b@example.com"})
        self.assertFalse(altered["execute"])
        self.assertEqual(altered["reason"], "arguments_altered")
        ok = self.gate.redeem_cap(cap, "send_mail",
                                  {"to": "a@example.com"})
        self.assertTrue(ok["execute"])
        replay = self.gate.redeem_cap(cap, "send_mail",
                                      {"to": "a@example.com"})
        self.assertFalse(replay["execute"])
        self.assertEqual(replay["reason"], "cap_replay")

    def test_steer_kills_inflight_but_task_stays_live(self):
        self.gate.propose_call("t1", "c1", "shell", {"cmd": "old"})
        cap = self.gate.approve_call("t1", "c1")["cap"]
        out = self.gate.steer_task("t1")
        self.assertEqual(out["state"], "live")
        self.assertFalse(
            self.gate.redeem_cap(cap, "shell", {"cmd": "old"})["execute"])
        self.gate.propose_call("t1", "c2", "shell", {"cmd": "new"})
        cap2 = self.gate.approve_call("t1", "c2")["cap"]
        self.assertTrue(
            self.gate.redeem_cap(cap2, "shell", {"cmd": "new"})["execute"])

    def test_duplicate_call_id_and_duplicate_settle_refused(self):
        self.gate.propose_call("t1", "c1", "shell", {})
        dup = self.gate.propose_call("t1", "c1", "shell", {})
        self.assertIsNone(dup["proposed"])
        self.assertTrue(self.gate.settle_call("t1", "c1", "ok")["paired"])
        again = self.gate.settle_call("t1", "c1", "ok")
        self.assertFalse(again["paired"])
        self.assertEqual(again["reason"], "already_paired")

    def test_cancelled_task_refuses_new_calls_until_resume(self):
        self.gate.cancel_task("t1")
        refused = self.gate.propose_call("t1", "c9", "shell", {})
        self.assertIsNone(refused["proposed"])
        self.gate.resume_task("t1")
        ok = self.gate.propose_call("t1", "c9", "shell", {})
        self.assertEqual(ok["proposed"], "c9")
        self.assertGreater(ok["epoch"], 2)

    def test_unknown_cap_and_unknown_call_fail_closed(self):
        self.assertFalse(
            self.gate.redeem_cap("nope", "shell", {})["execute"])
        self.assertFalse(
            self.gate.settle_call("t1", "ghost", "x")["paired"])
        self.assertIsNone(
            self.gate.approve_call("t1", "ghost")["cap"])

    def test_persistence_roundtrip_keeps_fence(self):
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / "async.json"
            gate = AsyncSafety(path)
            gate.begin_task("t1")
            gate.propose_call("t1", "c1", "write_file", {"path": "a"})
            cap = gate.approve_call("t1", "c1")["cap"]
            gate.cancel_task("t1")
            reloaded = AsyncSafety(path)
            self.assertFalse(reloaded.redeem_cap(
                cap, "write_file", {"path": "a"})["execute"])
            self.assertTrue(reloaded.audit()["invariant_holds"])

    def test_audit_invariant_and_urdu_reasons(self):
        self.gate.propose_call("t1", "c1", "shell", {})
        self.gate.cancel_task("t1")
        audit = self.gate.audit()
        self.assertTrue(audit["invariant_holds"])
        self.assertEqual(audit["calls_by_status"]["cancelled"], 1)
        late = self.gate.settle_call("t1", "c1", "x", epoch=1)
        self.assertIn("پھینک", late["summary_ur"])


if __name__ == "__main__":
    unittest.main()
