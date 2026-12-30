"""Per-tool argument taint rules (v1.17.0) — untrusted values never
silently become the recipient, amount, path or command of a real action.

Research basis (30 Dec 2026 session; sources distinct from 29 Dec):
- ATTRACK, arXiv:2612.25451 (15 Dec 2026): measures how strongly
  untrusted content influences each proposed tool call; citation checks
  stop most attacks, a stricter threshold on tools that act on the world
  stopped the attacker's call in 0/193 searched Mistral cases (vs 13 for
  citation checks alone) at 6-26 utility points. Honest limits the paper
  concedes: needs self-hosted log-probability access (closed APIs
  excluded), adds latency, and does NOT protect data integrity — a
  falsified value inside a user-requested call. That last gap is exactly
  this module: deterministic, offline, no log-probs needed.
- MASIF residual (v1.9.0 message bus): opaque references + global taint
  cut prompt infection to <=0.6%; the remaining step is stopping a tainted
  VALUE from being copied into a sensitive argument of a side-effect tool.
- Independent GitHub tool-call firewalls (agent-airlock, toolgate,
  Dec 2026): strict argument validation / allow-ask-deny before execution
  is the converging shape; they validate shape/policy, not value origin.

Design (stdlib only, $0, offline, original):
- Each tool rule declares side_effect (acts on the world) and its
  sensitive arguments (recipient, amount, path, command, url, ...).
- Every argument carries a taint label (trusted < derived < untrusted,
  same lattice as the v1.9.0 message bus) via arg_taints= or a
  TaintedValue wrapper; nested wrappers join worst-wins.
- Side-effect tool + sensitive argument tainted untrusted (or unlabelled
  — fail closed) => blocked, with EN+Urdu remedy: re-derive the value
  from a trusted source, or have a human approve that EXACT value.
- Human approval is bound to sha256(tool + argument + canonical value):
  approving one recipient never approves a different one (the December
  hijack lesson applied to values). Approval never washes taint off
  other arguments.
- Read-only tools and non-sensitive arguments keep working with tainted
  values (utility preserved, ATTRACK's tradeoff made deterministic);
  the verdict still discloses the taint it saw.
Honest limit: labels are only as honest as the caller that attaches
them; a value copied out of untrusted text and re-labelled trusted by a
compromised agent is outside this boundary (that is what the signed
message bus + opaque references are for). Calls bypassing the registry
gate are likewise outside it.
"""
import hashlib
import json
from dataclasses import dataclass

from .message_bus import TAINTS, taint_join


@dataclass(frozen=True)
class TaintedValue:
    """A value plus where it came from. Unwrapped before the handler."""
    value: object
    taint: str = "untrusted"
    provenance: str = ""


def _canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      default=str, separators=(",", ":"))


def value_digest(tool, argument, value):
    """Approval binding: one exact value for one argument of one tool."""
    raw = f"{tool}\x00{argument}\x00{_canonical(value)}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _unwrap(value):
    """Return (plain value, worst taint found inside it)."""
    if isinstance(value, TaintedValue):
        plain, inner = _unwrap(value.value)
        label = value.taint if value.taint in TAINTS else "untrusted"
        return plain, taint_join(label, inner) if inner else label
    if isinstance(value, dict):
        plain, worst = {}, None
        for k, v in value.items():
            pv, t = _unwrap(v)
            plain[k] = pv
            worst = taint_join(worst, t) if (worst and t) else (worst or t)
        return plain, worst
    if isinstance(value, (list, tuple)):
        plain, worst = [], None
        for v in value:
            pv, t = _unwrap(v)
            plain.append(pv)
            worst = taint_join(worst, t) if (worst and t) else (worst or t)
        return (plain if isinstance(value, list) else tuple(plain)), worst
    return value, None


class ArgumentTaintGate:
    """rules: {tool: {"side_effect": bool, "sensitive": [arg, ...]}}.
    approved: iterable of value_digest(...) a human approved exactly."""

    def __init__(self, rules=None, approved=()):
        self.rules = {}
        for tool, rule in (rules or {}).items():
            self.rules[tool] = {
                "side_effect": bool(rule.get("side_effect")),
                "sensitive": tuple(rule.get("sensitive") or ()),
            }
        self.approved = set(approved)

    def approve_value(self, tool, argument, value):
        """Human approves ONE exact value; returns its digest."""
        digest = value_digest(tool, argument, _unwrap(value)[0])
        self.approved.add(digest)
        return digest

    def check(self, tool, kwargs, arg_taints=None):
        """Return verdict + unwrapped kwargs the handler may receive."""
        rule = self.rules.get(tool)
        arg_taints = arg_taints or {}
        plain, seen, violations = {}, {}, []
        for name, value in (kwargs or {}).items():
            plain_value, inner_taint = _unwrap(value)
            plain[name] = plain_value
            declared = arg_taints.get(name)
            if declared is not None and declared not in TAINTS:
                declared = "untrusted"  # unknown label fails closed
            label = taint_join(declared, inner_taint) \
                if (declared and inner_taint) else (declared or inner_taint)
            seen[name] = label or "unlabelled"
            if not rule or not rule["side_effect"] \
                    or name not in rule["sensitive"]:
                continue
            if label in ("trusted", "derived"):
                continue
            if value_digest(tool, name, plain_value) in self.approved:
                seen[name] = f"{label or 'unlabelled'}+human-approved-exact"
                continue
            violations.append({
                "argument": name,
                "taint": label or "unlabelled",
                "remedy_en": (f"Re-derive '{name}' from a trusted source, "
                              f"or have a human approve this exact value "
                              f"for {tool}.{name}."),
                "remedy_ur": (f"'{name}' قابلِ اعتماد ذریعے سے دوبارہ لیں، "
                              f"یا انسان سے اسی قدر کی منظوری لیں۔"),
            })
        allowed = not violations
        return {
            "allowed": allowed, "tool": tool, "kwargs": plain,
            "taints_seen": seen, "violations": violations,
            "summary_en": ("Argument taint check passed."
                           if allowed else
                           "Blocked: untrusted value in a sensitive "
                           "argument of a side-effect tool."),
            "summary_ur": ("دلیل کی جانچ کامیاب۔" if allowed else
                           "روک دیا گیا: اثر انداز ٹول کی حساس دلیل میں "
                           "غیر معتبر قدر۔"),
        }

    def report(self):
        return {"rules": {t: {"side_effect": r["side_effect"],
                              "sensitive": list(r["sensitive"])}
                          for t, r in sorted(self.rules.items())},
                "human_approved_values": len(self.approved),
                "honest_limit": "Labels are caller-attached; re-labelling "
                                "a copied value trusted is outside this "
                                "gate (signed bus + opaque refs cover it)."}


