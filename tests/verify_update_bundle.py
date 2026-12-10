# =============================================================================
# HYDRA-UMC SUITE - tests/verify_update_bundle.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The part "update from a file" of the Updates screen against a simulated server (a small HTTP server on this machine, no network):
#   - the report read defensively, the sentences of every refusal, the eight languages
#   - the file sent whole with its length, nothing installed by sending it
#   - installing only with the switch on, a checked file, the one-time code and, for an older version, the password
#   - the installation followed to its end, the way back told, a server that has the upload switched off, listen-only mode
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
from PySide6.QtGui import QGuiApplication

import qt_suite as qs
from hydra_suite import access
from hydra_suite.app import SuiteController
from hydra_suite.i18n import _
from hydra_suite.models import ServerInfo
from hydra_suite.net.client import HydraConnection
from hydra_suite.panel_logic import fleet_update, update_bundle as ub

failures = 0


def check(label, actual, expected):
    global failures
    if actual != expected:
        print(f"FAIL {label}: expected {expected!r}, got {actual!r}")
        failures += 1
    else:
        print(f"ok   {label}")


PLAN_ID = "0123456789abcdef0123456789abcdef"


def report(mode="plan", state="planned", downgrade=False, rolled_back=None, error="", stopped=""):
    row = {"name": "server", "kind": "svc", "installed": "1.0.0", "latest": "0.9.0" if downgrade else "1.1.0", "action": "update",
           "state": "done" if state == "done" else "waiting", "downgrade": downgrade, "changes": ["A first change", "<b>not markup</b>", 7]}
    return {"id": "r1", "mode": mode, "state": state, "error": error, "stoppedAt": stopped, "services": [row], "helper": "root", "planId": PLAN_ID, "totpRequired": True,
            "source": "bundle", "bundle": {"name": "spring", "downgrade": downgrade, "rolledBack": rolled_back, "detail": "the unit did not start" if rolled_back is not None else ""}}


class Sim:
    switched_off = False
    current = None
    received = b""
    headers: dict = {}
    installs: list = []
    install_answer = None  # (status, body) to refuse with
    reads_until_done = 2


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

    def status(self, busy=False):
        self.answer(200, {"maxBytes": 4 * 1024 * 1024, "busy": busy, "report": Sim.current})

    def do_GET(self):
        if self.path != "/api/admin/update-bundle" or Sim.switched_off:
            self.answer(404, {"error": "Not found"})
            return
        if Sim.current and Sim.current["state"] == "running":
            Sim.reads_until_done -= 1
            if Sim.reads_until_done <= 0:
                Sim.current = report("run", "done")
        self.status(bool(Sim.current and Sim.current["state"] == "running"))

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.path == "/api/admin/update-bundle/upload":
            Sim.received, Sim.headers = body, {k.lower(): v for k, v in self.headers.items()}
            if not body.startswith(b"BUNDLE"):
                self.answer(422, {"error": "refused", "code": "bundle_signature_invalid"})
                return
            Sim.current = report()
            self.status()
        elif self.path == "/api/admin/update-bundle/install":
            Sim.installs.append(json.loads(body))
            if Sim.install_answer:
                self.answer(*Sim.install_answer)
                return
            Sim.current, Sim.reads_until_done = report("run", "running"), 2
            self.status(True)
        else:
            self.answer(404, {"error": "Not found"})


