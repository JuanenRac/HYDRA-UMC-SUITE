# =============================================================================
# HYDRA-UMC SUITE - nav_items.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The navigation of the interface: a root menu plus three submenus (Industrial, URTC and HYDRA-UMC with its
# Ecosystem block), the same drill-down shape as HYDRA-UMC-STUDIO's sidebar. Each entry is a pair of the
# language key of its label and the key of the panel it opens. The interface and the checks both read this
# one list, so a panel cannot be added to one and forgotten in the other.
# =============================================================================
from __future__ import annotations

from dataclasses import dataclass

ROOT_ITEMS: tuple[tuple[str, str], ...] = (
    ("DOCK_SERVERS", "servers"),
    ("DOCK_OVERVIEW", "overview"),
    ("DOCK_SWARM", "swarm"),
    ("DOCK_VIEWPORT", "viewport"),
    ("DOCK_ROBOT_CONTROL", "robot"),
    ("DOCK_TRAJECTORY", "trajectory"),
    ("TAB_CAMERAS", "cameras"),
    ("TAB_CAMERA_MEDIA", "camera_media"),
    ("DOCK_LOGS", "logs"),
)

# (label key, panel key) pairs per submenu, matching the groupings of HYDRA-UMC-STUDIO's sidebar.
INDUSTRIAL_ITEMS: tuple[tuple[str, str], ...] = (
    ("DOCK_ROBOTS_CATALOG", "robots_catalog"),
    ("HEADING_XY_TABLE", "xy_table"),
    ("HEADING_ATC", "atc"),
    ("HEADING_RACK_MANAGER", "rack"),
    ("HEADING_PICK_AND_PLACE", "pick_and_place"),
    ("HEADING_CNC", "cnc"),
    ("HEADING_LASER", "laser"),
    ("HEADING_VACUUM_TABLE", "vacuum_table"),
    ("HEADING_HEATED_BED", "heated_bed"),
)

URTC_ITEMS: tuple[tuple[str, str], ...] = (
    ("NAV_FLASHER_STUDIO", "urtc_flasher"),
    ("NAV_TESTER_CENTER", "urtc_tester"),
)

HYDRAUMC_ITEMS: tuple[tuple[str, str], ...] = (
    ("NAV_FIRMWARE_UPDATE", "hydra_flasher"),
    ("NAV_HARDWARE_TESTER", "hydra_tester"),
    ("HEADING_KINEMATIC_BRAIN_STAGE", "kinematic_brain_stage"),
)

# The Setup screens, at the end of the Ecosystem block: the installed versions, the first-run checklist, the sign-in security, the remote
# access setup, the state of the push notifications and the history. Each mirrors a tab of the configuration window of HYDRA-UMC-STUDIO.
SETUP_ITEMS: tuple[tuple[str, str], ...] = (
    ("DOCK_SETUP_VERSIONS", "setup_versions"),
    ("DOCK_SETUP_INSTALLATION", "setup_installation"),
    ("DOCK_SETUP_SECURITY", "setup_security"),
    ("DOCK_SETUP_REMOTE", "setup_remote"),
    ("DOCK_SETUP_NOTIFICATIONS", "setup_notifications"),
    ("DOCK_SETUP_HISTORY", "setup_history"),
    ("DOCK_SETUP_HELP", "setup_help"),
    ("DOCK_SETUP_PREFERENCES", "setup_preferences"),
)

