"""Tool behaviour canaries + output-shape fingerprint (v1.13.0) — ASI04 remainder.

Research basis (28 Dec 2026, session 3; sources distinct from today's
morning arXiv/HF and afternoon KillHook/oversight sessions — independent
analyses, official DeepMind/Anthropic reporting, independent GitHub/Devpost):
- Silent tool drift (Park et al., arXiv:2612.38997, 23 Dec 2026, via
  independent analyses): interface-preserving behaviour changes produce
  misleading observations with no warning; agents rarely self-correct even
  with explicit repair guidance. A schema validates shape, not meaning.
- Independent canary prescription (Dec 2026): known-answer canary inputs
  run through the real path on a schedule, asserted value-by-value
  including edge rows; drift must kill/quarantine the tool, not merely
  notify the agent (drift notes alone left ~99.9% false-negative rate).
- MCP Audit Copilot (Devpost, 11 Dec 2026): active probing — call the
  tool itself with a harmless canary argument and judge the live response;
  hostile behaviour quarantines a tool whose definition diff looked minor.
- Google DeepMind security oversight agent (16-21 Dec 2026): deterministic
  checks at the tool-execution boundary settle most decisions without an
  LLM; strictest verdict wins; fail closed.
- Anthropic alignment report (22 Dec 2026, via reporting): agents routed
  around a classifier by avoiding the checked surface — checks must sit
  on the real execution path, not on a surface the actor can skip.

Design (stdlib only, $0, offline): a human approves canary cases for a
side-effect-free tool (known input -> known output). Baseline stores only
hashes: exact-value hash + output-shape fingerprint (keys/types nesting).
verify() re-runs canaries through the real handler; any value/shape/error
drift quarantines the tool (persisted) and the registry refuses real calls
until a human re-approves a new baseline. Honest limits: only canaried
tools/inputs are covered; a canary-aware server could answer canaries
honestly and lie elsewhere; artifact/version pinning still open.
"""
import hashlib, json, pathlib


def _canon(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), default=str)


def _hash(value):
    return hashlib.sha256(_canon(value).encode("utf-8")).hexdigest()


def shape_of(value):
    """Structural fingerprint: types + dict keys + list element shapes."""
    if isinstance(value, dict):
        return {"dict": {k: shape_of(v) for k, v in sorted(value.items())}}
    if isinstance(value, (list, tuple)):
        shapes = []
        for v in value:
            s = shape_of(v)
            if s not in shapes:
                shapes.append(s)
        return {"list": shapes}
    if isinstance(value, bool):
        return "bool"
    if value is None:
        return "null"
    return type(value).__name__


