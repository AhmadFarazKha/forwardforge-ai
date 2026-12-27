"""Multi-provider adapters + multi-API-key fallback router.

Free-first chain (Ahmad's rule, 26 Dec 2026): local Ollama (if enabled) ->
free-tier key pools (Groq, Gemini-free, OpenRouter-free; several keys each,
comma-separated) -> paid providers LAST, only with explicit consent
(FORWARDFORGE_ALLOW_PAID=1 or FORWARDFORGE_FREE=0) and a per-run call cap ->
local deterministic provider, so work never stops.

On a rate limit / quota error (HTTP 429/402, or a quota message) the router
switches to the next key, then the next provider, automatically. Every
result says honestly which provider/model answered and lists each attempt
(provider, model, key index only — key VALUES are never logged or returned).

Keys come only from environment variables. Put only free-tier keys in the
*_FREE_API_KEYS variables; a plain GEMINI_API_KEY / OPENAI_API_KEY /
ANTHROPIC_API_KEY is treated as potentially billable (paid section).

Muse: no public API to a person's personal Muse agents today, so the
`muse` adapter is a reserved slot (honest stub), never a clone claim.
"""
import json, os, re, urllib.error, urllib.parse, urllib.request
from dataclasses import dataclass, field

CAPABILITIES = ("plan", "chat", "vision")
_QUOTA_RE = re.compile(r"rate.?limit|quota|resource.?exhausted|too many requests|"
                       r"insufficient|billing|credit", re.I)


@dataclass
class ProviderResult:
    text: str
    provider: str
    model: str = ""
    fallback: bool = False
    note: str = ""
    attempts: list = field(default_factory=list)  # [{provider,model,tier,key_index,status}]


def _http_post(url, payload, headers=None, timeout=30):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", **(headers or {})}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def _check_base_url(base):
    """Provider endpoints: https anywhere, http only for localhost.
    Refuses file:// and cleartext key-sending to remote hosts."""
    u = urllib.parse.urlparse(base)
    local = u.hostname in ("127.0.0.1", "localhost", "::1")
    if u.scheme == "https" or (u.scheme == "http" and local):
        return base.rstrip("/")
    raise ValueError("provider base URL must be https (http only for localhost)")


def _keys(env, *names):
    """Comma/space separated key pool from the first set env var. Values are
    returned for use in headers only; callers must never log them."""
    for name in names:
        raw = (env.get(name) or "").strip()
        if raw:
            return [k.strip() for k in re.split(r"[,\s]+", raw) if k.strip()]
    return []


class Provider:
    name = "base"; model = ""; capabilities = (); tier = "free"; key_index = 0
    def available(self): return False
    def chat(self, prompt, system=""): raise NotImplementedError
    def plan(self, task): return self.chat(f"Plan this task as a DAG of subtasks: {task}")
    def vision(self, image_path, prompt="Describe this UI screenshot and any layout problems."):
        return ProviderResult("Vision via provider not configured; local CV QA used instead.",
                              self.name, self.model, fallback=True)


class LocalProvider(Provider):
    """Free default: deterministic, offline, no key, no network."""
    name = "local"; model = "deterministic-planner"; capabilities = ("plan", "chat")
    tier = "local"
    def available(self): return True
    def chat(self, prompt, system=""):
        return ProviderResult(f"[local] Acknowledged: {prompt[:200]}", self.name, self.model)


