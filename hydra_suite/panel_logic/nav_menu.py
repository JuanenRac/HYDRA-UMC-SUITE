# =============================================================================
# HYDRA-UMC SUITE - panel_logic/nav_menu.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The grouped side menu without any window toolkit, the same idea as the side menu of HYDRA-UMC STUDIO: every screen in one list, in six groups
# that fold, with the configuration as one entry that holds its tabs in four groups. Which groups are folded and whether the earlier "classic
# menu" (a root menu with submenus) is used are kept in the configuration file of the program, never sent to a server. Until a person folds a
# group, every group is open when the whole menu fits in the window, else only "Operate" and the group of the screen shown. Everything here
# is a plain value that the one menu of the interface draws; the list of screens is hydra_suite/nav_items.py.
# =============================================================================
from __future__ import annotations

from collections.abc import Callable, Iterable

from hydra_suite import nav_items

CLASSIC_KEY = "classic_menu"
CLOSED_KEY = "nav_closed"

#: The height of a group heading and of an entry of the menu, and of what the window keeps for its own bars, in pixels.
GROUP_PX = 30
ENTRY_PX = 35
BARS_PX = 90


def classic_from_config(config: object) -> bool:
    """Whether the earlier menu is used: only when the configuration says exactly true (the grouped menu is the default)."""
    return isinstance(config, dict) and config.get(CLASSIC_KEY) is True


def config_update_classic(on: bool) -> dict:
    return {CLASSIC_KEY: bool(on)}


def closed_from_config(config: object) -> list[str] | None:
    """The folded groups kept in the configuration, in the order of the menu, without anything unknown; None when nothing was ever kept."""
    value = config.get(CLOSED_KEY) if isinstance(config, dict) else None
    if not isinstance(value, list):
        return None
    return [group for group in nav_items.NAV_GROUPS if group in value]


def config_update_closed(closed: Iterable[str]) -> dict:
    kept = set(closed)
    return {CLOSED_KEY: [group for group in nav_items.NAV_GROUPS if group in kept]}


def visible_entries(is_admin: bool) -> list[nav_items.MenuEntry]:
    """The entries offered to an account: the administration ones only to an administrator."""
    return [entry for entry in nav_items.MENU if is_admin or not entry.admin]


def group_sizes(is_admin: bool) -> list[tuple[str, int]]:
    """(group, number of entries offered) for the groups that have any entry, in the order of the menu."""
    entries = visible_entries(is_admin)
    sizes = [(group, sum(1 for entry in entries if entry.group == group)) for group in nav_items.NAV_GROUPS]
    return [(group, count) for group, count in sizes if count]


def default_closed(height: int, sizes: Iterable[tuple[str, int]], current: str | None) -> list[str]:
    """The groups that start folded: none when the whole menu fits in the window, else every group but "operate" and the one of the screen shown."""
    sizes = list(sizes)
    needed = sum(GROUP_PX + count * ENTRY_PX for _group, count in sizes)
    if needed <= height - BARS_PX:
        return []
    return [group for group, _count in sizes if group != "operate" and group != current]


def opened_for(closed: Iterable[str], panel_key: str) -> list[str]:
    """The folded groups after a screen is opened (from the menu, a tour or a link inside a panel): its own group is no longer folded."""
    group = nav_items.group_of(panel_key)
    return [item for item in closed if item != group]


def toggled(closed: Iterable[str], group: str) -> list[str]:
    """The folded groups after the heading of a group is pressed; an unknown group changes nothing."""
    closed = list(closed)
    if group not in nav_items.NAV_GROUPS:
        return closed
    kept = set(closed) ^ {group}
    return [item for item in nav_items.NAV_GROUPS if item in kept]


def entry_key(entry: nav_items.MenuEntry, last_tab: str = "") -> str:
    """The screen an entry opens: the first of its screens, or for the configuration the tab that was open last."""
    return last_tab if entry.id == nav_items.SETTINGS_ENTRY and last_tab in entry.views else entry.views[0]


def build_groups(active_key: str, closed: Iterable[str], is_admin: bool, label: Callable[[str], str], last_tab: str = "") -> list[dict]:
    """What the menu draws: the groups with their entries, which is open and which entry holds the screen shown. `label` turns a language key into text."""
    closed = set(closed)
    entries = visible_entries(is_admin)
    groups = []
    for group in nav_items.NAV_GROUPS:
        items = [entry for entry in entries if entry.group == group]
        if not items:
            continue
        groups.append({
            "id": group,
            "label": label(nav_items.GROUP_LABEL_KEYS[group]),
            "open": group not in closed,
            "entries": [
                {"id": entry.id, "label": label(entry.label), "key": entry_key(entry, last_tab), "active": active_key in entry.views}
                for entry in items
            ],
        })
    return groups


def title(active_key: str, label: Callable[[str], str]) -> str:
    """"Group / Screen" for the screen shown; empty for a key that is not in the menu."""
    entry = nav_items.entry_of(active_key)
    if entry is None:
        return ""
    return f"{label(nav_items.GROUP_LABEL_KEYS[entry.group])} / {label(entry.label)}"


def settings_tabs(active_key: str, label: Callable[[str], str]) -> list[dict]:
    """The tabs of the configuration in their four groups while one of them is the screen shown; an empty list on any other screen."""
    if active_key not in nav_items.SETTINGS_TABS:
        return []
    return [
        {
            "id": group,
            "label": label(nav_items.SETTINGS_GROUP_LABEL_KEYS[group]),
            "tabs": [{"label": label(nav_items.PANEL_LABELS[key]), "key": key, "active": key == active_key} for key in tabs],
        }
        for group, tabs in nav_items.SETTINGS_GROUPS
    ]



def path_to(panel_key: str, classic: bool, label: Callable[[str], str]) -> str:
    """Where a screen is, up to the screen itself, as a guide names it: in the classic menu the section of the ecosystem block (or the submenu); in
    the grouped menu the group and, for a tab of the configuration, "Group > Configuration"."""
    if classic:
        lists = (
            (nav_items.HYDRAUMC_ECOSYSTEM_ITEMS, "NAV_SECTION_ECOSYSTEM"),
            (nav_items.INDUSTRIAL_ITEMS, "NAV_CATEGORY_INDUSTRIAL"),
            (nav_items.URTC_ITEMS, "NAV_CATEGORY_URTC"),
            (nav_items.HYDRAUMC_ITEMS, "NAV_CATEGORY_HYDRA_UMC"),
        )
        return next((label(name) for items, name in lists if any(key == panel_key for _label, key in items)), "")
    entry = nav_items.entry_of(panel_key)
    if entry is None:
        return ""
    group = label(nav_items.GROUP_LABEL_KEYS[entry.group])
    return f"{group} > {label(entry.label)}" if panel_key in nav_items.SETTINGS_TABS else group
