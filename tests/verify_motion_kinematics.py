# =============================================================================
# HYDRA-UMC SUITE - tests/verify_motion_kinematics.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The position of every model against its own chain (side of each axis), the continuity of a Work, the position that
# goes with a move of the joints and the limit of a new row by model, with no Qt and no network.
# =============================================================================
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hydra_suite import access, reach

failures = 0


def check(label, ok, detail=""):
    global failures
    if not ok:
        print(f"FAIL {label} {detail}")
        failures += 1
    else:
        print(f"ok   {label}")


def position_is_the_chain():
    joints = (25.0, -40.0, 55.0)
    for model in reach.supported_models():
        rig = reach._rig(model)
        tip = reach._world_position(rig, np.array([joints]))[0]
        x, y, z = reach.forward(model, *joints)
        check(f"position: {model} x is scene x and y is minus scene z", abs(x - tip[0] * 1000) < 1e-6 and abs(y + tip[2] * 1000) < 1e-6)


def a_circle_is_followed_step_by_step():
    # a 30 mm circle beside a bent posture: nothing may sweep round between two of its points
    for model in ("Faze4 (6-DOF)", "AR3 (6-DOF)", "UR5e (6-DOF)", "SO-ARM100 (5-DOF)", "ViperX 300 (6-DOF)"):
        previous = (20.0, -30.0, 45.0)
        cx, cy, cz = reach.forward(model, *previous)
        worst = 0.0
        missed = 0
        for i in range(25):
            angle = 2 * math.pi * i / 24
            solution = reach.inverse(model, (cx + 30 * math.cos(angle) - 30, cy + 30 * math.sin(angle), cz), previous)
            missed += solution.residual_mm > 5
            worst = max(worst, max(abs(a - b) for a, b in zip(solution.joints, previous)))
            previous = solution.joints
        check(f"continuity: {model} follows a small circle", worst < 20 and not missed, f"(worst {worst:.1f} deg, missed {missed})")


def a_move_carries_its_position():
    joints = {"j1": 60.0, "j2": -20.0, "j3": 30.0, "j4": 0.0, "j5": 0.0, "j6": 0.0}
    params = reach.jog_params("Parol6 (6-DOF)", joints)
    expected = reach.forward("Parol6 (6-DOF)", 60.0, -20.0, 30.0)
    check("jog: the position goes with the joints", math.dist((params["position"]["x"], params["position"]["y"], params["position"]["z"]), expected) < 0.01)
    check("jog: a model with no kinematics sends the joints alone", "position" not in reach.jog_params("Generic (6-DOF)", joints))


def a_jump_is_named():
    home = {name: 0.0 for name in ("j1", "j2", "j3", "j4", "j5", "j6")}
    near, far = dict(home, j1=10.0), dict(home, j1=170.0)
    check("jumps: a swing to a solved point is named by its number", reach.jumps([near, far], {0, 1}, home, 90.0) == [2])
    check("jumps: from where the arm is to the first point", reach.jumps([far], {0}, home, 90.0) == [1])
    check("jumps: joints recorded on the robot are not judged", reach.jumps([near, far], set(), home, 90.0) == [])


def a_new_row_raises_a_limit():
    before = {"defaultMaxAmount": "100", "defaultMaxAbsolute": "1000", "defaultBedMaxC": "110", "rows": []}
    row = {"model": "parol6", "maxAmount": "1000", "maxAbsolute": "10000", "bedMaxC": "300"}
    check("limits: a new row above the default asks", access.lowers_protection(before, dict(before, rows=[row])))
    empty = dict(before, rows=[dict(row, maxAmount="", maxAbsolute="", bedMaxC="")])
    check("limits: filling an empty field above the default asks", access.lowers_protection(empty, dict(before, rows=[row])))
    lower = {"model": "parol6", "maxAmount": "1", "maxAbsolute": "", "bedMaxC": ""}
    check("limits: a new stricter row does not ask", not access.lowers_protection(before, dict(before, rows=[lower])))


position_is_the_chain()
a_circle_is_followed_step_by_step()
a_move_carries_its_position()
a_jump_is_named()
a_new_row_raises_a_limit()
print(f"FAILURES: {failures}")
sys.exit(1 if failures else 0)
