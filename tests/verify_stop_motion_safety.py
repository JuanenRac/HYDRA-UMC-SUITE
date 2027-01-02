# =============================================================================
# HYDRA-UMC SUITE - tests/verify_stop_motion_safety.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# What a STOP, a slider, a second press and a change of server may and may not do, with the real connection and bridge and no server:
# every request is recorded by a double of HydraConnection._http.
# Run headless: QT_QPA_PLATFORM=offscreen.
# =============================================================================
import asyncio
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, ".")
sys.path.insert(0, "tests")

import httpx
from steady_qasync_loop import SteadyLoop
from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication

import qt_suite as qs
from hydra_suite import access, crash_log, i18n, kinematic_data, reach
from hydra_suite.app import StopAllSummary, SuiteController, describe_stop_all
from hydra_suite.models import HydraState, ServerInfo
from hydra_suite.net import client as client_module
from hydra_suite.net import discovery, tls_pin
from hydra_suite.panel_logic import server_security, tool_arms, twin_feed
from hydra_suite.net.client import HydraConnection, describe_rejection, link_age_warning_s

failures = 0


def check(label, actual, expected):
    global failures
    if actual != expected:
        print(f"FAIL {label}: expected {expected!r}, got {actual!r}")
        failures += 1
    else:
        print(f"ok   {label}")


def tree(combined=None):
    robots = [{"id": 1, "name": "A", "combinedWith": combined or [], "joints": {f"j{i}": 0.0 for i in range(1, 7)}}, {"id": 2, "name": "B", "joints": {}}]
    return {"activeControllerId": "c1", "controllers": [{"id": "c1", "robots": robots}]}


def connection(host="10.0.0.9", combined=None):
    conn = HydraConnection(ServerInfo(host=host, port=3000, username="ana", password="pw"))
    conn.role = "admin"
    conn.state = HydraState(tree(combined))
    conn._ws = object()
    conn.sent = []
    conn.fail = 0

    async def fake_http(method, path, **kwargs):
        conn.sent.append((method, path, kwargs.get("json"), kwargs.get("timeout")))
        if conn.fail:
            conn.fail -= 1
            raise httpx.ConnectTimeout("")
        return httpx.Response(200, json={"success": True})

    conn._http = fake_http
    return conn


def jog_params(value):
    return {"axis": "x", "amount": 0, "target": "robot", "joints": {"j1": value}}


async def network():
    access.MODES.modes.clear()
    access.MODES.default_mode = "live"
    client_module.STOP_ALL_RETRY_DELAY_S = 0.01
    set_j1 = lambda r: r.set_joint("j1", 15.0)

    conn = connection()
    await conn.send_command(1, "jog", jog_params(15), set_j1, debounce_ms=30)
    await conn.send_command(1, "stop")
    await asyncio.sleep(0.1)
    check("stop: a jog still waiting never leaves", [s[2]["command"] for s in conn.sent], ["stop"])
    check("stop: and its local change is undone", conn.state.active_controller.robot_by_id("1").joints["j1"], 0.0)

    conn = connection()
    await conn.send_command(1, "jog", jog_params(15), set_j1, debounce_ms=30)
    await conn.stop_all()
    await asyncio.sleep(0.1)
    check("global stop: a jog still waiting never leaves", [s[1] for s in conn.sent], ["/api/stop-all"])

    conn = connection(combined=[2])
    await conn.send_command(2, "jog", jog_params(15), None, debounce_ms=30)
    await conn.send_command(1, "stop")
    await asyncio.sleep(0.1)
    check("stop: it also drops the move of a combined robot", [s[2]["command"] for s in conn.sent], ["stop"])

    conn = connection()
    waiting = asyncio.ensure_future(conn.send_command(1, "jog", jog_params(15), None, debounce_ms=200))
    await waiting
    await asyncio.sleep(0.02)
    await conn.send_command(2, "stop")
    await asyncio.sleep(0.3)
    check("stop: the move of an unrelated robot still leaves", sorted(s[2]["command"] for s in conn.sent), ["jog", "stop"])
    check("stop: a move keeps the number it had when asked", conn.sent[1][2]["seq"] < conn.sent[0][2]["seq"], True)

    conn = connection()
    conn.state.active_controller.robot_by_id("1").start_playing()
    stop_local = lambda r: r.stop_playing()
    conn.fail = 2
    await conn.send_command(1, "stop", None, stop_local)
    robot = conn.state.active_controller.robot_by_id("1")
    check("stop: unanswered, it is retried once with the short deadline", [(s[2]["command"], s[3]) for s in conn.sent], [("stop", client_module.STOP_ALL_TIMEOUT_S)] * 2)
    check("stop: unanswered, the robot is not shown stopped and stays unconfirmed", (robot.is_playing, conn.stop_unconfirmed), (True, {1}))
    await conn.send_command(1, "stop", None, stop_local)
    check("stop: answered, the robot is shown stopped", (robot.is_playing, conn.stop_unconfirmed), (False, set()))

    conn = connection()
    conn._last_payload_json = json.dumps(conn.state.raw, sort_keys=True)
    conn.state.raw["controllers"][0]["heatedBed"] = {"ssrActive": False}
    conn._apply_robot_delta({"controllerId": "c1", "robotId": 1, "patch": {"name": "A2"}})
    pushed = []

    async def save(payload):
        pushed.append(payload)
        return httpx.Response(200, json={})

    conn._save_settings_tree = save
    await conn.push_state()
    check("settings: a change waiting while a partial update arrives is still sent", len(pushed), 1)

    conn = connection()
    await conn.release_stop()
    check("release: it asks the release route", [(s[0], s[1]) for s in conn.sent], [("POST", "/api/stop-all/release")])
    refusal = httpx.Response(423, json={"error": "on", "code": "global-stop-latched"})
    check("release: the refusal has its own words", describe_rejection(refusal, "X"), i18n._("MSG_NET_REJ_LATCHED", what="X"))
    check("release: and its own code", access.failure_code_for(423, "global-stop-latched"), "stop_latched")


