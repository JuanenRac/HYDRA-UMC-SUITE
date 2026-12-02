# =============================================================================
# HYDRA-UMC SUITE - tests/verify_nav_model.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# Verifies, without any window, the one list of the screens and the grouped menu built on it: every panel of the navigation is in exactly one
# entry of one of the six groups, the earlier (classic) menu names the very same panels, the tabs of the configuration are in four groups and
# every tab is a panel, the groups and the screens agree with the side menu of HYDRA-UMC STUDIO (tests/fixtures/studio_nav.json), what an
# account that is not an administrator is offered, the folded groups and the choice of the classic menu kept in the configuration file (an
# unknown value means the default), the title "Group / Screen", the tabs shown only while one of them is on screen, and that every sentence the
# menu uses exists in all eight languages.
# =============================================================================
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, ".")

from hydra_suite import nav_items as nav
from hydra_suite.i18n import _
from hydra_suite.panel_logic import nav_menu

failures = 0


def check(label, actual, expected):
    global failures
    if actual != expected:
        print(f"FAIL {label}: expected {expected!r}, got {actual!r}")
        failures += 1
    else:
        print(f"ok   {label}")


def label(key):
    return f"<{key}>"


# -- the list ------------------------------------------------------------------------------------------------------------------------
check("there are six groups, in the order of the menu", nav.NAV_GROUPS, ("operate", "work", "equipment", "boards", "ecosystem", "admin"))
ids = [entry.id for entry in nav.MENU]
check("the entries have unique ids", len(ids), len(set(ids)))
views = [view for entry in nav.MENU for view in entry.views]
check("no panel is in two entries", len(views), len(set(views)))
check("every panel of the navigation is in an entry, and nothing else is", set(views), set(nav.ALL_DOCK_KEYS))
check("every entry belongs to a known group and holds a screen", all(entry.group in nav.NAV_GROUPS and entry.views for entry in nav.MENU), True)
check("every group has at least one entry", {entry.group for entry in nav.MENU}, set(nav.NAV_GROUPS))
check("the entries of a group are together, in the order of the groups", [entry.group for entry in nav.MENU], sorted((entry.group for entry in nav.MENU), key=nav.NAV_GROUPS.index))
check("every entry has a label of its own that the language files have", all(entry.label in nav.PANEL_LABELS.values() or entry.label == "NAV_SETTINGS" for entry in nav.MENU), True)
check("the label of a panel is the label the classic menu shows", {entry.label for entry in nav.MENU if entry.id != nav.SETTINGS_ENTRY}, {nav.PANEL_LABELS[entry.views[0]] for entry in nav.MENU if entry.id != nav.SETTINGS_ENTRY})
check("the group of a panel is found from its key", (nav.group_of("cnc"), nav.group_of("setup_help"), nav.group_of("nothing")), ("work", "admin", None))
check("the entry of a panel is found from its key", (nav.entry_of("setup_history").id, nav.entry_of("cnc").id, nav.entry_of("nothing")), (nav.SETTINGS_ENTRY, "cnc", None))

# the classic menu (root menu and submenus) names the same panels
classic = [key for items in (nav.ROOT_ITEMS, nav.INDUSTRIAL_ITEMS, nav.URTC_ITEMS, nav.HYDRAUMC_ITEMS, nav.HYDRAUMC_ECOSYSTEM_ITEMS) for _label, key in items]
check("the classic menu names every panel once", len(classic), len(set(classic)))
check("the classic menu and the grouped menu name the same panels", set(classic), set(views))
classic_labels = {key: label_key for items in (nav.ROOT_ITEMS, nav.INDUSTRIAL_ITEMS, nav.URTC_ITEMS, nav.HYDRAUMC_ITEMS, nav.HYDRAUMC_ECOSYSTEM_ITEMS) for label_key, key in items}
check("the labels of the panels are the ones of the classic menu", nav.PANEL_LABELS, classic_labels)

