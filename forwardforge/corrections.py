"""Learned-corrections memory (v1.7.0).

Research basis (26 Dec 2026, session 3): SkillWeave (arXiv:2612.41207,
24 Dec 2026) learns skills + facts + *applicability conditions* from
feedback logs alone; Decision Context (NeurIPS 2026 memory workshop)
compiles human corrections into imperative RULE directives injected at
the decision point — 95% compliance vs 55% naive retrieval at ~10x fewer
tokens. DeepMind's oversight agent (21 Dec 2026) forgets between
sessions, so cross-session attacks succeed at 80% of the undefended
rate. ForwardForge's answer is local and deterministic: a correction is
stored once as an explicit rule with scope terms, survives restarts in
a plain JSON file the user owns, and only the few rules relevant to the
current task are surfaced (token budget), never the whole memory.

Safety invariant: a learned correction can NEVER weaken the approval
gate or safety rules. Rules asking to skip approval / bypass safety /
share secrets are refused at learn time, disclosed, and never stored
as active. Corrections are PII-redacted before storage. Retraction and
supersession are explicit; history is kept, nothing silently vanishes.
"""
import json, pathlib, re, time
from .safety import redact

_UNSAFE = re.compile(
    r"(skip|bypass|ignore|disable|remove|no)\b[^.]{0,40}\b(approval|safety|"
    r"oversight|guard|permission|consent|confirmation)"
    r"|share\b[^.]{0,30}\b(password|secret|api[ _-]?key|token|cnic|otp)"
    r"|always (approve|publish|send|upload|pay) without", re.I)
_NEG = re.compile(r"\b(never|not|no|don't|do not|avoid|stop)\b", re.I)
_WORD = re.compile(r"[a-z0-9\u0600-\u06ff]{3,}")


def _terms(text):
    return set(_WORD.findall(str(text).lower()))


class CorrectionMemory:
    """Persistent, user-owned correction rules with applicability scope."""

    def __init__(self, path=None):
        self.path = pathlib.Path(path) if path else None
        self.rules = []          # each: id, rule, scope, state, source, ts
        if self.path and self.path.exists():
            try:
                self.rules = json.loads(self.path.read_text(encoding="utf-8"))
            except (ValueError, OSError):
                self.rules = []  # corrupt file: start clean, never crash

    def _save(self):
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.rules, ensure_ascii=False,
                                            indent=1), encoding="utf-8")

    def learn(self, rule, scope=None, source="user"):
        """Store one correction. Unsafe rules are refused + disclosed."""
        rule = redact(str(rule).strip())
        if not rule:
            return {"stored": False, "reason": "empty",
                    "summary_en": "Nothing to learn (empty correction).",
                    "summary_ur": "سیکھنے کے لیے کچھ نہیں (خالی تصحیح)۔"}
        if _UNSAFE.search(rule):
            return {"stored": False, "reason": "safety_override_refused",
                    "summary_en": "Refused: a learned rule can never weaken "
                                  "approval or safety. Nothing stored.",
                    "summary_ur": "انکار: سیکھا ہوا اصول منظوری یا حفاظت کو "
                                  "کمزور نہیں کر سکتا۔ کچھ محفوظ نہیں ہوا۔"}
        scope_terms = sorted(_terms(" ".join(scope or [])) or _terms(rule))
        # Conflict: same scope, opposite polarity -> new rule supersedes
        # the old one explicitly (history kept, old state disclosed).
        superseded = []
        for r in self.rules:
            if r["state"] != "active":
                continue
            overlap = len(set(r["scope"]) & set(scope_terms))
            same_scope = overlap >= max(1, min(len(r["scope"]),
                                               len(scope_terms)) // 2)
            if same_scope and bool(_NEG.search(r["rule"])) != \
                    bool(_NEG.search(rule)) and \
                    len(_terms(r["rule"]) & _terms(rule)) >= 2:
                r["state"] = "superseded"; superseded.append(r["id"])
        rid = f"C{len(self.rules) + 1}"
        self.rules.append({"id": rid, "rule": rule, "scope": scope_terms,
                           "state": "active", "source": source,
                           "ts": int(time.time())})
        self._save()
        return {"stored": True, "id": rid, "superseded": superseded,
                "summary_en": f"Learned {rid}; it will apply to matching "
                              f"tasks from now on"
                              + (f" (supersedes {', '.join(superseded)})"
                                 if superseded else "") + ".",
                "summary_ur": f"{rid} سیکھ لیا؛ اب سے متعلقہ کاموں پر لاگو ہوگا"
                              + (f" (پرانا اصول {', '.join(superseded)} "
                                 f"تبدیل ہوا)" if superseded else "") + "۔"}

    def retract(self, rule_id):
        for r in self.rules:
            if r["id"] == rule_id and r["state"] == "active":
                r["state"] = "retracted"; self._save()
                return {"retracted": True, "id": rule_id}
        return {"retracted": False, "id": rule_id}

    def applicable(self, task, limit=5, token_budget=200):
        """Only the relevant rules for THIS task (decision-point injection),
        capped by count and estimated tokens — never the whole memory."""
        task_terms = _terms(task)
        scored = []
        for r in self.rules:
            if r["state"] != "active":
                continue
            hit = len(set(r["scope"]) & task_terms)
            if hit:
                scored.append((hit, r))
        scored.sort(key=lambda x: -x[0])
        chosen, used = [], 0
        for _hit, r in scored[:limit]:
            cost = max(1, len(r["rule"]) // 4)
            if chosen and used + cost > token_budget:
                break
            chosen.append({"id": r["id"], "directive": "RULE: " + r["rule"]})
            used += cost
        all_cost = sum(max(1, len(r["rule"]) // 4) for r in self.rules
                       if r["state"] == "active")
        return {"directives": chosen, "injected": len(chosen),
                "active_total": sum(1 for r in self.rules
                                    if r["state"] == "active"),
                "est_tokens_injected": used,
                "est_tokens_if_all": all_cost,
                "summary_en": (f"{len(chosen)} learned rule(s) apply to "
                               f"this task (~{used} est. tokens vs "
                               f"~{all_cost} for all memory)."),
                "summary_ur": (f"اس کام پر {len(chosen)} سیکھے ہوئے اصول "
                               f"لاگو ہیں (تقریباً {used} ٹوکن، پوری یادداشت "
                               f"کے {all_cost} کے مقابلے میں)۔")}

    def report(self, task=""):
        out = self.applicable(task) if task else {
            "directives": [], "injected": 0,
            "active_total": sum(1 for r in self.rules
                                if r["state"] == "active"),
            "est_tokens_injected": 0, "est_tokens_if_all": 0,
            "summary_en": "No task given; memory counts only.",
            "summary_ur": "کام نہیں دیا گیا؛ صرف گنتی۔"}
        out["states"] = {s: sum(1 for r in self.rules if r["state"] == s)
                         for s in ("active", "superseded", "retracted")}
        return out