# The second block of the HYDRA-UMC submenu, under its own "Ecosystem" header: services, telemetry, the AI
# family and the administration screens. The administration screens answer with a refusal to an account that is
# not an administrator, and the safety limits screen says so instead of offering its controls.
HYDRAUMC_ECOSYSTEM_ITEMS: tuple[tuple[str, str], ...] = (
    ("DOCK_ECOSYSTEM_MAP", "ecosystem_map"),
    ("DOCK_ECOSYSTEM_SERVICES", "ecosystem_services"),
    ("DOCK_ECOSYSTEM_TELEMETRY", "ecosystem_telemetry"),
    ("DOCK_ECOSYSTEM_HEALTH", "ecosystem_health"),
    ("DOCK_UPDATES", "updates"),
    ("DOCK_ECOSYSTEM_PLANNING", "ecosystem_planning"),
    ("DOCK_AI_FAMILY", "ai_family"),
    ("DOCK_ADMIN_CLIENTS", "admin_clients"),
    ("DOCK_ADMIN_LOGS", "admin_logs"),
    ("DOCK_ADMIN_SERVER", "admin_server"),
    ("DOCK_SAFETY_LIMITS", "safety_limits"),
    ("DOCK_AUDIT_RECORD", "audit_record"),
    ("COMMON_USERS", "users"),
    ("DOCK_SUBMITTED_MODELS", "submitted_models"),
    ("DOCK_SYSTEM_SUPERVISOR", "system_supervisor"),
    *SETUP_ITEMS,
)

# Every panel key the navigation can reach.
ALL_DOCK_KEYS = frozenset(
    key
    for _label, key in (
        *ROOT_ITEMS, *INDUSTRIAL_ITEMS, *URTC_ITEMS, *HYDRAUMC_ITEMS, *HYDRAUMC_ECOSYSTEM_ITEMS,
    )
)


# =============================================================================
# The one list of the screens, in groups (the same six groups as the side menu of HYDRA-UMC-STUDIO)
# =============================================================================
# The grouped menu, the screen titles, the Help and the checks read this list, so a screen cannot be added to one place and forgotten in another.
# The lists above are the "classic menu" (root menu and submenus): they are kept for two versions and must name exactly the same panels.
NAV_GROUPS: tuple[str, ...] = ("operate", "work", "equipment", "boards", "ecosystem", "admin")

#: The language key of the name of each group.
GROUP_LABEL_KEYS: dict[str, str] = {group: f"NAV_GROUP_{group.upper()}" for group in NAV_GROUPS}

#: The panel that holds the tabs of the configuration; its entry opens the first tab.
SETTINGS_ENTRY = "settings"

#: The tabs of the configuration in four groups, as in the configuration of HYDRA-UMC-STUDIO ("mine", "people and notices", "my cell", "system").
#: Each tab is a panel of the navigation; a screen of the parity work is added to the group it belongs to.
SETTINGS_GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("mine", ("setup_preferences", "setup_help")),
    ("people", ("users", "setup_security", "setup_notifications", "setup_remote")),
    ("cell", ("submitted_models",)),
    ("system", ("updates", "setup_versions", "setup_installation", "setup_history")),
)

#: The language key of the name of each group of the configuration.
SETTINGS_GROUP_LABEL_KEYS: dict[str, str] = {group: f"NAV_SETTINGS_{group.upper()}" for group, _tabs in SETTINGS_GROUPS}

SETTINGS_TABS: tuple[str, ...] = tuple(key for _group, tabs in SETTINGS_GROUPS for key in tabs)


@dataclass(frozen=True)
class MenuEntry:
    """One line of the grouped menu: the screens it holds (the first is the one it opens), whether only an administrator is offered it."""

    id: str
    group: str
    label: str
    views: tuple[str, ...]
    admin: bool = False


def _entry(group: str, label: str, *views: str, admin: bool = False, entry_id: str = "") -> MenuEntry:
    return MenuEntry(entry_id or views[0], group, label, tuple(views), admin)


