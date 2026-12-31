# ForwardForge AI v1.20.0 — Async-safety epoch fence

Prepared 31 Dec 2026, NOT uploaded — GitHub window only.

## What's new
- **Async-safety epoch fence** (`forwardforge/async_safety.py`):
  cancel means cancel, even for tool calls already in flight. Each
  task carries a monotonic epoch; cancelling or steering advances it,
  pairs every pending/executing call with an explicit cancellation
  marker, and revokes every unredeemed cap.
- **Single-use ActionCaps**: approval issues a cap bound to task +
  call + tool + SHA-256 digest of the exact approved argument bytes
  + epoch (only the cap's hash is stored). `redeem_cap()` is the
  execution-time gate, called immediately before the OS tool runs:
  altered arguments, stale epoch, revocation and replay all fail
  closed with EN+اردو reasons.
- **Late results dropped**: `settle_call()` pairs a result only in
  the live epoch; a late result from a cancelled epoch is recorded
  in the dropped list and never enters history, so it cannot corrupt
  the next turn or trigger a duplicate call. Duplicate call ids and
  duplicate settles are refused — pairing is unique by construction.
- CLI: `async-drill`, `async-report`. `cli eval` includes an
  `async_safety` proof block. JSON persistence.
- Tests: 232/232 pass (222 baseline + 10 new).

## Research basis
vHarness, "Formally Verifying AI Agent Harnesses via a Microkernel
Architecture" (arXiv:2612.20556, 13 Dec 2026): mis-paired tool
results burn tokens repeating finished work; unrevoked tool calls
modify files after user cancellation. Async safety = causal prompt
integrity + mediated tool execution + quiescent lifecycles; epoch
fencing and single-use ActionCaps blocked 63/63 evaluated failure
scenarios and prevent 440/846 (52.0%) historical Pi/DSH bugs at
~1 ms/turn. Also read: TMerge (arXiv:2612.14219, validated replay
for concurrent agents), "Failure Is Not a Score"
(arXiv:2612.42603, exposure-aware benchmark reporting — next
candidate), Team Agents survey (arXiv:2612.42483), and Google
DeepMind's execution-time security oversight agent (22 Dec 2026,
via independent digests).

## Honest limits
- A runtime fence, not formal verification — no Verus proof claimed.
- Effects a subprocess already had before cancellation cannot be
  rolled back; the fence blocks unredeemed execution and drops late
  callbacks.
- The host must route execution through `redeem_cap()` and results
  through `settle_call()`; direct OS calls bypass it.
- Free mode untouched: $0, offline, approval gates unchanged.
  OWASP 9/10 covered, 1/10 partial (ASI04), unchanged.

## Update pack (approval-first, unchanged mechanics)
- PWA service worker cache versioned from VERSION: banner -> tap ->
  reload. Android updater asks first. Desktop backup + rollback.
- update-manifest.json 1.20.0, approval required, auto_install false.