class OllamaProvider(Provider):
    name = "ollama"; capabilities = ("plan", "chat", "vision"); tier = "free"
    def __init__(self, env=None, http_post=None):
        env = env if env is not None else os.environ
        self.base = _check_base_url(env.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434"))
        self.model = env.get("OLLAMA_MODEL", "llama3.1")
        self.http_post = http_post or _http_post
        self.enabled = env.get("FORWARDFORGE_OLLAMA") == "1" or "OLLAMA_BASE_URL" in env
    def available(self): return True  # local service; chat() falls back if down
    def chat(self, prompt, system=""):
        data = self.http_post(f"{self.base}/api/chat",
            {"model": self.model, "stream": False,
             "messages": [{"role": "system", "content": system},
                          {"role": "user", "content": prompt}]})
        return ProviderResult(data["message"]["content"], self.name, self.model)


class OpenAICompatibleProvider(Provider):
    """OpenAI and any OpenAI-compatible endpoint (BYO key)."""
    name = "openai"; capabilities = ("plan", "chat", "vision"); tier = "paid"
    default_base = "https://api.openai.com/v1"; default_model = "gpt-4o-mini"
    key_envs = ("OPENAI_API_KEYS", "OPENAI_API_KEY")
    base_env = "OPENAI_BASE_URL"; model_env = "OPENAI_MODEL"
    def __init__(self, env=None, http_post=None, key=None, key_index=0, tier=None):
        env = env if env is not None else os.environ
        self.key = key if key is not None else (_keys(env, *self.key_envs) or [""])[0]
        self.key_index = key_index
        if tier: self.tier = tier
        self.base = _check_base_url(env.get(self.base_env, self.default_base))
        self.model = env.get(self.model_env, self.default_model)
        self.http_post = http_post or _http_post
    def available(self): return bool(self.key)
    def chat(self, prompt, system=""):
        data = self.http_post(f"{self.base}/chat/completions",
            {"model": self.model,
             "messages": [{"role": "system", "content": system},
                          {"role": "user", "content": prompt}]},
            {"Authorization": f"Bearer {self.key}"})
        return ProviderResult(data["choices"][0]["message"]["content"], self.name, self.model)


class GroqProvider(OpenAICompatibleProvider):
    """Groq free-tier keys (OpenAI-compatible)."""
    name = "groq"; tier = "free"
    default_base = "https://api.groq.com/openai/v1"
    default_model = "llama-3.3-70b-versatile"
    key_envs = ("GROQ_FREE_API_KEYS", "GROQ_API_KEYS", "GROQ_API_KEY")
    base_env = "GROQ_BASE_URL"; model_env = "GROQ_MODEL"


class OpenRouterProvider(OpenAICompatibleProvider):
    """OpenRouter free-model keys (OpenAI-compatible)."""
    name = "openrouter"; tier = "free"
    default_base = "https://openrouter.ai/api/v1"
    default_model = "meta-llama/llama-3.3-70b-instruct:free"
    key_envs = ("OPENROUTER_FREE_API_KEYS", "OPENROUTER_API_KEYS", "OPENROUTER_API_KEY")
    base_env = "OPENROUTER_BASE_URL"; model_env = "OPENROUTER_MODEL"


class GeminiProvider(Provider):
    """Google Gemini API (BYO key). Key goes in a header, never the URL,
    so it cannot leak into logs or error messages."""
    name = "gemini"; capabilities = ("plan", "chat", "vision"); tier = "paid"
    def __init__(self, env=None, http_post=None, key=None, key_index=0, tier=None):
        env = env if env is not None else os.environ
        self.key = key if key is not None else (
            _keys(env, "GEMINI_API_KEYS", "GEMINI_API_KEY", "GOOGLE_API_KEY") or [""])[0]
        self.key_index = key_index
        if tier: self.tier = tier
        self.model = env.get("GEMINI_MODEL", "gemini-2.0-flash")
        self.http_post = http_post or _http_post
    def available(self): return bool(self.key)
    def chat(self, prompt, system=""):
        url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
               f"{self.model}:generateContent")
        data = self.http_post(url,
            {"contents": [{"parts": [{"text": (system + "\n" + prompt).strip()}]}]},
            {"x-goog-api-key": self.key})
        return ProviderResult(data["candidates"][0]["content"]["parts"][0]["text"],
                              self.name, self.model)


class AnthropicProvider(Provider):
    """Anthropic API (BYO key)."""
    name = "anthropic"; capabilities = ("plan", "chat", "vision"); tier = "paid"
    def __init__(self, env=None, http_post=None, key=None, key_index=0, tier=None):
        env = env if env is not None else os.environ
        self.key = key if key is not None else (
            _keys(env, "ANTHROPIC_API_KEYS", "ANTHROPIC_API_KEY") or [""])[0]
        self.key_index = key_index
        if tier: self.tier = tier
        self.model = env.get("ANTHROPIC_MODEL", "claude-sonnet-4-5")
        self.http_post = http_post or _http_post
    def available(self): return bool(self.key)
    def chat(self, prompt, system=""):
        data = self.http_post("https://api.anthropic.com/v1/messages",
            {"model": self.model, "max_tokens": 1024, "system": system,
             "messages": [{"role": "user", "content": prompt}]},
            {"x-api-key": self.key, "anthropic-version": "2023-06-01"})
        return ProviderResult(data["content"][0]["text"], self.name, self.model)


