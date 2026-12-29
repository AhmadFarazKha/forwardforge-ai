# ForwardForge AI v1.11.0 — Per-agent scoped tokens (ASI03)

Prepared locally 28 Dec 2026, 12:21 PM PKT. Not uploaded outside the
scheduled GitHub window. Free mode untouched: $0, offline, approval
gates unchanged (irreversible actions still need human approval).

## What's new
- **Per-agent scoped short-lived tokens** (`forwardforge/agent_tokens.py`):
  HMAC-SHA256 signed tokens (max 1-hour life) whose scopes are the
  intersection sponsor ∩ agent ∩ session — never the union. A
  prompt-injected or compromised agent cannot exceed delegated authority.
- **Attenuation**: delegating to a sub-agent can only narrow scopes and
  shorten expiry (macaroon-style monotonic reduction); widening attempts
  are intersected away.
- **Per-call fail-closed check** in the tool registry (`tool:<name>`
  scope) and in the orchestrator (each subtask runs under a token for
  its capability; a revoked or incapable agent is blocked + disclosed).
  Bad signature, expiry, wrong run audience, missing scope, revoked
  token/agent all deny with a named reason (EN + اردو).
- **Revocation**: `revoke-agent` blocks new tokens and every outstanding
  token for that agent; revocations persist in a user-owned file.
- CLI: `issue-token <agent> --scope tool:terminal,cap:code`,
  `token-report`, `revoke-agent <agent>`. Token policy (no values) on
  every status; proof block in `cli eval`.
- OWASP self-audit ASI03 probe now runs the real token gate:
  **8/10 covered, 2/10 partial** (ASI04 behaviour-change, ASI10
  revocation reach into queued work — both named, not claimed).

## Research basis (28 Dec 2026)
capmas capability delegation (99.5% fewer unnecessary privileges);
Delegation Without Trust (compromised sub-agent ~1.5 vs 8,100 reachable
actions under bearer tokens); AgentGuard arXiv:2612.36688 (22 Dec);
IETF session-scoped authorization draft; VerticalExploit
arXiv:2612.08340 (agents exploited flaws in 20–64% of tasks);
HF Daily Papers 27–28 Dec (SteerGen, RSIBench carrying); OWASP ASI10 +
revocation-reach proposal (25 Dec) for the honest ASI10 limit.

## Tests
153/153 pass (145 baseline + 8 new `tests/test_agent_tokens.py`).
Eval proof: intersection-only, out-of-scope denied, expired denied,
attenuation cannot widen, revoked agent denied — all true.
CLI smoke verified: issue-token intersected `tool:web_search` away for
Coder; audit 8/10 covered, 2/10 partial.

## Honest limits
Per-install HMAC, not per-agent asymmetric PKI or an external IdP; a
host attacker holding the key file can forge. Revocation stops
new/checked calls; whether a stop reaches already-queued/scheduled/
delegated work (revocation reach) remains ASI10 partial.

## Update channels (unchanged pack)
PWA service-worker cache is versioned from VERSION (banner → tap →
reload, approval-first); Android Termux updater asks first; desktop
CLI update keeps backup + rollback. `update-manifest.json` bumped to
1.11.0.
