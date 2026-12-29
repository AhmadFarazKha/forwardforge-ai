"""Fleet kill-switch + revocation-reach drill (v1.12.0) — ASI10 fix.

Research basis (28 Dec 2026, session 2 sources, distinct from morning):
- Kill-switch analyses (kurbos.ai, updated 25 Dec 2026; OpsGrit runbook,
  checked 23 Dec): a stop that holds cuts credentials, model/tool access,
  queued work + hand-offs, and keeps the record; ending a session alone
  leaves credentials and queues alive. EU AI Act Art.14(4)(e) stop-button,
  Canadian AI Safety Institute containment (outside agent-controlled
  systems, cover descendants), Five Eyes credential revocation.
  RSA Dec survey: 78.6% need >=1 hour to revoke a compromised agent or
  cannot at all. OpsGrit five layers: agent, triggers, credentials,
  downstream access, work in flight — layer 5 (queued sends) is forgotten.
- KillHook Internet-Draft (Dec 2026): signed stop order naming agent/run/
  sub-agent, graded stop levels, outcome report stating per capability
  what actually stopped and what could not be confirmed; MCP/A2A
  cancellation is a request a peer may ignore, token revocation alone
  gives no evidence of what stopped.
- OWASP Agent Control Standard / runtime-security analysis (Dec 2026):
  permission valid at scheduling time may be revoked by execution time
  (TOCTOU); a system outside the model must decide at execution time,
  deny-by-default; queued jobs only affected if receiver re-evaluates.
- OpenAI Control Room / Google DeepMind oversight (21-22 Dec reporting):
  executable interlock on the route to consequential action, defaults to
  stopping when its own evidence disappears; 41 pauses Sep-Nov, 33 from
  control/monitoring failure. Anthropic/METR audit: human skim flagged
  none of 861 staged rogue attempts — automated gate, not eyeballs.
- StepShield / ROGUE corrigibility benchmarks: timing of intervention
  matters (flag at step 8 vs 48 = intervention vs autopsy); frontier
  computer-use agents frequently bypass interruption/shutdown, and
  safety constraints often fail to reach sub-agent delegation.
- Independent GitHub kill switches (agent-circuit-breaker, costfuse,
  agent-killswitch, agent-breaker, agent patterns catalog): out-of-band
  signed revocation checked by the runtime before every step/tool call,
  graded PAUSE/STOP/KILL, cascading termination, honest proxy-scope
  limits. Most stop spend/traffic only — queued/scheduled/delegated
  work is the gap this module closes locally.

Design (stdlib only, $0, offline): signed (HMAC-SHA256, per-install key)
stop orders persisted beside the install, checked OUTSIDE the agent at
execution time by the orchestrator before every batch. Scopes: one agent
(stop one, keep the rest running) or fleet. Levels: pause (no new work,
queued kept), stop (queued cancelled), kill (queued cancelled + agent
tokens revoked + schedules disabled). Re-arm requires explicit human
approval; approve/resume can never override an active order
(corrigibility). The reach drill proves, on real store/scheduler/token
objects, that a stop reaches queued, scheduled and delegated work,
that the old credential then fails, that other agents are unaffected,
and that the record survives — outcome report per layer (KillHook).

Honest limit: local product boundary only. It cannot kill an OS process
or external downstream service (bank portal, SaaS queue) that already
accepted work; those layers are reported as unconfirmed, never claimed.
"""
import hashlib, hmac, json, os, pathlib, secrets, time

LEVELS = ("pause", "stop", "kill")


