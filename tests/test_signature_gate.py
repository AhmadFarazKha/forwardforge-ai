import json
import pathlib
import subprocess
import tempfile
import unittest

from forwardforge.signature_gate import SignatureGate, signature_gate_drill

IDENT = ("https://github.com/example/tool/"
         ".github/workflows/release.yml@refs/heads/main")
ISSUER = "https://token.actions.githubusercontent.com"


class _Proc:
    def __init__(self, rc, out="Verified OK"):
        self.returncode, self.stdout, self.stderr = rc, out, ""


class SignatureGateTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        td = pathlib.Path(self.td.name)
        self.art = td / "tool.bin"
        self.art.write_bytes(b"tool-bytes-v1")
        self.bun = td / "tool.sigstore.json"
        self.bun.write_text(json.dumps({
            "verificationMaterial": {},
            "messageSignature": {"signature": "fake"}}),
            encoding="utf-8")
        self.root = td / "trusted_root.json"
        self.root.write_text("{}", encoding="utf-8")

    def tearDown(self):
        self.td.cleanup()

    def gate(self, runner=None, **kw):
        return SignatureGate(cosign_path="cosign",
                             runner=runner or (lambda a, t: _Proc(0)),
                             **kw)

    def test_drill_passes(self):
        self.assertTrue(signature_gate_drill()["passed"])

    def test_exact_identity_verified_and_argv(self):
        seen = {}
        def runner(argv, timeout):
            seen["argv"] = argv
            return _Proc(0)
        rec = self.gate(runner).verify_artifact(
            "c1", self.art, self.bun, IDENT, ISSUER, self.root)
        self.assertTrue(rec["verified"])
        self.assertEqual(seen["argv"][1], "verify-blob")
        self.assertIn(IDENT, seen["argv"])
        self.assertIn(ISSUER, seen["argv"])
        self.assertFalse(any("regexp" in a for a in seen["argv"]))
        self.assertIn("artifact", rec["hashes"])

    def test_cosign_absent_fail_closed(self):
        import forwardforge.signature_gate as sg
        gate = SignatureGate(cosign_path=None,
                             runner=lambda a, t: _Proc(0))
        orig = sg.shutil.which
        sg.shutil.which = lambda _n: None
        try:
            rec = gate.verify_artifact("c1", self.art, self.bun,
                                       IDENT, ISSUER, self.root)
        finally:
            sg.shutil.which = orig
        self.assertEqual(rec["status"], "unavailable")
        self.assertFalse(rec["verified"])

    def test_wildcard_and_missing_identity_refused(self):
        g = self.gate()
        self.assertFalse(g.verify_artifact(
            "c1", self.art, self.bun, "https://github.com/*",
            ISSUER, self.root)["verified"])
        self.assertFalse(g.verify_artifact(
            "c2", self.art, self.bun, "", ISSUER,
            self.root)["verified"])
        self.assertFalse(g.verify_artifact(
            "c3", self.art, self.bun, IDENT, "",
            self.root)["verified"])

    def test_non_https_issuer_refused(self):
        rec = self.gate().verify_artifact(
            "c1", self.art, self.bun, IDENT,
            "http://token.actions.githubusercontent.com", self.root)
        self.assertEqual(rec["reason"], "issuer_must_be_https")

    def test_missing_and_malformed_bundle_refused(self):
        g = self.gate()
        self.assertEqual(g.verify_artifact(
            "c1", self.art, self.bun.with_name("nope.json"),
            IDENT, ISSUER, self.root)["reason"], "missing_file")
        self.bun.write_text('{"hello": 1}', encoding="utf-8")
        self.assertEqual(g.verify_artifact(
            "c2", self.art, self.bun, IDENT, ISSUER,
            self.root)["reason"], "malformed_bundle")

    def test_cosign_refusal_and_timeout_rejected(self):
        rec = self.gate(lambda a, t: _Proc(1, "mismatch")
                        ).verify_artifact("c1", self.art, self.bun,
                                          IDENT, ISSUER, self.root)
        self.assertFalse(rec["verified"])
        def slow(argv, timeout):
            raise subprocess.TimeoutExpired(argv, timeout)
        rec2 = self.gate(slow).verify_artifact(
            "c2", self.art, self.bun, IDENT, ISSUER, self.root)
        self.assertEqual(rec2["reason"], "cosign_timeout")

    def test_tamper_during_verification_rejected(self):
        def tamper(argv, timeout):
            self.art.write_bytes(b"swapped")
            return _Proc(0)
        rec = self.gate(tamper).verify_artifact(
            "c1", self.art, self.bun, IDENT, ISSUER, self.root)
        self.assertEqual(rec["reason"],
                         "changed_during_verification")
        self.assertFalse(rec["verified"])

    def test_duplicate_check_id_and_ledger_persistence(self):
        ledger = pathlib.Path(self.td.name) / "sig.json"
        g = SignatureGate(path=ledger, cosign_path="cosign",
                          runner=lambda a, t: _Proc(0))
        self.assertTrue(g.verify_artifact(
            "c1", self.art, self.bun, IDENT, ISSUER,
            self.root)["verified"])
        self.assertFalse(g.verify_artifact(
            "c1", self.art, self.bun, IDENT, ISSUER,
            self.root)["verified"])
        reloaded = SignatureGate(path=ledger)
        self.assertEqual(reloaded.audit()["verified"], 1)
        self.assertEqual(reloaded.audit()["checks"], 1)


if __name__ == "__main__":
    unittest.main()
