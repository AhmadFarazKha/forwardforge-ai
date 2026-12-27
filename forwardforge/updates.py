"""Version + update checker — honest, approval-first, free-mode safe.

ForwardForge checks GitHub Releases (AhmadFarazKha/forwardforge-ai) only
when the user asks (``/api/version?check=1`` or CLI ``update-check``).
Free mode never phones home silently, and an update is NEVER installed
without the user's explicit approval — the checker only reports.
States: ``update_available`` / ``up_to_date`` / ``no_release_yet`` /
``offline`` / ``error``. The repo is not public yet, so ``no_release_yet``
and ``offline`` are normal, honest answers today.
"""
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

REPO = "AhmadFarazKha/forwardforge-ai"
RELEASES_API = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_PAGE = f"https://github.com/{REPO}/releases"
_VERSION_FILE = Path(__file__).resolve().parent.parent / "VERSION"


def current_version() -> str:
    try:
        v = _VERSION_FILE.read_text(encoding="utf-8").strip()
        if parse_version(v):
            return v
    except OSError:
        pass
    from . import __version__
    return __version__


def parse_version(v):
    """'v1.2.3' / '1.2' -> (1, 2, 3); None if unparseable."""
    if not isinstance(v, str):
        return None
    m = re.fullmatch(r"v?(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:[-+].*)?",
                     v.strip())
    if not m:
        return None
    return tuple(int(g or 0) for g in m.groups())


def is_newer(latest: str, current: str) -> bool:
    a, b = parse_version(latest), parse_version(current)
    return bool(a and b and a > b)


