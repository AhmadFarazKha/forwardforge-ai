# ForwardForge AI — upload pack (prepared, NOT uploaded)
Repo name: forwardforge-ai
Description: Free Forward Deployed Engineer agent OS — assign a task, specialist agents plan, build, vision-verify and ship with human approval. No paid API key. MIT.
Topics (10): ai-agents, forward-deployed-engineer, agentic-ai, computer-vision, python, multi-agent, human-in-the-loop, automation, urdu, open-source
Files: README.md, LICENSE, RESEARCH.md, pyproject.toml, requirements.txt, .gitignore, forwardforge/ (8 modules), tests/, scripts/, screenshots/ (3), examples/
Scorecard: see SCORECARD.md
Demo (real-run ~31s): 0-5s assign task in web UI; 5-12s DAG plan appears; 12-22s agents run parallel, files appear; 22-27s vision QA + tests pass; 27-31s approval gate -> approve -> completed + workspace files.
Ship step: scheduled GitHub window (dedup vs AhmadFarazKha repos first), then LinkedIn hero post next window. Do not burst.

## v2 additions
- RESEARCH.md deep GitHub audit (11 repos), safety.py, benchmark.py, connectors.py, scheduler.py, deploy.py, start.py/.bat/.sh, tests/test_safety.py + test_accounts.py (36 tests total)
- Topics add: forward-deployed-engineer, ai-agents, computer-vision, free, urdu

## v1.4.0 audited pack (26 Dec 2026, Ahmad go-ahead)
- Security audit done + fixes: see SECURITY-AUDIT-2026-12-26.md in repo.
- Multi-API-key fallback chain implemented + simulated-limit tested.
- Tests 105/105. Clean upload folder: upload-2026-12-26/forwardforge-ai/ (90 files),
  manifest upload-2026-12-26/MANIFEST.md with description + 10 topics.
- Upload respecting max 3/day + ~3h spacing (26 Dec: SafeCity + DocumentForge live,
  AeroScout Window B; ForwardForge next clean window unless Ahmad orders otherwise).

## v1.13.0 pack (28 Dec 2026, session 3 — prepared, NOT uploaded)
- Tool behaviour canaries + quarantine (ASI04 remainder); tests 170/170;
  OWASP 9/10 covered, 1/10 partial. Release notes: RELEASE-NOTES-v1.13.0.md.
- Update pack: PWA banner (tap to reload), Android updater asks first,
  desktop backup+rollback; update-manifest.json 1.13.0, approval required.
- Ship step: next scheduled GitHub window only; do not burst.

## v1.14.0 pack (29 Dec 2026 — prepared, NOT uploaded)
- Artifact/version pinning (ASI04 last piece); tests 177/177;
  OWASP 9/10 covered, 1/10 partial. Release notes: RELEASE-NOTES-v1.14.0.md.
- Update pack: PWA banner (tap to reload), Android updater asks first,
  desktop backup+rollback; update-manifest.json 1.14.0, approval required.
- Ship step: next scheduled GitHub window only; do not burst.

## v1.15.0 pack (29 Dec 2026, session 2 — prepared, NOT uploaded)
- Declarative policy steering (prerequisites, write-once registers,
  limits, corrective feedback with a way forward); tests 186/186;
  OWASP 9/10 covered, 1/10 partial. Release notes: RELEASE-NOTES-v1.15.0.md.
- Update pack: PWA banner (tap to reload), Android updater asks first,
  desktop backup+rollback; update-manifest.json 1.15.0, approval required.
- Ship step: next scheduled GitHub window only; do not burst.

## v1.16.0 pack (29 Dec 2026, session 3 — prepared, NOT uploaded)
- Publisher provenance verification (in-toto/SLSA claim checks bound to
  human digest pin, builder allowlist, exact source, fail closed);
  tests 194/194; OWASP 9/10 covered, 1/10 partial (ASI04).
  Release notes: RELEASE-NOTES-v1.16.0.md.
- Update pack: PWA banner (tap to reload), Android updater asks first,
  desktop backup+rollback; update-manifest.json 1.16.0, approval required.
- Ship step: next scheduled GitHub window only; do not burst.

## v1.17.0 pack (30 Dec 2026 — prepared, NOT uploaded)
- Per-tool argument taint rules (untrusted value cannot become recipient/
  amount/path/command of a side-effect tool; exact-value human approval);
  tests 204/204; OWASP 9/10 covered, 1/10 partial.
  Release notes: RELEASE-NOTES-v1.17.0.md.
- Update pack: PWA banner (tap to reload), Android updater asks first,
  desktop backup+rollback; update-manifest.json 1.17.0, approval required.
- Ship step: next scheduled GitHub window only; do not burst.

## v1.18.0 pack (30 Dec 2026, session 2 — prepared, NOT uploaded)
- Claim-support memory (write-time support sets; revocation withholds
  only sole-supported claims, keeps other-supported; unsupported/
  expired/superseded withheld EN+Urdu, never deleted); tests 213/213;
  OWASP 9/10 covered, 1/10 partial. Release notes: RELEASE-NOTES-v1.18.0.md.
- Update pack: PWA banner (tap to reload), Android updater asks first,
  desktop backup+rollback; update-manifest.json 1.18.0, approval required.
- Ship step: next scheduled GitHub window only; do not burst.

## v1.19.0 pack (30 Dec 2026, session 3 — prepared, NOT uploaded)
- Stale-descendant memory repair (certificate sets; correction stales
  only dependent conclusions, keeps certificate-covered ones, repair
  queue parents-first); tests 222/222; OWASP 9/10 covered, 1/10
  partial. Release notes: RELEASE-NOTES-v1.19.0.md.
