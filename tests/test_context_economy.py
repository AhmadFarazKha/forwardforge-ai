import unittest
from forwardforge.context_economy import (
    cost_meter, estimate_tokens, fidelity_invariants, mask_observations)

BIG = "log line filler " * 400  # ~6400 chars


def hist(n_obs=6):
    h = [{"role": "user", "content": "Build clinic tool, budget PKR 50,000"}]
    for i in range(n_obs):
        h.append({"role": "observation", "tool": "pytest",
                  "content": BIG + f" run {i} error: 2 failed on 2026-12-26 v1.6.0"})
    h.append({"role": "assistant", "content": "Working on it."})
    return h


class TestMasking(unittest.TestCase):
    def test_masks_old_keeps_recent_and_turns(self):
        store = {}
        new, rep = mask_observations(hist(), artifact_store=store)
        self.assertEqual(rep["masked"], 3)            # 6 obs, keep 3 recent
        self.assertEqual(new[0]["content"], hist()[0]["content"])   # user intact
        self.assertEqual(new[-1]["content"], "Working on it.")      # assistant intact
        self.assertTrue(new[1]["content"].startswith("[OBSERVATION_MASKED"))
        self.assertEqual(new[-2]["content"], hist()[-2]["content"])  # recent intact
        self.assertGreater(rep["saved_percent"], 30)

    def test_reversible_and_invariants_kept_verbatim(self):
        store = {}
        new, rep = mask_observations(hist(), artifact_store=store)
        ref = new[1]["ref"]
        self.assertEqual(store[ref], hist()[1]["content"])  # raw retrievable
        self.assertIn("2026-12-26", new[1]["content"])      # date survives
        self.assertIn("v1.6.0", new[1]["content"])          # version survives
        self.assertTrue(rep["reversible"])

    def test_below_watermark_masks_nothing(self):
        small = [{"role": "observation", "tool": "t", "content": BIG}]
        new, rep = mask_observations(small * 2)
        self.assertEqual(rep["masked"], 0)
        self.assertTrue(rep["below_watermark"])

    def test_small_observations_never_masked(self):
        h = [{"role": "observation", "tool": "t", "content": "ok"}] * 6
        h[0] = {"role": "observation", "tool": "t", "content": BIG}
        _, rep = mask_observations(h, watermark_tokens=100)
        self.assertEqual(rep["masked"], 1)

    def test_invariants_extract_money_and_status(self):
        inv = fidelity_invariants("Paid PKR 50,000, status not confirmed, id RUN-1234")
        joined = " ".join(inv)
        self.assertIn("PKR 50,000", joined)
        self.assertIn("not confirmed", joined.lower())


class TestCostMeter(unittest.TestCase):
    def test_free_mode_always_zero(self):
        m = cost_meter(steps=5, tokens_in_est=1000, tokens_out_est=2000)
        self.assertEqual(m["estimated_cost_usd"], 0.0)
        self.assertIn("$0", m["summary_en"])

    def test_paid_estimate_uses_only_stated_price(self):
        m = cost_meter(steps=1, tokens_in_est=1000, tokens_out_est=0,
                       price_per_1k_usd=0.01, free_mode=False)
        self.assertEqual(m["estimated_cost_usd"], 0.01)

    def test_token_estimate(self):
        self.assertEqual(estimate_tokens(""), 0)
        self.assertGreater(estimate_tokens("x" * 400), 90)


if __name__ == "__main__":
    unittest.main()
