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
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, ".")
sys.path.insert(0, "tests")

import httpx
from steady_qasync_loop import SteadyLoop
from PySide6.QtGui import QGuiApplication

import qt_suite as qs
from hydra_suite import access, i18n
from hydra_suite.app import SuiteController
from hydra_suite.models import HydraState, ServerInfo
from hydra_suite.net import client as client_module
from hydra_suite.net.client import HydraConnection, describe_rejection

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
    waiting = asyncio.ensure_future(conn.send_command(1, "jog", jog_params(15), None, debounce_ms=30))
    await waiting
    await asyncio.sleep(0.02)
    await conn.send_command(2, "stop")
    await asyncio.sleep(0.1)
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


def settings_check():
    folder = Path(tempfile.mkdtemp())
    i18n.CONFIG_FILE_PATH = folder / "not-there-yet" / "hydra_suite_config.json"
    check("settings: the folder is made when it does not exist", i18n.save_config({"language": "spanish"}), True)


app = QGuiApplication.instance() or QGuiApplication(sys.argv)
loop = SteadyLoop(app)
asyncio.set_event_loop(loop)
with loop:
    loop.run_until_complete(network())
    bridge_checks()
settings_check()
print("STOP_MOTION_SAFETY=PASS" if failures == 0 else f"STOP_MOTION_SAFETY=FAIL ({failures})")
sys.exit(1 if failures else 0)
