# =============================================================================
# HYDRA-UMC SUITE - tests/assistant_checks.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The assistant without any window: every task has its words, its question and its steps in the eight languages and names screens and controls that
# exist; the sample questions find their task; "what is missing?" and "what is wrong?" are understood and never call unknown done or pending; the
# bubble stays inside the work area; the state of the mascot; and it asks the window for nothing but keeping a choice, opening a screen or the Help
# and reading the state (it has no way to order a machine). Run by tests/verify_help_levels.py, or alone: python tests/assistant_checks.py
# =============================================================================
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hydra_suite import nav_items
from hydra_suite.i18n import _
from hydra_suite.panel_logic import assistant as at
from hydra_suite.panel_logic import preferences, setup_screens
from hydra_suite.panel_logic.assistant_topics import TOPICS

LANGUAGES = tuple(at.CODES)


def _keys(language: str) -> set[str]:
    lines = (ROOT / "language" / f"{language}.lng").read_text(encoding="utf-8").splitlines()
    return {line.split("=", 1)[0] for line in lines if "=" in line and not line.startswith("#")}


def run(root: Path = ROOT) -> int:
    """Returns the number of failed checks (and prints each one)."""
    failures: list[str] = []

    def check(label: str, ok: object, detail: object = "") -> None:
        if not ok:
            failures.append(f"{label} {detail}".strip())

    # -- the tasks
    ids = [t["id"] for t in TOPICS]
    check("the ids are unique", len(ids) == len(set(ids)))
    for topic in TOPICS:
        check("eight texts of each kind", all(len(topic[k]) == 8 and all(v.strip() for v in topic[k]) for k in ("kw", "q", "a")), topic["id"])
        check("the same steps in every language", len({text.count("\n") for text in topic["a"]}) == 1, topic["id"])
        check("the screen exists", topic["view"] == "" or topic["view"] in nav_items.ALL_DOCK_KEYS, topic["id"])
    named = {m for t in TOPICS for text in t["a"] for m in re.findall(r"\{(nav|t):([A-Za-z0-9_]+)\}", text)}
    check("every screen named exists", not [k for kind, k in named if kind == "nav" and k not in nav_items.PANEL_LABELS], named)
    wanted = {k for kind, k in named if kind == "t"}
    for language in LANGUAGES:
        check(f"{language}: every control named is in the language file", not wanted - _keys(language), sorted(wanted - _keys(language)))
    for classic in (False, True):
        texts = [at.resolve(text, classic) for t in TOPICS for text in t["a"]]
        check("no step is left with a hole", not [x for x in texts if re.search(r"\{|\}|\b[A-Z]{2,}_[A-Z_]+\b", x)], classic)

    # -- the questions
    lost = []
    for n, code in enumerate(at.ORDER):
        for topic in TOPICS:
            ranked = at.rank_topics(topic["q"][n])
            if not ranked or ranked[0][0]["id"] != topic["id"]:
                lost.append((code, topic["id"], ranked[0][0]["id"] if ranked else None))
    check("every sample question finds its task", not lost, lost)
    check("accents, capitals and punctuation do not matter", at.normalize("¿Cómo MUEVO el robot?") == "como muevo el robot")
    check("Japanese keeps its marks", at.normalize("ロボットを動かすには？") == "ロボットを動かすには")

    def nothing(_screen: str) -> list[str]:
        return []

    for question, expected in (("how do i move the robot", "jog"), ("como paro el robot en una emergencia", "estop"), ("wie flashe ich die firmware", "flash"),
                               ("comment changer la langue", "language"), ("how do I use a gamepad", "gamepad"), ("添加服务器", "server_add")):
        got = at.answer(question, [], nothing)
        check(f"'{question}' is about {expected}", got.get("topic") == expected, got)
    check("hello", at.answer("hola", [], nothing)["kind"] == "hello")
    check("thanks", at.answer("merci", [], nothing)["kind"] == "thanks")
    check("nothing found says so", at.answer("zzzzqqqq", [], nothing)["kind"] == "none")
    paragraphs = {"logs": ["The plasma cutter keeps a nozzle counter in this paragraph."], "cnc": ["Another paragraph about milling wood here."]}
    hit = at.search_help("plasma nozzle counter", list(paragraphs), paragraphs.__getitem__)
    check("the Help is the second source", hit is not None and hit[0] == "logs", hit)

    # -- what is missing, what is wrong
    for question, kind in (("What am I missing?", "missing"), ("¿qué va mal?", "wrong"), ("was fehlt", "missing"), ("qu'est-ce qui ne va pas", "wrong"),
                           ("cosa manca", "missing"), ("o que está errado", "wrong"), ("足りない", "missing"), ("有什么问题", "wrong"), ("how do I move the robot", None)):
        check(f"status intent of '{question}'", at.status_intent(question) == kind, at.status_intent(question))
    check("reading says so", at.status_answer("missing", None) == (_("ASSIST_STATUS_LOADING"), ""))
    check("no server says so", at.status_answer("wrong", {"error": "x"}) == ("x", "servers"))
    info = {"controllerCount": 1, "robotCount": 0, "hostname": "h", "appVersion": "1", "uptimeSeconds": 1}
    text, screen = at.status_answer("missing", {"info": info, "second_factor": None, "extra": {"cameras": None}})
    check("a step to do is listed with its screen", _("SETUP_INSTALLATION_STEP_ROBOT") in text and screen == "overview", text)
    check("unknown is counted as unknown", _("ASSIST_STATUS_UNKNOWN", count=4) in text and _("SETUP_INSTALLATION_STEP_SECOND_FACTOR") not in text, text)
    text, screen = at.status_answer("wrong", {"info": info, "extra": {"robots_offline": 2}})
    check("robots without a connection need attention", _("SETUP_NEXT_ATT_ROBOTS_OFFLINE", count=2) in text and screen == "overview", text)
    check("nothing wrong says so", at.status_answer("wrong", {"info": info, "extra": {"robots_offline": 0}}) == (_("ASSIST_STATUS_ALL_FINE"), ""))

    # -- the bubble stays inside the work area
    for mascot in ((0, 0, 56, 63), (944, 0, 56, 63), (0, 537, 56, 63), (944, 537, 56, 63), (470, 270, 56, 63)):
        side, x, y = at.place_bubble(mascot, (360, 300), (1000, 600))
        check("the bubble is whole", at.EDGE <= x <= 1000 - at.EDGE - 360 and at.EDGE <= y <= 600 - at.EDGE - 300, (mascot, side, x, y))
    check("a bubble bigger than the area is pushed to its corner", at.place_bubble((10, 10, 56, 63), (500, 500), (300, 300))[1:] == (-208, -208) or at.place_bubble((10, 10, 56, 63), (500, 500), (300, 300))[1] <= at.EDGE)

    # -- the choices kept
    check("the defaults: shown, silent, not pinned, does not open alone", at.prefs_from_config({}) == at.DEFAULTS and at.DEFAULTS["assistant"] is True
          and at.DEFAULTS["assistant_speak"] is False and at.DEFAULTS["assistant_auto_open"] is False)
    check("a damaged value means the default", at.prefs_from_config({"assistant": "no", "assistant_size": "huge", "assistant_x": float("nan"), "assistant_y": 0.5,
                                                                      "assistant_rate": 3, "assistant_speak": 1}) == at.DEFAULTS)
    check("a place is kept", at.prefs_from_config({"assistant_x": 0.25, "assistant_y": 1})["assistant_y"] == 1.0)
    for choice in ("assistant:off", "assistant_size:large", "assistant_open:on", "assistant_motion:off"):
        check(f"{choice} is a choice", preferences.parse_choice(choice) is not None)
    check("an unknown choice is not", preferences.parse_choice("assistant_size:huge") is None and preferences.parse_choice("assistant:maybe") is None)
    view = preferences.view(100, "all", setup_screens.empty_view("PREFS_TITLE", "PREFS_INTRO"))
    check("the Preferences offer the assistant", [p["id"] for g in view["groups"][-4:] for p in g["parts"] if p["selected"]]
          == ["assistant:on", "assistant_size:normal", "assistant_open:off", "assistant_motion:on"])

    # -- the mascot
    asked: list[tuple] = []
    hydri = at.Assistant(at.prefs_from_config({}), "robot")

    def act(action: str) -> dict:
        asked.extend(hydri.act(action, "english"))
        return hydri.view("english", False, True)

    def actions(shown: dict) -> list[str]:
        return [a["id"] for a in shown["actions"]]

    shown = hydri.view("english", False, True)
    check("closed at the start and silent", shown["visible"] and not shown["open"] and hydri.speech_text(shown) == "")
    shown = act("toggle")
    check("it says what the screen is for", shown["open"] and shown["body"] == _("HELP_CH_ROBOT_BASIC") and {"show", "more", "help", "hide"} <= set(actions(shown)), shown["body"])
    check("three examples are offered", len(shown["chips"]) == 3)
    check("More pages through the chapter", act("more")["body"] == _("HELP_CH_ROBOT_MEDIUM"))
    shown = act("show")
    check("Show me walks step by step", shown["meta"] == _("ASSIST_STEP_OF", step=1, total=4) and actions(shown)[:2] == ["prev", "next"] and not shown["actions"][0]["enabled"], shown["meta"])
    for _n in range(9):
        shown = act("next")
    check("the last step is Done", "done" in actions(shown) and "next" not in actions(shown), actions(shown))
    act("done")
    act("speak")
    shown = hydri.view("english", False, True)
    check("reading aloud is a choice", ("save", {"assistant_speak": True}) in asked and hydri.speech_text(shown).endswith(shown["body"]) and hydri.speech_text(shown) != "")
    act("rate")
    asked.extend(hydri.pin(0.5, 0.5))
    check("pinned it does not move", hydri.move(0.1, 0.1) == [] and hydri.prefs["assistant_x"] == 0.5)
    act("home")
    check("home lets it go back to its corner", hydri.prefs["assistant_x"] is None and not hydri.prefs["assistant_pinned"])
    asked.extend(hydri.ask("how do I record and play a trajectory", "english"))
    shown = hydri.view("english", False, True)
    check("an answer with its screen", {"goto", "show", "help", "back"} <= set(actions(shown)) and "Trajectory" in shown["body"], shown["body"])
    asked.extend(hydri.act("goto", "english"))
    check("Go there opens the screen", asked[-1] == ("goto", "trajectory"), asked[-1])
    check("a screen change starts over", hydri.set_screen("cameras") and not hydri.open and hydri.reply is None and hydri.guide is None)
    act("toggle")
    act("hide")
    shown = hydri.view("english", False, True)
    check("put away, the mascot stays", shown["away"] and not shown["open"] and shown["visible"])
    check("pressing it calls it back", not act("toggle")["away"])
    for question in ("move the robot now", "stop all robots", "arm the jog", "flash the firmware", "zzzz", "what is wrong"):
        asked.extend(hydri.ask(question, "english"))
        for button in actions(hydri.view("english", False, True)):
            asked.extend(hydri.act(button, "english"))
    check("it asks for nothing but a choice, a screen, the Help or a read", {effect[0] for effect in asked} <= {"save", "goto", "help", "status"}, {effect[0] for effect in asked})
    check("an empty question asks nothing", hydri.ask("   ", "english") == [])
    hydri.ask("x" * 500, "english")
    check("a pasted text is cut", len(hydri.reply["asked"]) == at.MAX_QUESTION)
    hydri.prefs["assistant"] = False
    check("turned off it is not shown", hydri.view("english", False, True)["visible"] is False)
    open_alone = at.Assistant(at.prefs_from_config({"assistant_auto_open": True}), "overview")
    check("it can open by itself", open_alone.view("spanish", True, False)["open"])
    check("without a voice there is no speaker", "speak" not in [c["id"] for c in open_alone.view("spanish", True, False)["corner"]])

    for failure in failures:
        print(f"assistant_checks: {failure}")
    return len(failures)


if __name__ == "__main__":
    sys.exit(1 if run() else 0)
