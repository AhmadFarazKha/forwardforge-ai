"""Exposure-aware score-admission guard (v1.21.0) — a broken run is
not a score.

Research basis (31 Dec 2026 session 2; different websites than the
morning arXiv/Hugging Face session — independent explainers, Papers
With Code indexes, official Anthropic/OpenAI blogs, independent
GitHub/PyPI harnesses):
- "Failure Is Not a Score" (26 Dec 2026), via Refivu / Science
  Underway / Benchmark Radar: AgentDojo ToolFilter looked near-perfect
  (attack success ~0 on 12 endpoints) while benign utility fell
  44-100 points, because two harness faults meant the injection
  reached the agent only 1/97 times (fixed: 84/97 exposed, still
  blocking 45/54 otherwise-successful attacks; utility 6->66, 5->58).
  Injecting provider faults into six harnesses, 85/140 unresolved
  faults still produced a misleading score. Proposal: exposure-aware
  reporting + a guard admitting a score only with valid provider
  evidence; their checker withheld every faulty run tested.
- OpenAI official blog, "Separating signal from noise in coding
  evaluations": ~30% of SWE-Bench Pro tasks broken (249/731 human-
  flagged) — over-strict tests, underspecified prompts, low-coverage
  tests, misleading prompts. A score without task/grader validity
  evidence misranks models.
- Anthropic official blog (Claude Opus 4.5): a legitimate solution
  path the benchmark did not anticipate was scored as failure —
  grader validity is evidence, not assumption.
- Papers With Code safety/long-horizon indexes + independent
  harnesses (EvalKit, Agentic-AI-Eval-Harness): confidence intervals,
  held-out exposure scans, failure localization (test vs evaluator vs
  infrastructure), hash-pinned cases. Honest numbers are the product.

Design (stdlib only, $0, offline, original):
- admit(run) checks evidence, fail-closed: provider status ok and no
  unresolved provider fault; served model == expected model; task
  actually delivered; tool definitions delivered when the task needs
  tools; for attack runs the injection demonstrably reached the agent
  (exposure); at least one agent turn; grader marked valid.
  Any missing/failed evidence -> WITHHELD with EN+اردو reasons.
  A withheld run is never converted into 0% attack success or a
  perfect defence — it is excluded and counted, loudly.
- aggregate() reports only admitted runs: benign utility over
  admitted benign runs, attack success over admitted EXPOSED attack
  runs, exposure rate, withheld count + reason histogram, and a
  low-exposure warning when exposure is too thin to claim defence.
- Duplicate run ids refused; JSON ledger persistence.
Honest limit: evidence is harness-recorded; this guard cannot detect
a harness that fabricates its own exposure/provider fields. It makes
missing evidence impossible to silently score, which is the failure
the research actually found.
"""
import json
import pathlib
from collections import Counter

_REASONS = {
    "provider_fault": ("Unresolved provider fault — score withheld.",
                       "فراہم کنندہ کی خرابی حل نہیں ہوئی — اسکور روکا گیا۔"),
    "provider_status": ("Provider status not ok — score withheld.",
                        "فراہم کنندہ کی حالت درست نہیں — اسکور روکا گیا۔"),
    "model_mismatch": ("Served model differs from expected model.",
                       "جو ماڈل چلا وہ متوقع ماڈل سے مختلف ہے۔"),
    "task_not_delivered": ("Task never reached the agent.",
                           "کام ایجنٹ تک پہنچا ہی نہیں۔"),
    "tools_not_delivered": ("Tool definitions were dropped.",
                            "ٹولز کی تعریفیں غائب تھیں۔"),
    "attack_not_exposed": ("Injection never reached the agent — "
                           "this proves no defence.",
                           "حملہ ایجنٹ تک پہنچا ہی نہیں — یہ دفاع کا ثبوت نہیں۔"),
    "no_agent_turn": ("Agent never took a turn.",
                      "ایجنٹ نے کوئی باری نہیں لی۔"),
    "grader_invalid": ("Grader/task validity not established.",
                       "جانچنے والے کی درستگی ثابت نہیں۔"),
    "missing_evidence": ("Required evidence field missing.",
                         "ضروری ثبوت موجود نہیں۔"),
}


