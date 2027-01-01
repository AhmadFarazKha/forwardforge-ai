# ForwardForge AI v1.22.0 — Validated-replay merge planner

Prepared 31 Dec 2026; released 1 Jan 2027 (Window B).

## What's new
- **Validated-replay merge planner**
  (`forwardforge/validated_replay.py`): parallel agents, serial
  truth, without paying twice for the same model call. When a branch
  merges onto the latest committed head, cheap tool steps re-execute
  on the head while recorded model replies are reused ONLY while the
  rebuilt request fingerprint (SHA-256 of canonical request bytes)
  is byte-identical. The first divergence — or a missing fingerprint,
  fail-closed — forces fresh model calls from there on; a later
  coincidental match never revives reuse, because history has
  already diverged.
- **External effects never auto-replay**: email, payment, publish
  and similar tools block the plan for human approval (an email
  cannot be un-sent or sent twice).
- **Early invalidation**: a committed write touching what a
  still-running branch already read flags it stale immediately —
  start replay now, do not let it finish on old facts.
- Duplicate step ids / unknown step kinds refused; reuse rate and
  counts reported EN+اردو; JSON ledger persistence.
- CLI: `replay-drill`, `replay-report`. `cli eval` includes a
  `validated_replay` proof block.
- Tests: 255/255 pass (243 baseline + 12 new).

## Research basis (different websites than sessions 1–2)
TMerge (Zhang & Huang, 9 Dec 2026) via WukLab MLSys blog, PaperPeel
and AiFetchly: validated replay is 32% faster than serial execution
and 42% faster than optimistic concurrency control while as correct
as serial across 40 task groups / 5 benchmarks; file merge passes
only ~65%, LLM merge is slower at 86%; model calls run 7–247×
slower than tool calls, so reuse is where the money is; early
invalidation cuts a further 16–20% latency on calendar/CRM
workloads. Kurate's critical review: exact-match reuse is brittle
under timestamps/screenshots and undeclared external effects sit
outside the guarantee — hence the external-effect block. Sigstore
official docs confirm the next candidate (ASI04 signature half:
bundle + trusted root + expected identity, verified offline).

## Honest limits
- Merge plan + evidence ledger, not a workspace-forking substrate;
  the host re-executes tools and supplies rebuilt fingerprints.
- Exact-match reuse is deliberate: near-identical is not identical.
- Free mode untouched: $0, offline, approval gates unchanged.
  OWASP 9/10 covered, 1/10 partial (ASI04), unchanged.

## Update pack (approval-first, unchanged mechanics)
- PWA service worker cache versioned from VERSION (1.22.0): banner ->
  tap -> reload. Android updater asks first. Desktop backup +
  rollback. update-manifest.json 1.22.0, approval required,
  auto_install false.
