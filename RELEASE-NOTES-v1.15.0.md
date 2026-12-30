# ForwardForge AI v1.15.0 — Declarative policy steering

Prepared locally 29 Dec 2026 (4:48 PM PKT, session 2 of 3), NOT uploaded —
scheduled GitHub window only. $0 spent, free mode untouched.

- Declarative business rules checked outside the model before a tool call
  runs (`forwardforge/policy_steering.py`, registry call gate, CLI
  `policy-drill` / `policy-report`, `cli eval` proof): prerequisites,
  write-once registers, numeric limits, forbidden-after, max-calls.
- A blocked call returns a way forward, not a bare flag: exact missing
  prerequisite sequence (`authenticate -> verify_order` before refund;
  `run_tests -> human_approval` before deploy), compliant alternative
  arguments (bound customer_id, capped amount), or a plain "impossible
  now" (second refund / refund after cancellation). EN + اردو feedback.
- Prerequisite cycles refused at policy compile time; trace commits only
  after the real handler succeeds.
- Research basis: SteerGen WO-TDL (UIUC, 23 Dec 2026; 0 encoded
  violations, up to +18.4 points), AWS AgentCore Policy Cedar/Dogwood,
  Microsoft Agent Governance Toolkit, independent GitHub/PyPI guardrails.
  Original small rule engine — not SteerGen's proved WO-TDL procedure;
  only encoded rules are enforced.
- Tests: 186/186 pass (177 baseline + 9 new). OWASP audit unchanged:
  9/10 covered, 1/10 partial (ASI04, named honestly).
- Update pack: PWA banner tap-to-reload (cache versioned from VERSION),
  Android updater asks first, desktop backup+rollback,
  update-manifest.json 1.15.0, approval required (unchanged).
