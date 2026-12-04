# =============================================================================
# HYDRA-UMC SUITE - hydra_suite/panel_logic/update_guard.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""What updating the device asks of the person, without any window toolkit. The same rules as the section of STUDIO.

The server asks for a RECENT sign-in of the same account (the password and, with the second factor on, a one-time code) before it applies, takes up or goes back an
update or installs, goes back or prunes a release. The proof is a sign-in through POST /api/login made with a request of its own (the session of the program is never
touched); the answer is thrown away. This module reads the switches of the server from its configuration (look for releases, allow applying, ask for the password, ask
for the code, how long a sign-in counts), builds the body of a change, says what the confirmation must ask, and turns a 403 of the server into what is missing.
Everything is off or strict by default on the server; a server that does not carry the switches leaves the screens as they were (its own 403 then says what is missing)."""
from __future__ import annotations

from hydra_suite.i18n import _

REAUTH_MIN_SECONDS = 30
REAUTH_MAX_SECONDS = 3600
DEFAULT_SECONDS = 300
#: The switches of the card, in the order they are shown: (key of the view, title key, hint key).
SWITCHES = (
    ("look", "UPDGUARD_LOOK_TITLE", "UPDGUARD_LOOK_HINT"),
    ("apply", "UPDGUARD_APPLY_TITLE", "UPDGUARD_APPLY_HINT"),
    ("requireReauth", "UPDGUARD_REAUTH_TITLE", "UPDGUARD_REAUTH_HINT"),
    ("requireTotp", "UPDGUARD_TOTP_TITLE", "UPDGUARD_TOTP_HINT"),
)
#: What a refused start can say is missing (the code of the 403) as the kind the screens use.
GUARD_KINDS = ("reauth", "second_factor", "second_factor_missing")
SAVE_FAILURES = ("forbidden", "locked", "refused", "network")
REAUTH_FAILURES = ("invalid", "locked", "refused", "network", "no_account")


def _flag(value: object, fallback: bool) -> bool:
    cell = value.get("value") if isinstance(value, dict) else None
    return cell if isinstance(cell, bool) else fallback


def parse_switches(data: object) -> dict | None:
    """The switches out of the answer of GET /api/admin/server-config; None when the answer does not carry them (an older server)."""
    if not isinstance(data, dict) or "updateCheck" not in data or "maintenance" not in data:
        return None
    update_check = data["updateCheck"] if isinstance(data["updateCheck"], dict) else {}
    maintenance = data["maintenance"] if isinstance(data["maintenance"], dict) else {}
    seconds = (maintenance.get("reauthSeconds") or {}).get("value") if isinstance(maintenance.get("reauthSeconds"), dict) else None
    ok_seconds = isinstance(seconds, (int, float)) and not isinstance(seconds, bool) and seconds == seconds
    return {
        "look": _flag(update_check.get("enabled"), False),
        "apply": _flag(maintenance.get("enabled"), False),
        "requireReauth": _flag(maintenance.get("requireReauth"), True),
        "requireTotp": _flag(maintenance.get("requireTotp"), True),
        "reauthSeconds": min(REAUTH_MAX_SECONDS, max(REAUTH_MIN_SECONDS, int(seconds))) if ok_seconds else DEFAULT_SECONDS,
    }


def needs_confirmation(kind: str, value: object, current: dict | None) -> bool:
    """Turning on the installing routes and turning down the proof of a sign-in are the changes the server only takes with `confirm: true`."""
    if kind == "apply":
        return value is True and not (current or {}).get("apply")
    if kind in ("requireReauth", "requireTotp"):
        return value is False and (current or {}).get(kind) is not False
    return False


def change_body(kind: str, value: object, confirmed: bool) -> dict | None:
    """The body of the PUT for one change, or None for a change this program does not know or a value that is not valid."""
    confirm = {"confirm": True} if confirmed else {}
    if kind == "look" and isinstance(value, bool):
        return {"updateCheck": {"enabled": value}}
    if kind == "apply" and isinstance(value, bool):
        return {"maintenance": {"enabled": value, **confirm}}
    if kind in ("requireReauth", "requireTotp") and isinstance(value, bool):
        return {"maintenance": {kind: value, **confirm}}
    if kind == "reauthSeconds" and isinstance(value, int) and not isinstance(value, bool) and REAUTH_MIN_SECONDS <= value <= REAUTH_MAX_SECONDS:
        return {"maintenance": {"reauthSeconds": value}}
    return None


def classify_save(result: tuple[int, object] | None) -> tuple[str, dict | None]:
    """("ok", switches) when the server took the change; otherwise one of SAVE_FAILURES."""
    if result is None:
        return "network", None
    status, body = result
    if status in (401, 403, 423):
        return "forbidden", None
    if status == 409:
        return "locked", None
    if not 200 <= status < 300:
        return "refused", None
    return "ok", parse_switches(body)


def proof_needs(switches: dict | None, revealed: dict | None = None) -> dict:
    """What the confirmation asks: the password when the switches ask for it (or the server refused for lack of it), and the code of the account with the second factor."""
    revealed = revealed or {}
    return {
        "password": bool(switches and (switches["requireReauth"] or switches["requireTotp"])) or revealed.get("password") is True,
        "code": bool(switches and switches["requireTotp"]) or revealed.get("code") is True,
    }


def proof_ready(needs: dict, password: str, code: str) -> bool:
    """Each field that is asked for is filled (the code is the six digits of the authenticator or a recovery code)."""
    return (not needs["password"] or len(password) > 0) and (not needs["code"] or len(code.strip()) >= 6)


def guard_kind(status: int, body: object) -> str | None:
    """What a 403 of the server says is missing (the `code` of its body), as the kind the screens use; None for any other refusal."""
    if status != 403 or not isinstance(body, dict):
        return None
    return {"REAUTH_REQUIRED": "reauth", "SECOND_FACTOR_REQUIRED": "second_factor", "SECOND_FACTOR_NOT_SET_UP": "second_factor_missing"}.get(str(body.get("code")))


def reveal(revealed: dict, kind: str) -> dict:
    """The fields that show from now on after the server said `kind` was missing."""
    return {**revealed, "password": True, **({"code": True} if kind == "second_factor" else {})}


def proof_view(needs: dict) -> dict:
    """The texts and flags of the fields of the confirmation."""
    return {
        "needsPassword": bool(needs["password"]),
        "needsAccountCode": bool(needs["code"]),
        "proofHint": _("UPDGUARD_HINT") if needs["password"] or needs["code"] else "",
        "passwordLabel": _("UPDGUARD_PASSWORD_LABEL"),
        "accountCodeLabel": _("UPDGUARD_CODE_LABEL"),
    }


def reauth_text(kind: str) -> str:
    return _("UPDGUARD_REAUTH_" + kind.upper()) if kind in REAUTH_FAILURES else _("UPDGUARD_REAUTH_REFUSED")


def save_failure_text(kind: str) -> str:
    return _("UPDGUARD_ERROR_" + kind.upper()) if kind in SAVE_FAILURES else _("UPDGUARD_ERROR_REFUSED")


def switches_view(switches: dict | None, seconds_text: str, pending: dict | None, message: str) -> dict:
    """The card of switches; empty (not loaded) on a server that does not carry them."""
    if switches is None:
        return {"loaded": False}
    return {
        "loaded": True,
        "title": _("UPDGUARD_TITLE"),
        "intro": _("UPDGUARD_INTRO"),
        "switches": [{"key": key, "title": _(title), "hint": _(hint), "on": bool(switches[key])} for key, title, hint in SWITCHES],
        "secondsLabel": _("UPDGUARD_SECONDS_LABEL"),
        "seconds": seconds_text,
        "secondsRange": _("UPDGUARD_SECONDS_RANGE", min=REAUTH_MIN_SECONDS, max=REAUTH_MAX_SECONDS),
        "saveLabel": _("UPDGUARD_SECONDS_SAVE"),
        "canSaveSeconds": seconds_text.isdigit() and REAUTH_MIN_SECONDS <= int(seconds_text) <= REAUTH_MAX_SECONDS and int(seconds_text) != switches["reauthSeconds"],
        "confirm": (_("UPDGUARD_CONFIRM_APPLY") if pending["kind"] == "apply" else _("UPDGUARD_CONFIRM_WEAKEN")) if pending else "",
        "confirmTitle": _("UPDGUARD_CONFIRM_TITLE"),
        "confirmYes": _("COMMON_CONFIRM"),
        "confirmNo": _("COMMON_CANCEL"),
        "message": message,
    }
