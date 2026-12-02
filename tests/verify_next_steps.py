# =============================================================================
# HYDRA-UMC SUITE - tests/verify_next_steps.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The next steps of the installation, without a window and without a network:
#   - the seven steps in order; what the server does not report (the phone, the copy of the settings, a list not known) is "unknown", never "to do"
#   - what asks for attention: the server that does not answer and the robots without a connection
#   - what the person put off: "later" for a day, "does not apply" for good, damaged storage ignored, nothing for an unknown step or kind
#   - the number of pending steps, the screen with and without the next steps, and its buttons
#   - every sentence exists in the eight languages
# Run headless: no Qt is needed.
# =============================================================================
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hydra_suite.i18n import LANGUAGE_FOLDER, _
from hydra_suite.panel_logic import next_steps as ns
from hydra_suite.panel_logic import setup_screens as ss

failures = 0
NOW = 1_800_000_000


def check(label, actual, expected):
    global failures
    if actual != expected:
        print(f"FAIL {label}: expected {expected!r}, got {actual!r}")
        failures += 1
    else:
        print(f"ok   {label}")


def info(controllers, robots):
    return ss.parse_server_info({"controllerCount": controllers, "robotCount": robots, "hostname": "cm5", "appVersion": "1.0", "uptimeSeconds": 60})


def states(steps):
    return {step["id"]: step["state"] for step in steps}


def steps():
    base = ss.install_steps(info(1, 2), True)
    done = ns.extend_steps(base, 2)
    check("every step is there in order", [s["id"] for s in done], list(ns.STEP_IDS))
    check("a finished installation, except what the server does not report", states(done), {"server": "done", "controller": "done", "robot": "done", "second_factor": "done", "camera": "done", "phone": "unknown", "backup": "unknown"})
    check("the cameras are counted", done[4]["count"], 2)
    missing = ns.extend_steps(ss.install_steps(info(0, 0), False), 0)
    check("what is missing is to do", {k: v for k, v in states(missing).items() if k != "server"}, {"controller": "todo", "robot": "todo", "second_factor": "todo", "camera": "todo", "phone": "unknown", "backup": "unknown"})
    blind = ns.extend_steps(ss.install_steps(None, None), None)
    check("what could not be read is unknown, never to do", {k: v for k, v in states(blind).items() if k != "server"}, {"controller": "unknown", "robot": "unknown", "second_factor": "unknown", "camera": "unknown", "phone": "unknown", "backup": "unknown"})
    base_copy = ss.install_steps(info(1, 1), True)
    ns.extend_steps(base_copy, 1)
    check("the base list is not changed", len(base_copy), 4)


def attention():
    check("all is well: nothing asks for attention", ns.evaluate_attention(info(1, 1), 0), [])
    check("a server that does not answer", [a["id"] for a in ns.evaluate_attention(None, None)], ["server_down"])
    check("robots without a connection are counted", ns.evaluate_attention(info(1, 3), 2), [{"id": "robots_offline", "count": 2}])
    check("a list that is not known says nothing", ns.evaluate_attention(info(1, 3), None), [])
    check("the most urgent comes first", [a["id"] for a in ns.evaluate_attention(None, 4)], ["server_down", "robots_offline"])


def hidden():
    check("a damaged store gives nothing", [ns.parse_hidden(x) for x in (None, "x", [1], 5, True)], [{}] * 5)
    raw = {"camera": {"kind": "later", "at": 5}, "ghost": {"kind": "na", "at": 1}, "robot": {"kind": "forever", "at": 1}, "phone": {"kind": "na", "at": "x"}, "backup": "no", "server": {"kind": "na", "at": True}, "controller": {"kind": "na", "at": float("nan")}}
    check("only the well formed entries stay", ns.parse_hidden(raw), {"camera": {"kind": "later", "at": 5}})
    one = ns.hide({}, "camera", "later", NOW)
    check("later hides for a day", (ns.is_hidden(one, "camera", NOW + 1), ns.is_hidden(one, "camera", NOW + ns.LATER_SECONDS - 1), ns.is_hidden(one, "camera", NOW + ns.LATER_SECONDS)), (True, True, False))
    check("a clock set back does not hide for longer", ns.is_hidden(one, "camera", NOW - 5), False)
    check("does not apply hides for good", ns.is_hidden(ns.hide({}, "robot", "na", NOW), "robot", NOW + 10 * ns.LATER_SECONDS), True)
    check("an unknown step or kind changes nothing", (ns.hide(one, "ghost", "na", NOW), ns.hide(one, "robot", "never", NOW)), (one, one))
    check("the map is not changed in place", ns.hide(one, "robot", "na", NOW) is not one and "robot" not in one, True)
    check("restoring brings the step back and keeps the others", ns.restore(ns.hide(one, "robot", "na", NOW), "camera"), {"robot": {"kind": "na", "at": NOW}})
    check("restoring a step that is not hidden is harmless", ns.restore(one, "robot"), one)
    check("a step that is not in the map is not hidden", ns.is_hidden({}, "camera", NOW), False)


