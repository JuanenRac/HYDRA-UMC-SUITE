# =============================================================================
# HYDRA-UMC SUITE - tests/maintenance_checks.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The part "versions and maintenance of the installed programs" of the Updates screen against a simulated server (a small HTTP server on this machine, no network):
#   - the answer of /api/admin/maintenance/status read defensively, the sentences of every refusal, the names the server would refuse
#   - the screen only looks until the switch of the updates section is on, and asks first, naming what each action does
#   - the exact body of each route (always with the confirmation), what the server then holds, the proof of a recent sign-in, a server that has it switched off
#   - the eight languages carry every text, with the same placeholders (the Portuguese is the European one)
# Evidence: simulator; the installer of the device is not run here. Run by tests/verify_app_updates.py (the Updates screen has one verifier), or alone, headless:
# QT_QPA_PLATFORM=offscreen python tests/maintenance_checks.py
# =============================================================================
import asyncio
import json
import re
import sys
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
from hydra_suite.panel_logic import maintenance as mt

failures = 0


def check(label, actual, expected):
    global failures
    if actual != expected:
        print(f"FAIL {label}: values differ")
        failures += 1
    else:
        print(f"ok   {label}")


def release(version):
    return {"release": f"{version}-1", "version": version, "sha256": "ab" * 32, "installedAt": "2030-01-01T00:00:00Z"}


def tool(result=None, **patch):
    body = {"ok": True, "action": "status", "exitCode": 0, "timedOut": False, "message": "", "result": result if result is not None else programs()}
    body.update(patch)
    return body


def programs(server="0.9.0", previous="0.8.1"):
    return {
        "server": {"current": release(server), "previous": release(previous) if previous else None, "history": [{"event": "install", "version": server, "at": "2030-01-01T00:00:00Z"}]},
        "os-agent": {"current": release("0.9.0"), "previous": None, "history": []},
    }


class Sim:
    switched_off = False
    state = None
    posted: list = []
    refuse = None  # (status, body) for the next POST
    reads = 0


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

    def do_GET(self):
        if self.path != "/api/admin/maintenance/status" or Sim.switched_off:
            self.answer(404, {"error": "Not found"})
            return
        Sim.reads += 1
        self.answer(200, tool(Sim.state))

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        Sim.posted.append((self.path, body))
        if Sim.refuse:
            self.answer(*Sim.refuse)
            return
        if self.path.endswith("/rollback"):
            Sim.state = programs("0.8.1", "0.9.0")
        self.answer(200, tool({}, action=self.path.rsplit("/", 1)[1]))


