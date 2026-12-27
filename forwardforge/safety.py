"""Safeguards learned from independent agent projects' weaknesses:
budget hard-stop, loop detection, sandbox path-escape protection,
secret redaction, free-mode paid-API lock."""
import os, pathlib, re

# Providers that can bill the user. Free-tier routes (ollama/groq/
# openrouter-free/gemini-free keys) are handled by the fallback router;
# a plain GEMINI_API_KEY is treated as potentially billable.
PAID_PROVIDERS = {"openai", "gemini", "google", "anthropic"}
FREE_TIER_PROVIDERS = {"local", "ollama", "groq", "openrouter", "gemini-free"}

def free_mode(env=None):
    env = env if env is not None else os.environ
    return env.get("FORWARDFORGE_FREE", "1") not in ("0", "false", "False")

def paid_allowed(provider, env=None):
    """Free mode (default) NEVER silently calls a paid API."""
    if (provider or "local").lower() not in PAID_PROVIDERS:
        return True
    return not free_mode(env)

class BudgetGuard:
    """Hard stop on steps/tokens/cost — the anti-loop, anti-bill-shock guard."""
    def __init__(self, max_steps=40, max_tokens=200_000, max_cost_usd=0.0):
        self.max_steps, self.max_tokens, self.max_cost_usd = max_steps, max_tokens, max_cost_usd
        self.steps = self.tokens = 0; self.cost_usd = 0.0
    def charge(self, steps=1, tokens=0, cost_usd=0.0):
        self.steps += steps; self.tokens += tokens; self.cost_usd += cost_usd
        if self.steps > self.max_steps:
            raise BudgetExceeded(f"step budget exceeded ({self.steps}>{self.max_steps})")
        if self.tokens > self.max_tokens:
            raise BudgetExceeded(f"token budget exceeded ({self.tokens}>{self.max_tokens})")
        if self.cost_usd > self.max_cost_usd:
            raise BudgetExceeded(f"cost budget exceeded (${self.cost_usd:.4f}>${self.max_cost_usd:.4f})")
        return self.snapshot()
    def snapshot(self):
        return {"steps": self.steps, "max_steps": self.max_steps,
                "tokens": self.tokens, "max_tokens": self.max_tokens,
                "cost_usd": round(self.cost_usd, 6), "max_cost_usd": self.max_cost_usd}

class BudgetExceeded(RuntimeError):
    pass

class LoopDetector:
    """Stops stuck-in-loop agents (GPT Pilot / BabyAGI class failure)."""
    def __init__(self, max_repeats=3):
        self.max_repeats = max_repeats; self.seen = {}
    def check(self, signature):
        self.seen[signature] = self.seen.get(signature, 0) + 1
        if self.seen[signature] > self.max_repeats:
            raise BudgetExceeded(f"loop detected: '{signature}' repeated {self.seen[signature]}x")
        return self.seen[signature]

def safe_join(workspace, name):
    """Sandbox: refuse any path escaping the workspace (../, absolute, symlinks)."""
    ws = pathlib.Path(workspace).resolve()
    target = (ws / name).resolve()
    if target != ws and ws not in target.parents:
        raise PermissionError(f"sandbox escape blocked: {name}")
    return target

_SECRET_PATTERNS = [
    (re.compile(r"sk-[A-Za-z0-9_\-]{8,}"), "sk-[REDACTED]"),
    (re.compile(r"gsk_[A-Za-z0-9_\-]{8,}"), "gsk_[REDACTED]"),
    (re.compile(r"AIza[A-Za-z0-9_\-]{8,}"), "AIza[REDACTED]"),
    (re.compile(r"gh[pousr]_[A-Za-z0-9_\-]{8,}"), "gh_[REDACTED]"),
    (re.compile(r"(?i)(api[_-]?key|password|secret|token|x-api-key)\s*[:=]\s*\S+"), r"\1=[REDACTED]"),
    (re.compile(r"(?i)([?&](?:key|api_key|token)=)[^&\s]+"), r"\1[REDACTED]"),
    (re.compile(r"Bearer\s+[A-Za-z0-9._\-]{8,}"), "Bearer [REDACTED]"),
]
def _luhn(digits):
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        total += d; alt = not alt
    return total % 10 == 0

# PII shield (LangChain 1.7 PIIMiddleware lesson, Dec 2026): personal data
# is masked BEFORE it streams, is saved in a log/report, or leaves in an
# export — not after. Deterministic, offline, $0. Typed placeholders keep
# the sentence readable; counts (never values) are reported to the user.
_PII_PATTERNS = [
    ("iban", re.compile(r"(?i)\bPK\d{2}[A-Z]{4}\d{16}\b"), "[IBAN]"),
    ("cnic", re.compile(r"\b\d{5}-\d{7}-\d\b"), "[CNIC]"),
    ("email", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"), "[EMAIL]"),
    ("phone", re.compile(r"(?:\+92|0092|0)[- ]?3\d{2}[- ]?\d{7}\b"), "[PHONE]"),
    ("phone", re.compile(r"\+\d{1,3}[- ]\d{3,4}[- ]\d{3,4}(?:[- ]\d{2,4})?\b"),
     "[PHONE]"),
]
_CARD_RE = re.compile(r"\b(?:\d[ -]?){12,18}\d\b")

def _mask_cards(text, counts=None):
    def sub(m):
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19 and _luhn(digits):
            if counts is not None:
                counts["card"] = counts.get("card", 0) + 1
            return "[CARD]"
        return m.group(0)
    return _CARD_RE.sub(sub, text)

def redact_pii(text):
    """Mask email / PK+intl phone / CNIC / IBAN / Luhn-valid card numbers."""
    out = str(text)
    for _kind, pat, rep in _PII_PATTERNS:
        out = pat.sub(rep, out)
    return _mask_cards(out)

def pii_scan(text):
    """Count personal-data items WITHOUT returning any value."""
    s = str(text); counts = {}
    for kind, pat, _rep in _PII_PATTERNS:
        n = len(pat.findall(s))
        if n:
            counts[kind] = counts.get(kind, 0) + n
            s = pat.sub(" ", s)  # don't double-count inside a masked item
    _mask_cards(s, counts)
    total = sum(counts.values())
    return {"total": total, "by_type": counts, "masked_before_save": True,
            "summary_en": (f"{total} personal item(s) masked before "
                           "streaming/saving." if total else
                           "No personal data found."),
            "summary_ur": (f"{total} ذاتی معلومات محفوظ ہونے سے پہلے "
                           "چھپا دی گئیں۔" if total else
                           "کوئی ذاتی معلومات نہیں ملی۔")}

def redact(text):
    """Secrets AND personal data — safe for logs, streams, exports."""
    out = str(text)
    for pat, rep in _SECRET_PATTERNS:
        out = pat.sub(rep, out)
    return redact_pii(out)

TEMPLATES = {
    "clinic": ("Build a clinic appointment reminder tool",
               "کلینک اپائنٹمنٹ ریمائنڈر بنائیں"),
    "shop": ("Build a small shop inventory and daily sales tracker",
             "دکان کے اسٹاک اور روزانہ فروخت کا نظام بنائیں"),
    "school": ("Build a school attendance and fee reminder tool",
               "اسکول حاضری اور فیس یاد دہانی بنائیں"),
    "freelancer": ("Build a freelancer invoice and client follow-up tool",
                   "فری لانسر انوائس اور کلائنٹ فالو اپ بنائیں"),
    "pharmacy": ("Build a pharmacy refill reminder tool",
                 "فارمیسی دوائی یاد دہانی بنائیں"),
}
