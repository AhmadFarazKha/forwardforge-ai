"""Web UI (stdlib only): beautiful colorful command center — email-OTP login +
saved Chrome session + guest mode, agent team visualization, plan DAG,
inter-agent messages, approval gate, templates gallery.
Four languages, one at a time (English/Urdu/Arabic/Chinese), selector on top.
All CSS/JS inline: works fully offline in free mode, zero CDN, zero blur."""
import html
import json
import os
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .auth import Auth, session_cookie, clear_cookie
from .pwa import PWA_BODY, PWA_HEAD, SERVICE_WORKER_JS, icon_path, manifest_json
from .updates import version_payload
from .bestspec import MemoryStore, connector_gallery, deep_research_brief, vision_loop_demo
from .i18n import LANGUAGES, ROUTINE_STRINGS, TEMPLATE_STRINGS, all_variants
from .automation import (ROUTINES, SUGGESTIONS, VOICE_COMMANDS, analyze_upload,
                         report_html, report_markdown, sanitize_filename,
                         should_auto_approve, MAX_UPLOAD_BYTES)

# ---------- crisp inline SVG icons (no emoji UI icons) ----------
def _svg(path, size=22):
    return (f"<svg width='{size}' height='{size}' viewBox='0 0 24 24' fill='none' "
            f"stroke='currentColor' stroke-width='2' stroke-linecap='round' "
            f"stroke-linejoin='round' aria-hidden='true'>{path}</svg>")

ICONS = {
    "flame": _svg("<path d='M12 2c1 4-4 6-4 10a4.5 4.5 0 0 0 9 0c0-2-1-3.5-2-5 2.5 1.5 4 4 4 7a7 7 0 1 1-14 0c0-5 5-7 7-12z'/>", 26),
    "search": _svg("<circle cx='11' cy='11' r='7'/><path d='m21 21-4.3-4.3'/>"),
    "draft": _svg("<path d='M4 20h16M6 16 16.5 5.5a2.1 2.1 0 0 1 3 3L9 19l-4 1 1-4z'/>"),
    "code": _svg("<path d='m8 8-4 4 4 4M16 8l4 4-4 4M13 4l-2 16'/>"),
    "eye": _svg("<path d='M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7z'/><circle cx='12' cy='12' r='3'/>"),
    "check": _svg("<path d='M20 6 9 17l-5-5'/>"),
    "shield": _svg("<path d='M12 2 4 5v6c0 5 3.4 9.4 8 11 4.6-1.6 8-6 8-11V5l-8-3z'/><path d='m9 12 2 2 4-4'/>"),
    "doc": _svg("<path d='M6 2h8l5 5v15H6z'/><path d='M14 2v5h5M9 13h6M9 17h6'/>"),
    "rocket": _svg("<path d='M5 15c-1.5 1.2-2 5-2 5s3.8-.5 5-2M14 4c3-2 7-2 7-2s0 4-2 7l-8 8-5-5 8-8z'/><circle cx='15' cy='9' r='2'/>"),
    "plan": _svg("<circle cx='5' cy='6' r='2.5'/><circle cx='19' cy='6' r='2.5'/><circle cx='12' cy='18' r='2.5'/><path d='M7 7.5 10.5 16M17 7.5 13.5 16M7.5 6h9'/>"),
    "bolt": _svg("<path d='M13 2 4 14h6l-1 8 9-12h-6l1-8z'/>"),
    "heart": _svg("<path d='M12 21s-8-4.8-8-11a4.6 4.6 0 0 1 8-3.2A4.6 4.6 0 0 1 20 10c0 6.2-8 11-8 11z'/>"),
    "shop": _svg("<path d='M4 7 5.5 3h13L20 7M4 7h16v3a3 3 0 0 1-6 0 3 3 0 0 1-6 0 3 3 0 0 1-4-2.6V7zM6 13v8h12v-8'/>"),
    "school": _svg("<path d='m12 4 10 5-10 5L2 9l10-5z'/><path d='M6 11.5V16c0 1.7 2.7 3 6 3s6-1.3 6-3v-4.5M22 9v5'/>"),
    "brief": _svg("<rect x='3' y='8' width='18' height='12' rx='2'/><path d='M9 8V6a3 3 0 0 1 6 0v2M3 13h18'/>"),
    "pill": _svg("<path d='m10.5 3.5 10 10a4.95 4.95 0 1 1-7 7l-10-10a4.95 4.95 0 1 1 7-7z'/><path d='m8.5 8.5 7 7'/>"),
    "mail": _svg("<rect x='3' y='5' width='18' height='14' rx='2'/><path d='m3 7 9 6 9-6'/>"),
    "user": _svg("<circle cx='12' cy='8' r='4'/><path d='M4 21c0-4 3.6-6 8-6s8 2 8 6'/>"),
    "msg": _svg("<path d='M21 12a8 8 0 0 1-8 8H4l2-3a8 8 0 1 1 15-5z'/>"),
    "globe": _svg("<circle cx='12' cy='12' r='9'/><path d='M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18'/>"),
    "mic": _svg("<rect x='9' y='2' width='6' height='12' rx='3'/><path d='M5 10a7 7 0 0 0 14 0M12 19v3'/>"),
    "speaker": _svg("<path d='M4 9v6h4l5 4V5L8 9H4z'/><path d='M16 9a4 4 0 0 1 0 6M18.5 6.5a8 8 0 0 1 0 11'/>"),
    "stop": _svg("<rect x='6' y='6' width='12' height='12' rx='2'/>"),
    "upload": _svg("<path d='M12 16V4M6 10l6-6 6 6M4 20h16'/>"),
    "bell": _svg("<path d='M18 9a6 6 0 1 0-12 0c0 6-2 7-2 7h16s-2-1-2-7M10 20a2.2 2.2 0 0 0 4 0'/>"),
    "download": _svg("<path d='M12 4v12M6 10l6 6 6-6M4 20h16'/>"),
    "history": _svg("<path d='M3 12a9 9 0 1 0 3-6.7L3 8'/><path d='M3 3v5h5M12 7v5l3 3'/>"),
    "refresh": _svg("<path d='M20 12a8 8 0 1 1-2.3-5.6L20 8'/><path d='M20 3v5h-5'/>"),
}

AGENT_STYLE = {  # role keyword -> (icon, gradient)
    "research": ("search", "linear-gradient(135deg,#0ea5e9,#2563eb)"),
    "architect": ("draft", "linear-gradient(135deg,#8b5cf6,#d946ef)"),
    "coder": ("code", "linear-gradient(135deg,#f59e0b,#ef4444)"),
    "vision": ("eye", "linear-gradient(135deg,#06b6d4,#10b981)"),
    "qa": ("eye", "linear-gradient(135deg,#06b6d4,#10b981)"),
    "test": ("shield", "linear-gradient(135deg,#10b981,#059669)"),
    "doc": ("doc", "linear-gradient(135deg,#ec4899,#f43f5e)"),
    "deploy": ("rocket", "linear-gradient(135deg,#f97316,#eab308)"),
    "planner": ("plan", "linear-gradient(135deg,#6366f1,#ec4899)"),
}

def _agent_style(name):
    low = name.lower()
    for key, val in AGENT_STYLE.items():
        if key in low:
            return val
    return ("bolt", "linear-gradient(135deg,#14b8a6,#0ea5e9)")

TEMPLATES = [
    ("clinic", "heart", "linear-gradient(135deg,#fb7185,#e11d48)"),
    ("shop", "shop", "linear-gradient(135deg,#f59e0b,#ea580c)"),
    ("school", "school", "linear-gradient(135deg,#38bdf8,#2563eb)"),
    ("freelancer", "brief", "linear-gradient(135deg,#a78bfa,#7c3aed)"),
    ("pharmacy", "pill", "linear-gradient(135deg,#34d399,#059669)"),
]

