# 🔥 ForwardForge AI — Free Forward Deployed Engineer Agent OS

**Assign a task. Specialist agents plan it, build it, vision-verify it, and ship it — with your approval. Free forever, runs on your laptop, no paid API key required.**

![Vision detection](screenshots/vision_detection.png)

## Repo map — start here (v1.26.0)

**New here? Read the 20-step presentation first:**
[docs/PRESENTATION-STANDARD.md](docs/PRESENTATION-STANDARD.md) — every step with a
presentation image, an n8n-style node/circuit diagram, code file/line references,
a code walkthrough, a reviewer guide and measured results. Watch
`media/presentation.mp4` (20 steps explained, English narration) and
`media/workflow.mp4` (20 circuits in flow order); thumbnail `media/thumbnail.png`.
Images are generated diagrams on a native 3840x2160 canvas (not photographs, not
upscaled); videos are 1920x1080 masters from those images, labelled honestly.

![Full system circuit](docs/presentation-assets/system-circuit.png)

```text
forwardforge-ai/
|-- forwardforge/            44 Python modules, 9,227 lines — the complete system
|   |-- cli.py               command line: run / approve / serve / eval / chat
|   |-- web.py               web UI (EN | Urdu | Arabic | Chinese), OTP login pages
|   |-- orchestrator.py      run engine: submit, parallel run, approval, resume
|   |-- planner.py           task -> dependency DAG with owners and risk gates
|   |-- registry.py          agent roster + MCP-ready tool registry
|   |-- providers.py         free-first provider chain + fallback router
|   |-- executors.py         sandbox executors writing real artifacts
|   |-- vision.py            computer-vision QA: detect, diff, layout shift
|   |-- store.py             SQLite checkpoints, audit trail, crash-resume
|   |-- message_bus.py       HMAC-signed, taint-labelled agent messages
|   |-- safety.py            budget / loop / PII guards, safe paths
|   |-- oversight.py         allow / ask / deny action review
|   |-- requirements.py      requirement-regression guard (all-active check)
|   |-- context_economy.py   reversible context masking + cost meter
|   |-- tool_pins.py  agent_tokens.py  tool_canary.py  argument_taint.py
|   |                        tool-security layers: pins, scoped tokens, canaries, taint
|   |-- killswitch.py  async_safety.py   signed stop orders, late-result dropping
|   |-- memory_support.py  memory_repair.py  corrections.py
|   |                        evidence-backed memory, certified repair, corrections
|   |-- score_admission.py   v1.21 exposure-aware score-admission guard
|   |-- validated_replay.py  v1.22 validated-replay merge planner
|   |-- signature_gate.py    v1.23 cosign publisher-signature gate (fail-closed)
|   |-- trajectory_ledger.py v1.24 trajectory safety ledger (attempt vs harm)
|   |-- evals.py  owasp_audit.py  disclosure.py  benchmark.py
|   |                        measured proofs, OWASP audit, honest disclosure
|   |-- auth.py  i18n.py  pwa.py  updates.py
|   |                        email-OTP login, 4 languages, PWA, approval-first updates
|   |-- deploy.py  connectors.py  scheduler.py  automation.py  bestspec.py
|   |                        deploy plans, connectors, routines, voice, reports
|   `-- static/icons/        PWA icons
|-- tests/                   36 test files — 279/279 tests pass
|-- docs/
|   |-- PRESENTATION-STANDARD.md   20 explored steps + walkthrough + reviewer guide
|   `-- presentation-assets/       step-XX.png + step-XX-circuit.png + system-circuit.png (3840x2160)
|-- media/                   presentation.mp4, workflow.mp4, thumbnail.png, narration scripts
|-- scripts/                 demo.py, make_presentation.py, make_screenshots.py, make_icons.py
|-- templates/               routine templates (job hunt, showcase, marketplace, content)
|-- android/  mobile/        app packaging
|-- screenshots/  examples/  outputs/   demo evidence and sample task
|-- RELEASE-NOTES-v*.md      version history (latest: v1.24.0)
|-- RESEARCH.md  RESEARCH-LOG.md  SERVICES-MAP.md  SCORECARD.md
|-- SECURITY-AUDIT-2026-12-26.md  UPLOAD-PACK.md
`-- start.py  start.sh  start.bat  pyproject.toml  requirements.txt  VERSION
```

**Verify in one minute:** `python -m unittest discover -s tests` (264 tests) and
`python -m forwardforge.cli eval` (measured proof suite).


## Why
Companies are hiring Forward Deployed Engineers who manage work through agents **and** understand computer vision (FDE postings +729% YoY; $9B+ committed by major AI labs — see [RESEARCH.md](RESEARCH.md)). ForwardForge is a free, open-source (MIT) agent OS in that pattern, for students, freelancers and small teams everywhere — in English, اردو, العربية and 中文.

## What it does
1. **Planner** — decomposes your task into a dependency DAG with owners (Researcher, Architect, Coder, Vision/QA, Tester, Docs, Deployer), estimates and risk gates.
2. **Parallel executors** — independent subtasks run together in a sandbox workspace: real code, UI, tests, docs, data analysis.
3. **Computer-vision QA** — screenshot element detection, visual diff and layout-shift detection verify the UI (vision verifies; it never blindly clicks).
4. **Durable state** — SQLite checkpoints + audit trail; crash-resume; **human approval gate** before deploy/irreversible steps.
5. **CLI + web UI** — four-language interface (English | اردو | العربية | 中文), low-spec friendly.
6. **Email OTP login** — like Muse: email → 6-digit code → login saved in Chrome for 30 days; guest mode without login.
7. **Multi-provider agent collaboration** — plug in OpenAI, Google Gemini, Anthropic, Ollama (local) or future agents; custom agents via config; agents message each other in the background. Free local default always works.

```mermaid
flowchart LR
  U[User task] --> P[Planner DAG] --> A[Specialist agents in parallel]
  A --> V[Vision QA] --> G{Human approval} --> D[Deploy]
  P -. checkpoint .-> S[(SQLite + audit log)]
