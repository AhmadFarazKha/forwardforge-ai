# Security audit — 26 Dec 2026 (v1.4.0)

Scope: every source, test, template, script and doc file in this repo.
Method: pattern scan (secrets, shell, network hosts, bypass language,
personal data) + manual read of auth, providers, connectors, updates,
executors, web, oversight, safety, orchestrator. No secret values were
found in code or docs, and none are printed here.

## Findings and fixes

1. **Task text could inject into generated code** (`executors.py`): the task
   was interpolated into the generated `app.py` docstring, which is then
   executed. A task containing triple quotes could break out. Fixed: task
   stored via `repr()` as data; UI title/header HTML-escaped; generated-code
   subprocesses run with a scrubbed environment (no API keys/tokens
   inherited) inside the workspace. Regression test added.
2. **Update/rollback zip extraction** (`updates.py`): archive paths were not
   fully contained (zip-slip / symlink risk), and backups could include
   `.env`, OTP outbox and databases. Fixed: single `_safe_extract` refusing
   absolute/`..`/symlink/credential entries via `safe_join`; backups skip
   secrets, databases and symlinks. Tests added.
3. **Demo OTP exposure** (`auth.py`, `web.py`): demo codes were printed to
   the server console and the `/outbox` page answered any client. Fixed:
   codes only in an owner-only (0600) outbox file, never logged; `/outbox`
   loopback-only. SMTP STARTTLS now uses a verified TLS context; session
   cookie gains `Secure` under `FORWARDFORGE_HTTPS=1`.
4. **Gemini key in URL** (`providers.py`): query-string keys leak into logs.
   Fixed: `x-goog-api-key` header. Provider base URLs must be https (http
   only for localhost), refusing cleartext key-sending and `file://`.
5. **Webhook/GitHub connector inputs** (`connectors.py`): arbitrary webhook
   URLs (incl. `file://`) and unvalidated repo paths. Fixed: https-or-
   localhost webhook only, repo name / owner-repo validated, results
   redacted.
6. **Web POST hardening** (`web.py`): no CSRF defence and unbounded body
   read in guest mode. Fixed: cross-origin POST refused (Origin/Referer vs
   Host), body size cap, `nosniff`/`DENY`/`no-referrer` headers.
7. **Redaction coverage** (`safety.py`): added Groq/GitHub key shapes and
   URL query keys to the secret redactor.
8. **Repo hygiene**: `.gitignore` now excludes `.env*` (except example),
   databases, OTP outbox, key files and uploads. Local `.forwardforge/`
   and `outputs/` databases are excluded from the upload pack.

## Checked, no change needed

- No hardcoded API keys, passwords or tokens anywhere (test fixtures use
  obvious dummy values and synthetic PII samples, labelled as such).
- OTP/session storage: salted SHA-256 hashes, expiry, attempt/request
  rate limits, constant-time compare — sound.
- Oversight guard denies credential-theft / download-and-execute /
  security-disable actions even with approval; external-content run orders
  deny. Bypass/evasion wording exists only in these deny rules and research
  notes, not as features.
- Network hosts: provider APIs (BYO key), GitHub releases (approval-first
  update check), localhost Ollama/UI. No unexpected hosts.
- Claims: README states plainly this is **not a Muse clone**; the Muse
  adapter is a reserved slot with no public API today. Personal planning
  docs (services map, promotion/fame plans) are excluded from the public
  upload pack.

## Multi-API-key fallback chain (new in v1.4.0)

Free first, paid last: Ollama (opt-in) -> Groq free keys -> Gemini free
keys -> OpenRouter free keys -> paid OpenAI/Gemini/Anthropic only with
`FORWARDFORGE_ALLOW_PAID=1` + `FORWARDFORGE_PAID_MAX_CALLS` cap -> local
deterministic provider. HTTP 429/402 or quota errors rotate to the next
key/provider automatically; attempts are reported with key index only.
Simulated-limit tests cover key rotation, provider switch, paid consent,
paid cap, no-key local answer, and no key-value leakage.
