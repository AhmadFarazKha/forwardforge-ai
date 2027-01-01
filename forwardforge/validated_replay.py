"""Validated-replay merge planner (v1.22.0) — parallel agents, serial
truth, no paying twice for the same model call.

Research basis (31 Dec 2026 session 3; different websites than
sessions 1-2 — WukLab MLSys blog, PaperPeel, Kurate, AiFetchly,
Sigstore docs):
- TMerge (Zhang & Huang, 9 Dec 2026): concurrent agents/humans on
  private forks of one workspace merge by validated replay —
  re-execute the branch's cheap tool calls on the latest committed
  head, reuse each recorded model reply whose rebuilt input is
  byte-identical, call the model again only from the first
  divergence. 40 task groups / 5 benchmarks: 32% faster than serial,
  42% faster than optimistic concurrency control, as correct as
  serial; file merge passes only ~65%, LLM merge slower + 86%.
  Model calls run 7-247x slower than tool calls, so reuse is where
  the money is. Early invalidation starts the redo the moment a
  conflicting commit lands. Weaknesses (Kurate): exact-match reuse
  is brittle under timestamps/screenshots; needs a forking substrate;
  undeclared external effects sit outside the guarantee.
- Sigstore/cosign docs: offline verification needs the bundle +
  trusted root + expected identity carried across in advance —
  evidence travels with the artifact, trust is never inferred.
  (ASI04 signature half stays the next candidate; this session
  ships the merge planner, honestly not the cosign subprocess.)

Design (stdlib only, $0, offline, original):
- plan_merge(branch, head_id, replayed) walks the recorded branch
  trace in order. Tool steps are cheap: always re-execute on the
  head — EXCEPT external-effect tools (email/payment/message/...),
  which are never auto-replayed; they block the plan for human
  approval (an email cannot be un-sent or sent twice).
- Model steps: reuse the recorded reply ONLY while every rebuilt
  request fingerprint (SHA-256 of canonical request bytes) matches
  the recorded one. First mismatch (or missing fingerprint,
  fail-closed) = divergence: that step and everything after it
  needs fresh model calls — a later coincidental match never
  revives reuse, because history has already diverged.
- early_invalidation(branch_reads, committed_writes): if a commit
  writes anything the still-running branch already read, flag the
  branch stale immediately instead of letting it finish on a lie.
- Duplicate step ids / unknown step kinds refused; JSON ledger.
Honest limit: this is the merge PLAN + evidence ledger, not a
workspace forking substrate (no TClone); the host re-executes tools
and supplies rebuilt fingerprints. Exact-match reuse is deliberate:
near-identical is not identical, and guessing is how merges corrupt.
"""
import hashlib
import json
import pathlib

EXTERNAL_EFFECT_TOOLS = {
    "send_email", "send_message", "send_whatsapp", "make_payment",
    "place_order", "publish_post", "upload", "delete_remote",
    "send_sms", "transfer_funds",
}