# -- the configuration ---------------------------------------------------------------------------------------------------------------
check("the configuration has four groups", [group for group, _tabs in nav.SETTINGS_GROUPS], ["mine", "people", "cell", "system"])
check("every group of the configuration has a tab", all(tabs for _group, tabs in nav.SETTINGS_GROUPS), True)
check("no tab is in two groups", len(nav.SETTINGS_TABS), len(set(nav.SETTINGS_TABS)))
check("every tab is a panel of the navigation", set(nav.SETTINGS_TABS) <= set(nav.ALL_DOCK_KEYS), True)
check("the entry of the configuration holds all the tabs and opens the first", (nav.entry_of("setup_help").views, nav.entry_of("setup_help").views[0]), (nav.SETTINGS_TABS, "setup_preferences"))
check("the Preferences and the Help need no administrator", (nav.entry_of("setup_preferences").admin, nav.MENU[-1].admin), (False, False))
check("the group of a tab is found from its key", (nav.settings_group_of("setup_help"), nav.settings_group_of("updates"), nav.settings_group_of("cnc")), ("mine", "system", None))
check("every Setup screen is a tab", {key for _l, key in nav.SETUP_ITEMS} <= set(nav.SETTINGS_TABS), True)

# -- the same groups as STUDIO -------------------------------------------------------------------------------------------------------------
studio = json.loads(Path("tests/fixtures/studio_nav.json").read_text(encoding="utf-8"))
check("the six groups are the ones of Studio, in its order", list(nav.NAV_GROUPS), studio["groups"])
check("the four groups of the configuration are the ones of Studio", [group for group, _tabs in nav.SETTINGS_GROUPS], studio["settings_groups"])
for studio_id, facts in studio["screens"].items():
    panel = facts["panel"]
    entry = nav.entry_of(panel)
    check(f"{panel} is in the group {facts['group']} like {studio_id} in Studio", entry.group if entry else None, facts["group"])
    check(f"{panel} is offered to administrators only when {studio_id} is in Studio", entry.admin if entry else None, bool(facts.get("admin")))
for studio_id, facts in studio["settings_tabs"].items():
    check(f"the tab {facts['panel']} is in the group {facts['group']} like {studio_id} in Studio", nav.settings_group_of(facts["panel"]), facts["group"])

# -- the folded groups and the classic menu in the configuration file ---------------------------------------------------------------
check("the grouped menu is the default", [nav_menu.classic_from_config(c) for c in ({}, {"classic_menu": False}, {"classic_menu": 1}, {"classic_menu": "yes"}, {"classic_menu": None}, None, [], "x")], [False] * 8)
check("the classic menu is used only when the configuration says exactly true", nav_menu.classic_from_config({"classic_menu": True}), True)
check("the classic menu is kept under its own key", (nav_menu.config_update_classic(True), nav_menu.config_update_classic(0)), ({"classic_menu": True}, {"classic_menu": False}))
check("nothing kept means no choice", [nav_menu.closed_from_config(c) for c in ({}, None, [], "x", {"nav_closed": "work"}, {"nav_closed": None}, {"nav_closed": {"work": 1}})], [None] * 7)
check("the folded groups are read in the order of the menu", nav_menu.closed_from_config({"nav_closed": ["admin", "work"]}), ["work", "admin"])
check("an unknown group in the configuration is dropped", nav_menu.closed_from_config({"nav_closed": ["work", "nope", 3, None, "work"]}), ["work"])
check("an empty list is a choice: nothing folded", nav_menu.closed_from_config({"nav_closed": []}), [])
check("the folded groups are kept in the order of the menu without repeats", nav_menu.config_update_closed(["admin", "work", "work", "nope"]), {"nav_closed": ["work", "admin"]})
check("pressing a heading folds the group and pressing it again unfolds it", (nav_menu.toggled([], "work"), nav_menu.toggled(["work"], "work"), nav_menu.toggled(["admin"], "work")), (["work"], [], ["work", "admin"]))
check("pressing something that is not a group changes nothing", nav_menu.toggled(["work"], "nope"), ["work"])
check("opening a screen unfolds its group only", (nav_menu.opened_for(["work", "admin"], "cnc"), nav_menu.opened_for(["work", "admin"], "setup_help"), nav_menu.opened_for(["work"], "nothing")), (["admin"], ["work"], ["work"]))