def check_for_update(opener=None, timeout=6) -> dict:
    """Ask GitHub for the latest release. Report only; never install."""
    cur = current_version()
    base = {"current": cur, "repo": REPO, "releases_page": RELEASES_PAGE,
            "auto_install": False,
            "note": "Update installs only after your approval. "
                    "اپڈیٹ صرف آپ کی منظوری سے لگے گی۔"}
    req = urllib.request.Request(
        RELEASES_API,
        headers={"Accept": "application/vnd.github+json",
                 "User-Agent": f"ForwardForge/{cur}"})
    open_fn = opener or urllib.request.urlopen
    try:
        with open_fn(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {**base, "status": "no_release_yet", "latest": None,
                    "message": "No public release yet — you have the "
                               "latest build. ابھی کوئی عوامی ریلیز نہیں۔"}
        return {**base, "status": "error", "latest": None,
                "message": f"GitHub answered HTTP {e.code}; try later."}
    except (urllib.error.URLError, OSError, TimeoutError):
        return {**base, "status": "offline", "latest": None,
                "message": "Offline — cannot check right now. "
                           "آف لائن ہیں، ابھی جانچ ممکن نہیں۔"}
    except (ValueError, UnicodeDecodeError):
        return {**base, "status": "error", "latest": None,
                "message": "Unexpected reply from GitHub; try later."}
    tag = str(data.get("tag_name") or "").strip()
    if not parse_version(tag):
        return {**base, "status": "error", "latest": tag or None,
                "message": "Latest release has no readable version tag."}
    latest = tag.lstrip("v")
    assets = [{"name": a.get("name"),
               "url": a.get("browser_download_url")}
              for a in data.get("assets", []) if isinstance(a, dict)]
    if is_newer(latest, cur):
        return {**base, "status": "update_available", "latest": latest,
                "release_url": data.get("html_url") or RELEASES_PAGE,
                "assets": assets,
                "message": f"Update {latest} is available. "
                           f"نئی اپڈیٹ {latest} موجود ہے۔"}
    return {**base, "status": "up_to_date", "latest": latest,
            "release_url": data.get("html_url") or RELEASES_PAGE,
            "assets": assets,
            "message": "You are on the latest version. "
                       "آپ تازہ ترین ورژن پر ہیں۔"}


def version_payload(check: bool = False, opener=None) -> dict:
    """For /api/version. No network at all unless check=True."""
    if not check:
        return {"current": current_version(), "repo": REPO,
                "status": "not_checked", "auto_install": False,
                "releases_page": RELEASES_PAGE,
                "message": "Add ?check=1 to ask GitHub for updates. "
                           "Free mode never checks silently."}
    return check_for_update(opener=opener)


# ---------- one-click approved update + rollback (desktop & phone) ----------
# Every surface uses the same flow: check -> banner/prompt -> user approves
# -> backup current code -> apply -> restart. Rollback restores the backup.
# User data (.forwardforge/) is never touched by update or rollback.
import shutil
import subprocess
import time
import zipfile

_SKIP_DIRS = {".forwardforge", ".git", "__pycache__", "outputs", "node_modules"}
# Never copy credentials/user data into a backup or accept them from an update.
_SKIP_FILES = {".env", "otp-outbox.txt"}
_SKIP_SUFFIXES = (".db", ".sqlite", ".sqlite3", ".key", ".pem")

def _skip_rel(rel) -> bool:
    parts = Path(rel).parts
    return bool(_SKIP_DIRS & set(parts)) or Path(rel).name in _SKIP_FILES \
        or Path(rel).name.startswith(".env.") and Path(rel).name != ".env.example" \
        or str(rel).lower().endswith(_SKIP_SUFFIXES)

def _safe_extract(z, root, prefix=""):
    """Extract zip entries under root only: no ../, absolute, symlink or
    credential files (zip-slip defence). Returns extracted relative paths."""
    from .safety import safe_join
    done = []
    for info in z.infolist():
        name = info.filename
        if prefix:
            if not name.startswith(prefix + "/"):
                continue
            rel = name[len(prefix) + 1:]
        else:
            rel = name
        if not rel or rel.endswith("/"):
            continue
        if Path(rel).is_absolute() or ".." in Path(rel).parts:
            raise ValueError(f"unsafe path in archive: {name}")
        if (info.external_attr >> 16) & 0o170000 == 0o120000:
            raise ValueError(f"symlink in archive refused: {name}")
        if _skip_rel(rel):
            continue
        target = safe_join(root, rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(z.read(info))
        done.append(rel)
    return done


def update_manifest() -> dict:
    """Version manifest every surface can read (PWA, APK, desktop)."""
    return {
        "name": "ForwardForge AI",
        "version": current_version(),
        "repo": REPO,
        "releases_page": RELEASES_PAGE,
        "check_url": f"https://api.github.com/repos/{REPO}/releases/latest",
        "channels": {
            "pwa_browser": "Service-worker banner 'Update available / "
                           "نئی اپڈیٹ'; tap to reload. Cache is versioned.",
            "android_termux": "bash forwardforge-android.sh update "
                              "(asks y before applying)",
            "android_apk": "Install newer APK over old; wrapper loads the "
                           "server UI so the PWA banner also applies.",
            "desktop": "python -m forwardforge.cli update "
                       "(backup first, approval prompt, rollback kept)",
            "website_pages": "GitHub Pages redeploys on release; visitors "
                             "get the service-worker update banner.",
        },
        "auto_install": False,
        "approval_required": True,
        "rollback": "Previous code backup kept next to the install; "
                    "restore with: python -m forwardforge.cli rollback",
    }


def backup_install(root) -> Path:
    """Zip current code (not user data) beside the install. Returns path."""
    root = Path(root)
    dest = root.parent / f"{root.name}-backup-{current_version()}-" \
                         f"{time.strftime('%Y%m%d%H%M%S')}.zip"
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(root.rglob("*")):
            if p.is_file() and not p.is_symlink() \
                    and not _skip_rel(p.relative_to(root)):
                z.write(p, p.relative_to(root))
    return dest


def latest_backup(root):
    root = Path(root)
    cands = sorted(root.parent.glob(f"{root.name}-backup-*.zip"))
    return cands[-1] if cands else None


def rollback(root, backup=None) -> dict:
    """Restore code from backup zip. User data untouched."""
    root = Path(root)
    backup = Path(backup) if backup else latest_backup(root)
    if not backup or not backup.is_file():
        return {"ok": False, "message": "No backup found to roll back to."}
    try:
        with zipfile.ZipFile(backup) as z:
            _safe_extract(z, root)
    except (ValueError, PermissionError) as e:
        return {"ok": False, "message": f"Unsafe backup refused: {e}"}
    return {"ok": True, "backup": str(backup),
            "message": f"Rolled back from {backup.name}. Restart ForwardForge. "
                       "پچھلا ورژن بحال ہو گیا۔"}


def apply_update(root, approve=False, runner=subprocess.run) -> dict:
    """One-click update AFTER approval. Without approve=True: plan only."""
    root = Path(root)
    check = check_for_update()
    if check["status"] != "update_available":
        return {"ok": False, "applied": False, **check}
    if not approve:
        return {"ok": True, "applied": False, **check,
                "message": check["message"] + " Re-run with approval to apply."}
    backup = backup_install(root)
    if (root / ".git").is_dir():
        r = runner(["git", "-C", str(root), "pull", "--ff-only"],
                   capture_output=True, text=True)
        if r.returncode != 0:
            rb = rollback(root, backup)
            return {"ok": False, "applied": False, "backup": str(backup),
                    "message": "git pull failed; rolled back. " + rb["message"]}
    else:
        url = f"https://github.com/{REPO}/archive/refs/heads/main.zip"
        tmp = root.parent / ".ff-update.zip"
        try:
            with urllib.request.urlopen(url, timeout=60) as resp, \
                    open(tmp, "wb") as f:
                shutil.copyfileobj(resp, f)
            with zipfile.ZipFile(tmp) as z:
                inner = next(n.split("/")[0] for n in z.namelist()
                             if n.endswith("start.py"))
                _safe_extract(z, root, prefix=inner)
        except Exception as e:  # offline / no release / bad zip -> rollback
            rb = rollback(root, backup)
            return {"ok": False, "applied": False, "backup": str(backup),
                    "message": f"Update failed ({e}); rolled back. "
                               + rb["message"]}
        finally:
            tmp.unlink(missing_ok=True)
    return {"ok": True, "applied": True, "backup": str(backup),
            "from": check["current"], "to": check["latest"],
            "message": f"Updated {check['current']} -> {check['latest']}. "
                       f"Backup kept at {backup.name} for rollback. "
                       "اپڈیٹ لگ گئی، پچھلا ورژن محفوظ ہے۔"}
