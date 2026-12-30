# ForwardForge AI v1.17.0 — Per-tool argument taint rules

Prepared 30 Dec 2026, NOT uploaded — GitHub window only.

## What's new
- **Argument taint gate** (`forwardforge/argument_taint.py`, wired into
  the registry call gate): an untrusted value from a web page, email or
  tool output may not silently become the recipient, amount, path or
  command of a side-effect tool. Sensitive arguments need a
  trusted/derived taint label (same lattice as the v1.9.0 signed message
  bus) or a human approval bound to that exact value's digest —
  approving one recipient never approves a different one, and approval
  never washes taint off other arguments. Unlabelled or unknown-labelled
  sensitive arguments fail closed; nested taint joins worst-wins.
- Utility preserved: read-only tools and non-sensitive arguments keep
  working with tainted values, taint disclosed in the result.
- CLI: `argument-drill` (injected recipient blocked, exact-value approval
  runs, approval does not transfer, read-only allowed), `argument-report`.
- `cli eval` now includes an `argument_taint` proof block.
- Tests: 204/204 pass (194 baseline + 10 new).

## Research basis
ATTRACK (arXiv:2612.25451, 15 Dec 2026): stricter checks on tools that
act on the world stopped the attacker's call in 0/193 searched cases vs
13 for citation checks alone; the paper concedes it needs self-hosted
log-probabilities and does not protect data integrity (falsified values
inside user-requested calls). This module closes that conceded gap
deterministically and offline. Also completes the MASIF residual step
named after v1.16.0 (per-tool argument rules on the taint bus).

## Honest limits
- Labels are caller-attached: a value copied out of untrusted text and
  re-labelled "trusted" by a compromised agent is outside this gate;
  the signed message bus + opaque references (v1.9.0) cover that path.
- Calls bypassing the registry gate are outside this boundary.
- Free mode untouched: $0, offline, approval gates unchanged.

## Update pack (approval-first, unchanged mechanics)
- PWA service worker cache versioned from VERSION: banner → tap →
  reload. Android updater asks first. Desktop backup + rollback.
- update-manifest.json 1.17.0, approval required, auto_install false.
