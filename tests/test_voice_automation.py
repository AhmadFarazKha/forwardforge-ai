import json, tempfile, threading, unittest, urllib.request, urllib.parse
from http.server import HTTPServer
from pathlib import Path
from forwardforge.automation import (ROUTINES, analyze_upload, match_voice_command,
                                     report_html, report_markdown, sanitize_filename,
                                     should_auto_approve)
from forwardforge.auth import Auth
from forwardforge.orchestrator import ForwardForge
from forwardforge.web import _render, make_handler

class VoiceAndAutomationLogic(unittest.TestCase):
    def test_voice_commands_en_urdu(self):
        self.assertEqual(match_voice_command("Run task!"), "run")
        self.assertEqual(match_voice_command("approve"), "approve")
        self.assertEqual(match_voice_command("clear"), "clear")
        self.assertEqual(match_voice_command("چلائیں"), "run")
        self.assertEqual(match_voice_command("منظوری"), "approve")
        self.assertEqual(match_voice_command("صاف کریں"), "clear")
        self.assertIsNone(match_voice_command("build a clinic reminder tool"))

    def test_auto_approve_never_high_risk(self):
        self.assertTrue(should_auto_approve("low", True))
        self.assertTrue(should_auto_approve("medium", True))
        self.assertFalse(should_auto_approve("high", True))   # always human
        self.assertFalse(should_auto_approve("low", False))

    def test_upload_analysis_csv_json_text_and_sanitize(self):
        csv_info = analyze_upload("sales.csv", b"item,qty\ntea,3\nrice,5\n")
        self.assertEqual(csv_info["kind"], "csv")
        self.assertEqual(csv_info["details"]["rows"], 2)
        json_info = analyze_upload("data.json", b'{"name":"x","total":3}')
        self.assertIn("name", json_info["details"]["keys"])
        txt = analyze_upload("notes.txt", b"hello world\nsecond line")
        self.assertEqual(txt["details"]["words"], 4)
        self.assertEqual(sanitize_filename("../../etc/passwd"), "passwd")

    def test_reports_and_routines(self):
        self.assertGreaterEqual(len(ROUTINES), 3)
        status = {"run_id": "abc", "task": "Demo", "status": "completed",
                  "workspace": "/tmp/ws",
                  "tasks": [{"id": "t1", "agent": "Coder", "kind": "code",
                             "risk": "low", "status": "done", "output": "ok"}],
                  "messages": [{"sender": "Coder", "recipient": "team",
                                "kind": "handoff", "body": "done"}]}
        self.assertIn("# ForwardForge report", report_markdown(status))
        self.assertIn("<table>", report_html(status))

class VoiceAutomationUI(unittest.TestCase):
    def test_render_has_voice_automation_no_cdn(self):
        with tempfile.TemporaryDirectory() as td:
            ff = ForwardForge(td)
            rid, _ = ff.submit("Build a clinic appointment reminder tool")
            ff.run(rid)
            page = _render(ff, user=None, rid=rid)
            for needle in ["SpeechRecognition", "ur-PK", "en-US", "speechSynthesis",
                           "Read summary aloud", "خلاصہ سنائیں", "One-click daily routines",
                           "Morning report", "Drop file here", "Auto-approve low-risk",
                           "Recent tasks", "Rerun", "/export?rid=", "Notification",
                           "Ctrl", "pollStatus", "task-suggestions", "voice-lang"]:
                self.assertIn(needle, page, needle)
            self.assertNotIn("http://cdn", page); self.assertNotIn("https://cdn", page)
            self.assertNotIn("blur(", page)  # zero-blur rule preserved

class AutomationRoutes(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.ff = ForwardForge(self.td.name)
        auth = Auth(Path(self.td.name) / "ff.db", home=self.td.name)
        self.server = HTTPServer(("127.0.0.1", 0), make_handler(self.ff, auth))
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
    def tearDown(self):
        self.server.shutdown(); self.td.cleanup()
    def _get(self, path):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}") as r:
            return r.status, r.headers, r.read().decode()
    def _post(self, path, data, ctype="application/x-www-form-urlencoded"):
        body = data if isinstance(data, bytes) else urllib.parse.urlencode(data).encode()
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}",
                                     data=body, headers={"Content-Type": ctype})
        with urllib.request.urlopen(req) as r:
            return r.status, r.read().decode()

    def test_routine_status_export_rerun_upload(self):
        status, page = self._post("/routine", {"routine": "morning-report"})
        self.assertEqual(status, 200); self.assertIn("Morning report", page)
        rid = self.ff.store.latest_run()["id"]
        status, headers, payload = self._get(f"/api/status?rid={rid}")
        self.assertEqual(json.loads(payload)["run_id"], rid)
        status, headers, md = self._get(f"/export?rid={rid}&format=md")
        self.assertIn("attachment", headers.get("Content-Disposition", ""))
        self.assertIn("# ForwardForge report", md)
        status, headers, html_doc = self._get(f"/export?rid={rid}&format=html")
        self.assertIn("<table>", html_doc)
        before = len(self.ff.store.recent_runs(20))
        self._post("/rerun", {"rid": rid})
        self.assertEqual(len(self.ff.store.recent_runs(20)), before + 1)
        boundary = "----fftest"
        body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
                f"filename=\"sales.csv\"\r\nContent-Type: text/csv\r\n\r\n"
                f"item,qty\r\ntea,3\r\n--{boundary}--\r\n").encode()
        status, page = self._post("/upload", body,
                                  f"multipart/form-data; boundary={boundary}")
        self.assertEqual(status, 200)
        self.assertIn("agent analysis", page); self.assertIn("sales.csv", page)
        self.assertTrue((Path(self.td.name) / "uploads" / "sales.csv").exists())

    def test_auto_approve_toggle_still_gates_high_risk(self):
        status, page = self._post("/run", {"task": "Build a clinic appointment reminder tool",
                                           "auto_approve": "1"})
        self.assertEqual(status, 200)
        run = self.ff.store.latest_run()
        self.assertEqual(run["status"], "awaiting_approval")  # deploy still gated
        self.assertIn("Approve deploy", page)

if __name__ == "__main__":
    unittest.main()
