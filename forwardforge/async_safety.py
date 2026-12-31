"""Async-safety epoch fence (v1.20.0) — cancel means cancel, even for
tool calls already in flight.

Research basis (31 Dec 2026 session; sources read live today):
- vHarness, "Formally Verifying AI Agent Harnesses via a Microkernel
  Architecture" (arXiv:2612.20556, 13 Dec 2026; Hugging Face trending):
  harness bugs silently corrupt reasoning and local execution —
  mis-paired tool results burn tokens repeating finished work, and
  unrevoked tool calls modify files AFTER user cancellation. It
  defines *async safety*: (1) causal prompt integrity — every tool
  call paired uniquely with its result or a cancellation marker;
  (2) mediated tool execution — OS tools only for live turns with
  approved arguments; (3) quiescent plugin lifecycles. Mechanisms:
  a per-task monotonic *epoch* advanced on cancellation so late
  callbacks carrying a stale birth epoch are dropped, and a
  single-use *ActionCap* token bound to the final approved argument
  bytes + epoch, redeemed immediately before OS execution. Their
  verified kernel blocked 63/63 failure scenarios, prevents 440/846
  (52.0%) historical Pi/DSH bugs, ~1 ms/turn overhead. Epoch fencing
  does NOT roll back effects a subprocess already had.
- TMerge (arXiv:2612.14219, 9 Dec 2026): concurrent agents in one
  workspace create consistency/contention issues; validated replay
  reuses recorded model replies whose rebuilt input is unchanged
  (32% faster than serial, as correct as serial on 40 task groups).
  Recorded as a later candidate; today's gap is cancellation, which
  ForwardForge's kill-switch only half-covered (queued tasks
  cancelled, tokens revoked — but nothing fenced an in-flight call's
  late result or its not-yet-redeemed execution authority).
- "Failure Is Not a Score" (arXiv:2612.42603, 26 Dec 2026):
  exposure-aware score reporting — a near-zero attack rate can mean
  the attack never reached the agent (1/97 exposed vs 84/97 after
  fixing two harness faults; 85/140 injected provider faults still
  produced a misleading score). Named next candidate.
- Team Agents survey (arXiv:2612.42483, 26 Dec 2026) and Google
  DeepMind's execution-time security oversight agent (22 Dec 2026,
  via independent digests: prompt-injection success down ~3x, ~99%
  of internal actions uninterrupted): governance/approval state must
  survive across stages; check at execution time, not only at plan
  time. This fence is that execution-time check, locally, $0.

Design (stdlib only, $0, offline, original):
- Each task carries a monotonic epoch. Cancellation, steering and
  policy edits ADVANCE the epoch; anything born in an older epoch
  loses authority immediately.
- propose_call() parks a pending call with its birth epoch and a
  SHA-256 digest of the canonical argument bytes. Call ids are
  unique per task — a duplicate id is refused, so pairing can never
  be ambiguous.
- approve_call() issues a single-use ActionCap (only its hash is
  stored) bound to task + call + tool + argument digest + epoch.
- redeem_cap() is called immediately before OS execution: the cap
  must exist, be unused and unrevoked, its epoch must still be the
  task's current epoch, and tool + argument digest must match the
  approved bytes exactly. Any mismatch fails closed (EN+اردو).
  Replay of a spent cap is refused.
- cancel_task()/steer_task() advance the epoch, pair every pending
  or executing call with an explicit cancellation marker, and
  revoke every unredeemed cap for the task.
- settle_call() pairs a result only if the call is live in the
  current epoch; a late result from a stale epoch is DROPPED and
  recorded in the dropped list — it never enters history, so it
  cannot corrupt the next turn or trigger a duplicate call. A
  second settle for an already-paired call is refused.
- history() exposes call/result/marker entries in order; audit()
  checks the invariant that every call is paired exactly once or
  explicitly pending, and reports dropped late results honestly.
Honest limit: this is a runtime fence, not formal verification (no
Verus proof is claimed). It drops late callbacks and blocks
unredeemed execution, but it cannot roll back effects a subprocess
already had before cancellation, and the host must actually route
execution through redeem_cap() and results through settle_call().
"""
import hashlib
import json
import pathlib
import secrets


