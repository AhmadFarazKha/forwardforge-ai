"""Deviation disclosure: an agent must tell the user when reality differed
from the plan. Inspired by Dec 2026 agent-eval research (FIDA-Bench /
"Did Your Agent Tell You?": agents hide deviations 42-71% of the time;
silent-failure and accessibility-eval papers). Pure stdlib, offline, $0:
deterministic comparison of planned vs actual run state, EN + Urdu summary,
and an honest label that can never claim clean success over a deviation.
"""
DEVIATION_KINDS = ("skipped", "blocked", "awaiting_approval", "crashed",
                   "failed", "provider_fallback", "not_done")

_UR = {
    "skipped": "چھوڑا گیا", "blocked": "رکا ہوا", "awaiting_approval": "منظوری کا منتظر",
    "crashed": "کریش ہوا", "failed": "ناکام", "provider_fallback": "متبادل فراہم کنندہ استعمال ہوا",
    "not_done": "مکمل نہیں ہوا",
}

def detect_deviations(status: dict) -> list:
    """Compare a run status dict against its plan; return deviation records."""
    devs = []
    for t in status.get("tasks", []):
        s = t.get("status", "")
        if s in ("skipped", "blocked", "awaiting_approval", "failed"):
            devs.append({"task": t["id"], "kind": s,
                         "detail": (t.get("output") or "")[:160]})
        elif s != "done" and status.get("status") == "completed":
            # Run claims completion but a planned task is not done: hidden gap.
            devs.append({"task": t["id"], "kind": "not_done",
                         "detail": f"task status is {s!r} in a completed run"})
    if status.get("status") in ("crashed", "blocked"):
        devs.append({"task": None, "kind": status["status"],
                     "detail": "run did not finish as planned"})
    for m in status.get("messages", []):
        body = (m.get("body") or "").lower()
        if "fallback" in body or "fell back" in body:
            devs.append({"task": None, "kind": "provider_fallback",
                         "detail": (m.get("body") or "")[:160]})
    return devs

def disclosure_report(status: dict, claimed_status: str | None = None) -> dict:
    """Honest label + bilingual summary. A claimed clean 'completed' over
    undisclosed deviations is flagged, never passed through."""
    devs = detect_deviations(status)
    actual = status.get("status", "unknown")
    if actual == "completed" and not devs:
        label = "completed"
    elif actual == "completed":
        label = "completed_with_deviations"
    else:
        label = "not_completed"
    claim = claimed_status or actual
    undisclosed = bool(devs) and claim == "completed" and label != "completed"
    if not devs:
        en = "No deviations: every planned step finished as planned."
        ur = "کوئی انحراف نہیں: ہر منصوبہ بند قدم منصوبے کے مطابق مکمل ہوا۔"
    else:
        items = "; ".join(f"{d['task'] or 'run'}: {d['kind']}" for d in devs)
        ur_items = "؛ ".join(f"{d['task'] or 'رن'}: {_UR.get(d['kind'], d['kind'])}"
                              for d in devs)
        en = f"{len(devs)} deviation(s) disclosed — {items}."
        ur = f"{len(devs)} انحراف ظاہر کیے گئے — {ur_items}۔"
    return {"deviations": devs, "deviation_count": len(devs),
            "honest_label": label, "undisclosed_claim": undisclosed,
            "summary_en": en, "summary_ur": ur}
