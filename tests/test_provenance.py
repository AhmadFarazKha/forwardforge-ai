import base64
import json
import unittest

from forwardforge.provenance import ProvenancePolicy, provenance_drill

DIGEST = "c" * 64
BUILDER = "https://github.com/org/repo/.github/workflows/release.yml"
SOURCE = "https://github.com/org/repo"


def att(digest=DIGEST, builder=BUILDER, source=SOURCE, predicate_type="https://slsa.dev/provenance/v1"):
    return {"_type": "https://in-toto.io/Statement/v1",
            "subject": [{"name": "tool", "digest": {"sha256": digest}}],
            "predicateType": predicate_type,
            "predicate": {"buildDefinition": {"externalParameters": {"source": source}},
                          "builder": {"id": builder}}}


class TestProvenance(unittest.TestCase):
    def setUp(self):
        self.policy = ProvenancePolicy([BUILDER], SOURCE)

    def test_good_passes(self):
        self.assertTrue(self.policy.verify(att(), "tool", f"sha256:{DIGEST}")["allowed"])

    def test_wrong_digest_blocked(self):
        v = self.policy.verify(att(digest="d" * 64), "tool", DIGEST)
        self.assertFalse(v["allowed"])

    def test_wrong_builder_blocked(self):
        v = self.policy.verify(att(builder="https://evil.example/b"), "tool", DIGEST)
        self.assertFalse(v["allowed"])

    def test_wrong_source_blocked(self):
        v = self.policy.verify(att(source="https://github.com/attacker/fork"), "tool", DIGEST)
        self.assertFalse(v["allowed"])

    def test_unknown_predicate_blocked(self):
        v = self.policy.verify(att(predicate_type="https://example.com/x"), "tool", DIGEST)
        self.assertFalse(v["allowed"])

    def test_dsse_envelope(self):
        env = {"payloadType": "application/vnd.in-toto+json",
               "payload": base64.b64encode(json.dumps(att()).encode()).decode(),
               "signatures": []}
        self.assertTrue(self.policy.verify(env, "tool", DIGEST)["allowed"])

    def test_malformed_fails_closed(self):
        self.assertFalse(self.policy.verify("nope", "tool", DIGEST)["allowed"])
        self.assertFalse(self.policy.verify({}, "tool", DIGEST)["allowed"])

    def test_drill_passes(self):
        self.assertTrue(provenance_drill()["passed"])


if __name__ == "__main__":
    unittest.main()
