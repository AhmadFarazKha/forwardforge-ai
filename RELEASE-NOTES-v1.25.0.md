# ForwardForge AI v1.25.0 — AI-BOM export + reconciliation

Urdu first: اب ایجنٹ سسٹم کے اندر کی ہر چیز — ماڈل، ڈیٹا، پرامپٹ،
ٹول/MCP اور لائبریری — ایک مشین-پڑھنے والی انوینٹری (AI-BOM) میں
درج ہوتی ہے۔ نامکمل خانے چھپائے نہیں جاتے، اور انوینٹری منظور شدہ
پنز سے ملائی جاتی ہے؛ فرق الگ الگ ظاہر ہوتا ہے۔

## What changed
- New `forwardforge/aibom.py`: CycloneDX-1.5-style JSON export of a
  declared inventory (models as `machine-learning-model` +
  modelCard, datasets/prompts as `data`, tools/MCP as services,
  libraries, dependency graph with bom-refs).
- Completeness gaps named EN+اردو (missing version / licence /
  supplier / SHA-256) — optional BOM fields must not let an empty
  document look complete.
- `reconcile()` vs approved pins: undeclared, missing,
  version-drift and hash-drift reported separately; only an exact
  match is `reconciled`.
- Fail-closed: unknown kinds, duplicate bom-refs, unknown
  dependencies, malformed hashes and secret-looking fields refused.
- CLI: `aibom-drill` / `aibom-export`; `cli eval` proof.

## Research basis (read live 1 Jan 2027, session 3)
- CycloneDX ML-BOM guides: ML support since 1.5, current 1.7
  (ECMA-424); model/dataset/service component mapping; almost all
  fields optional, so a BOM evidences disclosure, not truth.
- SPDX 3.0 AI + Dataset profiles (Linux Foundation): AIPackage /
  DatasetPackage inventory of the whole AI system.
- GitHub Docs SBOM export: manifest-only inventory — undeclared
  runtime models/prompts/MCP tools never appear.
- NIST AI RMF GOVERN 1.6 / MAP 4.1: inventory systems and the
  third-party material inside them.

## Tests
279/279 pass (273 baseline + 6 new `tests/test_aibom.py`).
Honest limit: exports what the host declares — no component
scanning, no official CycloneDX schema validation offline;
reconciled means disclosure matched pins, not facts are true.
OWASP ASI04 stays partial — narrowed, not closed.

## Update pack (approval-first, never silent)
- PWA service worker cache versioned from VERSION (1.25.0):
  banner "Update available / نئی اپڈیٹ" -> tap to reload.
- Android: updater asks first; APK install-over-old keeps data.
- Desktop: backup + approval prompt + rollback kept.
- update-manifest.json 1.25.0, auto_install false,
  approval_required true.
