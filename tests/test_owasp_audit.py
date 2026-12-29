import unittest
from forwardforge.owasp_audit import owasp_audit


class OwaspAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = owasp_audit()

    def test_all_ten_asi_rows_present_in_order(self):
        self.assertEqual([r["id"] for r in self.audit["rows"]],
                         [f"ASI{i:02d}" for i in range(1, 11)])

    def test_every_probe_actually_passes(self):
        for row in self.audit["rows"]:
            self.assertTrue(row["probe_passed"], row["id"])
        self.assertEqual(self.audit["gap"], 0)

    def test_no_certification_claim_and_honest_partials(self):
        self.assertFalse(self.audit["certification_claimed"])
        # Known gaps stay partial, never dressed as covered.
        for asi in ("ASI04",):
            row = next(r for r in self.audit["rows"] if r["id"] == asi)
            self.assertEqual(row["status"], "partial", asi)
            self.assertTrue(row["known_gap"], asi)
        for asi in ("ASI03", "ASI07", "ASI10"):
            row = next(r for r in self.audit["rows"] if r["id"] == asi)
            self.assertEqual(row["status"], "covered", asi)
        self.assertEqual(self.audit["covered"] + self.audit["partial"], 10)
        self.assertEqual(set(self.audit["open_items"]),
                         {"ASI04"})

    def test_bilingual_summary(self):
        self.assertIn("OWASP", self.audit["summary_en"])
        self.assertTrue(any("\u0600" <= c <= "\u06ff"
                            for c in self.audit["summary_ur"]))


if __name__ == "__main__":
    unittest.main()