async def stop_paths():
    access.MODES.modes.clear()
    access.MODES.default_mode = "live"

    conn = connection()
    conn._ws = None  # the push channel is being opened again
    await conn.send_command(1, "stop", None, lambda r: r.stop_playing())
    check("stop: it leaves while the connection is being opened again", [s[2]["command"] for s in conn.sent], ["stop"])

    conn = connection()

    async def latched(method, path, **kwargs):
        return httpx.Response(423, json={"error": "on", "code": "global-stop-latched"}, request=httpx.Request(method, "http://s" + path))

    conn._http = latched
    errors = []
    conn.error.connect(errors.append)
    before = conn.state.active_controller.robot_by_id("1").joints.get("j1", 0.0)
    await conn.send_command(1, "jog", jog_params(15), lambda r: r.set_joint("j1", 15.0))
    after = conn.state.active_controller.robot_by_id("1").joints.get("j1", 0.0)
    check("latched: a refused move is put back and said", (after, len(errors)), (before, 1))

    conn = connection()
    await conn.send_command(1, "speed", {"speed": 40}, None, debounce_ms=30)
    await conn.send_command(1, "speed", {"acceleration": 20}, None, debounce_ms=30)
    await asyncio.sleep(0.1)
    sent = sorted(name for s in conn.sent for name in s[2]["params"])
    check("throttle: a speed and an acceleration asked together both leave", sent, ["acceleration", "speed"])

    # The stop of every robot one by one: a slow answer for one robot does not hold back the next stop, and no output goes first.
    conn = connection()
    conn.state.active_controller.robot_by_id("1").raw["valves"] = [True]
    order = []

    async def slow_first(method, path, **kwargs):
        command = kwargs.get("json", {}).get("command")
        order.append((path, command))
        if path == "/api/robot/1/command" and command == "stop":
            await asyncio.sleep(0.1)
        return httpx.Response(200, json={"success": True})

    conn._http = slow_first
    result = await conn._stop_robots_one_by_one()
    check("one by one: every stop leaves before any output", [c for _p, c in order], ["stop", "stop", "valve"])
    check("one by one: it never claims the server saved or latched the stop", (result.persisted, result.is_clean), (False, False))
    headline, details, severity = describe_stop_all(StopAllSummary("done", {"s": result}))
    check("one by one: said once, and as not clean", (details, severity), ([i18n._("STOP_ALL_ONE_BY_ONE", server="s")], "error"))

    # An answer that is not a success is not a stop.
    conn = connection()

    async def redirected(method, path, **kwargs):
        return httpx.Response(302, headers={"location": "http://elsewhere/"})

    conn._http = redirected
    result = await conn._stop_robots_one_by_one()
    check("one by one: a redirect is not a stop", (result.stopped_count, result.failed_count), (0, 2))
    await conn.send_command(1, "stop")
    check("stop: a redirect leaves it unconfirmed", conn.stop_unconfirmed, {1})

    # An expired session is renewed, but a STOP does not wait for a renewal that hangs.
    saved = client_module.STOP_ALL_TIMEOUT_S, client_module.httpx.AsyncClient.request
    client_module.STOP_ALL_TIMEOUT_S = 0.1

    async def expired(self, method, url, **kwargs):
        return httpx.Response(401, json={"error": "expired"})

    async def hanging(stale_token):
        await asyncio.sleep(30)
        return False

    client_module.httpx.AsyncClient.request = expired
    conn = HydraConnection(ServerInfo(host="10.0.0.9", port=3000))
    conn._token = "old"
    conn._renew_session = hanging
    loop = asyncio.get_event_loop()
    started = loop.time()
    result = await conn.stop_all()
    check("stop: a hanging renewal does not hold it", (loop.time() - started < 15.0, result.confirmed), (True, False))

    # The same requests share one certificate context instead of loading the authorities each time.
    seen = []
    real_client = client_module.httpx.AsyncClient

    def recording(*args, **kwargs):
        seen.append(kwargs.get("verify"))
        return real_client(*args, **kwargs)

    client_module.httpx.AsyncClient = recording
    await conn._http("GET", "/x", timeout=0.1)
    await conn._http("GET", "/x", timeout=0.1)
    client_module.httpx.AsyncClient = real_client
    check("http: the certificate context is loaded once", (len({id(v) for v in seen}), seen[0] is True), (1, False))
    client_module.STOP_ALL_TIMEOUT_S, client_module.httpx.AsyncClient.request = saved

    # A pin that cannot be read is a server that cannot be reached, not a crash.
    conn = HydraConnection(ServerInfo(host="10.0.0.9", port=3000))

    def broken():
        raise tls_pin.PinError("not a certificate")

    conn._tls_verify = broken
    result = await conn.stop_all()
    check("stop: an unreadable pin is reported as not confirmed", (result.confirmed, "not a certificate" in result.reason), (False, True))


async def accounts_and_servers():
    saved = HydraConnection.connect, HydraConnection.disconnect
    connects = []

    async def fake_connect(self):
        connects.append((self.info.username, self.info.password, self._token, self.role))

    async def fake_disconnect(self):
        pass

    HydraConnection.connect, HydraConnection.disconnect = fake_connect, fake_disconnect
    controller = SuiteController()
    controller.add_server(ServerInfo(host="10.0.0.3", port=3000, username="ana", password="old"))
    await asyncio.sleep(0.02)
    conn = controller.connections["10.0.0.3:3000"]
    conn._token, conn._refresh_token, conn.role = "t", "r", "admin"
    controller.add_server(ServerInfo(host="10.0.0.3", port=3000, username="bob", password="new"))
    await asyncio.sleep(0.02)
    check("add again: new credentials replace the old ones and sign in again", connects[-1], ("bob", "new", None, None))
    controller.add_server(ServerInfo(host="10.0.0.3", port=3000))
    await asyncio.sleep(0.02)
    check("add again: without credentials nothing changes", (len(connects), conn.info.username), (2, "bob"))

    qs.save_config = lambda updates: True
    bridge = qs.SuiteQtBridge(controller)
    conn._token, conn._refresh_token, conn.role = "t", "r", "admin"
    bridge.saveServerCredentials("10.0.0.3:3000", "eve", "wrong", False)
    await asyncio.sleep(0.02)
    check("credentials changed: nothing of the previous session is kept", (conn._token, conn._refresh_token, conn.role), (None, None, None))

    states, statuses = [], []
    controller.active_state_changed.connect(lambda state: states.append(len(state.controllers)))
    controller.active_status_changed.connect(statuses.append)
    controller.remove_server("10.0.0.3:3000")
    await asyncio.sleep(0.02)
    check("last server removed: the screens get an empty state", (states[-1:], statuses[-1:]), ([0], ["disconnected"]))
    HydraConnection.connect, HydraConnection.disconnect = saved


