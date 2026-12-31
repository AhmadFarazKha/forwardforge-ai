# ForwardForge AI v1.19.0 — Stale-descendant memory repair

Prepared 30 Dec 2026 (session 3 of 3), NOT uploaded — GitHub window only.

## What's new
- **Stale-descendant memory repair** (`forwardforge/memory_repair.py`):
  a corrected fact retires the conclusions built on it — and only
  those. Each derived conclusion records its parent values plus
  certificate sets (OR-of-AND parent subsets sufficient to force it;
  default = full parent set, conservative structural lineage).
- `correct_fact()` reports structural descendants split into
  stale-needs-repair vs kept-by-certificate (no blanket cascade, no
  silent staleness). Staleness is transitive: a stale parent poisons
  its children's certificates. Unknown parents fail closed; cycles
  refused at write time.
- `repair_queue()` orders stale conclusions parents-before-children;
  `rederive()` refuses child-first repair and re-records current
  parent values. Nothing is deleted; JSON persistence; EN+اردو reasons.
- CLI: `repair-drill`, `repair-report`. `cli eval` includes a
  `memory_repair` proof block.
- Tests: 222/222 pass (213 baseline + 9 new).

## Research basis
Agentic Standard Model Insight, "Saved conclusions outlive the facts
behind them" (6 Dec 2026, 3 independent groups): stale derived
conclusions cut accuracy 0.996 -> 0.907 after correction; tracking
dependencies repaired most damage with 44-57% fewer re-derivations.
Chae et al. (arXiv:2611.35443, via independent indexes): structural
descendants != stale state; a certificate subset explains when edges
can be omitted (95-100% of stale state reached covering ~half of
structural descendants). Xu et al. (arXiv:2612.12564, via Sourso/
PaperPeel): full cascade invalidation removes useful notes too —
targeted invalidation is the middle path this implements.

## Honest limits
- Certificates/parent values are writer-recorded; a false certificate
  is outside this gate.
- The system must be told a fact changed — automatic change detection
  is untested in the literature and not claimed here.
- Free mode untouched: $0, offline, approval gates unchanged.
  OWASP 9/10 covered, 1/10 partial (ASI04), unchanged.

## Update pack (approval-first, unchanged mechanics)
- PWA service worker cache versioned from VERSION: banner -> tap ->
  reload. Android updater asks first. Desktop backup + rollback.
- update-manifest.json 1.19.0, approval required, auto_install false.