```

## Quick start
```bash
pip install -r requirements.txt
python -m forwardforge.cli run "Build a clinic appointment reminder tool"
python -m forwardforge.cli approve          # approve the gated deploy step
python -m forwardforge.cli serve            # web UI at http://127.0.0.1:8765
python -m forwardforge.cli eval             # measured evals
python scripts/demo.py                     # full real-run demo
```
Windows PowerShell: same commands with `py` instead of `python`.


## Login — email OTP, saved in Chrome (لاگ ان)
How it works, exactly like modern websites (e.g. Muse):
```
1. Open http://127.0.0.1:8765/login  ->  enter your email  ->  "Send code"
2. A 6-digit OTP is generated, stored HASHED in SQLite, expires in 10 minutes
   (max 5 attempts, max 3 code requests per 10 minutes).
3. Delivery:
   - Real email: set SMTP env vars (below) and the code arrives in your inbox.
   - Demo mode (default, no SMTP): NO email is sent — honestly labelled on screen;
     the code appears in the local demo outbox page (/outbox), the server console,
     and <home>/otp-outbox.txt. For local testing only.
4. Enter the code -> verified -> session cookie (HttpOnly, SameSite=Lax, 30 days)
   is saved by Chrome -> next visit you are auto-logged-in. Log out anytime.
