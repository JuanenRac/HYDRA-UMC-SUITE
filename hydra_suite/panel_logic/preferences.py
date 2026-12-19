# =============================================================================
# HYDRA-UMC SUITE - panel_logic/preferences.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The Preferences screen, without any window toolkit: the scale of the interface and the level the Help opens at, the same two personal
# preferences as the Preferences tab of HYDRA-UMC STUDIO that this program can honour. Both are kept in the configuration file of the program
# (never sent to a server) and applied at once. The scale multiplies every text size of the interface; an unknown value in the configuration
# means 100 %. The menu is the grouped one unless the classic menu is chosen (the earlier root menu with its submenus, kept for two versions). The only animation of this interface is that of
# the assistant, which has its own choice here together with whether it is shown, its size and whether it opens by itself.
# =============================================================================
from __future__ import annotations

from hydra_suite.i18n import _
from hydra_suite.panel_logic import assistant, help_levels, motion_request, read_aloud

#: The scales offered, in percent of the normal size.
SCALES = (85, 100, 115, 130, 150)
DEFAULT_SCALE = 100
CONFIG_KEY = "ui_scale"
TOURS_KEY = "tours"


def tours_from_config(config: object) -> bool:
    """Whether the guided tours are offered (the preference "Offer the guided tours"): off unless the configuration says exactly true."""
    return isinstance(config, dict) and config.get(TOURS_KEY) is True


def config_update_tours(on: bool) -> dict:
    return {TOURS_KEY: bool(on)}


def scale_from_config(config: object) -> int:
    """The scale kept in the configuration (whole percent from the list); anything else means 100 %."""
    value = config.get(CONFIG_KEY) if isinstance(config, dict) else None
    return value if type(value) is int and value in SCALES else DEFAULT_SCALE


def scale_factor(percent: int) -> float:
    """The factor the text sizes are multiplied by."""
    return (percent if percent in SCALES else DEFAULT_SCALE) / 100.0


def scaled(pixels: int, percent: int) -> int:
    """A text size at a scale, never below 1 pixel."""
    return max(1, round(pixels * scale_factor(percent)))


def config_update_scale(percent: int) -> dict:
    return {CONFIG_KEY: percent if percent in SCALES else DEFAULT_SCALE}


def parse_choice(choice: object) -> tuple[str, str] | None:
    """A choice of the screen is "scale:115" or "level:basic"; anything else is not a choice."""
    if not isinstance(choice, str) or choice.count(":") != 1:
        return None
    group, _sep, value = choice.partition(":")
    if group == "scale" and value.isdigit() and int(value) in SCALES:
        return group, value
    if group == "level" and value in help_levels.LEVELS:
        return group, value
    if group == "tours" and value in ("on", "off"):
        return group, value
    if group == "menu" and value in ("grouped", "classic"):
        return group, value
    if group == "voice" and value in ("on", "off"):
        return group, value
    if group == "speed" and value in read_aloud.SPEEDS:
        return group, value
    if group == "motion" and value in ("on", "off"):
        return group, value
    if group == "preset" and value in motion_request.PRESETS:
        return group, value
    if group in ("assistant", "assistant_open", "assistant_motion") and value in ("on", "off"):
        return group, value
    if group == "assistant_size" and value in assistant.SIZES:
        return group, value
    return None


