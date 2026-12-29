"""Per-agent scoped short-lived tokens (v1.11.0) — ASI03 fix.

Research basis (28 Dec 2026):
- capmas (arXiv, EPFL/Swisscom): Macaroon capability tokens give offline,
  tamper-evident delegation with monotonic privilege reduction; semantic
  pre-scoping cut unnecessary privileges 99.5% vs propagating all user
  privileges; only privileges possessed by ALL delegation-chain
  participants may be used (intersection, never union).
- Delegation Without Trust (arXiv, Aug 2026): under an untrusted-model
  assumption a fully prompt-injected agent still must not exceed delegated
  authority; broad bearer tokens fail confused-deputy / theft-replay /
  injection-escalation / compromised-sub-agent threats; a broker confined
  a compromised sub-agent to a mean of 1.5 reachable actions vs 8,100
  under bearer tokens, at ~2.6 us per decision.
- AGENTGUARD (arXiv:2612.36688, 22 Dec 2026): separate authentication
  (delegation chain) from task-level authorization, enforced outside the
  model; deny-by-default at the tool boundary cut injection success to
  near zero on AgentDojo with utility within 1 point of undefended.
- IETF session-scoped authorization draft (Dec 2026): each agent is a
  first-class principal; effective permissions = intersection of agent,
  sponsor and session scope; unevaluable actions denied (fail closed);
  irreversible actions still need sponsor approval (our approval gate).
- VerticalExploit (arXiv:2612.08340, Dec 2026, via 28 Dec field guide):
  agents exploited flaws in 20-64% of tasks and rarely disclosed it —
  own identity per agent, scoped to one task, expiring within the hour,
  checked on every call.

Design (stdlib only, $0, offline): HMAC-SHA256 signed token
(base64url payload . base64url signature) carrying agent, sponsor,
run audience, exact scopes, issued/expiry (max 1 hour), token id and
delegation depth. Effective scopes at issue = sponsor INTERSECT agent
INTERSECT session — a token can never carry a scope any party lacked.
Attenuation (delegation to a sub-agent) can only narrow scopes and
shorten expiry (macaroon-style monotonic reduction); widening attempts
are intersected away. Authorization is checked per call, fail-closed:
bad signature, expiry, wrong run audience, missing scope, or a revoked
token/agent all deny with a named reason (EN + Urdu). Revocation
persists in a user-owned JSON file; revoking an agent blocks new token
issue and every outstanding token for that agent.

Honest limit: per-install HMAC, not per-agent asymmetric PKI or an
external IdP; a host attacker holding the key file can forge. Revocation
stops new/checked calls — whether a stop reaches already-queued or
delegated work (revocation reach) is ASI10, still partial, not claimed.
"""
import base64, hashlib, hmac, json, os, pathlib, secrets, time

MAX_TTL_SECONDS = 3600  # one hour, per VerticalExploit field guidance


def _b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def agent_scopes(spec):
    """Scopes an agent spec may ever hold: its tools + capabilities."""
    if spec is None:
        return set()
    tools = spec.get("tools", []) if isinstance(spec, dict) else spec.tools
    caps = (spec.get("capabilities", []) if isinstance(spec, dict)
            else spec.capabilities)
    return {f"tool:{t}" for t in tools} | {f"cap:{c}" for c in caps}


