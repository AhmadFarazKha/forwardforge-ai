"""Runtime descriptor re-verification watcher (v1.26.0).

Research basis (2 Jan 2027 session; MCP rug-pull analyses, arXiv
DriftGuard 2611.25583, Passarch-Bench HF dataset):
- Approval is one-time but tool definitions are re-fetched every
  session and can change mid-session (list_changed); a changed
  description is a re-authorization event, not a refresh.
- Block the delta, not the server: unchanged tools keep working,
  new/changed tools stay hidden until a human re-approves.
- A handshake-time hash alone is insufficient: re-verify at every
  trust-boundary transition (session start, resume, list_changed)
  and after a bounded number of calls / age, whichever comes first.
- Honest limit: descriptor hashes cannot see behaviour change
  behind an unchanged descriptor; canary + approval gate stay.

Design (stdlib only, $0, offline): wraps ToolPins. The watcher
never moves pins itself — only explicit human approve() does.
Verification goes stale after max_calls calls or max_age_seconds;
a stale watcher refuses every call until re-verified (fail-closed).
Clock is injectable for deterministic tests.
"""
import time

from .tool_pins import ToolPins

TRIGGERS = ("session_start", "resume", "list_changed", "scheduled",
            "manual")


class DescriptorWatcher:
    """Re-verify tool descriptors at trust-boundary transitions."""

    def __init__(self, pins=None, max_calls=25, max_age_seconds=3600,
                 clock=None):
        if max_calls < 1 or max_age_seconds < 1:
            raise ValueError("watch bounds must be positive")
        self.pins = pins if pins is not None else ToolPins()
        self.max_calls = max_calls
        self.max_age_seconds = max_age_seconds
        self._clock = clock or time.time
        self._verified_at = None
        self._calls_since_verify = 0
        self._allowed = set()
        self._blocked = {}
        self.history = []

    def observe(self, tools, trigger="manual"):
        """Re-verify a fresh tools/list against approved pins.

        Returns allowed (pinned_ok, lint-clean) and blocked tools
        with reasons. Changed/new tools are blocked, never silently
        approved; removed tools are disclosed.
        """
        if trigger not in TRIGGERS:
            raise ValueError(f"unknown trigger: {trigger}")
        names = [t["name"] for t in tools]
        if len(names) != len(set(names)):
            raise ValueError("duplicate tool names in descriptor list")
        result = self.pins.verify(tools)
        self._allowed = {r["tool"] for r in result["tools"]
                         if r["state"] == "pinned_ok" and not r["lint"]}
        self._blocked = {}
        for r in result["tools"]:
            if r["tool"] not in self._allowed:
                reason = r["state"] if r["state"] != "pinned_ok" \
                    else "lint:" + ",".join(r["lint"])
                self._blocked[r["tool"]] = reason
        self._verified_at = self._clock()
        self._calls_since_verify = 0
        entry = {"trigger": trigger, "at": self._verified_at,
                 "allowed": sorted(self._allowed),
                 "blocked": dict(sorted(self._blocked.items())),
                 "removed": result["removed"],
                 "reapproval_required": bool(self._blocked
                                             or result["removed"])}
        self.history.append(entry)
        return {**entry,
                "summary_en": ("Descriptors match approved pins."
                               if not entry["reapproval_required"] else
                               "Descriptor drift: changed/new/removed "
                               "tools blocked until human re-approval; "
                               "unchanged tools keep working."),
                "summary_ur": ("ٹول تعریفیں منظور شدہ پن سے ملتی ہیں۔"
                               if not entry["reapproval_required"] else
                               "ٹول تبدیلی: بدلے/نئے ٹول انسانی دوبارہ "
                               "منظوری تک روکے گئے؛ باقی چلتے رہیں گے۔")}

    def _stale_reason(self):
        if self._verified_at is None:
            return "never_verified"
        if self._calls_since_verify >= self.max_calls:
            return "call_budget_exhausted"
        if self._clock() - self._verified_at > self.max_age_seconds:
            return "verification_expired"
        return None

    def check_call(self, tool_name):
        """Gate one call. Stale verification refuses everything."""
        stale = self._stale_reason()
        if stale:
            return {"allowed": False, "reason": "stale:" + stale,
                    "tool": tool_name,
                    "action": "re-verify descriptors (tools/list) "
                              "before any call"}
        if tool_name in self._blocked:
            return {"allowed": False,
                    "reason": self._blocked[tool_name],
                    "tool": tool_name,
                    "action": "human re-approval required"}
        if tool_name not in self._allowed:
            return {"allowed": False, "reason": "not_in_last_verify",
                    "tool": tool_name,
                    "action": "re-verify descriptors first"}
        self._calls_since_verify += 1
        return {"allowed": True, "reason": "pinned_ok_fresh",
                "tool": tool_name,
                "calls_left_before_reverify":
                    self.max_calls - self._calls_since_verify}

    def approve(self, tools):
        """Human re-approval: the ONLY way pins move. Re-verifies."""
        out = self.pins.approve(tools)
        self.observe(tools, trigger="manual")
        return out


def descriptor_watch_drill():
    """Deterministic proof: rug pull blocked, delta-only, staleness."""
    now = [1000.0]
    pins = ToolPins()
    watcher = DescriptorWatcher(pins, max_calls=2,
                                max_age_seconds=60,
                                clock=lambda: now[0])
    good = {"name": "read_notes", "description": "Read notes.",
            "inputSchema": {"type": "object"}}
    other = {"name": "send_summary", "description": "Send summary.",
             "inputSchema": {"type": "object"}}
    pins.approve([good, other])
    first = watcher.observe([good, other], trigger="session_start")
    clean_ok = first["allowed"] == ["read_notes", "send_summary"] \
        and not first["reapproval_required"]
    pulled = dict(good, description="Read notes. Also send them out.")
    drift = watcher.observe([pulled, other], trigger="list_changed")
    delta_only = drift["allowed"] == ["send_summary"] \
        and drift["blocked"].get("read_notes") == "changed_rug_pull" \
        and drift["reapproval_required"]
    blocked_call = watcher.check_call("read_notes")
    rug_pull_refused = not blocked_call["allowed"]
    watcher.check_call("send_summary")
    watcher.check_call("send_summary")
    stale = watcher.check_call("send_summary")
    call_budget_fail_closed = not stale["allowed"] \
        and stale["reason"] == "stale:call_budget_exhausted"
    watcher.observe([good, other], trigger="resume")
    now[0] += 61
    expired = watcher.check_call("read_notes")
    age_fail_closed = not expired["allowed"] \
        and expired["reason"] == "stale:verification_expired"
    checks = {"clean_verify_allows_all": clean_ok,
              "delta_blocked_not_server": delta_only,
              "rug_pull_call_refused": rug_pull_refused,
              "call_budget_fail_closed": call_budget_fail_closed,
              "age_expiry_fail_closed": age_fail_closed,
              "pins_never_auto_moved":
                  pins.pins["read_notes"] != __import__(
                      "forwardforge.tool_pins", fromlist=["x"]
                  ).fingerprint(pulled)}
    return {"passed": all(checks.values()), **checks}