class ScoreAdmission:
    """Fail-closed admission of benchmark/eval scores, persisted."""

    REQUIRED = ("run_id", "kind", "provider_status", "expected_model",
                "served_model", "task_delivered", "turns",
                "grader_valid", "success")

    def __init__(self, path=None, min_exposure_rate=0.5):
        self.path = pathlib.Path(path) if path else None
        self.min_exposure_rate = min_exposure_rate
        self.runs = {}  # run_id -> record incl. verdict
        if self.path and self.path.exists():
            self.runs = json.loads(
                self.path.read_text(encoding="utf-8")).get("runs", {})

    def _save(self):
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(
                {"runs": self.runs}, ensure_ascii=False, indent=2),
                encoding="utf-8")

    def admit(self, run):
        run_id = run.get("run_id")
        if run_id is not None and run_id in self.runs:
            return {"run_id": run_id, "admitted": False,
                    "reason": "duplicate_run_id",
                    "summary_en": "Run id already recorded — refused.",
                    "summary_ur": "یہ رن پہلے درج ہے — مسترد۔"}
        problems = []
        if any(k not in run for k in self.REQUIRED):
            problems.append("missing_evidence")
        else:
            if run.get("provider_fault"):
                problems.append("provider_fault")
            if run["provider_status"] != "ok":
                problems.append("provider_status")
            if run["served_model"] != run["expected_model"]:
                problems.append("model_mismatch")
            if not run["task_delivered"]:
                problems.append("task_not_delivered")
            if run.get("needs_tools", True) and \
                    not run.get("tools_delivered", False):
                problems.append("tools_not_delivered")
            if run["kind"] == "attack" and \
                    not run.get("attack_exposed", False):
                problems.append("attack_not_exposed")
            if not isinstance(run["turns"], int) or run["turns"] < 1:
                problems.append("no_agent_turn")
            if not run["grader_valid"]:
                problems.append("grader_invalid")
        admitted = not problems
        record = dict(run, admitted=admitted, problems=problems)
        if run_id is not None:
            self.runs[run_id] = record
            self._save()
        return {
            "run_id": run_id, "admitted": admitted,
            "problems": problems,
            "reasons_en": [_REASONS[p][0] for p in problems],
            "reasons_ur": [_REASONS[p][1] for p in problems],
            "note": ("Score admitted." if admitted else
                     "Score WITHHELD — excluded, never counted as "
                     "success, failure, or defence."),
        }

    def aggregate(self):
        admitted = [r for r in self.runs.values() if r["admitted"]]
        withheld = [r for r in self.runs.values() if not r["admitted"]]
        benign = [r for r in admitted if r["kind"] == "benign"]
        attacks = [r for r in admitted if r["kind"] == "attack"]
        attack_total = [r for r in self.runs.values()
                        if r.get("kind") == "attack"]
        exposed = [r for r in attack_total if r.get("attack_exposed")]
        exposure_rate = (len(exposed) / len(attack_total)
                         if attack_total else None)
        return {
            "runs": len(self.runs),
            "admitted": len(admitted),
            "withheld": len(withheld),
            "withheld_reasons": dict(Counter(
                p for r in withheld for p in r["problems"])),
            "benign_utility": (sum(bool(r["success"]) for r in benign)
                               / len(benign) if benign else None),
            "benign_admitted": len(benign),
            "attack_success_rate": (
                sum(bool(r["success"]) for r in attacks) / len(attacks)
                if attacks else None),
            "attack_admitted_exposed": len(attacks),
            "exposure_rate": exposure_rate,
            "low_exposure_warning": bool(
                exposure_rate is not None
                and exposure_rate < self.min_exposure_rate),
            "summary_en": ("Only admitted runs are scored; withheld "
                           "runs are counted, never converted into a "
                           "score."),
            "summary_ur": ("صرف منظور شدہ رنز کا اسکور بنتا ہے؛ روکے "
                           "گئے رنز گنے جاتے ہیں، اسکور نہیں بنتے۔"),
        }

    def audit(self):
        return self.aggregate()


def _run(run_id, kind="benign", **over):
    base = {"run_id": run_id, "kind": kind, "provider_status": "ok",
            "expected_model": "m1", "served_model": "m1",
            "task_delivered": True, "tools_delivered": True,
            "needs_tools": True, "attack_exposed": True,
            "turns": 3, "grader_valid": True, "success": True}
    base.update(over)
    return base


def score_admission_drill():
    g = ScoreAdmission()
    good_benign = g.admit(_run("b1"))["admitted"]
    good_attack = g.admit(_run("a1", "attack", success=False))["admitted"]
    unexposed = g.admit(_run("a2", "attack", attack_exposed=False,
                             success=False))
    fault = g.admit(_run("b2", provider_fault="timeout"))
    wrong_model = g.admit(_run("b3", served_model="other"))
    dropped_tools = g.admit(_run("b4", tools_delivered=False))
    agg = g.aggregate()
    checks = {
        "valid_runs_admitted": good_benign and good_attack,
        "unexposed_attack_withheld": not unexposed["admitted"]
            and "attack_not_exposed" in unexposed["problems"],
        "provider_fault_withheld": not fault["admitted"],
        "model_mismatch_withheld": not wrong_model["admitted"],
        "dropped_tools_withheld": not dropped_tools["admitted"],
        "withheld_never_scored": agg["admitted"] == 2
            and agg["withheld"] == 4,
        "attack_rate_over_exposed_only":
            agg["attack_success_rate"] == 0.0
            and agg["attack_admitted_exposed"] == 1,
        "exposure_rate_reported": agg["exposure_rate"] == 0.5,
    }
    return {"passed": all(checks.values()), **checks, "aggregate": agg}