def config_checks():
    saved = i18n.CONFIG_FILE_PATH, i18n.damaged_config_path
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "hydra_suite_config.json"
        i18n.CONFIG_FILE_PATH, i18n.damaged_config_path = path, None
        i18n.save_config({"language": "spanish"})
        i18n.save_config({"tile": 2})
        path.write_text('{"language": "spa', encoding="utf-8")
        check("damaged settings: the last good copy is used", i18n.load_config().get("language"), "spanish")
        kept = i18n.damaged_config_path
        check("damaged settings: the damaged file is kept aside", (kept is not None and kept.read_text(encoding="utf-8")), '{"language": "spa')
        i18n.save_config({"tile": 3})
        check("damaged settings: a later save keeps what was good", (i18n.load_config().get("language"), i18n.load_config().get("tile")), ("spanish", 3))
    i18n.CONFIG_FILE_PATH, i18n.damaged_config_path = saved


async def works_and_moves():
    access.MODES.modes.clear()
    qs.save_config = lambda updates: True
    qs.load_config = lambda: {}
    controller = SuiteController()
    bridge = qs.SuiteQtBridge(controller)
    conn = connection("10.0.0.4")
    controller.connections = {"a": conn}
    controller.set_active("a")
    bridge._on_robot_state_changed(conn.state)
    sent, asked, played = [], [], []
    controller.send_robot_command = lambda *a, **kw: sent.append((a[0], a[1]))
    bridge.combinedConfirmRequested.connect(lambda title, body, label: asked.append(body))

    work = [{"motionType": "model-joints", **{f"j{i}": 10.0 for i in range(1, 7)}}]
    answer = {"value": (200, work), "then": lambda: None}

    async def fetch(folder, name):
        answer["then"]()
        return answer["value"]

    conn.fetch_work_file = fetch

    answer["then"] = lambda: bridge.selectRobot("2")
    await bridge._import_work("a.json")
    check("work: asked for one robot, it does not land on the one chosen meanwhile", (bridge._selected_robot_id, bridge._trajectory_points), ("2", []))

    bridge.selectRobot("1")
    first_answer = asyncio.Event()

    async def slow_then_fast(folder, name):
        if name == "old.json":
            await first_answer.wait()
        return (200, [{"motionType": "model-joints", **{f"j{i}": 1.0 if name == "old.json" else 2.0 for i in range(1, 7)}}])

    conn.fetch_work_file = slow_then_fast
    older = asyncio.ensure_future(bridge._import_work("old.json"))
    await asyncio.sleep(0.01)
    await bridge._import_work("new.json")
    first_answer.set()
    await older
    check("work: a slow older answer does not replace the newer one", (bridge._work_loaded, bridge._trajectory_points[0]["j1"]), ("new.json", 2.0))
    check("work: the list says which one it holds", "new.json" in bridge.loadedWorkText, True)

    bridge.playSelectedRobot()
    check("work: play says the list was never sent", "new.json" in bridge._notice_text, True)
    bridge.extras._send_points = bridge.extras._send_points  # the real one
    bridge._edit_robot = lambda *a, **kw: None
    bridge.extras._send_points()
    bridge.dismissNotice()
    bridge.playSelectedRobot()
    check("work: and nothing once it was sent", bridge._notice_text, "")

    conn.fetch_work_file = fetch
    answer["value"], answer["then"] = None, lambda: None
    await bridge._import_work("broken.json")
    check("work: a failed load leaves no points of the previous one", (bridge._work_loaded, bridge._trajectory_points), ("", []))
    bridge.recordTrajectoryPoint()
    await bridge._import_work("broken.json")
    check("work: points recorded by hand stay", len(bridge._trajectory_points), 1)

    # A point whose wrist does not fit the model is said and asked about before it is loaded.
    offers = []
    bridge.workScaleOffered.connect(lambda title, body, label: offers.append(title))
    conn.state.active_controller.robot_by_id("1").raw["model"] = "Parol6 (6-DOF)"
    x, y, z = reach.forward("Parol6 (6-DOF)", 0.0, -20.0, 20.0)

    async def turned_wrist(folder, name):
        return (200, [{"x": x, "y": y, "z": z, "a": 170, "b": 0, "c": 0}])

    conn.fetch_work_file = turned_wrist
    bridge._drop_loaded_work()
    await bridge._import_work("wrist.json")
    check("work: a wrist cut short is asked about, not loaded", (offers, bridge._work_loaded), ([i18n._("TITLE_WORK_WRIST")], ""))
    await bridge._import_work("wrist.json", 1.0, True, True)
    check("work: and loaded once accepted", bridge._work_loaded, "wrist.json")
    conn.state.active_controller.robot_by_id("1").raw.pop("model", None)
    bridge._drop_loaded_work()
    conn.fetch_work_file = fetch

    # Going to a point that is far is asked about first, with the size of the move.
    bridge._trajectory_points = [{**{f"j{i}": 0.0 for i in range(1, 7)}, "j2": 90.0, "_time": ""}]
    sent.clear()
    asked.clear()
    bridge.applyTrajectoryPoint(0)
    check("go to point: a long move waits for a yes", (sent, len(asked), "J2" in asked[-1] and "90" in asked[-1]), ([], 1, True))
    bridge.confirmCombined()
    check("go to point: and goes once confirmed", sent, [("1", "jog")])
    bridge._trajectory_points[0]["j2"] = 10.0
    sent.clear()
    bridge.applyTrajectoryPoint(0)
    check("go to point: a short one goes at once", (sent, len(asked)), ([("1", "jog")], 1))

    # The confirmation of a preview is about the robot it was shown for.
    played.clear()
    bridge.playSelectedRobot = lambda: played.append(bridge._selected_robot_id)
    bridge.extras._ask("play", {"points": [], "problems": []} if False else bridge.extras._report_for([], None))
    bridge.selectRobot("2")
    bridge.extras.confirmPreview()
    check("preview: it does not play another robot", played, [])
    bridge.extras._ask("play", bridge.extras._report_for([], None))
    bridge.extras.confirmPreview()
    check("preview: it plays the robot it was shown for", played, ["2"])

    # Turning the latch of the global stop off is confirmed.
    bridge._security_state = {"safety": {"latchGlobalStop": {"value": True, "source": "config"}, "publishGlobalStop": {"value": True, "source": "config"}}}
    check("latch: turning it off is asked", bridge.safetyConfirmation(False, "", False).get("title"), i18n._("TITLE_SECURITY_LATCH_OFF"))
    check("latch: keeping it on is not", bridge.safetyConfirmation(False, "", True), {})


