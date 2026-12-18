# =============================================================================
# HYDRA-UMC SUITE - tests/verify_app_updates.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The part "Android apps" of the Updates screen against a simulated server (a small HTTP server on this machine, no network):
#   - the answer read defensively, the sentences of every refusal, the eight languages
#   - the APK sent whole with its length, what the server then holds, taking an uploaded one away
#   - a refusal, the proof of a recent sign-in the server asks for, a server that has it switched off, listen-only mode
# Run headless: QT_QPA_PLATFORM=offscreen.
# =============================================================================
import asyncio
import json
import os
import re
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, ".")
sys.path.insert(0, str(Path(__file__).resolve().parent))

from steady_qasync_loop import SteadyLoop
import maintenance_checks
import manifest_flash_checks
import operator_pin_checks
from PySide6.QtGui import QGuiApplication

import qt_suite as qs
from hydra_suite import access
from hydra_suite.app import SuiteController
from hydra_suite.i18n import _
from hydra_suite.models import ServerInfo
from hydra_suite.net.client import HydraConnection
from hydra_suite.panel_logic import app_updates as au

failures = 0


def check(label, actual, expected):
    global failures
    if actual != expected:
        print(f"FAIL {label}: values differ")
        failures += 1
    else:
        print(f"ok   {label}")


def held(app="phone", source="upload"):
    return {"app": app, "versionName": "0.8.1.2", "versionCode": 81, "sha256": "ab" * 32, "source": source}


class Sim:
    switched_off = False
    apps: list = []
    received = b""
    headers: dict = {}
    removed: list = []
    refuse = None  # (status, body)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def answer(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def status(self):
        self.answer(200, {"maxBytes": 4 * 1024 * 1024, "signerPinned": False, "apps": Sim.apps})

    def do_GET(self):
        if self.path != "/api/admin/app-updates" or Sim.switched_off:
            self.answer(404, {"error": "Not found"})
            return
        self.status()

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.path != "/api/admin/app-updates/upload":
            self.answer(404, {"error": "Not found"})
            return
        Sim.received, Sim.headers = body, {k.lower(): v for k, v in self.headers.items()}
        if Sim.refuse:
            self.answer(*Sim.refuse)
            return
        Sim.apps = [held()]
        self.status()

    def do_DELETE(self):
        Sim.removed.append(self.path)
        Sim.apps = []
        self.status()


def logic():
    parsed = au.parse_status({"maxBytes": 1048576, "apps": [held(), held("watch", "bundle"), held("tablet"), 7]})
    check("one row for each app, anything else left out", sorted(k for k, v in parsed["apps"].items() if v), ["phone", "watch"])
    check("an answer that is not the route is refused", [au.parse_status(x) for x in (None, [], {}, {"apps": 3})], [None] * 4)
    check("each way a read can end", [au.classify_read(x)[0] for x in (None, (404, None), (403, {}), (502, None), (200, {"x": 1}), (200, {"apps": []}))],
          ["wait", "off", "forbidden", "wait", "wait", "status"])
    check("refusals: the code of the server, the guard, the status",
          [au.classify_answer(x)[0] for x in (None, (422, {"code": "app_bad_file"}), (403, {"code": "REAUTH_REQUIRED"}), (413, None), (409, {}), (423, {}), (500, {}))],
          ["network", "app_bad_file", "reauth", "app_too_large", "busy", "forbidden", "refused"])
    check("a file over the limit is not sent", (au.can_upload(parsed, 2 * 1048576, False), au.can_upload(parsed, 10, False), au.can_upload(parsed, 10, True)), (False, True, False))
    rows = au.view(parsed, "", "", None, False, "")["rows"]
    check("only an uploaded app can be taken away", [(r["app"], r["canRemove"]) for r in rows], [("phone", True), ("watch", False)])
    source = Path("hydra_suite/panel_logic/app_updates.py").read_text(encoding="utf-8")
    wanted = {"APPS_" + k for k in re.findall(r'_\("APPS_([A-Z_]+)"', source) if not k.endswith("_")}
    wanted |= {"APPS_REFUSED_" + code.upper() for code in au.REFUSALS} | {"APPS_NAME_PHONE", "APPS_NAME_WATCH", "APPS_SOURCE_UPLOAD", "APPS_SOURCE_BUNDLE", "APPS_UPLOADED", "APPS_REMOVED"}
    for language in sorted(Path("language").glob("*.lng")):
        present = set(re.findall(r"^([A-Z0-9_]+)=", language.read_text(encoding="utf-8"), re.M))
        check(f"{language.name} has every text", sorted(wanted - present), [])


