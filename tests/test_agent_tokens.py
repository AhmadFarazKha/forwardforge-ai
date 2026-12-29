import pathlib, tempfile, unittest
from forwardforge.agent_tokens import AgentTokenAuthority, agent_scopes
from forwardforge.registry import AgentSpec, ToolRegistry

NOW = 1_800_000_000

def authority(**kw):
    return AgentTokenAuthority(key=b"k" * 32, **kw)

def issue(auth, **over):
    kw = dict(sponsor_scopes={"tool:terminal", "tool:filesystem",
                              "cap:code"},
              agent_scope_set={"tool:terminal", "cap:code", "cap:chat"},
              session_scopes={"tool:terminal", "cap:code", "tool:web"},
              run_id="run-1", ttl_seconds=600, now=NOW)
    kw.update(over)
    return auth.issue("Coder", **kw)

class TestAgentTokens(unittest.TestCase):
    def test_intersection_never_union(self):
        auth = authority(); tok = issue(auth)
        ok = auth.authorize(tok, "tool:terminal", run_id="run-1", now=NOW)
        self.assertTrue(ok["allowed"])
        self.assertEqual(ok["payload"]["scopes"],
                         ["cap:code", "tool:terminal"])
        # In sponsor+session but not agent's own scopes: denied.
        self.assertEqual(auth.authorize(
            tok, "tool:filesystem", now=NOW)["reason"], "scope_not_granted")
        self.assertEqual(auth.authorize(
            tok, "tool:web", now=NOW)["reason"], "scope_not_granted")

    def test_empty_intersection_and_long_ttl_fail_closed(self):
        auth = authority()
        with self.assertRaises(ValueError):
            issue(auth, session_scopes={"tool:other"})
        with self.assertRaises(ValueError):
            issue(auth, ttl_seconds=7200)
        with self.assertRaises(ValueError):
            issue(auth, ttl_seconds=0)

    def test_expiry_wrong_run_and_tamper_deny(self):
        auth = authority(); tok = issue(auth)
        self.assertEqual(auth.authorize(
            tok, "cap:code", now=NOW + 601)["reason"], "token_expired")
        self.assertEqual(auth.authorize(
            tok, "cap:code", run_id="run-2", now=NOW)["reason"],
            "wrong_run_audience")
        body, sig = tok.split(".", 1)
        forged = body[:-2] + "AA." + sig
        self.assertFalse(auth.authorize(forged, "cap:code", now=NOW)
                         ["allowed"])
        self.assertFalse(auth.authorize("not-a-token", "cap:code",
                                        now=NOW)["allowed"])
        self.assertFalse(auth.authorize("", "cap:code", now=NOW)
                         ["allowed"])

    def test_attenuation_only_narrows(self):
        auth = authority(); tok = issue(auth)
        child = auth.attenuate(tok, agent="Tester",
                               scopes={"cap:code", "tool:filesystem"},
                               ttl_seconds=60, now=NOW)
        ok = auth.authorize(child, "cap:code", now=NOW + 30)
        self.assertTrue(ok["allowed"])
        self.assertEqual(ok["payload"]["agent"], "Tester")
        self.assertEqual(ok["payload"]["scopes"], ["cap:code"])
        self.assertEqual(ok["payload"]["depth"], 1)
        # Widened scope never appears; longer life never granted.
        self.assertEqual(auth.authorize(
            child, "tool:terminal", now=NOW)["reason"],
            "scope_not_granted")
        self.assertEqual(auth.authorize(
            child, "cap:code", now=NOW + 61)["reason"], "token_expired")
        with self.assertRaises(ValueError):
            auth.attenuate(tok, scopes={"tool:nope"}, now=NOW)

    def test_revocation_token_and_agent_persist(self):
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / "revoked.json"
            auth = authority(revocation_path=path); tok = issue(auth)
            auth.revoke(tok)
            self.assertEqual(auth.authorize(
                tok, "cap:code", now=NOW)["reason"], "token_revoked")
            tok2 = issue(auth)
            auth.revoke_agent("Coder")
            self.assertEqual(auth.authorize(
                tok2, "cap:code", now=NOW)["reason"], "agent_revoked")
            with self.assertRaises(PermissionError):
                issue(auth)
            # A fresh authority over the same file still denies.
            fresh = authority(revocation_path=path)
            self.assertFalse(fresh.authorize(tok2, "cap:code", now=NOW)
                             ["allowed"])

    def test_agent_scopes_from_spec(self):
        spec = AgentSpec("Coder", "Coder", tools=["terminal"],
                         capabilities=["code"])
        self.assertEqual(agent_scopes(spec),
                         {"tool:terminal", "cap:code"})

    def test_tool_registry_token_gate(self):
        auth = authority()
        reg = ToolRegistry(token_authority=auth)
        reg.register("terminal", "Run tests", handler=lambda: "ran")
        tok = issue(auth)
        self.assertEqual(reg.call("terminal", agent_token=tok,
                                  now=NOW)["status"], "ok")
        # No token / wrong-scope token: blocked before the handler.
        self.assertEqual(reg.call("terminal", now=NOW)["status"],
                         "blocked_token_gate")
        other = auth.issue(
            "Docs", sponsor_scopes={"cap:docs"},
            agent_scope_set={"cap:docs"}, session_scopes={"cap:docs"},
            now=NOW)
        out = reg.call("terminal", agent_token=other, now=NOW)
        self.assertEqual(out["status"], "blocked_token_gate")
        self.assertEqual(out["reason"], "scope_not_granted")

    def test_report_bilingual(self):
        rep = authority().report()
        self.assertEqual(rep["max_ttl_seconds"], 3600)
        self.assertTrue(any("\u0600" <= c <= "\u06ff"
                            for c in rep["summary_ur"]))

if __name__ == "__main__":
    unittest.main()