def fingerprint(request):
    """SHA-256 of canonical request bytes (dict or str)."""
    if isinstance(request, str):
        raw = request.encode("utf-8")
    else:
        raw = json.dumps(request, sort_keys=True, ensure_ascii=False,
                         separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class ValidatedReplay:
    """Fail-closed validated-replay merge planner, persisted."""

    def __init__(self, path=None):
        self.path = pathlib.Path(path) if path else None
        self.plans = {}  # branch_id -> plan record
        if self.path and self.path.exists():
            self.plans = json.loads(
                self.path.read_text(encoding="utf-8")).get("plans", {})

    def _save(self):
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(
                {"plans": self.plans}, ensure_ascii=False, indent=2),
                encoding="utf-8")

    @staticmethod
    def early_invalidation(branch_reads, committed_writes):
        """A commit touching what a running branch read = stale now."""
        clash = sorted(set(branch_reads or []) &
                       set(committed_writes or []))
        return {
            "stale": bool(clash), "clashing_reads": clash,
            "action": ("start_replay_now" if clash else "keep_running"),
            "summary_en": ("Committed write touches branch reads — "
                           "branch is stale; start replay now, do not "
                           "let it finish on old facts." if clash else
                           "No read/write clash — branch may continue."),
            "summary_ur": ("نیا کمٹ شاخ کی پڑھی ہوئی چیز بدل رہا ہے — "
                           "شاخ پرانی ہو گئی؛ ری پلے ابھی شروع کریں۔"
                           if clash else
                           "کوئی ٹکراؤ نہیں — شاخ جاری رہ سکتی ہے۔"),
        }

    def plan_merge(self, branch_id, head_id, steps, replayed=None):
        """steps: recorded trace [{step_id, kind: tool|model, tool?,
        external_effect?, request_fingerprint?}].
        replayed: {step_id: rebuilt_request_fingerprint} from
        re-executing tools on the head. Returns the merge plan."""
        replayed = replayed or {}
        if not branch_id or not head_id:
            return {"branch_id": branch_id, "publishable": False,
                    "error": "branch_and_head_required",
                    "summary_ur": "شاخ اور ہیڈ دونوں لازم ہیں۔"}
        ids = [s.get("step_id") for s in steps]
        if len(ids) != len(set(ids)) or any(i is None for i in ids):
            return {"branch_id": branch_id, "publishable": False,
                    "error": "duplicate_or_missing_step_id",
                    "summary_ur": "مرحلہ شناخت دہرائی گئی یا غائب ہے۔"}
        actions, diverged_at, blocked = [], None, []
        reused = fresh = tool_reruns = 0
        for step in steps:
            sid, kind = step["step_id"], step.get("kind")
            if kind == "tool":
                external = bool(step.get("external_effect")) or \
                    step.get("tool") in EXTERNAL_EFFECT_TOOLS
                if external:
                    blocked.append(sid)
                    actions.append({"step_id": sid,
                                    "action": "human_approval_required",
                                    "tool": step.get("tool")})
                else:
                    tool_reruns += 1
                    actions.append({"step_id": sid,
                                    "action": "re_execute_on_head",
                                    "tool": step.get("tool")})
            elif kind == "model":
                recorded = step.get("request_fingerprint")
                rebuilt = replayed.get(sid)
                if diverged_at is None and recorded and \
                        rebuilt is not None and rebuilt == recorded:
                    reused += 1
                    actions.append({"step_id": sid,
                                    "action": "reuse_recorded_reply"})
                else:
                    if diverged_at is None:
                        diverged_at = sid
                    fresh += 1
                    actions.append({"step_id": sid,
                                    "action": "fresh_model_call"})
            else:
                return {"branch_id": branch_id, "publishable": False,
                        "error": "unknown_step_kind",
                        "step_id": sid,
                        "summary_ur": "نامعلوم مرحلہ قسم — منصوبہ مسترد۔"}
        model_total = reused + fresh
        plan = {
            "branch_id": branch_id, "head_id": head_id,
            "actions": actions,
            "diverged_at": diverged_at,
            "blocked_external_effects": blocked,
            "publishable": not blocked,
            "model_calls_reused": reused,
            "model_calls_fresh": fresh,
            "tool_re_executions": tool_reruns,
            "model_reuse_rate": (reused / model_total
                                 if model_total else None),
            "summary_en": (
                "Merge plan: re-execute cheap tools on the head, "
                "reuse recorded model replies only while rebuilt "
                "inputs are byte-identical"
                + (f"; divergence at {diverged_at}, fresh calls "
                   "from there." if diverged_at else
                   "; no divergence, full reuse.")
                + (" External-effect steps need human approval — "
                   "never auto-replayed." if blocked else "")),
            "summary_ur": (
                "ضم منصوبہ: سستے ٹولز ہیڈ پر دوبارہ چلائیں، ماڈل جواب "
                "صرف تب دوبارہ استعمال کریں جب ان پٹ حرف بہ حرف ایک ہو"
                + (f"؛ اختلاف {diverged_at} پر، وہاں سے نئی کالز۔"
                   if diverged_at else "؛ کوئی اختلاف نہیں۔")
                + (" بیرونی اثر والے مراحل انسانی منظوری مانگتے ہیں۔"
                   if blocked else "")),
        }
        self.plans[branch_id] = plan
        self._save()
        return plan

    def audit(self):
        plans = list(self.plans.values())
        return {
            "plans": len(plans),
            "publishable": sum(1 for p in plans if p["publishable"]),
            "blocked": sum(1 for p in plans if not p["publishable"]),
            "model_calls_reused": sum(p["model_calls_reused"]
                                      for p in plans),
            "model_calls_fresh": sum(p["model_calls_fresh"]
                                     for p in plans),
            "summary_en": ("Validated replay: cheap tools re-run on "
                           "the head, expensive model replies reused "
                           "only on byte-identical rebuilt input."),
            "summary_ur": ("تصدیق شدہ ری پلے: سستے ٹولز دوبارہ، مہنگے "
                           "ماڈل جواب صرف ایک جیسے ان پٹ پر دوبارہ۔"),
        }


def validated_replay_drill():
    fp1, fp2 = fingerprint({"q": "clinic hours"}), \
        fingerprint({"q": "clinic fees"})
    steps = [
        {"step_id": "t1", "kind": "tool", "tool": "read_file"},
        {"step_id": "m1", "kind": "model", "request_fingerprint": fp1},
        {"step_id": "t2", "kind": "tool", "tool": "write_file"},
        {"step_id": "m2", "kind": "model", "request_fingerprint": fp2},
    ]
    vr = ValidatedReplay()
    clean = vr.plan_merge("b-clean", "head-1", steps,
                          {"m1": fp1, "m2": fp2})
    diverged = vr.plan_merge(
        "b-div", "head-2", steps,
        {"m1": fingerprint({"q": "changed"}), "m2": fp2})
    external = vr.plan_merge(
        "b-ext", "head-2",
        steps + [{"step_id": "t3", "kind": "tool",
                  "tool": "send_email"}],
        {"m1": fp1, "m2": fp2})
    stale = ValidatedReplay.early_invalidation(
        ["clinic/hours.txt"], ["clinic/hours.txt"])
    fresh_branch = ValidatedReplay.early_invalidation(
        ["clinic/hours.txt"], ["shop/prices.txt"])
    checks = {
        "full_reuse_when_identical":
            clean["model_calls_reused"] == 2
            and clean["model_calls_fresh"] == 0
            and clean["publishable"],
        "divergence_forces_fresh_from_there":
            diverged["diverged_at"] == "m1"
            and diverged["model_calls_fresh"] == 2
            and diverged["model_calls_reused"] == 0,
        "external_effect_never_auto_replayed":
            not external["publishable"]
            and external["blocked_external_effects"] == ["t3"],
        "early_invalidation_flags_stale":
            stale["stale"] and stale["action"] == "start_replay_now"
            and not fresh_branch["stale"],
        "tools_always_reexecuted":
            clean["tool_re_executions"] == 2,
    }
    return {"passed": all(checks.values()), **checks,
            "reuse_rate_clean": clean["model_reuse_rate"]}