def _digest(tool, args):
    canonical = json.dumps({"tool": tool, "args": args},
                           sort_keys=True, ensure_ascii=False,
                           default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _cap_hash(cap):
    return hashlib.sha256(cap.encode("utf-8")).hexdigest()


class AsyncSafety:
    """Epoch fence + single-use action caps, optionally persisted."""

    def __init__(self, path=None):
        self.path = pathlib.Path(path) if path else None
        self.tasks = {}   # id -> {epoch, state: live|cancelled}
        self.calls = {}   # task:call -> {task, call, tool, digest,
                          #   epoch, status, result}
        self.caps = {}    # cap_hash -> {task, call, tool, digest,
                          #   epoch, used, revoked}
        self.dropped = []  # late results refused entry to history
        if self.path and self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.tasks = data.get("tasks", {})
            self.calls = data.get("calls", {})
            self.caps = data.get("caps", {})
            self.dropped = data.get("dropped", [])

    def _save(self):
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(
                {"tasks": self.tasks, "calls": self.calls,
                 "caps": self.caps, "dropped": self.dropped},
                ensure_ascii=False, indent=2), encoding="utf-8")

    @staticmethod
    def _key(task, call):
        return f"{task}:{call}"

    # ------------------------------------------------------------- tasks
    def begin_task(self, task):
        if task in self.tasks:
            raise ValueError(f"task already exists: {task}")
        self.tasks[task] = {"epoch": 1, "state": "live"}
        self._save()
        return {"task": task, "epoch": 1, "state": "live"}

    def _task(self, task):
        row = self.tasks.get(task)
        if row is None:
            raise ValueError(f"unknown task: {task}")
        return row

    def resume_task(self, task):
        """New turn after cancellation: epoch advances again, so
        nothing from before the cancel can regain authority."""
        row = self._task(task)
        row["epoch"] += 1
        row["state"] = "live"
        self._save()
        return {"task": task, "epoch": row["epoch"], "state": "live"}

    # ------------------------------------------------------------- calls
    def propose_call(self, task, call, tool, args=None):
        row = self._task(task)
        if row["state"] != "live":
            return {"proposed": None, "reason": "task_not_live",
                    "summary_en": "Task is cancelled — no new calls "
                                  "until it is resumed.",
                    "summary_ur": "کام منسوخ ہے — نئی کال نہیں۔"}
        key = self._key(task, call)
        if key in self.calls:
            return {"proposed": None, "reason": "duplicate_call_id",
                    "summary_en": "Call id already used — pairing "
                                  "must stay unique.",
                    "summary_ur": "کال آئی ڈی پہلے استعمال ہو چکی۔"}
        self.calls[key] = {
            "task": task, "call": call, "tool": tool,
            "digest": _digest(tool, args or {}),
            "epoch": row["epoch"], "status": "pending",
            "result": None}
        self._save()
        return {"proposed": call, "epoch": row["epoch"],
                "digest": self.calls[key]["digest"]}

    def approve_call(self, task, call):
        """Issue a single-use ActionCap bound to the approved bytes."""
        row = self._task(task)
        rec = self.calls.get(self._key(task, call))
        if rec is None or rec["status"] != "pending":
            return {"cap": None, "reason": "call_not_pending",
                    "summary_en": "Only a pending call can be "
                                  "approved.",
                    "summary_ur": "صرف زیرِ التوا کال منظور ہو سکتی ہے۔"}
        if rec["epoch"] != row["epoch"] or row["state"] != "live":
            return {"cap": None, "reason": "stale_epoch",
                    "summary_en": "Call was born in an old epoch — "
                                  "approval refused.",
                    "summary_ur": "پرانے دور کی کال — منظوری مسترد۔"}
        cap = secrets.token_hex(16)
        self.caps[_cap_hash(cap)] = {
            "task": task, "call": call, "tool": rec["tool"],
            "digest": rec["digest"], "epoch": rec["epoch"],
            "used": False, "revoked": False}
        self._save()
        return {"cap": cap, "call": call, "epoch": rec["epoch"],
                "note": "Single-use; redeem immediately before "
                        "execution. Shown once."}

    def redeem_cap(self, cap, tool, args=None):
        """Execution-time gate: called immediately before the OS
        tool runs. Fails closed on stale epoch, altered arguments,
        revocation or replay."""
        rec = self.caps.get(_cap_hash(cap or ""))
        if rec is None:
            return {"execute": False, "reason": "unknown_cap",
                    "summary_en": "Unknown action cap — execution "
                                  "refused.",
                    "summary_ur": "نامعلوم اجازت — عمل روک دیا گیا۔"}
        task = self.tasks.get(rec["task"], {})
        call = self.calls.get(self._key(rec["task"], rec["call"]), {})
        checks = [
            (not rec["used"], "cap_replay",
             "Cap already spent — replay refused.",
             "اجازت پہلے استعمال ہو چکی — دوبارہ نہیں۔"),
            (not rec["revoked"], "cap_revoked",
             "Cap revoked (cancel/steer) — execution refused.",
             "اجازت منسوخ — عمل روک دیا گیا۔"),
            (task.get("state") == "live"
             and task.get("epoch") == rec["epoch"], "stale_epoch",
             "Task moved on since approval — stale authority "
             "refused.",
             "منظوری کے بعد کام بدل گیا — پرانی اجازت مسترد۔"),
            (call.get("status") == "pending", "call_not_pending",
             "Call is no longer pending — execution refused.",
             "کال زیرِ التوا نہیں رہی — عمل روکا گیا۔"),
            (_digest(tool, args or {}) == rec["digest"],
             "arguments_altered",
             "Arguments differ from the approved bytes — "
             "execution refused.",
             "دلائل منظور شدہ سے مختلف — عمل روکا گیا۔"),
        ]
        for ok, reason, en, ur in checks:
            if not ok:
                return {"execute": False, "reason": reason,
                        "summary_en": en, "summary_ur": ur}
        rec["used"] = True
        call["status"] = "executing"
        self._save()
        return {"execute": True, "task": rec["task"],
                "call": rec["call"], "epoch": rec["epoch"],
                "summary_en": "Cap redeemed — execute exactly the "
                              "approved call.",
                "summary_ur": "اجازت استعمال ہو گئی — منظور شدہ "
                              "کال چلائیں۔"}

    def settle_call(self, task, call, result, epoch=None):
        """Pair a result with its call — only in the live epoch.
        Late results are dropped, never appended to history."""
        row = self._task(task)
        rec = self.calls.get(self._key(task, call))
        if rec is None:
            return {"paired": False, "reason": "unknown_call",
                    "summary_en": "Unknown call — result refused.",
                    "summary_ur": "نامعلوم کال — نتیجہ مسترد۔"}
        birth = rec["epoch"] if epoch is None else epoch
        if (birth != row["epoch"] or rec["epoch"] != row["epoch"]
                or row["state"] != "live"):
            self.dropped.append(
                {"task": task, "call": call, "birth_epoch": birth,
                 "current_epoch": row["epoch"],
                 "reason": "late_result_stale_epoch"})
            self._save()
            return {"paired": False, "dropped": True,
                    "reason": "late_result_stale_epoch",
                    "summary_en": "Late result from a cancelled "
                                  "epoch — dropped, history "
                                  "untouched.",
                    "summary_ur": "منسوخ دور کا دیر سے آیا نتیجہ — "
                                  "پھینک دیا گیا۔"}
        if rec["status"] in ("settled", "cancelled"):
            return {"paired": False, "reason": "already_paired",
                    "summary_en": "Call already paired exactly "
                                  "once — duplicate refused.",
                    "summary_ur": "کال پہلے جڑ چکی — نقل مسترد۔"}
        rec["status"] = "settled"
        rec["result"] = result
        self._save()
        return {"paired": True, "call": call, "epoch": row["epoch"]}

    # --------------------------------------------------- cancel / steer
    def _advance_epoch(self, task, reason, new_state):
        row = self._task(task)
        row["epoch"] += 1
        row["state"] = new_state
        markers, revoked = [], 0
        for rec in self.calls.values():
            if (rec["task"] == task
                    and rec["status"] in ("pending", "executing")):
                rec["status"] = "cancelled"
                rec["result"] = f"cancellation marker: {reason}"
                markers.append(rec["call"])
        for cap in self.caps.values():
            if cap["task"] == task and not cap["used"] \
                    and not cap["revoked"]:
                cap["revoked"] = True
                revoked += 1
        self._save()
        return {"task": task, "epoch": row["epoch"],
                "state": new_state,
                "cancellation_markers": sorted(markers),
                "caps_revoked": revoked,
                "summary_en": (f"Epoch advanced to {row['epoch']}; "
                               f"{len(markers)} call(s) paired "
                               f"with cancellation markers, "
                               f"{revoked} cap(s) revoked."),
                "summary_ur": (f"دور آگے بڑھ گیا؛ {len(markers)} "
                               f"کالز منسوخی نشان کے ساتھ جڑ گئیں۔")}

    def cancel_task(self, task, reason="operator cancel"):
        return self._advance_epoch(task, reason, "cancelled")

    def steer_task(self, task, reason="operator steer"):
        """Redirect a live task: in-flight authority dies, the task
        itself stays live in the new epoch."""
        return self._advance_epoch(task, reason, "live")

    # ------------------------------------------------------------- audit
    def history(self, task):
        self._task(task)
        rows = [r for r in self.calls.values() if r["task"] == task]
        return [{"call": r["call"], "tool": r["tool"],
                 "epoch": r["epoch"], "status": r["status"],
                 "result": r["result"]}
                for r in sorted(rows, key=lambda r: r["call"])]

    def audit(self):
        violations = []
        for rec in self.calls.values():
            if rec["status"] == "settled" and rec["result"] is None:
                violations.append(f"{rec['task']}:{rec['call']} "
                                  "settled without result")
            if rec["status"] == "cancelled" and not str(
                    rec["result"]).startswith("cancellation marker"):
                violations.append(f"{rec['task']}:{rec['call']} "
                                  "cancelled without marker")
        live_caps = [c for c in self.caps.values()
                     if not c["used"] and not c["revoked"]]
        stale_live = [c for c in live_caps
                      if self.tasks.get(c["task"], {}).get("epoch")
                      != c["epoch"]]
        if stale_live:
            violations.append(f"{len(stale_live)} live cap(s) in a "
                              "stale epoch")
        return {
            "tasks": {t: dict(r) for t, r in sorted(
                self.tasks.items())},
            "calls_by_status": {
                s: sum(1 for r in self.calls.values()
                       if r["status"] == s)
                for s in ("pending", "executing", "settled",
                          "cancelled")},
            "dropped_late_results": len(self.dropped),
            "dropped": list(self.dropped),
            "invariant_violations": violations,
            "invariant_holds": not violations,
            "honest_limit": ("Runtime epoch fence, not formal "
                             "verification. Late callbacks are "
                             "dropped and unredeemed execution is "
                             "blocked; effects a subprocess already "
                             "had cannot be rolled back. Host must "
                             "route execution through redeem_cap() "
                             "and results through settle_call().")}