CSS = """
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;font-family:'Segoe UI',system-ui,-apple-system,Roboto,'Noto Nastaliq Urdu',sans-serif;
 color:#172554;background:
 radial-gradient(900px 500px at 8% -5%,#bae6fd 0,transparent 60%),
 radial-gradient(800px 480px at 95% 0,#fbcfe8 0,transparent 55%),
 radial-gradient(700px 600px at 50% 110%,#bbf7d0 0,transparent 55%),
 linear-gradient(180deg,#eff6ff,#fdf2f8 55%,#ecfdf5);min-height:100vh}
.wrap{max-width:1180px;margin:auto;padding:18px 20px 60px}
a{color:#1d4ed8}button{font-family:inherit}
.topbar{position:sticky;top:12px;z-index:20;display:flex;align-items:center;gap:12px;flex-wrap:wrap;
 background:rgba(255,255,255,.92);border:1px solid #e0e7ff;border-radius:18px;padding:10px 16px;
 box-shadow:0 10px 30px rgba(37,99,235,.14)}
.logo{display:flex;align-items:center;gap:10px;font-weight:900;font-size:1.15rem;color:#1e3a8a}
.logo .mark{width:42px;height:42px;border-radius:13px;display:grid;place-items:center;color:#fff;
 background:linear-gradient(135deg,#f97316,#ec4899 55%,#8b5cf6);box-shadow:0 8px 18px rgba(236,72,153,.4);
 animation:floaty 3.2s ease-in-out infinite}
@keyframes floaty{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}
.spacer{flex:1}
.badge{display:inline-flex;align-items:center;gap:7px;font-weight:800;font-size:.82rem;padding:7px 13px;
 border-radius:99px;color:#065f46;background:linear-gradient(90deg,#a7f3d0,#6ee7b7);border:1px solid #34d399}
.badge.boost{color:#7c2d12;background:linear-gradient(90deg,#fde68a,#fca5a5);border-color:#f59e0b}
.pill{display:inline-flex;align-items:center;gap:8px;padding:8px 14px;border-radius:99px;background:#eef2ff;
 color:#3730a3;font-weight:700;font-size:.88rem;border:1px solid #c7d2fe}
.btn{display:inline-flex;align-items:center;gap:8px;border:0;cursor:pointer;text-decoration:none;
 padding:11px 20px;border-radius:99px;font-weight:800;font-size:.95rem;color:#fff;
 background:linear-gradient(90deg,#2563eb,#8b5cf6);box-shadow:0 8px 20px rgba(99,102,241,.35);
 transition:transform .15s,box-shadow .15s}
.btn:hover{transform:translateY(-2px);box-shadow:0 14px 28px rgba(99,102,241,.45)}
.btn:active{transform:translateY(0)}
.btn.pink{background:linear-gradient(90deg,#ec4899,#f97316);box-shadow:0 8px 20px rgba(249,115,22,.4)}
.btn.ghost{background:#fff;color:#1d4ed8;border:2px solid #93c5fd;box-shadow:none}
.lang{display:flex;flex-wrap:wrap;background:#e0e7ff;border-radius:99px;padding:3px}
.lang button{border:0;background:transparent;padding:6px 14px;border-radius:99px;font-weight:800;cursor:pointer;color:#3730a3}
.lang button.on{background:#fff;box-shadow:0 2px 8px rgba(55,48,163,.25)}
.hero{margin-top:26px;border-radius:28px;padding:44px 40px;color:#fff;position:relative;overflow:hidden;
 background:linear-gradient(120deg,#1d4ed8,#7c3aed 45%,#db2777 80%,#f97316);
 box-shadow:0 24px 50px rgba(124,58,237,.35)}
.hero:before,.hero:after{content:'';position:absolute;border-radius:50%;border:2px solid rgba(255,255,255,.35)}
.hero:before{width:340px;height:340px;right:-90px;top:-140px;animation:spin 26s linear infinite}
.hero:after{width:210px;height:210px;right:60px;bottom:-130px;animation:spin 18s linear infinite reverse}
@keyframes spin{to{transform:rotate(360deg)}}
.hero h1{margin:0 0 10px;font-size:clamp(1.9rem,4.6vw,3.2rem);line-height:1.12;letter-spacing:-.5px;position:relative;z-index:1}
.hero p{margin:0;font-size:clamp(1rem,2vw,1.2rem);max-width:720px;color:#eff6ff;position:relative;z-index:1}
.chips{display:flex;gap:10px;flex-wrap:wrap;margin-top:22px;position:relative;z-index:1}
.chip{background:rgba(255,255,255,.18);border:1px solid rgba(255,255,255,.55);color:#fff;
 padding:8px 15px;border-radius:99px;font-weight:800;font-size:.88rem}
.card{background:rgba(255,255,255,.94);border:1px solid #e0e7ff;border-radius:22px;padding:24px;
 box-shadow:0 14px 34px rgba(30,58,138,.10);margin-top:22px}
.card h2{margin:0 0 6px;font-size:1.35rem;color:#1e3a8a;display:flex;gap:10px;align-items:center}
.card h2 .ic{color:#7c3aed;display:grid;place-items:center}
.sub{color:#475569;margin:0 0 16px}
.composer{display:flex;gap:12px;flex-wrap:wrap}
.composer input{flex:1;min-width:260px;padding:16px 20px;border-radius:16px;border:2px solid #c7d2fe;
 font-size:1.05rem;color:#172554;background:#fff;outline:none;transition:border-color .15s,box-shadow .15s}
.composer input:focus{border-color:#8b5cf6;box-shadow:0 0 0 4px rgba(139,92,246,.18)}
.composer .btn{font-size:1.05rem;padding:16px 30px}
.templates{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px}
.tpl{border:0;cursor:pointer;text-align:left;border-radius:18px;padding:18px;color:#fff;font-family:inherit;
 transition:transform .15s,box-shadow .15s;box-shadow:0 10px 22px rgba(30,58,138,.18)}
.tpl:hover{transform:translateY(-4px) scale(1.015);box-shadow:0 18px 34px rgba(30,58,138,.28)}
.tpl .ic{width:46px;height:46px;border-radius:14px;background:rgba(255,255,255,.25);display:grid;place-items:center;margin-bottom:10px}
.tpl b{display:block;font-size:1.05rem}.tpl span{font-size:.86rem;color:rgba(255,255,255,.92)}
.team{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:14px}
.agent{border-radius:18px;padding:16px;text-align:center;background:#f8fafc;border:2px solid #e2e8f0;
 transition:transform .15s}
.agent:hover{transform:translateY(-3px)}
.agent .avatar{width:58px;height:58px;margin:auto;border-radius:18px;display:grid;place-items:center;color:#fff;
 box-shadow:0 10px 20px rgba(30,58,138,.25)}
.agent b{display:block;margin-top:10px;color:#1e3a8a;font-size:.95rem}
.agent small{color:#64748b}
.agent.done{border-color:#34d399;background:#ecfdf5}
.agent.running,.agent.awaiting_approval{border-color:#f59e0b;background:#fffbeb}
.agent.running .avatar,.agent.awaiting_approval .avatar{animation:pulse 1.2s ease-in-out infinite}
@keyframes pulse{0%,100%{transform:scale(1)}50%{transform:scale(1.1)}}
.st{display:inline-block;margin-top:8px;padding:3px 11px;border-radius:99px;font-size:.75rem;font-weight:900}
.st.done{background:#a7f3d0;color:#065f46}.st.pending{background:#e2e8f0;color:#475569}
.st.running{background:#fde68a;color:#92400e}.st.awaiting_approval{background:#fbcfe8;color:#9d174d}
.st.completed{background:#a7f3d0;color:#065f46}.st.blocked,.st.crashed{background:#fecaca;color:#991b1b}
.progress{height:14px;border-radius:99px;background:#e0e7ff;overflow:hidden;margin:14px 0 4px}
.progress i{display:block;height:100%;border-radius:99px;
 background:linear-gradient(90deg,#22c55e,#06b6d4,#8b5cf6,#ec4899);background-size:200% 100%;
 animation:slide 2.2s linear infinite;transition:width .6s}
@keyframes slide{to{background-position:200% 0}}
.dag{display:flex;flex-direction:column;align-items:center;gap:0}
.level{display:flex;gap:12px;flex-wrap:wrap;justify-content:center}
.node{background:#fff;border:2px solid #c7d2fe;border-radius:14px;padding:10px 16px;font-weight:800;
 color:#312e81;font-size:.9rem;box-shadow:0 6px 14px rgba(99,102,241,.14);text-align:center}
.node small{display:block;color:#64748b;font-weight:600}
.node.done{border-color:#34d399}.node.awaiting_approval{border-color:#ec4899;background:#fdf2f8}
.arrow{color:#8b5cf6;font-size:1.3rem;line-height:1.2;font-weight:900}
.feed{display:flex;flex-direction:column;gap:10px;max-height:420px;overflow:auto;padding-right:4px}
.msg{display:flex;gap:12px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:16px;padding:12px 14px}
.msg .avatar{flex:none;width:40px;height:40px;border-radius:12px;display:grid;place-items:center;color:#fff}
.msg b{color:#1e3a8a}.msg small{color:#64748b;display:block;margin-top:2px;word-break:break-word}
.kind{font-size:.7rem;font-weight:900;text-transform:uppercase;letter-spacing:.06em;padding:2px 8px;
 border-radius:99px;background:#ede9fe;color:#6d28d9;margin-left:6px}
.approve{border:2px solid #f59e0b;background:linear-gradient(135deg,#fffbeb,#fdf2f8)}
.approve .btn{font-size:1.1rem;padding:16px 34px}
.providers{display:flex;gap:10px;flex-wrap:wrap}
.prov{padding:9px 16px;border-radius:99px;font-weight:800;font-size:.88rem;border:2px solid #e2e8f0;background:#f8fafc;color:#64748b}
.prov.on{border-color:#34d399;background:#ecfdf5;color:#065f46}
.notice{background:#fffbeb;border:2px solid #f59e0b;border-radius:16px;padding:14px 16px;margin:14px 0;color:#78350f}
.error{background:#fdf2f8;border:2px solid #ec4899;border-radius:16px;padding:14px 16px;margin:14px 0;color:#831843}
.login{max-width:480px;margin:46px auto;background:rgba(255,255,255,.97);border:1px solid #e0e7ff;
 border-radius:28px;padding:38px 34px;box-shadow:0 26px 54px rgba(124,58,237,.22);text-align:center}
.login .mark{width:78px;height:78px;margin:auto;border-radius:24px;display:grid;place-items:center;color:#fff;
 background:linear-gradient(135deg,#f97316,#ec4899 55%,#8b5cf6);box-shadow:0 14px 30px rgba(236,72,153,.45);
 animation:floaty 3.2s ease-in-out infinite}
.login h1{color:#1e3a8a;margin:16px 0 4px}
.login input{width:100%;padding:15px 18px;border-radius:15px;border:2px solid #c7d2fe;font-size:1.05rem;
 margin:12px 0;outline:none;color:#172554}
.login input:focus{border-color:#8b5cf6;box-shadow:0 0 0 4px rgba(139,92,246,.18)}
.login input.code{font-size:1.9rem;letter-spacing:.45em;text-align:center;font-weight:900}
.login .btn{width:100%;justify-content:center;padding:15px;font-size:1.05rem}
footer{text-align:center;color:#64748b;margin-top:34px;font-size:.9rem}
[dir=rtl] .msg,[dir=rtl] .card,[dir=rtl] .tpl{text-align:right}
[dir=rtl] .kind{margin-left:0;margin-right:6px}
[dir=rtl] input,[dir=rtl] select{text-align:right}
.voicebar{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-top:14px}
.micbtn{width:58px;height:58px;border-radius:50%;border:0;cursor:pointer;color:#fff;display:grid;place-items:center;
 background:linear-gradient(135deg,#ec4899,#f97316);box-shadow:0 10px 24px rgba(236,72,153,.45);
 transition:transform .15s}
.micbtn:hover{transform:scale(1.07)}
.micbtn.listening{animation:pulse 1s ease-in-out infinite;background:linear-gradient(135deg,#ef4444,#db2777)}
select.voice-lang{padding:11px 14px;border-radius:99px;border:2px solid #c7d2fe;font-weight:800;color:#3730a3;background:#fff}
.interim{min-height:1.4em;color:#7c3aed;font-weight:700;margin-top:8px}
.suggest{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}
.suggest button{border:2px solid #c7d2fe;background:#eef2ff;color:#3730a3;border-radius:99px;
 padding:7px 13px;font-weight:700;cursor:pointer;font-size:.86rem}
.suggest button:hover{background:#e0e7ff;transform:translateY(-1px)}
.routines{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:14px}
.drop{border:3px dashed #a78bfa;border-radius:20px;padding:28px;text-align:center;background:#faf5ff;
 color:#5b21b6;font-weight:800;transition:background .15s,border-color .15s;cursor:pointer}
.drop.over{background:#ede9fe;border-color:#7c3aed}
.toggle{display:inline-flex;gap:9px;align-items:center;font-weight:800;color:#3730a3;cursor:pointer;
 background:#eef2ff;border:2px solid #c7d2fe;padding:9px 15px;border-radius:99px}
.toggle input{width:20px;height:20px;accent-color:#7c3aed}
.hist{display:flex;flex-direction:column;gap:9px}
.histrow{display:flex;gap:10px;align-items:center;flex-wrap:wrap;background:#f8fafc;border:1px solid #e2e8f0;
 border-radius:14px;padding:10px 14px}
.histrow b{color:#1e3a8a;flex:1;min-width:200px}
kbd{background:#1e3a8a;color:#fff;border-radius:6px;padding:2px 8px;font-size:.8rem;font-family:inherit}
.shortcuts{display:flex;gap:16px;flex-wrap:wrap;color:#475569;font-size:.9rem}
@media(max-width:640px){.hero{padding:30px 22px}.card{padding:18px}.composer .btn{width:100%;justify-content:center}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
"""