def screen(loop, port, folder):
    controller = SuiteController()
    bridge = qs.SuiteQtBridge(controller)
    conn = HydraConnection(ServerInfo(host="127.0.0.1", port=port, username="ana", password="pw"))
    conn._token = "tok"
    conn.login_ok = True
    conn.role = "admin"
    controller.connections["s"] = conn
    controller._active_id = "s"
    for timers in bridge._poller_gates().values():
        for timer in timers:
            timer.stop()
    run = loop.run_until_complete

    run(bridge._refresh_app_updates())
    check("screen: nothing held yet", (bridge.appUpdatesView["loaded"], [r["version"] for r in bridge.appUpdatesView["rows"]], bridge.appUpdatesView["canUpload"]),
          (True, [_("APPS_NONE")] * 2, False))
    path = Path(folder) / "app.apk"
    path.write_bytes(b"APK" + os.urandom(2 * 1024 * 1024 + 5))
    bridge.chooseAppUpdate(path.as_uri())
    check("screen: the chosen file can be sent", (bridge.appUpdatesView["fileName"], bridge.appUpdatesView["canUpload"]), (path.name, True))
    run(bridge._change_app_updates("", "", ""))
    check("the file arrives whole, with its length and type", (Sim.received == path.read_bytes(), Sim.headers.get("content-length"), Sim.headers.get("content-type")),
          (True, str(path.stat().st_size), "application/octet-stream"))
    view = bridge.appUpdatesView
    check("screen: the version the server now holds", (view["rows"][0]["version"], view["message"]), ("0.8.1.2 (81)", _("APPS_UPLOADED")))

    run(bridge._change_app_updates("phone", "", ""))
    check("screen: taken away", (Sim.removed, bridge.appUpdatesView["message"]), (["/api/admin/app-updates/phone"], _("APPS_REMOVED")))

    Sim.refuse = (409, {"error": "not newer", "code": "app_not_newer"})
    run(bridge._change_app_updates("", "", ""))
    check("screen: a refusal has its sentence", bridge.appUpdatesView["message"], _("APPS_REFUSED_APP_NOT_NEWER") + " (not newer)")

    Sim.refuse = (403, {"error": "x", "code": "REAUTH_REQUIRED"})
    run(bridge._change_app_updates("", "", ""))
    check("screen: the server asks for the password and its field shows", bridge.appUpdatesView["needsPassword"], True)
    Sim.refuse, Sim.received = None, b""
    run(bridge._change_app_updates("", "", ""))
    check("screen: without the password nothing is sent", Sim.received, b"")
    bridge._ug_revealed = {}
    bridge._ug_switches = None

    access.LISTEN_ONLY.applies, kept = (lambda _server: True), access.LISTEN_ONLY.applies
    try:
        run(bridge._change_app_updates("", "", ""))
    finally:
        access.LISTEN_ONLY.applies = kept
    check("listen only: the file never leaves", Sim.received, b"")

    Sim.switched_off = True
    run(bridge._refresh_app_updates())
    check("screen: a server with it off says so", (bridge.appUpdatesView["unavailable"], bridge.appUpdatesView["loaded"]), (_("APPS_OFF"), False))


def main() -> int:
    global failures
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)
    loop = SteadyLoop(app)
    asyncio.set_event_loop(loop)
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    qs.save_config = lambda updates: True
    try:
        logic()
        with tempfile.TemporaryDirectory() as folder:
            screen(loop, server.server_address[1], folder)
    finally:
        server.shutdown()
    failures += maintenance_checks.run(loop)  # the section next to it on the Updates screen (versions and maintenance of the installed programs)
    failures += manifest_flash_checks.run(loop)  # the switch of the flash with a signed update manifest, under the same section
    failures += operator_pin_checks.run(loop)  # the order that resets the operator PIN of the display, under the same section
    print(f"{failures} failed checks")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
