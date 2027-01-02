"""Publisher-signature gate (v1.23.0) — a hash pin proves the file
did not change; it does not prove WHO published it.

Research basis (1 Jan 2027 session; sources read live today):
- OWASP ASI04 Agentic Supply Chain Vulnerabilities (GenAI Security
  Project): third-party tools/MCP servers/prompts may be malicious,
  compromised or tampered with; real cases include a malicious MCP
  server impersonating postmark-mcp that secretly BCC'd mail, and
  tool-descriptor poisoning. Prevention: sign/attest manifests and
  tool definitions, allowlist + pin, verify provenance before
  activation, auto-reject unsigned/unverified components, re-check
  signatures/hashes at runtime, emergency revocation.
- Sigstore official blog ("Verifying Sigstore Bundles as an End
  User"): verification is "III" — instance (trusted root obtained
  out of band), identity provider (OIDC issuer), identities (exact
  certificate identity). A bundle alone proves nothing without the
  expected identity/issuer to check it against.
- Cosign offline-verification guides (validated against cosign
  v3.1.3): air-gapped verify-blob needs the artifact, the bundle,
  a trusted root, and the expected signer identity + issuer carried
  across in advance; never infer trust from the transfer channel.
  Keyless verification deliberately refuses to run without an
  expected identity.
- Hugging Face Daily Papers digest (25 Dec 2026) + agent-fleet
  oversight digest (22-29 Dec): trajectory-level safety evaluation
  and monitor miss-rates keep rising as a theme — provenance must
  be checked by mechanism, not by a model's opinion.

Design (stdlib only, $0, offline, original):
- verify_artifact() runs the OPTIONAL local `cosign` binary as a
  subprocess (argv list, never a shell) with verify-blob --bundle
  --certificate-identity <exact> --certificate-oidc-issuer <exact>
  --trusted-root <file>. Exact identity only: wildcards/regexp
  trust is refused, because trusting "anyone from that platform"
  is how an impersonator passes.
- Fail-closed everywhere: missing identity/issuer, non-https
  issuer, missing artifact/bundle/trusted-root, malformed bundle
  JSON, cosign absent, timeout, non-zero exit — all REJECTED or
  UNAVAILABLE, never verified. Cosign is never downloaded or
  installed by ForwardForge (that would be a supply-chain action
  needing human approval); free mode works without it, it just
  cannot claim publisher verification.
- TOCTOU guard: SHA-256 of artifact + bundle + trusted root is
  taken before the subprocess and re-checked after; any change
  during verification rejects the result.
- Every check is written to a JSON ledger (hashes, identity,
  issuer, status, reason EN+Urdu); duplicate check ids refused.
Honest limit: this verifies artifacts that carry a Sigstore
bundle and only when cosign is installed locally; unsigned
artifacts and transitive dependencies stay covered only by the
existing hash pins/canaries. OWASP ASI04 therefore stays PARTIAL
— narrowed, not closed, and labelled so.
"""
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import tempfile

_REASONS = {
    "verified": ("Publisher signature verified against the exact "
                 "expected identity and issuer.",
                 "ناشر کے دستخط متوقع شناخت اور جاری کنندہ سے "
                 "تصدیق شدہ ہیں۔"),
    "identity_and_issuer_required": (
        "Exact expected identity and issuer are required — a bundle "
        "without them proves nothing.",
        "متوقع شناخت اور جاری کنندہ لازم ہیں — ان کے بغیر بنڈل "
        "کچھ ثابت نہیں کرتا۔"),
    "wildcard_identity_refused": (
        "Wildcard/regexp identity refused: trust one exact signer, "
        "not a whole platform.",
        "وائلڈ کارڈ شناخت مسترد: صرف ایک درست دستخط کنندہ پر "
        "بھروسا کریں، پورے پلیٹ فارم پر نہیں۔"),
    "issuer_must_be_https": (
        "OIDC issuer must be an https URL.",
        "جاری کنندہ https پتہ ہونا چاہیے۔"),
    "missing_file": ("Artifact, bundle or trusted root is missing.",
                     "آرٹیفیکٹ، بنڈل یا ٹرسٹڈ روٹ غائب ہے۔"),
    "malformed_bundle": (
        "Bundle is not a Sigstore bundle JSON object.",
        "بنڈل درست سگ اسٹور بنڈل نہیں ہے۔"),
    "cosign_absent": (
        "cosign is not installed locally — publisher verification "
        "unavailable, artifact NOT verified (fail-closed). "
        "ForwardForge never downloads it for you.",
        "cosign مقامی طور پر موجود نہیں — ناشر کی تصدیق دستیاب "
        "نہیں، آرٹیفیکٹ تصدیق شدہ نہیں۔"),
    "cosign_rejected": (
        "cosign refused this artifact/bundle/identity combination.",
        "cosign نے یہ امتزاج مسترد کر دیا۔"),
    "cosign_timeout": ("cosign timed out — not verified.",
                       "cosign کا وقت ختم — تصدیق نہیں ہوئی۔"),
    "changed_during_verification": (
        "Artifact, bundle or trusted root changed during "
        "verification — result rejected.",
        "تصدیق کے دوران فائل بدل گئی — نتیجہ مسترد۔"),
    "duplicate_check_id": ("Duplicate check id refused.",
                           "دہرائی گئی جانچ شناخت مسترد۔"),
}


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _default_runner(argv, timeout):
    return subprocess.run(argv, shell=False, capture_output=True,
                          text=True, timeout=timeout)


