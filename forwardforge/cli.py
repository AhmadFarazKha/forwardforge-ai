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
    sub.add_parser("eval"); sub.add_parser("agents"); sub.add_parser("providers")
    ln = sub.add_parser("learn"); ln.add_argument("rule")
    ln.add_argument("--scope", default="", help="comma-separated scope terms")
    rl = sub.add_parser("rules"); rl.add_argument("task", nargs="?", default="")
    rt = sub.add_parser("retract-rule"); rt.add_argument("rule_id")
    ch = sub.add_parser("chat"); ch.add_argument("prompt"); ch.add_argument("--provider", default="auto")
    sub.add_parser("templates"); sub.add_parser("benchmark"); sub.add_parser("connectors")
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
            print(f"[{msg['kind']}] {msg['sender']} -> {msg['recipient']}: {msg['body']}")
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
