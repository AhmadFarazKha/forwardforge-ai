# ForwardForge AI v1.3.0 — release notes (DRAFT, prepared locally)

Status: **prepared, not uploaded.** Publish only in the scheduled GitHub
window. Tag: `v1.3.0`. Attach this file's text as the GitHub release body.

## What's new / نیا کیا ہے
- **Oversight guard / نگرانی حفاظتی نظام:** every proposed action is now
  reviewed BEFORE it runs and gets an allow / ask / deny verdict —
  deterministic rules, offline, $0, no model needed. This is the design
  Google DeepMind published on 21 Dec 2026 (real-time security oversight
  for AI agents), built here free for everyone.
- **Denied outright** (approval cannot override): download-and-execute
  (`curl … | sh`), encoded/hidden payloads, credential theft, disabling
  security, destructive deletes, and "run this script immediately upon
  installation" orders from external content — the exact pattern of the
  ~10,000 fake agent skills JFrog disclosed on 21–24 Dec 2026
  (LeaderboardCoup). Instructions from skills/web/tool output are never
  treated as your intent.
- **Ask first:** publish/deploy, send outward, pay, install, delete, fetch
  from the internet — these join the existing human approval gate.
- Every run status carries the `oversight` verdict with English + اردو
  reasons. Deviation disclosure (v1.1.0) and PII shield (v1.2.0) unchanged.
- Tests: 94/94 pass. Eval proof: normal task → allow, fake-skill install
  order → deny, download-and-execute → deny, publish → ask.

## Update / اپڈیٹ
Nothing installs without your approval, on every surface:
- **Browser / PWA:** service-worker banner "Update available / نئی اپڈیٹ";
  tap to reload. Cache is versioned (`forwardforge-shell-v1.3.0`).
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
