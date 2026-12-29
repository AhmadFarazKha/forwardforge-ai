# ForwardForge AI v1.10.0 — Tool-definition hash-pinning (ASI04)

Research session 3 of 3, 27 Dec 2026 (arXiv / Papers With Code / official
MCP-docs reporting / independent MCP security analyses; distinct from
today's earlier sessions). $0 spent, offline, stdlib only.

## What's new
- `forwardforge/tool_pins.py`: canonical SHA-256 fingerprint of everything
  the model reads about a tool (name, description, inputSchema,
  annotations); user-approved pins persisted to `tool-pins.json`; pins
  move only via explicit human approval, never silently.
- Verification classifies every tool: `pinned_ok` / `changed_rug_pull` /
  `new_unapproved` / removed — all drift disclosed (EN + اردو).
- Call gate in `ToolRegistry`: changed, unapproved, or lint-flagged tools
  are refused (`blocked_pin_gate`) until re-approved.
- Poisoning lint: invisible Unicode (tag chars U+E0000–U+E007F,
  zero-width, bidi controls) and instruction-like text hidden in
  descriptions/schemas.
- CLI: `python -m forwardforge.cli tools` (inspect/verify) and
  `... pin-tools` (explicit approval). OWASP ASI04 probe now runs the
  real pin gate; `cli eval` carries the proof.
- Tests: 145/145 pass (137 baseline + 8 new `tests/test_tool_pins.py`).
  OWASP self-audit: 7/10 covered, 3/10 partial — ASI04 gap narrowed to
  behaviour-change/artifact pinning (named honestly, not hidden).

## Why (measured research)
MCPTox (AAAI 2026): tool-poisoning succeeded ~36.5% on average (up to
72.8%) across 353 tools / 45 live servers. Official MCP guidance: tool
definitions are instructions the model reads and can change quietly after
approval; clients should ask again on change. Honest limit: a definition
hash cannot see behaviour change behind an unchanged definition.

## Update (approval-first, never silent)
- PWA/browser/Pages: service-worker cache is versioned from VERSION;
  "Update available / نئی اپڈیٹ" banner → tap → reload.
- Android (Termux): `bash forwardforge-android.sh update` (asks first).
- Android APK: install newer APK over old; PWA banner also applies.
- Desktop: `python -m forwardforge.cli update` (backup + approval +
  rollback kept). `update-manifest.json` bumped to 1.10.0.

Status: prepared + tested locally; upload only in the scheduled GitHub
window. No earnings claimed; revenue angle = rug-pull-proof tool trust
for productized agent services / clinic automation.