# -- what an account is offered -------------------------------------------------------------------------------------------------------
everyone = nav_menu.visible_entries(False)
admins = nav_menu.visible_entries(True)
check("an administrator is offered every entry", len(admins), len(nav.MENU))
check("another account is offered everything but the administration screens", {entry.id for entry in nav.MENU} - {entry.id for entry in everyone}, {"admin_clients", "admin_logs", "audit_record", "safety_limits", "admin_server", "system_supervisor"})
check("the configuration and the log of this program are offered to everyone", {"settings", "logs"} <= {entry.id for entry in everyone}, True)
check("the sizes count the entries each group offers", dict(nav_menu.group_sizes(False))["admin"], 2)
check("a group with no entry for the account is not listed", [group for group, _count in nav_menu.group_sizes(False)], list(nav.NAV_GROUPS))

# -- which groups start folded ------------------------------------------------------------------------------------------------------
sizes = nav_menu.group_sizes(True)
need = sum(nav_menu.GROUP_PX + count * nav_menu.ENTRY_PX for _g, count in sizes)
check("a window that fits the whole menu folds nothing", nav_menu.default_closed(need + nav_menu.BARS_PX, sizes, "work"), [])
check("a smaller window folds every group but Operate and the one of the screen shown", nav_menu.default_closed(need + nav_menu.BARS_PX - 1, sizes, "work"), ["equipment", "boards", "ecosystem", "admin"])
check("with the screen shown in Operate only the others are folded", nav_menu.default_closed(300, sizes, "operate"), ["work", "equipment", "boards", "ecosystem", "admin"])
check("a screen of no group folds all but Operate", nav_menu.default_closed(300, sizes, None), ["work", "equipment", "boards", "ecosystem", "admin"])

# -- what the menu draws -------------------------------------------------------------------------------------------------------------
groups = nav_menu.build_groups("cnc", ["equipment"], True, label)
check("the menu draws the six groups for an administrator", [g["id"] for g in groups], list(nav.NAV_GROUPS))
check("a folded group is not open and the others are", {g["id"]: g["open"] for g in groups}, {"operate": True, "work": True, "equipment": False, "boards": True, "ecosystem": True, "admin": True})
check("the headings carry the label of the group", groups[0]["label"], "<NAV_GROUP_OPERATE>")
check("only the entry that holds the screen is active", [e["id"] for g in groups for e in g["entries"] if e["active"]], ["cnc"])
check("an entry opens its first screen", {e["id"]: e["key"] for g in groups for e in g["entries"]}["pick_and_place"], "pick_and_place")
check("the configuration is active on each of its tabs", [any(e["active"] for e in g["entries"] if e["id"] == "settings") for g in nav_menu.build_groups("users", [], True, label) if g["id"] == "admin"], [True])
check("the configuration opens the first tab, or the one open last", ({e["id"]: e["key"] for g in groups for e in g["entries"]}["settings"], {e["id"]: e["key"] for g in nav_menu.build_groups("cnc", [], True, label, "setup_history") for e in g["entries"]}["settings"], {e["id"]: e["key"] for g in nav_menu.build_groups("cnc", [], True, label, "cnc") for e in g["entries"]}["settings"]), ("setup_preferences", "setup_history", "setup_preferences"))
plain = nav_menu.build_groups("overview", [], False, label)
check("an account that is not an administrator is offered two entries in Administration", [e["id"] for g in plain if g["id"] == "admin" for e in g["entries"]], ["logs", "settings"])
check("the title is Group / Screen", (nav_menu.title("cnc", label), nav_menu.title("setup_help", label)), ("<NAV_GROUP_WORK> / <HEADING_CNC>", "<NAV_GROUP_ADMIN> / <NAV_SETTINGS>"))
check("a key that is not in the menu has no title", nav_menu.title("nothing", label), "")
check("the tabs are shown only while one of them is on screen", (nav_menu.settings_tabs("cnc", label), len(nav_menu.settings_tabs("setup_help", label))), ([], 4))
tabs = nav_menu.settings_tabs("updates", label)
check("the four groups of the configuration hold every tab once", [tab["key"] for group in tabs for tab in group["tabs"]], list(nav.SETTINGS_TABS))
check("the tab on screen is the only active one", [tab["key"] for group in tabs for tab in group["tabs"] if tab["active"]], ["updates"])
check("the groups of the configuration carry their labels", [group["label"] for group in tabs], ["<NAV_SETTINGS_MINE>", "<NAV_SETTINGS_PEOPLE>", "<NAV_SETTINGS_CELL>", "<NAV_SETTINGS_SYSTEM>"])