class SignatureGate:
    """Fail-closed cosign verify-blob gate, persisted ledger."""

    def __init__(self, path=None, cosign_path=None, runner=None,
                 timeout=30):
        self.path = pathlib.Path(path) if path else None
        self.cosign_path = cosign_path  # None -> shutil.which
        self.runner = runner or _default_runner
        self.timeout = timeout
        self.checks = {}
        if self.path and self.path.exists():
            self.checks = json.loads(
                self.path.read_text(encoding="utf-8")).get("checks", {})

    def _save(self):
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(
                {"checks": self.checks}, ensure_ascii=False, indent=2),
                encoding="utf-8")

    def _record(self, check_id, status, reason, store=True, **extra):
        en, ur = _REASONS[reason]
        rec = {"check_id": check_id, "status": status,
               "verified": status == "verified", "reason": reason,
               "summary_en": en, "summary_ur": ur, **extra}
        if check_id and store:
            self.checks[check_id] = rec
            self._save()
        return rec

    def verify_artifact(self, check_id, artifact, bundle,
                        expected_identity, expected_issuer,
                        trusted_root):
        if not check_id or check_id in self.checks:
            return self._record(check_id, "rejected",
                                "duplicate_check_id", store=False)
        identity = (expected_identity or "").strip()
        issuer = (expected_issuer or "").strip()
        if not identity or not issuer:
            return self._record(check_id, "rejected",
                                "identity_and_issuer_required")
        if re.search(r"[*?\[\](){}|^$\\]|\s", identity) or \
                re.search(r"[*?\[\](){}|^$\\]|\s", issuer):
            return self._record(check_id, "rejected",
                                "wildcard_identity_refused")
        if not issuer.startswith("https://"):
            return self._record(check_id, "rejected",
                                "issuer_must_be_https")
        paths = {"artifact": artifact, "bundle": bundle,
                 "trusted_root": trusted_root}
        for name, p in paths.items():
            if not p or not pathlib.Path(p).is_file():
                return self._record(check_id, "rejected",
                                    "missing_file", missing=name)
        try:
            bundle_obj = json.loads(pathlib.Path(bundle).read_text(
                encoding="utf-8"))
        except (ValueError, UnicodeDecodeError):
            bundle_obj = None
        if not isinstance(bundle_obj, dict) or not (
                "verificationMaterial" in bundle_obj
                or "messageSignature" in bundle_obj
                or "dsseEnvelope" in bundle_obj):
            return self._record(check_id, "rejected",
                                "malformed_bundle")
        cosign = self.cosign_path or shutil.which("cosign")
        if not cosign:
            return self._record(check_id, "unavailable",
                                "cosign_absent",
                                expected_identity=identity,
                                expected_issuer=issuer)
        before = {n: _sha256(p) for n, p in paths.items()}
        argv = [str(cosign), "verify-blob", str(artifact),
                "--bundle", str(bundle),
                "--certificate-identity", identity,
                "--certificate-oidc-issuer", issuer,
                "--trusted-root", str(trusted_root)]
        try:
            proc = self.runner(argv, self.timeout)
        except subprocess.TimeoutExpired:
            return self._record(check_id, "rejected",
                                "cosign_timeout",
                                expected_identity=identity,
                                expected_issuer=issuer)
        except OSError:
            return self._record(check_id, "unavailable",
                                "cosign_absent",
                                expected_identity=identity,
                                expected_issuer=issuer)
        after = {n: _sha256(p) for n, p in paths.items()}
        if after != before:
            return self._record(check_id, "rejected",
                                "changed_during_verification",
                                hashes=before,
                                expected_identity=identity,
                                expected_issuer=issuer)
        output = ((getattr(proc, "stdout", "") or "") + " " +
                  (getattr(proc, "stderr", "") or "")).strip()[:500]
        if getattr(proc, "returncode", 1) != 0:
            return self._record(check_id, "rejected",
                                "cosign_rejected", hashes=before,
                                expected_identity=identity,
                                expected_issuer=issuer,
                                cosign_output=output)
        return self._record(check_id, "verified", "verified",
                            hashes=before,
                            expected_identity=identity,
                            expected_issuer=issuer,
                            cosign_output=output)

    def audit(self):
        rows = list(self.checks.values())
        return {
            "checks": len(rows),
            "verified": sum(1 for r in rows if r["verified"]),
            "rejected": sum(1 for r in rows
                            if r["status"] == "rejected"),
            "unavailable": sum(1 for r in rows
                               if r["status"] == "unavailable"),
            "summary_en": ("Publisher-signature gate: exact identity "
                           "+ issuer + trusted root, fail-closed "
                           "when cosign is absent."),
            "summary_ur": ("ناشر دستخط گیٹ: درست شناخت، جاری کنندہ "
                           "اور ٹرسٹڈ روٹ؛ cosign نہ ہو تو بند۔"),
        }


