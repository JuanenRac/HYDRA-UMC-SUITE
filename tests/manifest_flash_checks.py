# =============================================================================
# HYDRA-UMC SUITE - tests/manifest_flash_checks.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The switch of the flash with a signed update manifest (`updateManifest.flashEnabled` of /api/admin/server-config) on the Updates screen, against a simulated server
# (a small HTTP server on this machine, no network):
#   - the answer read defensively, the body of each change (confirm exactly when turning it on), the sentence of every refusal
#   - the state and its source, a switch fixed by the environment of the server, the confirmation with the proof of a recent sign-in that turning it on asks and
#     turning it off does not, a server that does not carry the block
#   - the eight languages carry every text, with the same placeholders (the Portuguese is the European one)
# Evidence: simulator; no firmware is flashed here. Run by tests/verify_app_updates.py (the Updates screen has one verifier), or alone, headless:
# QT_QPA_PLATFORM=offscreen python tests/manifest_flash_checks.py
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
from hydra_suite.app import SuiteController
from hydra_suite.i18n import _
from hydra_suite.models import ServerInfo
from hydra_suite.net.client import HydraConnection
from hydra_suite.panel_logic import manifest_flash as mf

failures = 0


def check(label, actual, expected):
    global failures
    if actual != expected:
        print(f"FAIL {label}: values differ")
        failures += 1
    else:
        print(f"ok   {label}")


def config(value=False, source="default", keys=True):
    return {"success": True, "updateManifest": {"flashEnabled": {"value": value, "source": source}, "trustedKeysFile": {"configured": keys}}}


class Sim:
    absent = False  # a server that predates the block
    value = False
    source = "default"
    keys = True
    puts: list = []
    logins: list = []
    refuse = None  # (status, body) for the next PUT
    login_status = 200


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

    def body(self):
        return json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")

    def do_GET(self):
        if self.path != "/api/admin/server-config":
            self.answer(404, {"error": "Not found"})
        elif Sim.absent:
            self.answer(200, {"success": True})
        else:
            self.answer(200, config(Sim.value, Sim.source, Sim.keys))

    def do_POST(self):
        if self.path == "/api/login":
            Sim.logins.append(self.body())
            self.answer(Sim.login_status, {"success": Sim.login_status == 200})
        else:
            self.answer(404, {"error": "Not found"})

    def do_PUT(self):
        body = self.body()
        Sim.puts.append(body)
        if Sim.refuse:
            self.answer(*Sim.refuse)
            return
        block = body.get("updateManifest", {})
        Sim.value = block.get("flashEnabled", Sim.value)
        self.answer(200, {"success": True, "appliesOnRestart": False, "warnings": ["manifest_flash_on"] if Sim.value else []})