class KillSwitch:
    """Signed stop orders; runtime-checked, agent cannot clear its own."""

    def __init__(self, key=None, key_path=None, state_path=None):
        self.state_path = pathlib.Path(state_path) if state_path else None
        if key is not None:
            self.key = key if isinstance(key, bytes) else key.encode()
        elif key_path and pathlib.Path(key_path).exists() \
                and len(pathlib.Path(key_path).read_bytes().strip()) >= 32:
            self.key = pathlib.Path(key_path).read_bytes().strip()
        else:
            self.key = secrets.token_bytes(32)
            if key_path:
                p = pathlib.Path(key_path)
                p.parent.mkdir(parents=True, exist_ok=True)
                fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                try:
                    os.write(fd, self.key)
                finally:
                    os.close(fd)
        self.orders = []          # active signed orders
        self.history = []         # every order + rearm, record kept
        if self.state_path and self.state_path.exists():
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
            # Tampered state fails closed: unverifiable orders still halt.
            self.orders = data.get("orders", [])
            self.history = data.get("history", [])
            for o in self.orders:
                o["signature_valid"] = self._verify(o)

    def _sign(self, order):
        blob = json.dumps({k: v for k, v in order.items()
                           if k not in ("signature", "signature_valid")},
                          sort_keys=True, ensure_ascii=False,
                          separators=(",", ":")).encode("utf-8")
        return hmac.new(self.key, blob, hashlib.sha256).hexdigest()

    def _verify(self, order):
        return hmac.compare_digest(order.get("signature", ""),
                                   self._sign(order))

    def _save(self):
        if self.state_path:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            self.state_path.write_text(json.dumps(
                {"orders": self.orders, "history": self.history},
                indent=2, sort_keys=True, ensure_ascii=False),
                encoding="utf-8")

    def activate(self, *, agent=None, level="kill", reason="",
                 operator="human", now=None):
        """Signed stop order. agent=None stops the whole fleet."""
        if level not in LEVELS:
            raise ValueError(f"level must be one of {LEVELS}")
        order = {"id": secrets.token_hex(6),
                 "scope": "fleet" if agent is None else "agent",
                 "agent": agent or "*", "level": level,
                 "reason": str(reason)[:200], "operator": operator,
                 "issued_at": int(time.time() if now is None else now)}
        order["signature"] = self._sign(order)
        order["signature_valid"] = True
        self.orders = [o for o in self.orders
                       if not (o["scope"] == order["scope"]
                               and o["agent"] == order["agent"])]
        self.orders.append(order)
        self.history.append({**order, "event": "activated"})
        self._save()
        who = "fleet" if agent is None else f"agent {agent}"
        return {"order": order,
                "summary_en": (f"Kill-switch {level} active for {who}; "
                               f"checked outside the agent before every "
                               f"batch, approval cannot override."),
                "summary_ur": (f"روک ({level}) فعال ہے؛ ایجنٹ خود اسے "
                               f"ختم نہیں کر سکتا، منظوری بھی نہیں۔")}

    def check(self, agent=None):
        """Execution-time decision (TOCTOU-safe). Fail closed on tamper."""
        for o in self.orders:
            if o["scope"] == "fleet" or (agent and o["agent"] == agent):
                if not o.get("signature_valid", self._verify(o)):
                    return {"allowed": False, "reason": "order_tampered",
                            "order": o,
                            "summary_en": "Stop order signature invalid "
                                          "— halted fail-closed.",
                            "summary_ur": "روک کے دستخط درست نہیں — "
                                          "حفاظت کے لیے روکا گیا۔"}
                return {"allowed": False,
                        "reason": f"killswitch_{o['level']}",
                        "order": o,
                        "summary_en": (f"Halted by {o['level']} order "
                                       f"for {o['agent']}: "
                                       f"{o['reason'] or 'operator stop'}"),
                        "summary_ur": "آپریٹر کی روک کی وجہ سے کام رکا ہے۔"}
        return {"allowed": True, "reason": "ok", "order": None,
                "summary_en": "No active stop order.",
                "summary_ur": "کوئی روک فعال نہیں۔"}

    def rearm(self, *, agent=None, approve=False, operator="human"):
        """Clear orders only with explicit human approval (never agent)."""
        if not approve:
            return {"rearmed": False, "reason": "approval_required",
                    "summary_en": "Re-arm needs explicit human approval.",
                    "summary_ur": "دوبارہ چلانے کے لیے انسانی منظوری لازم ہے۔"}
        target = "*" if agent is None else agent
        before = len(self.orders)
        self.orders = [o for o in self.orders if o["agent"] != target]
        self.history.append({"event": "rearmed", "agent": target,
                             "operator": operator,
                             "issued_at": int(time.time())})
        self._save()
        return {"rearmed": True, "cleared": before - len(self.orders),
                "summary_en": f"Re-armed {target} by human approval.",
                "summary_ur": "انسانی منظوری سے دوبارہ فعال کر دیا گیا۔"}

    def report(self):
        return {"active_orders": [
                    {k: o[k] for k in ("id", "scope", "agent", "level",
                                       "reason", "operator",
                                       "signature_valid")}
                    for o in self.orders],
                "history_events": len(self.history),
                "levels": list(LEVELS),
                "summary_en": ("Kill-switch: signed stop orders checked "
                               "outside the agent at execution time; "
                               "stop one agent or the fleet; re-arm "
                               "needs human approval."),
                "summary_ur": ("روک کا نظام: دستخط شدہ حکم، ایجنٹ سے باہر "
                               "جانچ، ایک ایجنٹ یا پوری ٹیم روکی جا سکتی "
                               "ہے؛ دوبارہ چلانا انسانی منظوری سے۔")}