JS = """
var LANGS={en:{dir:'ltr',voice:'en-US'},ur:{dir:'rtl',voice:'ur-PK'},
 ar:{dir:'rtl',voice:'ar-SA'},zh:{dir:'ltr',voice:'zh-CN'}};
var MSG={
 cleared:{en:'Cleared',ur:'صاف ہو گیا',ar:'تم المسح',zh:'已清除'},
 running:{en:'Running',ur:'چل رہا ہے',ar:'جارٍ التشغيل',zh:'运行中'},
 approving:{en:'Approving',ur:'منظوری دی جا رہی ہے',ar:'جارٍ الموافقة',zh:'批准中'},
 nothing:{en:'Nothing waiting for approval',ur:'منظوری کے لیے کچھ نہیں',
  ar:'لا شيء ينتظر الموافقة',zh:'没有等待批准的事项'},
 listening:{en:'Listening… speak now',ur:'سن رہا ہوں… بولیں',
  ar:'أستمع… تحدث الآن',zh:'正在聆听…请说话'},
 unsupported:{en:'Voice typing is not supported in this browser — please use Chrome, or type your task.',
  ur:'اس براؤزر میں آواز سے لکھنا دستیاب نہیں — Chrome استعمال کریں یا کام لکھیں۔',
  ar:'الكتابة الصوتية غير مدعومة في هذا المتصفح — استخدم Chrome أو اكتب مهمتك.',
  zh:'此浏览器不支持语音输入——请使用 Chrome，或直接输入任务。'},
 voice_error:{en:'Voice error — check microphone permission.',
  ur:'آواز میں مسئلہ — مائیک کی اجازت چیک کریں۔',
  ar:'خطأ صوتي — تحقق من إذن الميكروفون.',zh:'语音错误——请检查麦克风权限。'},
 no_speech_out:{en:'Speech output is not supported in this browser.',
  ur:'اس براؤزر میں آواز سننا دستیاب نہیں۔',
  ar:'الإخراج الصوتي غير مدعوم في هذا المتصفح.',zh:'此浏览器不支持语音朗读。'},
 no_notify:{en:'Notifications are not supported here.',
  ur:'یہاں اطلاعات دستیاب نہیں۔',ar:'الإشعارات غير مدعومة هنا.',zh:'此处不支持通知。'},
 completed:{en:'Task completed',ur:'کام مکمل ہو گیا',ar:'اكتملت المهمة',zh:'任务已完成'},
 approval:{en:'Your approval is needed',ur:'آپ کی منظوری درکار ہے',
  ar:'موافقتك مطلوبة',zh:'需要你的批准'}};
function msg(k){return (MSG[k]||{})[curLang()]||MSG[k].en}
function setLang(l){if(!LANGS[l])l='en';
 document.querySelectorAll('[data-en]').forEach(e=>{e.textContent=e.dataset[l]||e.dataset.en});
 document.querySelectorAll('[data-ph-en]').forEach(e=>{e.placeholder=e.dataset['ph'+l[0].toUpperCase()+l[1]]||e.dataset.phEn});
 document.documentElement.lang=l;document.documentElement.dir=LANGS[l].dir;
 document.querySelectorAll('.lang button').forEach(b=>b.classList.toggle('on',b.dataset.lang===l));
 var vs=document.getElementById('voice-lang');if(vs)vs.value=LANGS[l].voice;
 try{localStorage.setItem('ff-lang',l)}catch(e){}}
function curLang(){try{var l=localStorage.getItem('ff-lang');return LANGS[l]?l:'en'}catch(e){return 'en'}}
function pickTemplate(btn){var i=document.getElementById('task');
 var t=(typeof btn==='string')?btn:(btn.dataset['task'+curLang()[0].toUpperCase()+curLang()[1]]||btn.dataset.taskEn);
 i.value=t;i.focus();filterSuggest(t);
 i.scrollIntoView({behavior:'smooth',block:'center'})}
/* ---- smart suggestions / autocomplete ---- */
var SUGGESTIONS=__SUGGESTIONS__;
function filterSuggest(q){var box=document.getElementById('suggest');if(!box)return;
 q=(q||'').toLowerCase();var hits=SUGGESTIONS.filter(function(s){return !q||s.toLowerCase().indexOf(q)>-1}).slice(0,6);
 box.innerHTML='';hits.forEach(function(s){var b=document.createElement('button');b.type='button';
  b.textContent=s;b.onclick=function(){pickTemplate(s)};box.appendChild(b)})}
/* ---- voice-to-type (Web Speech API, browser-native) ---- */
var VOICE_COMMANDS=__VOICE_COMMANDS__;
var recog=null,listening=false;
function voiceMsg(m){var e=document.getElementById('interim');if(e)e.textContent=m}
function matchCommand(text){var t=text.trim().toLowerCase().replace(/[.!?\u060c\u06d4]+$/,'');
 for(var name in VOICE_COMMANDS){if(VOICE_COMMANDS[name].indexOf(t)>-1)return name}return null}
function runCommand(cmd){
 if(cmd==='clear'){document.getElementById('task').value='';voiceMsg(msg('cleared'));return true}
 if(cmd==='run'){var f=document.getElementById('composer');if(f){voiceMsg(msg('running'));f.submit()}return true}
 if(cmd==='approve'){var a=document.getElementById('approve-form');
  if(a){voiceMsg(msg('approving'));a.submit()}else voiceMsg(msg('nothing'));return true}
 if(cmd==='stop_listening'){stopVoice();return true}
 return false}
function toggleVoice(){listening?stopVoice():startVoice()}
function startVoice(){
 var SR=window.SpeechRecognition||window.webkitSpeechRecognition;
 if(!SR){voiceMsg(msg('unsupported'));return}
 recog=new SR();recog.lang=LANGS[curLang()].voice;
 recog.interimResults=true;recog.continuous=true;
 var base=document.getElementById('task').value;
 recog.onresult=function(ev){var interim='',final='';
  for(var i=ev.resultIndex;i<ev.results.length;i++){
   if(ev.results[i].isFinal)final+=ev.results[i][0].transcript;
   else interim+=ev.results[i][0].transcript}
  if(final){var cmd=matchCommand(final);
   if(cmd){runCommand(cmd)}else{base=(base?base+' ':'')+final.trim();
    document.getElementById('task').value=base;filterSuggest(base)}}
  voiceMsg(interim?(msg('listening')+' '+interim):msg('listening'))};
 recog.onerror=function(e){voiceMsg(msg('voice_error'));stopVoice()};
 recog.onend=function(){if(listening){try{recog.start()}catch(e){}}};
 listening=true;document.getElementById('mic').classList.add('listening');
 voiceMsg(msg('listening'));try{recog.start()}catch(e){}}
function stopVoice(){listening=false;var m=document.getElementById('mic');
 if(m)m.classList.remove('listening');if(recog){try{recog.stop()}catch(e){}}}
/* ---- text-to-speech: read summary aloud ---- */
function speakSummary(){var el=document.getElementById('summary-text');if(!el)return;
 if(!('speechSynthesis' in window)){voiceMsg(msg('no_speech_out'));return}
 speechSynthesis.cancel();
 var u=new SpeechSynthesisUtterance(el.textContent);
 var want=curLang();u.lang=LANGS[want].voice;
 var voices=speechSynthesis.getVoices();
 var v=voices.filter(function(x){return x.lang&&x.lang.toLowerCase().indexOf(want)===0})[0];
 if(v)u.voice=v;speechSynthesis.speak(u)}
function stopSpeaking(){if('speechSynthesis' in window)speechSynthesis.cancel()}
/* ---- desktop notifications ---- */
function enableNotify(){if(!('Notification' in window)){voiceMsg(msg('no_notify'));return}
 Notification.requestPermission().then(function(p){voiceMsg('Notifications: '+p)})}
function notify(title,body){if('Notification' in window&&Notification.permission==='granted'){
 try{new Notification(title,{body:body})}catch(e){}}}
/* ---- progress auto-refresh (polls local status JSON) ---- */
function pollStatus(rid){var last='';
 function tick(){fetch('/api/status?rid='+encodeURIComponent(rid)).then(function(r){return r.json()})
  .then(function(st){var bar=document.getElementById('progress-bar');
    var done=st.tasks.filter(function(t){return t.status==='done'}).length;
    var pct=Math.round(100*done/Math.max(1,st.tasks.length));
    if(bar){bar.style.width=pct+'%';bar.parentElement.setAttribute('aria-valuenow',pct)}
    var lab=document.getElementById('status-label');if(lab)lab.textContent=st.status.replace(/_/g,' ');
    if(st.status!==last){last=st.status;
     if(st.status==='completed')notify('ForwardForge AI',msg('completed'));
     if(st.status==='awaiting_approval')notify('ForwardForge AI',msg('approval'))}
    if(st.status==='running')setTimeout(tick,2000);
    else if(document.getElementById('live-note'))
     document.getElementById('live-note').textContent='Live status: '+st.status+' ('+done+'/'+st.tasks.length+') — refresh for full detail.';
  }).catch(function(){setTimeout(tick,4000)})}
 tick()}
/* ---- drag-drop upload ---- */
function initDrop(){var d=document.getElementById('drop');if(!d)return;
 var input=document.getElementById('file-input');
 d.onclick=function(){input.click()};
 ['dragenter','dragover'].forEach(function(ev){d.addEventListener(ev,function(e){e.preventDefault();d.classList.add('over')})});
 ['dragleave','drop'].forEach(function(ev){d.addEventListener(ev,function(e){e.preventDefault();d.classList.remove('over')})});
 d.addEventListener('drop',function(e){if(e.dataTransfer.files.length){
   input.files=e.dataTransfer.files;document.getElementById('upload-form').submit()}});
 input.onchange=function(){if(input.files.length)document.getElementById('upload-form').submit()}}
/* ---- keyboard shortcuts ---- */
document.addEventListener('keydown',function(e){
 if((e.ctrlKey||e.metaKey)&&e.key==='Enter'){var f=document.getElementById('composer');if(f)f.submit()}
 else if((e.ctrlKey||e.metaKey)&&(e.key==='m'||e.key==='M')){e.preventDefault();toggleVoice()}
 else if((e.ctrlKey||e.metaKey)&&(e.key==='k'||e.key==='K')){e.preventDefault();
  var t=document.getElementById('task');if(t)t.focus()}
 else if(e.key==='Escape'){stopVoice();stopSpeaking()}});
document.addEventListener('DOMContentLoaded',function(){setLang(curLang());filterSuggest('');initDrop();
 var t=document.getElementById('task');
 if(t)t.addEventListener('input',function(){filterSuggest(t.value)});
 var live=document.getElementById('live-run');if(live)pollStatus(live.dataset.rid);
 var st=document.getElementById('live-run');
 if(st&&(st.dataset.status==='completed'||st.dataset.status==='awaiting_approval'))
  notify('ForwardForge AI',st.dataset.status==='completed'?msg('completed'):msg('approval'))});
"""


