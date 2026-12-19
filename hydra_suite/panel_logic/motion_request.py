# =============================================================================
# HYDRA-UMC SUITE - panel_logic/motion_request.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The client side of the motion request of version 2.0 (POST /api/robot/{id}/motion), without any window toolkit. OFF by default (the preference
# "motion_v2"): a move goes out in this form only when the person turned it on here AND the server announces it (GET /api/motion/capability,
# motion_v2). Anything else is the version 1 command of always. Only the moves the request carries exactly are translated (the joint sliders, a plain
# jog, a jog of amount zero that only carries the joints and the reset of the arm); a jog that moves an axis and carries joints solved by this
# program and the moves of the XY table keep using version 1, and STOP never goes through here. The server clips the request to the presets of the
# machine; nothing is clipped here. The same rules as HYDRA-UMC STUDIO (lib/motionRequest.ts).
# =============================================================================
from __future__ import annotations

import math

ENABLED_KEY = "motion_v2"
PRESET_KEY = "motion_preset"
PRESETS = ("slow", "medium", "fast")
JOINTS = ("j1", "j2", "j3", "j4", "j5", "j6")
AXES = ("x", "y", "z", "a", "b", "c")


class Option:
    """The choice of the person, read from the configuration file of the program."""

    def __init__(self, enabled: bool = False, preset: str = "slow") -> None:
        self.enabled = enabled
        self.preset = preset

    def load(self, config: object) -> None:
        """Off unless the configuration says exactly true; an unknown preset means the slow one."""
        data = config if isinstance(config, dict) else {}
        self.enabled = data.get(ENABLED_KEY) is True
        preset = data.get(PRESET_KEY)
        self.preset = preset if preset in PRESETS else "slow"

    def to_config(self) -> dict:
        return {ENABLED_KEY: self.enabled, PRESET_KEY: self.preset}


OPTION = Option()


def announced_by(body: object) -> bool:
    """Whether the answer of GET /api/motion/capability announces the request."""
    return isinstance(body, dict) and body.get("motion_v2") is True


def _finite(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _joint_move(value: object) -> tuple[str, dict] | None:
    if not isinstance(value, dict) or set(value) != set(JOINTS) or not all(_finite(value[name]) for name in JOINTS):
        return None
    return "joint", {"joints": {name: value[name] for name in JOINTS}}


def _translate(command: str, params: dict) -> tuple[str, dict] | None:
    keys = set(params)
    if command == "joints":
        return _joint_move(params.get("joints")) if keys == {"joints"} else None
    if command == "jog":
        if not keys <= {"axis", "amount", "absolute", "target", "joints"} or params.get("target", "robot") != "robot":
            return None
        axis, amount, absolute = params.get("axis"), params.get("amount"), params.get("absolute") is True
        if "joints" in params:
            # A jog of amount zero with all the joints only moves the joints: the server does the same with a joint move.
            return _joint_move(params["joints"]) if amount == 0 and not absolute else None
        if axis not in AXES or not _finite(amount):
            return None
        return "jog", {"axis": axis, "amount": amount, **({"absolute": True} if absolute else {})}
    # The joints a reset carries are only the picture of this program: the server takes the home pose of the model itself.
    if command == "reset" and keys <= {"target", "joints"} and params.get("target") == "robot":
        return "home", {}
    return None


def request_for(command: str, params: dict | None, preset: str) -> dict | None:
    """The version 2.0 request that says exactly what a version 1 command says; None when it cannot say it."""
    translated = _translate(command, params or {})
    if translated is None:
        return None
    motion_type, target = translated
    return {"schema_version": "2.0", "motion_type": motion_type, "target": target, "preset": preset if preset in PRESETS else "slow"}


def active_request(announced: bool, command: str, params: dict | None) -> dict | None:
    """The request to send for a command, or None to send the version 1 command."""
    if not OPTION.enabled or not announced:
        return None
    return request_for(command, params, OPTION.preset)
