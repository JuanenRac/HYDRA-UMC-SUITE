# =============================================================================
# HYDRA-UMC SUITE - hydra_suite/panel_logic/maintenance.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Versions and maintenance of the programs installed on the machine, without any window toolkit (the routes of the server under /api/admin/maintenance).

For each program installed on the device the server reports the release in use, the earlier release it keeps and what happened last (status). From the screen an
administrator can install a package that is already in the packages folder of the server, go back to the earlier release and clean up old releases (prune). The
server answers 404 while the routes are off, asks for a recent sign-in before it changes anything and wants `confirm: true`; this module reads the answers
defensively, says in words why a run did not happen and builds what the screen shows. Changing is off until the switch of the section "HYDRA-UMC updates" is on
(the same switch, off by default); even then every action asks first, naming what it does. The same rules as the section of STUDIO."""
from __future__ import annotations

import re

from hydra_suite.i18n import _
from hydra_suite.panel_logic.update_guard import GUARD_KINDS, guard_kind

ACTIONS = ("install", "rollback", "prune")
KEEP_MIN = 2
KEEP_MAX = 50
KEEP_DEFAULT = 5
HISTORY_SHOWN = 5
#: Why a run did not happen (or did not end well), as the kind the screen uses; the three guard kinds say the proof of a recent sign-in is missing.
RUN_FAILURES = ("disabled", "forbidden", "busy", "refused", "failed", "timed_out", "network", "invalid", *GUARD_KINDS)
READ_FAILURES = ("unsupported", "forbidden", "http", "malformed", "network", "no_server")
EVENTS = ("install", "rollback", "install_failed")
_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_PACKAGE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


def valid_component(value: object) -> bool:
    """A name of a program as the deploy tool keeps it (the same rule the server applies)."""
    return isinstance(value, str) and _NAME.match(value) is not None and ".." not in value


def valid_package(value: object) -> bool:
    """The plain name of a package file in the packages folder of the server (no folder, no `..`)."""
    return isinstance(value, str) and _PACKAGE.match(value) is not None and ".." not in value


def clamp_keep(value: object) -> int:
    """The number of releases to keep: a whole number from 2 to 50; the default for anything else."""
    if isinstance(value, bool):
        return KEEP_DEFAULT
    if isinstance(value, str):
        text = value.strip()
        if not re.fullmatch(r"-?\d+", text):
            return KEEP_DEFAULT
        value = int(text)
    if isinstance(value, float):
        if value != int(value):
            return KEEP_DEFAULT
        value = int(value)
    if not isinstance(value, int):
        return KEEP_DEFAULT
    return min(KEEP_MAX, max(KEEP_MIN, value))


def _text(value: object, limit: int = 160) -> str | None:
    return value[:limit] if isinstance(value, str) and value.strip() else None


# -- reading the answers ---------------------------------------------------------------------------------------------------------------------------


def _release(value: object) -> dict | None:
    if not isinstance(value, dict):
        return None
    release = {"release": _text(value.get("release")), "version": _text(value.get("version")), "installedAt": _text(value.get("installedAt"))}
    return None if release["release"] is None and release["version"] is None else release


def parse_status(data: object) -> list[dict] | None:
    """The programs out of the answer of GET /api/admin/maintenance/status (`result` is what the deploy tool printed: one entry per program), sorted by name.
    An entry that is not valid is left out; None when the answer is not the one of the route."""
    if not isinstance(data, dict):
        return None
    result = data.get("result")
    if not isinstance(result, dict):
        return []
    programs = []
    for name, state in result.items():
        if not valid_component(name) or not isinstance(state, dict):
            continue
        history = []
        raw = state.get("history")
        if isinstance(raw, list):
            for entry in raw:
                if isinstance(entry, dict) and isinstance(entry.get("event"), str):
                    history.append({"event": entry["event"][:40], "version": _text(entry.get("version")), "at": _text(entry.get("at")), "reason": _text(entry.get("reason"))})
        programs.append({"name": name, "current": _release(state.get("current")), "previous": _release(state.get("previous")), "history": history[-HISTORY_SHOWN:]})
    return sorted(programs, key=lambda program: program["name"])


def classify_read(result: tuple[int, object] | None) -> tuple[str, list[dict] | None]:
    """("ok", programs) for a good answer; otherwise why not (one of READ_FAILURES). A 404 is the server with the maintenance routes switched off."""
    if result is None:
        return "network", None
    status, body = result
    if status == 404:
        return "unsupported", None
    if status in (401, 403, 423):
        return "forbidden", None
    if status != 200:
        return "http", None
    programs = parse_status(body)
    return ("ok", programs) if programs is not None else ("malformed", None)


def _message_of(body: object) -> str:
    if not isinstance(body, dict):
        return ""
    return (_text(body.get("error"), 500) or _text(body.get("message"), 500) or "").strip()


def classify_run(result: tuple[int, object] | None) -> tuple[str, str]:
    """("ok", "") when the server ran the action; otherwise (kind, detail): one of RUN_FAILURES and what the server said (cut). A 404 "Not found" is the routes
    switched off, a 404 with another sentence is a package that is not there; a 502 is the installer that ran and failed."""
    if result is None:
        return "network", ""
    status, body = result
    detail = _message_of(body)
    if status == 404:
        return ("disabled", "") if detail in ("", "Not found") else ("refused", detail)
    kind = guard_kind(status, body)
    if kind is not None:
        return kind, detail  # the proof of a recent sign-in the server asks before it changes anything (hydra_suite/panel_logic/update_guard.py)
    if status in (401, 403, 423):
        return "forbidden", detail
    if status == 409:
        return "busy", detail
    if status == 502:
        return ("timed_out" if isinstance(body, dict) and body.get("timedOut") is True else "failed"), detail
    if not 200 <= status < 300:
        return "refused", detail
    return "ok", ""


# -- what may be asked -----------------------------------------------------------------------------------------------------------------------------


def last_event(program: dict) -> dict | None:
    return program["history"][-1] if program["history"] else None


def event_text(event: dict | None) -> str:
    """The last thing that happened to a program, in words ("-" when there is nothing)."""
    if event is None:
        return "-"
    kind = event["event"].replace("-", "_")
    key = "MAINT_EVENT_" + (kind.upper() if kind in EVENTS else "OTHER")
    return _(key, version=event["version"] or "?", at=event["at"] or "?")


def can_change(apply_on: bool, programs: list[dict] | None, running: bool) -> bool:
    """Whether the buttons may be on at all: the switch of this program, the list read from the server and no run going on."""
    return bool(apply_on and programs is not None and not running)


def make_request(action: str, subject: str, keep: object, allow_downgrade: bool, apply_on: bool, programs: list[dict] | None, running: bool) -> dict | None:
    """The action the screen may ask for, or None. An install names a package file that looks like one (a plain name); going back needs a program of the list
    with an earlier release; cleaning up needs a program of the list and a number of releases to keep from 2 to 50 (anything else is the default)."""
    if action not in ACTIONS or not can_change(apply_on, programs, running):
        return None
    if action == "install":
        return {"action": "install", "package": subject, "allowDowngrade": bool(allow_downgrade)} if valid_package(subject) else None
    program = next((entry for entry in programs or [] if entry["name"] == subject), None)
    if program is None:
        return None
    if action == "rollback":
        return {"action": "rollback", "component": subject} if program["previous"] is not None else None
    return {"action": "prune", "component": subject, "keep": clamp_keep(keep)}


def request_body(request: dict) -> dict:
    """The body of the POST for a request (always with the confirmation: the person was asked before this is built)."""
    if request["action"] == "install":
        return {"package": request["package"], **({"allowDowngrade": True} if request.get("allowDowngrade") else {}), "confirm": True}
    if request["action"] == "rollback":
        return {"component": request["component"], "confirm": True}
    return {"component": request["component"], "keep": clamp_keep(request["keep"]), "confirm": True}


def confirm_text(request: dict) -> str:
    if request["action"] == "install":
        return _("MAINT_CONFIRM_INSTALL_DOWNGRADE" if request.get("allowDowngrade") else "MAINT_CONFIRM_INSTALL", package=request["package"])
    if request["action"] == "rollback":
        return _("MAINT_CONFIRM_ROLLBACK", program=request["component"])
    return _("MAINT_CONFIRM_PRUNE", program=request["component"], keep=request["keep"])


def done_text(request: dict) -> str:
    subject = request["package"] if request["action"] == "install" else request["component"]
    return _("MAINT_DONE_" + request["action"].upper(), subject=subject)


def run_failure_text(kind: str, detail: str = "") -> str:
    """The sentence that says why a run did not happen; what the server said is added where it explains (the installer that failed, a refused request)."""
    if kind in GUARD_KINDS:
        return _("SELFUPD_START_" + kind.upper())  # the same sentences as the other update sections: the server asks for the proof of a recent sign-in
    base = _("MAINT_START_" + kind.upper()) if kind in RUN_FAILURES else _("MAINT_START_REFUSED")
    return f"{base} {detail}" if detail and kind in ("failed", "refused", "timed_out") else base


def read_failure_text(kind: str) -> str:
    if kind == "unsupported":
        return _("MAINT_UNSUPPORTED")
    if kind == "forbidden":
        return _("SELFUPD_FORBIDDEN")
    if kind == "no_server":
        return _("LBL_ES_NO_ACTIVE_SERVER")
    return _("SELFUPD_LOAD_ERROR")


# -- what the screen shows -------------------------------------------------------------------------------------------------------------------------


def row_view(program: dict, allowed: bool) -> dict:
    """One program of the table, with whether each button is on (going back needs an earlier release)."""
    event = last_event(program)
    return {
        "name": program["name"],
        "current": (program["current"] or {}).get("version") or "-",
        "previous": (program["previous"] or {}).get("version") or "-",
        "last": event_text(event),
        "reason": (event or {}).get("reason") or "",
        "canGoBack": allowed and program["previous"] is not None,
        "canClean": allowed,
    }


def view(
    programs: list[dict] | None, failure: str, apply_on: bool, running: bool, busy: bool, keep: str, package: str, allow_downgrade: bool, pending: dict | None,
    message: str, done: str,
) -> dict:
    """Everything the screen shows. `pending` is the action that waits for the confirmation, `failure` the kind of the last failed read ("" : none), `keep` and
    `package` what was typed."""
    allowed = can_change(apply_on, programs, running)
    package_text = package.strip()
    return {
        "title": _("MAINT_TITLE"),
        "intro": _("MAINT_INTRO"),
        "failure": read_failure_text(failure) if failure else "",
        "loaded": programs is not None,
        "empty": _("MAINT_NONE_FOUND") if programs is not None and not programs else "",
        "rows": [row_view(program, allowed) for program in programs] if programs else [],
        "columns": [_("MAINT_COL_PROGRAM"), _("MAINT_COL_CURRENT"), _("MAINT_COL_PREVIOUS"), _("MAINT_COL_LAST")],
        "refreshLabel": _("MAINT_REFRESH"),
        "canRefresh": not busy and not running,
        "mode": _("MAINT_MODE_APPLY") if apply_on else _("MAINT_MODE_CHECK_ONLY"),
        "rollbackLabel": _("MAINT_ROLLBACK"),
        "pruneLabel": _("MAINT_PRUNE"),
        "keepLabel": _("MAINT_KEEP_LABEL"),
        "keepHint": _("MAINT_KEEP_HINT", min=KEEP_MIN, max=KEEP_MAX),
        "keep": keep,
        "installTitle": _("MAINT_INSTALL_TITLE"),
        "installHint": _("MAINT_INSTALL_HINT"),
        "packageLabel": _("MAINT_PACKAGE_LABEL"),
        "packagePlaceholder": _("MAINT_PACKAGE_PLACEHOLDER"),
        "package": package,
        "allowDowngradeLabel": _("MAINT_ALLOW_DOWNGRADE"),
        "allowDowngrade": bool(allow_downgrade),
        "packageInvalid": _("MAINT_PACKAGE_INVALID") if package_text and not valid_package(package_text) else "",
        "installLabel": _("MAINT_INSTALL"),
        "canInstall": allowed and valid_package(package_text),
        "confirm": confirm_text(pending) if pending else "",
        "confirmTitle": _("MAINT_CONFIRM_TITLE"),
        "confirmNote": _("MAINT_CONFIRM_NOTE"),
        "confirmYes": _("COMMON_CONFIRM"),
        "confirmNo": _("COMMON_CANCEL"),
        "running": _("MAINT_RUNNING") if running else "",
        "message": message,
        "done": done,
    }


EMPTY_VIEW: dict = {
    "title": "", "intro": "", "failure": "", "loaded": False, "empty": "", "rows": [], "columns": [], "refreshLabel": "", "canRefresh": False, "mode": "", "rollbackLabel": "",
    "pruneLabel": "", "keepLabel": "", "keepHint": "", "keep": "", "installTitle": "", "installHint": "", "packageLabel": "", "packagePlaceholder": "", "package": "",
    "allowDowngradeLabel": "", "allowDowngrade": False, "packageInvalid": "", "installLabel": "", "canInstall": False, "confirm": "", "confirmTitle": "", "confirmNote": "",
    "confirmYes": "", "confirmNo": "", "running": "", "message": "", "done": "",
}