- Update pack: PWA banner (tap to reload), Android updater asks first,
  desktop backup+rollback; update-manifest.json 1.19.0, approval required.
- Ship step: next scheduled GitHub window only; do not burst.

## v1.20.0 pack (31 Dec 2026 — prepared, NOT uploaded)
- Async-safety epoch fence (cancel/steer advances epoch, cancellation
  markers pair in-flight calls, single-use ActionCaps bound to exact
  approved argument bytes redeemed at execution time, late results
  dropped); tests 232/232; OWASP 9/10 covered, 1/10 partial.
  Release notes: RELEASE-NOTES-v1.20.0.md.
- Update pack: PWA banner (tap to reload), Android updater asks first,
  desktop backup+rollback; update-manifest.json 1.20.0, approval required.
- Ship step: next scheduled GitHub window only; do not burst.

## v1.21.0 pack (31 Dec 2026, session 2 — prepared, NOT uploaded)
- Exposure-aware score-admission guard (broken/unexposed/provider-
  fault runs withheld with EN+Urdu reasons, never scored as defence;
  exposure rate + low-exposure warning); tests 243/243;
  OWASP 9/10 covered, 1/10 partial.
  Release notes: RELEASE-NOTES-v1.21.0.md.
- Update pack: PWA banner (tap to reload), Android updater asks first,
  desktop backup+rollback; update-manifest.json 1.21.0, approval required.
- Ship step: next scheduled GitHub window only; do not burst.

## v1.22.0 pack (31 Dec 2026, session 3 — prepared, NOT uploaded)
- Validated-replay merge planner (cheap tools re-run on head, model
  replies reused only on byte-identical rebuilt input, divergence
  forces fresh calls, external effects human-approved, early
  invalidation); tests 255/255; OWASP 9/10 covered, 1/10 partial.
  Release notes: RELEASE-NOTES-v1.22.0.md.
- Update pack: PWA banner (tap to reload), Android updater asks first,
  desktop backup+rollback; update-manifest.json 1.22.0, approval required.
- Ship step: next scheduled GitHub window only; do not burst.

## v1.22.0 pack (1 Jan 2027 — Window B delta from live v1.20.0)
- v1.21 exposure-aware score-admission guard + v1.22 validated-replay merge
  planner; tests 255/255; OWASP 9/10 covered, 1/10 partial (ASI04).
- Delta: 16 files (4 new: score_admission.py, validated_replay.py, their
  tests, release notes v1.21/v1.22; 12 changed incl. README, VERSION,
  cli/evals, update-manifest 1.22.0 approval-required, auto_install false).
- Clean delta folder: upload-2027-01-01/forwardforge-v1.22-delta/

## v1.23.0 pack (1 Jan 2027 — prepared, NOT uploaded)
- Publisher-signature gate (optional local cosign verify-blob,
  exact identity/issuer/trusted root, wildcard refused, cosign
  absent fail-closed, TOCTOU hash re-check, JSON ledger);
  tests 264/264; OWASP 9/10 covered, 1/10 partial (ASI04 narrowed).
  Release notes: RELEASE-NOTES-v1.23.0.md.
- Update pack: PWA banner (tap to reload), Android updater asks
  first, desktop backup+rollback; update-manifest.json 1.23.0,
  approval required.
- Ship step: next scheduled GitHub window only, after the
  v1.21/v1.22 Window B delta; do not burst.

## v1.24.0 pack (1 Jan 2027, session 2 — prepared, NOT uploaded)
- Trajectory safety ledger (attempt vs harm vs awareness kept
  separate, ATBench-style taxonomy incl. non-adversarial sources,
  fail-closed bookkeeping, JSON ledger); tests 273/273;
  OWASP 9/10 covered, 1/10 partial (ASI04).
  Release notes: RELEASE-NOTES-v1.24.0.md.
- Update pack: PWA banner (tap to reload), Android updater asks
  first, desktop backup+rollback; update-manifest.json 1.24.0,
  approval required, auto_install false.
- Ship step: next scheduled GitHub window only, after the
  v1.21/v1.22 delta and v1.23 pack; do not burst.

## v1.25.0 pack (1 Jan 2027, session 3 — prepared, NOT uploaded)
- AI-BOM export + reconciliation (CycloneDX-1.5-style inventory of
  models/datasets/prompts/tools/libraries, completeness gaps named,
  pin drift separated, secrets/duplicates refused); tests 279/279;
  OWASP 9/10 covered, 1/10 partial (ASI04).
  Release notes: RELEASE-NOTES-v1.25.0.md.
- Update pack: PWA banner (tap to reload), Android updater asks
  first, desktop backup+rollback; update-manifest.json 1.25.0,
  approval required, auto_install false.
- Ship step: next scheduled GitHub window only, after the
  v1.21/v1.22 delta, v1.23 and v1.24 packs; do not burst.

## v1.26.0 pack (2 Jan 2027 — prepared, NOT uploaded)
- Runtime descriptor re-verification watcher (trust-boundary
  re-verify, delta blocking, stale-verification fail-closed);
  tests 288/288; OWASP 9/10 covered, 1/10 partial (ASI04).
  Release notes: RELEASE-NOTES-v1.26.0.md.
- Update pack: PWA banner (tap to reload), Android updater asks
  first, desktop backup+rollback; update-manifest.json 1.26.0,
  approval required, auto_install false.
- Ship step: next scheduled GitHub window only, after the
  v1.21/v1.22 delta and v1.23-v1.25 packs; do not burst.
