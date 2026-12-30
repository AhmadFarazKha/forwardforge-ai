# ForwardForge AI v1.16.0 — Publisher provenance verification

Prepared 29 Dec 2026 (session 3 of 3), NOT uploaded — GitHub window only.

## What's new
- **Provenance claim verification** (`forwardforge/provenance.py`): an
  in-toto Statement / DSSE envelope carrying SLSA provenance is checked
  offline before admission — subject digest must equal the human pin
  (v1.14.0), builder identity must be in the expected allowlist, source
  claim must match exactly, predicate type must be recognised SLSA.
  Any mismatch or malformed input fails closed with EN+اردو reasons.
- CLI: `provenance-drill` (good attestation passes; wrong digest /
  builder / source and malformed input all blocked), `provenance-report`.
- `cli eval` now includes a `provenance` proof block.

## Honest limits
- This verifies provenance claims bound to the pinned digest; it does
  not cryptographically verify a Sigstore/Fulcio signature chain (that
  needs cosign/slsa-verifier — `provenance-report` says whether cosign
  is installed; ForwardForge never shells out implicitly).
- The human digest pin remains the root of trust. ASI04 narrowed, not
  closed. Signing proves who built an artefact, not that it is safe.

## Update pack (approval-first, unchanged mechanics)
- PWA service worker cache versioned from VERSION: banner → tap →
  reload. Android updater asks first. Desktop backup + rollback.
- update-manifest.json 1.16.0, approval required, auto_install false.
