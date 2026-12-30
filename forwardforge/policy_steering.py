"""Declarative policy steering (v1.15.0) — don't just flag, show a way forward.

Research basis (29 Dec 2026, session 2 of 3; sources distinct from the
morning session's arXiv/MITRE/MCP-audit set — independent paper indexes,
official vendor blogs and independent GitHub/PyPI instead):
- SteerGen (Banerjee et al., UIUC, 23 Dec 2026) via HyperAI / ChatPaper /
  independent analyses: a declarative write-once temporal data logic
  (WO-TDL) expresses action order + data-value relationships; fixed
  transaction facts (authenticated identity, order price) live in
  write-once registers. A proposed call is accepted only if a
  policy-compliant completion still exists (extendability); on rejection
  the agent gets corrective feedback — alternative arguments, a short
  prerequisite sequence, or an explanation that the action is now
  impossible — instead of a bare "policy violation". Reported: 0 encoded
  violations, up to +18.4 points task completion (tau2-bench / MANTRA);
  an LLM-judge guardrail lowered accuracy in 24/30 runs while still
  leaking violations.
- AWS Bedrock AgentCore Policy (builder.aws.com, 22 Dec 2026): Cedar /
  Dogwood deterministic authorization at the gateway, outside agent code,
  default-deny, forbid-wins; Dogwood adds temporal (sequence) rules.
  Paid/cloud and gateway-bound — the pattern, not the product, is reused.
- Microsoft Agent Governance Toolkit (official open-source blog + GitHub):
  deterministic sub-millisecond policy engine intercepting every action
  before execution (YAML/OPA/Cedar), fail-closed. Heavyweight multi-
  language toolkit; ForwardForge keeps the same gate placement at $0.
- Independent GitHub/PyPI (openguardrails, agent-tool-guardrails,
  forge-guardrails): write policy once, soft_block explanations the agent
  can recover from, required_steps / prerequisites constraining a loop.

Design (stdlib only, $0, offline, original implementation — no SteerGen
code or WO-TDL syntax copied): a small declarative rule set, checked
outside the model before a tool call runs:
  {"type": "prerequisite", "action": A, "before": [B, C]}
      B and C (transitively) must already be in the trace.
  {"type": "write_once", "register": R, "action": A, "arg": k}
      The first A.k binds register R for the transaction; a later call
      (any action declaring the same register) with a different value is
      rejected with the bound value as the alternative argument.
  {"type": "limit", "action": A, "arg": k, "max": n}  (or "min")
      Out-of-range numeric argument rejected with the nearest compliant
      value as the alternative argument.
  {"type": "forbid_after", "action": A, "after": B}
      Once B has happened, A can never run again in this transaction —
      rejection says so plainly (impossible, not "try again").
  {"type": "max_calls", "action": A, "max": n}
      A may run at most n times; the (n+1)th is impossible.
check() never mutates; record() commits an allowed call to the trace,
registers and counts. Prerequisite cycles are refused at compile time.
Honest limits: only encoded rules are enforced (free-text/conversation
rules are not), extendability here is the encoded-rule check above, not
SteerGen's proved WO-TDL decision procedure, and a call that bypasses
the registry gate is outside this boundary.
"""

_RULE_TYPES = {"prerequisite", "write_once", "limit", "forbid_after",
               "max_calls"}


