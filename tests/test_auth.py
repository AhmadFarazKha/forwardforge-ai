import re, tempfile, time, unittest
from pathlib import Path
from forwardforge.auth import Auth, session_cookie, OTP_TTL, SESSION_TTL
from forwardforge.web import login_page, _render
from forwardforge.orchestrator import ForwardForge

class OtpLogin(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.auth = Auth(Path(self.td.name) / "ff.db", home=self.td.name)
    def tearDown(self): self.td.cleanup()
    def _code_from_outbox(self):
        text = (Path(self.td.name) / "otp-outbox.txt").read_text()
        return re.findall(r"DEMO OTP for \S+: (\d{6})", text)[-1]

    def test_demo_mode_honest_and_login_session(self):
        r = self.auth.request_otp("Ahmad@Example.com")
        self.assertTrue(r["ok"]); self.assertEqual(r["mode"], "demo")  # no SMTP in test
        code = self._code_from_outbox()
        # OTP is stored hashed, never plaintext
        row = self.auth.db.execute("SELECT code_hash FROM otp_codes").fetchone()
        self.assertNotIn(code, row["code_hash"])
        v = self.auth.verify_otp("ahmad@example.com", code)
        self.assertTrue(v["ok"])
        self.assertEqual(self.auth.session_user(v["token"]), "ahmad@example.com")
        cookie = session_cookie(v["token"])
        self.assertIn("HttpOnly", cookie); self.assertIn("SameSite=Lax", cookie)
        self.assertIn(f"Max-Age={SESSION_TTL}", cookie)  # saved in Chrome 30 days
        self.auth.logout(v["token"])
        self.assertIsNone(self.auth.session_user(v["token"]))

    def test_wrong_code_and_attempt_limit(self):
        self.auth.request_otp("a@b.com"); code = self._code_from_outbox()
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(5):
            self.assertFalse(self.auth.verify_otp("a@b.com", wrong)["ok"])
        self.assertEqual(self.auth.verify_otp("a@b.com", code)["error"], "too_many_attempts")

    def test_expired_code(self):
        self.auth.request_otp("a@b.com"); code = self._code_from_outbox()
        self.auth.db.execute("UPDATE otp_codes SET expires=?", (time.time() - 1,))
        self.auth.db.commit()
        self.assertEqual(self.auth.verify_otp("a@b.com", code)["error"], "expired")

    def test_rate_limit_and_invalid_email(self):
        self.assertEqual(self.auth.request_otp("not-an-email")["error"], "invalid_email")
        for _ in range(3):
            self.assertTrue(self.auth.request_otp("a@b.com")["ok"])
        self.assertEqual(self.auth.request_otp("a@b.com")["error"], "rate_limited")

    def test_session_expiry(self):
        self.auth.request_otp("a@b.com")
        v = self.auth.verify_otp("a@b.com", self._code_from_outbox())
        self.auth.db.execute("UPDATE sessions SET expires=?", (time.time() - 1,))
        self.auth.db.commit()
        self.assertIsNone(self.auth.session_user(v["token"]))

class GuestAndPages(unittest.TestCase):
    def test_guest_mode_and_login_page(self):
        with tempfile.TemporaryDirectory() as td:
            ff = ForwardForge(td)
            guest = _render(ff, user=None)
            self.assertIn("Guest mode", guest); self.assertIn("/login", guest)
            logged = _render(ff, user="ahmad@example.com")
            self.assertIn("ahmad@example.com", logged); self.assertIn("/logout", logged)
        page = login_page()
        self.assertIn("Send code", page); self.assertIn("کوڈ بھیجیں", page)
        demo = login_page("code", "a@b.com", "demo")
        self.assertIn("Demo mode", demo); self.assertIn("no email was sent", demo)

if __name__ == "__main__": unittest.main()