def view(percent: int, level: str, empty_view: dict, tours_on: bool = False, classic_menu: bool = False, voice_on: bool = False, speed: str = "normal", motion_on: bool = False, preset: str = "slow", announced: bool | None = None, assistant_prefs: dict | None = None) -> dict:
    """What the screen shows."""
    percent = percent if percent in SCALES else DEFAULT_SCALE
    level = level if level in help_levels.LEVELS else "all"
    result = dict(empty_view)
    result["groups"] = [
        {
            "title": _("PREFS_SCALE_TITLE"),
            "hint": _("PREFS_SCALE_HINT"),
            "parts": [{"id": f"scale:{item}", "label": f"{item} %", "selected": item == percent} for item in SCALES],
        },
        {
            "title": _("PREFS_LEVEL_TITLE"),
            "hint": _("PREFS_LEVEL_HINT"),
            "parts": [{"id": f"level:{item}", "label": _("HELP_LEVEL_" + item.upper()), "selected": item == level} for item in help_levels.LEVELS],
        },
        {
            "title": _("PREFS_TOURS_TITLE"),
            "hint": _("PREFS_TOURS_HINT"),
            "parts": [{"id": "tours:on", "label": _("COMMON_YES"), "selected": tours_on}, {"id": "tours:off", "label": _("COMMON_NO"), "selected": not tours_on}],
        },
        {
            "title": _("PREFS_MENU_TITLE"),
            "hint": _("PREFS_MENU_HINT"),
            "parts": [
                {"id": "menu:grouped", "label": _("PREFS_MENU_GROUPED"), "selected": not classic_menu},
                {"id": "menu:classic", "label": _("PREFS_MENU_CLASSIC"), "selected": classic_menu},
            ],
        },
        {
            "title": _("PREFS_VOICE_TITLE"),
            "hint": _("PREFS_VOICE_HINT"),
            "parts": [{"id": "voice:on", "label": _("COMMON_YES"), "selected": voice_on}, {"id": "voice:off", "label": _("COMMON_NO"), "selected": not voice_on}],
        },
        {
            "title": _("PREFS_SPEED_TITLE"),
            "hint": "",
            "parts": [{"id": f"speed:{item}", "label": _("PREFS_SPEED_" + item.upper()), "selected": item == (speed if speed in read_aloud.SPEEDS else read_aloud.DEFAULT_SPEED)} for item in read_aloud.SPEEDS],
        },
        {
            "title": _("PREFS_MOTION_TITLE"),
            "hint": " ".join([_("PREFS_MOTION_HINT")] + ([_("PREFS_MOTION_SERVER_YES" if announced else "PREFS_MOTION_SERVER_NO")] if motion_on and announced is not None else [])),
            "parts": [{"id": "motion:on", "label": _("COMMON_YES"), "selected": motion_on}, {"id": "motion:off", "label": _("COMMON_NO"), "selected": not motion_on}],
        },
        {
            "title": _("PREFS_PRESET_TITLE"),
            "hint": _("PREFS_PRESET_HINT"),
            "parts": [{"id": f"preset:{item}", "label": _("LBL_SAFETY_PRESET_" + item.upper()), "selected": item == (preset if preset in motion_request.PRESETS else "slow")} for item in motion_request.PRESETS],
        },
    ]
    kept = assistant_prefs or assistant.DEFAULTS

    def yes_no(group: str, key: str) -> list[dict]:
        on = bool(kept[key])
        return [{"id": f"{group}:on", "label": _("COMMON_YES"), "selected": on}, {"id": f"{group}:off", "label": _("COMMON_NO"), "selected": not on}]

    result["groups"] += [
        {"title": _("PREFS_ASSISTANT_TITLE"), "hint": _("PREFS_ASSISTANT_HINT"), "parts": yes_no("assistant", "assistant")},
        {
            "title": _("PREFS_ASSISTANT_SIZE_TITLE"),
            "hint": "",
            "parts": [{"id": f"assistant_size:{item}", "label": _("PREFS_ASSISTANT_" + item.upper()), "selected": item == kept["assistant_size"]} for item in assistant.SIZES],
        },
        {"title": _("PREFS_ASSISTANT_OPEN_TITLE"), "hint": "", "parts": yes_no("assistant_open", "assistant_auto_open")},
        {"title": _("PREFS_ASSISTANT_MOTION_TITLE"), "hint": "", "parts": yes_no("assistant_motion", "assistant_motion")},
    ]
    result["note"] = _("PREFS_NOTE")
    return result
