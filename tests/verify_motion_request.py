# =============================================================================
# HYDRA-UMC SUITE - tests/verify_motion_request.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# Verifies, without any window or server, the client side of the motion request of version 2.0: off by default, what each command becomes (and what
# stays as version 1), when it is sent, what the configuration keeps and the eight languages.
# =============================================================================
import sys
from pathlib import Path

sys.path.insert(0, ".")

from hydra_suite.panel_logic import motion_request as mr

failures = 0


def check(label, actual, expected):
    global failures
    if actual != expected:
        print(f"FAIL {label}: expected {expected!r}, got {actual!r}")
        failures += 1
    else:
        print(f"ok   {label}")


joints = {f"j{i}": float(i) for i in range(1, 7)}
check("the joint sliders become a joint move", mr.request_for("joints", {"joints": joints}, "medium"), {"schema_version": "2.0", "motion_type": "joint", "target": {"joints": joints}, "preset": "medium"})
check("a plain jog stays a jog", mr.request_for("jog", {"axis": "x", "amount": 5, "target": "robot"}, "slow")["target"], {"axis": "x", "amount": 5})
check("an absolute jog keeps the flag", mr.request_for("jog", {"axis": "a", "amount": -1, "absolute": True}, "slow")["target"], {"axis": "a", "amount": -1, "absolute": True})
check("a jog of amount zero with all the joints is a joint move", mr.request_for("jog", {"axis": "x", "amount": 0, "target": "robot", "joints": joints}, "slow")["motion_type"], "joint")
check("the reset of the arm is the home move", mr.request_for("reset", {"target": "robot", "joints": joints}, "slow")["motion_type"], "home")
check("what cannot be said exactly stays version 1", [mr.request_for(c, p, "slow") for c, p in (
    ("jog", {"axis": "x", "amount": 5, "joints": joints}), ("jog", {"axis": "tx", "amount": 1}), ("jog", {"axis": "x", "amount": float("nan")}), ("jog", {"axis": "x", "amount": True}),
    ("joints", {"joints": {"j1": 1}}), ("reset", {"target": "xytable"}), ("stop", {}), ("table", {"x": 1}), ("play", None), ("speed", {"speed": 5}))], [None] * 10)
check("an unknown preset means the slow one", mr.request_for("joints", {"joints": joints}, "warp")["preset"], "slow")

option = mr.Option()
check("off by default", (option.enabled, option.preset), (False, "slow"))
for config in (None, {}, {"motion_v2": 1}, {"motion_v2": "true"}, []):
    option.load(config)
    check(f"off unless the configuration says exactly true ({config!r})", option.enabled, False)
option.load({"motion_v2": True, "motion_preset": "fast"})
check("the choice is read back", option.to_config(), {"motion_v2": True, "motion_preset": "fast"})

mr.OPTION.load({})
check("nothing is sent while off", mr.active_request(True, "joints", {"joints": joints}), None)
mr.OPTION.load({"motion_v2": True})
check("nothing is sent while the server does not announce it", mr.active_request(False, "joints", {"joints": joints}), None)
check("sent when both say so", mr.active_request(True, "joints", {"joints": joints})["motion_type"], "joint")
mr.OPTION.load({})
check("only the answer that says true announces it", [mr.announced_by(b) for b in ({"motion_v2": True}, {"motion_v2": False}, {}, None, "x")], [True, False, False, False, False])

KEYS = ["PREFS_MOTION_TITLE", "PREFS_MOTION_HINT", "PREFS_MOTION_SERVER_YES", "PREFS_MOTION_SERVER_NO", "PREFS_PRESET_TITLE", "PREFS_PRESET_HINT"]


def read(path):
    return dict(line.split("=", 1) for line in path.read_text(encoding="utf-8").splitlines() if "=" in line and not line.startswith("#"))


english = read(Path("language/english.lng"))
for path in sorted(Path("language").glob("*.lng")):
    values = read(path)
    check(f"{path.name} has the sentences of the option", [k for k in KEYS if not values.get(k, "").strip()], [])
    if path.name != "english.lng":
        check(f"{path.name} translates them", [k for k in KEYS if values[k] == english[k]], [])

print(f"FAILURES: {failures}")
sys.exit(1 if failures else 0)
