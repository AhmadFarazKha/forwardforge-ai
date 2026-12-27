"""Email OTP login (stdlib only, no paid services).

Flow (like Muse / modern websites):
  1. User enters email  -> 6-digit OTP generated, stored HASHED in SQLite, 10-min expiry.
  2. Delivery: real email via SMTP if FORWARDFORGE_SMTP_* env vars are configured;
     otherwise DEMO MODE: code is written to a local outbox file + server console and
     clearly labelled demo — we never claim an email was sent when it was not.
  3. User enters OTP -> verified (max 5 attempts, rate-limited) -> session cookie
     (HttpOnly, SameSite=Lax, 30 days) saved by Chrome -> auto-login on return.
  4. Guest mode: the app works without login; login only personalises/saves identity.
"""
import hashlib, os, re, secrets, smtplib, sqlite3, ssl, threading, time
from email.message import EmailMessage
from pathlib import Path

OTP_TTL = 600            # 10 minutes
SESSION_TTL = 30 * 86400  # 30 days
MAX_ATTEMPTS = 5
MAX_REQUESTS_PER_WINDOW = 3
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def _hash(value: str, salt: str) -> str:
    return hashlib.sha256(f"{salt}:{value}".encode()).hexdigest()

class Auth:
    def __init__(self, db_path, home=None):
        self.home = Path(home) if home else Path(db_path).parent
        self.home.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(db_path), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        with self._lock:
            self.db.executescript("""
            CREATE TABLE IF NOT EXISTS users(email TEXT PRIMARY KEY, created REAL);
            CREATE TABLE IF NOT EXISTS otp_codes(email TEXT PRIMARY KEY, code_hash TEXT,
                salt TEXT, expires REAL, attempts INTEGER, created REAL, requests INTEGER);
            CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY, email TEXT,
                expires REAL, created REAL);
            """)
            self.db.commit()

    # ---------- OTP ----------
    def smtp_configured(self) -> bool:
        return bool(os.environ.get("FORWARDFORGE_SMTP_HOST"))

    def request_otp(self, email: str) -> dict:
        """Generate + deliver an OTP. Returns {ok, mode: 'email'|'demo', error?}."""
        email = (email or "").strip().lower()
        if not EMAIL_RE.match(email):
            return {"ok": False, "error": "invalid_email"}
        now = time.time()
        with self._lock:
            row = self.db.execute("SELECT * FROM otp_codes WHERE email=?", (email,)).fetchone()
            # Rate limit: max 3 code requests per 10-minute window.
            if row and now - row["created"] < OTP_TTL and row["requests"] >= MAX_REQUESTS_PER_WINDOW:
                return {"ok": False, "error": "rate_limited"}
            requests = (row["requests"] + 1) if (row and now - row["created"] < OTP_TTL) else 1
            code = f"{secrets.randbelow(1_000_000):06d}"
            salt = secrets.token_hex(16)
            self.db.execute(
                "INSERT OR REPLACE INTO otp_codes VALUES(?,?,?,?,?,?,?)",
                (email, _hash(code, salt), salt, now + OTP_TTL, 0, now, requests))
            self.db.commit()
        if self.smtp_configured():
            self._send_email(email, code)
            return {"ok": True, "mode": "email", "email": email}
        # Honest demo mode: no email service configured — local outbox only.
        outbox = self.home / "otp-outbox.txt"
        # Demo codes are credentials: owner-only file, never printed to logs.
        fd = os.open(outbox, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  DEMO OTP for {email}: {code} (expires in 10 min)\n")
        try:
            os.chmod(outbox, 0o600)
        except OSError:
            pass
        print("[ForwardForge DEMO MODE] OTP written to the local demo outbox "
              "(no SMTP configured). Code not printed to logs.")
        return {"ok": True, "mode": "demo", "email": email, "outbox": str(outbox)}

    def _send_email(self, email: str, code: str):
        msg = EmailMessage()
        msg["Subject"] = "Your ForwardForge AI login code"
        msg["From"] = os.environ.get("FORWARDFORGE_SMTP_FROM", "forwardforge@localhost")
        msg["To"] = email
        msg.set_content(
            f"Your ForwardForge AI login code is: {code}\n"
            "It expires in 10 minutes. If you did not request it, ignore this email.\n"
            f"آپ کا لاگ ان کوڈ: {code} — یہ 10 منٹ میں ختم ہو جائے گا۔")
        host = os.environ["FORWARDFORGE_SMTP_HOST"]
        port = int(os.environ.get("FORWARDFORGE_SMTP_PORT", "587"))
        with smtplib.SMTP(host, port, timeout=20) as s:
            if os.environ.get("FORWARDFORGE_SMTP_TLS", "1") == "1":
                s.starttls(context=ssl.create_default_context())
            user, pw = os.environ.get("FORWARDFORGE_SMTP_USER"), os.environ.get("FORWARDFORGE_SMTP_PASS")
            if user and pw:
                s.login(user, pw)
            s.send_message(msg)

    def verify_otp(self, email: str, code: str) -> dict:
        """Verify OTP; on success create a 30-day session. Returns {ok, token?, error?}."""
        email = (email or "").strip().lower()
        code = (code or "").strip()
        now = time.time()
        with self._lock:
            row = self.db.execute("SELECT * FROM otp_codes WHERE email=?", (email,)).fetchone()
            if not row:
                return {"ok": False, "error": "no_code_requested"}
            if now > row["expires"]:
                self.db.execute("DELETE FROM otp_codes WHERE email=?", (email,)); self.db.commit()
                return {"ok": False, "error": "expired"}
            if row["attempts"] >= MAX_ATTEMPTS:
                return {"ok": False, "error": "too_many_attempts"}
            if not secrets.compare_digest(_hash(code, row["salt"]), row["code_hash"]):
                self.db.execute("UPDATE otp_codes SET attempts=attempts+1 WHERE email=?", (email,))
                self.db.commit()
                left = MAX_ATTEMPTS - (row["attempts"] + 1)
                return {"ok": False, "error": "wrong_code", "attempts_left": max(left, 0)}
            self.db.execute("DELETE FROM otp_codes WHERE email=?", (email,))
            self.db.execute("INSERT OR IGNORE INTO users VALUES(?,?)", (email, now))
            token = secrets.token_urlsafe(32)
            self.db.execute("INSERT INTO sessions VALUES(?,?,?,?)",
                            (_hash(token, "session"), email, now + SESSION_TTL, now))
            self.db.commit()
            return {"ok": True, "token": token, "email": email}

    # ---------- Sessions ----------
    def session_user(self, token: str):
        """Email for a valid session token, else None (guest)."""
        if not token:
            return None
        with self._lock:
            row = self.db.execute("SELECT * FROM sessions WHERE token_hash=?",
                                  (_hash(token, "session"),)).fetchone()
            if not row:
                return None
            if time.time() > row["expires"]:
                self.db.execute("DELETE FROM sessions WHERE token_hash=?", (row["token_hash"],))
                self.db.commit()
                return None
            return row["email"]

    def logout(self, token: str):
        if token:
            with self._lock:
                self.db.execute("DELETE FROM sessions WHERE token_hash=?", (_hash(token, "session"),))
                self.db.commit()

def session_cookie(token: str) -> str:
    """Set-Cookie value: saved by Chrome for 30 days, auto-login on return.
    Set FORWARDFORGE_HTTPS=1 behind HTTPS so the cookie is Secure-only."""
    secure = "; Secure" if os.environ.get("FORWARDFORGE_HTTPS") == "1" else ""
    return (f"ff_session={token}; Path=/; Max-Age={SESSION_TTL}; "
            f"HttpOnly; SameSite=Lax{secure}")

def clear_cookie() -> str:
    return "ff_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"
