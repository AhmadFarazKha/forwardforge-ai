# ForwardForge AI v1.2.0 — release notes (DRAFT, prepared locally)

Status: **prepared, not uploaded.** Publish only in the scheduled GitHub
window. Tag: `v1.2.0`. Attach this file's text as the GitHub release body.

## What's new / نیا کیا ہے
- **PII shield / ذاتی معلومات کی حفاظت:** email, Pakistani + international
  phone numbers, CNIC, IBAN and card numbers (Luhn-checked) are now masked
  BEFORE they stream to the screen, are saved in logs/reports, or leave in
  an export — the same lesson LangChain 1.7's PIIMiddleware shipped in
  December 2026, built here free, offline and deterministic.
- Every run status now carries a `privacy` count (how many personal items
  were masked, by type, English + اردو summary) — values are never shown.
- Deviation disclosure ledger from v1.1.0 unchanged: a run is only called
  "completed" when plan and reality match.

## Update / اپڈیٹ
Nothing installs without your approval, on every surface:
- **Browser / PWA:** service-worker banner "Update available / نئی اپڈیٹ";
  tap to reload. Cache is versioned (`forwardforge-shell-v1.2.0`).
- **Android (Termux):** `bash forwardforge-android.sh update` — asks `y`
  before applying.
- **Android APK:** install the newer APK over the old; the wrapper loads
  the server UI, so the PWA banner also applies.
- **Desktop:** `python -m forwardforge.cli update` — backup first,
  approval prompt, rollback kept (`python -m forwardforge.cli rollback`).
- **Website (GitHub Pages):** redeploys on release; visitors get the
  service-worker update banner.

Free forever, $0, offline-capable, approval gates unchanged.
By Ahmad Faraz Khan.