async def cameras_and_panels():
    qs.save_config = lambda updates: True
    controller = SuiteController()
    bridge = qs.SuiteQtBridge(controller)
    conn = connection("10.0.0.5")
    controller.connections = {"a": conn}
    controller.set_active("a")
    moves, answers = [], []

    async def send_ptz(camera_id, host, username, password, pan, tilt, zoom):
        moves.append((host, pan))
        await asyncio.sleep(0.01)
        return answers.pop(0) if answers else (200, {"ok": True})

    conn.send_ptz = send_ptz

    class Camera:
        ip_host, ip_username, ip_password = "cam", "u", "p"

    bridge._current_camera = lambda camera_id: Camera()
    qs.PTZ_STOP_RETRY_S = 0.01
    bridge.sendCameraPtz(3, 60, 0, 0)
    bridge._current_camera = lambda camera_id: None  # the list changed while the button was held
    answers.extend([(200, {"ok": True}), (500, {"error": "busy"})])
    bridge.stopCameraPtz(3)
    await asyncio.sleep(0.2)
    check("camera: the stop goes where the move went, in order, and is retried", moves, [("cam", 60), ("cam", 0), ("cam", 0)])
    check("camera: and no error stays once it was accepted", bridge.cameraPtzErrors, {})
    bridge.stopCameraPtz(3)
    await asyncio.sleep(0.05)
    check("camera: nothing is sent to a camera that was not moving", len(moves), 3)

    told = []
    bridge.securityChanged.connect(lambda: told.append(1))
    bridge.changed.emit()
    told.clear()
    bridge.changed.emit()
    bridge.changed.emit()
    check("security panel: an unchanged state does not put back what is typed", len(told), 0)
    bridge._security_error = "x"
    bridge.changed.emit()
    check("security panel: a change is told", len(told), 1)


async def admin_of_one_server():
    qs.save_config = lambda updates: True
    controller = SuiteController()
    bridge = qs.SuiteQtBridge(controller)
    first, second = connection("10.0.0.6"), connection("10.0.0.7")
    controller.connections = {"a": first, "b": second}
    controller.set_active("a")
    await asyncio.sleep(0.05)
    bridge._totp_recovery, bridge._users_rows = ["code"], [{"name": "first"}]
    bridge._admin_server_info = {"hostname": "first"}
    metrics = []
    controller.active_metrics_changed.connect(metrics.append)

    async def late_logs(lines):
        controller.set_active("b")
        return 200, {"lines": ["secret of the first server"]}

    async def late_clients():
        return 200, {"clients": [{"ip": "first"}]}

    controller.set_active("b")
    check("admin: nothing of the previous server stays, recovery codes included", (bridge._totp_recovery, bridge._users_rows, bridge._admin_server_info), ([], [], {}))
    check("server changed: the measurements of the previous one are emptied", metrics[-1:], [{}])
    controller.set_active("a")
    await asyncio.sleep(0.05)
    first.fetch_admin_logs = late_logs
    bridge._admin_logs_all_lines = []
    await bridge._refresh_admin_logs()
    check("admin: an answer that arrives after the change is dropped", bridge._admin_logs_all_lines, [])


def ages_and_pings():
    report = {"ttlSeconds": 30.0, "armedCount": 0, "staleCount": 0, "arms": [{"robot": "A", "toolId": 1, "armed": False, "by": "", "seq": 1, "ageSeconds": 2.0, "stale": False}]}
    fresh, old = tool_arms.view(report, 0.0)["rows"][0], tool_arms.view(report, 3600.0)["rows"][0]
    check("tool arms: the age keeps counting and an old report is not shown as disarmed", (fresh["level"], old["level"]), ("disarmed", "unknown"))

    conn = connection()
    seen = {}
    real = client_module.websockets.connect
    client_module.websockets.connect = lambda *a, **kw: seen.update(kw)
    client_module.load_config, saved = (lambda: {"ws_ping_interval_s": 2}), client_module.load_config
    conn._open_ws()
    client_module.websockets.connect, client_module.load_config = real, saved
    check("websocket: a dead link is noticed in seconds", (seen.get("ping_interval"), seen.get("ping_timeout")), (2.0, 5.0))


def saved_options():
    state = {"production": {"rdpLevel": {"value": 0, "source": "default"}}, "orchestrator": {"retry": True, "editable": True}}
    check("saved: an option the server did not keep is named", server_security.not_applied({"production": {"rdpLevel": 1}}, state), ["production.rdpLevel"])
    check("saved: one it kept is not", server_security.not_applied({"orchestrator": {"retryServer": True}}, state), [])


async def flash_plan():
    qs.save_config = lambda updates: True
    controller = SuiteController()
    bridge = qs.SuiteQtBridge(controller)
    key = next(iter(qs._FLASHER_TIERS))
    bridge._active_key = key
    bridge._flasher_tier[key] = "kinematicBrain"
    bridge._flasher_controller[key] = HydraState(tree()).active_controller
    bridge._flasher_file[key] = {"name": "a.bin", "bytes": b"", "hardware_id": None, "version_tag": None}
    runs = []

    async def record(k, target, file, plan=None):
        runs.append(plan)

    bridge._run_flash = record
    bridge._flasher_erase_fram[key] = False
    bridge.startFlasherFlash()
    bridge.setFlasherEraseFram(True)
    await asyncio.sleep(0.02)
    check("flash: what is ticked afterwards is not part of it", [p["erase_fram"] for p in runs], [False])
    bridge.startFlasherFlash()
    await asyncio.sleep(0.02)
    check("flash: a second one does not start", len(runs), 1)
    bridge.selectFlasherTier("urtcHead")
    check("flash: the board cannot be changed while it runs", bridge._flasher_tier[key], "kinematicBrain")
    bridge._flasher_flashing[key] = False
    bridge.selectFlasherTier("urtcHead")
    check("flash: a new board asks for its own file", bridge._flasher_file[key], None)