class MuseReservedProvider(Provider):
    """Reserved slot: no public API to personal Muse agents exists today."""
    name = "muse"; model = "reserved"; capabilities = (); tier = "reserved"
    def available(self): return False
    def chat(self, prompt, system=""):
        raise RuntimeError("Muse adapter is a reserved slot: no public API to "
                           "personal Muse agents yet. Use exported task packs.")


PROVIDERS = {"local": LocalProvider, "ollama": OllamaProvider,
             "groq": GroqProvider, "openrouter": OpenRouterProvider,
             "openai": OpenAICompatibleProvider, "gemini": GeminiProvider,
             "google": GeminiProvider, "anthropic": AnthropicProvider,
             "muse": MuseReservedProvider}


def get_provider(name="local", env=None, http_post=None):
    cls = PROVIDERS.get((name or "local").lower(), LocalProvider)
    try:
        return cls(env=env, http_post=http_post)
    except TypeError:
        return cls()


def paid_consent(env=None):
    env = env if env is not None else os.environ
    return env.get("FORWARDFORGE_ALLOW_PAID") == "1" or \
        env.get("FORWARDFORGE_FREE", "1") in ("0", "false", "False")


def paid_cap(env=None):
    env = env if env is not None else os.environ
    try:
        return max(0, int(env.get("FORWARDFORGE_PAID_MAX_CALLS", "1")))
    except ValueError:
        return 1


def build_route(env=None, http_post=None):
    """Ordered provider instances: free first, paid last, local final.
    One instance per key so a limited key rotates to the next key."""
    env = env if env is not None else os.environ
    route = []
    ollama = OllamaProvider(env=env, http_post=http_post)
    if ollama.enabled:
        route.append(ollama)
    for cls, envs in ((GroqProvider, GroqProvider.key_envs),
                      (GeminiProvider, ("GEMINI_FREE_API_KEYS", "GEMINI_API_KEYS")),
                      (OpenRouterProvider, OpenRouterProvider.key_envs)):
        for i, key in enumerate(_keys(env, *envs)):
            route.append(cls(env=env, http_post=http_post, key=key,
                             key_index=i, tier="free"))
    for cls, envs in ((OpenAICompatibleProvider, OpenAICompatibleProvider.key_envs),
                      (GeminiProvider, ("GEMINI_API_KEY", "GOOGLE_API_KEY")),
                      (AnthropicProvider, ("ANTHROPIC_API_KEYS", "ANTHROPIC_API_KEY"))):
        for i, key in enumerate(_keys(env, *envs)):
            route.append(cls(env=env, http_post=http_post, key=key,
                             key_index=i, tier="paid"))
    route.append(LocalProvider())
    return route


def _error_status(exc):
    code = getattr(exc, "code", None) or getattr(
        getattr(exc, "response", None), "status_code", None)
    if code in (402, 429) or _QUOTA_RE.search(str(exc)):
        return "rate_limited"
    if code in (401, 403):
        return "auth_error"
    return "error"