class AgentTokenAuthority:
    """Issues/verifies/revokes scoped agent tokens. Key + revocations
    persist beside the install (0600 key), never in the repo."""

    def __init__(self, key=None, key_path=None, revocation_path=None):
        self.key_path = pathlib.Path(key_path) if key_path else None
        self.revocation_path = (pathlib.Path(revocation_path)
                                if revocation_path else None)
        if key is not None:
            self.key = key if isinstance(key, bytes) else key.encode()
        elif self.key_path and self.key_path.exists() \
                and len(self.key_path.read_bytes().strip()) >= 32:
            self.key = self.key_path.read_bytes().strip()
        else:
            self.key = secrets.token_bytes(32)
            if self.key_path:
                self.key_path.parent.mkdir(parents=True, exist_ok=True)
                fd = os.open(self.key_path,
                             os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                try:
                    os.write(fd, self.key)
                finally:
                    os.close(fd)
                try:
                    os.chmod(self.key_path, 0o600)
                except OSError:
                    pass
        self.revoked_tokens, self.revoked_agents = set(), set()
        if self.revocation_path and self.revocation_path.exists():
            data = json.loads(self.revocation_path.read_text(
                encoding="utf-8"))
            self.revoked_tokens = set(data.get("tokens", []))
            self.revoked_agents = set(data.get("agents", []))

    # -- issue / attenuate -------------------------------------------------
    def _sign(self, payload):
        blob = json.dumps(payload, sort_keys=True, ensure_ascii=False,
                          separators=(",", ":")).encode("utf-8")
        sig = hmac.new(self.key, blob, hashlib.sha256).digest()
        return f"{_b64(blob)}.{_b64(sig)}"

    def issue(self, agent, *, sponsor_scopes, agent_scope_set,
              session_scopes, sponsor="human", run_id="",
              ttl_seconds=900, now=None, depth=0, parent_jti=""):
        """Effective scopes = sponsor ∩ agent ∩ session (never union).
        Empty intersection or an over-long TTL fails closed (raises)."""
        if ttl_seconds <= 0 or ttl_seconds > MAX_TTL_SECONDS:
            raise ValueError(
                f"ttl_seconds must be 1..{MAX_TTL_SECONDS} (short-lived)")
        if agent in self.revoked_agents:
            raise PermissionError(f"agent revoked: {agent}")
        effective = (set(sponsor_scopes) & set(agent_scope_set)
                     & set(session_scopes))
        if not effective:
            raise ValueError("empty scope intersection — fail closed, "
                             "no token issued")
        now = int(time.time() if now is None else now)
        payload = {"v": 1, "jti": secrets.token_hex(8), "agent": agent,
                   "sponsor": sponsor, "run_id": run_id,
                   "scopes": sorted(effective), "iat": now,
                   "exp": now + int(ttl_seconds), "depth": depth,
                   "parent_jti": parent_jti, "ancestors": []}
        return self._sign(payload)

    def attenuate(self, token, *, agent=None, scopes=None,
                  ttl_seconds=None, now=None):
        """Delegate a NARROWER token to a sub-agent: scopes intersect,
        expiry can only shorten. Widening is impossible by construction."""
        now = int(time.time() if now is None else now)
        check = self.authorize(token, None, now=now)
        if not check["allowed"]:
            raise PermissionError(f"cannot attenuate: {check['reason']}")
        parent = check["payload"]
        narrower = (set(parent["scopes"]) if scopes is None
                    else set(parent["scopes"]) & set(scopes))
        if not narrower:
            raise ValueError("attenuation would leave no scopes — "
                             "fail closed")
        exp = parent["exp"]
        if ttl_seconds is not None:
            if ttl_seconds <= 0:
                raise ValueError("ttl_seconds must be positive")
            exp = min(exp, now + int(ttl_seconds))
        payload = {"v": 1, "jti": secrets.token_hex(8),
                   "agent": agent or parent["agent"],
                   "sponsor": parent["sponsor"],
                   "run_id": parent["run_id"],
                   "scopes": sorted(narrower), "iat": now, "exp": exp,
                   "depth": parent["depth"] + 1,
                   "parent_jti": parent["jti"],
                   "ancestors": list(parent.get("ancestors", []))
                   + [parent["agent"]]}
        if payload["agent"] in self.revoked_agents:
            raise PermissionError(f"agent revoked: {payload['agent']}")
        return self._sign(payload)

    # -- verify / authorize ------------------------------------------------
    def _parse(self, token):
        try:
            body, sig = token.split(".", 1)
            blob = _unb64(body)
            expected = hmac.new(self.key, blob, hashlib.sha256).digest()
            if not hmac.compare_digest(expected, _unb64(sig)):
                return None, "bad_signature"
            return json.loads(blob.decode("utf-8")), ""
        except Exception:
            return None, "malformed_token"

    def authorize(self, token, required_scope=None, *, run_id=None,
                  now=None):
        """Per-call check, fail-closed, named reason EN + Urdu."""
        now = int(time.time() if now is None else now)
        payload, err = self._parse(token or "")
        if payload is None:
            return self._deny(err, None)
        if payload.get("jti") in self.revoked_tokens:
            return self._deny("token_revoked", payload)
        if payload.get("agent") in self.revoked_agents:
            return self._deny("agent_revoked", payload)
        # Delegated child dies with any revoked ancestor (v1.12.0
        # revocation reach: a stop must reach hand-offs, not just
        # the named agent).
        if any(a in self.revoked_agents
               for a in payload.get("ancestors", [])):
            return self._deny("agent_revoked", payload)
        if now >= int(payload.get("exp", 0)):
            return self._deny("token_expired", payload)
        if run_id is not None and payload.get("run_id") not in ("", run_id):
            return self._deny("wrong_run_audience", payload)
        if required_scope and required_scope not in payload.get(
                "scopes", []):
            return self._deny("scope_not_granted", payload)
        return {"allowed": True, "reason": "ok", "payload": payload,
                "summary_en": (f"Agent {payload['agent']} authorized "
                               f"({required_scope or 'valid token'}), "
                               f"scopes {payload['scopes']}."),
                "summary_ur": (f"ایجنٹ {payload['agent']} مجاز ہے؛ "
                               f"اختیارات محدود اور مدت مختصر ہے۔")}

    def _deny(self, reason, payload):
        return {"allowed": False, "reason": reason, "payload": payload,
                "summary_en": f"Agent token denied: {reason} (fail closed).",
                "summary_ur": f"ایجنٹ ٹوکن مسترد: {reason} — حفاظت کے لیے روکا گیا۔"}

    # -- revocation ---------------------------------------------------------
    def _save_revocations(self):
        if self.revocation_path:
            self.revocation_path.parent.mkdir(parents=True, exist_ok=True)
            self.revocation_path.write_text(json.dumps(
                {"tokens": sorted(self.revoked_tokens),
                 "agents": sorted(self.revoked_agents)},
                indent=2, sort_keys=True), encoding="utf-8")

    def revoke(self, token_or_jti):
        """Revoke one token by value or id. Returns its jti."""
        jti = token_or_jti
        payload, err = self._parse(token_or_jti or "")
        if payload is not None:
            jti = payload["jti"]
        self.revoked_tokens.add(jti)
        self._save_revocations()
        return {"revoked_token": jti,
                "summary_en": "Token revoked; further calls deny.",
                "summary_ur": "ٹوکن منسوخ کر دیا گیا؛ آئندہ کالز روکی جائیں گی۔"}

    def revoke_agent(self, agent):
        """Kill-switch for one agent identity: no new tokens, and every
        outstanding token for it denies on next check."""
        self.revoked_agents.add(agent)
        self._save_revocations()
        return {"revoked_agent": agent,
                "summary_en": (f"Agent {agent} revoked — new tokens and "
                               f"outstanding tokens deny (fail closed)."),
                "summary_ur": (f"ایجنٹ {agent} منسوخ — نئے اور موجودہ "
                               f"ٹوکن دونوں روکے جائیں گے۔")}

    def report(self):
        return {"max_ttl_seconds": MAX_TTL_SECONDS,
                "scope_rule": "sponsor ∩ agent ∩ session (never union)",
                "revoked_tokens": len(self.revoked_tokens),
                "revoked_agents": sorted(self.revoked_agents),
                "summary_en": ("Per-agent scoped tokens: intersection-only "
                               "scopes, max 1-hour life, per-call "
                               "fail-closed check, revocable."),
                "summary_ur": ("ہر ایجنٹ کا محدود ٹوکن: صرف مشترکہ "
                               "اختیارات، زیادہ سے زیادہ ایک گھنٹہ، "
                               "ہر کال پر جانچ، منسوخی ممکن۔")}
