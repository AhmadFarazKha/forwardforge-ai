# ForwardForge AI v1.18.0 — Claim-support memory

Prepared 30 Dec 2026 (session 2 of 3), NOT uploaded — GitHub window only.

## What's new
- **Claim-support memory** (`forwardforge/memory_support.py`): stored is
  not supported. Each claim records its supporting source sets at write
  time (OR-of-ANDs: `[[lab], [handover, nurse_note]]`). A claim is
  usable only while at least one full support set is authorized,
  unexpired and known; unknown sources fail closed.
- Revoking a source withholds exactly its sole-supported claims (no
  over-retention) and keeps claims another authorized source still
  supports (no over-redaction). Unsupported, expired-support and
  superseded claims are withheld with EN+اردو reasons, never deleted —
  re-authorizing restores them (non-destructive, auditable).
- CLI: `memory-drill`, `memory-report` (audits
  `.forwardforge/claim-memory.json`). `cli eval` includes a
  `memory_support` proof block.
- Tests: 213/213 pass (204 baseline + 9 new).

## Research basis
Vulcan Lab, "Losing Track of Sources" (Dec 2026, arXiv:2612.28144):
memory systems keep attribution, lose claim support; revocation then
over-retains (Graphiti) or over-redacts (Mem0); support recovered from
merged text only 11/192 vs 184/192 with sources; write-time support
recording cut loss 28/78 -> 0/78. Microsoft Copilot Studio/Foundry
(Dec 2026): agent memory GA with user/maker control — governance as a
buying criterion, shipped paid/cloud; ForwardForge does it local/$0.
SQCAD via Papers With Code indexes: lifecycle authorization over
relevance ranking.

## Honest limits
- Support sets are writer-recorded; a writer recording false support is
  outside this gate (signed bus + argument taint cover forged origins).
- Authorization/freshness of support is checked, not whether source
  text entails the claim (no judge model, not claimed).
- Free mode untouched: $0, offline, approval gates unchanged.
  OWASP 9/10 covered, 1/10 partial (ASI04), unchanged.

## Update pack (approval-first, unchanged mechanics)
- PWA service worker cache versioned from VERSION: banner -> tap ->
  reload. Android updater asks first. Desktop backup + rollback.
- update-manifest.json 1.18.0, approval required, auto_install false.
