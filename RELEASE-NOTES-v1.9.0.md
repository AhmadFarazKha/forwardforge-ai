# ForwardForge AI v1.9.0 — Signed, taint-labelled inter-agent messages (ASI07 fix)

Research basis (27 Dec 2026, session 2): MASIF prompt-infection design
(untrusted data loses its label between agents; opaque references + global
taint tracking, ≤0.6% attack success vs up to 61.2% undefended), FIDES
information-flow control (labels travel with data, deterministic policy
outside the model), A2A v1.0 signed Agent Cards (signature proves
authorship/integrity, not that content is safe — taint still required),
Microsoft Entra Agent ID / NIST agent-identity tenets (an agent's activity
must be distinguishable from its user's).

## What's new
- `forwardforge/message_bus.py` + signed envelopes in the SQLite store:
  every inter-agent message is HMAC-SHA256-signed under a per-install key
  (0600 file beside the DB, never in DB/repo) and hash-chained per run —
  editing a body, upgrading a taint label, or deleting a row breaks
  verification and is disclosed by message id.
- Taint lattice trusted < derived < untrusted inside the signature;
  web/tool/skill/external sources force untrusted; forwarding joins taints
  (labels never wash off). Executor handoffs are labelled derived.
- Agent-facing view replaces untrusted/legacy bodies with opaque
  references (`ffmsg://<id>/<hash>`); attacker text never enters a trusted
  agent's context verbatim. Human local log keeps the labelled original.
- Legacy unsigned rows verify as unverified and are counted, never trusted.
- OWASP self-audit ASI07 now probes the real bus: **7/10 covered,
  3/10 partial** (ASI03 per-agent tokens, ASI04 tool hash-pinning,
  ASI10 fleet kill-switch remain named gaps).
- CLI: `verify-messages`; `messages` shows taint + verified per row;
  `message_integrity` (EN + اردو) on every run status; eval proof in
  `cli eval` (`message_bus`).
- Tests: 137/137 pass (130 baseline + 7 new in `tests/test_message_bus.py`).

## Update pack (approval-first, nothing auto-installs)
- PWA/browser: service-worker cache versioned from VERSION (1.9.0);
  "Update available / نئی اپڈیٹ" banner → tap → reload on user approval.
- Android (Termux): `bash forwardforge-android.sh update` asks y first;
  APK wrapper loads the server UI so the PWA banner also applies.
- Desktop: `python -m forwardforge.cli update` (backup + approval prompt,
  rollback kept). `update-manifest.json` bumped to 1.9.0.
- GitHub release: draft notes = this file; upload only in the scheduled
  GitHub window. Honest limit: per-install HMAC tamper-evidence, not
  per-agent asymmetric identity/PKI; a host attacker with DB + key file
  can forge. Free mode untouched: no network, no key, $0.