def _page(body, title="ForwardForge AI"):
    return (f"<!DOCTYPE html><html lang='en' dir='ltr'><head><meta charset='utf-8'>"
            f"<meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<meta name='description' content='ForwardForge AI — free Forward Deployed "
            f"Engineer agent OS. Assign a task, specialist agents do the work.'>"
            f"<title>{html.escape(title)}</title>{PWA_HEAD}"
            f"<style>{CSS}</style></head>"
            f"<body>{body}{PWA_BODY}<script>{JS.replace(chr(95)*2+'SUGGESTIONS'+chr(95)*2, json.dumps(SUGGESTIONS)).replace(chr(95)*2+'VOICE_COMMANDS'+chr(95)*2, json.dumps(VOICE_COMMANDS))}</script></body></html>")

def _t(en, ur=None):
    """One label, four languages; JS shows exactly one (never mixed)."""
    v = all_variants(en, ur)
    attrs = " ".join(f'data-{lang}="{html.escape(v[lang], quote=True)}"'
                     for lang in LANGUAGES)
    return f"<span {attrs}>{html.escape(en)}</span>"

def _ph(en, ur=None):
    """Placeholder attributes in all four languages."""
    v = all_variants(en, ur)
    return " ".join(f'data-ph-{lang}="{html.escape(v[lang], quote=True)}"'
                    for lang in LANGUAGES)

def _free_badge():
    if os.environ.get("FORWARDFORGE_FREE", "1") != "0":
        return (f"<span class='badge'>{ICONS['bolt']} "
                + _t("FREE MODE · $0 · offline", "مفت موڈ · $0 · آف لائن") + "</span>")
    return (f"<span class='badge boost'>{ICONS['rocket']} "
            + _t("BOOST MODE · your API key", "بوسٹ موڈ · آپ کی API چابی") + "</span>")

def _topbar(user):
    if user:
        who = (f"<span class='pill'>{ICONS['user']} {html.escape(user)}</span>"
               f"<a class='btn ghost' href=/logout>" + _t("Log out", "لاگ آؤٹ") + "</a>")
    else:
        who = (f"<span class='pill'>{ICONS['user']} "
               + _t("Guest mode", "مہمان موڈ") + "</span>"
               f"<a class='btn' href=/login>{ICONS['mail']} "
               + _t("Log in with email", "ای میل سے لاگ ان") + "</a>")
    return (f"<div class='topbar'><div class='logo'><span class='mark'>{ICONS['flame']}</span>"
            f"ForwardForge&nbsp;AI</div>{_free_badge()}<div class='spacer'></div>"
            "<div class='lang' role='group' aria-label='Language / زبان / اللغة / 语言'>"
            + "".join(f"<button type='button' data-lang='{code}' "
                      f"onclick=\"setLang('{code}')\">{meta['label']}</button>"
                      for code, meta in LANGUAGES.items())
            + f"</div>{who}</div>")

