"""Real-run demo: assign one task, agents plan/execute/verify, human approves deploy."""
import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from forwardforge.orchestrator import ForwardForge
from forwardforge.evals import run_evals

ff = ForwardForge("outputs/demo-home")
rid, check = ff.submit("Build a clinic appointment reminder tool")
print(f"RUN {rid} plan_valid={check['valid']} subtasks={check['nodes']}")
st = ff.run(rid)
for t in st["tasks"]: print(f"  {t['status']:18} {t['agent']:12} {t['id']}")
print("STATUS before approval:", st["status"])
st = ff.approve_and_resume(rid)
print("STATUS after approval:", st["status"], "| workspace:", st["workspace"])
print(json.dumps(run_evals(), indent=2, ensure_ascii=False))
