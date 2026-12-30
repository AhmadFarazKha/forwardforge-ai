"""Publisher provenance verification (v1.16.0) — who built this, exactly?

Research basis (29 Dec 2026, session 3 of 3; sources distinct from
today's earlier sessions — independent comparative analysis, Lyzr
OpenController guide, Rig engineering docs):
- Applied Technology Index comparative analysis (2026): in-toto binds a
  predicate to subjects by digest; SLSA Build Provenance records build
  type, external parameters, resolved dependencies, builder identity;
  Sigstore/Cosign sign and verify; MCP Registry ownership checks are NOT
  build provenance. Central finding: "provenance creates evidence, while
  verification policy creates protection" — pin to digest, require a
  verified signer/builder identity, check expected source and workflow
  claims, enforce before installation or execution. Consumers must accept
  only specific signer-builder pairs.
- Lyzr OpenController (27 Dec 2026): sign each MCP server/skill in CI
  with Sigstore keyless signing (identity = CI workflow, Rekor log),
  always by digest never tag; verification policy checks certificate
  identity (exact workflow) + OIDC issuer. Signing proves who built an
  artefact and that it has not changed; it does not prove it is safe.
- Rig engineering docs: every step intent->production produces a
  verifiable attestation; any missing artifact rejects admission.

Design (stdlib only, $0, offline, original): verify an in-toto Statement
(plain JSON or DSSE envelope) carrying an SLSA provenance predicate
against a local policy BEFORE the artifact is admitted:
  1. subject digest must equal the human-pinned digest (v1.14.0 pin);
  2. builder.id must be in the expected builder allowlist (exact match);
  3. buildDefinition.externalParameters / resolvedDependencies source
     claim must match the expected source repository (exact match);
  4. predicateType must be a recognised SLSA provenance type.
Any mismatch, missing field, or malformed input fails closed with
EN+Urdu reasons. Honest limit: this verifies provenance CLAIMS and
their binding to the pinned digest; it does not cryptographically verify
a Sigstore/Fulcio signature chain (that needs cosign/slsa-verifier —
if `cosign` is on PATH, `cosign_available()` reports it so operators
can run it; ForwardForge never shells out implicitly). A forged
attestation file with correct claims would pass claim checks, which is
why the human digest pin (v1.14.0) remains the root of trust and this
layer narrows ASI04, it does not close it.
"""
import base64
import json
import shutil

SLSA_PREDICATE_TYPES = {
    "https://slsa.dev/provenance/v1",
    "https://slsa.dev/provenance/v0.2",
}
IN_TOTO_STATEMENT_TYPE = "https://in-toto.io/Statement/v1"


def cosign_available():
    """True if the operator has cosign installed for full signature
    verification; ForwardForge itself never invokes it implicitly."""
    return shutil.which("cosign") is not None


def _statement(attestation):
    """Accept a plain in-toto Statement dict or a DSSE envelope dict
    (payload = base64-encoded statement). Returns (statement, error)."""
    if not isinstance(attestation, dict):
        return None, "attestation is not a JSON object"
    if "payload" in attestation:  # DSSE envelope
        if attestation.get("payloadType") not in (
                "application/vnd.in-toto+json", None):
            return None, "unexpected DSSE payloadType"
        try:
            raw = base64.b64decode(attestation["payload"], validate=True)
            return json.loads(raw.decode("utf-8")), None
        except Exception:
            return None, "DSSE payload is not valid base64 JSON"
    return attestation, None


def _source_claim(predicate):
    """Best-effort source repository claim from SLSA v1/v0.2 shapes."""
    build_def = predicate.get("buildDefinition") or {}
    params = build_def.get("externalParameters") or {}
    for key in ("source", "repository", "repo", "sourceRepository"):
        if params.get(key):
            return params[key]
    for dep in build_def.get("resolvedDependencies") or []:
        if isinstance(dep, dict) and dep.get("uri"):
            return dep["uri"]
    invocation = predicate.get("invocation") or {}  # SLSA v0.2
    config = invocation.get("configSource") or {}
    return config.get("uri")


