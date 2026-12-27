import unittest, tempfile, pathlib
from forwardforge.planner import plan, validate_plan
from forwardforge.vision import synth_ui, verify_ui, eval_vision, layout_shift
from forwardforge.orchestrator import ForwardForge
from forwardforge.evals import run_evals

class Planner(unittest.TestCase):
    def test_dag_valid_and_gated(self):
        nodes = plan("Build a clinic appointment reminder tool")
        self.assertTrue(validate_plan(nodes)["valid"])
        deploy = [n for n in nodes if n.id=="deploy"][0]
        self.assertEqual(deploy.risk,"high")
        agents = {n.agent for n in nodes}
        self.assertTrue({"Researcher","Coder","Vision/QA","Deployer"} <= agents)
    def test_parallel_branches(self):
        nodes = plan("Build a school app")
        core=[n for n in nodes if n.id=="core"][0]; ui=[n for n in nodes if n.id=="ui"][0]
        self.assertEqual(core.depends_on, ui.depends_on)

class Vision(unittest.TestCase):
    def test_detect_and_missing(self):
        img,_=synth_ui(3); self.assertTrue(verify_ui(img)["passed"])
        bad,_=synth_ui(3,missing_button=True); self.assertFalse(verify_ui(bad)["passed"])
    def test_layout_shift(self):
        a,_=synth_ui(4,shift=0); b,_=synth_ui(4,shift=24)
        self.assertEqual(layout_shift(a,b)["shift_px"],24)
    def test_eval_metrics(self):
        m=eval_vision(30); self.assertGreaterEqual(m["button_recall"],0.9)

class Orchestrator(unittest.TestCase):
    def test_gate_then_approve_e2e(self):
        with tempfile.TemporaryDirectory() as td:
            ff=ForwardForge(td); rid,_=ff.submit("Build a clinic appointment reminder tool")
            st=ff.run(rid); self.assertEqual(st["status"],"awaiting_approval")
            st=ff.approve_and_resume(rid); self.assertEqual(st["status"],"completed")
            files={p.name for p in pathlib.Path(st["workspace"]).glob("*")}
            self.assertTrue({"app.py","index.html","README.md","vision_report.json","test_report.txt"} <= files)
    def test_crash_resume(self):
        with tempfile.TemporaryDirectory() as td:
            ff=ForwardForge(td); rid,_=ff.submit("Build a pharmacy website")
            ff.run(rid,crash_after=2)
            self.assertEqual(ff.resume(rid,approve_risky=True)["status"],"completed")
    def test_audit_trail(self):
        with tempfile.TemporaryDirectory() as td:
            ff=ForwardForge(td); rid,_=ff.submit("Build a fee tracker app"); ff.run(rid,approve_risky=True)
            self.assertGreater(len(ff.store.events(rid)),8)

class Evals(unittest.TestCase):
    def test_all(self):
        r=run_evals()
        self.assertTrue(r["approval_gate_enforced"] and r["end_to_end_completed"] and r["crash_resume_completed"])

if __name__=="__main__": unittest.main()