def _best_page(ff, user):
    """Best-of-all-platforms page: memory/rules, connector gallery,
    deep-research brief, computer-use vision loop (see PLATFORM-COMPARISON.md)."""
    mem = MemoryStore(ff.home)
    rules = "".join(f"<li>{html.escape(r)}</li>" for r in mem.rules()) or \
        "<li>" + _t("No rules yet — add your first rule below.",
                    "ابھی کوئی اصول نہیں — نیچے پہلا اصول شامل کریں۔") + "</li>"
    cards = "".join(
        f"<div class='tpl'><b>{html.escape(c['name'])}</b>"
        f"<span class='pill'>{html.escape(c['status'])}</span>"
        f"<p>{html.escape(c['policy'])}<br><small>{html.escape(c['note'])}</small></p></div>"
        for c in connector_gallery())
    brief = deep_research_brief("your topic")
    steps = "".join(f"<li>{html.escape(s)}</li>" for s in brief["steps"])
    try:
        v = vision_loop_demo()
        vision = (f"<p>{_t('Synthetic screen check', 'مصنوعی اسکرین جانچ')}: "
                  f"shift={v['layout_shift']['shift_px']}px · "
                  f"{html.escape(v['verdict'])}<br><small>{html.escape(v['policy'])}</small></p>")
    except Exception as e:  # vision deps optional
        vision = f"<p><small>Vision demo unavailable: {html.escape(str(e))}</small></p>"
    body = f"""<div class='wrap'>{_topbar(user)}
    <section class='card'><h2>{_t('Memory & rules — on your PC only', 'یادداشت اور اصول — صرف آپ کے پی سی پر')}</h2>
    <ul>{rules}</ul>
    <form method='post' action='/memory'><input name='rule' maxlength='300'
      {_ph('Never publish without my approval', 'منظوری کے بغیر شائع نہ کریں')}
      placeholder='Never publish without my approval'
      style='width:70%;padding:11px;border-radius:10px;border:2px solid #c7d2fe'>
    <button class='btn' type='submit'>{_t('Add rule', 'اصول شامل کریں')}</button></form>
    <p><small>{_t('Rules are injected into every plan. Forget anytime — nothing leaves this PC in free mode.',
                   'اصول ہر منصوبے میں شامل ہوتے ہیں۔ جب چاہیں بھلا دیں۔')}</small></p></section>
    <section class='card'><h2>{_t('Connector gallery — honest status', 'کنیکٹر گیلری — ایماندارانہ حالت')}</h2>
    <div class='templates'>{cards}</div></section>
    <section class='card'><h2>{_t('Deep research mode', 'گہری تحقیق موڈ')}</h2>
    <ol>{steps}</ol><p><small>{html.escape(brief['free_mode_note'])}</small></p></section>
    <section class='card'><h2>{_t('Computer-use vision loop (safe)', 'کمپیوٹر وژن لوپ (محفوظ)')}</h2>
    {vision}</section>
    <p><a class='btn ghost' href='/'>{_t('Back to command center', 'واپس مرکزی صفحے پر')}</a></p></div>"""
    return _page(body, "ForwardForge AI — Best of all platforms")

def login_page(step="email", email="", mode="", error=""):
    err = f"<div class='error'>{_t(error)}</div>" if error else ""
    if step == "email":
        inner = f"""{err}<p>{_t('Enter your email — we send a 6-digit code. No password needed.',
                                 'اپنا ای میل لکھیں — ہم 6 ہندسوں کا کوڈ بھیجیں گے۔ پاس ورڈ کی ضرورت نہیں۔')}</p>
        <form method=post action=/login/request>
        <input name=email type=email placeholder="you@example.com" required autofocus autocomplete=email>
        <button class='btn pink'>{_t('Send code', 'کوڈ بھیجیں')}</button></form>
        <p><a href="/">{_t('Continue as guest', 'مہمان کے طور پر جاری رکھیں')}</a></p>
        <small>{_t('Login is saved in your Chrome for 30 days — next time you open ForwardForge, you are already logged in.',
                    'لاگ ان 30 دن کے لیے Chrome میں محفوظ رہے گا۔')}</small>"""
    else:
        demo = (f"<div class='notice'><b>{_t('Demo outbox', 'ڈیمو آؤٹ باکس')}:</b> "
                + _t("Demo mode: no email service is configured on this computer, "
                     "so no email was sent. Your code is in the local demo "
                     "outbox and the server console. Configure SMTP (see "
                     "README) for real email delivery.",
                     "ڈیمو موڈ: اس کمپیوٹر پر ای میل سروس مقرر نہیں، اس لیے کوئی ای میل نہیں بھیجی گئی۔ آپ کا کوڈ مقامی ڈیمو آؤٹ باکس اور سرور کنسول میں ہے۔ اصل ای میل کے لیے SMTP مقرر کریں۔")
                + " <a href=/outbox>" + _t("Demo outbox", "ڈیمو آؤٹ باکس") + "</a></div>") \
            if mode == "demo" else \
               (f"<p>{_t('Code sent to', 'کوڈ بھیجا گیا')} <b>{html.escape(email)}</b> — "
                + _t('check your inbox.', 'اپنا ان باکس دیکھیں۔') + "</p>")
        inner = f"""{err}{demo}
        <p>{_t('Enter the 6-digit code (expires in 10 minutes).',
                '6 ہندسوں کا کوڈ لکھیں (10 منٹ میں ختم ہو جائے گا)۔')}</p>
        <form method=post action=/login/verify>
        <input type=hidden name=email value="{html.escape(email)}">
        <input name=code class=code inputmode=numeric maxlength=6 placeholder="••••••" required autofocus autocomplete=one-time-code>
        <button class='btn pink'>{_t('Verify & log in', 'تصدیق کریں اور لاگ ان کریں')}</button></form>
        <p><a href=/login>{_t('Use a different email', 'دوسرا ای میل استعمال کریں')}</a> ·
        <a href="/">{_t('Continue as guest', 'مہمان کے طور پر جاری رکھیں')}</a></p>"""
    return _page(f"<div class='wrap'>{_topbar(None)}<div class='login'>"
                 f"<div class='mark'>{ICONS['flame']}</div><h1>ForwardForge AI</h1>"
                 f"<p><b>{_t('Log in', 'لاگ ان')}</b></p>{inner}</div></div>",
                 "Log in — ForwardForge AI")

def _team_and_dag(ff, st, rid):
    tasks = st["tasks"]
    # agent -> worst/most-active status
    order = {"awaiting_approval": 0, "running": 1, "pending": 2, "done": 3}
    agents = {}
    for t in tasks:
        cur = agents.get(t["agent"])
        if cur is None or order.get(t["status"], 9) < order.get(cur, 9):
            agents[t["agent"]] = t["status"]
    cards = ""
    for name, status in agents.items():
        icon, grad = _agent_style(name)
        prov = next((a.get("provider", "") for a in st.get("agents", [])
                     if a.get("name") == name), "")
        cards += (f"<div class='agent {status}'><div class='avatar' style='background:{grad}'>"
                  f"{ICONS[icon]}</div><b>{html.escape(name)}</b>"
                  f"<small>{html.escape(prov)}</small><br>"
                  f"<span class='st {status}'>{html.escape(status.replace('_', ' '))}</span></div>")
    # DAG levels from depends_on in store
    try:
        raw = {t["id"]: t for t in ff.store.tasks(rid)}
        depth = {}
        def dep(tid, seen=()):
            if tid in depth:
                return depth[tid]
            deps = [d for d in json.loads(raw[tid]["depends_on"]) if d in raw and d not in seen]
            depth[tid] = 0 if not deps else 1 + max(dep(d, seen + (tid,)) for d in deps)
            return depth[tid]
        for tid in raw:
            dep(tid)
        levels = {}
        for t in tasks:
            levels.setdefault(depth.get(t["id"], 0), []).append(t)
    except Exception:
        levels = {0: tasks}
    dag = ""
    for i, lvl in enumerate(sorted(levels)):
        if i:
            dag += "<div class='arrow' aria-hidden='true'>&#8595;</div>"
        dag += "<div class='level'>" + "".join(
            f"<div class='node {t['status']}'>{html.escape(t['id'])}"
            f"<small>{html.escape(t['agent'])} · {html.escape(t['status'].replace('_', ' '))}</small></div>"
            for t in levels[lvl]) + "</div>"
    return cards, dag

