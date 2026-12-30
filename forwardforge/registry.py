"""Agent registry + MCP-ready tools registry.

Register custom agents/plugins (name, role, provider, tools, capabilities)
via a JSON config file or the Python API. The planner's subtasks are then
assigned to registered agents that match the role/capability — so tomorrow's
agents (OpenAI, Google, Anthropic, local, future) join without code changes.

Tools registry is MCP-ready: each tool declares name/description/input
schema like an MCP tool. Honest label: this is a local registry + stub
interface today, NOT a full MCP client yet (roadmap in README).
"""
import json, pathlib
from dataclasses import dataclass, field, asdict

@dataclass
class AgentSpec:
    name: str
    role: str                      # Researcher / Architect / Coder / Vision/QA / Tester / Docs / Deployer / custom
    provider: str = "local"        # local | ollama | openai | gemini | anthropic | muse(reserved)
    model: str = ""
    tools: list = field(default_factory=list)
    capabilities: list = field(default_factory=list)  # plan/chat/vision/code/test/docs/deploy
    def to_dict(self): return asdict(self)

DEFAULT_AGENTS = [
    AgentSpec("Researcher", "Researcher", "local", tools=["web_search"], capabilities=["chat", "research"]),
    AgentSpec("Architect", "Architect", "local", tools=["diagram"], capabilities=["plan", "chat"]),
    AgentSpec("Coder", "Coder", "local", tools=["filesystem", "terminal"], capabilities=["code", "chat"]),
    AgentSpec("Vision/QA", "Vision/QA", "local", tools=["screenshot", "vision_diff"], capabilities=["vision", "test"]),
    AgentSpec("Tester", "Tester", "local", tools=["terminal"], capabilities=["test", "code"]),
    AgentSpec("Docs", "Docs", "local", tools=["filesystem"], capabilities=["docs", "chat"]),
    AgentSpec("Deployer", "Deployer", "local", tools=["terminal"], capabilities=["deploy"]),
]

# kind -> capability an agent needs to take that subtask
KIND_CAPABILITY = {"research": "research", "architecture": "plan", "code": "code",
                   "ui": "code", "analysis": "code", "vision": "vision",
                   "tests": "test", "docs": "docs", "deploy": "deploy"}

class AgentRegistry:
    def __init__(self, agents=None):
        self.agents = {}
        for a in (agents if agents is not None else DEFAULT_AGENTS):
            self.register(a)
    def register(self, spec):
        if isinstance(spec, dict): spec = AgentSpec(**spec)
        self.agents[spec.name] = spec
        return spec
    def get(self, name): return self.agents.get(name)
    def list(self): return [a.to_dict() for a in self.agents.values()]
    @classmethod
    def from_config(cls, path):
        """Load agents from JSON: {"agents":[{name,role,provider,tools,capabilities},...]}
        Custom agents merge over defaults (same name replaces)."""
        reg = cls()
        data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
        for entry in data.get("agents", []):
            reg.register(entry)
        return reg
    def assign(self, nodes):
        """Assign each subtask to a registered agent: exact role match first,
        else capability match, else keep planner's owner. Returns assignments."""
        assignments = {}
        for n in nodes:
            chosen = None
            # Last registered wins: custom agents override built-in defaults.
            for a in self.agents.values():
                if a.role == n.agent: chosen = a
            if chosen is None:
                need = KIND_CAPABILITY.get(n.kind)
                for a in self.agents.values():
                    if need and need in a.capabilities: chosen = a
            if chosen is not None:
                n.agent = chosen.name
            assignments[n.id] = n.agent
        return assignments

