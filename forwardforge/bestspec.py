"""Best-of-all-platforms layer (filtered from Muse / Claude / OpenAI /
Gemini / Grok — see PLATFORM-COMPARISON.md).

Implements the feasible best specifications locally and free:
- Memory & rules store (Claude CLAUDE.md / Muse memory pattern): user rules
  the planner must obey, stored on the user's own PC, editable, forgettable.
- Deep-research mode (Gemini/OpenAI pattern): plan -> sources -> synthesis
  outline with citation slots; free mode produces the structured brief and
  source checklist, boost mode fills it with a plugged-in model.
- Connector gallery (Muse connectors / MCP pattern): honest status per
  connector (real / roadmap), approval + dry-run policy per connector.
- Computer-use vision loop demo (Claude/OpenAI computer-use pattern, safe
  version): observe screenshot -> detect elements -> verify -> report.
  Vision VERIFIES; it never blindly clicks.
"""
import json, pathlib, time

# ---------------------------------------------------------------- memory
class MemoryStore:
    """User rules/memory on their own PC. Add, list, forget — no cloud."""
    def __init__(self, home):
        self.path = pathlib.Path(home) / "memory.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._data = self._load()

    def _load(self):
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return {"rules": [], "facts": []}

    def _save(self):
        self.path.write_text(json.dumps(self._data, ensure_ascii=False, indent=2),
                             encoding="utf-8")

    def add_rule(self, text):
        text = str(text).strip()[:300]
        if text and text not in self._data["rules"]:
            self._data["rules"].append(text); self._save()
        return self._data["rules"]

    def forget_rule(self, text):
        self._data["rules"] = [r for r in self._data["rules"] if r != text]
        self._save(); return self._data["rules"]

    def add_fact(self, key, value):
        self._data["facts"] = [f for f in self._data["facts"] if f["key"] != key]
        self._data["facts"].append({"key": str(key)[:80], "value": str(value)[:300],
                                    "ts": time.time()})
        self._save(); return self._data["facts"]

    def rules(self): return list(self._data["rules"])
    def facts(self): return list(self._data["facts"])

    def planner_context(self):
        """Rules injected into every plan (the CLAUDE.md / memory pattern)."""
        if not self._data["rules"]:
            return ""
        return "User rules (must obey): " + "; ".join(self._data["rules"])

# ---------------------------------------------------------------- research
def deep_research_brief(topic, audience="general", language="en"):
    """Gemini/OpenAI Deep Research pattern, free-mode structured brief."""
    topic = str(topic).strip()[:200] or "untitled topic"
    return {
        "topic": topic, "audience": audience, "language": language,
        "mode": "deep-research",
        "steps": [
            "1. Plan: break the question into sub-questions",
            "2. Sources: official docs first, then reputable secondary sources",
            "3. Compare: table of parameters with evidence per cell",
            "4. Weaknesses: what each option gets wrong, with sources",
            "5. Synthesis: ranked recommendation + honest limits",
            "6. Citations: every factual claim carries its source link",
        ],
        "source_checklist": ["official documentation", "pricing page",
                             "changelog/release notes", "open issues/limits",
                             "independent review"],
        "output_sections": ["Summary first", "Comparison table", "Weaknesses",
                            "Recommendation", "Honest gaps", "Sources"],
        "free_mode_note": ("Free mode produces this brief + checklist locally; "
                           "plug in Ollama or a BYO API key (boost) to fill it "
                           "with live research. No fake citations, ever."),
    }

# ---------------------------------------------------------------- connectors
CONNECTOR_GALLERY = [
    {"name": "GitHub", "status": "real", "policy": "dry-run -> approval -> execute",
     "note": "User's own token/OAuth; never stored in repo"},
    {"name": "Webhook / generic API", "status": "real",
     "policy": "dry-run -> approval", "note": "Any REST endpoint the user owns"},
    {"name": "Browser accounts (LinkedIn/Fiverr/Upwork/TikTok)",
     "status": "roadmap", "policy": "supervised, per-action approval",
     "note": "User's signed-in Chrome profile; no fake automation claims"},
    {"name": "Gmail / email", "status": "roadmap",
     "policy": "draft first, approval before send", "note": "SMTP/OAuth connector"},
    {"name": "Calendar", "status": "roadmap", "policy": "read free, write approval",
     "note": "Local scheduler is real today"},
    {"name": "MCP servers", "status": "interface-ready",
     "policy": "tools registry with schemas", "note": "Full MCP client is roadmap"},
    {"name": "Muse (Meta)", "status": "reserved slot",
     "policy": "task-pack export today",
     "note": "No public API to personal Muse agents yet — honest label"},
    {"name": "OpenAI / Gemini / Anthropic / Grok APIs", "status": "real (boost)",
     "policy": "explicit opt-in + user's own key",
     "note": "Free mode never silently calls paid APIs"},
]

def connector_gallery():
    return [dict(c) for c in CONNECTOR_GALLERY]

# ---------------------------------------------------------------- vision loop
def vision_loop_demo(seed=7):
    """Safe computer-use loop: observe -> detect -> verify -> report.
    Uses synthetic screenshots with known ground truth (labelled synthetic)."""
    from .vision import synth_ui, detect_elements, layout_shift, visual_diff
    before, truth = synth_ui(seed=seed)
    after, _ = synth_ui(seed=seed, banner=True, shift=32)  # banner + layout pushed down
    det_before, det_after = detect_elements(before), detect_elements(after)
    shift = layout_shift(before, after)
    diff = visual_diff(before, after)
    verdict = ("layout shift detected — re-verify before acting"
               if shift.get("shift_px") else "layout stable")
    return {"synthetic": True, "ground_truth_button": truth["button"],
            "detected_before": det_before, "detected_after": det_after,
            "layout_shift": shift, "visual_diff": diff, "verdict": verdict,
            "policy": "vision verifies; approval gate before any click/action"}