class PolicySteering:
    """One transaction's declarative policy + trace. Fail closed."""

    def __init__(self, rules=None):
        self.rules = list(rules or [])
        self.trace = []            # committed action names, in order
        self.registers = {}        # write-once register -> bound value
        self.counts = {}           # action -> committed call count
        self._compile()

    def _compile(self):
        self._prereqs = {}         # action -> [direct prerequisite actions]
        self._write_once = []      # (action, arg, register)
        self._limits = []          # (action, arg, min, max)
        self._forbid_after = []    # (action, after)
        self._max_calls = {}       # action -> max
        for rule in self.rules:
            kind = rule.get("type")
            if kind not in _RULE_TYPES or not rule.get("action"):
                raise ValueError(f"invalid policy rule: {rule!r}")
            action = rule["action"]
            if kind == "prerequisite":
                before = list(rule.get("before") or [])
                if not before:
                    raise ValueError(f"prerequisite rule needs 'before': {rule!r}")
                self._prereqs.setdefault(action, []).extend(before)
            elif kind == "write_once":
                if not rule.get("arg") or not rule.get("register"):
                    raise ValueError(f"write_once rule needs arg+register: {rule!r}")
                self._write_once.append((action, rule["arg"], rule["register"]))
            elif kind == "limit":
                if not rule.get("arg") or ("max" not in rule and "min" not in rule):
                    raise ValueError(f"limit rule needs arg and min/max: {rule!r}")
                self._limits.append((action, rule["arg"],
                                     rule.get("min"), rule.get("max")))
            elif kind == "forbid_after":
                if not rule.get("after"):
                    raise ValueError(f"forbid_after rule needs 'after': {rule!r}")
                self._forbid_after.append((action, rule["after"]))
            elif kind == "max_calls":
                if not isinstance(rule.get("max"), int) or rule["max"] < 0:
                    raise ValueError(f"max_calls rule needs int max >= 0: {rule!r}")
                self._max_calls[action] = rule["max"]
        # A prerequisite cycle can never be satisfied — refuse it now,
        # not mid-transaction (compile-time, like SteerGen's offline phase).
        visiting, done = set(), set()

        def visit(node, path):
            if node in done:
                return
            if node in visiting:
                raise ValueError("prerequisite cycle: "
                                 + " -> ".join(path + [node]))
            visiting.add(node)
            for pre in self._prereqs.get(node, []):
                visit(pre, path + [node])
            visiting.discard(node)
            done.add(node)

        for action in list(self._prereqs):
            visit(action, [])

    def _missing_prerequisites(self, action):
        """Shortest ordered prerequisite sequence still missing (transitive,
        dependencies first, each step once) — the way forward, not a flag."""
        ordered, seen = [], set()

        def walk(node):
            for pre in self._prereqs.get(node, []):
                if pre in seen:
                    continue
                seen.add(pre)
                walk(pre)
                if self.counts.get(pre, 0) == 0:
                    ordered.append(pre)

        walk(action)
        return ordered

    def check(self, action, args=None):
        """Decide one proposed call. Never mutates state."""
        args = dict(args or {})
        violations, alternative_args = [], {}
        impossible = False
        for act, after in self._forbid_after:
            if act == action and self.counts.get(after, 0) > 0:
                impossible = True
                violations.append(
                    f"{action} is no longer possible: {after} already "
                    "happened in this transaction")
        if action in self._max_calls and \
                self.counts.get(action, 0) >= self._max_calls[action]:
            impossible = True
            violations.append(
                f"{action} already ran {self.counts[action]} time(s); "
                f"policy allows at most {self._max_calls[action]}")
        missing = self._missing_prerequisites(action)
        if missing:
            violations.append(
                f"{action} needs these steps first: {', '.join(missing)}")
        for act, arg, register in self._write_once:
            if act == action and arg in args and register in self.registers \
                    and args[arg] != self.registers[register]:
                violations.append(
                    f"{arg} must stay {self.registers[register]!r} "
                    f"(write-once {register}); got {args[arg]!r}")
                alternative_args[arg] = self.registers[register]
        for act, arg, low, high in self._limits:
            if act != action or arg not in args:
                continue
            value = args[arg]
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                violations.append(f"{arg} must be a number; got {value!r}")
            elif high is not None and value > high:
                violations.append(f"{arg}={value} exceeds limit {high}")
                alternative_args[arg] = high
            elif low is not None and value < low:
                violations.append(f"{arg}={value} is below minimum {low}")
                alternative_args[arg] = low
        allowed = not violations
        if allowed:
            summary_en = f"{action} allowed by policy."
            summary_ur = f"{action} پالیسی کے مطابق منظور ہے۔"
        elif impossible and not missing and not alternative_args:
            summary_en = ("Blocked — no compliant way to do this now: "
                          + "; ".join(violations))
            summary_ur = ("روکا گیا — اب اس کا کوئی پالیسی مطابق راستہ نہیں: "
                          + "; ".join(violations))
        else:
            way = []
            if missing:
                way.append("do first: " + " -> ".join(missing))
            if alternative_args:
                way.append("use " + ", ".join(
                    f"{k}={v!r}" for k, v in alternative_args.items()))
            summary_en = (f"Blocked: {'; '.join(violations)}. "
                          f"Way forward — {'; '.join(way)}.")
            summary_ur = (f"روکا گیا: {'; '.join(violations)}۔ "
                          f"آگے کا راستہ — {'; '.join(way)}۔")
        return {"allowed": allowed, "action": action,
                "violations": violations,
                "prerequisite_sequence": missing,
                "alternative_args": alternative_args,
                "impossible": bool(impossible and not allowed),
                "summary_en": summary_en, "summary_ur": summary_ur}

    def record(self, action, args=None):
        """Commit an allowed call; a blocked call changes nothing."""
        verdict = self.check(action, args)
        if not verdict["allowed"]:
            raise PermissionError(verdict["summary_en"])
        args = dict(args or {})
        for act, arg, register in self._write_once:
            if act == action and arg in args:
                self.registers.setdefault(register, args[arg])
        self.trace.append(action)
        self.counts[action] = self.counts.get(action, 0) + 1
        return verdict

    def report(self):
        return {"rules": len(self.rules), "trace": list(self.trace),
                "registers": dict(self.registers),
                "counts": dict(self.counts),
                "summary_en": (f"{len(self.rules)} declarative rule(s); "
                               f"{len(self.trace)} committed step(s); "
                               "rejections carry a way forward."),
                "summary_ur": (f"{len(self.rules)} اعلانیہ اصول؛ "
                               f"{len(self.trace)} مکمل قدم؛ "
                               "ہر روک کے ساتھ آگے کا راستہ۔")}


