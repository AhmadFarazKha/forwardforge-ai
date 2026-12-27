"""Version + update checker + PWA update flow (mocked HTTP, no network)."""
import io
import json
import unittest
import urllib.error

from forwardforge import __version__
from forwardforge.pwa import PWA_BODY, SERVICE_WORKER_JS, VERSION
from forwardforge.updates import (check_for_update, current_version,
                                  is_newer, parse_version, version_payload)


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def opener_returning(payload):
    def _open(req, timeout=None):
        return FakeResp(json.dumps(payload).encode())
    return _open


def opener_raising(exc):
    def _open(req, timeout=None):
        raise exc
    return _open


class TestVersion(unittest.TestCase):
    def test_version_file_matches_package(self):
        self.assertEqual(current_version(), __version__)
        self.assertEqual(VERSION, __version__)
        self.assertIsNotNone(parse_version(current_version()))

    def test_parse_and_compare(self):
        self.assertEqual(parse_version("v1.2.3"), (1, 2, 3))
        self.assertEqual(parse_version("1.2"), (1, 2, 0))
        self.assertIsNone(parse_version("banana"))
        self.assertTrue(is_newer("1.2.0", "1.1.9"))
        self.assertFalse(is_newer("1.1.0", "1.1.0"))
        self.assertFalse(is_newer("x", "1.1.0"))

    def test_no_network_unless_asked(self):
        def boom(req, timeout=None):
            raise AssertionError("must not touch network")
        p = version_payload(check=False, opener=boom)
        self.assertEqual(p["status"], "not_checked")
        self.assertFalse(p["auto_install"])


class TestUpdateCheck(unittest.TestCase):
    def test_update_available_never_auto_installs(self):
        r = check_for_update(opener=opener_returning({
            "tag_name": "v99.0.0", "html_url": "https://example.test/r",
            "assets": [{"name": "ForwardForge-AI-Android.zip",
                        "browser_download_url": "https://example.test/z"}]}))
        self.assertEqual(r["status"], "update_available")
        self.assertEqual(r["latest"], "99.0.0")
        self.assertFalse(r["auto_install"])
        self.assertEqual(r["assets"][0]["name"],
                         "ForwardForge-AI-Android.zip")

    def test_up_to_date(self):
        r = check_for_update(opener=opener_returning(
            {"tag_name": "v" + current_version(), "assets": []}))
        self.assertEqual(r["status"], "up_to_date")

    def test_no_release_yet_404(self):
        err = urllib.error.HTTPError("u", 404, "nf", {}, None)
        r = check_for_update(opener=opener_raising(err))
        self.assertEqual(r["status"], "no_release_yet")
        self.assertIsNone(r["latest"])

    def test_offline(self):
        r = check_for_update(opener=opener_raising(
            urllib.error.URLError("down")))
        self.assertEqual(r["status"], "offline")

    def test_bad_tag_is_error_not_crash(self):
        r = check_for_update(opener=opener_returning({"tag_name": "soon"}))
        self.assertEqual(r["status"], "error")


class TestPwaUpdateFlow(unittest.TestCase):
    def test_cache_is_versioned(self):
        self.assertIn(f"const VERSION = '{__version__}'", SERVICE_WORKER_JS)
        self.assertIn("'forwardforge-shell-v' + VERSION", SERVICE_WORKER_JS)
        self.assertIn("SKIP_WAITING", SERVICE_WORKER_JS)
        # install must NOT force-activate: user approves via banner
        install = SERVICE_WORKER_JS.split("addEventListener('message'")[0]
        self.assertNotIn(".then(() => self.skipWaiting())", install)

    def test_update_banner_en_urdu(self):
        self.assertIn("Update available", PWA_BODY)
        self.assertIn("نئی اپڈیٹ", PWA_BODY)
        self.assertIn("ff-update-btn", PWA_BODY)
        self.assertIn("controllerchange", PWA_BODY)

    def test_api_never_cached(self):
        self.assertIn("'/api/'", SERVICE_WORKER_JS)


if __name__ == "__main__":
    unittest.main()


class TestDesktopUpdateRollback(unittest.TestCase):
    def test_manifest_covers_every_surface(self):
        from forwardforge.updates import update_manifest
        m = update_manifest()
        for ch in ("pwa_browser", "android_termux", "android_apk",
                   "desktop", "website_pages"):
            self.assertIn(ch, m["channels"])
        self.assertFalse(m["auto_install"])
        self.assertTrue(m["approval_required"])

    def test_backup_and_rollback_keeps_user_data(self):
        import tempfile
        from pathlib import Path
        from forwardforge.updates import backup_install, rollback
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "forwardforge-ai"
            (root / "forwardforge").mkdir(parents=True)
            (root / ".forwardforge").mkdir()
            (root / "VERSION").write_text("1.1.0\n")
            (root / "forwardforge" / "x.py").write_text("old")
            (root / ".forwardforge" / "data.db").write_text("mine")
            b = backup_install(root)
            (root / "forwardforge" / "x.py").write_text("broken-new")
            r = rollback(root, b)
            self.assertTrue(r["ok"])
            self.assertEqual((root / "forwardforge" / "x.py").read_text(),
                             "old")
            self.assertEqual((root / ".forwardforge" / "data.db").read_text(),
                             "mine")

    def test_apply_without_approval_changes_nothing(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        import forwardforge.updates as u
        fake = {"status": "update_available", "current": "1.1.0",
                "latest": "9.9.9", "message": "Update 9.9.9 is available."}
        with tempfile.TemporaryDirectory() as td, \
                patch.object(u, "check_for_update", return_value=fake):
            root = Path(td) / "forwardforge-ai"; root.mkdir()
            (root / "VERSION").write_text("1.1.0\n")
            r = u.apply_update(root, approve=False)
            self.assertFalse(r["applied"])
            self.assertEqual((root / "VERSION").read_text(), "1.1.0\n")
            self.assertEqual(list(Path(td).glob("*-backup-*.zip")), [])
