# ForwardForge AI v1.14.0 — Artifact/version pinning (ASI04)

Prepared locally 29 Dec 2026 (12:17 PM PKT), NOT uploaded — scheduled
GitHub window only. $0 spent, free mode untouched.

- Human approval bound to exact version + sha256 digest
  (`forwardforge/artifact_pins.py`, registry call gate, CLI
  `pin-artifact` / `artifact-report` / `artifact-drill`, `cli eval`
  proof, OWASP ASI04 probe).
- `latest`/ranges/floating tags refused at pin time; unpinned
  declarations (`npx -y @scope/server`, `pip install pkg`,
  `image:latest`) flagged by lint.
- Same-version different-bytes release blocked
  (`blocked_artifact_gate`) until human re-approval.
- Tests: 177/177 pass (170 baseline + 7 new). OWASP audit: 9/10
  covered, 1/10 partial (ASI04: canary-aware server + publisher
  provenance unverified, named honestly).
- Update pack: PWA banner tap-to-reload, Android updater asks first,
  desktop backup+rollback, approval required (unchanged).
