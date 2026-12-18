# =============================================================================
# HYDRA-UMC SUITE - hydra_suite/panel_logic/operator_pin.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The order that makes the display forget its operator PIN, without any window toolkit. Two parts: the switch of the server (the `operatorPin` block of
GET/PUT /api/admin/server-config, OFF by default; turning it on carries `confirm: true` and the answer says `operator_pin_on` among its warnings; when the environment
of the SERVER fixes it, source `env`, it is locked and any change is answered 409) and the order itself (GET /api/admin/operator-pin for its state and
POST /api/admin/operator-pin/reset to give it). The reset needs a recent sign-in with the password and a one-time code (always, whatever the update switches say),
`confirm: true` and a six-digit one-time code in the body (a recovery code is not accepted). The display, not the server, decides whether to obey the order. An answer
without the block is a server that predates it. The same rules as the card of STUDIO."""
from __future__ import annotations

import re

from hydra_suite.i18n import _
from hydra_suite.panel_logic.update_guard import GUARD_KINDS, guard_kind

SOURCES = ("env", "config", "default")
SAVE_FAILURES = ("forbidden", "locked", "refused", "network")
READ_FAILURES = ("unsupported", "forbidden", "network", "no_server")
RESULTS = ("applied", "bad_mac", "replay", "write_failed", "disabled", "bad_order")
RESET_FAILURES = ("reauth", "second_factor", "second_factor_missing", "code_invalid", "wait", "off", "busy", "no_key", "forbidden", "refused", "network")
# The reset always asks for both, whatever the update switches say.
STRICT_NEEDS = {"password": True, "code": True}


def parse_switch(data: object) -> dict | None:
    """The state of the switch out of the answer of GET /api/admin/server-config; None when the block is missing or damaged (a server that predates it)."""
    block = data.get("operatorPin") if isinstance(data, dict) else None
    flag = block.get("enabled") if isinstance(block, dict) else None
    if not isinstance(flag, dict) or not isinstance(flag.get("value"), bool) or flag.get("source") not in SOURCES:
        return None
    key = block.get("keyFile")
    return {"enabled": flag["value"], "source": flag["source"], "keyConfigured": isinstance(key, dict) and key.get("configured") is True, "locked": flag["source"] == "env"}


def parse_order(data: object) -> dict | None:
    """The state of the order out of the answer of GET /api/admin/operator-pin; None when it does not have the shape."""
    if not isinstance(data, dict) or not isinstance(data.get("enabled"), bool) or not isinstance(data.get("keyConfigured"), bool):
        return None
    pending, last = data.get("pending"), data.get("last")
    ok_pending = isinstance(pending, dict) and type(pending.get("counter")) is int and isinstance(pending.get("orderedAt"), str)
    ok_last = isinstance(last, dict) and type(last.get("counter")) is int and isinstance(last.get("at"), str) and last.get("result") in RESULTS
    return {
        "keyConfigured": data["keyConfigured"],
        "pending": {"counter": pending["counter"], "orderedAt": pending["orderedAt"]} if ok_pending else None,
        "last": {"counter": last["counter"], "result": last["result"], "at": last["at"]} if ok_last else None,
    }


def needs_confirmation(wanted: bool, current: dict | None) -> bool:
    """Only turning the switch on needs the confirmation of the person (and the server asks for `confirm: true`)."""
    return wanted is True and not (current or {}).get("enabled")


def switch_body(wanted: object) -> dict | None:
    """The body of the PUT: `confirm: true` exactly when turning it on; None for a value that is not a boolean."""
    if not isinstance(wanted, bool):
        return None
    return {"operatorPin": {"enabled": True, "confirm": True}} if wanted else {"operatorPin": {"enabled": False}}


def code_ready(code: object) -> bool:
    """The code of the order is six digits exactly (the server accepts no recovery code here)."""
    return isinstance(code, str) and re.fullmatch(r"[0-9]{6}", code.strip()) is not None


def reset_body(code: object) -> dict | None:
    """The body of the POST: the confirmation and the six-digit code of the authenticator; None while the code is not six digits."""
    return {"confirm": True, "code": code.strip()} if code_ready(code) else None


def classify_read(result: tuple[int, object] | None) -> tuple[str, dict | None]:
    """("ok", state) for a good answer of the configuration; otherwise why not (one of READ_FAILURES)."""
    if result is None:
        return "network", None
    status, body = result
    if status in (401, 403, 423):
        return "forbidden", None
    if status != 200:
        return "unsupported", None
    state = parse_switch(body)
    return ("ok", state) if state is not None else ("unsupported", None)


def classify_order(result: tuple[int, object] | None) -> tuple[str, dict | None]:
    """("ok", state) for a good answer of the order; ("off", None) when the switch of the server is off (404); otherwise why not."""
    if result is None:
        return "network", None
    status, body = result
    if status in (401, 403, 423):
        return "forbidden", None
    if status == 404:
        return "off", None
    if status != 200:
        return "unsupported", None
    state = parse_order(body)
    return ("ok", state) if state is not None else ("unsupported", None)


def classify_save(result: tuple[int, object] | None) -> tuple[str, list[str]]:
    """("ok", warnings) when the server took the change of the switch; otherwise (kind, []): one of SAVE_FAILURES, or one of the guard kinds when the server asks for
    the proof of a recent sign-in."""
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


def classify_reset(result: tuple[int, object] | None) -> tuple[str, int]:
    """("ok", counter) when the server signed the order (202); otherwise (kind, 0): one of RESET_FAILURES."""
    if result is None:
        return "network", 0
    status, body = result
    code = str(body.get("code")) if isinstance(body, dict) else ""
    if status == 202:
        counter = body.get("counter") if isinstance(body, dict) else None
        return "ok", counter if type(counter) is int else 0
    if status == 429:
        return "wait", 0
    if status == 404:
        return "off", 0
    if status == 409:
        return ("no_key" if code == "KEY_NOT_SET" else "busy"), 0
    if status == 403:
        if code == "TOTP_INVALID":
            return "code_invalid", 0
        return (guard_kind(status, body) or "forbidden"), 0
    if status == 401:
        return "forbidden", 0
    return "refused", 0


def save_failure_text(kind: str) -> str:
    if kind in GUARD_KINDS:
        return _("SELFUPD_START_" + kind.upper())  # the same sentences as the other update sections: the server asks for the proof of a recent sign-in
    return _("OPIN_ERROR_" + kind.upper()) if kind in SAVE_FAILURES else _("OPIN_ERROR_REFUSED")


def reset_failure_text(kind: str) -> str:
    if kind == "wait":
        return _("UPDGUARD_REAUTH_LOCKED")  # too many wrong codes: the same sentence as the sign-in
    return _("OPIN_RESET_ERROR_" + kind.upper()) if kind in RESET_FAILURES else _("OPIN_RESET_ERROR_REFUSED")


def done_text(kind: str) -> str:
    """`kind` is on, off or sent."""
    return _("OPIN_SAVED_" + kind.upper())


def view(state: dict | None, order: dict | None, failure: str, busy: bool, asking: str, message: str, done: str) -> dict:
    """Everything the screen shows; `loaded` is False (and the section stays out of the way) on a server that does not carry the block or to an account that cannot read
    it. `asking` is "switch" (the confirmation of turning it on), "reset" (the confirmation of the order) or "" (nothing waits for the person)."""
    if state is None:
        return {"loaded": False, "failure": failure}
    pending = order["pending"] if order else None
    last = order["last"] if order else None
    can_order = bool(state["enabled"] and state["keyConfigured"] and order is not None and pending is None and not busy)
    if pending:
        order_text = _("OPIN_PENDING", counter=pending["counter"], at=pending["orderedAt"])
    elif order is None:
        order_text = ""
    elif last:
        order_text = _("OPIN_LAST", result=_("OPIN_RESULT_" + last["result"].upper()), counter=last["counter"], at=last["at"])
    else:
        order_text = _("OPIN_LAST_NONE")
    return {
        "loaded": True,
        "failure": failure,
        "title": _("OPIN_TITLE"),
        "intro": _("OPIN_INTRO"),
        "toggleTitle": _("OPIN_TOGGLE_TITLE"),
        "toggleHint": _("OPIN_TOGGLE_HINT"),
        "enabled": bool(state["enabled"]),
        "canToggle": not state["locked"] and not busy,
        "status": _("OPIN_STATUS_ON" if state["enabled"] else "OPIN_STATUS_OFF") + " " + _("OPIN_SOURCE_" + state["source"].upper()),
        "locked": _("OPIN_LOCKED") if state["locked"] else "",
        "noKey": _("OPIN_NO_KEY") if state["enabled"] and not state["keyConfigured"] else "",
        "confirm": _("OPIN_CONFIRM_ON") if asking == "switch" else "",
        "confirmTitle": _("OPIN_CONFIRM_TITLE"),
        "confirmYes": _("OPIN_CONFIRM_YES"),
        "confirmNo": _("OPIN_CONFIRM_NO"),
        "orderShown": bool(state["enabled"]),
        "resetHint": _("OPIN_RESET_HINT"),
        "resetProofHint": _("UPDGUARD_HINT"),
        "orderText": order_text,
        "resetButton": _("OPIN_RESET_BUTTON"),
        "canOrder": can_order,
        "resetConfirm": _("OPIN_RESET_CONFIRM") if asking == "reset" else "",
        "resetConfirmTitle": _("OPIN_RESET_CONFIRM_TITLE"),
        "resetYes": _("OPIN_RESET_YES"),
        "resetNo": _("OPIN_RESET_NO"),
        "message": message,
        "done": done,
    }


EMPTY_VIEW: dict = {"loaded": False, "failure": ""}
