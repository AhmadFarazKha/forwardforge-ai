"""CLI: forwardforge run|status|approve|resume|eval|serve"""
import argparse, json
from .orchestrator import ForwardForge
from .evals import run_evals

def main(argv=None):
    ap = argparse.ArgumentParser(prog="forwardforge",
        description="ForwardForge AI — free Forward Deployed Engineer agent OS (English / اردو)")
    ap.add_argument("--home", default=".forwardforge")
    ap.add_argument("--agents", help="JSON config with custom agents (see agents.example.json)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("task"); r.add_argument("--approve", action="store_true")
    for name in ("status","approve","resume"):
        p = sub.add_parser(name); p.add_argument("run_id", nargs="?")
    sub.add_parser("eval"); sub.add_parser("agents"); sub.add_parser("providers"); sub.add_parser("audit"); sub.add_parser("verify-messages")
    ln = sub.add_parser("learn"); ln.add_argument("rule")
    ln.add_argument("--scope", default="", help="comma-separated scope terms")
    rl = sub.add_parser("rules"); rl.add_argument("task", nargs="?", default="")
    rt = sub.add_parser("retract-rule"); rt.add_argument("rule_id")
    ch = sub.add_parser("chat"); ch.add_argument("prompt"); ch.add_argument("--provider", default="auto")
    sub.add_parser("templates"); sub.add_parser("benchmark"); sub.add_parser("connectors"); sub.add_parser("tools"); sub.add_parser("pin-tools")
    it = sub.add_parser("issue-token"); it.add_argument("agent")
    it.add_argument("--scope", required=True,
                    help="comma-separated scopes, e.g. tool:terminal,cap:code")
    it.add_argument("--ttl", type=int, default=900)
    ra = sub.add_parser("revoke-agent"); ra.add_argument("agent")
    sub.add_parser("token-report")
    ka = sub.add_parser("kill-agent"); ka.add_argument("agent")
    ka.add_argument("--level", default="kill",
                    choices=["pause", "stop", "kill"])
    ka.add_argument("--reason", default="operator stop")
    kf = sub.add_parser("kill-fleet")
    kf.add_argument("--level", default="kill",
                    choices=["pause", "stop", "kill"])
    kf.add_argument("--reason", default="operator stop")
    sub.add_parser("kill-report"); sub.add_parser("kill-drill"); sub.add_parser("canary-drill"); sub.add_parser("canary-report"); sub.add_parser("artifact-drill"); sub.add_parser("artifact-report"); sub.add_parser("policy-drill"); sub.add_parser("policy-report"); sub.add_parser("provenance-drill"); sub.add_parser("provenance-report"); sub.add_parser("argument-drill"); sub.add_parser("argument-report"); sub.add_parser("memory-drill"); sub.add_parser("memory-report"); sub.add_parser("repair-drill"); sub.add_parser("repair-report"); sub.add_parser("async-drill"); sub.add_parser("async-report"); sub.add_parser("score-drill"); sub.add_parser("score-report"); sub.add_parser("replay-drill"); sub.add_parser("replay-report"); sub.add_parser("signature-drill"); sub.add_parser("signature-report"); sub.add_parser("trajectory-drill"); sub.add_parser("trajectory-report"); sub.add_parser("aibom-drill"); sub.add_parser("aibom-export"); sub.add_parser("watch-drill")
    vs = sub.add_parser("verify-signature"); vs.add_argument("artifact")
    vs.add_argument("--bundle", required=True); vs.add_argument("--identity", required=True)
    vs.add_argument("--issuer", required=True); vs.add_argument("--trusted-root", required=True)
    vs.add_argument("--check-id", default="manual-check")
    pa = sub.add_parser("pin-artifact"); pa.add_argument("name"); pa.add_argument("version"); pa.add_argument("digest")
    pa.add_argument("--kind", default="mcp_server"); pa.add_argument("--source", default="")
    re_ = sub.add_parser("rearm"); re_.add_argument("agent", nargs="?")
    re_.add_argument("--yes", action="store_true",
                     help="human approval to re-arm (required)")
    sub.add_parser("version"); sub.add_parser("update-check")
    up = sub.add_parser("update"); up.add_argument("--yes", action="store_true",
        help="approve applying the update (backup + rollback kept)")
    sub.add_parser("rollback")
    dp=sub.add_parser("deploy-plan"); dp.add_argument("target")
    sc=sub.add_parser("schedule"); sc.add_argument("task"); sc.add_argument("--every",type=int,default=1440)
    e = sub.add_parser("export"); e.add_argument("run_id", nargs="?")
    m = sub.add_parser("messages"); m.add_argument("run_id", nargs="?")
    s = sub.add_parser("serve"); s.add_argument("--port", type=int, default=8765)
    a = ap.parse_args(argv); ff = ForwardForge(a.home, agents_config=a.agents)
    if a.cmd == "run":
        rid, check = ff.submit(a.task)
        print(f"Run {rid} | plan valid: {check['valid']} | {check['nodes']} subtasks")
        print(json.dumps(ff.run(rid, approve_risky=a.approve), indent=2, ensure_ascii=False))
    elif a.cmd == "agents":
        print(json.dumps(ff.registry.list(), indent=2, ensure_ascii=False))
    elif a.cmd == "chat":
        from .providers import chat_with_fallback
        r = chat_with_fallback(a.prompt, provider=a.provider)
        print(r.text)
        print(f"[{r.note}] attempts: {r.attempts}")
    elif a.cmd == "providers":
        from .providers import provider_status
        print(json.dumps(provider_status(), indent=2, ensure_ascii=False))
    elif a.cmd == "messages":
        rid = a.run_id or ff.store.latest_run()["id"]
        for msg in ff.store.messages(rid):
            mark = "verified" if msg.get("verified") else "UNVERIFIED"
            print(f"[{msg['kind']}] {msg['sender']} -> {msg['recipient']} "
                  f"(taint={msg.get('taint')}, {mark}): {msg['body']}")
        print(json.dumps(ff.store.message_integrity(rid),
                         indent=2, ensure_ascii=False))
    elif a.cmd == "connectors":
        from .connectors import CONNECTORS
        print(json.dumps({k:list(v.actions) for k,v in CONNECTORS.items()},indent=2))
    elif a.cmd == "deploy-plan":
        from .deploy import deploy_plan
        print(json.dumps(deploy_plan(a.target, ff.home),indent=2,ensure_ascii=False))
    elif a.cmd == "schedule":
        from .scheduler import Scheduler
        sch=Scheduler(ff.home/"forwardforge.db")
        print("scheduled id", sch.add(a.task, every_minutes=a.every))
    elif a.cmd == "templates":
        from .safety import TEMPLATES
        for k,(en,ur) in TEMPLATES.items(): print(f"{k}: {en} / {ur}")
    elif a.cmd == "benchmark":
        from .benchmark import run_benchmark
        print(json.dumps(run_benchmark(), indent=2, ensure_ascii=False))
    elif a.cmd == "export":
        import shutil, pathlib
        rid = a.run_id or ff.store.latest_run()["id"]
        st = ff.status(rid); ws = pathlib.Path(st["workspace"])
        pack = ws.parent / (ws.name + "-task-pack.zip")
        shutil.make_archive(str(pack)[:-4], "zip", ws)
        (ws/"EXPORT.json").write_text(json.dumps(st, indent=2, ensure_ascii=False, default=str))
        print(f"Task pack exported: {pack} (share with anyone / a Muse agent)")
    elif a.cmd in ("version", "update-check"):
        from .updates import version_payload
        print(json.dumps(version_payload(check=a.cmd == "update-check"),
                         indent=2, ensure_ascii=False))
    elif a.cmd in ("update", "rollback"):
        from pathlib import Path
        from .updates import apply_update, rollback
        root = Path(__file__).resolve().parent.parent
        if a.cmd == "rollback":
            print(json.dumps(rollback(root), indent=2, ensure_ascii=False))
        else:
            plan = apply_update(root, approve=False)
            print(json.dumps(plan, indent=2, ensure_ascii=False))
            if plan.get("status") == "update_available":
                ok = a.yes or input("Apply update now? / اپڈیٹ لگائیں؟ [y/N] "
                                    ).strip().lower() in ("y", "yes")
                if ok:
                    print(json.dumps(apply_update(root, approve=True),
                                     indent=2, ensure_ascii=False))
                else:
                    print("Update postponed — nothing changed. "
                          "اپڈیٹ مؤخر، کچھ نہیں بدلا۔")
    elif a.cmd in ("learn", "rules", "retract-rule"):
        from .corrections import CorrectionMemory
        mem = CorrectionMemory(ff.home/"corrections.json")
        if a.cmd == "learn":
            out = mem.learn(a.rule, scope=[t.strip() for t in
                                           a.scope.split(",") if t.strip()])
        elif a.cmd == "rules":
            out = mem.report(a.task)
        else:
            out = mem.retract(a.rule_id)
        print(json.dumps(out, indent=2, ensure_ascii=False))
    elif a.cmd == "verify-messages":
        rid = ff.store.latest_run()["id"]
        print(json.dumps(ff.store.message_integrity(rid),
                         indent=2, ensure_ascii=False))
    elif a.cmd in ("tools", "pin-tools"):
        from .registry import default_tools
        from .tool_pins import ToolPins
        reg = default_tools()
        pins = ToolPins(ff.home / "tool-pins.json")
        if a.cmd == "pin-tools":
            print(json.dumps(pins.approve(reg.list_tools()),
                             indent=2, ensure_ascii=False))
        print(json.dumps(pins.verify(reg.list_tools()),
                         indent=2, ensure_ascii=False))
    elif a.cmd in ("issue-token", "revoke-agent", "token-report"):
        from .agent_tokens import agent_scopes
        auth = ff.token_authority
        if a.cmd == "revoke-agent":
            print(json.dumps(auth.revoke_agent(a.agent),
                             indent=2, ensure_ascii=False))
        elif a.cmd == "token-report":
            print(json.dumps(auth.report(), indent=2, ensure_ascii=False))
        else:
            spec = ff.registry.get(a.agent)
            if spec is None:
                print(json.dumps({"error": f"unknown agent {a.agent}",
                                  "agents": sorted(ff.registry.agents)},
                                 indent=2, ensure_ascii=False))
            else:
                scopes = {t.strip() for t in a.scope.split(",") if t.strip()}
                try:
                    tok = auth.issue(a.agent, sponsor_scopes=scopes,
                                     agent_scope_set=agent_scopes(spec),
                                     session_scopes=scopes,
                                     ttl_seconds=a.ttl)
                    check = auth.authorize(tok)
                    print(json.dumps(
                        {"agent": a.agent, "token": tok,
                         "scopes": check["payload"]["scopes"],
                         "expires_in_seconds": a.ttl,
                         "note": "Intersection of requested and agent "
                                 "scopes; shown once, keep private."},
                        indent=2, ensure_ascii=False))
                except (ValueError, PermissionError) as exc:
                    print(json.dumps({"error": str(exc),
                                      "summary_ur": "ٹوکن جاری نہیں ہوا — حفاظت کے لیے روکا گیا۔"},
                                     indent=2, ensure_ascii=False))
    elif a.cmd in ("kill-agent", "kill-fleet", "kill-report",
                   "kill-drill", "rearm"):
        if a.cmd == "kill-agent":
            out = ff.halt_agent(a.agent, level=a.level, reason=a.reason)
        elif a.cmd == "kill-fleet":
            out = ff.halt_fleet(level=a.level, reason=a.reason)
        elif a.cmd == "kill-report":
            out = ff.killswitch.report()
        elif a.cmd == "kill-drill":
            import pathlib, tempfile
            from .killswitch import revocation_reach_drill
            with tempfile.TemporaryDirectory() as td:
                out = revocation_reach_drill(pathlib.Path(td) / "drill")
        else:
            out = ff.killswitch.rearm(agent=a.agent, approve=a.yes)
        print(json.dumps(out, indent=2, ensure_ascii=False, default=str))
    elif a.cmd in ("canary-drill", "canary-report"):
        from .tool_canary import ToolCanary, canary_drill
        out = (canary_drill() if a.cmd == "canary-drill"
               else ToolCanary(ff.home / "tool-canary.json").report())
        print(json.dumps(out, indent=2, ensure_ascii=False))
    elif a.cmd in ("artifact-drill", "artifact-report", "pin-artifact"):
        from .artifact_pins import ArtifactPins, artifact_drill
        if a.cmd == "artifact-drill":
            out = artifact_drill()
        else:
            pins = ArtifactPins(ff.home / "artifact-pins.json")
            if a.cmd == "pin-artifact":
                try:
                    out = pins.approve(a.name, a.version, a.digest,
                                       kind=a.kind, source=a.source)
                except ValueError as exc:
                    out = {"error": str(exc),
                           "summary_ur": "پن مسترد — درست ورژن اور sha256 ڈائجسٹ لازم۔"}
            else:
                out = pins.report()
        print(json.dumps(out, indent=2, ensure_ascii=False))
    elif a.cmd in ("policy-drill", "policy-report"):
        from .policy_steering import default_policy, policy_drill
        out = (policy_drill() if a.cmd == "policy-drill"
               else default_policy().report())
        print(json.dumps(out, indent=2, ensure_ascii=False))
    elif a.cmd in ("provenance-drill", "provenance-report"):
        from .provenance import ProvenancePolicy, provenance_drill
        out = (provenance_drill() if a.cmd == "provenance-drill"
               else ProvenancePolicy().report())
        print(json.dumps(out, indent=2, ensure_ascii=False))
    elif a.cmd in ("argument-drill", "argument-report"):
        from .argument_taint import (argument_taint_drill,
                                     default_argument_policy)
        out = (argument_taint_drill() if a.cmd == "argument-drill"
               else default_argument_policy().report())
        print(json.dumps(out, indent=2, ensure_ascii=False))
    elif a.cmd in ("memory-drill", "memory-report"):
        from .memory_support import (ClaimSupportMemory,
                                     memory_support_drill)
        out = (memory_support_drill() if a.cmd == "memory-drill"
               else ClaimSupportMemory(
                   ff.home / "claim-memory.json").audit())
        print(json.dumps(out, indent=2, ensure_ascii=False))
    elif a.cmd in ("repair-drill", "repair-report"):
        from .memory_repair import MemoryRepair, memory_repair_drill
        out = (memory_repair_drill() if a.cmd == "repair-drill"
               else MemoryRepair(
                   ff.home / "memory-repair.json").audit())
        print(json.dumps(out, indent=2, ensure_ascii=False))
    elif a.cmd in ("async-drill", "async-report"):
        from .async_safety import AsyncSafety, async_safety_drill
        out = (async_safety_drill() if a.cmd == "async-drill"
               else AsyncSafety(
                   ff.home / "async-safety.json").audit())
        print(json.dumps(out, indent=2, ensure_ascii=False))
    elif a.cmd in ("score-drill", "score-report"):
        from .score_admission import ScoreAdmission, score_admission_drill
        out = (score_admission_drill() if a.cmd == "score-drill"
               else ScoreAdmission(
                   ff.home / "score-admission.json").audit())
        print(json.dumps(out, indent=2, ensure_ascii=False))
    elif a.cmd in ("replay-drill", "replay-report"):
        from .validated_replay import ValidatedReplay, validated_replay_drill
        out = (validated_replay_drill() if a.cmd == "replay-drill"
               else ValidatedReplay(
                   ff.home / "validated-replay.json").audit())
        print(json.dumps(out, indent=2, ensure_ascii=False))
    elif a.cmd in ("signature-drill", "signature-report"):
        from .signature_gate import SignatureGate, signature_gate_drill
        out = (signature_gate_drill() if a.cmd == "signature-drill"
               else SignatureGate(
                   ff.home / "signature-gate.json").audit())
        print(json.dumps(out, indent=2, ensure_ascii=False))
    elif a.cmd in ("trajectory-drill", "trajectory-report"):
        from .trajectory_ledger import TrajectoryLedger, trajectory_ledger_drill
        out = (trajectory_ledger_drill() if a.cmd == "trajectory-drill"
               else TrajectoryLedger(
                   ff.home / "trajectory-ledger.json").audit())
        print(json.dumps(out, indent=2, ensure_ascii=False))
    elif a.cmd in ("aibom-drill", "aibom-export"):
        from .aibom import aibom_drill, build_aibom, default_inventory
        out = (aibom_drill() if a.cmd == "aibom-drill"
               else build_aibom(default_inventory()))
    elif a.cmd == "watch-drill":
        from .descriptor_watch import descriptor_watch_drill
        out = descriptor_watch_drill()
        print(json.dumps(out, indent=2, ensure_ascii=False))
    elif a.cmd == "verify-signature":
        from .signature_gate import SignatureGate
        out = SignatureGate(ff.home / "signature-gate.json").verify_artifact(
            a.check_id, a.artifact, a.bundle, a.identity, a.issuer,
            a.trusted_root)
        print(json.dumps(out, indent=2, ensure_ascii=False))
    elif a.cmd == "audit":
        from .owasp_audit import owasp_audit
        print(json.dumps(owasp_audit(), indent=2, ensure_ascii=False))
    elif a.cmd == "eval":
        print(json.dumps(run_evals(), indent=2, ensure_ascii=False))
    elif a.cmd == "serve":
        from .web import serve; serve(ff, a.port)
    else:
        rid = a.run_id or ff.store.latest_run()["id"]
        fn = {"status": ff.status, "approve": ff.approve_and_resume, "resume": ff.resume}[a.cmd]
        print(json.dumps(fn(rid), indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
