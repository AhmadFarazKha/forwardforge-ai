"""PWA/mobile/fame packaging tests: manifest, SW, icons, routes, branding."""
import json
import threading
import urllib.request
from http.server import HTTPServer

from forwardforge.orchestrator import ForwardForge
from forwardforge.pwa import (ICON_SIZES, MANIFEST, PWA_BODY, PWA_HEAD,
                              SERVICE_WORKER_JS, icon_path, manifest_json)
from forwardforge.web import about_page, make_handler
from forwardforge.auth import Auth


def test_manifest_installable():
    m = json.loads(manifest_json())
    assert m["display"] == "standalone"
    assert m["start_url"] and m["theme_color"] == "#7c3aed"
    sizes = {i["sizes"] for i in m["icons"]}
    assert "192x192" in sizes and "512x512" in sizes
    assert any(i.get("purpose") == "maskable" for i in m["icons"])
    assert "Ahmad Faraz Khan" in m["description"]


def test_icons_exist_and_are_png():
    for s in ICON_SIZES:
        p = icon_path(f"icon-{s}.png")
        assert p is not None, s
        assert p.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert icon_path("icon-maskable-512.png") is not None
    assert icon_path("../web.py") is None  # path escape blocked


def test_service_worker_offline_shell_never_caches_tasks():
    assert "forwardforge-shell" in SERVICE_WORKER_JS
    for guarded in ("/run", "/login", "/api/status"):
        assert guarded in SERVICE_WORKER_JS


def test_install_prompt_and_ios_hint():
    assert "beforeinstallprompt" in PWA_BODY
    assert "Add to Home Screen" in PWA_BODY  # iPhone honest manual route
    assert "serviceWorker" in PWA_BODY
    assert "apple-mobile-web-app-capable" in PWA_HEAD
    assert "manifest" in PWA_HEAD


def test_about_page_creator_branding():
    page = about_page()
    assert "Ahmad Faraz Khan" in page
    assert "github.com/AhmadFarazKha" in page
    assert "/manifest.json" in page  # PWA head on every page


def test_pwa_routes_live(tmp_path):
    ff = ForwardForge(home=str(tmp_path))
    auth = Auth(ff.store.path, home=ff.home)
    srv = HTTPServer(("127.0.0.1", 0), make_handler(ff, auth))
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        def get(path):
            with urllib.request.urlopen(
                    f"http://127.0.0.1:{port}{path}", timeout=5) as r:
                return r.status, r.headers.get_content_type(), r.read()
        status, ctype, body = get("/manifest.json")
        assert status == 200 and "manifest" in ctype
        assert json.loads(body)["short_name"] == "ForwardForge"
        status, ctype, body = get("/sw.js")
        assert status == 200 and b"forwardforge-shell" in body
        status, ctype, body = get("/icons/icon-192.png")
        assert status == 200 and ctype == "image/png"
        assert body[:8] == b"\x89PNG\r\n\x1a\n"
        status, _, body = get("/about")
        assert status == 200 and b"Ahmad Faraz Khan" in body
        status, _, body = get("/")
        assert status == 200 and b"/manifest.json" in body
        assert b"ff-install" in body  # install banner present
        assert "Ahmad Faraz Khan".encode() in body  # footer branding
    finally:
        srv.shutdown()