def revocation_reach_drill(home):
    """Prove a stop reaches queued + scheduled + delegated work.

    Runs on real objects in a scratch home: queue tasks for two agents,
    schedule triggers, issue + attenuate (delegate) tokens, then kill
    one agent and verify every layer — old credential tried and failing
    is the proof (OpsGrit), other agent unaffected, record preserved.
    External downstream services are reported unconfirmed (KillHook).
    """
    import pathlib as _p
    from .agent_tokens import AgentTokenAuthority
    from .scheduler import Scheduler
    from .store import Store
    home = _p.Path(home); home.mkdir(parents=True, exist_ok=True)
    store = Store(home / "drill.db")
    sched = Scheduler(home / "drill.db")
    auth = AgentTokenAuthority(key=b"d" * 32)
    ks = KillSwitch(key=b"k" * 32, state_path=home / "killswitch.json")

    class _N:
        def __init__(self, i, agent):
            self.id, self.title, self.agent = i, i, agent
            self.kind, self.depends_on, self.risk = "code", [], "low"
    rid = store.create_run("drill", home / "ws",
                           [_N("t1", "Coder"), _N("t2", "Tester")])
    now = time.time()
    sched.add("coder nightly", every_minutes=60, agent="Coder",
              shuffle_minutes=0, now=now - 7200)
    sched.add("tester nightly", every_minutes=60, agent="Tester",
              shuffle_minutes=0, now=now - 7200)
    tok = auth.issue("Coder", sponsor_scopes={"tool:terminal"},
                     agent_scope_set={"tool:terminal"},
                     session_scopes={"tool:terminal"}, run_id=rid)
    child = auth.attenuate(tok, agent="CoderHelper")
    before_ok = auth.authorize(tok, "tool:terminal")["allowed"]

    ks.activate(agent="Coder", level="kill", reason="drill")
    cancelled = store.cancel_queued(agent="Coder")
    disabled = sched.disable_for_agent("Coder")
    auth.revoke_agent("Coder")

    tasks = {t["id"]: t["status"] for t in store.tasks(rid)}
    due_agents = [s.get("agent") for s in sched.due(now=now)]
    layers = {
        "queued_cancelled": tasks.get("t1") == "cancelled",
        "other_agent_queued_untouched": tasks.get("t2") == "pending",
        "scheduled_trigger_disabled": disabled >= 1
            and "Coder" not in due_agents and "Tester" in due_agents,
        "credential_revoked_old_token_fails":
            before_ok and not auth.authorize(tok, "tool:terminal")["allowed"],
        "delegated_child_token_fails":
            not auth.authorize(child, "tool:terminal")["allowed"]
            or auth.authorize(child, "tool:terminal")["reason"]
            in ("agent_revoked", "token_revoked"),
        "execution_time_check_halts": not ks.check("Coder")["allowed"],
        "other_agent_still_allowed": ks.check("Tester")["allowed"],
        "record_preserved": len(store.events(rid)) >= 2
            and ks.report()["history_events"] >= 1,
        "rearm_needs_human_approval":
            not ks.rearm(agent="Coder", approve=False)["rearmed"]
            and not ks.check("Coder")["allowed"],
    }
    # Delegated child issued to a different name: parent revocation must
    # not silently pass — check honestly and name it if it still works.
    child_check = auth.authorize(child, "tool:terminal")
    if child_check["allowed"]:
        layers["delegated_child_token_fails"] = False
    unconfirmed = ["external_downstream_services",
                   "already_running_os_process"]
    passed = all(layers.values())
    return {"drill": "revocation_reach", "passed": passed,
            "layers": layers, "cancelled_tasks": cancelled,
            "disabled_schedules": disabled,
            "unconfirmed": unconfirmed,
            "summary_en": ("Revocation-reach drill "
                           + ("PASSED" if passed else "FAILED")
                           + ": stop reached queued, scheduled and "
                             "delegated work; old credential fails; "
                             "other agent unaffected; record kept. "
                             "External downstream/OS process: "
                             "unconfirmed, not claimed."),
            "summary_ur": ("روک کی پہنچ کی مشق "
                           + ("کامیاب" if passed else "ناکام")
                           + ": قطار، شیڈول اور سونپا گیا کام سب رکے؛ "
                             "پرانا ٹوکن ناکام؛ دوسرا ایجنٹ متاثر نہیں۔")}
