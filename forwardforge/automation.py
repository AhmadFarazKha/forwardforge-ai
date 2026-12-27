"""Voice + automation helpers (pure stdlib, offline).

Speech itself is browser-native (Web Speech API in web.py JS) — no server,
no API key, no CDN. Honest note: Chrome's speech *recognition* may use an
online speech service provided by the browser; speech *synthesis* voices are
local/OS voices. Everything in this module runs locally and free.
"""
import csv
import html
import io
import json
import re
from pathlib import Path

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB safety cap

# One-click daily routines: presets that fill + run a task in one click.
ROUTINES = [
    {"id": "morning-report", "icon": "doc",
     "gradient": "linear-gradient(135deg,#f59e0b,#f97316)",
     "en": "Morning report", "ur": "صبح کی رپورٹ",
     "task": "Prepare my morning report: yesterday's completed work, today's "
             "priorities, blocked items and honest counts",
     "desc_en": "Yesterday done, today priorities, blockers",
     "desc_ur": "کل کا کام، آج کی ترجیحات، رکاوٹیں"},
    {"id": "job-hunt", "icon": "brief",
     "gradient": "linear-gradient(135deg,#2563eb,#06b6d4)",
     "en": "Daily job hunt", "ur": "روزانہ نوکری تلاش",
     "task": "Run daily job hunt: screen listings, shortlist strongest fits, "
             "dedup previous 30 days, prepare applications for my approval",
     "desc_en": "Screen, shortlist, dedup, approval-ready",
     "desc_ur": "چھان بین، مختصر فہرست، منظوری کے لیے تیار"},
    {"id": "content-pipeline", "icon": "rocket",
     "gradient": "linear-gradient(135deg,#db2777,#8b5cf6)",
     "en": "Content pipeline", "ur": "مواد پائپ لائن",
     "task": "Run content pipeline in clean blocks: next series part in exact "
             "order, thumbnail and caption ready, schedule only after my approval",
     "desc_en": "Clean blocks, exact order, approval first",
     "desc_ur": "صاف بلاک، درست ترتیب، پہلے منظوری"},
    {"id": "freelance-ops", "icon": "shop",
     "gradient": "linear-gradient(135deg,#059669,#84cc16)",
     "en": "Freelance ops check", "ur": "فری لانس جانچ",
     "task": "Check freelance marketplace ops: inbox, invitations and orders, "
             "draft genuine replies for my approval, never spend without approval",
     "desc_en": "Inbox, invitations, orders, draft replies",
     "desc_ur": "ان باکس، دعوتیں، آرڈر، جواب کا مسودہ"},
]

# Smart suggestions / autocomplete seed (templates + routines + common tasks).
SUGGESTIONS = [
    "Build a clinic appointment reminder tool",
    "Build a small shop inventory and daily sales tracker",
    "Build a school attendance and fee reminder tool",
    "Build a freelancer invoice and client follow-up tool",
    "Build a pharmacy refill reminder tool",
    "Analyze my uploaded file and summarize key findings",
    "Prepare a daily report with honest counts",
    "Research the best free tools for my business and compare them",
    "Make a beautiful one-page website for my shop",
    "Create a study plan and teach me step by step in Urdu",
    "کلینک اپائنٹمنٹ ریمائنڈر بنائیں",
    "ابنِ أداة تذكير بمواعيد العيادة",
    "做一个诊所预约提醒工具",
] + [r["task"] for r in ROUTINES]

# Voice commands recognised in the browser (EN + Urdu + Arabic + Chinese). Kept here so the
# mapping is testable and documented; web.py embeds the same table in JS.
VOICE_COMMANDS = {
    "run": ["run task", "run", "start task", "assign task",
            "چلائیں", "شروع کریں", "کام دیں",
            "ابدأ", "ابدأ المهمة", "شغّل", "开始", "运行", "开始任务"],
    "approve": ["approve", "approve deploy", "yes approve",
                "منظوری", "منظور کریں", "وافق", "موافقة", "批准", "同意"],
    "clear": ["clear", "clear task", "delete task",
              "صاف کریں", "مٹا دیں", "امسح", "清除", "删除"],
    "stop_listening": ["stop listening", "stop",
                       "رک جائیں", "بس", "توقف", "قف", "停止", "停"],
}

def match_voice_command(text):
    """Return command name if the whole utterance is a command, else None."""
    t = re.sub(r"[.!?،۔。！？]+$", "", (text or "").strip().lower())
    for name, phrases in VOICE_COMMANDS.items():
        if t in phrases:
            return name
    return None

def should_auto_approve(risk, toggle_on):
    """Auto-approve toggle only ever covers low/medium risk.
    High-risk steps (deploy, account actions, spending) ALWAYS need a human,
    even with the toggle on."""
    return bool(toggle_on) and risk in ("low", "medium")

def sanitize_filename(name):
    base = Path(str(name or "upload")).name
    base = re.sub(r"[^A-Za-z0-9._-]+", "-", base).strip("-.") or "upload"
    return base[:120]

