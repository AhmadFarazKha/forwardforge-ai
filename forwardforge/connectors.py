"""Account connectors — user's own accounts, explicit approval, dry-run first.
No credential is ever stored in the repo or plaintext DB: tokens come from
environment variables at call time and are redacted from every log."""
import json, os, re, urllib.parse, urllib.request
from .safety import redact

class ApprovalRequired(RuntimeError):
    pass

class Connector:
    name = "base"; actions = ()
    def dry_run(self, action, **kw):
        return {"connector": self.name, "action": action, "dry_run": True,
                "preview": redact(str(kw))[:300],
                "note": "Nothing executed. Approve explicitly to run."}
    def execute(self, action, approved=False, **kw):
        if not approved:
            raise ApprovalRequired(f"{self.name}.{action} requires explicit human approval")
        return self._execute(action, **kw)
    def _execute(self, action, **kw): raise NotImplementedError

class GitHubConnector(Connector):
    """User's own GitHub via env token (GITHUB_TOKEN). Mock-tested."""
    name = "github"; actions = ("create_repo", "push_files", "create_issue", "enable_pages")
    def __init__(self, env=None, http_post=None):
        env = env if env is not None else os.environ
        self.token = env.get("GITHUB_TOKEN", "")
        self.http_post = http_post or self._post
    def _post(self, url, payload, headers=None):
        req = urllib.request.Request(url, data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self.token}", **(headers or {})}, method="POST")
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode() or "{}")
    def available(self): return bool(self.token)
    def _execute(self, action, **kw):
        if not self.available():
            return {"ok": False, "note": "No GITHUB_TOKEN in env — nothing executed, no cost."}
        name = str(kw.get("name", "forwardforge-app"))
        repo = str(kw.get("repo", ""))
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", name):
            return {"ok": False, "note": "Invalid repo name refused."}
        if action == "create_issue" and not re.fullmatch(
                r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
            return {"ok": False, "note": "Invalid owner/repo refused."}
        routes = {"create_repo": ("https://api.github.com/user/repos",
                                  {"name": name, "private": kw.get("private", False)}),
                  "create_issue": (f"https://api.github.com/repos/{repo}/issues",
                                   {"title": kw.get("title", "ForwardForge task"), "body": kw.get("body", "")})}
        if action not in routes:
            return {"ok": False, "note": f"{action}: plan-only adapter today (dry-run preview); "
                                          "use git CLI / web UI with approval."}
        url, payload = routes[action]
        return {"ok": True, "result": redact(str(self.http_post(url, payload)))[:400]}

class WebhookConnector(Connector):
    name = "webhook"; actions = ("post",)
    def __init__(self, env=None, http_post=None):
        env = env if env is not None else os.environ
        self.url = env.get("FORWARDFORGE_WEBHOOK_URL", "")
        self.http_post = http_post
    def _execute(self, action, **kw):
        if not self.url: return {"ok": False, "note": "No webhook URL configured."}
        u = urllib.parse.urlparse(self.url)
        local = u.hostname in ("127.0.0.1", "localhost", "::1")
        if u.scheme != "https" and not (u.scheme == "http" and local):
            return {"ok": False, "note": "Webhook URL must be https (http only for localhost); refused."}
        if self.http_post: return {"ok": True, "result": redact(str(self.http_post(self.url, kw)))[:200]}
        req = urllib.request.Request(self.url, data=json.dumps(kw).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=30) as r:
            return {"ok": True, "status": r.status}

class BrowserAdapter(Connector):
    """Optional Playwright adapter using the USER's own signed-in profile.
    Honest stub when Playwright is not installed — no fake automation."""
    name = "browser"; actions = ("open", "screenshot", "click", "type")
    def available(self):
        try:
            import playwright  # noqa
            return True
        except ImportError:
            return False
    def _execute(self, action, **kw):
        if not self.available():
            return {"ok": False, "note": "Playwright not installed (optional). "
                    "Install it and sign in yourself; ForwardForge never stores your password."}
        return {"ok": False, "note": "Browser actions run only in a supervised session "
                                      "with per-action approval (roadmap driver)."}

CONNECTORS = {"github": GitHubConnector, "webhook": WebhookConnector, "browser": BrowserAdapter}
def get_connector(name, **kw):
    cls = CONNECTORS.get((name or "").lower())
    if not cls: raise ValueError(f"unknown connector {name}; have {list(CONNECTORS)}")
    try: return cls(**kw)
    except TypeError: return cls()
