# =============================================================================
# HYDRA-UMC SUITE - tests/operator_pin_checks.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The order that makes the display forget its operator PIN (the `operatorPin` block of /api/admin/server-config and /api/admin/operator-pin) on the Updates screen,
# against a simulated server (a small HTTP server on this machine, no network):
#   - the answers read defensively, the body of each change and of the order, the sentence of every refusal
#   - the switch and its source, a switch fixed by the environment of the server, the confirmation that turning it on asks and turning it off does not, a server that
#     does not carry the block, the order that waits for the display and the last result
#   - the order: the password and a six-digit code are always asked, the sign-in comes first, then the exact body of the order
#   - the eight languages carry every text, with the same placeholders (the Portuguese is the European one)
# Evidence: simulator; no display is reset here. Run by tests/verify_app_updates.py (the Updates screen has one verifier), or alone, headless:
# QT_QPA_PLATFORM=offscreen python tests/operator_pin_checks.py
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
from hydra_suite.panel_logic import operator_pin as op

failures = 0


def check(label, actual, expected):
    global failures
    if actual != expected:
        print(f"FAIL {label}: values differ")
        failures += 1
    else:
        print(f"ok   {label}")


def config(value=False, source="default", key=True):
    return {"success": True, "operatorPin": {"enabled": {"value": value, "source": source}, "keyFile": {"configured": key}},
            "updateCheck": {"enabled": {"value": False, "source": "default"}}, "maintenance": {"enabled": {"value": True}, "requireReauth": {"value": True}, "requireTotp": {"value": True}, "reauthSeconds": {"value": 300}}}


def order(**extra):
    return {"enabled": True, "keyConfigured": True, "pending": None, "last": None, **extra}


class Sim:
    absent = False  # a server that predates the block
    value = False
    source = "default"
    key = True
    state = None  # the body of GET /api/admin/operator-pin
    puts: list = []
    logins: list = []
    resets: list = []
    refuse = None  # (status, body) for the next PUT
    reset_answer = (202, {"ordered": True, "counter": 1, "orderedAt": "T"})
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
        if self.path == "/api/admin/server-config":
            self.answer(200, {"success": True} if Sim.absent else config(Sim.value, Sim.source, Sim.key))
        elif self.path == "/api/admin/operator-pin":
            self.answer(*((200, Sim.state or order(keyConfigured=Sim.key)) if Sim.value else (404, {"error": "Not found"})))
        else:
            self.answer(404, {"error": "Not found"})

    def do_POST(self):
        if self.path == "/api/login":
            Sim.logins.append(self.body())
            self.answer(Sim.login_status, {"success": Sim.login_status == 200})
        elif self.path == "/api/admin/operator-pin/reset":
            Sim.resets.append(self.body())
            self.answer(*Sim.reset_answer)
        else:
            self.answer(404, {"error": "Not found"})

    def do_PUT(self):
        body = self.body()
        Sim.puts.append(body)
        if Sim.refuse:
            self.answer(*Sim.refuse)
            return
        Sim.value = body.get("operatorPin", {}).get("enabled", Sim.value)
        self.answer(200, {"success": True, "appliesOnRestart": False, "warnings": ["operator_pin_on"] if Sim.value else []})