def _render(ff, user=None, rid=None, upload_info=None, auto_approve=False):
    def _data_attrs(prefix, variants):
        stem = f"data-{prefix}-" if prefix else "data-"
        return " ".join(f'{stem}{lang}="{html.escape(variants[lang], quote=True)}"'
                        for lang in LANGUAGES)
    tpl = "".join(
        f"<button type='button' class='tpl' style='background:{grad}' "
        f"{_data_attrs('task', TEMPLATE_STRINGS[key]['task'])} onclick='pickTemplate(this)'>"
        f"<span class='ic'>{ICONS[icon]}</span>"
        f"<b><span {_data_attrs('', TEMPLATE_STRINGS[key]['label'])}>"
        f"{html.escape(TEMPLATE_STRINGS[key]['label']['en'])}</span></b>"
        f"<span><span {_data_attrs('', TEMPLATE_STRINGS[key]['task'])}>"
        f"{html.escape(TEMPLATE_STRINGS[key]['task']['en'])}</span></span></button>"
        for key, icon, grad in TEMPLATES)
    body = ""
    if rid:
        st = ff.status(rid)
        tasks = st["tasks"]
        done = sum(1 for t in tasks if t["status"] == "done")
        pct = round(100 * done / max(1, len(tasks)))
        team, dag = _team_and_dag(ff, st, rid)
        approve = ""
        if st["status"] == "awaiting_approval":
            approve = (f"<section class='card approve'><h2><span class='ic'>{ICONS['shield']}</span>"
                       + _t("Your approval needed", "آپ کی منظوری درکار ہے") + "</h2>"
                       f"<p class='sub'>"
                       + _t("A high-risk step (deploy) is paused. Nothing ships without you.",
                            "ایک اہم قدم رکا ہوا ہے۔ آپ کے بغیر کچھ شائع نہیں ہوگا۔")
                       + f"</p><form method=post action=/approve id=approve-form>"
                       f"<input type=hidden name=rid value={rid}>"
                       f"<button class='btn pink'>{ICONS['check']} "
                       + _t("Approve deploy", "منظوری دیں") + "</button></form></section>")
        msgs = ""
        for m in st.get("messages", []):
            icon, grad = _agent_style(m["sender"])
            msgs += (f"<div class='msg'><div class='avatar' style='background:{grad}'>{ICONS[icon]}</div>"
                     f"<div><b>{html.escape(m['sender'])}</b> &rarr; {html.escape(m['recipient'])}"
                     f"<span class='kind'>{html.escape(m['kind'])}</span>"
                     f"<small>{html.escape(m['body'])}</small></div></div>")
        provs = ""
        for info in (st.get("providers") or []):
            if isinstance(info, dict):
                name, on = info.get("provider", "?"), bool(info.get("available"))
                note = info.get("note", "")
            else:
                name, on, note = str(info), False, ""
            provs += (f"<span class='prov {'on' if on else ''}' title='{html.escape(note, quote=True)}'>"
                      f"{html.escape(str(name))}{' · on' if on else ''}</span>")
        outputs = "".join(
            f"<div class='msg'><div class='avatar' style='background:{_agent_style(t['agent'])[1]}'>"
            f"{ICONS[_agent_style(t['agent'])[0]]}</div><div><b>{html.escape(t['id'])}</b> · "
            f"{html.escape(t['agent'])} <span class='st {t['status']}'>"
            f"{html.escape(t['status'].replace('_', ' '))}</span>"
            f"<small>{html.escape(t['output'])}</small></div></div>" for t in tasks)
        body = f"""
        <section class='card'><h2><span class='ic'>{ICONS['plan']}</span>{html.escape(st['task'])}</h2>
        <p class='sub'>{_t('Status', 'حالت')}: <span class='st {st['status']}' id=status-label>{html.escape(st['status'].replace('_', ' '))}</span>
        · Run {rid} · {done}/{len(tasks)} {_t('subtasks done', 'ذیلی کام مکمل')}</p>
        <div class='progress' role='progressbar' aria-valuenow='{pct}' aria-valuemin='0' aria-valuemax='100'>
        <i id=progress-bar style='width:{pct}%'></i></div><p class='sub' id=live-note></p><div id=live-run data-rid='{rid}' data-status='{st['status']}'></div><p id=summary-text>{_t('Task', 'کام')}: {html.escape(st['task'])}. {_t('Status', 'حالت')} {html.escape(st['status'].replace('_', ' '))}. {done}/{len(tasks)} {_t('subtasks done.', 'ذیلی کام مکمل۔')}</p><div class='voicebar'><button type=button class='btn ghost' onclick='speakSummary()'>{ICONS['speaker']} {_t('Read summary aloud', 'خلاصہ سنائیں')}</button><button type=button class='btn ghost' onclick='stopSpeaking()'>{ICONS['stop']} {_t('Stop', 'روکیں')}</button><a class='btn ghost' href='/export?rid={rid}&format=md'>{ICONS['download']} {_t('Report Markdown', 'رپورٹ Markdown')}</a><a class='btn ghost' href='/export?rid={rid}&format=html'>{ICONS['download']} {_t('Report HTML', 'رپورٹ HTML')}</a></div></section>
        {approve}
        <section class='card'><h2><span class='ic'>{ICONS['bolt']}</span>
        {_t('Your agent team', 'آپ کی ایجنٹ ٹیم')}</h2>
        <p class='sub'>{_t('Planner assigns, specialists work in parallel, vision verifies.',
                            'منصوبہ ساز کام بانٹتا ہے، ماہر متوازی کام کرتے ہیں، وژن جانچتا ہے۔')}</p>
        <div class='team'>{team}</div></section>
        <section class='card'><h2><span class='ic'>{ICONS['plan']}</span>
        {_t('Plan map (dependency DAG)', 'منصوبے کا نقشہ')}</h2>
        <p class='sub'>{_t('Same row = runs in parallel. Arrows = must finish first.',
                            'ایک قطار = متوازی کام۔ تیر = پہلے مکمل ہونا ضروری۔')}</p>
        <div class='dag'>{dag}</div></section>
        <section class='card'><h2><span class='ic'>{ICONS['msg']}</span>
        {_t('Inter-agent messages', 'ایجنٹوں کے پیغامات')}</h2>
        <div class='feed'>{msgs or '<p class=sub>—</p>'}</div></section>
        <section class='card'><h2><span class='ic'>{ICONS['doc']}</span>
        {_t('Work output', 'کام کا نتیجہ')}</h2><div class='feed'>{outputs}</div>
        <h2 style='margin-top:22px'><span class='ic'>{ICONS['globe']}</span>
        {_t('Providers — free local, optional boost', 'فراہم کنندہ — مفت مقامی، اختیاری بوسٹ')}</h2>
        <div class='providers'>{provs}</div></section>"""
    routines = "".join(
        f"<form method=post action=/routine style='display:contents'>"
        f"<input type=hidden name=routine value='{r['id']}'>"
        f"<button class='tpl' style='background:{r['gradient']}'>"
        f"<span class='ic'>{ICONS[r['icon']]}</span>"
        f"<b><span {_data_attrs('', ROUTINE_STRINGS[r['id']]['label'])}>"
        f"{html.escape(ROUTINE_STRINGS[r['id']]['label']['en'])}</span></b>"
        f"<span><span {_data_attrs('', ROUTINE_STRINGS[r['id']]['desc'])}>"
        f"{html.escape(ROUTINE_STRINGS[r['id']]['desc']['en'])}</span></span></button></form>"
        for r in ROUTINES)
    try:
        recent = ff.store.recent_runs(8)
    except Exception:
        recent = []
    history = "".join(
        f"<div class='histrow'><b>{html.escape(r['task'])}</b>"
        f"<span class='st {r['status']}'>{html.escape(r['status'].replace('_', ' '))}</span>"
        f"<form method=post action=/rerun><input type=hidden name=rid value='{r['id']}'>"
        f"<button class='btn ghost'>{ICONS['refresh']} " + _t("Rerun", "دوبارہ چلائیں") + "</button></form>"
        f"<a class='btn ghost' href='/export?rid={r['id']}&format=md'>{ICONS['download']} MD</a></div>"
        for r in recent) or "<p class='sub'>—</p>"
    upload_card = ""
    if upload_info:
        upload_card = (f"<section class='card'><h2><span class='ic'>{ICONS['upload']}</span>"
                       + _t("Uploaded file — agent analysis", "اپ لوڈ فائل — ایجنٹ تجزیہ") + "</h2>"
                       f"<p class='sub'><b>{html.escape(upload_info['filename'])}</b> · "
                       f"{upload_info['bytes']} bytes · {html.escape(upload_info['kind'])}</p>"
                       f"<p>{html.escape(upload_info['summary'])}</p>"
                       f"<p class='sub'>" + _t("Saved in your workspace uploads folder. "
                       "Assign a task mentioning this file and agents will use it.",
                       "آپ کے ورک اسپیس میں محفوظ ہو گئی۔") + "</p></section>")
    return _page(f"""<div class='wrap'>{_topbar(user)}
    <section class='hero'><h1>{_t('Assign one task. A whole agent team delivers it.',
                                   'ایک کام دیں۔ پوری ایجنٹ ٹیم مکمل کرے گی۔')}</h1>
    <p>{_t('Free Forward Deployed Engineer agent OS — planner, coders, computer-vision QA and deployer work in parallel, and nothing ships without your approval. Runs on your own PC.',
            'مفت ایجنٹ نظام — منصوبہ ساز، کوڈر، کمپیوٹر وژن جانچ اور تعیناتی، سب متوازی، اور آپ کی منظوری کے بغیر کچھ شائع نہیں ہوتا۔ آپ کے اپنے کمپیوٹر پر چلتا ہے۔')}</p>
    <div class='chips'><span class='chip'>$0 {_t('forever', 'ہمیشہ')}</span>
    <span class='chip'>{_t('No API key needed', 'API چابی درکار نہیں')}</span>
    <span class='chip'>{_t('4 languages', 'چار زبانیں')}</span>
    <span class='chip'>{_t('Approval before deploy', 'تعیناتی سے پہلے منظوری')}</span>
    <span class='chip'>{_t('Optional API boost', 'اختیاری API بوسٹ')}</span></div></section>
    <section class='card'><h2><span class='ic'>{ICONS['bolt']}</span>
    {_t('Give your team a task', 'اپنی ٹیم کو کام دیں')}</h2>
    <p class='sub'>{_t('Write it like you would tell a manager — simple words are enough.',
                        'جیسے منیجر کو بتاتے ہیں ویسے لکھیں — سادہ الفاظ کافی ہیں۔')}</p>
    <form class='composer' id=composer method=post action=/run>
    <input id=task name=task list=task-suggestions autocomplete=off
     {_ph('Build a clinic appointment reminder tool', 'کلینک اپائنٹمنٹ ریمائنڈر بنائیں')}
     placeholder="Build a clinic appointment reminder tool" required>
    <datalist id=task-suggestions>{''.join(f"<option value=\"{html.escape(x, quote=True)}\">" for x in SUGGESTIONS)}</datalist>
    <button class='btn pink'>{ICONS['rocket']} {_t('Assign task', 'کام دیں')}</button>
    <label class='toggle'><input type=checkbox name=auto_approve value=1 {'checked' if auto_approve else ''}>
    {_t('Auto-approve low-risk steps', 'کم خطرے والے قدم خود منظور')}</label></form>
    <div class='voicebar'>
    <button type=button class='micbtn' id=mic onclick='toggleVoice()'
     aria-label='Voice to type' title='Voice to type (Ctrl+M)'>{ICONS['mic']}</button>
    <select class='voice-lang' id=voice-lang aria-label='Voice language'
     onchange="setLang(this.selectedOptions[0].dataset.lang)">
     <option value='en-US' data-lang='en'>English</option>
     <option value='ur-PK' data-lang='ur'>اردو</option>
     <option value='ar-SA' data-lang='ar'>العربية</option>
     <option value='zh-CN' data-lang='zh'>中文</option></select>
    <button type=button class='btn ghost' onclick='speakSummary()'>{ICONS['speaker']}
     {_t('Read summary aloud', 'خلاصہ سنائیں')}</button>
    <button type=button class='btn ghost' onclick='stopSpeaking()'>{ICONS['stop']}
     {_t('Stop voice', 'آواز روکیں')}</button>
    <button type=button class='btn ghost' onclick='enableNotify()'>{ICONS['bell']}
     {_t('Desktop notifications', 'ڈیسک ٹاپ اطلاعات')}</button></div>
    <div class='interim' id=interim role=status aria-live=polite></div>
    <p class='sub'>{_t('Voice commands: say "run task", "approve" or "clear". '
                        'High-risk steps always need your approval, even with auto-approve on.',
                        'آواز کے حکم: کہیں ”چلائیں“، ”منظوری“ یا ”صاف کریں“۔ اہم قدم ہمیشہ آپ کی منظوری مانگیں گے۔')}</p>
    <div class='suggest' id=suggest></div>
    <p class='shortcuts'><span><kbd>Ctrl</kbd>+<kbd>Enter</kbd> {_t('run', 'چلائیں')}</span>
    <span><kbd>Ctrl</kbd>+<kbd>M</kbd> {_t('microphone', 'مائیک')}</span>
    <span><kbd>Ctrl</kbd>+<kbd>K</kbd> {_t('focus task', 'کام خانہ')}</span>
    <span><kbd>Esc</kbd> {_t('stop voice', 'آواز روکیں')}</span></p></section>
    <section class='card'><h2><span class='ic'>{ICONS['bolt']}</span>
    {_t('One-click daily routines', 'ایک کلک روزانہ معمولات')}</h2>
    <p class='sub'>{_t('Morning report, job hunt, content pipeline, freelance ops — one click runs the whole preset.',
                        'صبح کی رپورٹ، نوکری تلاش، مواد پائپ لائن — ایک کلک سے پورا معمول چلے گا۔')}</p>
    <div class='routines'>{routines}</div></section>
    <section class='card'><h2><span class='ic'>{ICONS['upload']}</span>
    {_t('Give agents a file', 'ایجنٹوں کو فائل دیں')}</h2>
    <p class='sub'>{_t('Drag & drop or click — CSV, JSON, text, code or image. Agents analyze it locally, free.',
                        'فائل یہاں چھوڑیں یا کلک کریں — تجزیہ مقامی اور مفت ہوگا۔')}</p>
    <form id=upload-form method=post action=/upload enctype='multipart/form-data'>
    <div class='drop' id=drop>{ICONS['upload']}<br>
    {_t('Drop file here or click to choose (max 10 MB)', 'فائل یہاں چھوڑیں یا کلک کریں (زیادہ سے زیادہ 10 ایم بی)')}</div>
    <input type=file id=file-input name=file style='display:none'></form></section>
    {upload_card}
    <section class='card'><h2><span class='ic'>{ICONS['heart']}</span>
    {_t('Start from a template', 'تیار مثال سے شروع کریں')}</h2>
    <p class='sub'>{_t('One click fills the task — for clinic, shop, school, freelancer and pharmacy.',
                        'ایک کلک سے کام بھر جائے گا — کلینک، دکان، اسکول، فری لانسر اور فارمیسی کے لیے۔')}</p>
    <div class='templates'>{tpl}</div></section>
    {body}
    <section class='card'><h2><span class='ic'>{ICONS['history']}</span>
    {_t('Recent tasks', 'حالیہ کام')}</h2>
    <p class='sub'>{_t('Rerun any previous task in one click, or download its report.',
                        'کوئی بھی پچھلا کام ایک کلک سے دوبارہ چلائیں یا رپورٹ ڈاؤن لوڈ کریں۔')}</p>
    <div class='hist'>{history}</div></section>
    <footer>ForwardForge AI — {_t('free for common people and society. Your data stays on your PC.',
                                   'عام لوگوں اور معاشرے کے لیے مفت۔ آپ کا ڈیٹا آپ کے کمپیوٹر پر رہتا ہے۔')}
    <br>{_t('Created by', 'بنایا گیا از')} <b>Ahmad Faraz Khan</b>,
    {_t('Senior Full-Stack AI Engineer (Islamabad)', 'سینئر فل اسٹیک اے آئی انجینئر (اسلام آباد)')}
    · <a href=/about>{_t('About the creator', 'تخلیق کار کے بارے میں')}</a>
    · <a href='https://github.com/AhmadFarazKha'>GitHub @AhmadFarazKha</a></footer>
    </div>""")

