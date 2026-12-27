"""Orchestrator: parallel DAG scheduling, approval gates, crash resume, audit trail."""
import json, pathlib
from concurrent.futures import ThreadPoolExecutor
from .planner import plan, validate_plan, slugify
from .store import Store
from .executors import run_executor
from .registry import AgentRegistry
from .providers import provider_status
from .safety import BudgetGuard, LoopDetector, BudgetExceeded, redact, pii_scan
from .oversight import review_action, oversight_report

class ForwardForge:
    def __init__(self, home=".forwardforge", registry=None, agents_config=None):
        self.home = pathlib.Path(home); self.home.mkdir(parents=True, exist_ok=True)
        self.store = Store(self.home/"forwardforge.db")
        # Multi-provider agent collaboration: custom agents via config/API.
        self.registry = registry or (AgentRegistry.from_config(agents_config)
                                     if agents_config else AgentRegistry())
    def submit(self, task):
        nodes = plan(task)
        assignments = self.registry.assign(nodes)
        check = validate_plan(nodes, allowed_agents=set(self.registry.agents))
        if not check["valid"]: raise ValueError(check["errors"])
        ws = self.home/"workspaces"/slugify(task)
        rid = self.store.create_run(task, ws, nodes)
        self.store.message(rid, "Planner", "team", "plan",
                           f"Plan ready: {len(nodes)} subtasks assigned {assignments}")
        return rid, check
    def run(self, rid, approve_risky=False, max_workers=4, crash_after=None, budget=None):
        budget = budget or BudgetGuard(); loops = LoopDetector()
        """Execute pending tasks. High-risk tasks wait for human approval.
        crash_after=N simulates a crash after N tasks (for resume testing)."""
        run = self.store.run(rid); ws = run["workspace"]; done_count = 0
        while True:
            tasks = self.store.tasks(rid)
            status = {t["id"]: t["status"] for t in tasks}
            if all(s in ("done","skipped") for s in status.values()):
                self.store.set_run(rid,"completed"); break
            ready = [t for t in tasks if t["status"]=="pending"
                     and all(status[d]=="done" for d in json.loads(t["depends_on"]))]
            if not ready:
                blocked = [t for t in tasks if t["status"]=="awaiting_approval"]
                self.store.set_run(rid,"awaiting_approval" if blocked else "blocked"); break
            # Pre-execution oversight (v1.3.0): every proposed action is
            # reviewed BEFORE it runs. Deny never runs (approval cannot
            # override); ask joins the human approval gate.
            denied = []
            for t in ready:
                v = review_action(run["task"], kind=t["kind"], source="user")
                if v["verdict"] == "deny":
                    denied.append(t)
                    self.store.set_task(rid,t["id"],"blocked",
                        "oversight deny: " + ", ".join(v["reasons"]))
                    self.store.message(rid,"Oversight","team","deny",
                                       v["summary_en"] + " " + v["summary_ur"])
            ready = [t for t in ready if t not in denied]
            if not ready:
                blocked = [t for t in self.store.tasks(rid)
                           if t["status"]=="awaiting_approval"]
                self.store.set_run(rid,"awaiting_approval" if blocked else "blocked"); break
            gated = [t for t in ready if not approve_risky and
                     (t["risk"]=="high" or
                      review_action(run["task"], kind=t["kind"])["verdict"]=="ask")]
            for t in gated: self.store.set_task(rid,t["id"],"awaiting_approval","human approval required")
            ready = [t for t in ready if t not in gated]
            if not ready:
                self.store.set_run(rid,"awaiting_approval"); break
            for t in ready:
                budget.charge(steps=1); loops.check(t["id"]+":"+t["kind"])
            def work(t):
                self.store.set_task(rid,t["id"],"running")
                spec = self.registry.get(t["agent"])
                via = f" via {spec.provider}" if spec else ""
                self.store.message(rid, t["agent"], "team", "started",
                                   f"Starting {t['id']} ({t['kind']}){via}")
                out = redact(run_executor(t["kind"], run["task"], ws))
                self.store.set_task(rid,t["id"],"done",out)
                self.store.message(rid, t["agent"], "team", "handoff",
                                   f"Finished {t['id']}: {redact(out)[:160]}")
                return t["id"]
            with ThreadPoolExecutor(max_workers=max_workers) as ex:
                list(ex.map(work, ready))
            done_count += len(ready)
            if crash_after is not None and done_count >= crash_after:
                self.store.set_run(rid,"crashed"); self.store.event(rid,"simulated_crash",done_count)
                return self.status(rid)
        return self.status(rid)
    def approve_and_resume(self, rid):
        for t in self.store.tasks(rid):
            if t["status"]=="awaiting_approval":
                self.store.set_task(rid,t["id"],"pending"); self.store.event(rid,"approved",t["id"])
        return self.run(rid, approve_risky=True)
    def resume(self, rid, approve_risky=False):
        for t in self.store.tasks(rid):
            if t["status"]=="running": self.store.set_task(rid,t["id"],"pending")
        self.store.event(rid,"resumed","")
        return self.run(rid, approve_risky=approve_risky)
    def status(self, rid):
        from .disclosure import disclosure_report
        run = self.store.run(rid); tasks = self.store.tasks(rid)
        msgs = self.store.messages(rid)
        # PII shield: status streams to UI/export, so personal data in the
        # task, outputs and team messages is masked here; only counts show.
        raw = " ".join([run["task"]] + [t["output"] for t in tasks]
                       + [m["body"] for m in msgs])
        st = {"run_id":rid,"task":redact(run["task"]),"status":run["status"],"workspace":run["workspace"],
                "tasks":[{"id":t["id"],"agent":t["agent"],"kind":t["kind"],"risk":t["risk"],
                          "status":t["status"],"output":redact(t["output"])[:200]} for t in tasks],
                "events":len(self.store.events(rid)),
                "agents":self.registry.list(),
                "providers":provider_status(),
                "privacy":pii_scan(raw),
                "oversight":oversight_report(run["task"]),
                "messages":[{**m, "body": redact(m["body"])} for m in msgs]}
        # Deviation disclosure (Dec 2026 eval research): never a silent gap
        # between plan and reality; honest label in EN + Urdu on every status.
        st["disclosure"] = disclosure_report(st)
        # Context economy (v1.6.0): observation-masking report + cost/step
        # meter on every status; free mode always reports $0.
        from .context_economy import run_context_report
        st["context_economy"] = run_context_report(run["task"], tasks, msgs)
        # Learned corrections (v1.7.0): only rules relevant to THIS task
        # surface on status, token-capped; memory file is user-owned.
        from .corrections import CorrectionMemory
        st["learned_corrections"] = CorrectionMemory(
            self.home/"corrections.json").report(run["task"])
        return st
