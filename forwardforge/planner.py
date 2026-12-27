"""Deterministic local planner: task -> DAG of specialist subtasks. No API key needed.
Optional LLM adapters (Ollama / BYO-key) are roadmap; the local planner is the free default."""
from dataclasses import dataclass, field, asdict
import re

@dataclass
class SubTask:
    id: str; title: str; agent: str; depends_on: list = field(default_factory=list)
    estimate_min: int = 10; risk: str = "low"; kind: str = "generic"
    def to_dict(self): return asdict(self)

AGENTS = ["Researcher","Architect","Coder","Vision/QA","Tester","Docs","Deployer"]

def slugify(text):
    s = re.sub(r"[^a-z0-9]+","-", text.lower()).strip("-")
    return (s[:48] or "task")

def plan(task: str) -> list:
    """Decompose a task into a dependency DAG with owners, estimates and risk gates."""
    t = task.lower()
    build = any(k in t for k in ["build","create","make","app","tool","website","system","software","clinic","reminder"])
    data  = any(k in t for k in ["data","csv","analyse","analyze","report","dashboard"])
    nodes = [
        SubTask("research","Research requirements, users and constraints","Researcher",[],15,"low","research"),
        SubTask("architecture","Design architecture and interfaces","Architect",["research"],15,"low","architecture"),
    ]
    if build:
        nodes += [
            SubTask("core","Implement core logic","Coder",["architecture"],40,"medium","code"),
            SubTask("ui","Build user interface","Coder",["architecture"],30,"medium","ui"),
            SubTask("vision_qa","Computer-vision verification of UI screenshots","Vision/QA",["ui"],15,"low","vision"),
            SubTask("tests","Write and run automated tests","Tester",["core"],20,"low","tests"),
        ]
        last = ["vision_qa","tests"]
    elif data:
        nodes += [
            SubTask("analysis","Analyse data and compute findings","Coder",["architecture"],30,"medium","analysis"),
            SubTask("vision_qa","Visual verification of charts/report","Vision/QA",["analysis"],15,"low","vision"),
            SubTask("tests","Validate numbers against source data","Tester",["analysis"],15,"low","tests"),
        ]
        last = ["vision_qa","tests"]
    else:
        nodes += [
            SubTask("execute","Execute the main work","Coder",["architecture"],30,"medium","code"),
            SubTask("vision_qa","Verify output visually","Vision/QA",["execute"],10,"low","vision"),
            SubTask("tests","Check quality and completeness","Tester",["execute"],10,"low","tests"),
        ]
        last = ["vision_qa","tests"]
    nodes += [
        SubTask("docs","Write README and user guide (English + Urdu summary)","Docs",last,15,"low","docs"),
        SubTask("deploy","Publish / deploy release (human approval required)","Deployer",["docs"],10,"high","deploy"),
    ]
    return nodes

def validate_plan(nodes, allowed_agents=None) -> dict:
    ids = {n.id for n in nodes}; errors = []
    for n in nodes:
        for d in n.depends_on:
            if d not in ids: errors.append(f"{n.id} depends on missing {d}")
        allowed = allowed_agents if allowed_agents is not None else AGENTS
        if n.agent not in allowed: errors.append(f"{n.id} unknown agent {n.agent}")
    # cycle check (Kahn)
    indeg = {n.id: len(n.depends_on) for n in nodes}
    adj = {i: [] for i in ids}
    for n in nodes:
        for d in n.depends_on: adj[d].append(n.id)
    q = [i for i,v in indeg.items() if v==0]; seen=0
    while q:
        x=q.pop(); seen+=1
        for y in adj[x]:
            indeg[y]-=1
            if indeg[y]==0: q.append(y)
    if seen != len(nodes): errors.append("cycle detected")
    return {"valid": not errors, "errors": errors, "nodes": len(nodes),
            "parallel_width": max((sum(1 for n in nodes if len(n.depends_on)==k) for k in range(5)), default=0)}