ERRORS = {
    "invalid_email": "Please enter a valid email address.",
    "rate_limited": "Too many codes requested — wait 10 minutes and try again.",
    "expired": "Code expired — request a new one.",
    "wrong_code": "Wrong code — check and try again.",
    "too_many_attempts": "Too many wrong attempts — request a new code.",
    "no_code_requested": "Request a code first.",
}


def _save_upload(ff, content_type, raw):
    """Minimal multipart parser (stdlib): save file into workspace uploads,
    run local agent analysis, return info dict. Size-capped, name-sanitized."""
    import re as _re
    m = _re.search(r"boundary=([^;]+)", content_type or "")
    if not m:
        return {"filename": "-", "bytes": 0, "kind": "rejected",
                "summary": "No file received."}
    boundary = m.group(1).strip().strip('"').encode()
    filename, data = None, b""
    for part in raw.split(b"--" + boundary):
        if b'name="file"' in part:
            fm = _re.search(rb'filename="([^"]*)"', part)
            filename = fm.group(1).decode("utf-8", "replace") if fm else "upload"
            head, _, body = part.partition(b"\r\n\r\n")
            data = body[:-2] if body.endswith(b"\r\n") else body
            break
    if not filename:
        return {"filename": "-", "bytes": 0, "kind": "rejected",
                "summary": "No file received."}
    info = analyze_upload(filename, data)
    if info["kind"] != "rejected":
        dest_dir = ff.home / "uploads"; dest_dir.mkdir(parents=True, exist_ok=True)
        (dest_dir / info["filename"]).write_bytes(data)
        (dest_dir / (info["filename"] + ".analysis.json")).write_text(
            json.dumps(info, indent=2), encoding="utf-8")
    return info