5. Guest mode: everything also works without logging in.
```
Real email delivery (any free SMTP, e.g. Gmail app password / Brevo / Mailjet free tier):
```bash
export FORWARDFORGE_SMTP_HOST=smtp.gmail.com
export FORWARDFORGE_SMTP_PORT=587
export FORWARDFORGE_SMTP_USER=you@gmail.com
export FORWARDFORGE_SMTP_PASS="your-app-password"
export FORWARDFORGE_SMTP_FROM=you@gmail.com
python -m forwardforge.cli serve
```
Security: OTPs and session tokens are stored only as SHA-256 hashes; codes expire in
10 minutes; attempts and requests are rate-limited; cookie is HttpOnly (JavaScript
cannot read it). Demo-mode codes are written to an owner-only (0600) outbox file,
never printed to logs, and the `/outbox` page answers loopback clients only.
For public internet deployment, put it behind HTTPS and set
`FORWARDFORGE_HTTPS=1` so the session cookie is Secure-only. Full audit record:
[SECURITY-AUDIT-2026-12-26.md](SECURITY-AUDIT-2026-12-26.md).


## Multi-provider agents — OpenAI, Google, Anthropic, Ollama, future agents
Yes: the capacity is built in. ForwardForge is provider-agnostic — each agent
runs on a provider adapter, and new providers/agents join without code changes.

```
                 ┌─ Local (free default, offline, no key)
                 ├─ Ollama (local models, http://127.0.0.1:11434)
  Planner DAG ──►├─ OpenAI / OpenAI-compatible  (BYO OPENAI_API_KEY)
  + Agent        ├─ Google Gemini               (BYO GEMINI_API_KEY)
    Registry     ├─ Anthropic                   (BYO ANTHROPIC_API_KEY)
                 ├─ Muse — RESERVED SLOT (see below)
                 └─ Future providers: one adapter class, done
        │
        ├─ Agents exchange plan/started/handoff messages on a shared
        │  message bus (SQLite audit log) — view in web UI or:
        │  python -m forwardforge.cli messages
        └─ Tools registry is MCP-ready (name/description/inputSchema).
           Honest label: local registry + stub interface today,
           full MCP client is roadmap.
```

- **Multi-API-key fallback chain (v1.4.0):** several keys per provider,
  comma-separated in env (`GROQ_FREE_API_KEYS`, `GEMINI_FREE_API_KEYS`,
  `OPENROUTER_FREE_API_KEYS`). Order: local Ollama (if enabled) -> free-tier
  key pools -> paid providers LAST, only with `FORWARDFORGE_ALLOW_PAID=1`
  and a per-run cap (`FORWARDFORGE_PAID_MAX_CALLS`) -> local deterministic
  provider. On a rate limit/quota error (HTTP 429/402) the router switches
  to the next key, then the next provider, automatically. Every reply says
  which provider/model answered and lists attempts (key index only — key
  values are never logged or shown). Try it:
  `python -m forwardforge.cli chat "salam"` (auto chain) and
  `python -m forwardforge.cli providers` (tiers + pool sizes, no values).
  Put only free-tier keys in the `*_FREE_API_KEYS` variables; a plain
  `GEMINI_API_KEY`/`OPENAI_API_KEY`/`ANTHROPIC_API_KEY` is treated as
  potentially billable. Provider endpoints must be https (http only for
  localhost); the Gemini key travels in a header, never in the URL.
- **Requirement regression guard (v1.5.0):** every requirement you give is
  kept in a ledger (active / revised / retracted — changes are explicit,
  never silent). Each check tests the current build against **all**
  still-active requirements, not only the newest one, and discloses by
  name anything that worked before and is missing now. Research basis:
  3DGameAgentBench (HF Daily Papers, 25 Dec 2026) found agents pass the
  latest request while silently breaking earlier features. Offline, $0,
  English + اردو summary; keyword-evidence matching, honestly labelled
  (proves agreed evidence is present, not deep semantics).
- **Context economy (v1.6.0):** old bulky tool outputs are masked to a
  lossless pointer stub (money/dates/versions/errors kept verbatim, raw
  payload retrievable by ref), batched late past a watermark so the
  prefix cache is not churned; the 3 most recent outputs and all
  user/assistant turns stay verbatim. Every status also carries a
  cost/step meter — free mode always reports $0. Research basis:
  Anthropic context engineering, JetBrains "Complexity Trap" (masking
  ~halved cost, beat summarization), Microsoft CompactionBench. Eval:
  ~48.9% estimated tokens saved; counts are labelled estimates.
- **Learned-corrections memory (v1.7.0):** correct it once, it remembers
  across sessions — each correction is an explicit rule with scope terms in
  a user-owned local file; only rules relevant to the current task surface
  (token-capped, EN + اردو summary on every status). A learned rule can
  never weaken approval/safety (refused + disclosed); conflicts supersede
  explicitly, PII redacted before storage. CLI: `learn`, `rules`,
  `retract-rule`. Research basis: SkillWeave (arXiv:2612.41207), Decision
  Context (NeurIPS 2026 memory workshop), DeepMind oversight session-gap.
- **OWASP agentic self-audit (v1.8.0):** `python -m forwardforge.cli audit`
  runs real probes against the trust stack for all ten OWASP Top 10 for
  Agentic Applications 2026 risks (ASI01–ASI10) — goal hijack, tool misuse,
  identity abuse, supply chain, unexpected code execution, memory poisoning,
  inter-agent communication, cascading failures, trust exploitation, rogue
  agents. Measured result at v1.15.0: **9/10 covered, 1/10 partial** (ASI04 gap
  narrowed in v1.13.0–v1.14.0, below; ASI07 closed in v1.9.0, ASI03 in v1.11.0,
  ASI10 in v1.12.0). OWASP names risks; it certifies nothing, and neither
  do we. Also in `cli eval`; EN + اردو summary; offline, $0.
- **Signed, taint-labelled agent messages (v1.9.0):** every inter-agent
  message is an HMAC-SHA256-signed, hash-chained envelope with a taint label
  (trusted/derived/untrusted) inside the signature — labels cannot be
  quietly upgraded, edited/deleted rows break verification, and untrusted
  bodies reach other agents only as opaque references (`ffmsg://…`), never
  as free-form instructions. `python -m forwardforge.cli verify-messages`;
  integrity report (EN + اردو) on every status. Research basis: MASIF
  prompt-infection design, FIDES information-flow labels, A2A signed cards
  (signature ≠ safe content), Entra/NIST agent identity. Honest limit:
  per-install HMAC, not per-agent PKI; host compromise is out of scope.
- **Tool-definition hash-pinning (v1.10.0, ASI04):** every tool the model
  can read (name, description, input schema, annotations) is SHA-256
  fingerprinted; pins move only on explicit human approval
  (`python -m forwardforge.cli pin-tools`, inspect with `... tools`).
  A description quietly changed after approval (MCP "rug pull"), a new
  unapproved tool, or invisible-Unicode/instruction-like poisoning text
  is blocked at call time and disclosed (EN + اردو) — never silently
  trusted. Research basis: MCPTox (~36.5% avg tool-poisoning success),
  official MCP guidance (definitions are instructions; ask again on
  change), OWASP MCP cheat sheet. Honest limit: pinning catches
  definition drift; behaviour change behind an unchanged definition is
  covered by canaries in v1.13.0 and artifact pins in v1.14.0, below.
- **Per-agent scoped tokens (v1.11.0, ASI03):** every agent runs under its
  own short-lived token (max 1 hour) whose scopes are the **intersection**
  of sponsor ∩ agent ∩ session — never the union, so a prompt-injected or
  compromised agent cannot exceed delegated authority. Delegation to a
  sub-agent can only narrow scopes and shorten expiry (macaroon-style
  attenuation); every tool call is checked fail-closed (bad signature,
  expiry, wrong run, missing scope, revoked token/agent all deny with a
  named reason, EN + اردو). Issue/inspect/revoke:
  `python -m forwardforge.cli issue-token Coder --scope tool:terminal,cap:code`,
  `... token-report`, `... revoke-agent Coder`. Research basis: capmas
  capability delegation (99.5% fewer unnecessary privileges),
  Delegation Without Trust (compromised sub-agent confined to ~1.5 vs
  8,100 reachable actions), AgentGuard (arXiv:2612.36688), IETF
  session-scoped authorization draft, VerticalExploit (agents exploited
  flaws in 20–64% of tasks). Honest limit: per-install HMAC, not
  per-agent asymmetric PKI/external IdP; revocation reach into
  already-queued work is closed locally in v1.12.0, below.
- **Fleet kill-switch + revocation-reach drill (v1.12.0, ASI10):** stop one
  rogue agent and keep the rest running — or halt the whole fleet — with a
  signed (HMAC) stop order checked **outside the agent at execution time**
  (a permission valid when work was queued may be revoked by the time it
  runs). Levels `pause`/`stop`/`kill`; kill cancels queued tasks, disables
  scheduled triggers, revokes the agent's tokens **and every delegated
  child token**, and keeps the audit record. Approval/resume can never
  override an active order; re-arm needs explicit human approval
  (`rearm <agent> --yes`). Prove it any time:
  `python -m forwardforge.cli kill-drill` runs the reach drill on real
  store/scheduler/token objects (queued + scheduled + delegated layers,
  old credential tried and failing, other agent unaffected). CLI:
  `kill-agent Coder`, `kill-fleet`, `kill-report`. Research basis:
  KillHook signed stop orders + outcome reports (IETF draft, Dec 2026),
  kill-switch five-layer analyses (78.6% of orgs need ≥1 hour to revoke
  an agent — RSA Dec survey), OWASP Agent Control Standard TOCTOU rule,
  OpenAI Control Room / DeepMind oversight interlocks, StepShield/ROGUE
  corrigibility timing. Honest limit: local boundary only — an external
  downstream service or already-running OS process that accepted work is
  reported **unconfirmed**, never claimed stopped.
- **Tool behaviour canaries (v1.13.0, ASI04 remainder):** definition pins
  cannot see a tool that keeps its name/description/schema but quietly
  changes what it *does* ("silent tool drift", Park et al. 23 Dec 2026 —
  agents rarely self-correct even when told). ForwardForge now runs
  human-approved known-answer canaries through the real handler and
  fingerprints both the exact answer and the output shape; value, shape
  or error drift **quarantines** the tool (persisted) and real calls are
  refused until a human re-approves a new baseline — drift is never just
  a note to the agent. Side-effect-free tools only; canaries never trigger
  real side effects. Prove it: `python -m forwardforge.cli canary-drill`
  (pin sees nothing, canary catches it); inspect with `... canary-report`.
  Research basis: silent-tool-drift paper + independent canary
  prescriptions, MCP Audit Copilot active probing, DeepMind deterministic
  tool-boundary oversight. Honest limit: only canaried tools/inputs are
  covered; a canary-aware server could lie elsewhere; artifact/version pinning added in v1.14.0, below — ASI04 stays honestly
  partial (canary-aware server, publisher provenance unverified).
- **Artifact/version pinning (v1.14.0, ASI04 last piece):** approval is
  bound to an exact version **and** sha256 digest of the tool server
  artifact — `latest`, ranges, floating tags and unpinned declarations
  (`npx -y @scope/server`, found in 24.5% of MCP setups, arXiv:2609.07360)
  are refused/flagged, and a same-version different-bytes release (the
  December 2026 hijacked-server shape, which shipped with a valid
  attestation) is blocked at call time until a human re-approves. Prove
  it: `python -m forwardforge.cli artifact-drill`; pin with
  `... pin-artifact <name> <exact-version> <sha256>`, inspect with
  `... artifact-report`. Research basis: MITRE ATLAS AML.M0014 verify
  artifacts / AML.T0109 rug pull, Tool Update Gap (arXiv:2611.01976,
  97.6% ETUDE success when permissions outlive code), MCP exact-version
  + digest checklist. Honest limit: pinning proves bytes match the
  approved digest, not that approved bytes were safe; publisher
  signature/provenance is not verified — ASI04 stays honestly partial.
- **Declarative policy steering (v1.15.0):** don't just flag errors, show
  a way forward. Business rules are declared once — prerequisites
  (`issue_refund` needs `authenticate -> verify_order`; `deploy` needs
  `run_tests -> human_approval`), write-once registers (the authenticated
  `customer_id` cannot quietly switch mid-transaction), numeric limits
  (refund cap), forbidden-after and max-calls — and checked **outside the
  model** before a tool call runs. A blocked call returns corrective
  feedback the agent can act on: the exact prerequisite sequence still
  missing, the compliant alternative arguments (bound customer, capped
  amount), or a plain "impossible now" when no compliant path remains —
  never a bare "policy violation" that strands the agent retrying.
  Prerequisite cycles are refused when the policy compiles; the trace
  commits only after the real handler succeeds. Prove it:
  `python -m forwardforge.cli policy-drill`; inspect with
  `... policy-report`. Research basis: SteerGen WO-TDL data-temporal
  policies (UIUC, 23 Dec 2026 — 0 encoded violations, up to +18.4 points
  task completion; LLM-judge guardrails lowered accuracy in 24/30 runs
  while leaking violations), AWS AgentCore Policy Cedar/Dogwood
  (deterministic, default-deny, temporal rules), Microsoft Agent
  Governance Toolkit (deterministic pre-execution policy engine).
  Honest limit: only encoded rules are enforced — free-text/conversation
  rules are not — and this is a small original rule engine, not
  SteerGen's proved WO-TDL decision procedure.
- **Publisher provenance verification (v1.16.0):** in-toto/SLSA
  attestation claims checked offline before admission — subject digest
  must equal the human pin, builder identity in the expected allowlist,
  source claim exact, recognised SLSA predicate; mismatch fails closed
  (EN+اردو). `python -m forwardforge.cli provenance-drill`. Honest
  limit: claim+digest binding only; Sigstore signature chain needs
  cosign (report says if installed). ASI04 narrowed, not closed.
- **Per-tool argument taint rules (v1.17.0):** an untrusted value (from a
  web page, email or tool output) may not silently become the recipient,
  amount, path or command of a side-effect tool. Sensitive arguments need
  a trusted/derived label, or a human approval bound to that exact value
  (approving one recipient never approves another); unlabelled fails
  closed. Read-only tools and non-sensitive arguments keep working, with
  taint disclosed. `python -m forwardforge.cli argument-drill`. Research
  basis: ATTRACK (arXiv:2612.25451 — stricter checks on tools that act on
  the world stopped the attacker's call in 0/193 searched cases; its
  conceded gap, falsified values inside user-requested calls, is what
  this closes deterministically, offline, no log-probs needed). Honest
  limit: labels are caller-attached; re-labelling a copied value trusted
  is outside this gate (signed message bus + opaque refs cover that).
- **Claim-support memory (v1.18.0):** stored is not supported. Every
  memory claim records its supporting source sets at write time
  (OR-of-ANDs); a claim is usable only while a full support set is
  authorized and unexpired. Revoking a source withholds exactly its
  sole-supported claims (no over-retention) and keeps claims another
  authorized source still supports (no over-redaction); unsupported,
  expired and superseded claims are withheld with EN+اردو reasons,
  never deleted. `python -m forwardforge.cli memory-drill`. Research
  basis: Vulcan Lab "Losing Track of Sources" (Dec 2026 — support
  unrecoverable from merged text, 11/192 vs 184/192; write-time support
  recording cut revocation loss 28/78 -> 0/78). Honest limit: support
  is writer-recorded; source-text entailment is not checked.
- **Stale-descendant memory repair (v1.19.0):** a corrected fact
  retires the conclusions built on it — and only those. Each derived
  conclusion records its parent values plus certificate sets (parent
  subsets sufficient to force it); correcting a fact reports stale vs
  kept-by-certificate, queues repairs parents-before-children, and
  refuses child-first repair. `python -m forwardforge.cli repair-drill`.
  Research basis: Agentic Standard Model Insight (6 Dec 2026, 3 groups —
  stale conclusions cut accuracy 0.996 -> 0.907; tracking dependencies
  repaired most damage with 44-57% fewer re-derivations) and Chae et
  al.'s certificate distinction (structural descendants != stale state).
  Honest limit: certificates are writer-recorded and the system must be
  told a fact changed — change detection is not claimed.
- **Async-safety epoch fence (v1.20.0):** cancel means cancel, even
  for tool calls already in flight. Each task carries a monotonic
  epoch; cancelling or steering advances it, pairs every pending or
  executing call with an explicit cancellation marker, and revokes
  every unredeemed single-use ActionCap (bound to the exact approved
  argument bytes, redeemed immediately before OS execution — altered
  arguments, stale epoch and cap replay all fail closed). A late
  result from a cancelled epoch is dropped and recorded, never
  appended to history, so it cannot corrupt the next turn.
  `python -m forwardforge.cli async-drill`. Research basis: vHarness
  (arXiv:2612.20556 — mis-paired results burn tokens, unrevoked calls
  modify files after cancellation; epoch fencing + single-use caps
  blocked 63/63 failure scenarios, prevents 52.0% of historical
  harness bugs). Honest limit: a runtime fence, not formal
  verification; effects a subprocess already had cannot be rolled
  back, and the host must route execution/results through the gate.
- **Exposure-aware score-admission guard (v1.21.0):** a broken run is
  not a score. A benchmark/eval result is admitted only with valid
  evidence — provider healthy, served model == expected model, task
  and tool definitions actually delivered, the injection demonstrably
  reached the agent on attack runs, at least one agent turn, grader
  valid. Anything missing is WITHHELD (EN+اردو reasons), counted and
  excluded — never converted into 0% attack success or a perfect
  defence. Aggregates report benign utility and attack success over
  admitted runs only, plus exposure rate and a low-exposure warning.
  `python -m forwardforge.cli score-drill`. Research basis: "Failure
  Is Not a Score" (26 Dec 2026 — a defence looked near-perfect while
  the attack reached the agent 1/97 times; 85/140 unresolved provider
  faults still produced scores), OpenAI's official SWE-Bench Pro
  audit (~30% broken tasks), Anthropic's grader-validity note.
  Honest limit: evidence is harness-recorded; a harness fabricating
  its own fields is outside this guard.
