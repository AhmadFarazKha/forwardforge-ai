# ForwardForge AI v1.13.0 — Tool behaviour canaries (ASI04 remainder)

Prepared locally 28 Dec 2026 (session 3 of 3). **Not uploaded yet** —
publish in the next scheduled GitHub window with the v1.13.0 tag.

## What's new
- **Silent tool drift caught:** a tool can keep its name, description and
  schema while quietly changing what it does — definition pins (v1.10.0)
  cannot see that. Human-approved known-answer **canaries** now run
  through the real handler; exact-answer hash + output-shape fingerprint
  are pinned at approval.
- **Drift quarantines, never just notifies:** value, shape or error drift
  quarantines the tool (persisted in `tool-canary.json`); real calls are
  refused (`blocked_canary_gate`) until a human re-approves a new
  baseline. EN + اردو disclosure.
- **Safe by construction:** canaries only for tools declared
  side-effect-free; a canary never triggers a real side effect.
- CLI: `canary-drill` (self-proof: pin sees nothing, canary catches the
  behaviour change, real call blocked), `canary-report`. Also in
  `cli eval` (`tool_canary`) and the OWASP ASI04 probe.
- OWASP self-audit stays honestly **9/10 covered, 1/10 partial**: ASI04
  gap narrowed to canaried-tools/inputs only, canary-aware servers, and
  artifact/version pinning (still open).
- Tests: **170/170 pass** (161 baseline + 9 new `tests/test_tool_canary.py`).

## Research basis (28 Dec 2026, session 3)
Silent tool drift (Park et al., arXiv:2612.38997, 23 Dec 2026, via
independent analyses: agents rarely self-correct even with repair
guidance); independent known-answer canary prescriptions (drift must kill
the tool, not notify the agent); MCP Audit Copilot active probing
(Devpost, 11 Dec 2026); Google DeepMind security oversight agent
(deterministic tool-boundary checks, 16–21 Dec 2026); Anthropic alignment
report (22 Dec 2026 — checks must sit on the real execution path).

## Update / auto-update pack (approval-first, never silent)
- **PWA / browser / GitHub Pages:** service-worker cache is versioned from
  VERSION; visitors see "Update available / نئی اپڈیٹ" banner, tap to
  reload. No forced reload.
- **Android (Termux):** `bash forwardforge-android.sh update` asks y/N
  before applying. **Android APK:** install newer APK over old; wrapper
  loads the server UI so the PWA banner also applies.
- **Desktop:** `python -m forwardforge.cli update` — backup first,
  approval prompt, rollback kept (`... rollback`).
- `update-manifest.json` bumped to 1.13.0 (`auto_install: false`,
  `approval_required: true`).

## Honest limits
Only canaried tools/inputs are covered; a canary-aware server could answer
canaries honestly and lie elsewhere; no artifact/version pinning yet.
Free mode untouched: no network, no key, $0 spent, approval gate unchanged.
