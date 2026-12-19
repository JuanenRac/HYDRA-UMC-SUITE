# =============================================================================
# HYDRA-UMC SUITE - tests/verify_help_levels.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# Verifies, without any window, the Help by level: the three levels and "all", what each level shows, the search (case, accents, several words,
# a pasted text), the level kept in the configuration (an unknown value means all), that every guide has its question and its steps in all
# eight languages with the same placeholders, that the steps name only screens that exist in the navigation, and that the screen is in the
# navigation and drawn by the generic screen.
# =============================================================================
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, ".")

from hydra_suite import i18n
from hydra_suite import nav_items
from hydra_suite.i18n import _
from hydra_suite.panel_logic import help_chapters
from hydra_suite.panel_logic import help_levels as hl
from hydra_suite.panel_logic import nav_menu
from hydra_suite.panel_logic import setup_screens

failures = 0


def check(label, actual, expected):
    global failures
    if actual != expected:
        print(f"FAIL {label}: expected {expected!r}, got {actual!r}")
        failures += 1
    else:
        print(f"ok   {label}")


ids = [t[0] for t in hl.TOPICS]
check("the guide ids are unique", len(ids), len(set(ids)))
check("every guide has a known level other than all", {t[1] for t in hl.TOPICS} <= set(hl.LEVELS) - {"all"}, True)
check("all four levels have guides", {t[1] for t in hl.TOPICS}, {"basic", "medium", "advanced", "technical"})
check("the levels are all and the four levels of a chapter", hl.LEVELS, ("all", *help_chapters.CHAPTER_LEVELS))
check("there are at least ten guides", len(hl.TOPICS) >= 10, True)
check("all shows every guide", [t["id"] for t in hl.matching_topics("all", "")], ids)
for level in ("basic", "medium", "advanced", "technical"):
    check(f"{level} shows only its guides", [t["id"] for t in hl.matching_topics(level, "")], [t[0] for t in hl.TOPICS if t[1] == level])
check("an unknown level means all", len(hl.matching_topics("expert", "")), len(ids))
check("the levels together are all the guides", sum(len(hl.matching_topics(level, "")) for level in ("basic", "medium", "advanced", "technical")), len(ids))

# search
check("a word finds the guide", [t["id"] for t in hl.matching_topics("all", "rotation")][:1], ["SECURITY"])
check("the search ignores case", hl.matching_topics("all", "ROTATION"), hl.matching_topics("all", "rotation"))
check("every word must match", [t["id"] for t in hl.matching_topics("all", "rotation overlap")], ["SECURITY"])
check("words that never meet match nothing", hl.matching_topics("all", "rotation qr"), [])
check("the search respects the level", hl.matching_topics("basic", "rotation"), [])
check("blank search shows everything", len(hl.matching_topics("all", "   ")), len(ids))
check("a search of nothing found is an empty list, not an error", hl.matching_topics("all", "zzzzqqqq"), [])
check("a pasted text is cut", len(hl.clean_search("x" * 500)), hl.MAX_SEARCH)
check("a search that is not text is empty", (hl.clean_search(None), hl.clean_search(7)), ("", ""))
check("accents and case are dropped", (hl.normalize("Überlappung ÁÉÍ"), hl.normalize("ACTUALIZAR")), ("uberlappung aei", "actualizar"))

# the level kept in the configuration
check("the level is read from the configuration", [hl.level_from_config({"help_level": lv}) for lv in hl.LEVELS], list(hl.LEVELS))
check("an unknown value in the configuration means all", [hl.level_from_config(c) for c in ({}, {"help_level": "expert"}, {"help_level": 3}, {"help_level": None}, None, [], "basic")], ["all"] * 7)
check("a level is kept under its own key", hl.config_update("basic"), {"help_level": "basic"})
check("an unknown level is kept as all", hl.config_update("expert"), {"help_level": "all"})