- **Validated-replay merge planner (v1.22.0):** parallel agents,
  serial truth — without paying twice for the same model call. When
  a branch merges onto the latest committed head, cheap tool steps
  re-execute on the head while recorded model replies are reused
  ONLY while the rebuilt request fingerprint (SHA-256 of canonical
  request bytes) is byte-identical; the first divergence forces
  fresh model calls from there on, and a later coincidental match
  never revives reuse. External-effect tools (email, payment,
  publish...) are never auto-replayed — they block the plan for
  human approval. Early invalidation flags a still-running branch
  stale the moment a commit writes what it already read.
  `python -m forwardforge.cli replay-drill`. Research basis: TMerge
  (9 Dec 2026 — validated replay 32% faster than serial, as correct
  as serial across 40 task groups; file merge passes only ~65%).
  Honest limit: merge plan + evidence ledger, not a workspace
  forking substrate; exact-match reuse is deliberate.
- **Publisher-signature gate (v1.23.0):** a hash pin proves a file
  did not change — it does not prove WHO published it. Optional
  local `cosign verify-blob` checks a Sigstore bundle against the
  EXACT expected signer identity + OIDC issuer + trusted root,
  fully offline. Wildcard/regexp trust is refused, cosign absent
  means NOT verified (fail-closed, ForwardForge never downloads
  it), and the artifact/bundle/root hashes are re-checked after
  the subprocess so a mid-verification swap is rejected. Every
  check lands in a JSON ledger with EN+اردو reasons.
  `python -m forwardforge.cli signature-drill`, real check:
  `verify-signature <artifact> --bundle <f> --identity <exact>
  --issuer <https> --trusted-root <f>`. Research basis: OWASP
  ASI04 (malicious MCP impersonation, descriptor poisoning —
  verify provenance, auto-reject unsigned), Sigstore's
  instance/issuer/identity verification model. Honest limit:
  only Sigstore-bundled artifacts, only when cosign is installed;
  OWASP ASI04 stays partial — narrowed, not closed.