class ToolRegistry:
    """MCP-ready tool declarations (name/description/inputSchema), local stub.
    Roadmap: connect real MCP servers (stdio/HTTP) behind this same interface."""
    def __init__(self, pins=None, token_authority=None, canary=None, artifact_pins=None, policy_steering=None, argument_taint=None):
        self.tools = {}
        self.pins = pins  # ToolPins or None (v1.10.0 ASI04 gate)
        # AgentTokenAuthority or None (v1.11.0 ASI03 gate): when set,
        # every call needs a scoped token granting tool:<name>.
        self.token_authority = token_authority
        self.canary = canary  # ToolCanary or None (v1.13.0 ASI04 gate)
        self.artifact_pins = artifact_pins  # ArtifactPins or None (v1.14.0 ASI04 gate)
        # PolicySteering or None (v1.15.0): declarative order/data rules
        # checked before execution; rejection carries a way forward.
        self.policy_steering = policy_steering
        # ArgumentTaintGate or None (v1.17.0): untrusted values may not
        # become sensitive arguments of side-effect tools.
        self.argument_taint = argument_taint
    def register(self, name, description, input_schema=None, handler=None, artifact=None):
        self.tools[name] = {"name": name, "description": description,
                            "inputSchema": input_schema or {"type": "object", "properties": {}},
                            "handler": handler, "artifact": artifact}
        return self.tools[name]
    def list_tools(self):
        return [{k: v for k, v in t.items() if k != "handler"} for t in self.tools.values()]
    def call(self, name, agent_token=None, run_id=None, now=None, arg_taints=None, **kwargs):
        t = self.tools.get(name)
        if not t: raise KeyError(f"unknown tool {name}")
        if self.token_authority is not None:
            gate = self.token_authority.authorize(
                agent_token, f"tool:{name}", run_id=run_id, now=now)
            if not gate["allowed"]:
                return {"tool": name, "status": "blocked_token_gate",
                        "reason": gate["reason"],
                        "note": "Per-agent scoped token required; "
                                "fail closed (ASI03)."}
        if self.pins is not None:
            gate = self.pins.check_call(t)
            if not gate["allowed"]:
                return {"tool": name, "status": "blocked_pin_gate",
                        "reason": gate["reason"],
                        "note": "Definition drifted or unapproved; human "
                                "re-approval required (ASI04)."}
        if self.canary is not None:
            gate = self.canary.check_call(name)
            if not gate["allowed"]:
                return {"tool": name, "status": "blocked_canary_gate",
                        "reason": gate["reason"],
                        "note": "Behaviour drifted from approved canaries; "
                                "quarantined until human re-approval (ASI04)."}
        if self.artifact_pins is not None and t.get("artifact"):
            gate = self.artifact_pins.check_call(t["artifact"])
            if not gate["allowed"]:
                return {"tool": name, "status": "blocked_artifact_gate",
                        "reason": gate["reason"],
                        "note": "Artifact version/digest drifted from "
                                "approved pin; human re-approval "
                                "required (ASI04)."}
        taints_seen = None
        if self.argument_taint is not None:
            gate = self.argument_taint.check(name, kwargs, arg_taints)
            kwargs, taints_seen = gate["kwargs"], gate["taints_seen"]
            if not gate["allowed"]:
                return {"tool": name,
                        "status": "blocked_argument_taint_gate",
                        "reason": gate["summary_en"],
                        "violations": gate["violations"],
                        "taints_seen": taints_seen,
                        "note": "Untrusted value in a sensitive argument "
                                "of a side-effect tool; re-derive from a "
                                "trusted source or human-approve the "
                                "exact value. " + gate["summary_ur"]}
        verdict = None
        if self.policy_steering is not None:
            verdict = self.policy_steering.check(name, kwargs)
            if not verdict["allowed"]:
                return {"tool": name, "status": "blocked_policy_gate",
                        "reason": "; ".join(verdict["violations"]),
                        "feedback": verdict,
                        "note": "Declarative policy steering: follow "
                                "feedback.prerequisite_sequence / "
                                "alternative_args, or stop if impossible."}
        if t["handler"] is None:
            return {"tool": name, "status": "stub",
                    "note": "MCP-ready declaration; no handler connected yet (roadmap)."}
        result = t["handler"](**kwargs)
        if self.policy_steering is not None:
            # Commit only after the real handler succeeded, so the trace
            # never claims a step that did not actually happen.
            self.policy_steering.record(name, kwargs)
        out = {"tool": name, "status": "ok", "result": result}
        if taints_seen is not None:
            out["taints_seen"] = taints_seen
        return out

def default_tools():
    reg = ToolRegistry()
    for name, desc in [("filesystem", "Read/write files in the sandbox workspace"),
                       ("terminal", "Run tests/commands in the sandbox"),
                       ("web_search", "Search the public web (roadmap connector)"),
                       ("screenshot", "Capture UI screenshot for vision QA"),
                       ("vision_diff", "Compare before/after screenshots, detect layout shift"),
                       ("diagram", "Generate architecture diagram")]:
        reg.register(name, desc)
    return reg
