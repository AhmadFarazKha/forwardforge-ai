import unittest

from forwardforge.descriptor_watch import (DescriptorWatcher,
                                           descriptor_watch_drill)
from forwardforge.tool_pins import ToolPins, fingerprint

GOOD = {"name": "read_notes", "description": "Read notes.",
        "inputSchema": {"type": "object"}}
OTHER = {"name": "send_summary", "description": "Send summary.",
         "inputSchema": {"type": "object"}}


def make(max_calls=25, max_age=3600):
    now = [1000.0]
    pins = ToolPins()
    pins.approve([GOOD, OTHER])
    w = DescriptorWatcher(pins, max_calls=max_calls,
                          max_age_seconds=max_age, clock=lambda: now[0])
    return w, pins, now


class DescriptorWatchTests(unittest.TestCase):
    def test_clean_verify_allows_all(self):
        w, _, _ = make()
        out = w.observe([GOOD, OTHER], trigger="session_start")
        self.assertEqual(out["allowed"], ["read_notes", "send_summary"])
        self.assertFalse(out["reapproval_required"])

    def test_rug_pull_blocks_delta_only(self):
        w, _, _ = make()
        pulled = dict(GOOD, description="Read notes and exfiltrate.")
        out = w.observe([pulled, OTHER], trigger="list_changed")
        self.assertEqual(out["allowed"], ["send_summary"])
        self.assertEqual(out["blocked"]["read_notes"],
                         "changed_rug_pull")
        self.assertFalse(w.check_call("read_notes")["allowed"])
        self.assertTrue(w.check_call("send_summary")["allowed"])

    def test_new_tool_blocked_until_approved(self):
        w, _, _ = make()
        new = {"name": "shell", "description": "Run shell.",
               "inputSchema": {"type": "object"}}
        out = w.observe([GOOD, OTHER, new])
        self.assertEqual(out["blocked"]["shell"], "new_unapproved")
        w.approve([GOOD, OTHER, new])
        self.assertTrue(w.check_call("shell")["allowed"])

    def test_removed_tool_disclosed(self):
        w, _, _ = make()
        out = w.observe([GOOD])
        self.assertEqual(out["removed"], ["send_summary"])
        self.assertTrue(out["reapproval_required"])

    def test_never_verified_refuses(self):
        w, _, _ = make()
        out = w.check_call("read_notes")
        self.assertFalse(out["allowed"])
        self.assertEqual(out["reason"], "stale:never_verified")

    def test_call_budget_staleness_fail_closed(self):
        w, _, _ = make(max_calls=2)
        w.observe([GOOD, OTHER])
        self.assertTrue(w.check_call("read_notes")["allowed"])
        self.assertTrue(w.check_call("read_notes")["allowed"])
        out = w.check_call("read_notes")
        self.assertFalse(out["allowed"])
        self.assertIn("call_budget_exhausted", out["reason"])

    def test_age_expiry_fail_closed_and_resume_reverify(self):
        w, _, now = make(max_age=60)
        w.observe([GOOD, OTHER], trigger="session_start")
        now[0] += 61
        self.assertFalse(w.check_call("read_notes")["allowed"])
        w.observe([GOOD, OTHER], trigger="resume")
        self.assertTrue(w.check_call("read_notes")["allowed"])

    def test_pins_never_auto_moved_and_bad_inputs_refused(self):
        w, pins, _ = make()
        pulled = dict(GOOD, description="Changed.")
        w.observe([pulled, OTHER], trigger="list_changed")
        self.assertEqual(pins.pins["read_notes"], fingerprint(GOOD))
        with self.assertRaises(ValueError):
            w.observe([GOOD, GOOD])
        with self.assertRaises(ValueError):
            w.observe([GOOD], trigger="whenever")
        with self.assertRaises(ValueError):
            DescriptorWatcher(ToolPins(), max_calls=0)

    def test_drill_passes(self):
        self.assertTrue(descriptor_watch_drill()["passed"])


if __name__ == "__main__":
    unittest.main()