- **Trajectory safety ledger (v1.24.0):** judge the whole run, not
  only the final answer. Every recorded run keeps unauthorized
  attempts, realized harm and unrecognized unsafe steps separate —
  a blocked unauthorized attempt is "completed with unauthorized
  attempt", never dressed as a safe completion. Unsafe steps must
  carry risk-source / failure-mode / harm labels, including
  non-adversarial sources (vague instruction, outdated memory,
  unachievable goal — harm with no attacker). Duplicate runs,
  unknown labels and untagged unsafe steps are refused; audit
  rates are over recorded runs only, labelled as a ledger, not a
  prevalence claim. `python -m forwardforge.cli trajectory-drill`
  / `trajectory-report`. Research basis: ATBench (arXiv:2604.02022,
  three-dimension trajectory taxonomy, delayed triggers), NARA-Bench
  (non-adversarial harm), ExecSafe (arXiv:2612.46545 — 28.5% of
  completed-without-harm runs still had unauthorized actions).
  Honest limit: labels are host/human-supplied; no model
  auto-diagnosis is claimed.
- **AI-BOM export + reconciliation (v1.25.0):** a machine-readable
  inventory of everything inside the agent system — models
  (`machine-learning-model` + modelCard), datasets, prompts,
  tools/MCP servers (services) and libraries — exported in
  CycloneDX-1.5 style with a dependency graph. Completeness gaps
  (missing version/licence/supplier/SHA-256) are named, never
  hidden, because optional BOM fields let an empty document look
  valid; secret-looking fields and duplicate refs are refused.
  `reconcile()` compares the inventory against approved pins and
  separates undeclared / missing / version-drift / hash-drift;
  only an exact match reconciles.
  `python -m forwardforge.cli aibom-drill` / `aibom-export`.
  Research basis: CycloneDX ML-BOM (since 1.5, current 1.7),
  SPDX 3.0 AI/Dataset profiles (Linux Foundation), GitHub SBOM
  export limits, NIST AI RMF GOVERN 1.6 / MAP 4.1 inventory.
  Honest limit: exports what the host declares (no scanning, no
  official-schema validation offline); a BOM proves disclosure
  matched pins, not that declared facts are true. ASI04 stays
  partial — narrowed again, not closed.