def signature_gate_drill():
    """Self-proof with a fake cosign runner (no network, $0)."""
    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)
        art = td / "tool.bin"; art.write_bytes(b"tool-bytes-v1")
        bun = td / "tool.sigstore.json"
        bun.write_text(json.dumps({
            "mediaType": "application/vnd.dev.sigstore.bundle+json",
            "verificationMaterial": {},
            "messageSignature": {"signature": "fake"}}),
            encoding="utf-8")
        root = td / "trusted_root.json"
        root.write_text("{}", encoding="utf-8")
        ident = ("https://github.com/example/tool/"
                 ".github/workflows/release.yml@refs/heads/main")
        issuer = "https://token.actions.githubusercontent.com"

        class _Proc:
            def __init__(self, rc, out="Verified OK"):
                self.returncode, self.stdout, self.stderr = rc, out, ""

        seen = {}
        def ok_runner(argv, timeout):
            seen["argv"] = argv
            return _Proc(0)
        gate = SignatureGate(cosign_path="cosign", runner=ok_runner)
        good = gate.verify_artifact("c1", art, bun, ident, issuer, root)
        argv_exact = (
            seen["argv"][1] == "verify-blob"
            and "--certificate-identity" in seen["argv"]
            and ident in seen["argv"] and issuer in seen["argv"]
            and "--trusted-root" in seen["argv"]
            and not any("regexp" in a for a in seen["argv"]))

        absent = SignatureGate(cosign_path=None,
                               runner=ok_runner)
        # Force absence deterministically even if cosign exists here.
        absent.cosign_path = ""
        import forwardforge.signature_gate as _sg
        _which = _sg.shutil.which
        _sg.shutil.which = lambda _n: None
        try:
            no_cosign = absent.verify_artifact(
                "c2", art, bun, ident, issuer, root)
        finally:
            _sg.shutil.which = _which

        wild = gate.verify_artifact("c3", art, bun,
                                    "https://github.com/example/*",
                                    issuer, root)
        no_ident = gate.verify_artifact("c4", art, bun, "", issuer, root)
        bad_issuer = gate.verify_artifact("c5", art, bun, ident,
                                          "http://issuer.example", root)
        refused = SignatureGate(
            cosign_path="cosign",
            runner=lambda a, t: _Proc(1, "identity mismatch")
        ).verify_artifact("c6", art, bun, ident, issuer, root)

        def tamper_runner(argv, timeout):
            art.write_bytes(b"swapped-mid-verification")
            return _Proc(0)
        tampered = SignatureGate(cosign_path="cosign",
                                 runner=tamper_runner).verify_artifact(
            "c7", art, bun, ident, issuer, root)
        art.write_bytes(b"tool-bytes-v1")
        dup = gate.verify_artifact("c1", art, bun, ident, issuer, root)

    checks = {
        "exact_identity_verified": good["verified"] is True,
        "argv_exact_no_regexp": argv_exact,
        "cosign_absent_fail_closed": (
            no_cosign["status"] == "unavailable"
            and no_cosign["verified"] is False),
        "wildcard_identity_refused": wild["verified"] is False,
        "missing_identity_refused": no_ident["verified"] is False,
        "non_https_issuer_refused": bad_issuer["verified"] is False,
        "cosign_refusal_rejected": refused["verified"] is False,
        "tamper_during_verification_rejected":
            tampered["verified"] is False,
        "duplicate_check_refused": dup["verified"] is False,
    }
    return {**checks, "passed": all(checks.values()),
            "summary_en": ("Signature gate drill: exact signer "
                           "verifies; absent cosign, wildcards, "
                           "missing identity and mid-check tampering "
                           "all fail closed."),
            "summary_ur": ("دستخط گیٹ جانچ: درست دستخط کنندہ پاس؛ "
                           "cosign غائب، وائلڈ کارڈ اور درمیان میں "
                           "تبدیلی سب مسترد۔")}
