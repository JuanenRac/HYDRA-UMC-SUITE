# =============================================================================
# HYDRA-UMC SUITE - panel_logic/next_steps.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The "next steps" of the installation, without any window toolkit: what is done and what is still to do (the first-run checklist plus a camera for a
# robot, the phone and a copy of the settings) and what asks for attention now (the server does not answer, robots without a connection). It follows
# the same rules as the next steps of HYDRA-UMC STUDIO: what the server does not report is "unknown" and is counted neither as done nor as pending, a
# step can be put off for a day or marked as not applicable, and that choice is kept in this program's own configuration file only; nothing is sent
# to the server and nothing here changes the machine. There are no sentences here: the screen that draws it (setup_screens.installation_view) owns them.
# =============================================================================
from __future__ import annotations

#: Every step, in the order they are done.
STEP_IDS = ("server", "controller", "robot", "second_factor", "camera", "phone", "backup")
#: What asks for attention, most urgent first.
ATTENTION_IDS = ("server_down", "robots_offline")
#: A step put off "for later" comes back after this long.
LATER_SECONDS = 24 * 60 * 60
KINDS = ("later", "na")
#: The key of the configuration file that holds what the person hid.
HIDDEN_KEY = "next_steps_hidden"


#: Set in the configuration once this program has saved a copy of the settings.
BACKUP_KEY = "settings_copy_saved"


def extend_steps(base: list[dict], camera_count: int | None, copy_saved: bool = False) -> list[dict]:
    """The steps of the first-run checklist (server, controller, robot, second factor) plus the camera, the phone and the copy of the settings.

    `camera_count` is the number of cameras assigned to a robot, None when the list is not known. The server reports nothing about a paired phone, so
    that one is always "unknown"; the copy of the settings is done once this program has saved one (`copy_saved`)."""
    steps = [dict(step) for step in base]
    if camera_count is None:
        steps.append({"id": "camera", "state": "unknown", "count": None})
    else:
        steps.append({"id": "camera", "state": "done" if camera_count > 0 else "todo", "count": camera_count})
    steps.append({"id": "phone", "state": "unknown", "count": None})
    steps.append({"id": "backup", "state": "done" if copy_saved else "unknown", "count": None})
    return steps


def evaluate_attention(info: dict | None, robots_offline: int | None) -> list[dict]:
    """What asks for attention now. `info` None means the server could not be read; `robots_offline` None means the list is not known."""
    items: list[dict] = []
    if info is None:
        items.append({"id": "server_down", "count": None})
    if robots_offline is not None and robots_offline > 0:
        items.append({"id": "robots_offline", "count": robots_offline})
    return items


# -- What the person hid ---------------------------------------------------------------------------------------------------------

def parse_hidden(raw: object) -> dict:
    """The stored map; anything damaged, unknown or of the wrong type is left out."""
    if not isinstance(raw, dict):
        return {}
    out: dict = {}
    for key, value in raw.items():
        if key not in STEP_IDS or not isinstance(value, dict):
            continue
        kind, at = value.get("kind"), value.get("at")
        if kind in KINDS and isinstance(at, (int, float)) and not isinstance(at, bool) and at == at and abs(at) != float("inf"):
            out[key] = {"kind": kind, "at": int(at)}
    return out


def hide(hidden: dict, step_id: str, kind: str, now: int) -> dict:
    """A copy of the map with a step hidden; an unknown step or kind changes nothing."""
    if step_id not in STEP_IDS or kind not in KINDS:
        return dict(hidden)
    return {**hidden, step_id: {"kind": kind, "at": int(now)}}


def restore(hidden: dict, step_id: str) -> dict:
    return {key: value for key, value in hidden.items() if key != step_id}


def is_hidden(hidden: dict, step_id: str, now: int) -> bool:
    """"Does not apply" always hides; "later" hides for a day (a clock set back keeps it hidden no longer than a day)."""
    entry = hidden.get(step_id)
    if not entry:
        return False
    if entry["kind"] == "na":
        return True
    return 0 <= now - entry["at"] < LATER_SECONDS


def pending(steps: list[dict], hidden: dict, now: int) -> list[dict]:
    """The steps still to do and not hidden. Unknown ones are never counted."""
    return [step for step in steps if step["state"] == "todo" and not is_hidden(hidden, step["id"], now)]


def badge_count(steps: list[dict], attention: list[dict], hidden: dict, now: int) -> int:
    """What is still to do plus what asks for attention."""
    return len(pending(steps, hidden, now)) + len(attention)


def hidden_from_config(config: object) -> dict:
    return parse_hidden(config.get(HIDDEN_KEY)) if isinstance(config, dict) else {}


def config_update_hidden(hidden: dict) -> dict:
    return {HIDDEN_KEY: parse_hidden(hidden)}