def counting():
    steps_ = ns.extend_steps(ss.install_steps(info(0, 0), False), 0)
    check("what is to do is pending, unknown ones are not", [s["id"] for s in ns.pending(steps_, {}, NOW)], ["controller", "robot", "second_factor", "camera"])
    put_off = ns.hide(ns.hide({}, "camera", "later", NOW), "robot", "na", NOW)
    check("what is put off is not pending", [s["id"] for s in ns.pending(steps_, put_off, NOW)], ["controller", "second_factor"])
    check("a step put off for later comes back after a day", [s["id"] for s in ns.pending(steps_, put_off, NOW + ns.LATER_SECONDS)], ["controller", "second_factor", "camera"])
    att = ns.evaluate_attention(None, None)
    check("the number counts what is pending and what asks for attention", ns.badge_count(steps_, att, {}, NOW), 5)
    check("a store in the configuration file", ns.hidden_from_config({ns.HIDDEN_KEY: {"camera": {"kind": "na", "at": 3}, "x": 1}}), {"camera": {"kind": "na", "at": 3}})
    check("no configuration gives nothing", (ns.hidden_from_config(None), ns.hidden_from_config({})), ({}, {}))
    check("the update to the configuration keeps only what is valid", ns.config_update_hidden({"camera": {"kind": "na", "at": 3}, "x": 1}), {ns.HIDDEN_KEY: {"camera": {"kind": "na", "at": 3}}})


def screen():
    plain = ss.installation_view(info(1, 1), True, "")
    check("without the next steps the screen keeps its four steps", [c["id"] for c in plain["checks"]], ["server", "controller", "robot", "second_factor"])
    extra = {"cameras": 0, "robots_offline": 2, "hidden": {}, "now": NOW}
    view = ss.installation_view(info(1, 2), True, "", extra)
    check("the next steps screen has seven", [c["id"] for c in view["checks"]], list(ns.STEP_IDS))
    check("the camera is to do and says so", [c["state"] for c in view["checks"] if c["id"] == "camera"], ["todo"])
    check("what is not reported says so", [c["hint"] for c in view["checks"] if c["id"] == "phone"], [_("SETUP_NEXT_UNKNOWN_NOTE")])
    check("the progress counts the five that are known to be done", view["summary"], _("SETUP_INSTALLATION_PROGRESS", done=4, total=7))
    check("the next step is the camera", view["section"], _("SETUP_INSTALLATION_NEXT", step=_("SETUP_INSTALLATION_STEP_CAMERA")))
    check("robots without a connection ask for attention", view["extraRows"], [[_("SETUP_NEXT_ATT_ROBOTS_OFFLINE", count=2)]])
    check("the buttons: refresh, later and does not apply", [b["id"] for b in view["buttons"]], ["refresh", "later:camera", "na:camera"])
    later = ss.installation_view(info(1, 2), True, "", {**extra, "hidden": ns.hide({}, "camera", "later", NOW)})
    check("a step put off leaves the list", "camera" not in [c["id"] for c in later["checks"]], True)
    check("and can be shown again", [b["id"] for b in later["buttons"]], ["refresh", "show:camera"])
    check("with it put off there is nothing to do but the ones that cannot be told", later["section"], _("SETUP_INSTALLATION_CANNOT_TELL"))
    down = ss.installation_view(None, None, _("SETUP_ERROR_NETWORK"), {"cameras": None, "robots_offline": None, "hidden": {}, "now": NOW})
    check("a server that does not answer asks for attention", down["extraRows"], [[_("SETUP_NEXT_ATT_SERVER_DOWN")]])
    first = ss.installation_view(None, None, "", {"cameras": None, "robots_offline": None, "hidden": {}, "now": NOW})
    check("before the first answer nothing is said about the server", first["extraRows"], [])
    quiet = ss.installation_view(info(1, 1), True, "", {"cameras": 1, "robots_offline": 0, "hidden": {}, "now": NOW})
    check("no attention, no rows and no title", (quiet["extraRows"], quiet["extraTitle"]), ([], ""))
    damaged = ss.installation_view(info(1, 1), True, "", {"cameras": 1, "hidden": "broken", "now": None})
    check("a damaged store and a missing clock do not break the screen", len(damaged["checks"]), 7)


def sentences():
    keys = {"SETUP_NEXT_UNKNOWN_NOTE", "SETUP_NEXT_ATTENTION_TITLE", "SETUP_NEXT_ATTENTION_COLUMN", "SETUP_NEXT_LATER", "SETUP_NEXT_NOT_APPLICABLE", "SETUP_NEXT_SHOW_AGAIN"}
    keys |= {"SETUP_NEXT_ATT_" + a.upper() for a in ns.ATTENTION_IDS}
    for step in ns.STEP_IDS:
        keys |= {f"SETUP_INSTALLATION_STEP_{step.upper()}", f"SETUP_INSTALLATION_STEP_{step.upper()}_HINT"}
    for lng in sorted(LANGUAGE_FOLDER.glob("*.lng")):
        have = {}
        for line in lng.read_text(encoding="utf-8").splitlines():
            if "=" in line:
                key, _sep, value = line.partition("=")
                have[key] = value
        check(f"{lng.name} has every sentence of the next steps", sorted(keys - set(have)), [])
        check(f"{lng.name} keeps the placeholders", all("{count}" in have["SETUP_NEXT_ATT_ROBOTS_OFFLINE"] for _i in (0,)) and all("{step}" in have[k] for k in ("SETUP_NEXT_LATER", "SETUP_NEXT_NOT_APPLICABLE", "SETUP_NEXT_SHOW_AGAIN")), True)


def main() -> int:
    steps()
    attention()
    hidden()
    counting()
    screen()
    sentences()
    print("FAILURES:", failures)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