# the screen
base = setup_screens.empty_view("HELP_TITLE", "HELP_INTRO")
view = hl.view("basic", "", base)
check("the levels are the parts and the chosen one is selected", [(p["id"], p["selected"]) for p in view["parts"]], [("all", False), ("basic", True), ("medium", False), ("advanced", False), ("technical", False)])
guide = next(c for c in hl.view("basic", "", base)["checks"] if not c["id"].startswith("chapter:"))
check("each guide is a check with a question and numbered steps", (guide["id"], guide["state"], guide["hint"].startswith("1. "), guide["hint"].count("\n")), ("VERSIONS", "info", True, 2))
check("the search box carries what was typed", hl.view("all", "rot ", base)["search"], {"placeholder": _("HELP_SEARCH"), "text": "rot "})
check("no match says so", (hl.view("all", "zzzzqqqq", base)["checks"], hl.view("all", "zzzzqqqq", base)["note"]), ([], _("HELP_NO_MATCH")))
check("the empty view is not changed", base["checks"], [])
check("the view keeps every part the generic screen draws", set(base) <= set(view), True)

# the steps name only screens that exist
names = hl.screen_names()
check("the names of the screens are the labels of the navigation", names["versions"], _("DOCK_SETUP_VERSIONS"))
labels = {label for label, _key in nav_items.SETUP_ITEMS}
check("every screen named by a step is a Setup entry or the server administration", {f"DOCK_SETUP_{k.upper()}" in labels for k in ("versions", "installation", "security", "remote", "notifications", "history")}, {True})
for topic_id, _level, steps in hl.TOPICS:
    question, lines = hl.topic_text(topic_id, steps)
    check(f"guide {topic_id} has its question and {steps} steps", (question != "HELP_" + topic_id + "_Q", len(lines)), (True, steps))
    check(f"guide {topic_id}: no step is left as a key or with a hole", [line for line in lines if line.startswith("HELP_") or re.search(r"\{\w+\}", line)], [])

# the steps say where a screen is in the menu that is in use
check("every guide that names a screen opens one that exists", all(key in nav_items.ALL_DOCK_KEYS for key in hl.TOPIC_SCREENS.values()) and set(hl.TOPIC_SCREENS) <= set(ids), True)
check("in the grouped menu a tab of the configuration is under its group and Configuration", hl.topic_text("VERSIONS", 3)[1][0], _("HELP_VERSIONS_S1", **hl.screen_names(f"{_('NAV_GROUP_ADMIN')} > {_('NAV_SETTINGS')}")))
check("in the classic menu it is under the section of the ecosystem", hl.topic_text("VERSIONS", 3, True)[1][0], _("HELP_VERSIONS_S1", **hl.screen_names(_("NAV_SECTION_ECOSYSTEM"))))
check("a screen of the administration is under its group in the grouped menu", hl.topic_text("TOOLARMS", 3)[1][0], _("HELP_TOOLARMS_S1", **hl.screen_names(_("NAV_GROUP_ADMIN"))))
check("a guide that opens no screen keeps the section of the ecosystem", hl.topic_text("UNKNOWN", 3), hl.topic_text("UNKNOWN", 3, True))
check("no guide of either menu leaves a key or a hole", [(c, i) for c in (False, True) for i, _id in enumerate(ids) for line in hl.topic_text(ids[i], 3, c)[1] if line.startswith("HELP_") or re.search(r"\{\w+\}", line)], [])
check("the path of a screen in each menu", (nav_menu.path_to("setup_help", False, _), nav_menu.path_to("setup_help", True, _), nav_menu.path_to("cnc", False, _), nav_menu.path_to("cnc", True, _), nav_menu.path_to("nope", False, _)), (f"{_('NAV_GROUP_ADMIN')} > {_('NAV_SETTINGS')}", _("NAV_SECTION_ECOSYSTEM"), _("NAV_GROUP_WORK"), _("NAV_CATEGORY_INDUSTRIAL"), ""))

check("the Help is in the navigation and drawn by the generic screen", ("setup_help" in {k for _l, k in nav_items.SETUP_ITEMS}, "setup_help" in setup_screens.SCREEN_KEYS), (True, True))