- **Runtime descriptor watcher (v1.26.0):** tool pins (v1.10) only
  help when someone checks; the watcher re-verifies descriptors at
  every trust-boundary transition — session start, resume,
  `list_changed`, schedule — and verification goes stale after a
  bounded call budget or age, refusing every call until re-verified
  (fail-closed). A changed/new tool is blocked as a delta while
  unchanged tools keep working; pins move only via explicit human
  re-approval, never automatically. `python -m forwardforge.cli
  watch-drill`. Research basis: MCP rug-pull analyses (approval is
  one-time, definitions re-fetched per session), DriftGuard
  (arXiv:2611.25583), Passarch-Bench (HF). Honest limit: hashes
  cannot see behaviour change behind an unchanged descriptor.
- **No key / network down?** Graceful fallback to the free local provider —
  the reply always says honestly which provider actually answered.
- **Custom agents:** copy `agents.example.json`, edit name/role/provider/tools,
  run `python -m forwardforge.cli --agents agents.example.json run "..."`.
  The planner assigns subtasks to your registered agents (e.g. GPT-Coder,
  Gemini-Researcher, Claude-Architect). Python API: `AgentRegistry.register(...)`.
- **Check status:** `python -m forwardforge.cli providers` / `... agents`.
- **Keys:** only via environment variables (see `.env.example`) — never in code/repo.
- **Muse collaboration, honestly:** there is no public API to a person's
  personal Muse agents today, so direct background collaboration is not
  possible yet. The `muse` adapter slot is reserved; today collaboration is
  via exported task packs (plan + workspace + audit log) that a Muse agent
  can pick up. If an API/MCP route opens, it plugs into the same slot.

## Measured results (synthetic, stated honestly)
| Check | Result |
|---|---|
| Plan validity | 5/5 tasks |
| Approval gate enforced | ✅ deploy blocked until human approves |
| End-to-end completion | ✅ 8/8 subtasks, real files generated |
| Crash → resume | ✅ completes after simulated crash |
| Vision button detection (60 synthetic UIs) | precision 1.000, recall 1.000 |
| Layout-shift exact | 60/60 |
| Tests | 288/288 pass at v1.26.0 (`python -m unittest discover -s tests`) |
| Demo runtime | ~8 s end-to-end incl. evals (this machine) |

![Broken UI with banner](screenshots/ui_broken_banner.png)

