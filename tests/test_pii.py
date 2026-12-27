"""PII shield: personal data masked before stream/save/export (v1.2.0)."""
import tempfile, unittest
from forwardforge.safety import redact, redact_pii, pii_scan
from forwardforge.orchestrator import ForwardForge

SAMPLE = ("Call 0300-1234567 or +92 321 7654321, mail patient@example.com, "
          "CNIC 35202-1234567-1, card 4242 4242 4242 4242, "
          "IBAN PK36SCBL0000001123456702")

class TestPiiShield(unittest.TestCase):
    def test_all_types_masked_no_raw_values(self):
        out = redact(SAMPLE)
        for raw in ("0300-1234567", "7654321", "patient@example.com",
                    "35202-1234567-1", "4242", "PK36SCBL"):
            self.assertNotIn(raw, out)
        for tag in ("[PHONE]", "[EMAIL]", "[CNIC]", "[CARD]", "[IBAN]"):
            self.assertIn(tag, out)

    def test_scan_counts_without_values(self):
        scan = pii_scan(SAMPLE)
        self.assertEqual(scan["total"], 6)
        self.assertEqual(scan["by_type"]["phone"], 2)
        self.assertNotIn("example.com", str(scan))
        self.assertIn("چھپا", scan["summary_ur"])

    def test_no_false_positives_on_normal_text(self):
        text = "Version 1.2.0, 79 tests, budget $0, 25 Dec 2026, run 42 done"
        self.assertEqual(redact_pii(text), text)
        self.assertEqual(pii_scan(text)["total"], 0)

    def test_non_luhn_number_not_masked_as_card(self):
        self.assertIn("1234 5678 9012 3456",
                      redact_pii("order 1234 5678 9012 3456"))

    def test_secrets_still_redacted(self):
        self.assertIn("[REDACTED]", redact("api_key=abc123secret"))

    def test_status_masks_task_and_reports_counts(self):
        with tempfile.TemporaryDirectory() as td:
            ff = ForwardForge(td)
            rid, _ = ff.submit("Build clinic reminder, call 0300-1234567")
            st = ff.status(rid)
            self.assertNotIn("0300-1234567", st["task"])
            self.assertIn("[PHONE]", st["task"])
            self.assertGreaterEqual(st["privacy"]["total"], 1)

if __name__ == "__main__":
    unittest.main()
