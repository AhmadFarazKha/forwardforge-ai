# ForwardForge AI v1.26.0 — Runtime descriptor re-verification watcher

- New `forwardforge/descriptor_watch.py`: re-verifies tool
  descriptors against approved pins at trust-boundary transitions
  (session start, resume, list_changed, scheduled, manual).
- Block the delta, not the server: changed/new tools blocked until
  explicit human re-approval; unchanged tools keep working;
  removed tools disclosed. Pins never move automatically.
- Verification staleness is fail-closed: after a bounded call
  budget (default 25) or age (default 3600s), every call is
  refused until descriptors are re-verified.
- CLI `watch-drill`; `cli eval` gains a `descriptor_watch` proof.
- Tests: 288/288 pass (279 baseline + 9 new). Free mode untouched:
  stdlib only, $0, offline, approval gates unchanged.
- Honest limit: descriptor hashes cannot detect behaviour change
  behind an unchanged descriptor; canary + approval gate remain.
- Update pack: PWA cache versioned from VERSION (1.26.0, banner ->
  tap -> reload, approval-first), Android updater asks first,
  desktop backup+rollback; update-manifest.json 1.26.0,
  auto_install false.
