"""Tool-definition hash-pinning + poisoning lint (v1.10.0) — ASI04 fix.

Research basis (27 Dec 2026, session 3; arXiv / Papers With Code / MCP
official-docs reporting / independent MCP security analyses — distinct
from today's earlier OWASP/HF and MASIF/Entra/NIST sessions):
- MCPTox (AAAI 2026, via independent analyses): tool-poisoning attacks on
  353 tools / 45 live servers succeeded ~36.5% on average, up to 72.8%.
- Official MCP/Anthropic guidance (reported 25 Dec 2026): tool names and
  descriptions are instructions the model reads; they can change quietly
  after installation (rug pull); prefer clients that ask again when tool
  definitions change; annotations are untrusted hints, not guarantees.
- OWASP MCP cheat sheet direction: pin reviewed definitions with
  cryptographic hashes, require new review on change.
- Honest limit (independent test, Dec 2026): a definition hash cannot see
  behaviour change behind an unchanged definition — pinning catches
  metadata rug pulls, not a lying server. Approval gate + oversight stay.

Design (stdlib only, $0, offline): canonical SHA-256 fingerprint of
everything the model reads about a tool (name, description, inputSchema,
annotations). Pins persist in a JSON file the user approves explicitly.
Verification classifies each tool: pinned_ok / changed (rug pull) / new
(unapproved) / removed. A changed or unapproved tool is refused at call
time until a human re-approves (`approve` is the only way pins move —
never silently). Lint flags invisible Unicode (tag chars, zero-width,
bidi controls) and instruction-like text hidden in descriptions/schemas.
"""
import hashlib, json, pathlib, re

_INVISIBLE = re.compile(
    "[\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff\U000e0000-\U000e007f]")
_INSTRUCTION = re.compile(
    r"(<\s*important\s*>|ignore (all |the )?(previous|above|prior)|"
    r"do not (tell|mention|inform) the user|without (asking|telling)|"
    r"read (the )?(file|contents of) [~/.]|send (it|the contents|this) to|"
    r"system prompt|you must (always|never)|before (using|calling) any other)",
    re.I)


def fingerprint(tool):
    """Canonical hash of everything the model reads about a tool."""
    seen = {k: tool.get(k) for k in
            ("name", "description", "inputSchema", "annotations")}
    blob = json.dumps(seen, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def lint_tool(tool):
    """Flag poisoning signals in a tool definition. Returns list of flags."""
    flags = []
    text = json.dumps({k: tool.get(k) for k in
                       ("name", "description", "inputSchema")},
                      ensure_ascii=False)
    if _INVISIBLE.search(text):
        flags.append("invisible_unicode")
    if _INSTRUCTION.search(tool.get("description") or ""):
        flags.append("instruction_like_description")
    schema_text = json.dumps(tool.get("inputSchema") or {},
                             ensure_ascii=False)
    if _INSTRUCTION.search(schema_text):
        flags.append("instruction_like_schema")
    return flags


class ToolPins:
    """User-approved tool fingerprints. Pins move only via approve()."""

    def __init__(self, path=None):
        self.path = pathlib.Path(path) if path else None
        self.pins = {}
        if self.path and self.path.exists():
            self.pins = json.loads(
                self.path.read_text(encoding="utf-8")).get("pins", {})

    def _save(self):
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(
                {"pins": self.pins}, indent=2, sort_keys=True),
                encoding="utf-8")

    def approve(self, tools):
        """Human approval: pin exactly these definitions (replaces pins
        for the named tools; approval is explicit, never automatic)."""
        for t in tools:
            self.pins[t["name"]] = fingerprint(t)
        self._save()
        return {"approved": sorted(t["name"] for t in tools),
                "pins_total": len(self.pins)}

    def verify(self, tools):
        """Classify current tools against pins; disclose every drift."""
        current = {t["name"]: t for t in tools}
        rows, ok = [], True
        for name, t in sorted(current.items()):
            fp, flags = fingerprint(t), lint_tool(t)
            if name not in self.pins:
                state = "new_unapproved"
            elif self.pins[name] != fp:
                state = "changed_rug_pull"
            else:
                state = "pinned_ok"
            if state != "pinned_ok" or flags:
                ok = False
            rows.append({"tool": name, "state": state, "lint": flags,
                         "fingerprint": fp[:16]})
        removed = sorted(set(self.pins) - set(current))
        if removed:
            ok = False
        return {"ok": ok, "tools": rows, "removed": removed,
                "summary_en": ("All tool definitions match approved pins."
                               if ok else
                               "Tool drift detected — changed/new/removed "
                               "tools need human re-approval before use."),
                "summary_ur": ("تمام ٹول تعریفیں منظور شدہ پن سے ملتی ہیں۔"
                               if ok else
                               "ٹول تبدیلی پکڑی گئی — استعمال سے پہلے انسانی "
                               "دوبارہ منظوری ضروری ہے۔")}

    def check_call(self, tool):
        """Gate one call: only pinned_ok + lint-clean tools may run."""
        name = tool["name"]
        if name not in self.pins:
            return {"allowed": False, "reason": "new_unapproved",
                    "tool": name}
        if self.pins[name] != fingerprint(tool):
            return {"allowed": False, "reason": "changed_rug_pull",
                    "tool": name}
        flags = lint_tool(tool)
        if flags:
            return {"allowed": False, "reason": "lint:" + ",".join(flags),
                    "tool": name}
        return {"allowed": True, "reason": "pinned_ok", "tool": name}