def analyze_upload(filename, data: bytes):
    """Local agent analysis step for an uploaded file. No network, no key."""
    name = sanitize_filename(filename)
    ext = Path(name).suffix.lower()
    info = {"filename": name, "bytes": len(data), "kind": "binary",
            "summary": "", "details": {}}
    if len(data) > MAX_UPLOAD_BYTES:
        info["summary"] = f"Rejected: file larger than {MAX_UPLOAD_BYTES // (1024*1024)} MB cap."
        info["kind"] = "rejected"
        return info
    if ext in (".txt", ".md", ".py", ".js", ".html", ".css", ".log"):
        text = data.decode("utf-8", "replace")
        words = len(text.split())
        info.update(kind="text", details={"lines": text.count("\n") + 1, "words": words,
                                          "chars": len(text)})
        info["summary"] = f"Text file: {info['details']['lines']} lines, {words} words."
    elif ext == ".csv":
        text = data.decode("utf-8", "replace")
        rows = list(csv.reader(io.StringIO(text)))
        header = rows[0] if rows else []
        info.update(kind="csv", details={"rows": max(0, len(rows) - 1),
                                         "columns": header})
        info["summary"] = (f"CSV: {info['details']['rows']} data rows, "
                           f"{len(header)} columns ({', '.join(header[:6])}).")
    elif ext == ".json":
        try:
            obj = json.loads(data.decode("utf-8", "replace"))
            keys = list(obj)[:12] if isinstance(obj, dict) else []
            info.update(kind="json", details={"type": type(obj).__name__, "keys": keys,
                                              "items": len(obj) if hasattr(obj, "__len__") else 0})
            info["summary"] = f"JSON {type(obj).__name__}" + (f" with keys: {', '.join(keys)}" if keys else "")
        except Exception as e:
            info.update(kind="json", summary=f"JSON could not be parsed: {e}")
    elif ext in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"):
        info["kind"] = "image"
        try:
            from PIL import Image
            im = Image.open(io.BytesIO(data))
            info["details"] = {"width": im.width, "height": im.height, "mode": im.mode}
            info["summary"] = f"Image: {im.width}x{im.height} px, mode {im.mode}."
        except Exception:
            info["summary"] = "Image file (dimensions unavailable without Pillow)."
    else:
        info["summary"] = f"{ext or 'Unknown'} file, {len(data)} bytes — stored in workspace for agents."
    return info

def report_markdown(status):
    lines = [f"# ForwardForge report — {status['task']}", "",
             f"- Run: `{status['run_id']}`",
             f"- Status: **{status['status']}**",
             f"- Workspace: `{status['workspace']}`", "",
             "## Subtasks", "",
             "| Subtask | Agent | Risk | Status | Output |",
             "|---|---|---|---|---|"]
    for t in status["tasks"]:
        out = str(t.get("output", "")).replace("|", "/").replace("\n", " ")[:160]
        lines.append(f"| {t['id']} | {t['agent']} | {t['risk']} | {t['status']} | {out} |")
    lines += ["", "## Inter-agent messages", ""]
    for m in status.get("messages", []):
        lines.append(f"- **{m['sender']} → {m['recipient']}** ({m['kind']}): {m['body']}")
    lines += ["", "_Generated free, offline, by ForwardForge AI. "
              "High-risk steps ship only after human approval._", ""]
    return "\n".join(lines)

def report_html(status):
    rows = "".join(
        f"<tr><td>{html.escape(t['id'])}</td><td>{html.escape(t['agent'])}</td>"
        f"<td>{html.escape(t['risk'])}</td><td>{html.escape(t['status'])}</td>"
        f"<td>{html.escape(str(t.get('output',''))[:200])}</td></tr>"
        for t in status["tasks"])
    msgs = "".join(
        f"<li><b>{html.escape(m['sender'])} → {html.escape(m['recipient'])}</b> "
        f"({html.escape(m['kind'])}): {html.escape(m['body'])}</li>"
        for m in status.get("messages", []))
    return ("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
            f"<title>ForwardForge report — {html.escape(status['task'])}</title>"
            "<style>body{font-family:system-ui,sans-serif;max-width:900px;margin:40px auto;"
            "padding:0 20px;color:#172554}table{border-collapse:collapse;width:100%}"
            "td,th{border:1px solid #c7d2fe;padding:8px;text-align:left}"
            "h1{background:linear-gradient(90deg,#2563eb,#db2777,#f97316);color:#fff;"
            "padding:20px;border-radius:16px}</style></head><body>"
            f"<h1>ForwardForge report</h1><p><b>Task:</b> {html.escape(status['task'])}<br>"
            f"<b>Run:</b> {html.escape(status['run_id'])} · "
            f"<b>Status:</b> {html.escape(status['status'])}</p>"
            f"<h2>Subtasks</h2><table><tr><th>Subtask</th><th>Agent</th><th>Risk</th>"
            f"<th>Status</th><th>Output</th></tr>{rows}</table>"
            f"<h2>Inter-agent messages</h2><ul>{msgs}</ul>"
            "<p><small>Generated free, offline, by ForwardForge AI.</small></p>"
            "</body></html>")
