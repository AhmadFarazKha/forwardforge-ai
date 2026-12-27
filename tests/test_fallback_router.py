"""Multi-API-key fallback chain: free first, switch on limit, paid last."""
import unittest
import urllib.error

from forwardforge.providers import chat_with_fallback, provider_status


def http_429(url, payload, headers=None):
    raise urllib.error.HTTPError(url, 429, "rate limit", {}, None)


class TestFallbackChain(unittest.TestCase):
    def test_switches_key_then_provider_on_429(self):
        calls = []

        def fake(url, payload, headers=None):
            calls.append((url, (headers or {}).get("Authorization", "")))
            if "groq" in url:
                raise urllib.error.HTTPError(url, 429, "rate limit", {}, None)
            return {"candidates": [{"content": {"parts": [{"text": "gemini-free reply"}]}}]}

        env = {"GROQ_FREE_API_KEYS": "groq-key-one,groq-key-two",
               "GEMINI_FREE_API_KEYS": "gemini-free-key"}
        r = chat_with_fallback("hi", provider="auto", env=env, http_post=fake)
        self.assertEqual(r.text, "gemini-free reply")
        self.assertEqual(r.provider, "gemini")
        statuses = [(a["provider"], a["key_index"], a["status"]) for a in r.attempts]
        self.assertEqual(statuses, [("groq", 0, "rate_limited"),
                                    ("groq", 1, "rate_limited"),
                                    ("gemini", 0, "ok")])
        self.assertIn("answered by gemini", r.note)
        # Key values never appear in the result/note/attempts.
        blob = r.text + r.note + str(r.attempts)
        for secret in ("groq-key-one", "groq-key-two", "gemini-free-key"):
            self.assertNotIn(secret, blob)

    def test_paid_never_called_without_consent_then_local(self):
        def fake(url, payload, headers=None):
            raise AssertionError("paid endpoint must not be called")

        env = {"OPENAI_API_KEY": "paid-key"}
        r = chat_with_fallback("hi", provider="auto", env=env, http_post=fake)
        self.assertEqual(r.provider, "local")
        self.assertTrue(any(a["status"] == "skipped_no_paid_consent"
                            for a in r.attempts))

    def test_paid_last_after_free_exhausted_with_consent_and_cap(self):
        order = []

        def fake(url, payload, headers=None):
            order.append(url)
            if "groq" in url:
                raise urllib.error.HTTPError(url, 429, "quota exceeded", {}, None)
            return {"choices": [{"message": {"content": "paid reply"}}]}

        env = {"GROQ_FREE_API_KEYS": "free-key", "OPENAI_API_KEY": "paid-key",
               "FORWARDFORGE_ALLOW_PAID": "1", "FORWARDFORGE_PAID_MAX_CALLS": "1"}
        r = chat_with_fallback("hi", provider="auto", env=env, http_post=fake)
        self.assertEqual(r.text, "paid reply")
        self.assertLess(order[0].find("groq"), 30)  # free tried first
        self.assertIn("openai", order[-1])

    def test_no_keys_local_answers(self):
        r = chat_with_fallback("salam", provider="auto", env={}, http_post=http_429)
        self.assertEqual(r.provider, "local")
        self.assertIn("answered by local", r.note)

    def test_status_reports_pool_sizes_not_values(self):
        env = {"GROQ_FREE_API_KEYS": "a-key,b-key", "OPENAI_API_KEY": "paid-key"}
        st = {p["provider"]: p for p in provider_status(env=env)}
        self.assertEqual(st["groq"]["keys_configured"], 2)
        self.assertEqual(st["groq"]["tier"], "free")
        self.assertEqual(st["openai"]["tier"], "paid")
        self.assertNotIn("a-key", str(st))
        self.assertNotIn("paid-key", str(st))


if __name__ == "__main__":
    unittest.main()