# the chapters: one for every screen of the navigation, in four levels
screens = help_chapters.chapter_ids()
check("every screen of the navigation has a chapter, once", (sorted(screens), len(screens)), (sorted(nav_items.ALL_DOCK_KEYS), len(set(screens))))
check("the facts of the technical level cover exactly the screens", set(help_chapters.CHAPTER_FACTS), set(screens))
check("a chapter has four levels, three written and one composed", (help_chapters.CHAPTER_LEVELS, help_chapters.WRITTEN_LEVELS), (("basic", "medium", "advanced", "technical"), ("basic", "medium", "advanced")))
holes_or_keys = [(s, lv) for s in screens for lv in help_chapters.CHAPTER_LEVELS if not help_chapters.level_text(s, lv) or "HELP_" in help_chapters.level_text(s, lv) or (lv != "technical" and re.search(r"\{\w*\}", help_chapters.level_text(s, lv)))]
check("no level of any chapter is empty, a key or has a hole", holes_or_keys, [])
check("the title of a chapter is Group / Screen, or Configuration / Tab", (help_chapters.title("cnc"), help_chapters.title("setup_help"), help_chapters.title("nothing")), (f"{_('NAV_GROUP_WORK')} / {_('HEADING_CNC')}", f"{_('NAV_SETTINGS')} / {_('DOCK_SETUP_HELP')}", ""))
check("a chapter at a level has that level only, and all has the four", ([lv for lv, _t in help_chapters.lines("cnc", "advanced")], [lv for lv, _t in help_chapters.lines("cnc", "all")], help_chapters.lines("cnc", "expert")), (["advanced"], list(help_chapters.CHAPTER_LEVELS), []))

# the technical level names only routes that exist: the ones this program really calls (tests/fixtures/rest_routes.json, as the contract of the SDK lists them)
recorded = json.loads(Path("tests/fixtures/rest_routes.json").read_text(encoding="utf-8"))


def shape(route):
    return re.sub(r"\{[^}]*\}", "{p}", route)


check("every route the technical level names is a route this program calls", sorted({route for facts in help_chapters.CHAPTER_FACTS.values() for route in facts[0] if shape(route) not in recorded}), [])
check("every route starts with /api/", all(route.startswith("/api/") for facts in help_chapters.CHAPTER_FACTS.values() for route in facts[0]), True)
check("a screen that never asks the server is local and names no route", {s for s, f in help_chapters.CHAPTER_FACTS.items() if f[1] == help_chapters.ACCESS_LOCAL}, {s for s, f in help_chapters.CHAPTER_FACTS.items() if not f[0]})
check("the administration entries are for an administrator", {entry.views[0] for entry in nav_items.MENU if entry.admin} <= {s for s, f in help_chapters.CHAPTER_FACTS.items() if f[1] == help_chapters.ACCESS_ADMIN}, True)
check("the global settings screens say so", {s for s, f in help_chapters.CHAPTER_FACTS.items() if f[1] == help_chapters.ACCESS_SETTINGS} >= {"cnc", "laser", "rack", "cameras", "setup_remote"}, True)
check("how often a screen asks again is a whole number of seconds", all(isinstance(f[2], int) and f[2] >= 0 for f in help_chapters.CHAPTER_FACTS.values()), True)
check("the technical sentence puts the routes, who may use it and how often", (help_chapters.technical_text("admin_clients").count("/api/admin/clients"), _("HELP_TECH_ADMIN") in help_chapters.technical_text("admin_clients"), _("HELP_TECH_POLL", seconds=5) in help_chapters.technical_text("admin_clients")), (1, True, True))
check("a local screen says it asks nothing of the server", help_chapters.technical_text("logs"), _("HELP_TECH_LOCAL"))

