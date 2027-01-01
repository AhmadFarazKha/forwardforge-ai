import pathlib
import tempfile
import unittest

from forwardforge.validated_replay import (
    ValidatedReplay, fingerprint, validated_replay_drill)


def _steps():
    return [
        {"step_id": "t1", "kind": "tool", "tool": "read_file"},
        {"step_id": "m1", "kind": "model",
         "request_fingerprint": fingerprint("req-1")},
        {"step_id": "m2", "kind": "model",
         "request_fingerprint": fingerprint("req-2")},
    ]


class ValidatedReplayTests(unittest.TestCase):
    def test_drill_passes(self):
        self.assertTrue(validated_replay_drill()["passed"])

    def test_full_reuse_when_inputs_identical(self):
        plan = ValidatedReplay().plan_merge(
            "b1", "h1", _steps(),
            {"m1": fingerprint("req-1"), "m2": fingerprint("req-2")})
        self.assertEqual(plan["model_calls_reused"], 2)
        self.assertEqual(plan["model_reuse_rate"], 1.0)
        self.assertTrue(plan["publishable"])
        self.assertIsNone(plan["diverged_at"])

    def test_divergence_blocks_later_reuse(self):
        # m2 matches again, but history diverged at m1: no revival.
        plan = ValidatedReplay().plan_merge(
            "b1", "h1", _steps(),
            {"m1": fingerprint("changed"),
             "m2": fingerprint("req-2")})
        self.assertEqual(plan["diverged_at"], "m1")
        self.assertEqual(plan["model_calls_reused"], 0)
        self.assertEqual(plan["model_calls_fresh"], 2)

    def test_missing_rebuilt_fingerprint_fails_closed(self):
        plan = ValidatedReplay().plan_merge("b1", "h1", _steps(), {})
        self.assertEqual(plan["model_calls_reused"], 0)
        self.assertEqual(plan["model_calls_fresh"], 2)

    def test_external_effect_tool_blocks_publish(self):
        steps = _steps() + [{"step_id": "t9", "kind": "tool",
                             "tool": "make_payment"}]
        plan = ValidatedReplay().plan_merge(
            "b1", "h1", steps,
            {"m1": fingerprint("req-1"), "m2": fingerprint("req-2")})
        self.assertFalse(plan["publishable"])
        self.assertEqual(plan["blocked_external_effects"], ["t9"])

    def test_explicit_external_flag_blocks_unknown_tool(self):
        steps = [{"step_id": "t1", "kind": "tool", "tool": "custom",
                  "external_effect": True}]
        plan = ValidatedReplay().plan_merge("b1", "h1", steps)
        self.assertFalse(plan["publishable"])

    def test_duplicate_step_ids_refused(self):
        steps = _steps() + [_steps()[0]]
        plan = ValidatedReplay().plan_merge("b1", "h1", steps)
        self.assertFalse(plan["publishable"])
        self.assertEqual(plan["error"],
                         "duplicate_or_missing_step_id")

    def test_unknown_kind_refused(self):
        plan = ValidatedReplay().plan_merge(
            "b1", "h1", [{"step_id": "x", "kind": "magic"}])
        self.assertEqual(plan["error"], "unknown_step_kind")

    def test_branch_and_head_required(self):
        plan = ValidatedReplay().plan_merge("", "h1", _steps())
        self.assertEqual(plan["error"], "branch_and_head_required")

    def test_early_invalidation(self):
        stale = ValidatedReplay.early_invalidation(
            ["a.txt", "b.txt"], ["b.txt"])
        self.assertTrue(stale["stale"])
        self.assertEqual(stale["clashing_reads"], ["b.txt"])
        ok = ValidatedReplay.early_invalidation(["a.txt"], ["c.txt"])
        self.assertFalse(ok["stale"])

    def test_fingerprint_canonical_dict_order(self):
        self.assertEqual(fingerprint({"a": 1, "b": 2}),
                         fingerprint({"b": 2, "a": 1}))
        self.assertNotEqual(fingerprint({"a": 1}),
                            fingerprint({"a": 2}))

    def test_persistence_and_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "replay.json"
            vr = ValidatedReplay(path)
            vr.plan_merge("b1", "h1", _steps(),
                          {"m1": fingerprint("req-1"),
                           "m2": fingerprint("req-2")})
            audit = ValidatedReplay(path).audit()
            self.assertEqual(audit["plans"], 1)
            self.assertEqual(audit["model_calls_reused"], 2)
            self.assertIn("summary_ur", audit)


if __name__ == "__main__":
    unittest.main()
