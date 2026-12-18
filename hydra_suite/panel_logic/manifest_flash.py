# =============================================================================
# HYDRA-UMC SUITE - hydra_suite/panel_logic/manifest_flash.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The switch of the flash with a signed update manifest, without any window toolkit (the `updateManifest` block of GET/PUT /api/admin/server-config).

The server only lets a firmware flash be vouched for by the signed update manifest of its image when this switch is on; it is OFF by default. Turning it on carries
`confirm: true` (the server answers 400 without it) and the answer says `manifest_flash_on` among its warnings; turning it off needs nothing. When the environment of
the SERVER fixes it (source `env`) it is locked and any change is answered 409. The list of trusted keys is only reported as configured or not. An answer without the
block is a server that predates it. The same rules as the section of STUDIO."""
from __future__ import annotations

from hydra_suite.i18n import _
from hydra_suite.panel_logic.update_guard import GUARD_KINDS, guard_kind

SOURCES = ("env", "config", "default")
SAVE_FAILURES = ("forbidden", "locked", "refused", "network")
READ_FAILURES = ("unsupported", "forbidden", "network", "no_server")


def parse_state(data: object) -> dict | None:
    """The state out of the answer of GET /api/admin/server-config; None when the block is missing or damaged (a server that predates it)."""
    block = data.get("updateManifest") if isinstance(data, dict) else None
    flag = block.get("flashEnabled") if isinstance(block, dict) else None
    if not isinstance(flag, dict) or not isinstance(flag.get("value"), bool) or flag.get("source") not in SOURCES:
        return None
    keys = block.get("trustedKeysFile")
    return {
        "enabled": flag["value"],
        "source": flag["source"],
        "keysConfigured": isinstance(keys, dict) and keys.get("configured") is True,
        "locked": flag["source"] == "env",
    }


def needs_confirmation(wanted: bool, current: dict | None) -> bool:
    """Only turning it on needs the confirmation of the person (and the server asks for `confirm: true`)."""
    return wanted is True and not (current or {}).get("enabled")


def change_body(wanted: object) -> dict | None:
    """The body of the PUT: `confirm: true` exactly when turning it on; None for a value that is not a boolean."""
    if not isinstance(wanted, bool):
        return None
    return {"updateManifest": {"flashEnabled": True, "confirm": True}} if wanted else {"updateManifest": {"flashEnabled": False}}


def classify_read(result: tuple[int, object] | None) -> tuple[str, dict | None]:
    """("ok", state) for a good answer; otherwise why not (one of READ_FAILURES)."""
    if result is None:
        return "network", None
    status, body = result
    if status in (401, 403, 423):
        return "forbidden", None
    if status != 200:
        return "unsupported", None
    state = parse_state(body)
    return ("ok", state) if state is not None else ("unsupported", None)


def classify_save(result: tuple[int, object] | None) -> tuple[str, list[str]]:
    """("ok", warnings) when the server took the change; otherwise (kind, []): one of SAVE_FAILURES, or one of the guard kinds when the server asks for the proof
    of a recent sign-in."""
    if result is None:
        return "network", []
    status, body = result
    kind = guard_kind(status, body)
    if kind is not None:
        return kind, []
    if status in (401, 403, 423):
        return "forbidden", []
    if status == 409:
        return "locked", []
    if not 200 <= status < 300:
        return "refused", []
    warnings = body.get("warnings") if isinstance(body, dict) else None
    return "ok", [item for item in warnings if isinstance(item, str)] if isinstance(warnings, list) else []


def save_failure_text(kind: str) -> str:
    if kind in GUARD_KINDS:
        return _("SELFUPD_START_" + kind.upper())  # the same sentences as the other update sections: the server asks for the proof of a recent sign-in
    return _("MFLASH_ERROR_" + kind.upper()) if kind in SAVE_FAILURES else _("MFLASH_ERROR_REFUSED")


def done_text(enabled: bool) -> str:
    return _("MFLASH_SAVED_ON" if enabled else "MFLASH_SAVED_OFF")


def view(state: dict | None, failure: str, busy: bool, asking: bool, message: str, done: str) -> dict:
    """Everything the screen shows; `loaded` is False (and the section stays out of the way) on a server that does not carry the block or to an account that cannot
    read it. `asking` is the confirmation of turning it on that waits for the person."""
    if state is None:
        return {"loaded": False, "failure": failure}
    return {
        "loaded": True,
        "failure": failure,
        "title": _("MFLASH_TITLE"),
        "intro": _("MFLASH_INTRO"),
        "toggleTitle": _("MFLASH_TOGGLE_TITLE"),
        "toggleHint": _("MFLASH_TOGGLE_HINT"),
        "enabled": bool(state["enabled"]),
        "canToggle": not state["locked"] and not busy,
        "status": _("MFLASH_STATUS_ON" if state["enabled"] else "MFLASH_STATUS_OFF") + " " + _("MFLASH_SOURCE_" + state["source"].upper()),
        "locked": _("MFLASH_LOCKED") if state["locked"] else "",
        "noKeys": _("MFLASH_NO_KEYS") if state["enabled"] and not state["keysConfigured"] else "",
        "confirm": _("MFLASH_CONFIRM_ON") if asking else "",
        "confirmTitle": _("MFLASH_CONFIRM_TITLE"),
        "confirmYes": _("COMMON_CONFIRM"),
        "confirmNo": _("COMMON_CANCEL"),
        "message": message,
        "done": done,
    }


EMPTY_VIEW: dict = {"loaded": False, "failure": ""}
