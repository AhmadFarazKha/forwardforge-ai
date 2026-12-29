# ForwardForge AI v1.12.0 — Fleet kill-switch + revocation-reach drill (ASI10)

Prepared locally 28 Dec 2026, 4:54 PM PKT (session 2 of 3). Not uploaded
outside the scheduled GitHub window. Free mode untouched: $0, offline,
approval gates unchanged.

## What's new
- **Signed stop orders** (`forwardforge/killswitch.py`): HMAC-SHA256
  orders (per-install key, persisted state, tampered order fails closed)
  checked outside the agent at execution time before every batch —
  permission valid at queue time may be revoked by run time (TOCTOU).
  Stop ONE agent, keep the rest running, or halt the fleet.
  Levels: `pause` (no new work), `stop` (+ queued cancelled),
  `kill` (+ triggers disabled, tokens revoked).
- **Revocation reach, proven**: kill cancels queued/awaiting tasks,
  disables the agent's scheduled triggers (scheduler now records the
  owning agent), revokes the agent's tokens and every delegated child
  token (token ancestry added — a hand-off dies with its parent), and
  preserves the audit record. `kill-drill` runs the drill on real
  store/scheduler/token objects and reports per layer, including what
  is **unconfirmed** (external downstream services, already-running OS
  process) — never claimed stopped.
- **Corrigibility**: approve/resume can never override an active order;
  re-arm requires explicit human approval (`rearm <agent> --yes`).
- CLI: `kill-agent <agent> [--level pause|stop|kill]`, `kill-fleet`,
  `kill-report`, `kill-drill`, `rearm`. Kill-switch report on every
  status; proof block in `cli eval`.
- OWASP self-audit ASI10 probe now runs the real drill:
  **9/10 covered, 1/10 partial** (ASI04 behaviour-change behind an
  unchanged tool definition — named, not claimed).

## Research basis (28 Dec 2026, session 2 — distinct from morning)
KillHook signed stop orders + outcome reports (IETF Internet-Draft,
Dec 2026); kill-switch analyses (kurbos.ai updated 25 Dec, OpsGrit
runbook checked 23 Dec: five layers agent/triggers/credentials/
downstream/queued work; RSA Dec survey 78.6% need ≥1 hour to revoke a
compromised agent or cannot); OWASP Agent Control Standard runtime
TOCTOU analysis (Dec 2026); OpenAI Control Room + Google DeepMind
oversight interlocks (21–22 Dec reporting; 41 pauses, 33 from control
failure); METR/Anthropic audit (human skim flagged none of 861 staged
rogue attempts); StepShield intervention-timing + ROGUE corrigibility
benchmarks; independent GitHub kill switches (agent-circuit-breaker,
costfuse, agent-killswitch, agent-breaker — mostly spend/traffic only,
queued/scheduled/delegated work is the gap closed here).

## Tests
161/161 pass (153 baseline + 8 new `tests/test_killswitch.py`; OWASP
test updated ASI10 partial → covered). Eval drill all 9 layers true.
CLI smoke verified: kill-drill passed, audit 9/10 covered 1/10 partial,
kill-agent/kill-report/rearm-without-approval refused/rearm --yes.

## Honest limits
Local product boundary only: cannot kill an OS process or external
downstream service (bank portal, SaaS queue) that already accepted
work — reported unconfirmed in every drill. Per-install HMAC, not
per-agent PKI; host attacker with key file can forge.

## Update channels (unchanged pack, version bumped)
PWA service-worker cache is versioned from VERSION (banner → tap →
reload, approval-first, no skipWaiting); Android Termux updater asks
first (`bash forwardforge-android.sh update`); desktop CLI update keeps
backup + rollback. `update-manifest.json` bumped to 1.12.0.
GitHub release: publish these notes with the v1.12.0 tag in the
scheduled window; phones/browsers then offer the update on approval.