def default_policy():
    """Worked example: clinic/commerce transaction (refund + deploy)."""
    return PolicySteering([
        {"type": "prerequisite", "action": "verify_order",
         "before": ["authenticate"]},
        {"type": "prerequisite", "action": "issue_refund",
         "before": ["authenticate", "verify_order"]},
        {"type": "write_once", "register": "customer",
         "action": "authenticate", "arg": "customer_id"},
        {"type": "write_once", "register": "customer",
         "action": "issue_refund", "arg": "customer_id"},
        {"type": "limit", "action": "issue_refund",
         "arg": "amount_pkr", "max": 50000},
        {"type": "forbid_after", "action": "issue_refund",
         "after": "cancel_transaction"},
        {"type": "max_calls", "action": "issue_refund", "max": 1},
        {"type": "prerequisite", "action": "deploy",
         "before": ["run_tests", "human_approval"]},
    ])


def policy_drill():
    """Self-proof: flag-only would strand the agent; steering recovers."""
    from .registry import ToolRegistry
    policy = default_policy()
    # 1) Refund first: blocked, with the exact prerequisite sequence.
    early = policy.check("issue_refund",
                         {"customer_id": "C-7", "amount_pkr": 40000})
    prereq_sequence = early["prerequisite_sequence"]
    # 2) Follow the way forward, then try to switch customer + over-limit.
    policy.record("authenticate", {"customer_id": "C-7"})
    policy.record("verify_order", {"order_id": "O-1"})
    switched = policy.check("issue_refund",
                            {"customer_id": "C-9", "amount_pkr": 90000})
    alternative_ok = switched["alternative_args"] == {
        "customer_id": "C-7", "amount_pkr": 50000}
    # 3) Corrected call runs through the real registry gate; a second
    #    refund is then impossible (max_calls), said plainly.
    reg = ToolRegistry(policy_steering=policy)
    reg.register("issue_refund", "Refund a verified order",
                 handler=lambda customer_id, amount_pkr: {"refunded": amount_pkr})
    clean = reg.call("issue_refund", customer_id="C-7",
                     amount_pkr=40000)["status"] == "ok"
    second = reg.call("issue_refund", customer_id="C-7", amount_pkr=1000)
    second_impossible = (second["status"] == "blocked_policy_gate"
                         and second["feedback"]["impossible"])
    # 4) Deploy without tests/approval: blocked with its sequence.
    deploy = default_policy().check("deploy")
    deploy_sequence = deploy["prerequisite_sequence"]
    # 5) A prerequisite cycle is refused at compile time.
    try:
        PolicySteering([
            {"type": "prerequisite", "action": "a", "before": ["b"]},
            {"type": "prerequisite", "action": "b", "before": ["a"]}])
        cycle_refused = False
    except ValueError:
        cycle_refused = True
    passed = bool(not early["allowed"]
                  and prereq_sequence == ["authenticate", "verify_order"]
                  and alternative_ok and clean and second_impossible
                  and deploy_sequence == ["run_tests", "human_approval"]
                  and cycle_refused)
    return {"passed": passed,
            "early_refund_blocked_with_sequence": prereq_sequence,
            "alternative_args_offered": switched["alternative_args"],
            "corrected_refund_ran": clean,
            "second_refund_impossible": second_impossible,
            "deploy_sequence": deploy_sequence,
            "cycle_refused_at_compile": cycle_refused,
            "summary_en": ("Refund-before-auth blocked with the exact "
                           "prerequisite sequence; wrong customer/over-limit "
                           "answered with compliant alternative arguments; "
                           "corrected call ran; second refund declared "
                           "impossible; deploy gated on tests+approval."),
            "summary_ur": ("تصدیق سے پہلے رقم واپسی درست قدموں کی ترتیب کے "
                           "ساتھ رکی؛ غلط کسٹمر/حد سے زیادہ رقم پر درست "
                           "متبادل دلیل ملی؛ درست کال چلی؛ دوسری واپسی "
                           "ناممکن قرار؛ ڈیپلائے ٹیسٹ+منظوری سے مشروط۔")}