class ProvenancePolicy:
    """Expected builder identities + source for admitted artifacts."""

    def __init__(self, expected_builders=(), expected_source=None):
        self.expected_builders = tuple(expected_builders)
        self.expected_source = expected_source

    def verify(self, attestation, artifact_name, pinned_digest):
        """Fail-closed claim verification. pinned_digest: 'sha256:<hex>'
        or bare hex from the human-approved pin (v1.14.0)."""
        reasons = []
        stmt, error = _statement(attestation)
        if error:
            reasons.append(error)
            return self._verdict(False, reasons)
        if stmt.get("_type") not in (IN_TOTO_STATEMENT_TYPE, None):
            reasons.append(f"unexpected statement _type {stmt.get('_type')!r}")
        if stmt.get("predicateType") not in SLSA_PREDICATE_TYPES:
            reasons.append(
                f"unrecognised predicateType {stmt.get('predicateType')!r}")
        want = (pinned_digest or "").removeprefix("sha256:").lower()
        subjects = stmt.get("subject") or []
        digests = []
        for s in subjects:
            if isinstance(s, dict):
                digests.append(((s.get("digest") or {}).get("sha256") or "")
                               .lower())
        if not want or want not in digests:
            reasons.append("subject digest does not match the pinned digest")
        predicate = stmt.get("predicate") or {}
        builder_id = ((predicate.get("builder") or {}).get("id")
                      or (predicate.get("buildDefinition") or {})
                      .get("builderId"))
        if self.expected_builders and builder_id not in self.expected_builders:
            reasons.append(f"builder {builder_id!r} not in expected allowlist")
        if self.expected_source:
            claim = _source_claim(predicate)
            if claim != self.expected_source:
                reasons.append(
                    f"source claim {claim!r} != expected "
                    f"{self.expected_source!r}")
        return self._verdict(not reasons, reasons, builder_id=builder_id)

    @staticmethod
    def _verdict(allowed, reasons, builder_id=None):
        return {"allowed": allowed, "reasons": reasons,
                "builder_id": builder_id,
                "summary_en": ("Provenance claims verified against pin."
                               if allowed else
                               "Provenance rejected — fail closed."),
                "summary_ur": ("پرووینیئنس کے دعوے پن سے تصدیق شدہ۔"
                               if allowed else
                               "پرووینیئنس مسترد — حفاظتی بندش۔")}

    def report(self):
        return {"expected_builders": list(self.expected_builders),
                "expected_source": self.expected_source,
                "cosign_available": cosign_available(),
                "honest_limit": "Claim+digest binding verified offline; "
                                "Sigstore signature chain needs cosign."}


def _attestation(digest_hex, builder, source):
    return {"_type": IN_TOTO_STATEMENT_TYPE,
            "subject": [{"name": "mcp-server", "digest": {"sha256": digest_hex}}],
            "predicateType": "https://slsa.dev/provenance/v1",
            "predicate": {
                "buildDefinition": {
                    "buildType": "https://github.com/actions/runner",
                    "externalParameters": {"source": source}},
                "runDetails": {},
                "builder": {"id": builder}}}


def provenance_drill():
    """Self-test: good attestation passes; hijack shapes fail closed."""
    digest = "a" * 64
    builder = "https://github.com/AhmadFarazKha/forwardforge-ai/.github/workflows/release.yml"
    source = "https://github.com/AhmadFarazKha/forwardforge-ai"
    policy = ProvenancePolicy(expected_builders=[builder],
                              expected_source=source)
    good = policy.verify(_attestation(digest, builder, source),
                         "mcp-server", f"sha256:{digest}")
    wrong_digest = policy.verify(_attestation("b" * 64, builder, source),
                                 "mcp-server", digest)
    wrong_builder = policy.verify(
        _attestation(digest, "https://evil.example/builder", source),
        "mcp-server", digest)
    wrong_source = policy.verify(
        _attestation(digest, builder, "https://github.com/attacker/fork"),
        "mcp-server", digest)
    dsse = {"payloadType": "application/vnd.in-toto+json",
            "payload": base64.b64encode(json.dumps(
                _attestation(digest, builder, source)).encode()).decode(),
            "signatures": []}
    dsse_ok = policy.verify(dsse, "mcp-server", digest)
    malformed = policy.verify({"payload": "!!!not-base64!!!"},
                              "mcp-server", digest)
    checks = {"good_attestation_passes": good["allowed"],
              "wrong_digest_blocked": not wrong_digest["allowed"],
              "wrong_builder_blocked": not wrong_builder["allowed"],
              "wrong_source_blocked": not wrong_source["allowed"],
              "dsse_envelope_passes": dsse_ok["allowed"],
              "malformed_blocked": not malformed["allowed"]}
    return {"passed": all(checks.values()), **checks,
            "summary_ur": "پرووینیئنس ڈرل مکمل — غلط ڈائجسٹ، بلڈر اور سورس سب بند۔"}
