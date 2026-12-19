# =============================================================================
# HYDRA-UMC SUITE - panel_logic/help_levels.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The Help by level, without any window toolkit: one chapter for every screen (panel_logic/help_chapters.py) and step-by-step guides for the Setup
# screens and the administration of the server, in four levels (basic, medium, advanced, technical) like the Help of HYDRA-UMC STUDIO, with a
# search box. The Help opens at the chapter of the screen it was asked from, and "every screen" shows the whole book. The texts of the guides live
# in the language files (HELP_<ID>_Q for the question and HELP_<ID>_S1..Sn for the steps); the names of the screens inside the steps come from the
# navigation, so a guide never names a menu entry that is called something else. The level a person chooses is kept in the configuration file of the
# program, and an unknown value there means "all levels". Every view is a plain dict that the one generic screen of the interface draws.
# =============================================================================
from __future__ import annotations

import unicodedata

from hydra_suite.i18n import _
from hydra_suite.panel_logic import docs_search, help_chapters, nav_menu

LEVELS = ("all", "basic", "medium", "advanced", "technical")
#: What the Help shows: the chapter of the screen it was asked from (with the guides that open that screen) or every chapter.
SCOPES = ("this", "all")
CONFIG_KEY = "help_level"
MAX_SEARCH = 80

#: The guides: (id, level, number of steps). The question and the steps are in the language files.
TOPICS: tuple[tuple[str, str, int], ...] = (
    ("VERSIONS", "basic", 3),
    ("HISTORY", "basic", 3),
    ("ASSISTANT", "basic", 3),
    ("CHECKLIST", "medium", 3),
    ("REMOTE", "medium", 3),
    ("SECURITY", "advanced", 3),
    ("PUSH", "advanced", 3),
    ("SELFUPDATE", "advanced", 3),
    ("FLEETUPDATE", "advanced", 3),
    ("TOOLARMS", "advanced", 3),
    ("IDENTITY", "technical", 3),
    ("DETECTIONHEF", "technical", 3),
    ("UNKNOWN", "technical", 3),
)


#: The screen each guide opens first: the steps say where it is in the menu that is in use (the grouped menu or the classic one).
TOPIC_SCREENS: dict[str, str] = {
    "ASSISTANT": "setup_preferences",
    "VERSIONS": "setup_versions",
    "CHECKLIST": "setup_installation",
    "REMOTE": "setup_remote",
    "HISTORY": "setup_history",
    "SECURITY": "setup_security",
    "PUSH": "setup_notifications",
    "SELFUPDATE": "updates",
    "FLEETUPDATE": "updates",
    "TOOLARMS": "admin_server",
    "IDENTITY": "admin_server",
    "DETECTIONHEF": "admin_server",
}


def level_from_config(config: object) -> str:
    """The level kept in the configuration; anything that is not one of the levels means all of them."""
    value = config.get(CONFIG_KEY) if isinstance(config, dict) else None
    return value if isinstance(value, str) and value in LEVELS else "all"


def config_update(level: str) -> dict:
    """What to merge into the configuration to keep a level; None is never written (an unknown level is turned into all)."""
    return {CONFIG_KEY: level if level in LEVELS else "all"}


def clean_search(text: object) -> str:
    """The words typed in the search box, cut so a pasted text cannot grow without end (spaces are kept: the box shows what was typed)."""
    return text[:MAX_SEARCH] if isinstance(text, str) else ""


