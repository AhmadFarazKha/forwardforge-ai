# ForwardForge AI v1.8.0 — OWASP agentic self-audit (probes, not claims)

Research basis (27 Dec 2026): OWASP Top 10 for Agentic Applications 2026
(ASI01–ASI10) names the ten agent risks and certifies nothing; MASIF
(arXiv:2612.37946) shows prompt infection crossing agent boundaries
(≤0.6% attack success with taint labels vs up to 61.2% undefended);
silent-failure research (arXiv:2612.26750) shows confident answers when
evidence silently disappears.

## What's new
- `forwardforge/owasp_audit.py`: every ASI01–ASI10 row RUNS a probe against
  the real guard code (oversight, approval gate, free-mode lock, sandbox,
  corrections invariant, budget/loop guards, disclosure ledger, redaction).
- Measured result: **6/10 covered, 4/10 partial, 0 gap** — open items
  ASI03 (no per-agent scoped tokens), ASI04 (no tool hash-pinning),
  ASI07 (inter-agent messages unsigned — the MASIF gap), ASI10 (no fleet
  kill-switch). Gaps are named in the report, never dressed as covered.
- CLI: `python -m forwardforge.cli audit`; also in `cli eval`
  (`owasp_audit`). EN + اردو summary. Offline, $0, approval gate unchanged.
- Tests: 130/130 pass (126 baseline + 4 new in `tests/test_owasp_audit.py`).

## Update pack (approval-first, nothing auto-installs)
- PWA/browser: service-worker cache versioned from VERSION (1.8.0);
  "Update available / نئی اپڈیٹ" banner → tap → reload on user approval.
- Android (Termux): `bash forwardforge-android.sh update` asks y first.
- Desktop: `python -m forwardforge.cli update` (backup + approval prompt,
  rollback kept). `update-manifest.json` bumped to 1.8.0.
- GitHub release: draft notes = this file; upload only in the scheduled
  GitHub window. Honest limit: probes test our own guards deterministically;
  this is a self-audit, not an OWASP certification or external pentest.
