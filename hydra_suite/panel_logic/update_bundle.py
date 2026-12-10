# =============================================================================
# HYDRA-UMC SUITE - hydra_suite/panel_logic/update_bundle.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Updating the device from one signed file chosen on this computer, with no GitHub (/api/admin/update-bundle of the server), without any window toolkit.

The file is sent, the device checks its signature and says each program with the version installed, the version in the file and what changes; nothing is
installed until the administrator presses Install and confirms, with the one-time code of the device. An older version says so and asks for the password again.
When something does not come up healthy the device goes back by itself and the screen says so, also after coming back later. The report has the shape of the
one of the update from GitHub (hydra_suite/panel_logic/fleet_update.py), whose follower is used. The same rules as the panel of STUDIO."""
from __future__ import annotations

from hydra_suite.i18n import _
from hydra_suite.panel_logic import fleet_update
from hydra_suite.panel_logic.update_guard import guard_kind

#: Why the device or the server did nothing, each with its sentence (`BUNDLE_REFUSED_<CODE>`).
REFUSALS = (
    "bundle_off", "bundle_missing", "bundle_bad_format", "bundle_too_large", "bundle_low_disk", "bundle_unsigned", "bundle_signature_invalid",
    "bundle_content_mismatch", "downgrade_not_confirmed", "nothing_to_install", "plan_changed", "plan_old", "confirmation_needed", "totp_not_set_up",
    "totp_locked", "totp_required", "totp_invalid", "busy", "helper_failed", "password_required", "password_wrong", "forbidden", "network", "refused",
)


def megabytes(size: int) -> int:
    return size // (1024 * 1024)


def refusal_text(code: str) -> str:
    """The sentence of a refusal; a code this program does not know has the general one."""
    return _("BUNDLE_REFUSED_" + (code if code in REFUSALS else "refused").upper())


# -- reading the answers ---------------------------------------------------------------------------------------------------------------------------


def parse_status(data: object) -> dict | None:
    """{maxBytes, busy, report} out of an answer of the routes, or None when it is not that answer. `report` may be null (nothing uploaded yet)."""
    if not isinstance(data, dict) or "report" not in data or not (data["report"] is None or isinstance(data["report"], dict)):
        return None
    report = fleet_update.parse_report(data["report"])
    if data["report"] is not None and report is None:
        return None
    limit = data.get("maxBytes")
    return {
        "maxBytes": int(limit) if isinstance(limit, (int, float)) and not isinstance(limit, bool) and 0 < limit < 1e12 else 0,
        "busy": data.get("busy") is True,
        "report": report,
    }


def classify_read(result: tuple[int, object] | None) -> tuple[str, dict | None]:
    """("status", status), or why not: "off" (the server has the upload switched off, or is older), "forbidden" or "wait" (it does not answer right now)."""
    if result is None:
        return "wait", None
    code, body = result
    if code == 404:
        return "off", None
    if code in (401, 403):
        return "forbidden", None
    parsed = parse_status(body) if code == 200 else None
    return ("status", parsed) if parsed is not None else ("wait", None)


def classify_follow(result: tuple[int, object] | None) -> tuple[str, dict | None]:
    """The same read in the shape `fleet_update.follow_run` takes."""
    kind, status = classify_read(result)
    if kind == "forbidden":
        return "stop", None
    if kind != "status" or status is None:
        return "wait", None
    return "status", as_followed(status)


def as_followed(status: dict) -> dict:
    """A status as the follower reads it: right after the start the file still says "planned" until the helper of the device writes, so while the server is
    busy with it that is a run that is starting."""
    report = status["report"]
    if status["busy"] and report is not None and report["state"] == "planned" and not report["error"]:
        report = {**report, "state": "running"}
    return {"applyEnabled": True, "busy": status["busy"], "report": report}


def classify_answer(result: tuple[int, object] | None) -> tuple[str, dict | None, str]:
    """What an upload or the start of an installation answered: ("ok", status, "") or (reason, None, detail). The reasons are REFUSALS and the guard kinds of
    the proof of a recent sign-in (hydra_suite/panel_logic/update_guard.py)."""
    if result is None:
        return "network", None, ""
    code, body = result
    if 200 <= code < 300:
        parsed = parse_status(body)
        return ("ok", parsed, "") if parsed is not None else ("refused", None, "")
    data = body if isinstance(body, dict) else {}
    report = data.get("report") if isinstance(data.get("report"), dict) else {}
    bundle = report.get("bundle") if isinstance(report.get("bundle"), dict) else {}
    detail = str(bundle.get("detail") or "")[:200]
    guard = guard_kind(code, body)
    if guard is not None:
        return guard, None, ""
    if isinstance(data.get("code"), str):
        return data["code"].lower()[:60], None, detail
    reason = {401: "forbidden", 403: "forbidden", 423: "forbidden", 404: "bundle_off", 409: "busy", 413: "bundle_too_large"}.get(code, "refused")
    return reason, None, detail


# -- what may be done ------------------------------------------------------------------------------------------------------------------------------


def todo(report: dict | None) -> list[dict]:
    """The programs a checked file would install."""
    if report is None or report["mode"] != "plan":
        return []
    return [row for row in report["services"] if row["action"] == "update"]


def too_large(status: dict | None, size: int | None) -> bool:
    return bool(status and size is not None and status["maxBytes"] > 0 and size > status["maxBytes"])


def can_upload(status: dict | None, size: int | None, uploading: bool) -> bool:
    return bool(status and size is not None and not too_large(status, size) and not uploading and not status["busy"] and not _running(status))


def _running(status: dict | None) -> bool:
    return fleet_update.running(status)


def can_install(apply_on: bool, status: dict | None, uploading: bool) -> bool:
    """The switch of this program, a checked file with something to install and its identifier, and nothing going on."""
    report = status["report"] if status else None
    return bool(apply_on and not uploading and not _running(status) and todo(report) and report and report["planId"])


def confirmation(status: dict | None, code: str, password: str) -> dict[str, str] | None:
    """What the installation brings: the identifier of the look, the one-time code and, to go back to an older version, the password. None when something that
    is needed is missing."""
    report = status["report"] if status else None
    if report is None or not report["planId"]:
        return None
    code = code.strip()
    if (code and not fleet_update.ONE_TIME_CODE.match(code)) or (report["totpRequired"] and not code):
        return None
    downgrade = bool(report.get("bundle", {}).get("downgrade"))
    if downgrade and not password:
        return None
    return {"planId": report["planId"], **({"code": code} if code else {}), **({"password": password} if downgrade else {})}


# -- what the screen shows -------------------------------------------------------------------------------------------------------------------------


def _row_view(row: dict, mode: str) -> dict:
    if row["error"]:
        progress = fleet_update.error_text(row)
    elif mode == "plan":
        progress = fleet_update.action_label(row["action"])
    else:
        progress = fleet_update.state_label(row["state"])
    changes = row.get("changes") or []
    older = row.get("downgrade") is True
    return {
        "name": row["name"],
        "installed": row["installed"] or "-",
        "latest": row["latest"] or "-",
        "older": _("BUNDLE_OLDER") if older else "",
        "reason": "" if older else fleet_update.reason_text(row["reason"]),
        "changesLabel": _("BUNDLE_CHANGES_COUNT", count=len(changes)) if changes else _("BUNDLE_NO_CHANGES"),
        "changes": "\n".join("- " + line for line in changes),
        "progressText": progress,
        "tone": fleet_update.tone(row),
        "detail": row["detail"] if row["error"] else "",
    }


def view(
    status: dict | None, failure: str, apply_on: bool, file_name: str, file_size: int | None, uploading: bool, confirming: bool, message: str,
    silent: int | None, gave_up: bool,
) -> dict:
    """Everything the screen shows. `failure` is the kind of the last failed read ("off", "forbidden", "wait" or "")."""
    report = status["report"] if status is not None and not failure else None
    bundle = report.get("bundle", {}) if report else {}
    rows = report["services"] if report else []
    running = _running(status)
    pending = todo(report)
    downgrade = bool(bundle.get("downgrade"))
    failed = bool(report and report["state"] == "failed")
    unavailable = {"off": _("BUNDLE_OFF"), "forbidden": _("BUNDLE_REFUSED_FORBIDDEN"), "wait": _("BUNDLE_REFUSED_NETWORK")}.get(failure, "")
    error = ""
    if report and report["error"] and not failed:
        refusal = report["error"]
        error = refusal_text(refusal)
    confirm = ""
    if confirming and pending:
        confirm = _("BUNDLE_CONFIRM_BODY", names=", ".join(fleet_update.program_line(row) for row in pending))
        if any(row["name"] == "server" for row in pending):
            confirm += " " + _("FLEETUPD_CONFIRM_SERVER")
    return {
        "title": _("BUNDLE_TITLE"),
        "intro": _("BUNDLE_INTRO"),
        "unavailable": unavailable,
        "loaded": status is not None and not failure,
        "chooseLabel": _("BUNDLE_CHOOSE", max=megabytes(status["maxBytes"]) if status else 0),
        "browseLabel": _("BUNDLE_BROWSE"),
        "fileName": file_name,
        "tooLarge": refusal_text("bundle_too_large") if too_large(status, file_size) else "",
        "uploadLabel": _("BUNDLE_UPLOADING") if uploading else _("BUNDLE_UPLOAD"),
        "canChoose": status is not None and not uploading and not running,
        "canUpload": can_upload(status, file_size, uploading),
        "name": _("BUNDLE_NAME", name=bundle["name"]) if bundle.get("name") else "",
        "refused": error,
        "downgradeWarning": _("BUNDLE_DOWNGRADE_WARNING") if downgrade and report and report["mode"] == "plan" else "",
        "columns": [_("SELFUPD_COL_PROGRAM"), _("SELFUPD_COL_INSTALLED"), _("BUNDLE_COL_NEW"), _("BUNDLE_COL_CHANGES"), _("FLEETUPD_COL_PROGRESS")],
        "rows": [_row_view(row, report["mode"]) for row in rows] if report else [],
        "nothing": refusal_text("nothing_to_install") if report and report["mode"] == "plan" and rows and not pending else "",
        "installLabel": _("BUNDLE_INSTALL"),
        "showInstall": bool(pending),
        "canInstall": can_install(apply_on, status, uploading),
        "checkOnly": _("SELFUPD_MODE_CHECK_ONLY") if pending and not apply_on else "",
        "confirm": confirm,
        "confirmTitle": _("FLEETUPD_CONFIRM_TITLE"),
        "confirmNo": _("COMMON_CANCEL"),
        "needsCode": bool(report and report["totpRequired"]),
        "codeLabel": _("FLEETUPD_CODE_LABEL"),
        "needsBundlePassword": downgrade,
        "bundlePasswordLabel": _("BUNDLE_PASSWORD_AGAIN"),
        "message": message,
        "running": _("FLEETUPD_RUN_RUNNING") if running else "",
        "done": _("BUNDLE_DONE") if report and report["state"] == "done" else "",
        "failed": _("BUNDLE_ROLLED_BACK" if bundle.get("rolledBack") else "BUNDLE_ROLLBACK_FAILED", name=report["stoppedAt"]) if failed else "",
        "failedDetail": bundle.get("detail", "") if failed else "",
        "interrupted": _("FLEETUPD_RUN_INTERRUPTED") if report and report["state"] == "interrupted" else "",
        "waiting": _("FLEETUPD_WAITING", seconds=silent) if silent is not None and running and not gave_up else "",
        "gaveUp": _("FLEETUPD_GAVE_UP") if gave_up else "",
        "lookAgain": _("SELFUPD_LOOK_AGAIN"),
    }