async def pinned_servers():
    qs.save_config = lambda updates: True
    controller = SuiteController()
    bridge = qs.SuiteQtBridge(controller)
    added = []
    controller.add_server = added.append
    bridge.addManualServer("10.0.0.8", 3000, "ana", "pw", False, True)
    check("add by hand: HTTPS can be chosen", [(i.use_tls, i.base_url) for i in added], [(True, "https://10.0.0.8:3000")])

    pinned, asked = object(), []
    saved = discovery.tls_pin.verify_for, discovery.httpx.AsyncClient, discovery._get_hydra_info
    discovery.tls_pin.verify_for = lambda config, host, port: pinned

    class Client:
        def __init__(self, **kwargs):
            self.verify = kwargs.get("verify")

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

    async def info(client, base):
        asked.append((base.split(":")[0], getattr(client, "verify", None) is pinned))
        return None

    discovery.httpx.AsyncClient, discovery._get_hydra_info = Client, info
    await discovery.probe_host(Client(), "10.0.0.8", 3000)
    discovery.tls_pin.verify_for, discovery.httpx.AsyncClient, discovery._get_hydra_info = saved
    check("discovery: the pinned certificate is used over HTTPS", asked, [("http", False), ("https", True)])


def bridge_checks():
    access.MODES.modes.clear()
    qs.save_config = lambda updates: True
    controller = SuiteController()
    bridge = qs.SuiteQtBridge(controller)
    first, second = connection("10.0.0.1", combined=[2]), connection("10.0.0.2")
    controller.connections = {"a": first, "b": second}
    controller.set_active("a")
    sent, asked = [], []
    controller.send_robot_command = lambda *a, **kw: sent.append((a[0], a[1]))
    bridge.combinedConfirmRequested.connect(lambda title, body, label: asked.append(body))

    bridge.playSelectedRobot()
    check("combined: play asks first and names every robot", (sent, len(asked), "A, B" in asked[-1]), ([], 1, True))
    bridge.confirmCombined()
    check("combined: and goes once confirmed", sent, [("1", "play")])
    sent.clear()
    bridge.setJoint("j1", 10)
    check("combined: the first slider move asks first", (sent, len(asked)), ([], 2))
    bridge.confirmCombined()
    bridge.setJoint("j1", 10)
    check("combined: the next ones go", sent, [("1", "jog")])

    bridge.selectRobot("2")
    sent.clear()
    first.state.active_controller.robot_by_id("2").start_playing()
    bridge.pauseSelectedRobot()
    bridge.pauseSelectedRobot()
    check("pause: a second press at once is ignored", sent, [("2", "pause")])
    first.stop_unconfirmed = {2}
    transport = bridge.selectedRobotTransport
    check("stop: unconfirmed, stop stays on and play and pause are off", (transport["canStop"], transport["canPlay"], transport["canPause"]), (True, False, False))

    bridge.recordTrajectoryPoint()
    controller.set_active("b")
    check("points: they are not carried to the robot of another server", bridge.trajectoryPoints, [])


def step_moves():
    access.MODES.modes.clear()
    qs.save_config = lambda updates: True
    controller = SuiteController()
    bridge = qs.SuiteQtBridge(controller)
    conn = connection("10.0.0.9")
    controller.connections = {"a": conn}
    controller.set_active("a")
    conn._connected = True
    bridge._on_robot_state_changed(conn.state)
    robot = conn.state.active_controller.robot_by_id("1")
    robot.raw["model"] = "Parol6 (6-DOF)"
    for name, value in {"j1": 0.0, "j2": -20.0, "j3": 20.0, "j4": 0.0, "j5": 0.0, "j6": 0.0}.items():
        robot.set_joint(name, value)
    sent, asked = [], []
    controller.send_robot_command = lambda *a, **kw: sent.append((a[1], a[2]))
    bridge.combinedConfirmRequested.connect(lambda title, body, label: asked.append(body))

    before = reach.forward("Parol6 (6-DOF)", 0.0, -20.0, 20.0)
    bridge.jogCartesian("z", 1)
    after = reach.forward("Parol6 (6-DOF)", *(sent[-1][1]["joints"][n] for n in ("j1", "j2", "j3"))) if sent else before
    check("steps: Z+ moves the tool up by the step and no more", [round(a - b, 1) for a, b in zip(after, before)], [0.0, 0.0, 1.0])
    sent.clear()
    bridge.jogBase(1)
    check("steps: J1+ turns the base by the step", [(c, round(p["joints"]["j1"], 3)) for c, p in sent], [("jog", round(robot.joints.get("j1", 0.0) + 1.0, 3))])
    robot.set_joint("j1", qs.joint_range_deg("Parol6 (6-DOF)", "j1")[1])
    sent.clear()
    bridge.jogBase(1)
    check("steps: at the limit of the base nothing is sent", sent, [])
    robot.set_joint("j1", 0.0)
    robot.raw["jogStep"] = 100.0
    conn.safety.limits = access.SafetyLimits(jog_default_amount=10.0)
    bridge.jogCartesian("x", 1)
    bridge.jogBase(1)
    check("steps: a step above the limit of the model is not sent", sent, [])
    robot.raw["jogStep"] = 1.0
    bridge.requestHomePose(False)
    check("home: it asks first", (sent, len(asked)), ([], 1))
    bridge.confirmCombined()
    check("home: then sends the reset to the home pose of the model",
          [(c, p["target"], p["joints"]["j2"]) for c, p in sent], [("reset", "robot", kinematic_data.home_poses()["Parol6 (6-DOF)"].get("j2", 0.0))])
    sent.clear()
    bridge.requestHomePose(True)
    bridge.confirmCombined()
    check("reset: the playback is stopped before the move", [c for c, _p in sent], ["stop", "reset"])
    robot.raw["model"] = "Generic"
    sent.clear()
    asked.clear()
    bridge.requestHomePose(False)
    bridge.jogCartesian("x", 1)
    check("home: nothing for a model with no known pose or kinematics", (sent, asked), ([], []))