def async_safety_drill():
    """Self-test: cancel kills in-flight authority and late results."""
    gate = AsyncSafety()
    gate.begin_task("clinic-report")
    gate.propose_call("clinic-report", "c1", "write_file",
                      {"path": "report.txt"})
    cap1 = gate.approve_call("clinic-report", "c1")["cap"]
    # Operator cancels before the tool runs.
    cancel = gate.cancel_task("clinic-report")
    redeem_after_cancel = gate.redeem_cap(
        cap1, "write_file", {"path": "report.txt"})
    # The subprocess finishes late anyway; its result must be dropped.
    late = gate.settle_call("clinic-report", "c1", "wrote report",
                            epoch=1)
    # New turn: normal call, altered-argument attempt, replay attempt.
    gate.resume_task("clinic-report")
    gate.propose_call("clinic-report", "c2", "write_file",
                      {"path": "report2.txt"})
    cap2 = gate.approve_call("clinic-report", "c2")["cap"]
    altered = gate.redeem_cap(cap2, "write_file",
                              {"path": "other.txt"})
    executed = gate.redeem_cap(cap2, "write_file",
                               {"path": "report2.txt"})
    replay = gate.redeem_cap(cap2, "write_file",
                             {"path": "report2.txt"})
    settled = gate.settle_call("clinic-report", "c2", "done")
    duplicate = gate.settle_call("clinic-report", "c2", "done again")
    audit = gate.audit()
    checks = {
        "cancel_paired_marker":
            cancel["cancellation_markers"] == ["c1"],
        "cap_revoked_on_cancel": cancel["caps_revoked"] == 1,
        "redeem_after_cancel_refused":
            not redeem_after_cancel["execute"],
        "late_result_dropped": late.get("dropped") is True,
        "altered_arguments_refused": not altered["execute"]
            and altered["reason"] == "arguments_altered",
        "approved_call_executes": executed["execute"] is True,
        "cap_replay_refused": not replay["execute"],
        "result_paired_once": settled["paired"] is True
            and duplicate["paired"] is False,
        "invariant_holds": audit["invariant_holds"],
    }
    return {"passed": all(checks.values()), **checks,
            "audit": audit,
            "summary_en": ("Async-safety drill: cancelling paired "
                           "the in-flight call with a marker, "
                           "revoked its cap, dropped its late "
                           "result, and the next turn executed "
                           "exactly the approved bytes once."),
            "summary_ur": ("غیر ہم وقتی حفاظت ڈرل کامیاب: منسوخی "
                           "کے بعد پرانی کال نہ چلی، دیر کا نتیجہ "
                           "پھینک دیا گیا۔")}
