import unittest
from forwardforge.requirements import RequirementLedger

class TestRequirementLedger(unittest.TestCase):
    def test_all_met_label(self):
        led = RequirementLedger()
        led.add("clinic appointment reminder", terms=["appointment", "reminder"])
        out = led.check("Appointment reminder page is ready")
        self.assertEqual(out["honest_label"], "all_requirements_met")
        self.assertEqual(out["met"], 1)

    def test_missing_never_labelled_met(self):
        led = RequirementLedger()
        led.add("urdu language switcher", terms=["urdu", "switcher"])
        out = led.check("english only page")
        self.assertEqual(out["honest_label"], "requirements_missing")
        self.assertEqual(out["missing"], ["R1"])

    def test_regression_disclosed_by_name(self):
        led = RequirementLedger()
        led.add("offline mode", terms=["offline"])
        led.add("dark theme toggle", terms=["dark", "toggle"])
        first = led.check("offline mode with dark toggle")
        self.assertEqual(first["regressions"], [])
        # user changes brief; new build drops the earlier feature
        second = led.check("dark toggle only, redesigned")
        self.assertEqual(second["regressions"], ["R1"])
        self.assertIn("REGRESSION", second["summary_en"])
        self.assertIn("R1", second["summary_ur"])

    def test_retracted_not_counted(self):
        led = RequirementLedger()
        rid = led.add("sms alerts", terms=["sms"])
        led.retract(rid, reason="user withdrew it")
        out = led.check("nothing here")
        self.assertEqual(out["honest_label"], "no_active_requirements")
        self.assertEqual(out["active"], 0)

    def test_revise_must_reprove_itself(self):
        led = RequirementLedger()
        rid = led.add("email report", terms=["email"])
        self.assertEqual(led.check("email report")["met"], 1)
        led.revise(rid, "whatsapp report", terms=["whatsapp"])
        out = led.check("email report")
        self.assertEqual(out["honest_label"], "requirements_missing")
        self.assertEqual(out["regressions"], [])  # revised, not a regression

    def test_auto_terms_and_persistence(self):
        led = RequirementLedger()
        led.add("Build a pharmacy stock tracker")
        led.check("pharmacy stock tracker v1")
        restored = RequirementLedger.from_json(led.to_json())
        out = restored.check("pharmacy page only")
        self.assertEqual(out["regressions"], ["R1"])  # memory survives reload

    def test_dict_evidence(self):
        led = RequirementLedger()
        led.add("fee receipt", terms=["receipt"])
        out = led.check({"index.html": "<p>fee receipt</p>", "app.py": "x=1"})
        self.assertEqual(out["met"], 1)

if __name__ == "__main__":
    unittest.main()