# -- the same text in the language of the interface ---------------------------------------------------------------------------------
check("a group is named in the language of the interface", (_("NAV_GROUP_OPERATE") != "NAV_GROUP_OPERATE", nav_menu.title("cnc", _).count(" / ")), (True, 1))

# -- the interface draws the list ----------------------------------------------------------------------------------------------------
qml = Path("assets/qml/Main.qml").read_text(encoding="utf-8")
check("the interface draws the groups of the bridge and folds them with the headings", all(text in qml for text in ("suiteBackend.navGroups", "suiteBackend.toggleNavGroup(", "suiteBackend.navFitHeight(")), True)
check("the entries open the screen the bridge names", "onActivated: suiteBackend.navigatePanel(modelData.key)" in qml, True)
check("the earlier root menu and submenus are drawn only in the classic menu", (qml.count('visible: suiteBackend.classicMenu && window.navPage === "root"'), qml.count('visible: suiteBackend.classicMenu && window.navPage !== "root"')), (1, 1))
check("the grouped menu is drawn unless the classic menu is chosen", 'visible: !suiteBackend.classicMenu' in qml, True)
check("the title and the tabs of the configuration come from the bridge", all(text in qml for text in ("suiteBackend.navTitle", "suiteBackend.settingsTabs")), True)
check("a tab of the configuration opens its screen", "onClicked: suiteBackend.navigatePanel(modelData.key)" in qml, True)

# -- the eight languages ----------------------------------------------------------------------------------------------------------------
KEYS = ["NAV_MENU", "NAV_SETTINGS", *nav.GROUP_LABEL_KEYS.values(), *nav.SETTINGS_GROUP_LABEL_KEYS.values()]


def read(path):
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.startswith("#"):
            key, _sep, value = line.partition("=")
            values[key] = value
    return values


english = read(Path("language/english.lng"))
check("the sentences of the menu are in English", [k for k in KEYS if not english.get(k, "").strip()], [])
for path in sorted(Path("language").glob("*.lng")):
    values = read(path)
    check(f"{path.name} has every sentence of the menu", [k for k in KEYS if not values.get(k, "").strip()], [])
    check(f"{path.name} keeps the placeholders of English", [k for k in KEYS if sorted(re.findall(r"\{\w+\}", values.get(k, ""))) != sorted(re.findall(r"\{\w+\}", english[k]))], [])
    if path.name not in ("english.lng", "german.lng", "french.lng", "italian.lng", "portuguese.lng"):
        # Spanish, Japanese and Chinese never leave a group in English; the others share words with English (System, Ecosystem)
        check(f"{path.name} names the groups in its own language", [k for k in KEYS if values[k] == english[k] and k != "NAV_SETTINGS_SYSTEM"], [])

print(f"FAILURES: {failures}")
sys.exit(1 if failures else 0)