class FallbackRouter:
    """Tries providers in order; switches on limit/error; paid last behind
    consent + cap; always ends at the local provider. Attempts are recorded
    without any key value."""
    def __init__(self, providers=None, env=None, http_post=None):
        self.env = env if env is not None else os.environ
        self.providers = providers if providers is not None else \
            build_route(env=self.env, http_post=http_post)
        self.paid_calls = 0

    def chat(self, prompt, system=""):
        attempts = []
        for p in self.providers:
            entry = {"provider": p.name, "model": p.model, "tier": p.tier,
                     "key_index": getattr(p, "key_index", 0)}
            if p.tier == "paid":
                if not paid_consent(self.env):
                    attempts.append({**entry, "status": "skipped_no_paid_consent"})
                    continue
                if self.paid_calls >= paid_cap(self.env):
                    attempts.append({**entry, "status": "skipped_paid_cap"})
                    continue
            if p.name != "local" and not p.available():
                attempts.append({**entry, "status": "not_configured"})
                continue
            try:
                if p.tier == "paid":
                    self.paid_calls += 1
                result = p.chat(prompt, system)
            except Exception as e:  # limit, auth, network: next key/provider
                attempts.append({**entry, "status": _error_status(e)})
                continue
            attempts.append({**entry, "status": "ok"})
            result.attempts = attempts
            result.fallback = len(attempts) > 1 or p.name == "local" and len(attempts) > 1
            switched = [a for a in attempts[:-1] if a["status"] != "ok"]
            result.note = (f"answered by {p.name}/{p.model} ({p.tier})"
                           + (f" after switching past {len(switched)} "
                              f"limited/unavailable route(s)" if switched else ""))
            if any(a["status"] == "skipped_no_paid_consent" for a in attempts):
                result.note += ("; FREE MODE: paid API(s) NOT called. "
                                "Set FORWARDFORGE_ALLOW_PAID=1 to boost.")
            return result
        r = LocalProvider().chat(prompt, system)
        r.fallback = True; r.attempts = attempts
        r.note = "all configured routes unavailable — local used"
        return r


def provider_status(env=None):
    """Honest status: usable providers, tier, key-pool size (never values)."""
    env = env if env is not None else os.environ
    pools = {"groq": _keys(env, *GroqProvider.key_envs),
             "gemini-free": _keys(env, "GEMINI_FREE_API_KEYS", "GEMINI_API_KEYS"),
             "openrouter": _keys(env, *OpenRouterProvider.key_envs),
             "openai": _keys(env, *OpenAICompatibleProvider.key_envs),
             "gemini": _keys(env, "GEMINI_API_KEY", "GOOGLE_API_KEY"),
             "anthropic": _keys(env, "ANTHROPIC_API_KEYS", "ANTHROPIC_API_KEY")}
    out = []
    for name in ("local", "ollama", "groq", "gemini-free", "openrouter",
                 "openai", "gemini", "anthropic", "muse"):
        cls = GeminiProvider if name == "gemini-free" else PROVIDERS[name]
        p = cls(env=env) if name not in ("local", "muse") else get_provider(name, env=env)
        tier = {"local": "local", "ollama": "free", "groq": "free",
                "gemini-free": "free", "openrouter": "free",
                "muse": "reserved"}.get(name, "paid")
        keys = len(pools.get(name, []))
        note = {"local": "free default, offline",
                "ollama": "local service if running (enable FORWARDFORGE_OLLAMA=1)",
                "muse": "reserved slot — no public API yet"}.get(
                    name, f"{keys} key(s) configured" if keys else "BYO key via env")
        if tier == "paid" and keys and not paid_consent(env):
            note += "; paid consent OFF (not called)"
        out.append({"provider": name, "model": p.model, "tier": tier,
                    "keys_configured": keys,
                    "capabilities": list(p.capabilities),
                    "available": bool(keys) if name in pools else p.available(),
                    "note": note})
    return out


def chat_with_fallback(prompt, provider="local", system="", env=None, http_post=None):
    """provider='auto': full free-first chain. A named provider: its key
    pool in order, then local. Result always names who actually replied."""
    env = env if env is not None else os.environ
    name = (provider or "local").lower()
    if name == "auto":
        return FallbackRouter(env=env, http_post=http_post).chat(prompt, system)
    if name == "local":
        return LocalProvider().chat(prompt, system)
    from .safety import paid_allowed
    route = [p for p in build_route(env=env, http_post=http_post)
             if p.name == name or (name == "google" and p.name == "gemini")]
    if name == "ollama" and not route:
        route = [OllamaProvider(env=env, http_post=http_post)]
    if name == "muse":
        route = [MuseReservedProvider()]
    if not route:
        # Named but no key configured: honest local fallback.
        if not paid_allowed(name, env=env):
            r = LocalProvider().chat(prompt, system); r.fallback = True
            r.note = (f"FREE MODE: {name} is a paid API and was NOT called. "
                      "Set FORWARDFORGE_ALLOW_PAID=1 to boost with your own key.")
            return r
        r = LocalProvider().chat(prompt, system); r.fallback = True
        r.note = f"{name} not configured (no key) — local used"
        return r
    return FallbackRouter(providers=route + [LocalProvider()],
                          env=env).chat(prompt, system)