def about_page(user=None):
    """Creator branding page — Ahmad Faraz Khan, the name behind ForwardForge."""
    return _page(f"""<div class='wrap'>{_topbar(user)}
    <section class='card' style='text-align:center;padding:34px 22px'>
    <img src='/icons/icon-192.png' alt='ForwardForge AI' width='96' height='96'
         style='border-radius:22px'>
    <h1>ForwardForge AI</h1>
    <p>{_t('A free Forward Deployed Engineer agent team for common people and society.',
           'عام لوگوں اور معاشرے کے لیے مفت ایجنٹ ٹیم۔')}</p>
    <h2>{_t('Created by Ahmad Faraz Khan', 'تخلیق کار: احمد فراز خان')}</h2>
    <p>{_t('Senior Full-Stack AI Engineer (Islamabad) — RAG and agentic AI, '
           'computer vision, LangGraph, MCP, FastAPI, Laravel, React. '
           '100+ public AI projects and proof-of-work releases.',
           'سینئر فل اسٹیک اے آئی انجینئر (اسلام آباد) — ایجنٹک اے آئی، کمپیوٹر وژن، '
           'اور سو سے زیادہ عوامی اے آئی پروجیکٹس۔')}</p>
    <p><a class='btn' href='https://github.com/AhmadFarazKha'>
    GitHub @AhmadFarazKha</a>
    <a class='btn ghost' href='/'>{_t('Open ForwardForge', 'فارورڈ فورج کھولیں')}</a></p>
    <p><small>{_t('Free forever on your PC and phone. Optional API boost '
                  'only if you choose it. Your data stays yours.',
                  'پی سی اور فون پر ہمیشہ مفت۔ آپ کا ڈیٹا آپ کا ہی رہتا ہے۔')}</small></p>
    </section></div>""", title="About — ForwardForge AI by Ahmad Faraz Khan")


def make_handler(ff, auth):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def _send(self, text, status=200, cookie=None, location=None,
                  ctype='text/html; charset=utf-8', download=None):
            b = text.encode() if text else b""
            self.send_response(status)
            if location: self.send_header("Location", location)
            if cookie: self.send_header("Set-Cookie", cookie)
            self.send_header("Content-Type", ctype)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            if ctype.startswith("application/json"):
                # APK/PWA launchers on other origins may read version/status
                self.send_header("Access-Control-Allow-Origin", "*")
            if download: self.send_header("Content-Disposition",
                f'attachment; filename="{download}"')
            self.send_header("Content-Length", str(len(b))); self.end_headers()
            if b: self.wfile.write(b)
        def _send_bytes(self, b, ctype, status=200, cache=None):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            if cache: self.send_header("Cache-Control", cache)
            self.send_header("Content-Length", str(len(b))); self.end_headers()
            self.wfile.write(b)
        def _user(self):
            c = SimpleCookie(self.headers.get("Cookie", ""))
            token = c["ff_session"].value if "ff_session" in c else None
            return auth.session_user(token), token
        def do_GET(self):
            path = urlparse(self.path).path
            user, token = self._user()
            if path == "/manifest.json":
                self._send(manifest_json(),
                           ctype="application/manifest+json; charset=utf-8")
            elif path == "/sw.js":
                self._send(SERVICE_WORKER_JS,
                           ctype="application/javascript; charset=utf-8")
            elif path.startswith("/icons/"):
                p = icon_path(path[len("/icons/"):])
                if p:
                    self._send_bytes(p.read_bytes(), "image/png",
                                     cache="public, max-age=604800")
                else:
                    self._send("Not found", 404)
            elif path == "/about":
                self._send(about_page(user))
            elif path == "/best":
                self._send(_best_page(ff, user))
            elif path == "/login":
                self._send(_render(ff, user) if user else login_page())
            elif path == "/logout":
                auth.logout(token)
                self._send("", 303, cookie=clear_cookie(), location="/")
            elif path == "/outbox":
                if self.client_address[0] not in ("127.0.0.1", "::1"):
                    # Demo OTP codes are credentials: loopback clients only.
                    self._send("Forbidden", 403)
                elif auth.smtp_configured():
                    self._send(_page(f"<div class='wrap'>{_topbar(user)}<div class='login'>"
                                     f"<p>{_t('Real email delivery is configured; codes go to inboxes, not here.')}</p>"
                                     f"<a href=/login>{_t('Back to login')}</a></div></div>"))
                else:
                    f = Path(auth.home) / "otp-outbox.txt"
                    text = f.read_text(encoding="utf-8") if f.exists() else "(empty — request a code first)"
                    self._send(_page(f"<div class='wrap'>{_topbar(user)}<div class='login'>"
                                     f"<div class='mark'>{ICONS['mail']}</div><h1>{_t('Demo outbox')}</h1>"
                                     f"<p><small>{_t('Local demo only — no email was sent.')}</small></p>"
                                     f"<pre style='text-align:left;white-space:pre-wrap'>{html.escape(text[-2000:])}</pre>"
                                     f"<a href=/login>{_t('Back to login')}</a></div></div>"))
            elif path == "/api/version":
                # No network unless the user explicitly asks ?check=1.
                q = parse_qs(urlparse(self.path).query)
                payload = version_payload(check=q.get("check", ["0"])[0] == "1")
                self._send(json.dumps(payload, ensure_ascii=False),
                           ctype="application/json; charset=utf-8")
            elif path == "/api/status":
                rid = parse_qs(urlparse(self.path).query).get("rid", [""])[0]
                try:
                    st = ff.status(rid)
                    payload = {"run_id": rid, "status": st["status"],
                               "tasks": [{"id": t["id"], "status": t["status"]}
                                         for t in st["tasks"]]}
                    self._send(json.dumps(payload), ctype="application/json")
                except Exception:
                    self._send(json.dumps({"error": "unknown run"}), 404,
                               ctype="application/json")
            elif path == "/export":
                q = parse_qs(urlparse(self.path).query)
                rid = q.get("rid", [""])[0]; fmt = q.get("format", ["md"])[0]
                try:
                    st = ff.status(rid)
                except Exception:
                    self._send("Unknown run", 404); return
                if fmt == "html":
                    self._send(report_html(st), ctype="text/html; charset=utf-8",
                               download=f"forwardforge-{rid}.html")
                else:
                    self._send(report_markdown(st), ctype="text/markdown; charset=utf-8",
                               download=f"forwardforge-{rid}.md")
            else:
                self._send(_render(ff, user))
        def do_POST(self):
            # CSRF defence for the guest-mode local app: a cross-site form
            # POST carries a foreign Origin/Referer and is refused.
            origin = self.headers.get("Origin") or self.headers.get("Referer") or ""
            if origin:
                host = urlparse(origin).netloc
                if host and host != self.headers.get("Host", ""):
                    self._send("Forbidden: cross-origin POST refused", 403)
                    return
            try:
                length = int(self.headers.get("Content-Length", 0))
            except ValueError:
                length = -1
            if length < 0 or length > MAX_UPLOAD_BYTES + 1024 * 1024:
                self._send("Request too large", 413)
                return
            raw = self.rfile.read(length)
            if self.path == "/upload":
                user, _ = self._user()
                info = _save_upload(ff, self.headers.get("Content-Type", ""), raw)
                self._send(_render(ff, user, upload_info=info)); return
            data = parse_qs(raw.decode())
            get = lambda k: data.get(k, [""])[0]
            user, _ = self._user()
            if self.path == "/memory":
                MemoryStore(ff.home).add_rule(get("rule"))
                self._send("", 303, location="/best")
            elif self.path == "/login/request":
                r = auth.request_otp(get("email"))
                if r["ok"]:
                    self._send(login_page("code", r["email"], r["mode"]))
                else:
                    self._send(login_page("email", error=ERRORS.get(r["error"], r["error"])))
            elif self.path == "/login/verify":
                r = auth.verify_otp(get("email"), get("code"))
                if r["ok"]:
                    self._send("", 303, cookie=session_cookie(r["token"]), location="/")
                else:
                    self._send(login_page("code", get("email"),
                                          "demo" if not auth.smtp_configured() else "email",
                                          ERRORS.get(r["error"], r["error"])))
            elif self.path == "/run":
                auto = get("auto_approve") == "1"
                rid, _ = ff.submit(get("task"))
                if auto:
                    ff.store.event(rid, "auto_approve_low_risk",
                                   "low/medium auto-approved; high-risk still gated: "
                                   + str(should_auto_approve("high", True)))
                ff.run(rid)  # high-risk steps always wait for human approval
                self._send(_render(ff, user, rid, auto_approve=auto))
            elif self.path == "/routine":
                preset = next((r for r in ROUTINES if r["id"] == get("routine")), None)
                if not preset:
                    self._send(_render(ff, user)); return
                rid, _ = ff.submit(preset["task"]); ff.run(rid)
                self._send(_render(ff, user, rid))
            elif self.path == "/rerun":
                old = ff.store.run(get("rid"))
                if not old:
                    self._send(_render(ff, user)); return
                rid, _ = ff.submit(old["task"]); ff.run(rid)
                self._send(_render(ff, user, rid))
            elif self.path == "/approve":
                rid = get("rid"); ff.approve_and_resume(rid)
                self._send(_render(ff, user, rid))
    return H

def serve(ff, port=8765):
    auth = Auth(ff.store.path, home=ff.home)
    mode = "real email via SMTP" if auth.smtp_configured() else "DEMO mode (local outbox, no email sent)"
    print(f"ForwardForge web UI: http://127.0.0.1:{port}  | login: email OTP, {mode}")
    HTTPServer(("127.0.0.1", port), make_handler(ff, auth)).serve_forever()
