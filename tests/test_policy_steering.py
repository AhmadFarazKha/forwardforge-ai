import unittest
from forwardforge.policy_steering import (PolicySteering, default_policy,
                                          policy_drill)
from forwardforge.registry import ToolRegistry


class TestPolicySteering(unittest.TestCase):
    def test_prerequisite_sequence_transitive_ordered(self):
        p = default_policy()
        v = p.check("issue_refund", {"customer_id": "C-7",
                                     "amount_pkr": 1000})
        self.assertFalse(v["allowed"])
        self.assertEqual(v["prerequisite_sequence"],
                         ["authenticate", "verify_order"])
        self.assertIn("Way forward", v["summary_en"])
        self.assertIn("summary_ur", v)

    def test_check_never_mutates(self):
        p = default_policy()
        p.check("authenticate", {"customer_id": "C-7"})
        self.assertEqual(p.trace, [])
        self.assertEqual(p.registers, {})

    def test_write_once_alternative_argument(self):
        p = default_policy()
        p.record("authenticate", {"customer_id": "C-7"})
        p.record("verify_order", {})
        v = p.check("issue_refund", {"customer_id": "C-9",
                                     "amount_pkr": 1000})
        self.assertFalse(v["allowed"])
        self.assertEqual(v["alternative_args"], {"customer_id": "C-7"})

    def test_limit_alternative_and_non_numeric(self):
        p = default_policy()
        p.record("authenticate", {"customer_id": "C-7"})
        p.record("verify_order", {})
        v = p.check("issue_refund", {"customer_id": "C-7",
                                     "amount_pkr": 90000})
        self.assertEqual(v["alternative_args"], {"amount_pkr": 50000})
        bad = p.check("issue_refund", {"customer_id": "C-7",
                                       "amount_pkr": "lots"})
        self.assertFalse(bad["allowed"])

    def test_forbid_after_is_impossible(self):
        p = default_policy()
        p.record("authenticate", {"customer_id": "C-7"})
        p.record("verify_order", {})
        p.record("cancel_transaction", {})
        v = p.check("issue_refund", {"customer_id": "C-7",
                                     "amount_pkr": 1000})
        self.assertFalse(v["allowed"])
        self.assertTrue(v["impossible"])

    def test_max_calls_and_record_refuses_blocked(self):
        p = default_policy()
        with self.assertRaises(PermissionError):
            p.record("issue_refund", {"customer_id": "C-7",
                                      "amount_pkr": 1000})
        self.assertEqual(p.trace, [])

    def test_cycle_and_invalid_rule_refused(self):
        with self.assertRaises(ValueError):
            PolicySteering([
                {"type": "prerequisite", "action": "a", "before": ["b"]},
                {"type": "prerequisite", "action": "b", "before": ["a"]}])
        with self.assertRaises(ValueError):
            PolicySteering([{"type": "nonsense", "action": "a"}])

    def test_registry_gate_commits_only_on_success(self):
        p = default_policy()
        reg = ToolRegistry(policy_steering=p)
        reg.register("authenticate", "Auth",
                     handler=lambda customer_id: {"ok": True})
        reg.register("issue_refund", "Refund",
                     handler=lambda customer_id, amount_pkr: {"ok": True})
        blocked = reg.call("issue_refund", customer_id="C-7",
                           amount_pkr=1000)
        self.assertEqual(blocked["status"], "blocked_policy_gate")
        self.assertEqual(blocked["feedback"]["prerequisite_sequence"],
                         ["authenticate", "verify_order"])
        self.assertEqual(p.trace, [])
        self.assertEqual(reg.call("authenticate",
                                  customer_id="C-7")["status"], "ok")
        self.assertEqual(p.trace, ["authenticate"])
        self.assertEqual(p.registers, {"customer": "C-7"})

    def test_drill(self):
        d = policy_drill()
        self.assertTrue(d["passed"], d)
        self.assertIn("summary_ur", d)


if __name__ == "__main__":
    unittest.main()
