# =============================================================================
# HYDRA-UMC SUITE - hydra_suite/panel_logic/app_updates.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The Android apps of the phone and of the watch that the server hands out without GitHub (/api/admin/app-updates), without any window toolkit.

The screen shows which version the server holds of each app and sends a newer signed APK; the server reads which app it is and refuses what no phone could
install. Nothing is installed from here: each phone says there is a newer version and the person holding it decides. The same rules as the panel of STUDIO."""
from __future__ import annotations

from hydra_suite.i18n import _
from hydra_suite.panel_logic.update_guard import guard_kind

APPS = ("phone", "watch")

#: Why the server did not take the file, each with its sentence (`APPS_REFUSED_<CODE>`).
REFUSALS = (
    "app_bad_file", "app_other_package", "app_signer_not_allowed", "app_signer_changed", "app_not_newer", "app_too_large", "app_low_disk", "app_missing",
    "app_failed", "busy", "forbidden", "network", "refused",
)


def refusal_text(code: str) -> str:
    """The sentence of a refusal; a code this program does not know has the general one."""
    return _("APPS_REFUSED_" + (code if code in REFUSALS else "refused").upper())


def parse_status(data: object) -> dict | None:
    """{maxBytes, apps: {phone: row | None, watch: row | None}} out of an answer of the routes, or None when it is not that answer."""
    if not isinstance(data, dict) or not isinstance(data.get("apps"), list):
        return None
    apps: dict[str, dict | None] = {name: None for name in APPS}
    for one in data["apps"]:
        if isinstance(one, dict) and one.get("app") in APPS:
            code = one.get("versionCode")
            apps[one["app"]] = {
                "versionName": str(one.get("versionName") or "")[:40],
                "versionCode": code if isinstance(code, int) and not isinstance(code, bool) else 0,
                "sha256": str(one.get("sha256") or "")[:64],
                "source": "bundle" if one.get("source") == "bundle" else "upload",
            }
    limit = data.get("maxBytes")
    return {"maxBytes": int(limit) if isinstance(limit, (int, float)) and not isinstance(limit, bool) and 0 < limit < 1e12 else 0, "apps": apps}


def classify_read(result: tuple[int, object] | None) -> tuple[str, dict | None]:
    """("status", status), or why not: "off" (the server does not hand out apps, or is older), "forbidden" or "wait" (it does not answer right now)."""
    if result is None:
        return "wait", None
    code, body = result
    if code == 404:
        return "off", None
    if code in (401, 403):
        return "forbidden", None
    parsed = parse_status(body) if code == 200 else None
    return ("status", parsed) if parsed is not None else ("wait", None)


def classify_answer(result: tuple[int, object] | None) -> tuple[str, dict | None, str]:
    """What an upload or a removal answered: ("ok", status, "") or (reason, None, detail). The reasons are REFUSALS and the guard kinds of the proof of a
    recent sign-in (hydra_suite/panel_logic/update_guard.py)."""
    if result is None:
        return "network", None, ""
    code, body = result
    if 200 <= code < 300:
        parsed = parse_status(body)
        return ("ok", parsed, "") if parsed is not None else ("refused", None, "")
    guard = guard_kind(code, body)
    if guard is not None:
        return guard, None, ""
    data = body if isinstance(body, dict) else {}
    detail = str(data.get("error") or "")[:200]
    if isinstance(data.get("code"), str):
        return data["code"].lower()[:60], None, detail
    return {401: "forbidden", 403: "forbidden", 423: "forbidden", 409: "busy", 413: "app_too_large"}.get(code, "refused"), None, detail


def too_large(status: dict | None, size: int | None) -> bool:
    return bool(status and size is not None and status["maxBytes"] > 0 and size > status["maxBytes"])


def can_upload(status: dict | None, size: int | None, busy: bool) -> bool:
    return bool(status and size is not None and not too_large(status, size) and not busy)


def view(status: dict | None, failure: str, file_name: str, file_size: int | None, busy: bool, message: str) -> dict:
    """Everything the screen shows. `failure` is the kind of the last failed read ("off", "forbidden", "wait" or "")."""
    loaded = status is not None and not failure
    rows = []
    for name in APPS:
        held = status["apps"][name] if loaded else None
        rows.append({
            "app": name,
            "label": _("APPS_NAME_" + name.upper()),
            "version": f"{held['versionName']} ({held['versionCode']})" if held else _("APPS_NONE"),
            "sha256": held["sha256"][:16] if held else "",
            "source": _("APPS_SOURCE_" + held["source"].upper()) if held else "",
            "canRemove": bool(held and held["source"] == "upload" and not busy),
        })
    return {
        "title": _("APPS_TITLE"),
        "intro": _("APPS_INTRO"),
        "unavailable": {"off": _("APPS_OFF"), "forbidden": _("APPS_REFUSED_FORBIDDEN"), "wait": _("APPS_REFUSED_NETWORK")}.get(failure, ""),
        "loaded": loaded,
        "rows": rows if loaded else [],
        "chooseLabel": _("APPS_CHOOSE", max=status["maxBytes"] // (1024 * 1024) if status else 0),
        "browseLabel": _("BUNDLE_BROWSE"),
        "fileName": file_name,
        "tooLarge": refusal_text("app_too_large") if too_large(status, file_size) else "",
        "uploadLabel": _("APPS_UPLOADING") if busy else _("APPS_UPLOAD"),
        "removeLabel": _("APPS_REMOVE"),
        "canChoose": loaded and not busy,
        "canUpload": loaded and can_upload(status, file_size, busy),
        "message": message,
    }