def logic():
    parsed = mt.parse_status(tool({"zeta": {"current": release("1")}, "alpha": {"current": release("2"), "history": [{"event": "rollback", "version": "2", "at": "x", "reason": "health"}]}, "bad name!": {}, "..": {}, "list": [], "n": None}))
    check("programs sorted by name, what is not a program left out", [p["name"] for p in parsed], ["alpha", "zeta"])
    check("an answer that is not the route is refused", [mt.parse_status(x) for x in (None, [], "x", 3)], [None] * 4)
    check("no result is an empty list", [mt.parse_status(x) for x in ({}, {"result": None}, {"result": "x"})], [[]] * 3)
    check("the history keeps the last five events",
          [e["version"] for e in mt.parse_status({"result": {"a": {"history": [{"event": "install", "version": str(n)} for n in range(9)]}}})[0]["history"]], ["4", "5", "6", "7", "8"])
    check("each way a read can end", [mt.classify_read(x)[0] for x in (None, (404, {"error": "Not found"}), (403, {}), (423, {}), (500, None), (200, "x"), (200, tool()))],
          ["network", "unsupported", "forbidden", "forbidden", "http", "malformed", "ok"])
    check("each way a run can end", [mt.classify_run(x)[0] for x in (
        None, (404, {"error": "Not found"}), (404, None), (404, {"error": "There is no such package"}), (403, {"code": "REAUTH_REQUIRED"}), (403, {"code": "SECOND_FACTOR_REQUIRED"}),
        (403, {"code": "SECOND_FACTOR_NOT_SET_UP"}), (403, {}), (401, {}), (423, {}), (409, {}), (400, {"error": "x"}), (502, tool(ok=False, message="boom")), (502, tool(ok=False, timedOut=True)),
        (500, None), (200, tool()))],
          ["network", "disabled", "disabled", "refused", "reauth", "second_factor", "second_factor_missing", "forbidden", "forbidden", "forbidden", "busy", "refused", "failed", "timed_out", "refused", "ok"])
    check("what the server said travels with a refusal", (mt.classify_run((404, {"error": "There is no such package"}))[1], mt.classify_run((502, tool(ok=False, message="did not pass")))[1]),
          ("There is no such package", "did not pass"))
    check("names judged like the server", ([mt.valid_component(x) for x in ("server", "os-agent", "a.b_c-1", "-x", "a/b", "a..b", "", None)], [mt.valid_package(x) for x in ("p-1.tar.gz", "../x", "a/b", ".h", "a..b", "x" * 129)]),
          ([True, True, True, False, False, False, False, False], [True, False, False, False, False, False]))
    check("the number to keep", [mt.clamp_keep(x) for x in (1, 2, 7, "9", " 12 ", 51, "x", 2.5, "", True, None, "-3")], [2, 2, 7, 9, 12, 50, 5, 5, 5, 5, 5, 2])
    ready = mt.parse_status(tool())
    ask = lambda action, subject, on=True, running=False, keep="5", down=False, progs=ready: mt.make_request(action, subject, keep, down, on, progs, running)  # noqa: E731
    check("with the switch off nothing may be asked", [ask(a, s, on=False) for a, s in (("install", "p.tgz"), ("rollback", "server"), ("prune", "server"))], [None] * 3)
    check("nothing while a run goes on or before the list is read", (ask("rollback", "server", running=True), ask("rollback", "server", progs=None)), (None, None))
    check("an action that is not one, a program that is not there, a bad package", (ask("delete", "server"), ask("rollback", "kernel"), ask("install", "../x"), ask("install", "")), (None,) * 4)
    check("going back needs an earlier release", (ask("rollback", "os-agent"), ask("rollback", "server")), (None, {"action": "rollback", "component": "server"}))
    check("cleaning up keeps from 2 to 50", [ask("prune", "server", keep=k)["keep"] for k in ("1", "9", "99", "x")], [2, 9, 50, 5])
    check("the bodies of the routes carry the confirmation and nothing else",
          [mt.request_body(r) for r in (ask("install", "p.tgz"), ask("install", "p.tgz", down=True), ask("rollback", "server"), ask("prune", "server", keep="4"))],
          [{"package": "p.tgz", "confirm": True}, {"package": "p.tgz", "allowDowngrade": True, "confirm": True}, {"component": "server", "confirm": True},
           {"component": "server", "keep": 4, "confirm": True}])
    row = mt.view(ready, "", True, False, False, "5", "", False, None, "", "")["rows"]
    check("only a program with an earlier release can go back", [(r["name"], r["canGoBack"], r["canClean"]) for r in row], [("os-agent", False, True), ("server", True, True)])
    off = mt.view(ready, "", False, False, False, "5", "p.tgz", False, None, "", "")
    check("with the switch off no button is on", ([r["canGoBack"] or r["canClean"] for r in off["rows"]], off["canInstall"], off["mode"]), ([False, False], False, _("MAINT_MODE_CHECK_ONLY")))
    # the texts: every key the code can ask for is in the eight languages with the same placeholders
    source = Path("hydra_suite/panel_logic/maintenance.py").read_text(encoding="utf-8")
    wanted = {k for k in re.findall(r'_\(\s*"(MAINT_[A-Z_]+)"', source)}
    wanted |= {"MAINT_START_" + k.upper() for k in mt.RUN_FAILURES if k not in mt.GUARD_KINDS} | {"MAINT_EVENT_" + k.upper() for k in (*mt.EVENTS, "other")}
    wanted |= {"MAINT_DONE_" + a.upper() for a in mt.ACTIONS}
    wanted |= {"MAINT_CONFIRM_INSTALL", "MAINT_CONFIRM_INSTALL_DOWNGRADE"}  # one call asks for either, so only the first is found in the text
    wanted -= {"MAINT_START_", "MAINT_DONE_", "MAINT_EVENT_"}
    tables = {}
    for language in sorted(Path("language").glob("*.lng")):
        tables[language.name] = dict(re.findall(r"^([A-Z0-9_]+)=(.*)$", language.read_text(encoding="utf-8"), re.M))
        check(f"{language.name} has every maintenance text", sorted(wanted - set(tables[language.name])), [])
    placeholders = lambda text: sorted(re.findall(r"\{[a-z_]+\}", text))  # noqa: E731
    english = tables["english.lng"]
    for name, table in tables.items():
        check(f"{name}: same placeholders as English, none empty", [k for k in english if k.startswith("MAINT_") and (not table.get(k, "").strip() or placeholders(table[k]) != placeholders(english[k]))], [])
    pt = " ".join(v for k, v in tables["portuguese.lng"].items() if k.startswith("MAINT_")).lower()
    check("the Portuguese is the European one", [w for w in ("arquivo", "tela", "celular", "baixar", "você") if w in pt], [])
    check("every maintenance key of English is used by the code or the screen", sorted(k for k in english if k.startswith("MAINT_") and k not in wanted), [])