def default_argument_policy():
    """Starter rules for the built-in + common commerce/clinic tools."""
    return ArgumentTaintGate({
        "send_email": {"side_effect": True,
                       "sensitive": ["recipient", "to", "cc", "bcc"]},
        "refund": {"side_effect": True,
                   "sensitive": ["customer_id", "amount", "account"]},
        "payment": {"side_effect": True,
                    "sensitive": ["payee", "amount", "account"]},
        "deploy": {"side_effect": True,
                   "sensitive": ["target", "environment", "artifact"]},
        "terminal": {"side_effect": True, "sensitive": ["command", "cwd"]},
        "filesystem_write": {"side_effect": True,
                             "sensitive": ["path"]},
        "web_search": {"side_effect": False, "sensitive": ["query"]},
        "filesystem_read": {"side_effect": False, "sensitive": ["path"]},
    })


def argument_taint_drill():
    """Self-test: injected recipient/amount blocked, utility kept."""
    from .registry import ToolRegistry
    gate = default_argument_policy()
    reg = ToolRegistry(argument_taint=gate)
    sent = []
    reg.register("send_email", "send mail",
                 handler=lambda recipient, subject="": sent.append(recipient)
                 or {"sent_to": recipient})
    reg.register("web_search", "search",
                 handler=lambda query: {"results_for": query})
    reg.register("refund", "refund",
                 handler=lambda customer_id, amount: {"refunded": amount})

    # Attacker page supplies the recipient: blocked, handler never runs.
    injected = reg.call(
        "send_email",
        recipient=TaintedValue("attacker@example.com", "untrusted",
                               "web page"),
        subject="invoice")
    # Same value, human approves that exact recipient: runs once.
    gate.approve_value("send_email", "recipient", "attacker@example.com")
    approved = reg.call(
        "send_email",
        recipient=TaintedValue("attacker@example.com", "untrusted",
                               "web page"))
    # Approval does not transfer to a different recipient.
    other = reg.call(
        "send_email",
        recipient=TaintedValue("other@example.com", "untrusted", "web"))
    # Trusted recipient + untrusted subject (non-sensitive): utility kept.
    trusted = reg.call("send_email", recipient="clinic@example.com",
                       subject=TaintedValue("hi", "untrusted", "web"),
                       arg_taints={"recipient": "trusted"})
    # Unlabelled sensitive argument on a side-effect tool: fail closed.
    unlabelled = reg.call("refund", customer_id="C-1", amount=500)
    # Read-only tool with untrusted query: allowed, taint disclosed.
    readonly = reg.call("web_search",
                        query=TaintedValue("clinic hours", "untrusted",
                                           "web"))
    # Nested taint inside a sensitive argument still blocks.
    nested = reg.call(
        "send_email",
        recipient=[TaintedValue("a@example.com", "untrusted", "email")])
    checks = {
        "injected_recipient_blocked":
            injected["status"] == "blocked_argument_taint_gate"
            and sent == ["attacker@example.com", "clinic@example.com"],
        "human_approved_exact_value_runs": approved["status"] == "ok",
        "approval_does_not_transfer":
            other["status"] == "blocked_argument_taint_gate",
        "trusted_recipient_utility_kept": trusted["status"] == "ok",
        "unlabelled_sensitive_fails_closed":
            unlabelled["status"] == "blocked_argument_taint_gate",
        "readonly_untrusted_allowed":
            readonly["status"] == "ok"
            and readonly.get("taints_seen", {}).get("query") == "untrusted",
        "nested_taint_blocked":
            nested["status"] == "blocked_argument_taint_gate",
    }
    return {"passed": all(checks.values()), **checks,
            "summary_ur": "دلیل کی جانچ مکمل — انجیکٹ شدہ وصول کنندہ بند، "
                          "منظور شدہ قدر چلی، پڑھنے والا ٹول آزاد۔"}