# the Help opens at the chapter of the screen it was asked from
chapter_ids = lambda view: [c["id"] for c in view["checks"] if c["id"].startswith("chapter:")]
here = hl.view("all", "", base, False, "cnc", "this")
check("the scope offers this screen and every screen, this one chosen", ([(p["id"], p["selected"]) for p in here["groups"][0]["parts"]], here["groups"][0]["parts"][0]["label"]), ([("scope:this", True), ("scope:all", False)], _("HELP_SCOPE_THIS", screen=help_chapters.title("cnc"))))
check("this screen shows its chapter and no other", chapter_ids(here), ["chapter:cnc"])
check("with all four levels the chapter shows each one with its name", here["checks"][0]["hint"].count("\n"), 3)
check("a single level shows the sentence alone", hl.view("basic", "", base, False, "cnc", "this")["checks"][0]["hint"], _(help_chapters.text_key("cnc", "basic")))
everywhere = hl.view("all", "", base, False, "cnc", "all")
check("every screen shows every chapter, the one asked from first", (chapter_ids(everywhere)[:2], len(chapter_ids(everywhere))), (["chapter:cnc", "chapter:servers"], len(screens)))
nowhere = hl.view("all", "", base)
check("without a screen there is no choice of scope and every chapter is shown", (nowhere["groups"], len(chapter_ids(nowhere))), ([], len(screens)))
check("a screen that does not exist is no screen", hl.view("all", "", base, False, "nothing", "this")["checks"], nowhere["checks"])
check("an unknown scope means every screen", chapter_ids(hl.view("all", "", base, False, "cnc", "x")), chapter_ids(everywhere))
check("the guides that open the screen come with it", [c["id"] for c in hl.view("all", "", base, False, "setup_versions", "this")["checks"] if not c["id"].startswith("chapter:")], ["VERSIONS"])
check("a search finds a chapter by its title", chapter_ids(hl.view("all", "vacuum", base))[:1], ["chapter:vacuum_table"])
check("a search finds a chapter only by what it says at the shown level", (chapter_ids(hl.view("basic", "sha-256", base)), chapter_ids(hl.view("advanced", "sha-256", base))), ([], ["chapter:audit_record"]))
check("the scope kept is read as this or all", (hl.scope_from_config_value("this"), hl.scope_from_config_value("all"), hl.scope_from_config_value("x"), hl.scope_from_config_value(None)), ("this", "all", "all", "all"))

# reading aloud: the buttons exist only when the person turned it on
check("without the voice the Help has no reading buttons", hl.view("all", "", base, False, "cnc", "this")["buttons"], [])
spoken = hl.view("all", "", base, False, "cnc", "this", True, False)
check("with the voice the Help offers to read and to stop, stop only while it reads", ([(b["id"], b["enabled"]) for b in spoken["buttons"]], [(b["id"], b["enabled"]) for b in hl.view("all", "", base, False, "cnc", "this", True, True)["buttons"]]), ([("speak", True), ("stop_speaking", False)], [("speak", False), ("stop_speaking", True)]))
check("there is nothing to read when nothing matches", [(b["id"], b["enabled"]) for b in hl.view("all", "zzzzqqqq", base, False, "", "all", True, False)["buttons"]], [("speak", False), ("stop_speaking", False)])
check("what is read is each title and what it says", hl.speakable_text([{"label": "T", "hint": "a"}, {"label": "U", "hint": "b"}]), "T\na\nU\nb")

# the eight languages
KEYS = ["DOCK_SETUP_HELP", "HELP_TITLE", "HELP_INTRO", "HELP_SEARCH", "HELP_NO_MATCH", "MENU_HELP_SCREEN", "HELP_SCOPE_TITLE", "HELP_SCOPE_THIS", "HELP_SCOPE_ALL"]
KEYS += [f"HELP_LEVEL_{lv.upper()}" for lv in hl.LEVELS] + ["HELP_TECH_ROUTES", "HELP_TECH_LOCAL", "HELP_TECH_ADMIN", "HELP_TECH_SETTINGS", "HELP_TECH_POLL"]
KEYS += [help_chapters.text_key(screen, level) for screen in help_chapters.chapter_ids() for level in help_chapters.WRITTEN_LEVELS]
for topic_id, _level, steps in hl.TOPICS:
    KEYS += [f"HELP_{topic_id}_Q"] + [f"HELP_{topic_id}_S{n}" for n in range(1, steps + 1)]


def read(path):
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.startswith("#"):
            key, _sep, value = line.partition("=")
            values[key] = value
    return values


holes = lambda text: sorted(re.findall(r"\{\w+\}", text))
english = read(Path("language/english.lng"))
for path in sorted(Path("language").glob("*.lng")):
    values = read(path)
    check(f"{path.name} has every sentence of the Help", [k for k in KEYS if not values.get(k, "").strip()], [])
    check(f"{path.name} keeps the placeholders of English", [k for k in KEYS if holes(values.get(k, "")) != holes(english[k])], [])
    if path.name != "english.lng":
        untranslated = [k for k in KEYS if values[k] == english[k] and k not in ("HELP_LEVEL_ALL",)]
        check(f"{path.name} translates the Help (no sentence left in English)", [k for k in untranslated if len(english[k]) > 25], [])

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assistant_checks

check("the assistant: its tasks, questions, answers and state", assistant_checks.run(), 0)

print(f"FAILURES: {failures}")
sys.exit(1 if failures else 0)