def normalize(text: str) -> str:
    """Lower case without accents, so "Actualizar" is found by "actualizar" and "Überlappung" by "uberlappung"."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def screen_names(where: str = "") -> dict[str, str]:
    """The names of the screens the steps mention, in the language of the interface; `where` is what {eco} says (the section of the ecosystem when empty)."""
    return {
        "eco": where or _("NAV_SECTION_ECOSYSTEM"),
        "versions": _("DOCK_SETUP_VERSIONS"),
        "installation": _("DOCK_SETUP_INSTALLATION"),
        "security": _("DOCK_SETUP_SECURITY"),
        "remote": _("DOCK_SETUP_REMOTE"),
        "notifications": _("DOCK_SETUP_NOTIFICATIONS"),
        "history": _("DOCK_SETUP_HISTORY"),
        "admin": _("DOCK_ADMIN_SERVER"),
        "selfupdate": _("DOCK_UPDATES"),
        "preferences": _("DOCK_SETUP_PREFERENCES"),
    }


def topic_text(topic_id: str, steps: int, classic: bool = False) -> tuple[str, list[str]]:
    """The question and the steps of a guide in the language of the interface; the menu in use says where the screen is."""
    screen = TOPIC_SCREENS.get(topic_id, "")
    names = screen_names(nav_menu.path_to(screen, classic, _) if screen else "")
    question = _("HELP_" + topic_id + "_Q")
    return question, [_("HELP_" + topic_id + f"_S{n}", **names) for n in range(1, steps + 1)]


def matching_topics(level: str, search: str, classic: bool = False, screen: str = "") -> list[dict]:
    """The guides of a level (all of them for "all") whose question or steps contain every word of the search; with a screen, only the guides that open it."""
    level = level if level in LEVELS else "all"
    words = [normalize(word) for word in clean_search(search).split()]
    found = []
    for topic_id, topic_level, steps in TOPICS:
        if level != "all" and topic_level != level:
            continue
        if screen and TOPIC_SCREENS.get(topic_id) != screen:
            continue
        question, lines = topic_text(topic_id, steps, classic)
        haystack = normalize(question + " " + " ".join(lines))
        if all(word in haystack for word in words):
            found.append({"id": topic_id, "level": topic_level, "question": question, "steps": lines})
    return found


def speakable_text(checks: list[dict]) -> str:
    """What the Help reads aloud for the chapters and guides shown: each title, then what it says."""
    return "\n".join(f"{item['label']}\n{item['hint']}" for item in checks)


def scope_from_config_value(value: object) -> str:
    return value if isinstance(value, str) and value in SCOPES else "all"


def matching_chapters(level: str, search: str, screen: str = "") -> list[dict]:
    """The chapters whose title or shown levels contain every word of the search, in the order of the menu with the chapter of `screen` first; with a
    screen asked for as the only one (see `view`), `only` is that chapter alone."""
    level = level if level in LEVELS else "all"
    words = [normalize(word) for word in clean_search(search).split()]
    keys = help_chapters.chapter_ids()
    if screen in keys:
        keys = [screen] + [key for key in keys if key != screen]
    found = []
    for key in keys:
        lines = help_chapters.lines(key, level)
        heading = help_chapters.title(key)
        haystack = normalize(heading + " " + " ".join(text for _level, text in lines))
        if all(word in haystack for word in words):
            found.append({"id": key, "title": heading, "lines": lines})
    return found


def view(level: str, search: str, empty_view: dict, classic: bool = False, screen: str = "", scope: str = "all", voice_on: bool = False, speaking: bool = False, docs: dict | None = None) -> dict:
    """What the screen shows; `empty_view` is the generic view with every part the screen can draw. `screen` is the screen the Help was asked from
    (empty: from nowhere in particular); with the scope "this" only its chapter and the guides that open it are shown. `docs` is the search of the
    documentation of the installation ({"busy": bool, "outcome": what came of the last question or None}); without it the Help offers no such search."""
    level = level if level in LEVELS else "all"
    screen = screen if screen in help_chapters.chapter_ids() else ""
    scope = scope if scope in SCOPES else "all"
    only_this = bool(screen) and scope == "this"
    chapters = matching_chapters(level, search, screen)
    if only_this:
        chapters = [chapter for chapter in chapters if chapter["id"] == screen]
    shown = matching_topics(level, search, classic, screen if only_this else "")
    result = dict(empty_view)
    result["parts"] = [{"id": item, "label": _("HELP_LEVEL_" + item.upper()), "selected": item == level} for item in LEVELS]
    result["search"] = {"placeholder": _("HELP_SEARCH"), "text": clean_search(search)}
    if screen:
        result["groups"] = [{
            "title": _("HELP_SCOPE_TITLE"),
            "hint": "",
            "parts": [
                {"id": "scope:this", "label": _("HELP_SCOPE_THIS", screen=help_chapters.title(screen)), "selected": only_this},
                {"id": "scope:all", "label": _("HELP_SCOPE_ALL"), "selected": not only_this},
            ],
        }]
    checks = [
        {
            "id": "chapter:" + chapter["id"],
            "state": "info",
            "label": chapter["title"],
            "hint": "\n".join(f"{_('HELP_LEVEL_' + item.upper())}: {text}" if level == "all" else text for item, text in chapter["lines"]),
        }
        for chapter in chapters
    ]
    checks += [
        {
            "id": topic["id"],
            "state": "info",
            "label": f"{topic['question']}  [{_('HELP_LEVEL_' + topic['level'].upper())}]",
            "hint": "\n".join(f"{n}. {line}" for n, line in enumerate(topic["steps"], 1)),
        }
        for topic in shown
    ]
    buttons: list[dict] = []
    if docs is not None:
        # the question is what is typed in the search box; the answer comes first, above the chapters
        checks = docs_search.checks(docs.get("outcome")) + checks
        buttons += docs_search.buttons(clean_search(search), bool(docs.get("busy")))
    result["checks"] = checks
    if voice_on:
        # reading aloud is an extra the person turned on in the Preferences; the buttons exist only then
        buttons += [
            {"id": "speak", "label": _("HELP_SPEAK"), "enabled": bool(checks) and not speaking, "danger": False, "confirm": ""},
            {"id": "stop_speaking", "label": _("HELP_STOP_SPEAKING"), "enabled": speaking, "danger": False, "confirm": ""},
        ]
    if buttons:
        result["buttons"] = buttons
    if not checks:
        result["note"] = _("HELP_NO_MATCH")
    return result
