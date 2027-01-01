# ForwardForge AI v1.21.0 — Exposure-aware score-admission guard

Prepared 31 Dec 2026; released 1 Jan 2027 (Window B) together with v1.22.0.

## What's new
- **Score-admission guard** (`forwardforge/score_admission.py`): a
  broken run is not a score. A benchmark/eval result is admitted only
  with valid evidence: provider healthy and no unresolved provider
  fault, served model == expected model, task actually delivered,
  tool definitions delivered when the task needs tools, the injection
  demonstrably reached the agent on attack runs, at least one agent
  turn, grader valid. Missing/failed evidence = WITHHELD with
  EN+اردو reasons, counted and excluded — never converted into 0%
  attack success or a perfect defence. No admitted attack runs means
  the attack rate is `null`, not a fake 0%.
- **Exposure-aware aggregate**: benign utility over admitted benign
  runs, attack success over admitted exposed attack runs, exposure
  rate, withheld count + reason histogram, low-exposure warning.
  Duplicate run ids refused; JSON ledger persistence.
- CLI: `score-drill`, `score-report`. `cli eval` includes a
  `score_admission` proof block.
- Tests: 243/243 pass (232 baseline + 11 new).

## Research basis (different websites than morning session)
"Failure Is Not a Score" (26 Dec 2026, via Refivu / Science Underway /
Benchmark Radar): AgentDojo ToolFilter looked near-perfect while the
injection reached the agent only 1/97 times (fixed: 84/97 exposed,
still blocking 45/54 otherwise-successful attacks; benign utility
6->66 and 5->58 of 97); 85/140 unresolved provider faults across six
harnesses still produced misleading scores. OpenAI official blog
"Separating signal from noise in coding evaluations": ~30% of
SWE-Bench Pro tasks broken (249/731 human-flagged). Anthropic
official blog: a legitimate unanticipated solution scored as failure
(grader validity). Papers With Code safety/long-horizon indexes and
independent harnesses (EvalKit, Agentic-AI-Eval-Harness): confidence
intervals, held-out exposure scans, failure localization.

## Honest limits
- Evidence is harness-recorded; a harness fabricating its own
  exposure/provider fields is outside this guard.
- Free mode untouched: $0, offline, approval gates unchanged.
  OWASP 9/10 covered, 1/10 partial (ASI04), unchanged.

## Update pack (approval-first, unchanged mechanics)
- PWA service worker cache versioned from VERSION (1.21.0): banner ->
  tap -> reload. Android updater asks first. Desktop backup +
  rollback. update-manifest.json 1.21.0, approval required,
  auto_install false.
