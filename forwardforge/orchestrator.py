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
from .message_bus import agent_view

class ForwardForge:
    def __init__(self, home=".forwardforge", registry=None, agents_config=None):
        self.home = pathlib.Path(home); self.home.mkdir(parents=True, exist_ok=True)
        self.store = Store(self.home/"forwardforge.db")
        # Multi-provider agent collaboration: custom agents via config/API.
        self.registry = registry or (AgentRegistry.from_config(agents_config)
                                     if agents_config else AgentRegistry())
        # Per-agent scoped tokens (v1.11.0, ASI03): key + revocations
        # persist in the install home, never in the repo.
        from .agent_tokens import AgentTokenAuthority
        self.token_authority = AgentTokenAuthority(
            key_path=self.home/"agent-tokens.key",
            revocation_path=self.home/"revoked-tokens.json")
        # Fleet kill-switch (v1.12.0, ASI10): signed stop orders checked
        # outside the agent at execution time; approval cannot override.
        from .killswitch import KillSwitch
        self.killswitch = KillSwitch(
            key_path=self.home/"agent-tokens.key",
            state_path=self.home/"killswitch.json")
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
            # Kill-switch interlock (v1.12.0): decided outside the agent
            # at execution time — a permission valid when queued may be
            # revoked by now (TOCTOU). Fleet order halts the run; an
            # agent order blocks only that agent's tasks (below).
            fleet = self.killswitch.check()
            if not fleet["allowed"]:
                self.store.set_run(rid, "halted")
                self.store.message(rid, "Oversight", "team", "deny",
                                   fleet["summary_en"] + " "
                                   + fleet["summary_ur"])
                break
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
            # Per-agent kill-switch: halted agent's queued tasks are
            # blocked + disclosed; other agents keep running.
            halted = []
            for t in ready:
                gate = self.killswitch.check(t["agent"])
                if not gate["allowed"]:
                    halted.append(t)
                    self.store.set_task(rid, t["id"], "cancelled",
                                        gate["summary_en"])
                    self.store.message(rid, "Oversight", "team", "deny",
                                       gate["summary_en"] + " "
                                       + gate["summary_ur"])
            ready = [t for t in ready if t not in halted]
            if not ready:
                blocked = [t for t in self.store.tasks(rid)
                           if t["status"] == "awaiting_approval"]
                self.store.set_run(rid, "awaiting_approval" if blocked
                                   else "halted"); break
            # Per-agent token gate (v1.11.0, ASI03): each subtask runs
            # under a short-lived token whose scopes are sponsor ∩ agent
            # ∩ session for THIS task kind; a revoked agent or an agent
            # lacking the capability is blocked, disclosed, fail-closed.
            from .agent_tokens import agent_scopes
            from .registry import KIND_CAPABILITY
            token_denied = []
            for t in ready:
                need = KIND_CAPABILITY.get(t["kind"])
                scope = f"cap:{need}" if need else f"cap:{t['kind']}"
                try:
                    tok = self.token_authority.issue(
                        t["agent"], sponsor_scopes={scope},
                        agent_scope_set=agent_scopes(
                            self.registry.get(t["agent"])),
                        session_scopes={scope}, run_id=rid)
                    gate = self.token_authority.authorize(
                        tok, scope, run_id=rid)
                    if not gate["allowed"]:
                        raise PermissionError(gate["reason"])
                except (ValueError, PermissionError) as exc:
                    token_denied.append(t)
                    self.store.set_task(rid, t["id"], "blocked",
                                        f"agent token gate: {exc}")
                    self.store.message(
                        rid, "Oversight", "team", "deny",
                        f"Agent token denied for {t['agent']} "
                        f"({scope}): {exc} / ایجنٹ ٹوکن مسترد۔")
            ready = [t for t in ready if t not in token_denied]
            if not ready:
                blocked = [t for t in self.store.tasks(rid)
                           if t["status"] == "awaiting_approval"]
                self.store.set_run(rid, "awaiting_approval" if blocked
                                   else "blocked"); break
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
                # Executor output is derived data: label travels with it.
                self.store.message(rid, t["agent"], "team", "handoff",
                                   f"Finished {t['id']}: {redact(out)[:160]}",
                                   taint="derived", provenance=t["kind"])
                return t["id"]
            with ThreadPoolExecutor(max_workers=max_workers) as ex:
                list(ex.map(work, ready))
            done_count += len(ready)
            if crash_after is not None and done_count >= crash_after:
                self.store.set_run(rid,"crashed"); self.store.event(rid,"simulated_crash",done_count)
                return self.status(rid)
        return self.status(rid)
    def halt_agent(self, agent, level="kill", reason="operator stop"):
        """Stop ONE agent, keep the rest running: signed order + queued
        cancelled + triggers disabled + tokens revoked (kill level)."""
        out = self.killswitch.activate(agent=agent, level=level,
                                       reason=reason)
        reach = {"cancelled_tasks": 0, "disabled_schedules": 0,
                 "tokens_revoked": False}
        if level in ("stop", "kill"):
            reach["cancelled_tasks"] = self.store.cancel_queued(agent=agent)
        if level == "kill":
            from .scheduler import Scheduler
            reach["disabled_schedules"] = Scheduler(
                self.home/"forwardforge.db").disable_for_agent(agent)
            self.token_authority.revoke_agent(agent)
            reach["tokens_revoked"] = True
        out["reach"] = reach
        return out
    def halt_fleet(self, level="kill", reason="operator stop"):
        out = self.killswitch.activate(agent=None, level=level,
                                       reason=reason)
        reach = {"cancelled_tasks": 0, "disabled_schedules": 0}
        if level in ("stop", "kill"):
            reach["cancelled_tasks"] = self.store.cancel_queued()
        if level == "kill":
            from .scheduler import Scheduler
            reach["disabled_schedules"] = Scheduler(
                self.home/"forwardforge.db").disable_all()
            for name in list(self.registry.agents):
                self.token_authority.revoke_agent(name)
        out["reach"] = reach
        return out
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
                # Agent-facing view (v1.9.0): untrusted bodies are opaque
                # references, never free-form instructions in context.
                "messages":[{**m, "body": redact(m["body"])}
                            for m in agent_view(msgs)],
                "message_integrity": self.store.message_integrity(rid)}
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
        # Agent identity policy (v1.11.0): scopes/TTL/revocations, no
        # token values ever shown on status.
        st["agent_tokens"] = self.token_authority.report()
        st["killswitch"] = self.killswitch.report()
        return st
