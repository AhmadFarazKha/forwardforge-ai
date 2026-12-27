# ForwardForge AI v1.5.0 — requirement regression guard

- **Requirement ledger** (`forwardforge/requirements.py`): every
  requirement recorded as active / revised / retracted; brief changes
  are explicit, never silent. Each check tests the current evidence
  (files/output/UI text) against ALL still-active requirements, and
  discloses by name any regression — something that worked before and
  is missing now. Honest label can never claim all-met while one is
  missing. English + اردو summary, JSON persistence across restarts.
- Research basis: 3DGameAgentBench (arXiv:2612.41291, HF Daily Papers
  25 Dec 2026) — 25 of 53 builds passing every final-turn test had
  broken an earlier feature.
- Wired into `cli eval` as a measured proof (brief change drops R1 →
  regression disclosed).
- Tests: 7/7 new pass; 105 baseline previously verified. Free mode
  untouched: offline, $0, approval gates unchanged.
- Honest limit: keyword-evidence matching proves agreed evidence terms
  are present, not deep semantic correctness.
- Status: prepared locally, not uploaded (scheduled GitHub window only).