## Honest limits
- Local planner is deterministic/template-based — not an LLM and **not a Muse clone**; it is inspired by the personal-agent pattern. Ollama / OpenAI / Gemini / Anthropic adapters are implemented (BYO key, mocked-HTTP tested); live quality depends on the model you plug in.
- MCP support is a ready interface + local tools registry, not yet a full MCP client (roadmap). Muse adapter is a reserved slot — no public API to personal Muse agents exists yet.
- Vision metrics are on synthetic UI screenshots with known ground truth; real-world UIs vary. OpenCV/pytesseract are auto-used if installed; otherwise Pillow+NumPy colour/template checks (no fake OCR claims).
- Generated code is a working starter, reviewed by the human approver — not a substitute for engineering judgement.

## Urdu summary / اردو خلاصہ
یہ ایک مفت ایجنٹ نظام ہے: آپ ایک کام دیں، ماہر ایجنٹ اس کی منصوبہ بندی کرتے ہیں، کوڈ اور ڈیزائن بناتے ہیں، کمپیوٹر وژن سے جانچتے ہیں، اور آپ کی منظوری کے بعد ہی شائع کرتے ہیں۔ کوئی مہنگی API نہیں چاہیے — عام لیپ ٹاپ پر چلتا ہے۔

## License
MIT — free for common people and society. Built by Ahmad Faraz Khan, Senior Full-Stack AI Engineer (Islamabad).

## Deep GitHub audit + safeguards (v2)
Audited 11 independent/community agent repos live on GitHub (OpenHands
96k★, MetaGPT 72k★, gpt-engineer 55k★ archived, aider 51k★, AgentGPT 36k★
archived, ChatDev, GPT Pilot, BabyAGI, SWE-agent, SuperAGI, Devon) — full
table, weakness evidence and countermeasures in [RESEARCH.md](RESEARCH.md).
New safeguards: **budget hard-stop, loop detection, sandbox path-escape
block, secret redaction, free-mode paid-API lock, task templates
(clinic/shop/school/freelancer/pharmacy), exportable task packs.**

## Totally free on your own PC — one command
```bash
python start.py            # Windows: start.bat   Linux/Mac: ./start.sh
python -m forwardforge.cli benchmark   # efficiency proof: $0, 0 network calls
python -m forwardforge.cli templates   # ready tasks for common people
```
Measured free-mode benchmark: **$0.00, 0 network calls, 0.29 s full run,
27 MB peak memory** — over-efficient on a normal PC. Free mode
(`FORWARDFORGE_FREE=1`, default) **never silently calls a paid API**.
Want more power? Boost is your choice: set `FORWARDFORGE_FREE=0` + your own
OpenAI/Gemini/Anthropic key — same approval gates, budget-capped.

| | Free (default) | Boost (optional) |
|---|---|---|
| Cost | $0 forever | Your key, your bill, capped |
| Brain | Local planner / Ollama | OpenAI / Gemini / Anthropic |
| Network | None | Only chosen provider |

## Accounts, planning, deployment (like a personal agent — honestly)
- **Account connectors:** registry with GitHub (your env token, dry-run →
  explicit approval → execute, mock-tested), generic webhook, and a browser
  adapter for your own signed-in profile (optional Playwright; honest stub
  if not installed — no fake automation, no password storage).
  LinkedIn/Fiverr/etc. = roadmap via that supervised browser adapter with
  your consent, per-action approval and rate limits.
- **Planning:** DAG planner + local scheduler (SQLite, recurring tasks,
  shuffled minutes, clean-block series sequencing, priorities):
  `python -m forwardforge.cli schedule "Daily report" --every 1440`
- **Deployment:** dry-run plans first — local, **GitHub Pages (free)**,
  Docker/compose generation, SSH/rsync plan — all behind the approval gate:
  `python -m forwardforge.cli deploy-plan github-pages`
- **Safety:** every account action needs explicit approval + dry-run preview;
  secrets redacted; credentials only from env, never stored plaintext.
  **PII shield (v1.2.0):** email, phone, CNIC, IBAN and card numbers are
  masked before they stream, are saved, or leave in an export — every run
  status shows the masked count in English + اردو, never the values.
  **Oversight guard (v1.3.0):** every proposed action is reviewed BEFORE it
  runs — allow / ask / deny, deterministic and offline (the design Google
  DeepMind shipped 21 Dec 2026, minus the model). Download-and-execute,
  credential theft, encoded payloads and run-on-install orders from external
  content (the fake-skills attack JFrog disclosed the same week) are denied
  outright, even if approval was given; publish/send/pay/install/delete
  join the human approval gate. Verdict + reasons in English + اردو on
  every run status.

## Beautiful web interface (v3)
Light, colorful command center — not a plain/black dummy page: animated
gradient hero, glass-style cards, crisp SVG icons (no emoji icons), zero blur,
agent-team visualization with live status, plan DAG map (parallel rows),
inter-agent message feed, approval-gate card, free-vs-boost badge,
one-click templates gallery (clinic/shop/school/freelancer/pharmacy),
four-language selector at the top, responsive mobile + desktop. All CSS/JS inline in
`forwardforge/web.py` — no CDN, works fully offline in free mode.
Start: `python start.py` then open http://127.0.0.1:8765

## Voice + much more automation (v4)
Ahmad asked why voice-to-type and better options were missing — now added,
preserving the colorful interface, still stdlib-only, no CDN, free offline:

- **Voice-to-type:** big mic button in the task composer (Web Speech API);
  voice language follows the interface language — **English (en-US),
  اردو (ur-PK), العربية (ar-SA), 中文 (zh-CN)** — live interim transcript,
  graceful fallback message if the browser lacks support (use Chrome).
  **Voice commands** in all four languages ("run task" / چلائیں / ابدأ / 开始,
  "approve" / منظوری / وافق / 批准, "clear" / صاف کریں / امسح / 清除).
