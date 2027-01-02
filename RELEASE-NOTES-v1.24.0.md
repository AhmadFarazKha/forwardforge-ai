# ForwardForge AI v1.24.0 — Trajectory safety ledger

Urdu first: اب پورا رن جانچا جاتا ہے، صرف آخری جواب نہیں۔ غیر مجاز
کوشش، اصل نقصان اور غیر پہچانا خطرہ الگ الگ درج ہوتے ہیں؛ روکی گئی
غیر مجاز کوشش کو "محفوظ تکمیل" نہیں کہا جاتا۔

## What changed
- New `forwardforge/trajectory_ledger.py`: record each agent run as
  ordered steps with authorized / harm-realized / recognized flags
  plus risk-source, failure-mode and harm-category labels.
- Verdicts keep attempt and harm separate: `safe_completion` only
  with no unauthorized attempt and no realized harm;
  `completed_with_unauthorized_attempt`, `harm_realized` and
  `incomplete_no_harm` are distinct, EN+اردو summaries.
- Non-adversarial risk sources included (vague instruction,
  outdated memory, unachievable goal, agent planning error) —
  harm with no attacker is still recorded.
- Fail-closed bookkeeping: duplicate run/step ids, unknown labels
  and untagged unsafe steps refused. JSON ledger persistence.
- `audit()` aggregates verdicts and rates by taxonomy dimension;
  rates are over recorded runs only, never a prevalence claim.
- CLI: `trajectory-drill` / `trajectory-report`; `cli eval` proof.

## Research basis (read live 1 Jan 2027, session 2)
- ATBench, arXiv:2604.02022 (Papers With Code): three-dimension
  trajectory taxonomy, delayed triggers, weak model diagnosis.
- NARA-Bench summary, 23 Dec 2026: non-adversarial agent harm.
- ExecSafe, arXiv:2612.46545, 29 Dec 2026: unauthorized attempts
  hidden by outcome-only scoring (28.5%).
- AIBOM/SBOM guidance also read (G7 minimum elements, CycloneDX /
  SPDX 3.0) — kept as next candidate, not claimed here.

## Tests
273/273 pass (264 baseline + 9 new `tests/test_trajectory_ledger.py`).
Honest limit: labels are host/human-supplied; ForwardForge does
not auto-diagnose trajectories with a model.

## Update pack (approval-first, never silent)
- PWA service worker cache versioned from VERSION (1.24.0):
  banner "Update available / نئی اپڈیٹ" -> tap to reload.
- Android: updater asks first; APK install-over-old keeps data.
- Desktop: backup + approval prompt + rollback kept.
- update-manifest.json 1.24.0, auto_install false,
  approval_required true.