def settings_copies():
    folder = Path(tempfile.mkdtemp())
    written = {}
    saved = qs.load_config, qs.save_config
    qs.load_config = lambda: {"language": "spanish", "ui_scale": 125, "servers": [{"password": "pw"}], "tlsPinning": {"a": "b"}}
    qs.save_config = lambda updates: written.update(updates) or True
    controller = SuiteController()
    bridge = qs.SuiteQtBridge(controller)
    conn = connection("10.0.0.11")
    controller.connections = {"a": conn}
    controller.set_active("a")
    conn.state.raw["settings"] = {"cameras": [{"ipUsername": "u", "ipPassword": "cam-secret", "url": "rtsp://u:url-secret@cam/1"}], "apiKey": "key-secret"}
    target = folder / "copy.json"
    bridge.exportSettings(str(target))
    text = target.read_text(encoding="utf-8") if target.exists() else ""
    check("copy: holds the server settings and the choices", ('"ipUsername": "u"' in text, '"ui_scale": 125' in text), (True, True))
    check("copy: no credential in it", [word for word in ("cam-secret", "url-secret", "key-secret", '"pw"', "tlsPinning") if word in text], [])
    written.clear()
    target.write_text(json.dumps({"format": "hydra-suite-settings", "program": {"ui_scale": 150, "language": 7, "servers": [], "tlsPinning": {}}}), encoding="utf-8")
    bridge.importSettings(str(target))
    check("copy: only the known choices with the right type come back", written, {"ui_scale": 150})
    written.clear()
    target.write_text('{"program": {"ui_scale": 150}}', encoding="utf-8")
    bridge.importSettings(str(target))
    check("copy: another file is refused", written, {})
    qs.load_config, qs.save_config = saved


async def reception_and_closing():
    access.MODES.modes.clear()
    access.MODES.default_mode = "live"
    conn = connection("10.0.0.12")
    robot = conn.state.active_controller.robot_by_id("1")
    robot.raw["joints"] = {"j1": 1.0, "j2": 2.0, "j3": None, "j4": "abc", "j5": 5.0}
    check("joints: unreadable and missing axes are said, not raised", (robot.unknown_joints, robot.joints["j3"]), (["j3", "j4", "j6"], 0.0))
    errors = []
    conn.error.connect(errors.append)
    await conn.send_command(1, "jog", jog_params(15), lambda r: r.set_joint("j1", 15.0))
    check("joints: and the robot is not moved with an invented zero", (conn.sent, len(errors), robot.joints["j1"]), ([], 1, 1.0))

    handled = []

    class Socket:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def __aiter__(self):
            for raw in ("bad", "good"):
                yield raw

    def handle(raw):
        if raw == "bad":
            raise RecursionError("too deep")
        handled.append(raw)
        conn._closing = True

    conn._token = "t"
    conn._open_ws = Socket
    conn._handle_message = handle
    await asyncio.wait_for(conn._run(), 5)
    check("reception: a message that cannot be handled does not end it", handled, ["good"])

    conn = connection("10.0.0.13")
    conn._refresh_token = "r-1"
    await conn.disconnect()
    check("session: closing signs out", [(s[1], s[2]) for s in conn.sent], [("/api/logout", {"refreshToken": "r-1"})])

    controller = SuiteController()
    conn = connection("10.0.0.14")
    done = []

    async def slow(method, path, **kwargs):
        await asyncio.sleep(0.05)
        done.append(path)
        return httpx.Response(200, json={"success": True})

    conn._http = slow
    controller.connections = {"a": conn}
    controller.set_active("a")
    controller.send_robot_command(1, "stop", None, lambda r: r.stop_playing())
    await controller.shutdown()
    check("closing: it waits for the STOP on its way", "/api/robot/1/command" in done, True)

    controller = SuiteController()
    bridge = qs.SuiteQtBridge(controller)
    conn = connection("10.0.0.15")
    controller.connections = {"a": conn}
    controller.set_active("a")
    conn.state.active_controller.robot_by_id("1").start_playing()
    asked = []
    bridge.quitConfirmRequested.connect(lambda title, body, label: asked.append(body))
    bridge.shutdownAndQuit()
    check("closing: with a robot playing it asks first", (len(asked), "A" in asked[0], bridge._shutting_down), (1, True, False))

    state = twin_feed.empty_state()
    frame = {"kind": "state", "source": "sim", "robot_id": "1", "joints": [], "sequence": 5000}
    state = twin_feed.apply_frame(state, frame)
    state = twin_feed.apply_frame(state, dict(frame, sequence=4990, source="late"))
    check("twin: a late frame is dropped", state["source"], "sim")
    state = twin_feed.apply_frame(state, dict(frame, sequence=1, source="real"))
    check("twin: a twin that started again is followed", state["source"], "real")


async def reservations_and_audit():
    conn = connection("10.0.0.16")
    now = time.time() * 1000

    async def claim(method, path, **kwargs):
        conn.sent.append((method, path, kwargs.get("json"), None))
        return httpx.Response(200, json={"success": True, "expiresAt": now + (60_000 if len(conn.sent) == 1 else 600_000)})

    conn._http = claim
    await conn.claim_robot(1)
    await conn.renew_held_claims()
    await conn.renew_held_claims()
    check("reservation: one about to end is renewed once, without any screen", [s[1] for s in conn.sent], ["/api/robot/1/claim"] * 2)
    await conn.release_robot(1)
    check("reservation: a released one is not kept", conn.held_claims, {})

    controller = SuiteController()
    bridge = qs.SuiteQtBridge(controller)
    ran = []

    async def action():
        ran.append(True)
        return client_module.AccessResult(True, 200, "")

    async def nothing(poll=False):
        return None

    bridge._refresh_access = nothing
    bridge._access_busy = True
    await bridge._run_access("x", action, urgent=True)
    check("safe mode: it does not wait for a reservation on its way", ran, [True])

    written = {"small": 0.00001, "tiny": 1e-7, "whole": 2.0, "big": 1e21, "list": [0.5, -0.0, 100.0]}
    check("audit: numbers are written as the server writes them", access._server_json(written),
          '{"small":0.00001,"tiny":1e-7,"whole":2,"big":1e+21,"list":[0.5,0,100]}')


