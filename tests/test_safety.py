import os, pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from forwardforge.safety import (BudgetGuard, BudgetExceeded, LoopDetector,
                                 safe_join, redact, paid_allowed, TEMPLATES)
from forwardforge.providers import chat_with_fallback
from forwardforge.benchmark import run_benchmark

class Safety(unittest.TestCase):
    def test_budget_hard_stop(self):
        b = BudgetGuard(max_steps=2, max_cost_usd=0.0)
        b.charge(); b.charge()
        with self.assertRaises(BudgetExceeded): b.charge()
        with self.assertRaises(BudgetExceeded):
            BudgetGuard(max_cost_usd=0.0).charge(cost_usd=0.01)
    def test_loop_detector(self):
        d = LoopDetector(max_repeats=2); d.check("x"); d.check("x")
        with self.assertRaises(BudgetExceeded): d.check("x")
    def test_sandbox_escape_blocked(self):
        with tempfile.TemporaryDirectory() as ws:
            self.assertTrue(str(safe_join(ws, "a/b.txt")).startswith(ws))
            with self.assertRaises(PermissionError): safe_join(ws, "../evil.txt")
            with self.assertRaises(PermissionError): safe_join(ws, "/etc/passwd")
    def test_secret_redaction(self):
        out = redact("key sk-abcdefgh12345678 api_key=supersecret Bearer abcdefgh1234")
        self.assertNotIn("supersecret", out); self.assertNotIn("abcdefgh12345678", out)
        self.assertIn("[REDACTED]", out)
    def test_free_mode_never_calls_paid(self):
        env = {"FORWARDFORGE_FREE": "1", "OPENAI_API_KEY": "sk-test"}
        self.assertFalse(paid_allowed("openai", env=env))
        def boom(*a, **k): raise AssertionError("paid API called in free mode!")
        r = chat_with_fallback("hi", provider="openai", env=env, http_post=boom)
        self.assertEqual(r.provider, "local"); self.assertIn("FREE MODE", r.note)
        env2 = {"FORWARDFORGE_FREE": "0", "OPENAI_API_KEY": "sk-test"}
        self.assertTrue(paid_allowed("openai", env=env2))
    def test_templates_for_common_people(self):
        self.assertTrue({"clinic","shop","school","freelancer"} <= set(TEMPLATES))
    def test_benchmark_free_no_network(self):
        r = run_benchmark()
        self.assertEqual(r["cost_usd"], 0.0); self.assertEqual(r["network_calls"], 0)
        self.assertEqual(r["run_status"], "completed")
        self.assertEqual(r["tasks_done"], r["tasks_total"])
if __name__ == "__main__": unittest.main()