def logic():
    parsed = ub.parse_status({"maxBytes": 1048576, "busy": False, "report": report()})
    check("the report carries the file and the changes", (parsed["report"]["bundle"]["name"], parsed["report"]["services"][0]["changes"]), ("spring", ["A first change", "<b>not markup</b>", "7"]))
    check("an answer that is not the route is refused", [ub.parse_status(x) for x in (None, [], {}, {"report": 3}, {"report": {"x": 1}})], [None] * 5)
    check("each way a read can end", [ub.classify_read(x)[0] for x in (None, (404, None), (403, {}), (502, None), (200, {"x": 1}), (200, {"report": None}))],
          ["wait", "off", "forbidden", "wait", "wait", "status"])
    check("a started run that still says planned is followed as running",
          fleet_update.running(ub.as_followed({"busy": True, "report": parsed["report"]})), True)
    check("refusals: the code of the server, the guard, the status",
          [ub.classify_answer(x)[0] for x in (None, (422, {"code": "BUNDLE_UNSIGNED"}), (403, {"code": "REAUTH_REQUIRED"}), (413, None), (409, {}), (423, {}), (500, {}))],
          ["network", "bundle_unsigned", "reauth", "bundle_too_large", "busy", "forbidden", "refused"])
    check("the code is needed, six digits", [ub.confirmation(parsed, c, "") is not None for c in ("", "12", "abcdef", "123456")], [False, False, False, True])
    older = ub.parse_status({"report": report(downgrade=True)})
    check("an older version needs the password", (ub.confirmation(older, "123456", ""), ub.confirmation(older, "123456", "pw")),
          (None, {"planId": PLAN_ID, "code": "123456", "password": "pw"}))
    check("the switch of this program decides", (ub.can_install(False, parsed, False), ub.can_install(True, parsed, False), ub.can_install(True, parsed, True)), (False, True, False))
    check("a file over the limit is not sent", (ub.can_upload(parsed, 2 * 1048576, False), ub.can_upload(parsed, 10, False), ub.can_upload(parsed, None, False)), (False, True, False))
    back = ub.view(ub.parse_status({"report": report("run", "failed", rolled_back=True, stopped="server")}), "", True, "", None, False, False, "", None, False)
    check("the way back is told", (back["failed"], back["failedDetail"]), (_("BUNDLE_ROLLED_BACK", name="server"), "the unit did not start"))
    wanted = {"BUNDLE_" + k for k in re.findall(r'_\("BUNDLE_([A-Z_]+)"', Path("hydra_suite/panel_logic/update_bundle.py").read_text(encoding="utf-8")) if not k.endswith("_")}
    wanted |= {"BUNDLE_REFUSED_" + code.upper() for code in ub.REFUSALS} | {"BUNDLE_ROLLED_BACK", "BUNDLE_ROLLBACK_FAILED"}
    wanted |= {"FLEETUPD_ERR_ROLLED_BACK_WITH_BUNDLE", "FLEETUPD_ERR_HOOKS_OFF", "FLEETUPD_REASON_FIRST_INSTALL_OFF", "FLEETUPD_REASON_DOWNGRADE"}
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
    fleet_update.INTERVAL_S = 0.01

    run(bridge._refresh_update_bundle())
    check("screen: nothing uploaded yet", (bridge.updateBundleView["loaded"], bridge.updateBundleView["rows"], bridge.updateBundleView["canUpload"]), (True, [], False))
    path = Path(folder) / "hydra-bundle-spring.tar"
    path.write_bytes(b"BUNDLE" + os.urandom(2 * 1024 * 1024 + 5))
    bridge.chooseUpdateBundle(path.as_uri())
    check("screen: the chosen file can be sent", (bridge.updateBundleView["fileName"], bridge.updateBundleView["canUpload"]), (path.name, True))
    run(bridge._upload_update_bundle())
    check("the file arrives whole, with its length and type", (Sim.received == path.read_bytes(), Sim.headers.get("content-length"), Sim.headers.get("content-type")),
          (True, str(path.stat().st_size), "application/octet-stream"))
    view = bridge.updateBundleView
    check("screen: what it would change, and nothing installed", ([r["name"] for r in view["rows"]], view["needsCode"], Sim.installs), (["server"], True, []))

    bridge._su_apply_on = False
    bridge.requestBundleInstall()
    check("screen: no confirmation while applying is off", (bridge.updateBundleView["confirm"], bridge.updateBundleView["canInstall"]), ("", False))
    bridge._su_apply_on = True
    bridge.requestBundleInstall()
    check("screen: the confirmation names the program", "server (1.0.0 -> 1.1.0)" in bridge.updateBundleView["confirm"], True)
    run(bridge._install_update_bundle("12", "", "", ""))
    check("screen: without the code nothing is sent and the question stays", (Sim.installs, bridge.updateBundleView["confirm"] != ""), ([], True))

    Sim.install_answer = (403, {"error": "x", "code": "PASSWORD_WRONG"})
    run(bridge._install_update_bundle("123456", "", "", ""))
    check("screen: a refusal has its sentence", bridge.updateBundleView["message"], _("BUNDLE_REFUSED_PASSWORD_WRONG"))
    Sim.install_answer, Sim.installs = None, []
    bridge.requestBundleInstall()

    async def install_and_follow():
        await bridge._install_update_bundle("123456", "", "", "")
        for _unused in range(300):
            if bridge.updateBundleView["done"]:
                return
            await asyncio.sleep(0.01)

    run(install_and_follow())
    check("the installation brings the look and the code", Sim.installs, [{"confirm": True, "planId": PLAN_ID, "code": "123456"}])
    check("screen: followed to its end", bridge.updateBundleView["done"], _("BUNDLE_DONE"))

    path.write_bytes(b"junk")
    Sim.current = None
    run(bridge._refresh_update_bundle())
    bridge.chooseUpdateBundle(str(path))
    run(bridge._upload_update_bundle())
    check("screen: a file the device refuses says why", bridge.updateBundleView["message"], _("BUNDLE_REFUSED_BUNDLE_SIGNATURE_INVALID"))

    Sim.received = b""
    access.LISTEN_ONLY.applies, kept = (lambda _server: True), access.LISTEN_ONLY.applies
    try:
        run(bridge._upload_update_bundle())
    finally:
        access.LISTEN_ONLY.applies = kept
    check("listen only: the file never leaves", Sim.received, b"")

    Sim.switched_off = True
    run(bridge._refresh_update_bundle())
    check("screen: a server with the upload off says so", (bridge.updateBundleView["unavailable"], bridge.updateBundleView["loaded"]), (_("BUNDLE_OFF"), False))


def main() -> int:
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
    print(f"{failures} failed checks")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
