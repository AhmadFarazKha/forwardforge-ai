import tempfile, pathlib, unittest
from forwardforge.artifact_pins import (ArtifactPins, artifact_drill,
                                        is_exact_version, lint_declaration)
from forwardforge.registry import ToolRegistry

GOOD, BAD = "a" * 64, "b" * 64


class TestArtifactPins(unittest.TestCase):
    def test_approve_and_verify_ok(self):
        p = ArtifactPins()
        p.approve("notes-mcp", "0.18.0", "sha256:" + GOOD)
        self.assertTrue(p.verify("notes-mcp", "0.18.0", GOOD)["ok"])

    def test_same_version_different_digest_blocked(self):
        p = ArtifactPins(); p.approve("s", "1.4.2", GOOD)
        v = p.verify("s", "1.4.2", BAD)
        self.assertEqual(v["state"], "digest_changed_same_version")
        self.assertFalse(v["ok"])

    def test_version_change_and_unapproved(self):
        p = ArtifactPins(); p.approve("s", "1.4.2", GOOD)
        self.assertEqual(p.verify("s", "1.4.3", GOOD)["state"],
                         "version_changed")
        self.assertEqual(p.verify("other", "1.0.0", GOOD)["state"],
                         "unapproved")

    def test_mutable_refs_refused(self):
        p = ArtifactPins()
        for v in ("latest", "*", ">=1.0", "^1.2.3", "main", ""):
            with self.assertRaises(ValueError):
                p.approve("s", v, GOOD)
        with self.assertRaises(ValueError):
            p.approve("s", "1.0.0", "not-a-digest")
        self.assertTrue(is_exact_version("v0.18.1"))
        self.assertFalse(is_exact_version("~1.2"))

    def test_lint_declaration(self):
        self.assertFalse(lint_declaration("npx -y @scope/server")["ok"])
        self.assertTrue(lint_declaration("npx -y @scope/server@1.4.2")["ok"])
        self.assertFalse(lint_declaration("docker run img:latest")["ok"])
        self.assertTrue(lint_declaration(
            f"docker run img@sha256:{GOOD}")["ok"])
        self.assertFalse(lint_declaration("pip install requests")["ok"])
        self.assertFalse(lint_declaration(
            {"version": "latest", "digest": GOOD})["ok"])

    def test_registry_gate_and_persistence(self):
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / "pins.json"
            p = ArtifactPins(path); p.approve("s", "1.0.0", GOOD)
            reg = ToolRegistry(artifact_pins=ArtifactPins(path))
            reg.register("t", "T", handler=lambda: 1,
                         artifact={"name": "s", "version": "1.0.0",
                                   "digest": BAD})
            self.assertEqual(reg.call("t")["status"],
                             "blocked_artifact_gate")
            reg.register("local", "Local", handler=lambda: 2)
            self.assertEqual(reg.call("local")["status"], "ok")

    def test_drill(self):
        d = artifact_drill()
        self.assertTrue(d["passed"], d)
        self.assertIn("summary_ur", d)


if __name__ == "__main__":
    unittest.main()