def screen(loop, port):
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
    view = lambda: bridge.maintenanceView  # noqa: E731
    row = lambda name: next((r for r in view()["rows"] if r["name"] == name), None)  # noqa: E731

    Sim.state = programs()
    run(bridge._refresh_maintenance())
    check("screen: the programs with what is in use and the earlier release", ([(r["name"], r["current"], r["previous"]) for r in view()["rows"]], view()["loaded"]),
          ([("os-agent", "0.9.0", "-"), ("server", "0.9.0", "0.8.1")], True))
    check("screen: the last event in words", row("server")["last"], _("MAINT_EVENT_INSTALL", version="0.9.0", at="2030-01-01T00:00:00Z"))
    check("screen: it only looks by default", (view()["mode"], row("server")["canGoBack"], view()["canInstall"]), (_("MAINT_MODE_CHECK_ONLY"), False, False))
    bridge.requestMaintenance("rollback", "server")
    check("screen: asking with the switch off asks nothing", view()["confirm"], "")

    bridge.setSelfUpdateApply(True)
    check("screen: with the switch on the buttons turn on, but not going back without an earlier release", (row("server")["canGoBack"], row("os-agent")["canGoBack"], row("os-agent")["canClean"], view()["mode"]),
          (True, False, True, _("MAINT_MODE_APPLY")))
    bridge.requestMaintenance("rollback", "os-agent")
    check("screen: a program without an earlier release cannot be asked for", view()["confirm"], "")
    bridge.requestMaintenance("rollback", "server")
    check("screen: the confirmation names what it does", view()["confirm"], _("MAINT_CONFIRM_ROLLBACK", program="server"))
    bridge.cancelMaintenance()
    Sim.posted = []
    check("screen: cancelling sends nothing", (view()["confirm"], Sim.posted), ("", []))

    bridge.requestMaintenance("rollback", "server")
    run(bridge._run_maintenance("", ""))
    check("screen: the way back sends the program and the confirmation", Sim.posted, [("/api/admin/maintenance/rollback", {"component": "server", "confirm": True})])
    check("screen: done, and the list is read again with the release now in use", (view()["done"], row("server")["current"], row("server")["previous"], view()["confirm"]),
          (_("MAINT_DONE_ROLLBACK", subject="server"), "0.8.1", "0.9.0", ""))

    Sim.posted = []
    bridge.setMaintenanceKeep("4")
    bridge.requestMaintenance("prune", "server")
    check("screen: the clean-up names the number to keep", view()["confirm"], _("MAINT_CONFIRM_PRUNE", program="server", keep=4))
    run(bridge._run_maintenance("", ""))
    check("screen: the clean-up sends the number", Sim.posted, [("/api/admin/maintenance/prune", {"component": "server", "keep": 4, "confirm": True})])

    Sim.posted = []
    bridge.setMaintenancePackage("../etc/passwd")
    check("screen: a package name with a folder is not installable and says why", (view()["canInstall"], view()["packageInvalid"]), (False, _("MAINT_PACKAGE_INVALID")))
    bridge.requestMaintenance("install", "../etc/passwd")
    check("screen: asking to install it asks nothing", (view()["confirm"], Sim.posted), ("", []))
    bridge.setMaintenancePackage("  server-0.9.1.tar.gz ")
    bridge.setMaintenanceDowngrade(True)
    check("screen: a good name can be installed", (view()["canInstall"], view()["packageInvalid"]), (True, ""))
    bridge.requestMaintenance("install", view()["package"])
    check("screen: the confirmation says it may be older", view()["confirm"], _("MAINT_CONFIRM_INSTALL_DOWNGRADE", package="server-0.9.1.tar.gz"))
    run(bridge._run_maintenance("", ""))
    check("screen: the install sends the package name, the downgrade tick and the confirmation", Sim.posted,
          [("/api/admin/maintenance/install", {"package": "server-0.9.1.tar.gz", "allowDowngrade": True, "confirm": True})])
    check("screen: install done", view()["done"], _("MAINT_DONE_INSTALL", subject="server-0.9.1.tar.gz"))

    for label, refuse, expected in (
        ("another run going on", (409, {"error": "Another maintenance run is going on"}), _("MAINT_START_BUSY")),
        ("the installer failed", (502, tool(ok=False, exitCode=3, message="did not pass the health check")), _("MAINT_START_FAILED") + " did not pass the health check"),
        ("the installer timed out", (502, tool(ok=False, timedOut=True)), _("MAINT_START_TIMED_OUT")),
        ("the package is not there", (404, {"error": "There is no such package"}), _("MAINT_START_REFUSED") + " There is no such package"),
        ("the routes are off", (404, {"error": "Not found"}), _("MAINT_START_DISABLED")),
        ("not an administrator", (403, {"error": "forbidden"}), _("MAINT_START_FORBIDDEN")),
    ):
        Sim.refuse, Sim.posted = refuse, []
        bridge.requestMaintenance("rollback", "server")
        run(bridge._run_maintenance("", ""))
        check(f"screen: {label} has its sentence", (view()["message"], view()["done"], view()["confirm"]), (expected, "", ""))

    Sim.refuse = (403, {"error": "x", "code": "REAUTH_REQUIRED"})
    bridge.requestMaintenance("rollback", "server")
    run(bridge._run_maintenance("", ""))
    check("screen: the server asks for the password: its field shows and the question stays", (view()["needsPassword"], view()["confirm"] != "", view()["message"]),
          (True, True, _("SELFUPD_START_REAUTH")))
    Sim.refuse, Sim.posted = None, []
    run(bridge._run_maintenance("", ""))
    check("screen: without the password nothing is sent and the question stays", (Sim.posted, view()["confirm"] != ""), ([], True))
    bridge.cancelMaintenance()
    bridge._ug_revealed = {}
    bridge._ug_switches = None

    Sim.posted = []
    access.LISTEN_ONLY.applies, kept = (lambda _server: True), access.LISTEN_ONLY.applies
    try:
        bridge.requestMaintenance("rollback", "server")
        run(bridge._run_maintenance("", ""))
    finally:
        access.LISTEN_ONLY.applies = kept
    check("listen only: nothing leaves the program and it says so", (Sim.posted, view()["message"]), ([], _("MAINT_START_FORBIDDEN")))

    bridge.setSelfUpdateApply(False)
    bridge.requestMaintenance("rollback", "server")
    check("screen: turning the switch off again drops the buttons", (view()["confirm"], row("server")["canGoBack"]), ("", False))

    Sim.switched_off = True
    run(bridge._refresh_maintenance())
    check("screen: a server with the routes off says so and shows no table", (view()["failure"], view()["loaded"], view()["rows"]), (_("MAINT_UNSUPPORTED"), False, []))


def run(loop) -> int:
    """All the checks of this file (the answers and the screen) on the event loop of the caller; returns how many failed."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    qs.save_config = lambda updates: True
    try:
        logic()
        screen(loop, server.server_address[1])
    finally:
        server.shutdown()
    print(f"{failures} failed checks of the maintenance section")
    return failures


def main() -> int:
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)
    loop = SteadyLoop(app)
    asyncio.set_event_loop(loop)
    return 1 if run(loop) else 0


if __name__ == "__main__":
    raise SystemExit(main())
