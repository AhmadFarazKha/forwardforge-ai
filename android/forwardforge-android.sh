#!/data/data/com.termux/files/usr/bin/bash
# ForwardForge AI — Android installer / runner / updater (Termux)
# Created by Ahmad Faraz Khan. Free forever, $0, offline-capable.
# اردو: یہ فائل آپ کے موبائل پر پورا ایجنٹ چلاتی ہے۔ اپڈیٹ صرف آپ کی منظوری سے۔
#
# Usage:  bash forwardforge-android.sh [install|run|update|status]
#   install  set up Python + app (bundled copy if present, else git clone)
#   run      start ForwardForge, open http://127.0.0.1:8765 in Chrome
#   update   check GitHub Releases; install ONLY after you type y
#   status   show installed version + update state
set -u

REPO="AhmadFarazKha/forwardforge-ai"
REPO_URL="https://github.com/${REPO}.git"
APP_DIR="${FORWARDFORGE_HOME:-$HOME/forwardforge-ai}"
PORT="${FORWARDFORGE_PORT:-8765}"
SCRIPT_DIR="$(cd "$(dirname "$0")" 2>/dev/null && pwd || echo "$HOME")"

say() { printf '%s\n' "$*"; }
ask() { # ask "question" -> returns 0 only on explicit y/yes
  printf '%s [y/N] ' "$1"; read -r ans || ans=""
  case "$ans" in y|Y|yes|YES) return 0;; *) return 1;; esac
}
in_termux() { [ -d /data/data/com.termux ] || [ -n "${TERMUX_VERSION:-}" ]; }

ensure_tools() {
  if command -v python3 >/dev/null 2>&1 || command -v python >/dev/null 2>&1; then
    PY="$(command -v python3 || command -v python)"; return 0
  fi
  if in_termux && command -v pkg >/dev/null 2>&1; then
    say "Installing Python + git (one time, free)… / پہلی بار انسٹال ہو رہا ہے…"
    pkg update -y && pkg install -y python git unzip curl || return 1
    PY="$(command -v python3 || command -v python)"
  else
    say "Python not found. Install Termux (F-Droid), then: pkg install python git"
    return 1
  fi
}

bundled_app() { # app copy shipped inside the zip next to this script
  for d in "$SCRIPT_DIR/app" "$SCRIPT_DIR/../app" "$SCRIPT_DIR"; do
    if [ -f "$d/start.py" ] && [ -d "$d/forwardforge" ]; then echo "$d"; return 0; fi
  done
  return 1
}

install_app() {
  ensure_tools || exit 1
  if [ -f "$APP_DIR/start.py" ]; then
    say "Already installed at $APP_DIR (version $(cat "$APP_DIR/VERSION" 2>/dev/null || echo '?'))"
    return 0
  fi
  src="$(bundled_app || true)"
  if [ -n "${src:-}" ]; then
    say "Installing bundled ForwardForge (works offline, no download)…"
    mkdir -p "$APP_DIR" && cp -r "$src"/. "$APP_DIR"/ || exit 1
  elif command -v git >/dev/null 2>&1; then
    say "Cloning from GitHub (needs internet)…"
    git clone --depth 1 "$REPO_URL" "$APP_DIR" || {
      say "Clone failed — repo may not be public yet. Use the zip's bundled app."
      exit 1; }
  else
    say "No bundled app and no git. Re-download ForwardForge-AI-Android.zip."
    exit 1
  fi
  say "Installed version $(cat "$APP_DIR/VERSION" 2>/dev/null || echo '?') at $APP_DIR"
  say "Next: bash forwardforge-android.sh run"
}

run_app() {
  [ -f "$APP_DIR/start.py" ] || install_app
  ensure_tools || exit 1
  say "Starting ForwardForge on http://127.0.0.1:$PORT"
  say "Chrome میں یہ پتہ کھولیں، پھر Install app دبائیں۔ Stop: Ctrl+C"
  ( sleep 2; command -v termux-open-url >/dev/null 2>&1 && \
      termux-open-url "http://127.0.0.1:$PORT" ) &
  cd "$APP_DIR" && FORWARDFORGE_FREE=1 exec "$PY" start.py serve --port "$PORT"
}

status_app() {
  if [ -f "$APP_DIR/VERSION" ]; then
    say "Installed: $(cat "$APP_DIR/VERSION")  at $APP_DIR"
  else
    say "Not installed yet. Run: bash forwardforge-android.sh install"
    return 0
  fi
  ensure_tools >/dev/null 2>&1 && \
    (cd "$APP_DIR" && "$PY" -m forwardforge.cli update-check) || \
    say "Update check needs Python + internet; offline is fine."
}

update_app() {
  [ -f "$APP_DIR/start.py" ] || { say "Install first."; exit 1; }
  ensure_tools || exit 1
  say "Checking GitHub Releases for ${REPO}…"
  (cd "$APP_DIR" && "$PY" -m forwardforge.cli update-check) || true
  # Path A: git checkout -> fast-forward only, after approval.
  if [ -d "$APP_DIR/.git" ] && command -v git >/dev/null 2>&1; then
    if ask "Download and apply the update now? / اپڈیٹ ابھی لگائیں؟"; then
      cd "$APP_DIR" && git pull --ff-only && \
        say "Updated to $(cat VERSION). Restart with: bash forwardforge-android.sh run"
    else
      say "Update postponed — nothing changed. / اپڈیٹ مؤخر، کچھ نہیں بدلا۔"
    fi
    return 0
  fi
  # Path B: bundled/zip install -> download release zip, after approval.
  if ! command -v curl >/dev/null 2>&1; then
    say "curl missing (pkg install curl) or download the new zip manually:"
    say "https://github.com/${REPO}/releases"
    return 0
  fi
  if ask "Download latest release zip and apply it? / نئی ریلیز ڈاؤن لوڈ کریں؟"; then
    tmp="$(mktemp -d)"
    if curl -fL "https://github.com/${REPO}/archive/refs/heads/main.zip" \
         -o "$tmp/ff.zip" && command -v unzip >/dev/null 2>&1; then
      unzip -q "$tmp/ff.zip" -d "$tmp" || exit 1
      inner="$(find "$tmp" -maxdepth 2 -name start.py | head -1)"
      [ -n "$inner" ] || { say "Zip layout unexpected; nothing changed."; exit 1; }
      cp -r "$(dirname "$inner")"/. "$APP_DIR"/ && \
        say "Updated to $(cat "$APP_DIR/VERSION"). Your data in .forwardforge is kept."
    else
      say "Download failed (offline or no public release yet). Nothing changed."
    fi
    rm -rf "$tmp"
  else
    say "Update postponed — nothing changed. / اپڈیٹ مؤخر، کچھ نہیں بدلا۔"
  fi
}

case "${1:-run}" in
  install) install_app ;;
  run)     run_app ;;
  update)  update_app ;;
  status)  status_app ;;
  *) say "Usage: bash forwardforge-android.sh [install|run|update|status]"; exit 2 ;;
esac
