# ForwardForge AI v1.6.0 — context economy (observation masking + cost meter)

Prepared locally 2026-12-26 (research session 2 of 3). Not uploaded yet —
goes out in the next scheduled GitHub window. $0 spent; free mode untouched.

## What's new
- **Observation masking** (`forwardforge/context_economy.py`): old bulky
  tool outputs are replaced by a lossless pointer stub (hash ref + size +
  money/dates/versions/error lines kept verbatim). The 3 most recent
  outputs and every user/assistant turn stay untouched; raw payloads stay
  retrievable by ref, so masking is reversible, never destructive.
- **Batch-late watermark**: nothing is masked below ~8,000 estimated
  tokens, so a stable prefix (and its cache) is not churned every turn.
- **Per-run cost/step meter** on every `status()`: steps, estimated
  tokens in/out, and cost — free/local mode always reports **$0**; a paid
  estimate is only computed from a price the user states, never invented.
- English + اردو summary on every status and in `cli eval`.

## Research basis (sources distinct from the morning arXiv/HF session)
- Anthropic, "Effective context engineering for AI agents" — tool-result
  clearing is "one of the safest lightest touch forms of compaction".
- JetBrains Research, "The Complexity Trap" — masking old tool outputs
  roughly halved agent cost and beat LLM summarization; tool output is
  ~84% of a turn.
- Microsoft CompactionBench (Nov 2026; 13.5M Copilot sessions) —
  compacting sessions are 7.8% but burn 44.2% of tokens; synchronous
  summarization breaks prefix-cache reuse. Hence batch-late masking.
- "Break Later or Never" (Research Square, Nov 2026) — batched masking
  preserves 95–98% prefix reuse, cuts context up to 50%.
- OWASP Top 10 for Agentic Applications 2026 (ASI01–ASI10) + AIVSS v1.0
  (22 Dec 2026) and MCP December 2026 status (spec 2026-07-28 current,
  no December revision; 35 reference-server advisories) read for roadmap;
  no code change taken from them this session.

## Measured proof
- Tests: **120/120 pass** (112 baseline + 8 new in
  `tests/test_context_economy.py`).
- Eval: 6 bulky tool outputs → 3 masked, **~48.9% estimated tokens saved**,
  recent output verbatim, reversible by ref, free-mode cost $0.
  Approval gate, end-to-end, disclosure, PII, oversight and requirement
  guard proofs unchanged.
- Honest limit: token counts are a ~4-chars/token estimate, labelled as
  such; masking is deterministic, no model summarization.

## Update paths (approval-first, nothing auto-installs)
- PWA/browser: service-worker cache is versioned from VERSION — banner
  "Update available / نئی اپڈیٹ" → tap → reload.
- Android (Termux): `bash forwardforge-android.sh update` asks before
  applying; APK wrapper loads the server UI so the PWA banner applies.
- Desktop: `python -m forwardforge.cli update` (backup first, approval
  prompt, rollback kept). `update-manifest.json` bumped to 1.6.0.