#: The grouped menu, in order. The accounts that are not administrators are not offered the entries marked `admin`; the configuration and the
#: log of this program are offered to everyone.
MENU: tuple[MenuEntry, ...] = (
    _entry("operate", "DOCK_SERVERS", "servers"),
    _entry("operate", "DOCK_OVERVIEW", "overview"),
    _entry("operate", "DOCK_SWARM", "swarm"),
    _entry("operate", "DOCK_VIEWPORT", "viewport"),
    _entry("operate", "DOCK_ROBOT_CONTROL", "robot"),
    _entry("operate", "TAB_CAMERAS", "cameras"),
    _entry("operate", "TAB_CAMERA_MEDIA", "camera_media"),
    _entry("work", "DOCK_TRAJECTORY", "trajectory"),
    _entry("work", "HEADING_PICK_AND_PLACE", "pick_and_place"),
    _entry("work", "HEADING_CNC", "cnc"),
    _entry("work", "HEADING_LASER", "laser"),
    _entry("equipment", "DOCK_ROBOTS_CATALOG", "robots_catalog"),
    _entry("equipment", "HEADING_XY_TABLE", "xy_table"),
    _entry("equipment", "HEADING_ATC", "atc"),
    _entry("equipment", "HEADING_RACK_MANAGER", "rack"),
    _entry("equipment", "HEADING_VACUUM_TABLE", "vacuum_table"),
    _entry("equipment", "HEADING_HEATED_BED", "heated_bed"),
    _entry("boards", "NAV_FIRMWARE_UPDATE", "hydra_flasher"),
    _entry("boards", "NAV_HARDWARE_TESTER", "hydra_tester"),
    _entry("boards", "HEADING_KINEMATIC_BRAIN_STAGE", "kinematic_brain_stage"),
    _entry("boards", "NAV_FLASHER_STUDIO", "urtc_flasher"),
    _entry("boards", "NAV_TESTER_CENTER", "urtc_tester"),
    _entry("ecosystem", "DOCK_ECOSYSTEM_SERVICES", "ecosystem_services"),
    _entry("ecosystem", "DOCK_ECOSYSTEM_MAP", "ecosystem_map"),
    _entry("ecosystem", "DOCK_ECOSYSTEM_HEALTH", "ecosystem_health"),
    _entry("ecosystem", "DOCK_ECOSYSTEM_PLANNING", "ecosystem_planning"),
    _entry("ecosystem", "DOCK_ECOSYSTEM_TELEMETRY", "ecosystem_telemetry"),
    _entry("ecosystem", "DOCK_AI_FAMILY", "ai_family"),
    _entry("admin", "DOCK_ADMIN_CLIENTS", "admin_clients", admin=True),
    _entry("admin", "DOCK_LOGS", "logs"),
    _entry("admin", "DOCK_ADMIN_LOGS", "admin_logs", admin=True),
    _entry("admin", "DOCK_AUDIT_RECORD", "audit_record", admin=True),
    _entry("admin", "DOCK_SAFETY_LIMITS", "safety_limits", admin=True),
    _entry("admin", "DOCK_ADMIN_SERVER", "admin_server", admin=True),
    _entry("admin", "DOCK_SYSTEM_SUPERVISOR", "system_supervisor", admin=True),
    _entry("admin", "NAV_SETTINGS", *SETTINGS_TABS, entry_id=SETTINGS_ENTRY),
)

#: Every panel key and the label of its entry or tab, for the titles of the screens and of the tabs.
PANEL_LABELS: dict[str, str] = {
    key: label
    for label, key in (
        *ROOT_ITEMS, *INDUSTRIAL_ITEMS, *URTC_ITEMS, *HYDRAUMC_ITEMS, *HYDRAUMC_ECOSYSTEM_ITEMS,
    )
}


def entry_of(panel_key: str) -> MenuEntry | None:
    """The entry of the grouped menu that holds a panel."""
    return next((entry for entry in MENU if panel_key in entry.views), None)


def group_of(panel_key: str) -> str | None:
    entry = entry_of(panel_key)
    return entry.group if entry is not None else None


def settings_group_of(panel_key: str) -> str | None:
    """The group of the configuration a tab belongs to (None for a panel that is not a tab)."""
    return next((group for group, tabs in SETTINGS_GROUPS if panel_key in tabs), None)
