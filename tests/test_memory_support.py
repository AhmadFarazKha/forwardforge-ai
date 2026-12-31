import tempfile, pathlib, unittest
from forwardforge.memory_support import (ClaimSupportMemory,
                                         memory_support_drill)

NOW = 1_800_000_000


def mem():
    m = ClaimSupportMemory()
    m.add_source("handover"); m.add_source("lab")
    return m


class MemorySupportTests(unittest.TestCase):
    def test_drill_passes(self):
        d = memory_support_drill()
        self.assertTrue(d["passed"], d)

    def test_or_support_survives_one_revocation(self):
        m = mem(); m.add_claim("dose", "5mg", [["handover"], ["lab"]])
        m.revoke_source("handover", now=NOW)
        self.assertTrue(m.check("dose", now=NOW)["usable"])
        self.assertEqual(m.check("dose", now=NOW)["support_used"], ["lab"])

    def test_sole_support_revoked_withheld_not_deleted(self):
        m = mem(); m.add_claim("bed", "bed 4", [["handover"]])
        r = m.revoke_source("handover", now=NOW)
        self.assertEqual(r["newly_withheld"], ["bed"])
        self.assertIn("bed", m.claims)  # non-destructive
        m.authorize_source("handover")
        self.assertTrue(m.check("bed", now=NOW)["usable"])

    def test_and_support_needs_every_source(self):
        m = mem(); m.add_claim("dis", "fit", [["handover", "lab"]])
        self.assertTrue(m.check("dis", now=NOW)["usable"])
        m.revoke_source("lab", now=NOW)
        self.assertFalse(m.check("dis", now=NOW)["usable"])

    def test_unsupported_claim_withheld(self):
        m = mem(); m.add_claim("rumour", "closes Friday", [])
        v = m.check("rumour", now=NOW)
        self.assertFalse(v["usable"]); self.assertEqual(v["reason"],
                                                       "unsupported")

    def test_unknown_source_fails_closed(self):
        m = mem(); m.add_claim("x", "x", [["ghost"]])
        self.assertFalse(m.check("x", now=NOW)["usable"])

    def test_expired_source_and_claim(self):
        m = mem(); m.add_source("old", expires_at=NOW - 1)
        m.add_claim("a", "a", [["old"]])
        m.add_claim("b", "b", [["lab"]], valid_until=NOW - 1)
        self.assertFalse(m.check("a", now=NOW)["usable"])
        self.assertEqual(m.check("b", now=NOW)["reason"], "claim_expired")

    def test_superseded_withheld_despite_support(self):
        m = mem()
        m.add_claim("fee_old", "500", [["lab"]])
        m.add_claim("fee_new", "600", [["lab"]])
        m.supersede("fee_old", "fee_new")
        self.assertFalse(m.check("fee_old", now=NOW)["usable"])
        self.assertTrue(m.check("fee_new", now=NOW)["usable"])

    def test_persistence_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / "claim-memory.json"
            m = ClaimSupportMemory(path)
            m.add_source("lab"); m.add_claim("dose", "5mg", [["lab"]])
            m2 = ClaimSupportMemory(path)
            self.assertTrue(m2.check("dose", now=NOW)["usable"])
            self.assertEqual(m2.audit(now=NOW)["usable"], ["dose"])


if __name__ == "__main__":
    unittest.main()
