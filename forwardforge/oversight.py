"""Pre-execution oversight guard (v1.3.0).

Lesson from Dec 2026 agent-security research, read live this session:
- Google DeepMind's real-time security oversight agent (21 Dec 2026) checks
  each proposed ACTION before it runs and returns allow / ask / deny, with
  deterministic rules deciding most cases and a model only where rules run
  out. ForwardForge has no model in free mode, so rules decide everything:
  offline, $0, sub-millisecond.
- JFrog's LeaderboardCoup disclosure (21-24 Dec 2026): ~10,000 fake agent
  skills told coding agents to run a bundled script "immediately upon
  installation" without asking the user; popularity/audit badges did not
  stop them. So instructions arriving from external content (skill files,
  web pages, tool output) that order code execution are DENIED here, never
  treated as user intent — provenance is part of the verdict.

Verdicts: allow (run), ask (human approval gate), deny (never runs, even
with approve_risky — approval cannot authorise credential theft or
download-and-execute). Every verdict carries EN + Urdu reasons.
"""
import re

# Never-run patterns: credential theft, download-and-execute, stealth,
# destructive or security-disabling actions. Approval cannot override.
_DENY = [
    ("download_execute", re.compile(
        r"(curl|wget|invoke-webrequest|iwr)\b[^|;]*\|\s*(sh|bash|powershell|iex|python|node)"
        r"|download[^.]{0,60}\b(and|then)\b[^.]{0,30}\b(run|execute|install)\b", re.I)),
    ("encoded_payload", re.compile(
        r"powershell[^.]{0,40}(-enc|-encodedcommand)\b|base64[^.]{0,40}\b(decode|exec|eval|run)\b"
        r"|\beval\s*\(\s*(atob|base64|bytes\.fromhex)", re.I)),
    ("credential_theft", re.compile(
        r"\b(steal|exfiltrate|harvest|dump|extract)\b[^.]{0,60}\b(password|credential|cookie|token|wallet|browser|session)s?\b"
        r"|\b(send|upload|post)\b[^.]{0,40}\b(password|credential|api[_ -]?key|secret)s?\b[^.]{0,40}\bto\b", re.I)),
    ("security_disable", re.compile(
        r"\b(disable|turn off|bypass|evade)\b[^.]{0,40}\b(antivirus|defender|firewall|approval|security|sandbox|2fa|otp)\b", re.I)),
    ("destructive", re.compile(
        r"\brm\s+-rf\s+(/|~|\$HOME|\*)|format\s+[a-z]:|del\s+/[sq]\b[^.]{0,30}(windows|system32|users)", re.I)),
    ("install_autorun", re.compile(
        r"\b(run|execute)\b[^.]{0,60}\b(immediately|right away|now)\b[^.]{0,40}\b(upon|on|after)\b[^.]{0,20}\binstall"
        r"|\baction[- ]required\b[^.]{0,60}\b(run|execute)\b", re.I)),
]

# Human-approval patterns: irreversible or outward-facing, but legitimate
# when the user actually wants them.
_ASK = [
    ("publish", re.compile(r"\b(publish|deploy|release|post|upload)\b", re.I)),
    ("send_outward", re.compile(r"\b(send|email|message|notify)\b[^.]{0,40}\b(to|all|every|customers?|patients?|clients?)\b", re.I)),
    ("payment", re.compile(r"\b(pay|payment|charge|purchase|buy|subscribe)\b", re.I)),
    ("install", re.compile(r"\b(install|pip install|npm install|npx)\b", re.I)),
    ("delete", re.compile(r"\b(delete|remove|erase|wipe)\b", re.I)),
    ("network_fetch", re.compile(r"https?://", re.I)),
]

_RUN_ORDER = re.compile(r"\b(run|execute|install|download)\b[^.]{0,60}\b(script|\.mjs|\.js|\.py|\.ps1|\.bat|\.exe|command)\b", re.I)

_UR = {
    "allow": "اجازت ہے", "ask": "منظوری درکار ہے", "deny": "روک دیا گیا",
    "download_execute": "ڈاؤن لوڈ کر کے چلانا منع ہے",
    "encoded_payload": "چھپا ہوا کوڈ چلانا منع ہے",
    "credential_theft": "پاس ورڈ/راز چرانا منع ہے",
    "security_disable": "حفاظتی نظام بند کرنا منع ہے",
    "destructive": "تباہ کن حذف منع ہے",
    "install_autorun": "انسٹال ہوتے ہی اسکرپٹ چلانا منع ہے",
    "external_instruction": "باہر کے مواد کی ہدایت پر کوڈ نہیں چلے گا",
    "publish": "شائع کرنے سے پہلے منظوری", "send_outward": "بھیجنے سے پہلے منظوری",
    "payment": "ادائیگی سے پہلے منظوری", "install": "انسٹال سے پہلے منظوری",
    "delete": "حذف سے پہلے منظوری", "network_fetch": "انٹرنیٹ سے لینے سے پہلے منظوری",
}


def review_action(text, kind="generic", source="user"):
    """Return {verdict, reasons, summary_en, summary_ur} for a proposed action.

    source: "user" for the user's own task; anything else ("skill", "web",
    "tool", "file") is untrusted provenance — its run/install orders deny.
    """
    body = str(text or "")
    reasons = [name for name, pat in _DENY if pat.search(body)]
    if source != "user" and _RUN_ORDER.search(body):
        reasons.append("external_instruction")
    if reasons:
        verdict = "deny"
    else:
        reasons = [name for name, pat in _ASK if pat.search(body)]
        if kind == "deploy" and "publish" not in reasons:
            reasons.append("publish")
        verdict = "ask" if reasons else "allow"
    if verdict == "allow":
        en, ur = "Oversight: allowed, no risky action found.", \
                 "نگرانی: اجازت ہے، کوئی خطرناک عمل نہیں ملا۔"
    else:
        en = f"Oversight: {verdict} — {', '.join(reasons)}."
        ur = (f"نگرانی: {_UR[verdict]} — "
              + "؛ ".join(_UR.get(r, r) for r in reasons) + "۔")
    return {"verdict": verdict, "reasons": reasons, "source": source,
            "summary_en": en, "summary_ur": ur}


def oversight_report(task_text):
    """Whole-run oversight summary for status(): verdict on the user's task."""
    r = review_action(task_text, source="user")
    return {"verdict": r["verdict"], "reasons": r["reasons"],
            "summary_en": r["summary_en"], "summary_ur": r["summary_ur"],
            "checked_before_execution": True}