def damaged_data():
    from hydra_suite import swarm
    from hydra_suite.panel_logic import atc_tools

    check("swarm: a number that is not one is left out", swarm.combined_ids({"id": 1, "combinedWith": ["--5", "2", None]}), [2])
    check("telemetry: a damaged point is left out", [p["value"] for p in qs._telemetry_points([{"value": None}, "x", {"value": "3", "timestamp": 1}, {"value": float("nan")}], "timestamp")], [3.0])
    bad = [{"type": "revolver", "tools": None}, {"type": "revolver", "revolverSlots": "abc"}, {"type": "x"}, {"type": "revolver", "tools": [{"slot": "1"}]}]
    check("atc: a file with wrong types is refused", [atc_tools.valid_atc_config(data) for data in bad], [False] * 4)
    check("atc: the default and a saved one are accepted", atc_tools.valid_atc_config(atc_tools._default_atc_config()), True)
    bridge = qs.SuiteQtBridge(SuiteController())
    bridge._log_max_entries = 100
    for number in range(500):
        bridge._on_log_record("INFO", "x", str(number))
    check("log: the list is bounded and keeps the last line", (len(bridge._all_log_entries) <= 100, bridge._all_log_entries[-1].message), (True, "499"))


def load_failure():
    folder = Path(tempfile.mkdtemp())
    window = qs._load_failure_window(["Main.qml:1: no such property"], folder / "error.log")
    log = folder / "error.log"
    check("load failure: a window and a file say why", (len(window.rootObjects()), "no such property" in (log.read_text(encoding="utf-8") if log.exists() else "")), (1, True))
    for item in window.rootObjects():
        item.close()


def menu_and_csv():
    folder = Path(tempfile.mkdtemp())
    bridge = qs.SuiteQtBridge(SuiteController())
    bridge._tel_rows = ("timestamp", [{"timestamp": 1000.0, "value": 2.5}])
    bridge.exportTelemetryCsv(str(folder / "t.csv"))
    check("telemetry: the points on screen are saved as CSV", (folder / "t.csv").read_text(encoding="utf-8").split(), ["timestamp,value", "1000,2.5"])
    check("audit: the filter knows the types the server writes", {"fleet-update", "robot-command", "node-hold"} <= set(access.AUDIT_TYPES), True)
    source = (Path(qs.__file__).parent / "assets" / "qml" / "Main.qml").read_text(encoding="utf-8")
    entry = source[source.index("component NavButton"):source.index("id: stopGuard")]
    check("menu: every entry takes the keyboard and has a name", all(word in entry for word in ("activeFocusOnTab: true", "Accessible.name", "Keys.onReturnPressed", "Keys.onSpacePressed")), True)


class Socket:
    """Answers pings until `alive` is cleared, then stays open and silent, like a pulled cable."""

    def __init__(self):
        self.alive = True
        self.pings = 0

    async def ping(self):
        self.pings += 1
        pong = asyncio.get_running_loop().create_future()
        if self.alive:
            pong.set_result(0.0)
        return pong


async def silent_server():
    client_module.HEARTBEAT_S = 0.02
    conn = HydraConnection(ServerInfo(host="10.0.0.9", port=3000, username="ana", password="pw"))
    check("link: nothing to say while there is no connection", conn.link_silence_s(), None)
    socket = Socket()
    conn.last_contact_at = time.monotonic() - 100
    beat = asyncio.ensure_future(conn._heartbeat(socket))
    await asyncio.sleep(0.1)
    check("link: an idle server that answers pings is not old", conn.link_silence_s() < 1, True)
    socket.alive = False
    await asyncio.sleep(0.4)
    check("link: once it stops answering, the silence grows", conn.link_silence_s() >= 0.3, True)
    beat.cancel()


async def sign_out():
    conn = HydraConnection(ServerInfo(host="10.0.0.9", port=3000, username="ana", password="pw"))
    conn._token, conn._refresh_token = "t", "r"
    sent = []

    async def fake_http(method, path, **kwargs):
        sent.append((method, path, kwargs.get("json")))
        return httpx.Response(200, json={"success": True})

    conn._http = fake_http
    await conn.sign_out()
    check("sign out: the server ends the session", sent, [("POST", "/api/logout", {"refreshToken": "r"})])
    check("sign out: nothing is left to sign in with", (conn.info.password, conn._token, conn._refresh_token), ("", None, None))

    controller = SuiteController()
    forgotten, signed_out = [], []

    class Store:
        def forget(self, host, port):
            forgotten.append((host, port))

    bridge = qs.SuiteQtBridge(controller, credential_store=Store())
    other = HydraConnection(ServerInfo(host="10.0.0.8", port=3000, username="ana", password="pw"))

    async def record():
        signed_out.append(True)

    other.sign_out = record
    controller.connections = {"a": other}
    bridge.signOutServer("a")
    bridge.signOutServer("missing")
    await asyncio.sleep(0.05)
    check("sign out: the saved password is forgotten and the server stays", (forgotten, signed_out, list(controller.connections)), ([("10.0.0.8", 3000)], [True], ["a"]))


def link_notice():
    check("link: the limit of the configuration file", [link_age_warning_s(c) for c in ({}, {"link_age_warning_s": 0}, {"link_age_warning_s": 10}, {"link_age_warning_s": "x"})], [3.0, 0.0, 10.0, 3.0])
    controller = SuiteController()
    bridge = qs.SuiteQtBridge(controller)
    conn = HydraConnection(ServerInfo(host="10.0.0.7", port=3000))
    controller.connections = {"a": conn}
    controller._active_id = "a"
    config, kept = {}, qs.load_config
    qs.load_config = lambda: config
    conn.last_contact_at = time.monotonic()
    bridge._refresh_link_age()
    check("link: no notice while the server answers", bridge.linkAgeText, "")
    conn.last_contact_at = time.monotonic() - 7.5
    bridge._refresh_link_age()
    check("link: the notice says how long", bridge.linkAgeText, i18n._("MSG_LINK_SILENT", seconds=7))
    config["link_age_warning_s"] = 0
    bridge._refresh_link_age()
    check("link: and can be turned off", bridge.linkAgeText, "")
    qs.load_config = kept


def supervisor_csv():
    bridge = qs.SuiteQtBridge(SuiteController())
    folder = Path(tempfile.mkdtemp())
    check("supervisor: nothing to save without samples", bridge.supervisorCanExport, False)
    bridge._supervisor_history = [{"timestamp": 5, "cpu": {"overallPercent": 12.5}, "memory": None}]
    bridge.exportSupervisorCsv(QUrl.fromLocalFile(str(folder / "s")).toString())
    rows = (folder / "s.csv").read_text(encoding="utf-8").splitlines()
    check("supervisor: a header and the samples, gaps left empty", (rows[0].startswith("timestamp,cpu_percent,"), rows[1]), (True, "5,12.5" + "," * 10))


