# ForwardForge AI v1.4.0 — security audit + multi-key fallback chain

- **Multi-API-key fallback router:** free-tier key pools first
  (Groq / Gemini-free / OpenRouter-free, several keys each), automatic
  switch on rate limit/quota (429/402), paid providers last behind
  explicit consent + per-run cap, local deterministic provider as final
  fallback. Every reply names the provider/model that answered; key
  values are never logged or shown. New CLI: `chat` (auto chain).
- **Security audit fixes** (see SECURITY-AUDIT-2026-12-26.md): task-text
  code-injection closed, generated code runs with scrubbed env, zip-slip/
  symlink-safe updates, secret-free backups, demo OTP loopback-only and
  never logged, Gemini key in header not URL, https-only provider/webhook
  endpoints, CSRF + body-cap on web POSTs, stronger secret redaction.
- Tests: 105/105 pass, including simulated-limit fallback tests.
- Honest limits unchanged: local planner is deterministic, not an LLM and
  not a Muse clone; Muse adapter is a reserved slot (no public API);
  provider adapters are mock-tested, live quality depends on your key/model.