def logic():
    check("the state with its source and the keys", [mf.parse_state(config(*a)) for a in ((True, "config", True), (False, "default", False), (True, "env", True))],
          [{"enabled": True, "source": "config", "keysConfigured": True, "locked": False}, {"enabled": False, "source": "default", "keysConfigured": False, "locked": False},
           {"enabled": True, "source": "env", "keysConfigured": True, "locked": True}])
    junk = (None, "x", 3, [], {}, {"updateManifest": None}, {"updateManifest": {}}, {"updateManifest": {"flashEnabled": {"value": "yes", "source": "config"}}},
            {"updateManifest": {"flashEnabled": {"value": True, "source": "other"}}})
    check("an answer without the block, or with it damaged, is no state", [mf.parse_state(x) for x in junk], [None] * len(junk))
    check("keys not told are not configured", mf.parse_state({"updateManifest": {"flashEnabled": {"value": True, "source": "config"}}})["keysConfigured"], False)
    off, on = mf.parse_state(config(False)), mf.parse_state(config(True, "config"))
    check("the confirmation is asked only when turning it on", (mf.needs_confirmation(True, off), mf.needs_confirmation(True, on), mf.needs_confirmation(False, on), mf.needs_confirmation(False, off),
                                                               mf.needs_confirmation(True, None)), (True, False, False, False, True))
    check("the body carries confirm exactly when turning it on", (mf.change_body(True), mf.change_body(False), mf.change_body("yes"), mf.change_body(None)),
          ({"updateManifest": {"flashEnabled": True, "confirm": True}}, {"updateManifest": {"flashEnabled": False}}, None, None))
    check("each way a read can end", [mf.classify_read(x)[0] for x in (None, (404, {}), (403, {}), (401, {}), (500, None), (200, {"success": True}), (200, config()))],
          ["network", "unsupported", "forbidden", "forbidden", "unsupported", "unsupported", "ok"])
    check("each way a save can end", [mf.classify_save(x)[0] for x in (
        None, (403, {"code": "REAUTH_REQUIRED"}), (403, {"code": "SECOND_FACTOR_REQUIRED"}), (403, {"code": "SECOND_FACTOR_NOT_SET_UP"}), (403, {}), (401, {}), (409, {}), (400, {"error": "x"}),
        (500, None), (200, {"success": True}))],
          ["network", "reauth", "second_factor", "second_factor_missing", "forbidden", "forbidden", "locked", "refused", "refused", "ok"])
    check("the warnings of the server travel with a good answer", (mf.classify_save((200, {"warnings": ["manifest_flash_on", 3]})), mf.classify_save((200, {"warnings": "x"}))),
          (("ok", ["manifest_flash_on"]), ("ok", [])))
    view = mf.view(mf.parse_state(config(True, "env", False)), "", False, False, "", "")
    check("fixed by the environment: shown on, locked, no toggle, and the keys are missing", (view["enabled"], view["canToggle"], view["locked"] != "", view["noKeys"] != ""), (True, False, True, True))
    check("not loaded without a state", mf.view(None, "unsupported", False, False, "", ""), {"loaded": False, "failure": "unsupported"})
    # the texts: every key the code can ask for is in the eight languages with the same placeholders
    source = Path("hydra_suite/panel_logic/manifest_flash.py").read_text(encoding="utf-8")
    wanted = {k for k in re.findall(r'"(MFLASH_[A-Z_]+)"', source)}
    wanted |= {"MFLASH_ERROR_" + k.upper() for k in mf.SAVE_FAILURES} | {"MFLASH_SOURCE_" + k.upper() for k in mf.SOURCES}
    wanted -= {"MFLASH_ERROR_", "MFLASH_SOURCE_"}
    tables = {}
    for language in sorted(Path("language").glob("*.lng")):
        tables[language.name] = dict(re.findall(r"^([A-Z0-9_]+)=(.*)$", language.read_text(encoding="utf-8"), re.M))
        check(f"{language.name} has every text of the flash switch", sorted(wanted - set(tables[language.name])), [])
    placeholders = lambda text: sorted(re.findall(r"\{[a-z_]+\}", text))  # noqa: E731
    english = tables["english.lng"]
    for name, table in tables.items():
        check(f"{name}: same placeholders as English, none empty, none left in English",
              [k for k in english if k.startswith("MFLASH_") and (not table.get(k, "").strip() or placeholders(table[k]) != placeholders(english[k])
                                                                  or (name != "english.lng" and len(english[k]) > 30 and table[k] == english[k]))], [])
    pt = " ".join(v for k, v in tables["portuguese.lng"].items() if k.startswith("MFLASH_")).lower()
    check("the Portuguese is the European one", [w for w in ("arquivo", "tela", "celular", "baixar", "você") if w in pt], [])
    check("every key of English is used by the code", sorted(k for k in english if k.startswith("MFLASH_") and k not in wanted), [])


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
    view = lambda: bridge.manifestFlashView  # noqa: E731

    Sim.absent, Sim.value, Sim.source, Sim.keys = True, False, "default", True
    run(bridge._refresh_manifest_flash())
    check("screen: a server without the block shows nothing", (view()["loaded"], view()["failure"]), (False, "unsupported"))

    Sim.absent = False
    run(bridge._refresh_manifest_flash())
    check("screen: off by default, with its source", (view()["loaded"], view()["enabled"], view()["canToggle"], view()["status"]),
          (True, False, True, _("MFLASH_STATUS_OFF") + " " + _("MFLASH_SOURCE_DEFAULT")))
    check("screen: nothing is said about the environment or the keys", (view()["locked"], view()["noKeys"]), ("", ""))

    Sim.puts = []
    bridge.setManifestFlash(True)
    check("screen: turning it on asks first and sends nothing", (view()["confirm"], Sim.puts), (_("MFLASH_CONFIRM_ON"), []))
    bridge.cancelManifestFlash()
    check("screen: cancelling sends nothing", (view()["confirm"], Sim.puts), ("", []))

    # the server asks for the password (the switches of the card are read)
    bridge._ug_switches = {"look": False, "apply": True, "requireReauth": True, "requireTotp": False, "reauthSeconds": 300}
    bridge.setManifestFlash(True)
    check("screen: the password and the code are asked, whatever the update switches say", (view()["needsPassword"], view()["needsAccountCode"]), (True, True))
    run(bridge._turn_on_manifest_flash("", ""))
    check("screen: without the password nothing is sent and the question stays", (Sim.puts, view()["confirm"] != ""), ([], True))
    Sim.login_status, Sim.logins = 401, []
    run(bridge._turn_on_manifest_flash("wrong", "123456"))
    check("screen: a wrong password sends nothing, says so and keeps the question", (Sim.puts, view()["message"], view()["confirm"] != ""), ([], _("UPDGUARD_REAUTH_INVALID"), True))
    Sim.login_status, Sim.logins = 200, []
    run(bridge._turn_on_manifest_flash("good-pass", "123456"))
    check("screen: the password is proven, then the change goes with its confirmation", (Sim.logins, Sim.puts),
          ([{"username": "ana", "password": "good-pass", "totp": "123456"}], [{"updateManifest": {"flashEnabled": True, "confirm": True}}]))
    check("screen: done, on, the question closed and the state read again", (view()["done"], view()["enabled"], view()["confirm"], view()["message"]), (_("MFLASH_SAVED_ON"), True, "", ""))
    check("screen: with the keys configured nothing more is said", view()["noKeys"], "")

    Sim.keys, Sim.puts = False, []
    run(bridge._refresh_manifest_flash())
    check("screen: no trusted keys: a warning", view()["noKeys"], _("MFLASH_NO_KEYS"))
    Sim.keys = True

    bridge.setManifestFlash(False)
    run(asyncio.sleep(0.5))  # the change goes out on its own task
    check("screen: turning it off asks nothing and sends no confirmation", (view()["confirm"], Sim.puts), ("", [{"updateManifest": {"flashEnabled": False}}]))
    check("screen: done, off", (view()["done"], view()["enabled"]), (_("MFLASH_SAVED_OFF"), False))

    for label, refuse, expected in (
        ("not an administrator", (403, {"error": "forbidden"}), _("MFLASH_ERROR_FORBIDDEN")),
        ("the environment fixes it", (409, {"error": "locked"}), _("MFLASH_ERROR_LOCKED")),
        ("the server refuses it", (400, {"error": "x"}), _("MFLASH_ERROR_REFUSED")),
    ):
        Sim.refuse, Sim.puts = refuse, []
        run(bridge._save_manifest_flash(False))
        check(f"screen: {label} has its sentence", (view()["message"], view()["done"]), (expected, ""))
    Sim.refuse = (403, {"error": "x", "code": "REAUTH_REQUIRED"})
    bridge._ug_switches, bridge._ug_revealed = None, {}
    bridge.setManifestFlash(True)
    run(bridge._turn_on_manifest_flash("good-pass", "123456"))
    check("screen: the server does not count the proof: the fields and the question stay", (view()["needsPassword"], view()["confirm"] != "", view()["message"]),
          (True, True, _("SELFUPD_START_REAUTH")))
    Sim.refuse = None
    bridge.cancelManifestFlash()
    bridge._ug_revealed = {}

    Sim.source, Sim.value, Sim.puts = "env", True, []
    run(bridge._refresh_manifest_flash())
    check("screen: fixed by the environment of the server: locked", (view()["enabled"], view()["canToggle"], view()["locked"] != ""), (True, False, True))
    bridge.setManifestFlash(False)
    check("screen: a locked switch sends nothing", Sim.puts, [])

    controller._active_id = None
    run(bridge._refresh_manifest_flash())
    check("screen: without a server it is not loaded", (view()["loaded"], view()["failure"]), (False, "no_server"))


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
    print(f"{failures} failed checks of the flash switch")
    return failures


def main() -> int:
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)
    loop = SteadyLoop(app)
    asyncio.set_event_loop(loop)
    return 1 if run(loop) else 0


if __name__ == "__main__":
    raise SystemExit(main())
