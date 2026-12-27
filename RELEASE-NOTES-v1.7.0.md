# ForwardForge AI v1.7.0 — learned-corrections memory (correct once, remembered)

Correct ForwardForge once and it remembers — across sessions, offline, $0.
Research basis (26 Dec 2026): SkillWeave (arXiv:2612.41207) learns skills,
facts and applicability conditions from feedback alone; Decision Context
(NeurIPS 2026 memory workshop) compiles corrections into RULE directives
injected at the decision point (95% vs 55% compliance, ~10x fewer tokens);
DeepMind's oversight agent forgets between sessions (cross-session attacks
at 80% of undefended rate) — ForwardForge memory persists in a user-owned
local JSON file instead.

## What's new
- `forwardforge/corrections.py`: each correction stored as an explicit rule
  with scope terms; only rules relevant to the current task surface
  (count + token capped), never the whole memory.
- Safety invariant: a learned rule can NEVER weaken approval/safety —
  "skip approval"-style rules are refused at learn time and disclosed.
- Conflicts supersede explicitly (history kept); retraction is explicit;
  PII is redacted before storage.
- CLI: `learn "rule" --scope clinic,invoice`, `rules "task"`,
  `retract-rule C1`. Every run status carries `learned_corrections`
  (EN + اردو summary); `cli eval` proves it with measured numbers.
- Tests: 126/126 pass (120 baseline + 6 new). Free mode untouched:
  no network, no key, approval gate unchanged.

## Update pack (approval-first, nothing auto-installs)
- PWA/browser: service-worker cache versioned from VERSION (1.7.0);
  "Update available / نئی اپڈیٹ" banner → tap → reload on user approval.
- Android (Termux): `bash forwardforge-android.sh update` asks y first;
  APK wrapper loads server UI so the PWA banner also applies.
- Desktop: `python -m forwardforge.cli update` (backup + approval prompt,
  rollback kept). `update-manifest.json` bumped to 1.7.0.
- GitHub release: draft notes = this file; upload only in the scheduled
  GitHub window. Honest limit: relevance is keyword-scope matching,
  labelled as such; no model summarization, no cloud memory.