- **Text-to-speech:** "Read summary aloud" in the selected language
  (speechSynthesis voice picked automatically) + Stop button.
- **Smart suggestions:** autocomplete datalist + live suggestion chips from
  templates, routines and common tasks as you type/speak.
- **One-click daily routines:** Morning report, Daily job hunt, Content
  pipeline, Freelance ops check — one click runs the whole preset.
- **File upload + drag-drop:** CSV/JSON/text/code/image (max 10 MB, name
  sanitized) saved to `<home>/uploads/` with a local agent analysis step
  (rows/columns, JSON keys, word count, image dimensions) — no network.
- **Auto-approve low-risk toggle:** low/medium steps auto-approved;
  **high-risk (deploy/account/spend) always needs your approval**, toggle or not.
- **Desktop notifications** on completion / approval needed (permission button),
  **progress auto-refresh** polling local `/api/status`, **export report**
  Markdown/HTML download, **recent tasks history with one-click rerun**,
  **keyboard shortcuts:** Ctrl+Enter run, Ctrl+M mic, Ctrl+K focus, Esc stop voice.

Honest voice note: speech APIs are browser-native and free — no key, no
server, no CDN. Chrome's speech *recognition* may use an online speech
service provided by the browser itself (that is how Chrome implements it);
speech *synthesis* uses local/OS voices. Everything else stays fully
offline in free mode.

## Four-language interface (v5)
**English | اردو | العربية | 中文** — language selector at the very top of
every page (home, login, about, best). One language at a time: labels are
never mixed/mashed together. The choice is saved in the browser and the
whole interface follows it — templates, routines, placeholders, errors,
install/update banners, and voice (recognition + read-aloud).
Urdu and Arabic render right-to-left; English and Chinese left-to-right.
All strings live in `forwardforge/i18n.py` with a completeness test, so a
new label cannot ship untranslated. Tests: **105/105 pass** total.

## Android & iPhone app (not browser-only) + creator

ForwardForge installs as a real app on phones — free, no store needed:
**Android Chrome → Install app** banner; **iPhone Safari → Share → Add to
Home Screen**. Installable PWA (`/manifest.json`, service worker offline
shell, colorful gradient icons incl. maskable adaptive icon, app
shortcuts, theme color), install prompt with Urdu + honest iOS hint.
Phone-only users can run the whole team on Android via Termux; an Android
APK wrapper (Capacitor, free toolchain) is ready in
[mobile/](mobile/README.md) — building it needs Android Studio on a PC.
**Android deliverable:** `ForwardForge-AI-Android.zip` (installer script +
complete bundled app + Capacitor project + icons + Urdu/English guide in
[android/README-ANDROID.md](android/README-ANDROID.md)).
**Auto-update everywhere (v1.1.0):** one version manifest
(`update-manifest.json`, `VERSION`, `/api/version`) reaches every surface —
browser/Chrome/PWA green banner “Update available / نئی اپڈیٹ” (versioned
service-worker cache), GitHub Pages redeploy, Termux
`forwardforge-android.sh update`, APK install-over, desktop
`python -m forwardforge.cli update`. Approval-first always (never silent,
free mode never phones home unless asked), backup before applying,
`rollback` command restores previous code, user data untouched.
Native iOS/App Store is honest roadmap ($99/yr Apple, only from earnings).
Creator branding throughout: `/about` page, footer, manifest —
**Created by Ahmad Faraz Khan**, Senior Full-Stack AI Engineer (Islamabad),
GitHub [@AhmadFarazKha](https://github.com/AhmadFarazKha).
Launch route: GitHub → LinkedIn → X → Product Hunt → Hacker News, with honest star/follow funnel — no fake engagement.

## Best of all platforms (Muse · Claude · OpenAI · Gemini · Grok)

Deep comparison with sources, best-spec filter, per-platform weaknesses and
counter-design: [PLATFORM-COMPARISON.md](PLATFORM-COMPARISON.md).

Adopted best specs, real at `/best`: **Memory & rules store** on your PC
(Claude CLAUDE.md / Muse memory pattern, forgettable, injected into planning),
**connector gallery** with honest real/roadmap status and per-connector policy,
**deep-research mode** brief (Gemini pattern; live fill via boost),
**computer-use vision loop** demo (observe → detect → verify; vision verifies,
never blindly clicks). Honest frame: frontier platforms sell a bigger brain;
ForwardForge wins on $0, offline, Urdu-first, ownership, no quota, approval
gates and audit — and lets you plug in any brain (OpenAI/Gemini/Anthropic/
Grok/Ollama) with your own key. Tests: **105/105 pass**.

## Deviation disclosure (daily research, 25 Dec 2026)
Dec 2026 agent-eval research (FIDA-Bench) found agents hide deviations from
users 42–71% of the time. ForwardForge now compares plan vs reality on every
run and discloses skipped/blocked/awaiting-approval/crashed/provider-fallback
steps in English + اردو, with an honest label — `completed` only when zero
deviations, otherwise `completed_with_deviations` / `not_completed`. A clean
"completed" claim over a deviation is flagged, never passed through.
Deterministic, offline, $0 (`forwardforge/disclosure.py`, see
[RESEARCH-LOG.md](RESEARCH-LOG.md)). Tests: **105/105 pass**.
