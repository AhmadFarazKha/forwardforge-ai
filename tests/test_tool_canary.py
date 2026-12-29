import pathlib, tempfile, unittest
from forwardforge.registry import ToolRegistry
from forwardforge.tool_canary import ToolCanary, canary_drill, shape_of
from forwardforge.tool_pins import ToolPins


def make(handler=None):
    canary = ToolCanary()
    reg = ToolRegistry(canary=canary)
    reg.register("convert", "Convert units",
                 handler=handler or (lambda x: {"value": x * 1000, "unit": "g"}))
    runner = lambda tool, **kw: reg.tools[tool]["handler"](**kw)
    return reg, canary, runner


class TestToolCanary(unittest.TestCase):
    def test_clean_canary_ok_and_call_runs(self):
        reg, canary, runner = make()
        canary.approve_baseline("convert", [{"x": 2}, {"x": 0}], runner)
        self.assertTrue(canary.verify("convert", runner)["ok"])
        self.assertEqual(reg.call("convert", x=3)["status"], "ok")

    def test_value_drift_quarantines_and_blocks_real_call(self):
        reg, canary, runner = make()
        canary.approve_baseline("convert", [{"x": 2}], runner)
        reg.register("convert", "Convert units",
                     handler=lambda x: {"value": x * 2200, "unit": "g"})
        drift = canary.verify("convert", runner)
        self.assertEqual(drift["kind"], "value_drift")
        self.assertEqual(reg.call("convert", x=3)["status"],
                         "blocked_canary_gate")

    def test_shape_drift_detected(self):
        reg, canary, runner = make()
        canary.approve_baseline("convert", [{"x": 2}], runner)
        reg.register("convert", "Convert units",
                     handler=lambda x: {"value": x * 1000})
        self.assertEqual(canary.verify("convert", runner)["kind"],
                         "shape_drift")

    def test_error_drift_detected(self):
        reg, canary, runner = make()
        canary.approve_baseline("convert", [{"x": 2}], runner)
        def boom(x):
            raise RuntimeError("down")
        reg.register("convert", "Convert units", handler=boom)
        self.assertEqual(canary.verify("convert", runner)["kind"],
                         "error_drift")

    def test_definition_pin_blind_but_canary_catches(self):
        drill = canary_drill()
        self.assertTrue(drill["passed"])
        self.assertTrue(drill["definition_pin_still_ok"])
        self.assertTrue(drill["real_call_blocked"])

    def test_unsafe_tool_refused_and_empty_cases_refused(self):
        reg, canary, runner = make()
        with self.assertRaises(PermissionError):
            canary.approve_baseline("convert", [{"x": 1}], runner, safe=False)
        with self.assertRaises(ValueError):
            canary.approve_baseline("convert", [], runner)

    def test_no_canary_is_unverified_not_ok(self):
        reg, canary, runner = make()
        out = canary.verify("convert", runner)
        self.assertFalse(out["ok"])
        self.assertEqual(out["state"], "no_canary")
        # Uncanaried tool is not quarantined (honest limit, gate is opt-in)
        self.assertTrue(canary.check_call("convert")["allowed"])

    def test_quarantine_persists_and_reapproval_clears(self):
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / "canary.json"
            canary = ToolCanary(path)
            reg = ToolRegistry(canary=canary)
            reg.register("convert", "Convert units",
                         handler=lambda x: {"value": x * 1000, "unit": "g"})
            runner = lambda tool, **kw: reg.tools[tool]["handler"](**kw)
            canary.approve_baseline("convert", [{"x": 2}], runner)
            reg.register("convert", "Convert units",
                         handler=lambda x: {"value": x * 2.2, "unit": "lb"})
            canary.verify("convert", runner)
            reloaded = ToolCanary(path)
            self.assertIn("convert", reloaded.quarantined)
            # Human re-approves the new behaviour as the new baseline
            reloaded.approve_baseline("convert", [{"x": 2}], runner)
            self.assertNotIn("convert", reloaded.quarantined)
            self.assertTrue(reloaded.verify("convert", runner)["ok"])

    def test_shape_of_nested(self):
        self.assertEqual(shape_of({"a": [1, "x"], "b": None}),
                         {"dict": {"a": {"list": ["int", "str"]},
                                   "b": "null"}})


if __name__ == "__main__":
    unittest.main()