def logic():
    check("the state with its source and the key", [op.parse_switch(config(*a)) for a in ((True, "config", True), (False, "default", False), (True, "env", True))],
          [{"enabled": True, "source": "config", "keyConfigured": True, "locked": False}, {"enabled": False, "source": "default", "keyConfigured": False, "locked": False},
           {"enabled": True, "source": "env", "keyConfigured": True, "locked": True}])
    junk = (None, "x", 3, [], {}, {"operatorPin": None}, {"operatorPin": {}}, {"operatorPin": {"enabled": {"value": "yes", "source": "config"}}},
            {"operatorPin": {"enabled": {"value": True, "source": "other"}}})
    check("an answer without the block, or with it damaged, is no state", [op.parse_switch(x) for x in junk], [None] * len(junk))
    check("the state of the order", (op.parse_order(order()), op.parse_order(order(pending={"counter": 4, "orderedAt": "now"}, last={"counter": 3, "result": "applied", "at": "before"}))),
          ({"keyConfigured": True, "pending": None, "last": None},
           {"keyConfigured": True, "pending": {"counter": 4, "orderedAt": "now"}, "last": {"counter": 3, "result": "applied", "at": "before"}}))
    check("what does not have the shape of an order part is dropped", op.parse_order(order(last={"counter": 3, "result": "exploded", "at": "x"}, pending={"counter": "x"})),
          {"keyConfigured": True, "pending": None, "last": None})
    check("an answer that is not the state of the order", [op.parse_order(x) for x in (None, "x", [], {}, {"enabled": True}, {"enabled": "yes", "keyConfigured": True})], [None] * 6)
    off, on = op.parse_switch(config(False)), op.parse_switch(config(True, "config"))
    check("the confirmation is asked only when turning the switch on", (op.needs_confirmation(True, off), op.needs_confirmation(True, on), op.needs_confirmation(False, on),
                                                                      op.needs_confirmation(False, off), op.needs_confirmation(True, None)), (True, False, False, False, True))
    check("the body of the switch carries confirm exactly when turning it on", (op.switch_body(True), op.switch_body(False), op.switch_body("yes"), op.switch_body(None)),
          ({"operatorPin": {"enabled": True, "confirm": True}}, {"operatorPin": {"enabled": False}}, None, None))
    check("the code is six digits exactly", ([op.code_ready(c) for c in ("123456", " 123456 ", "", "12345", "1234567", "abcdef", "12 456", "ABCD-EFGH", None)]),
          [True, True, False, False, False, False, False, False, False])
    check("the body of the order is the confirmation and the code", (op.reset_body(" 123456 "), op.reset_body("12345"), op.reset_body(None)), ({"confirm": True, "code": "123456"}, None, None))
    check("each way a read of the switch can end", [op.classify_read(x)[0] for x in (None, (404, {}), (403, {}), (401, {}), (500, None), (200, {"success": True}), (200, config()))],
          ["network", "unsupported", "forbidden", "forbidden", "unsupported", "unsupported", "ok"])
    check("each way a read of the order can end", [op.classify_order(x)[0] for x in (None, (404, {}), (403, {}), (500, None), (200, {}), (200, order()))],
          ["network", "off", "forbidden", "unsupported", "unsupported", "ok"])
    check("each way a save of the switch can end", [op.classify_save(x)[0] for x in (
        None, (403, {"code": "REAUTH_REQUIRED"}), (403, {"code": "SECOND_FACTOR_REQUIRED"}), (403, {"code": "SECOND_FACTOR_NOT_SET_UP"}), (403, {}), (401, {}), (409, {}), (400, {"error": "x"}),
        (500, None), (200, {"success": True}))],
          ["network", "reauth", "second_factor", "second_factor_missing", "forbidden", "forbidden", "locked", "refused", "refused", "ok"])
    check("the warnings of the server travel with a good answer", (op.classify_save((200, {"warnings": ["operator_pin_on", 3]})), op.classify_save((200, {"warnings": "x"}))),
          (("ok", ["operator_pin_on"]), ("ok", [])))
    check("each way the order can end", [op.classify_reset(x) for x in (
        None, (202, {"counter": 7}), (202, {}), (429, {}), (404, {}), (409, {"code": "ORDER_PENDING"}), (409, {"code": "KEY_NOT_SET"}), (403, {"code": "TOTP_INVALID"}),
        (403, {"code": "REAUTH_REQUIRED"}), (403, {"code": "SECOND_FACTOR_REQUIRED"}), (403, {"code": "SECOND_FACTOR_NOT_SET_UP"}), (403, {}), (401, {}), (400, {}), (500, None))],
          [("network", 0), ("ok", 7), ("ok", 0), ("wait", 0), ("off", 0), ("busy", 0), ("no_key", 0), ("code_invalid", 0), ("reauth", 0), ("second_factor", 0), ("second_factor_missing", 0),
           ("forbidden", 0), ("forbidden", 0), ("refused", 0), ("refused", 0)])
    view = op.view(op.parse_switch(config(True, "env", False)), op.parse_order(order(keyConfigured=False)), "", False, "", "", "")
    check("fixed by the environment: shown on, locked, no toggle, the key is missing and the order cannot be given",
          (view["enabled"], view["canToggle"], view["locked"] != "", view["noKey"] != "", view["canOrder"]), (True, False, True, True, False))
    check("not loaded without a state", op.view(None, None, "unsupported", False, "", "", ""), {"loaded": False, "failure": "unsupported"})
    pending = op.view(op.parse_switch(config(True, "config")), op.parse_order(order(pending={"counter": 5, "orderedAt": "T1"})), "", False, "", "", "")
    check("an order that waits for the display shows and keeps the button off", (pending["orderText"], pending["canOrder"]), (_("OPIN_PENDING", counter=5, at="T1"), False))
    last = op.view(op.parse_switch(config(True, "config")), op.parse_order(order(last={"counter": 4, "result": "replay", "at": "T0"})), "", False, "", "", "")
    check("the last result shows and the button is on", (last["orderText"], last["canOrder"]), (_("OPIN_LAST", result=_("OPIN_RESULT_REPLAY"), counter=4, at="T0"), True))
    # the texts: every key the code can ask for is in the eight languages with the same placeholders
    source = Path("hydra_suite/panel_logic/operator_pin.py").read_text(encoding="utf-8")
    wanted = {k for k in re.findall(r'"(OPIN_[A-Z_]+)"', source)}
    wanted |= {"OPIN_ERROR_" + k.upper() for k in op.SAVE_FAILURES} | {"OPIN_SOURCE_" + k.upper() for k in op.SOURCES} | {"OPIN_RESULT_" + k.upper() for k in op.RESULTS}
    wanted |= {"OPIN_RESET_ERROR_" + k.upper() for k in op.RESET_FAILURES if k != "wait"} | {"OPIN_SAVED_ON", "OPIN_SAVED_OFF", "OPIN_SAVED_SENT"}
    wanted -= {"OPIN_ERROR_", "OPIN_SOURCE_", "OPIN_RESULT_", "OPIN_RESET_ERROR_", "OPIN_SAVED_"}
    tables = {}
    for language in sorted(Path("language").glob("*.lng")):
        tables[language.name] = dict(re.findall(r"^([A-Z0-9_]+)=(.*)$", language.read_text(encoding="utf-8"), re.M))
        check(f"{language.name} has every text of the operator PIN order", sorted(wanted - set(tables[language.name])), [])
    placeholders = lambda text: sorted(re.findall(r"\{[a-z_]+\}", text))  # noqa: E731
    english = tables["english.lng"]
    for name, table in tables.items():
        check(f"{name}: same placeholders as English, none empty, none left in English",
              [k for k in english if k.startswith("OPIN_") and (not table.get(k, "").strip() or placeholders(table[k]) != placeholders(english[k])
                                                               or (name != "english.lng" and len(english[k]) > 30 and table[k] == english[k]))], [])
    pt = " ".join(v for k, v in tables["portuguese.lng"].items() if k.startswith("OPIN_")).lower()
    check("the Portuguese is the European one", [w for w in ("arquivo", "tela", "celular", "baixar", "você", "senha") if w in pt], [])
    check("every key of English is used by the code", sorted(k for k in english if k.startswith("OPIN_") and k not in wanted), [])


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
    view = lambda: bridge.operatorPinView  # noqa: E731

    Sim.absent, Sim.value, Sim.source, Sim.key, Sim.state = True, False, "default", True, None
    run(bridge._refresh_operator_pin())
    check("screen: a server without the block shows nothing", (view()["loaded"], view()["failure"]), (False, "unsupported"))

    Sim.absent = False
    run(bridge._refresh_operator_pin())
    check("screen: off by default, with its source and without the order", (view()["loaded"], view()["enabled"], view()["canToggle"], view()["status"], view()["orderShown"], view()["canOrder"]),
          (True, False, True, _("OPIN_STATUS_OFF") + " " + _("OPIN_SOURCE_DEFAULT"), False, False))

    Sim.puts = []
    bridge.setOperatorPin(True)
    check("screen: turning it on asks first and sends nothing", (view()["confirm"], Sim.puts), (_("OPIN_CONFIRM_ON"), []))
    bridge.cancelOperatorPin()
    check("screen: cancelling sends nothing", (view()["confirm"], Sim.puts), ("", []))

    # the server asks for the password and the code (the switches of the card are read)
    bridge._ug_switches = {"look": False, "apply": True, "requireReauth": True, "requireTotp": True, "reauthSeconds": 300}
    bridge.setOperatorPin(True)
    check("screen: the password and code fields show in the confirmation", (view()["needsPassword"], view()["needsAccountCode"]), (True, True))
    run(bridge._turn_on_operator_pin("", ""))
    check("screen: without the password nothing is sent and the question stays", (Sim.puts, view()["confirm"] != ""), ([], True))
    Sim.login_status, Sim.logins = 401, []
    run(bridge._turn_on_operator_pin("wrong", "123456"))
    check("screen: a wrong password sends nothing, says so and keeps the question", (Sim.puts, view()["message"], view()["confirm"] != ""), ([], _("UPDGUARD_REAUTH_INVALID"), True))
    Sim.login_status, Sim.logins = 200, []
    run(bridge._turn_on_operator_pin("good-pass", "123456"))
    check("screen: the password is proven, then the change goes with its confirmation", (Sim.logins, Sim.puts),
          ([{"username": "ana", "password": "good-pass", "totp": "123456"}], [{"operatorPin": {"enabled": True, "confirm": True}}]))
    check("screen: done, on, the question closed, the order shown and the state read again", (view()["done"], view()["enabled"], view()["confirm"], view()["message"], view()["orderShown"]),
          (_("OPIN_SAVED_ON"), True, "", "", True))
    check("screen: with the key and no order given the button is on", (view()["canOrder"], view()["orderText"]), (True, _("OPIN_LAST_NONE")))

    Sim.key, Sim.puts = False, []
    run(bridge._refresh_operator_pin())
    check("screen: no key on the server: a warning and the button is off", (view()["noKey"], view()["canOrder"]), (_("OPIN_NO_KEY"), False))
    Sim.key = True
    run(bridge._refresh_operator_pin())

    # the order
    bridge._ug_switches = None
    Sim.logins, Sim.resets = [], []
    bridge.askOperatorPinReset()
    check("screen: the button asks first and sends nothing", (view()["resetConfirm"], Sim.logins, Sim.resets), (_("OPIN_RESET_CONFIRM"), [], []))
    run(bridge._order_operator_pin_reset("", "123456"))
    run(bridge._order_operator_pin_reset("good-pass", "12345"))
    check("screen: without the password or with a code that is not six digits nothing is sent", (Sim.logins, Sim.resets, view()["resetConfirm"] != ""), ([], [], True))
    Sim.login_status = 401
    run(bridge._order_operator_pin_reset("wrong", "123456"))
    check("screen: a wrong password sends no order, says so and keeps the question", (Sim.resets, view()["message"], view()["resetConfirm"] != ""), ([], _("UPDGUARD_REAUTH_INVALID"), True))
    Sim.login_status, Sim.logins = 200, []
    Sim.state = order(pending={"counter": 1, "orderedAt": "T"})
    run(bridge._order_operator_pin_reset("good-pass", "123456"))
    check("screen: the sign-in with both comes first, then the exact body of the order", (Sim.logins, Sim.resets),
          ([{"username": "ana", "password": "good-pass", "totp": "123456"}], [{"confirm": True, "code": "123456"}]))
    check("screen: done, the question closed, the order shown as waiting and the button off", (view()["done"], view()["resetConfirm"], view()["orderText"], view()["canOrder"]),
          (_("OPIN_SAVED_SENT"), "", _("OPIN_PENDING", counter=1, at="T"), False))
    bridge.askOperatorPinReset()
    check("screen: while an order waits the button asks nothing", view()["resetConfirm"], "")

    Sim.state = None
    run(bridge._refresh_operator_pin())
    for label, answer, expected, stays in (
        ("a wrong code", (403, {"code": "TOTP_INVALID"}), _("OPIN_RESET_ERROR_CODE_INVALID"), True),
        ("a refused sign-in of the server", (403, {"code": "REAUTH_REQUIRED"}), _("OPIN_RESET_ERROR_REAUTH"), True),
        ("too many wrong codes", (429, {}), _("UPDGUARD_REAUTH_LOCKED"), True),
        ("an order already waiting", (409, {"code": "ORDER_PENDING"}), _("OPIN_RESET_ERROR_BUSY"), False),
        ("no key on the server", (409, {"code": "KEY_NOT_SET"}), _("OPIN_RESET_ERROR_NO_KEY"), False),
        ("the switch off on the server", (404, {}), _("OPIN_RESET_ERROR_OFF"), False),
    ):
        Sim.reset_answer, Sim.resets = answer, []
        bridge.askOperatorPinReset()
        run(bridge._order_operator_pin_reset("good-pass", "123456"))
        check(f"screen: {label} has its sentence", (view()["message"], view()["done"], view()["resetConfirm"] != ""), (expected, "", stays))
        bridge.cancelOperatorPinReset()

    # the switch: turning it off, the refusals, a locked switch
    Sim.reset_answer = (202, {"ordered": True, "counter": 1, "orderedAt": "T"})
    Sim.puts = []
    bridge.setOperatorPin(False)
    run(asyncio.sleep(0.5))  # the change goes out on its own task
    check("screen: turning it off asks nothing and sends no confirmation", (view()["confirm"], Sim.puts), ("", [{"operatorPin": {"enabled": False}}]))
    check("screen: done, off, and the order is gone", (view()["done"], view()["enabled"], view()["orderShown"]), (_("OPIN_SAVED_OFF"), False, False))
    for label, refuse, expected in (
        ("not an administrator", (403, {"error": "forbidden"}), _("OPIN_ERROR_FORBIDDEN")),
        ("the environment fixes it", (409, {"error": "locked"}), _("OPIN_ERROR_LOCKED")),
        ("the server refuses it", (400, {"error": "x"}), _("OPIN_ERROR_REFUSED")),
    ):
        Sim.refuse, Sim.puts = refuse, []
        run(bridge._save_operator_pin(False))
        check(f"screen: {label} has its sentence", (view()["message"], view()["done"]), (expected, ""))
    Sim.refuse = (403, {"error": "x", "code": "REAUTH_REQUIRED"})
    bridge._ug_switches, bridge._ug_revealed = None, {}
    bridge.setOperatorPin(True)
    run(bridge._turn_on_operator_pin("", ""))
    check("screen: the server asks for the password after all: its field shows and the question stays", (view()["needsPassword"], view()["confirm"] != "", view()["message"]),
          (True, True, _("SELFUPD_START_REAUTH")))
    Sim.refuse = None
    bridge.cancelOperatorPin()
    bridge._ug_revealed = {}

    Sim.source, Sim.value, Sim.puts = "env", True, []
    run(bridge._refresh_operator_pin())
    check("screen: fixed by the environment of the server: locked", (view()["enabled"], view()["canToggle"], view()["locked"] != ""), (True, False, True))
    bridge.setOperatorPin(False)
    check("screen: a locked switch sends nothing", Sim.puts, [])

    controller._active_id = None
    run(bridge._refresh_operator_pin())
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
    print(f"{failures} failed checks of the operator PIN order")
    return failures


def main() -> int:
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)
    loop = SteadyLoop(app)
    asyncio.set_event_loop(loop)
    return 1 if run(loop) else 0


if __name__ == "__main__":
    raise SystemExit(main())
