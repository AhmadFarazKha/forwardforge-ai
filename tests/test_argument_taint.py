import unittest

from forwardforge.argument_taint import (ArgumentTaintGate, TaintedValue,
                                         argument_taint_drill,
                                         default_argument_policy,
                                         value_digest)
from forwardforge.registry import ToolRegistry


class TestArgumentTaint(unittest.TestCase):
    def setUp(self):
        self.gate = default_argument_policy()
        self.reg = ToolRegistry(argument_taint=self.gate)
        self.sent = []
        self.reg.register(
            "send_email", "mail",
            handler=lambda recipient, subject="": self.sent.append(recipient)
            or {"sent_to": recipient})

    def test_injected_recipient_blocked_handler_not_run(self):
        out = self.reg.call(
            "send_email",
            recipient=TaintedValue("evil@example.com", "untrusted", "web"))
        self.assertEqual(out["status"], "blocked_argument_taint_gate")
        self.assertEqual(self.sent, [])
        self.assertEqual(out["violations"][0]["argument"], "recipient")

    def test_trusted_and_derived_sensitive_args_pass(self):
        for label in ("trusted", "derived"):
            out = self.reg.call("send_email", recipient="a@example.com",
                                arg_taints={"recipient": label})
            self.assertEqual(out["status"], "ok", label)

    def test_unlabelled_sensitive_fails_closed(self):
        out = self.reg.call("send_email", recipient="a@example.com")
        self.assertEqual(out["status"], "blocked_argument_taint_gate")
        self.assertEqual(out["violations"][0]["taint"], "unlabelled")

    def test_unknown_label_treated_untrusted(self):
        out = self.reg.call("send_email", recipient="a@example.com",
                            arg_taints={"recipient": "probably-fine"})
        self.assertEqual(out["status"], "blocked_argument_taint_gate")

    def test_human_approval_bound_to_exact_value(self):
        self.gate.approve_value("send_email", "recipient", "a@example.com")
        ok = self.reg.call(
            "send_email",
            recipient=TaintedValue("a@example.com", "untrusted", "web"))
        self.assertEqual(ok["status"], "ok")
        other = self.reg.call(
            "send_email",
            recipient=TaintedValue("b@example.com", "untrusted", "web"))
        self.assertEqual(other["status"], "blocked_argument_taint_gate")
        self.assertNotEqual(
            value_digest("send_email", "recipient", "a@example.com"),
            value_digest("send_email", "recipient", "b@example.com"))

    def test_approval_does_not_wash_other_arguments(self):
        gate = ArgumentTaintGate(
            {"refund": {"side_effect": True,
                        "sensitive": ["customer_id", "amount"]}})
        gate.approve_value("refund", "amount", 500)
        verdict = gate.check(
            "refund",
            {"customer_id": TaintedValue("C-9", "untrusted", "email"),
             "amount": TaintedValue(500, "untrusted", "email")})
        self.assertFalse(verdict["allowed"])
        self.assertEqual([v["argument"] for v in verdict["violations"]],
                         ["customer_id"])

    def test_readonly_and_nonsensitive_keep_utility(self):
        self.reg.register("web_search", "search",
                          handler=lambda query: {"q": query})
        out = self.reg.call(
            "web_search",
            query=TaintedValue("clinic hours", "untrusted", "web"))
        self.assertEqual(out["status"], "ok")
        self.assertEqual(out["taints_seen"]["query"], "untrusted")
        out = self.reg.call(
            "send_email", recipient="a@example.com",
            subject=TaintedValue("hello", "untrusted", "web"),
            arg_taints={"recipient": "trusted"})
        self.assertEqual(out["status"], "ok")
        self.assertEqual(self.sent, ["a@example.com"])  # unwrapped plain

    def test_nested_taint_joins_worst(self):
        verdict = self.gate.check(
            "send_email",
            {"recipient": {"list": [TaintedValue("x@example.com",
                                                 "untrusted")]}},
            {"recipient": "trusted"})
        self.assertFalse(verdict["allowed"])

    def test_no_gate_means_unchanged_behaviour(self):
        reg = ToolRegistry()
        reg.register("send_email", "mail",
                     handler=lambda recipient: recipient)
        self.assertEqual(reg.call("send_email",
                                  recipient="a@example.com")["status"],
                         "ok")

    def test_drill_and_report(self):
        self.assertTrue(argument_taint_drill()["passed"])
        report = default_argument_policy().report()
        self.assertIn("send_email", report["rules"])
        self.assertIn("honest_limit", report)


if __name__ == "__main__":
    unittest.main()
