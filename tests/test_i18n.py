"""Four-language interface: English | Urdu | Arabic | Chinese.

One language at a time, selector at the top, RTL for Urdu/Arabic,
voice follows the selection, no mixed primary labels.
"""
import ast
import re
import tempfile
import threading
import unittest
import urllib.request
from http.server import HTTPServer
from pathlib import Path

from forwardforge.automation import match_voice_command
from forwardforge.auth import Auth
from forwardforge.i18n import (LANGUAGES, ROUTINE_STRINGS, STRINGS,
                               TEMPLATE_STRINGS, all_variants, translate)
from forwardforge.orchestrator import ForwardForge
from forwardforge.web import _best_page, _render, about_page, login_page, make_handler

ROOT = Path(__file__).resolve().parent.parent


class LanguageTable(unittest.TestCase):
    def test_four_languages_direction_and_voice(self):
        self.assertEqual(list(LANGUAGES), ["en", "ur", "ar", "zh"])
        self.assertEqual(LANGUAGES["ur"]["dir"], "rtl")
        self.assertEqual(LANGUAGES["ar"]["dir"], "rtl")
        self.assertEqual(LANGUAGES["en"]["dir"], "ltr")
        self.assertEqual(LANGUAGES["zh"]["dir"], "ltr")
        self.assertEqual([LANGUAGES[c]["voice"] for c in LANGUAGES],
                         ["en-US", "ur-PK", "ar-SA", "zh-CN"])

    def test_every_string_translated_all_languages(self):
        for en, entry in STRINGS.items():
            for lang in ("ur", "ar", "zh"):
                self.assertTrue(entry.get(lang), f"{en!r} missing {lang}")
            variants = all_variants(en)
            self.assertEqual(set(variants), {"en", "ur", "ar", "zh"})
        # no UI string in web.py may lack a translation entry
        tree = ast.parse((ROOT / "forwardforge" / "web.py").read_text())
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call)
                    and getattr(node.func, "id", None) in ("_t", "_ph")
                    and node.args):
                try:
                    en = ast.literal_eval(node.args[0])
                except Exception:
                    continue
                self.assertIn(en, STRINGS, f"untranslated UI string: {en!r}")

    def test_translate_never_mixes(self):
        self.assertEqual(translate("Assign task", "ar"), "كلّف بالمهمة")
        self.assertEqual(translate("Assign task", "zh"), "分配任务")
        self.assertEqual(translate("Assign task", "ur"), "کام دیں")
        self.assertEqual(translate("Assign task", "en"), "Assign task")

    def test_templates_and_routines_all_languages(self):
        for group in (TEMPLATE_STRINGS, ROUTINE_STRINGS):
            for key, parts in group.items():
                for part, variants in parts.items():
                    self.assertEqual(set(variants), {"en", "ur", "ar", "zh"},
                                     f"{key}.{part}")
                    self.assertTrue(all(variants.values()))


class RenderedPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ff = ForwardForge(tempfile.mkdtemp())
        rid, _ = cls.ff.submit("Build a clinic appointment reminder tool")
        cls.ff.run(rid)
        cls.pages = {
            "home": _render(cls.ff),
            "run": _render(cls.ff, rid=rid),
            "login": login_page(),
            "login_code": login_page("code", "a@b.com", "demo",
                                     error="Wrong code — check and try again."),
            "about": about_page(),
            "best": _best_page(cls.ff, None),
        }

    def test_selector_at_top_all_pages(self):
        for name, page in self.pages.items():
            for code, label in [("en", "English"), ("ur", "اردو"),
                                ("ar", "العربية"), ("zh", "中文")]:
                self.assertIn(f"data-lang='{code}'", page, name)
                self.assertIn(f"setLang('{code}')", page, name)
                self.assertIn(f">{label}</button>", page, name)
            # selector lives in the topbar, before page content
            self.assertLess(page.index("class='lang'"),
                            page.index("<section class='hero'>")
                            if "<section class='hero'>" in page
                            else len(page), name)

    def test_each_language_renders_variants(self):
        home = self.pages["home"]
        for lang in ("en", "ur", "ar", "zh"):
            self.assertGreater(home.count(f"data-{lang}="), 30, lang)
        # spot-check real Arabic / Chinese copy, not English fallback
        self.assertIn("كلّف فريقك بمهمة", home)
        self.assertIn("给你的团队一项任务", home)
        self.assertIn("تسجيل الدخول", self.pages["login"])
        self.assertIn("发送验证码", self.pages["login"])
        self.assertIn("关于创作者", self.pages["home"])

    def test_no_mixed_primary_labels(self):
        for name, page in self.pages.items():
            for bad in ("Guest mode /", "Send code /", "Urdu + English",
                        "اردو + انگریزی", "Update / اپڈیٹ", "Install / انسٹال",
                        "data--"):
                self.assertNotIn(bad, page, f"{name}: {bad}")

    def test_rtl_and_voice_follow_selection_in_js(self):
        home = self.pages["home"]
        self.assertIn("ur:{dir:'rtl',voice:'ur-PK'}", home)
        self.assertIn("ar:{dir:'rtl',voice:'ar-SA'}", home)
        self.assertIn("zh:{dir:'ltr',voice:'zh-CN'}", home)
        self.assertIn("document.documentElement.dir=LANGS[l].dir", home)
        self.assertIn("recog.lang=LANGS[curLang()].voice", home)
        self.assertIn("localStorage.setItem('ff-lang',l)", home)
        for locale in ("en-US", "ur-PK", "ar-SA", "zh-CN"):
            self.assertIn(f"value='{locale}'", home)

    def test_voice_commands_arabic_chinese(self):
        self.assertEqual(match_voice_command("ابدأ"), "run")
        self.assertEqual(match_voice_command("وافق"), "approve")
        self.assertEqual(match_voice_command("امسح"), "clear")
        self.assertEqual(match_voice_command("开始"), "run")
        self.assertEqual(match_voice_command("批准"), "approve")
        self.assertEqual(match_voice_command("清除。"), "clear")


class LiveSmoke(unittest.TestCase):
    def test_http_home_login_about_best(self):
        ff = ForwardForge(tempfile.mkdtemp())
        auth = Auth(ff.store.path, home=ff.home)
        srv = HTTPServer(("127.0.0.1", 0), make_handler(ff, auth))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        try:
            for path in ("/", "/login", "/about", "/best"):
                with urllib.request.urlopen(base + path, timeout=5) as r:
                    body = r.read().decode()
                self.assertEqual(r.status, 200, path)
                self.assertIn("العربية", body, path)
                self.assertIn("中文", body, path)
        finally:
            srv.shutdown()


if __name__ == "__main__":
    unittest.main()
