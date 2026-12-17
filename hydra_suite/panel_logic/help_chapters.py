# =============================================================================
# HYDRA-UMC SUITE - panel_logic/help_chapters.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The chapters of the Help, without any window toolkit: one chapter for every screen of the navigation (the list of nav_items.py, so a screen
# cannot be added without its chapter), in four levels like the Help of HYDRA-UMC STUDIO: basic (what the screen is for), medium (how to use
# it), advanced (its limits and what to do when it fails) and technical (what it asks of the server, who may use it, how often it asks). The
# first three are sentences of the language files (HELP_CH_<SCREEN>_BASIC, _MEDIUM and _ADVANCED); the technical one is put together from
# the facts of CHAPTER_FACTS, so it can only name routes of the server that this program really calls (tests/verify_help_levels.py compares
# them with tests/fixtures/rest_routes.json). Nothing here changes anything: the Help only reads.
# =============================================================================
from __future__ import annotations

from collections.abc import Iterable

from hydra_suite import nav_items
from hydra_suite.i18n import _

#: The levels a chapter has, in the order they are shown.
CHAPTER_LEVELS = ("basic", "medium", "advanced", "technical")
#: The levels written as sentences in the language files; the fourth is composed from the facts below.
WRITTEN_LEVELS = ("basic", "medium", "advanced")

#: Who may use a screen: "any" (every account), "admin" (its controls are for an administrator and the server refuses any other account), "settings"
#: (changing it needs an account that may edit the global settings, the others see it read-only) or "local" (it never asks the server).
ACCESS_ANY, ACCESS_ADMIN, ACCESS_SETTINGS, ACCESS_LOCAL = "any", "admin", "settings", "local"

_STATE = ("/api/settings",)

#: What each screen asks of the server: (routes, who may use it, seconds between two questions while it is on screen (0: it does not ask again by itself)).
CHAPTER_FACTS: dict[str, tuple[tuple[str, ...], str, int]] = {
    "servers": (_STATE, ACCESS_ANY, 0),
    "overview": (_STATE, ACCESS_ANY, 0),
    "swarm": (_STATE, ACCESS_ANY, 0),
    "viewport": (_STATE, ACCESS_ANY, 0),
    "robot": (
        ("/api/robot/{id}", "/api/robot/{id}/claim", "/api/robot/{id}/release", "/api/robot/{id}/command", "/api/robot/{id}/jog-arm", "/api/claims", "/api/safety-limits", "/api/stop-all"),
        ACCESS_ANY, 10,
    ),
    "cameras": (("/api/cameras/status", "/api/camera/discover-rtsp-path", "/api/camera/discover-usb-devices", "/api/settings"), ACCESS_SETTINGS, 0),
    "camera_media": (("/api/camera/media", "/api/camera/{id}/snapshot", "/api/camera/{id}/recording/start", "/api/camera/{id}/recording/stop"), ACCESS_ANY, 0),
    "trajectory": (("/api/robot/{id}/command", "/api/upload-work"), ACCESS_ANY, 0),
    "pick_and_place": (_STATE, ACCESS_SETTINGS, 0),
    "cnc": (_STATE, ACCESS_SETTINGS, 0),
    "laser": (_STATE, ACCESS_SETTINGS, 0),
    "robots_catalog": (_STATE, ACCESS_SETTINGS, 0),
    "xy_table": (_STATE, ACCESS_SETTINGS, 0),
    "atc": (_STATE, ACCESS_SETTINGS, 0),
    "rack": (_STATE, ACCESS_SETTINGS, 0),
    "vacuum_table": (_STATE, ACCESS_SETTINGS, 0),
    "heated_bed": (_STATE, ACCESS_SETTINGS, 0),
    "hydra_flasher": (("/api/hardware/canota/version", "/api/hardware/canota/flash"), ACCESS_ANY, 0),
    "hydra_tester": (_STATE, ACCESS_ANY, 0),
    "kinematic_brain_stage": (_STATE, ACCESS_SETTINGS, 0),
    "urtc_flasher": (("/api/hardware/canota/version", "/api/hardware/canota/flash"), ACCESS_ANY, 0),
    "urtc_tester": (_STATE, ACCESS_ANY, 0),
    "ecosystem_services": (("/api/ecosystem/status", "/api/ecosystem/service/{unit}/{action}"), ACCESS_ANY, 0),
    "ecosystem_map": (("/api/ecosystem/status", "/api/ecosystem/health"), ACCESS_ANY, 0),
    "ecosystem_health": (("/api/ecosystem/health", "/api/ecosystem/node-health"), ACCESS_ANY, 0),
    "ecosystem_planning": (("/api/ai/{service}{path}",), ACCESS_ANY, 0),
    "ecosystem_telemetry": (("/api/telemetry/query", "/api/telemetry/aggregate", "/api/telemetry/downsample-plan"), ACCESS_ANY, 0),
    "ai_family": (("/api/ecosystem/status",), ACCESS_ANY, 0),
    "admin_clients": (("/api/admin/clients",), ACCESS_ADMIN, 5),
    "logs": ((), ACCESS_LOCAL, 0),
    "admin_logs": (("/api/admin/logs",), ACCESS_ADMIN, 3),
    "audit_record": (("/api/audit",), ACCESS_ADMIN, 0),
    "safety_limits": (("/api/safety-limits", "/api/admin/safety-limits"), ACCESS_ADMIN, 10),
    "admin_server": (("/api/admin/server-config", "/api/admin/restart", "/api/hydra-info", "/api/admin/watch/release-notice"), ACCESS_ADMIN, 0),
    "system_supervisor": (("/api/system/supervisor",), ACCESS_ADMIN, 0),
    "setup_preferences": ((), ACCESS_LOCAL, 0),
    "setup_help": (("/api/docs/search",), ACCESS_ANY, 0),
    "users": (("/api/users",), ACCESS_ADMIN, 0),
    "setup_security": (("/api/admin/jwt-keys", "/api/admin/jwt-keys/rotate"), ACCESS_ADMIN, 0),
    "setup_notifications": (("/api/admin/push",), ACCESS_ADMIN, 0),
    "setup_remote": (_STATE, ACCESS_SETTINGS, 0),
    "submitted_models": (("/api/models",), ACCESS_ANY, 0),
    "updates": (("/api/admin/self-update", "/api/admin/fleet-update", "/api/admin/update-bundle", "/api/admin/app-updates"), ACCESS_ADMIN, 0),
    "setup_versions": (("/api/hydra-info", "/api/ecosystem/status"), ACCESS_ANY, 0),
    "setup_installation": (("/api/hydra-info", "/api/ecosystem/status"), ACCESS_ANY, 0),
    "setup_history": (("/api/connections/clients", "/api/connections/events", "/api/audit"), ACCESS_ANY, 0),
}