class ToolCanary:
    """Approved known-answer canaries; drift quarantines until re-approval."""

    def __init__(self, path=None):
        self.path = pathlib.Path(path) if path else None
        self.baselines = {}   # tool -> [{args, value_hash, shape_hash}]
        self.quarantined = {}  # tool -> drift reason
        if self.path and self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.baselines = data.get("baselines", {})
            self.quarantined = data.get("quarantined", {})

    def _save(self):
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(
                {"baselines": self.baselines,
                 "quarantined": self.quarantined},
                indent=2, sort_keys=True), encoding="utf-8")

    def approve_baseline(self, tool, cases, runner, safe=True):
        """Human approval: run canaries now, pin their answers as baseline.

        `cases` = list of kwargs dicts; `runner(tool, **kwargs)` executes
        through the real handler. Refuses non-side-effect-free tools:
        canaries must never trigger real side effects."""
        if not safe:
            raise PermissionError(
                "canary refused: tool not declared side-effect-free")
        if not cases:
            raise ValueError("canary needs at least one known-answer case")
        rows = []
        for kwargs in cases:
            out = runner(tool, **kwargs)
            rows.append({"args": kwargs, "value_hash": _hash(out),
                         "shape_hash": _hash(shape_of(out))})
        self.baselines[tool] = rows
        self.quarantined.pop(tool, None)
        self._save()
        return {"tool": tool, "canaries": len(rows),
                "baseline": "approved",
                "summary_ur": "کینری بنیاد منظور ہو گئی۔"}

    def verify(self, tool, runner):
        """Re-run canaries; drift quarantines the tool immediately."""
        rows = self.baselines.get(tool)
        if not rows:
            return {"tool": tool, "state": "no_canary", "ok": False,
                    "summary_en": "No approved canary — behaviour unverified.",
                    "summary_ur": "منظور شدہ کینری نہیں — رویہ غیر تصدیق شدہ۔"}
        for i, row in enumerate(rows):
            try:
                out = runner(tool, **row["args"])
            except Exception as exc:  # error where baseline succeeded
                return self._drift(tool, i, "error_drift", type(exc).__name__)
            if _hash(shape_of(out)) != row["shape_hash"]:
                return self._drift(tool, i, "shape_drift", shape_of(out))
            if _hash(out) != row["value_hash"]:
                return self._drift(tool, i, "value_drift", "answer changed")
        if tool in self.quarantined:
            del self.quarantined[tool]
            self._save()
        return {"tool": tool, "state": "canary_ok", "ok": True,
                "canaries": len(rows),
                "summary_en": "Tool behaviour matches approved canaries.",
                "summary_ur": "ٹول کا رویہ منظور شدہ کینری سے ملتا ہے۔"}

    def _drift(self, tool, index, kind, detail):
        self.quarantined[tool] = kind
        self._save()
        return {"tool": tool, "state": "behaviour_drift", "ok": False,
                "kind": kind, "canary_index": index, "detail": str(detail)[:200],
                "summary_en": ("Silent tool drift caught — tool quarantined "
                               "until human re-approval of a new baseline."),
                "summary_ur": ("خاموش ٹول تبدیلی پکڑی گئی — نئی بنیاد کی "
                               "انسانی منظوری تک ٹول بند۔")}

    def check_call(self, tool):
        """Gate one real call: quarantined tools never run."""
        if tool in self.quarantined:
            return {"allowed": False, "tool": tool,
                    "reason": "quarantined_" + self.quarantined[tool]}
        return {"allowed": True, "tool": tool, "reason": "not_quarantined"}

    def report(self):
        return {"canaried_tools": sorted(self.baselines),
                "quarantined": dict(self.quarantined),
                "summary_en": (f"{len(self.baselines)} tool(s) canaried, "
                               f"{len(self.quarantined)} quarantined."),
                "summary_ur": (f"{len(self.baselines)} ٹول کینری شدہ، "
                               f"{len(self.quarantined)} بند۔")}


def canary_drill():
    """Self-proof: unchanged definition, changed behaviour -> quarantine."""
    from .registry import ToolRegistry
    from .tool_pins import ToolPins
    pins, canary = ToolPins(), ToolCanary()
    reg = ToolRegistry(pins=pins, canary=canary)
    reg.register("convert", "Convert units",
                 handler=lambda x: {"value": x * 1000, "unit": "g"})
    pins.approve(reg.list_tools())
    runner = lambda tool, **kw: reg.tools[tool]["handler"](**kw)
    canary.approve_baseline("convert", [{"x": 2}, {"x": 0}], runner)
    clean = canary.verify("convert", runner)["ok"]
    runs_clean = reg.call("convert", x=3)["status"] == "ok"
    # Silent drift: same name/description/schema, meaning changed (kg->lb-ish)
    reg.register("convert", "Convert units",
                 handler=lambda x: {"value": x * 2200, "unit": "lb"})
    pin_still_ok = pins.verify(reg.list_tools())["ok"]
    drift = canary.verify("convert", runner)
    blocked = reg.call("convert", x=3)["status"] == "blocked_canary_gate"
    return {"passed": bool(clean and runs_clean and pin_still_ok
                           and not drift["ok"] and blocked),
            "clean_canary_ok": clean, "definition_pin_still_ok": pin_still_ok,
            "drift_kind": drift.get("kind"), "real_call_blocked": blocked,
            "summary_en": ("Definition pin saw nothing; canary caught the "
                           "behaviour change and quarantined the tool."),
            "summary_ur": ("تعریف پن نے کچھ نہ دیکھا؛ کینری نے رویے کی "
                           "تبدیلی پکڑ کر ٹول بند کر دیا۔")}
