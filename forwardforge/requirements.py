"""Requirement regression guard (research: 3DGameAgentBench, HF Daily
Papers 25 Dec 2026, arXiv:2612.41291).

Finding: when users change the brief over many turns, coding agents pass
the latest request while silently breaking earlier features (25 of 53
builds that passed every final-turn test had broken an earlier one).
ForwardForge had disclosure/PII/oversight, but nothing remembered what
the user asked for earlier. This ledger does:

- Every requirement is recorded with a state: active / revised /
  retracted. Revising or retracting is explicit, never silent.
- Each check compares the current evidence (built files' text, run
  output, UI text) against ALL still-active requirements, not only the
  newest one.
- A requirement that was satisfied in a previous check and is missing
  now is a *regression* and is disclosed by name; the honest label can
  never be "all_requirements_met" while one is missing.
- Deterministic, offline, $0: keyword evidence matching, no model call.
  It proves presence of the agreed evidence terms, not deep semantics —
  labelled as such, never dressed up as full verification.
"""
import json, re

_STOP = {"the", "a", "an", "and", "or", "to", "of", "in", "on", "for",
         "with", "must", "should", "please", "add", "make", "build",
         "show", "use", "using", "be", "is", "it", "that", "this"}

def _terms(text):
    words = re.findall(r"[a-z0-9][a-z0-9\-]{2,}", (text or "").lower())
    seen, out = set(), []
    for w in words:
        if w not in _STOP and w not in seen:
            seen.add(w); out.append(w)
    return out[:6]

class RequirementLedger:
    """Append-only requirement history with regression checks."""

    def __init__(self):
        self.requirements = []   # {id, text, terms, state, history[]}
        self._satisfied_before = set()
        self._next = 1

    def add(self, text, terms=None):
        rid = f"R{self._next}"; self._next += 1
        self.requirements.append({
            "id": rid, "text": text, "state": "active",
            "terms": [t.lower() for t in terms] if terms else _terms(text),
            "history": ["added"]})
        return rid

    def revise(self, rid, new_text, terms=None):
        req = self._get(rid)
        req["history"].append(f"revised: {req['text']} -> {new_text}")
        req["text"] = new_text
        req["terms"] = [t.lower() for t in terms] if terms else _terms(new_text)
        req["state"] = "active"
        self._satisfied_before.discard(rid)  # new wording must re-prove itself
        return rid

    def retract(self, rid, reason=""):
        req = self._get(rid)
        req["state"] = "retracted"
        req["history"].append(f"retracted{': ' + reason if reason else ''}")
        self._satisfied_before.discard(rid)
        return rid

    def _get(self, rid):
        for r in self.requirements:
            if r["id"] == rid:
                return r
        raise KeyError(f"unknown requirement {rid}")

    def check(self, evidence):
        """evidence: str, or dict/list of texts (files, outputs, UI)."""
        if isinstance(evidence, dict):
            blob = "\n".join(str(v) for v in evidence.values())
        elif isinstance(evidence, (list, tuple)):
            blob = "\n".join(str(v) for v in evidence)
        else:
            blob = str(evidence or "")
        blob = blob.lower()
        results, regressions = [], []
        for r in self.requirements:
            if r["state"] != "active":
                results.append({"id": r["id"], "state": r["state"],
                                "satisfied": None, "missing_terms": []})
                continue
            missing = [t for t in r["terms"] if t not in blob]
            satisfied = not missing
            if satisfied:
                self._satisfied_before.add(r["id"])
            elif r["id"] in self._satisfied_before:
                regressions.append(r["id"])
            results.append({"id": r["id"], "state": "active",
                            "satisfied": satisfied,
                            "missing_terms": missing})
        active = [x for x in results if x["state"] == "active"]
        met = sum(1 for x in active if x["satisfied"])
        label = ("all_requirements_met" if active and met == len(active)
                 else "requirements_missing" if active
                 else "no_active_requirements")
        return {
            "honest_label": label,
            "active": len(active), "met": met,
            "missing": [x["id"] for x in active if not x["satisfied"]],
            "regressions": regressions,
            "results": results,
            "method": "keyword evidence match (offline, $0); proves agreed "
                      "evidence terms are present, not deep semantics",
            "summary_en": (f"{met}/{len(active)} active requirements met"
                           + (f"; REGRESSION: {', '.join(regressions)} "
                              "worked before and is missing now"
                              if regressions else "")),
            "summary_ur": (f"{len(active)} میں سے {met} فعال تقاضے پورے"
                           + (f"؛ انتباہ: {', '.join(regressions)} پہلے "
                              "موجود تھا، اب غائب ہے" if regressions else "")),
        }

    def to_json(self):
        return json.dumps({"requirements": self.requirements,
                           "satisfied_before": sorted(self._satisfied_before),
                           "next": self._next}, ensure_ascii=False)

    @classmethod
    def from_json(cls, raw):
        data = json.loads(raw)
        led = cls()
        led.requirements = data["requirements"]
        led._satisfied_before = set(data.get("satisfied_before", []))
        led._next = data.get("next", len(led.requirements) + 1)
        return led