def chapter_ids() -> list[str]:
    """The screens that have a chapter, in the order of the menu (a tab of the configuration comes in its place)."""
    return [key for entry in nav_items.MENU for key in entry.views]


def text_key(screen: str, level: str) -> str:
    """The language key of a written level of a chapter."""
    return f"HELP_CH_{screen.upper()}_{level.upper()}"


def title(screen: str) -> str:
    """"Group / Screen" of a chapter; for a tab of the configuration "Configuration / Tab"."""
    entry = nav_items.entry_of(screen)
    if entry is None:
        return ""
    if screen in nav_items.SETTINGS_TABS:
        return f"{_(entry.label)} / {_(nav_items.PANEL_LABELS[screen])}"
    return f"{_(nav_items.GROUP_LABEL_KEYS[entry.group])} / {_(entry.label)}"


def technical_text(screen: str) -> str:
    """What a screen asks of the server, who may use it and how often it asks, as sentences of the language of the interface."""
    routes, access, poll = CHAPTER_FACTS.get(screen, ((), ACCESS_ANY, 0))
    parts = []
    if routes:
        parts.append(_("HELP_TECH_ROUTES", routes=", ".join(routes)))
    elif access == ACCESS_LOCAL:
        parts.append(_("HELP_TECH_LOCAL"))
    if access == ACCESS_ADMIN:
        parts.append(_("HELP_TECH_ADMIN"))
    elif access == ACCESS_SETTINGS:
        parts.append(_("HELP_TECH_SETTINGS"))
    if poll:
        parts.append(_("HELP_TECH_POLL", seconds=poll))
    return " ".join(parts)


def level_text(screen: str, level: str) -> str:
    """One level of a chapter."""
    return technical_text(screen) if level == "technical" else _(text_key(screen, level))


def lines(screen: str, level: str) -> list[tuple[str, str]]:
    """The (level, text) pairs a chapter shows at a level: the four of them for "all", one for a level."""
    chosen: Iterable[str] = CHAPTER_LEVELS if level == "all" else (level,)
    return [(item, level_text(screen, item)) for item in chosen if item in CHAPTER_LEVELS]

