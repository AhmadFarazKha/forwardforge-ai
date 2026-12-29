import pathlib, tempfile, unittest
from forwardforge.killswitch import KillSwitch, revocation_reach_drill
from forwardforge.orchestrator import ForwardForge

class KillSwitchTests(unittest.TestCase):
    def test_stop_one_agent_keep_rest(self):
        ks = KillSwitch(key=b"k"*32)
        ks.activate(agent="Coder", level="kill", reason="rogue")
        self.assertFalse(ks.check("Coder")["allowed"])
        self.assertTrue(ks.check("Tester")["allowed"])

    def test_fleet_halts_everyone(self):
        ks = KillSwitch(key=b"k"*32)
        ks.activate(level="stop")
        self.assertFalse(ks.check("Coder")["allowed"])
        self.assertFalse(ks.check()["allowed"])

    def test_rearm_needs_human_approval(self):
        ks = KillSwitch(key=b"k"*32)
        ks.activate(agent="Coder")
        self.assertFalse(ks.rearm(agent="Coder")["rearmed"])
        self.assertFalse(ks.check("Coder")["allowed"])
        self.assertTrue(ks.rearm(agent="Coder", approve=True)["rearmed"])
        self.assertTrue(ks.check("Coder")["allowed"])

    def test_tampered_order_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td)/"ks.json"
            ks = KillSwitch(key=b"k"*32, state_path=path)
            ks.activate(agent="Coder", reason="rogue")
            text = path.read_text().replace("rogue", "forged")
            path.write_text(text)
            ks2 = KillSwitch(key=b"k"*32, state_path=path)
            self.assertEqual(ks2.check("Coder")["reason"], "order_tampered")
            self.assertFalse(ks2.check("Coder")["allowed"])

    def test_revocation_reach_drill_all_layers(self):
        with tempfile.TemporaryDirectory() as td:
            d = revocation_reach_drill(pathlib.Path(td)/"drill")
            self.assertTrue(d["passed"], d["layers"])
            self.assertIn("external_downstream_services", d["unconfirmed"])

    def test_approval_cannot_override_halt(self):
        with tempfile.TemporaryDirectory() as td:
            ff = ForwardForge(td)
            rid, _ = ff.submit("Build a clinic appointment reminder tool")
            ff.run(rid)  # awaiting approval on deploy
            ff.halt_fleet(level="kill", reason="drill")
            st = ff.approve_and_resume(rid)
            self.assertNotEqual(st["status"], "completed")
            self.assertFalse(any(t["status"] == "done" and
                                 t["id"] == "deploy"
                                 for t in st["tasks"]))

    def test_halt_agent_cancels_queued_and_revokes(self):
        with tempfile.TemporaryDirectory() as td:
            ff = ForwardForge(td)
            rid, _ = ff.submit("Build a school fee tracker app")
            agents = {t["agent"] for t in ff.store.tasks(rid)}
            victim = sorted(agents)[0]
            out = ff.halt_agent(victim, level="kill")
            self.assertGreaterEqual(out["reach"]["cancelled_tasks"], 1)
            self.assertTrue(out["reach"]["tokens_revoked"])
            st = ff.run(rid, approve_risky=True)
            self.assertFalse(any(t["agent"] == victim and
                                 t["status"] == "done"
                                 for t in st["tasks"]))
            self.assertIn("killswitch", st)

    def test_bad_level_rejected(self):
        ks = KillSwitch(key=b"k"*32)
        with self.assertRaises(ValueError):
            ks.activate(agent="Coder", level="explode")

if __name__ == "__main__":
    unittest.main()
