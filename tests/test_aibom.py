import hashlib
import unittest

from forwardforge.aibom import (aibom_drill, build_aibom,
                                default_inventory, reconcile)

D = lambda s: hashlib.sha256(s.encode()).hexdigest()
ITEMS = [
    {"kind": "model", "name": "m", "version": "1", "license": "MIT",
     "supplier": "S", "sha256": D("m"), "depends_on": ["lib"]},
    {"kind": "library", "name": "lib", "version": "2",
     "license": "MIT", "supplier": "S", "sha256": D("lib")},
]


class TestAibom(unittest.TestCase):
    def test_drill_passes(self):
        self.assertTrue(aibom_drill()["passed"])

    def test_export_shape_and_dependency_refs(self):
        out = build_aibom(ITEMS)
        self.assertTrue(out["ok"] and out["complete"])
        deps = {d["ref"]: d["dependsOn"]
                for d in out["document"]["dependencies"]}
        self.assertEqual(deps["ff:model:m"], ["ff:library:lib"])

    def test_gap_for_incomplete_item(self):
        out = build_aibom([{"kind": "dataset", "name": "d"}])
        self.assertFalse(out["complete"])
        self.assertEqual(out["gaps"][0]["missing"],
                         ["version", "license", "supplier", "sha256"])

    def test_bad_hash_and_unknown_kind_refused(self):
        self.assertFalse(build_aibom(
            [{"kind": "model", "name": "x", "sha256": "zz"}])["ok"])
        self.assertFalse(build_aibom(
            [{"kind": "alien", "name": "x"}])["ok"])

    def test_reconcile_exact_and_drift(self):
        pins = {"m": {"version": "1", "sha256": D("m")},
                "lib": {"version": "2", "sha256": D("lib")}}
        self.assertTrue(reconcile(ITEMS, pins)["reconciled"])
        pins["m"]["version"] = "9"
        out = reconcile(ITEMS, pins)
        self.assertFalse(out["reconciled"])
        self.assertEqual(out["version_drift"], ["m"])

    def test_default_inventory_builds(self):
        out = build_aibom(default_inventory())
        self.assertTrue(out["ok"])
        self.assertEqual(out["service_count"], 1)


if __name__ == "__main__":
    unittest.main()