def error_file():
    folder = Path(tempfile.mkdtemp())
    path = folder / "error.log"
    old_hook, old_thread = sys.excepthook, threading.excepthook
    seen = []
    sys.excepthook = lambda *a: seen.append("hook")
    threading.excepthook = lambda a: seen.append("thread")
    try:
        check("errors: off by the configuration file", crash_log.install(path, {"error_log_enabled": False}), False)
        loop = asyncio.new_event_loop()
        loop.default_exception_handler = lambda context: seen.append("task")
        check("errors: on by default", crash_log.install(path, {}, loop), True)
        sys.excepthook(ValueError, ValueError("in a screen callback"), None)
        worker = threading.Thread(target=lambda: (_ for _ in ()).throw(ValueError("in a thread")))
        worker.start()
        worker.join()
        loop.call_exception_handler({"message": "x", "exception": ValueError("in a task")})
        loop.close()
    finally:
        sys.excepthook, threading.excepthook = old_hook, old_thread
    text = path.read_text(encoding="utf-8")
    check("errors: all three are written", [part in text for part in ("in a screen callback", "in a thread", "in a task")], [True] * 3)
    check("errors: and still reach the previous handlers", seen, ["hook", "thread", "task"])
    path.write_text("x" * (crash_log.MAX_BYTES + 1), encoding="utf-8")
    crash_log.write(path, "again", ValueError("later"))
    check("errors: a large file keeps one earlier copy", ((folder / "error.log.old").is_file(), path.stat().st_size < 1000), (True, True))


def keyboard_areas():
    source = (Path(qs.__file__).parent / "assets" / "qml" / "Main.qml").read_text(encoding="utf-8")
    names = ("trajectoryRowKey", "workFileKey", "githubAssetKey", "testerStatusLedKey", "cameraMediaKey", "catalogRowKey", "copyLogKey")
    check("keyboard: every pressable area has a key target", [name for name in names if f'objectName: "{name}"' not in source], [])
    target = source[source.index("component KeyTarget"):source.index("component NavButton")]
    check("keyboard: it takes the focus, the keys and a name", all(word in target for word in ("activeFocusOnTab: true", "Accessible.name", "Keys.onReturnPressed", "Keys.onSpacePressed")), True)


    header = next(line for line in source.splitlines() if 'suiteBackend.connectionStatus === "connected" ?' in line)
    check("states: connected, connecting and disconnected have their own sign and their words", [sign in header and f"STATUS_{key}" in header for sign, key in (("\u25cf", "CONNECTED"), ("\u25b2", "CONNECTING"), ("\u25cb", "DISCONNECTED"))], [True] * 3)
    listed = next(line for line in source.splitlines() if "modelData.statusText ===" in line)
    check("states: the server list marks connected, refused and the rest apart", [sign in listed for sign in ("\u25cf", "\u2715", "\u25b2")] + ["+ modelData.statusText" in listed], [True] * 4)


def sources_check():
    """What only lives in a script, a workflow or the screen file: read there."""
    top = Path(qs.__file__).parent
    read = lambda name: (top / name).read_text(encoding="utf-8")
    told = subprocess.run([sys.executable, "-c", "import hydra_suite, os; print(os.environ['QT_API'])"], cwd=top,
                          env={**os.environ, "QT_API": "pyqt5"}, capture_output=True, text=True, timeout=60)
    check("start: qasync is told to use PySide6", told.stdout.strip(), "pyside6")
    shell, batch = read("build_exe.sh"), read("build_exe.bat")
    check("build: dist is not wiped", ("rm -rf build dist" in shell, "rmdir /s /q dist" in batch), (False, False))
    check("build: one version of the packer", ["pyinstaller==6.22.3" in text for text in (shell, batch)], [True, True])
    check("build: the spec carries the images", "('images', 'images')" in read("HYDRA-UMC_SUITE.spec"), True)
    flows = [read(f".github/workflows/{name}.yml") for name in ("exe-build", "package-build")]
    check("notice: each build closes only its own", ["Build failed: $GITHUB_WORKFLOW" in text for text in flows], [True, True])
    qml = read("assets/qml/Main.qml")
    direct = ["onClicked: suiteBackend." + name for name in ("resetXyTable", "resetRackSystem", "resetModuleConfig", "resetAtc", "disableRackSystem",
              "disableModuleConfig", "disableAtc", "removeServer", "saveAdminServerPort", "removeAppUpdate")]
    check("confirm: none of these runs on one click", [call for call in direct if call in qml], [])
    check("reception: the pending changes are dropped only when sent", "var send = function() { ingestSection.ingestWanted = ({})" in qml, True)
    check("accounts: the chosen one is kept", "property string chosen" in qml, True)
    check("texts: no key shown and no fixed English state", ('uiText("BTN_SAVE")' in qml, "● CONNECTED" in qml), (False, False))


def settings_check():
    folder = Path(tempfile.mkdtemp())
    i18n.CONFIG_FILE_PATH = folder / "not-there-yet" / "hydra_suite_config.json"
    check("settings: the folder is made when it does not exist", i18n.save_config({"language": "spanish"}), True)


app = QGuiApplication.instance() or QGuiApplication(sys.argv)
loop = SteadyLoop(app)
asyncio.set_event_loop(loop)
with loop:
    loop.run_until_complete(network())
    loop.run_until_complete(stop_paths())
    loop.run_until_complete(accounts_and_servers())
    loop.run_until_complete(works_and_moves())
    loop.run_until_complete(cameras_and_panels())
    loop.run_until_complete(admin_of_one_server())
    loop.run_until_complete(flash_plan())
    loop.run_until_complete(pinned_servers())
    loop.run_until_complete(reception_and_closing())
    loop.run_until_complete(reservations_and_audit())
    loop.run_until_complete(silent_server())
    loop.run_until_complete(sign_out())
    link_notice()
    supervisor_csv()
    keyboard_areas()
    error_file()
    bridge_checks()
    step_moves()
    settings_copies()
    damaged_data()
    load_failure()
    menu_and_csv()
    sources_check()
settings_check()
config_checks()
ages_and_pings()
saved_options()
print("STOP_MOTION_SAFETY=PASS" if failures == 0 else f"STOP_MOTION_SAFETY=FAIL ({failures})")
sys.exit(1 if failures else 0)
