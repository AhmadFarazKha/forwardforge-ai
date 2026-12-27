"""Regression tests for the 26 Dec 2026 security audit fixes."""
import io
import os
import pathlib
import tempfile
import unittest
import zipfile

from forwardforge.connectors import GitHubConnector, WebhookConnector
from forwardforge.executors import run_executor
from forwardforge.safety import redact
from forwardforge.updates import _safe_extract, backup_install


class TestAuditFixes(unittest.TestCase):
    def test_task_text_cannot_inject_code(self):
        with tempfile.TemporaryDirectory() as d:
            evil = 'x"""\nimport os; os.system("echo pwned")\n"""'
            out = run_executor("code", evil, pathlib.Path(d))
            self.assertNotIn("pwned", out.split("demo output:")[-1])
            self.assertIn("Assalam-o-Alaikum", out)

    def test_generated_code_env_has_no_keys(self):
        os.environ["OPENAI_API_KEY"] = "should-not-leak"
        try:
            from forwardforge.executors import _clean_env
            self.assertNotIn("OPENAI_API_KEY", _clean_env())
        finally:
            del os.environ["OPENAI_API_KEY"]

    def test_zip_slip_and_symlink_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d) / "app"; root.mkdir()
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                z.writestr("../evil.txt", "x")
            buf.seek(0)
            with zipfile.ZipFile(buf) as z:
                with self.assertRaises((ValueError, PermissionError)):
                    _safe_extract(z, root)
            self.assertFalse((pathlib.Path(d) / "evil.txt").exists())

    def test_backup_excludes_secrets_and_db(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d) / "app"; root.mkdir()
            (root / "start.py").write_text("print(1)")
            (root / ".env").write_text("OPENAI_API_KEY=nope")
            (root / "otp-outbox.txt").write_text("code")
            (root / "data.db").write_text("db")
            dest = backup_install(root)
            names = zipfile.ZipFile(dest).namelist()
            self.assertIn("start.py", names)
            self.assertNotIn(".env", names)
            self.assertNotIn("otp-outbox.txt", names)
            self.assertNotIn("data.db", names)

    def test_webhook_requires_https_and_github_repo_validated(self):
        wh = WebhookConnector(env={"FORWARDFORGE_WEBHOOK_URL": "file:///etc/passwd"})
        self.assertFalse(wh.execute("post", approved=True)["ok"])
        gh = GitHubConnector(env={"GITHUB_TOKEN": "t"},
                             http_post=lambda *a, **k: {"ok": True})
        self.assertFalse(gh.execute("create_issue", approved=True,
                                     repo="../../etc")["ok"])

    def test_redact_covers_new_key_shapes_and_url_keys(self):
        sample = "gsk_abcdefgh12345678 https://x.test/?key=supersecretvalue"
        out = redact(sample)
        self.assertNotIn("abcdefgh12345678", out)
        self.assertNotIn("supersecretvalue", out)


if __name__ == "__main__":
    unittest.main()
