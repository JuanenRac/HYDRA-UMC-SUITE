# =============================================================================
# HYDRA-UMC SUITE - access.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# Who may move a robot, and how far: the controller id of this program, the reservations of
# robots, the safety limits the server reports, and the Live or Sim mode of each robot. No Qt
# and no network in here, so every rule is tested without a server.
#
# - The controller id: a reservation belongs to an account and, when the client names one, to a
#   controller (one window, one tab, one phone, one program). The same account on another
#   controller is refused. This program picks its id once, when it starts, and sends it with
#   every claim, release, jog arming and command.
# - The limits (size of a jog, range of an absolute jog, hottest bed target, optional arming of
#   the jog, mandatory controller id) live in the server: GET /api/safety-limits, changed by an
#   administrator with PUT /api/admin/safety-limits. The defaults here are the conservative ones
#   of the server itself, used until it has answered.
# - Live or Sim: in Sim, nothing that moves a robot or switches something on is sent from this
#   program. STOP, pause and the harmless settings still go through. The default is Live.
# =============================================================================
from __future__ import annotations

import random
import re
import time
from dataclasses import dataclass, field

CONTROLLER_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{1,64}$")
_ID_ALPHABET = "abcdefghijklmnopqrstuvwxyz0123456789"


def is_valid_controller_id(value: object) -> bool:
    """What the server accepts: 1 to 64 characters of letters, digits and . _ : -"""
    return isinstance(value, str) and CONTROLLER_ID_PATTERN.fullmatch(value) is not None


def generate_controller_id(rng: random.Random | None = None) -> str:
    """A fresh id: "suite-" and ten letters or digits."""
    chooser = rng or random.SystemRandom()
    return "suite-" + "".join(chooser.choice(_ID_ALPHABET) for _ in range(10))


_controller_id: str | None = None


def get_controller_id() -> str:
    """The id of this program, chosen once and kept until it closes."""
    global _controller_id
    if _controller_id is None or not is_valid_controller_id(_controller_id):
        _controller_id = generate_controller_id()
    return _controller_id


def reset_controller_id(value: str | None = None) -> None:
    """Tests: forgets the chosen id (or sets one)."""
    global _controller_id
    _controller_id = value


# --- reservations -------------------------------------------------------------------------------------------

CONFLICT_CODES = ("other-account", "other-controller", "controller-id-required")


def conflict_code_of(body: object) -> str | None:
    """The `code` of an error body when it is one of the reservation refusals, otherwise None."""
    if not isinstance(body, dict):
        return None
    code = body.get("code")
    return code if isinstance(code, str) and code in CONFLICT_CODES else None


@dataclass
class ClaimEntry:
    robot_id: int
    robot_name: str | None = None
    cell_id: str | None = None
    owner_id: str | None = None
    owner_username: str = "?"
    # The controller that holds it; None for a reservation made without one.
    controller_id: str | None = None
    claimed_at: float | None = None
    expires_at: float | None = None
    # Until when the jog of this robot is armed (the server puts it in every reservation of GET /api/claims
    # and of the `claims` message); None when it is not armed or the server predates the field.
    jog_armed_until: float | None = None

    def seconds_left(self, now: float | None = None) -> int | None:
        """Seconds left of the reservation, never negative; None when it has no expiry."""
        if self.expires_at is None:
            return None
        current = time.time() * 1000 if now is None else now
        return max(0, round((self.expires_at - current) / 1000))


def _text(value: object) -> str | None:
    return value if isinstance(value, str) and value.strip() != "" else None


def _millis(value: object) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        from datetime import datetime

        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp() * 1000
        except ValueError:
            return None
    return None


def parse_claims(body: object) -> list[ClaimEntry]:
    """The reservations of GET /api/claims; entries that are not objects with a robot id are dropped."""
    listed = body.get("claims") if isinstance(body, dict) else None
    if not isinstance(listed, list):
        return []
    out: list[ClaimEntry] = []
    for raw in listed:
        if not isinstance(raw, dict):
            continue
        robot_id = raw.get("robotId")
        if isinstance(robot_id, bool) or not isinstance(robot_id, (int, float)):
            continue
        out.append(
            ClaimEntry(
                robot_id=int(robot_id),
                robot_name=_text(raw.get("robotName")),
                cell_id=_text(raw.get("cellId")),
                owner_id=_text(raw.get("ownerId")),
                owner_username=_text(raw.get("ownerUsername")) or "?",
                controller_id=_text(raw.get("controllerId")),
                claimed_at=_millis(raw.get("claimedAt")),
                expires_at=_millis(raw.get("expiresAt")),
                jog_armed_until=_millis(raw.get("jogArmedUntil")),
            )
        )
    return out


def claim_standing(claim: ClaimEntry | None, my_controller: str, my_username: str | None) -> str:
    """Where a robot stands for this program: "free", "mine" (held by this very program), "other-controller"
    (the same account on another controller) or "other-account". A reservation without a controller id is
    mine when the account is."""
    if claim is None:
        return "free"
    if claim.controller_id is not None:
        if claim.controller_id == my_controller:
            return "mine"
        return "other-controller" if my_username is not None and claim.owner_username == my_username else "other-account"
    return "mine" if my_username is not None and claim.owner_username == my_username else "other-account"


def failure_code_for(status: int, server_code: str | None) -> str:
    """The failure of a refused request, refined by the stable `code` of the answer when the server gave one:
    "claim_other_account", "claim_other_controller", "claim_controller_required", "jog_not_armed",
    "server_read_only" (423 server-read-only: the whole server is in read-only mode), "robot_disabled" (423: the robot is in safe mode), "enable_not_allowed" and "admin_required" (403: the refusals of enable),
    "revision_changed" (412: the robot changed since this program read it), "home_rejected" (400/422: the server refused to send the robot home), "stale_sequence" (409: a newer numbered
    motion command had already reached the robot), or the plain
    class of the status ("network", "session_expired", "forbidden", "not_found", "claimed", "rejected", "server")."""
    if server_code == "other-account":
        return "claim_other_account"
    if server_code == "other-controller":
        return "claim_other_controller"
    if server_code == "controller-id-required":
        return "claim_controller_required"
    if server_code == "jog-not-armed":
        return "jog_not_armed"
    if server_code == "server-read-only":
        return "server_read_only"
    if server_code == "global-stop-latched":
        return "stop_latched"
    if server_code == "robot-disabled" or status == 423:
        return "robot_disabled"
    if server_code == "enable-not-allowed":
        return "enable_not_allowed"
    if server_code == "admin-required":
        return "admin_required"
    if server_code in ("home-pose-mismatch", "home-out-of-limits"):
        return "home_rejected"
    if server_code == "stale-sequence":
        return "stale_sequence"
    if server_code == "revision-mismatch" or status == 412:
        return "revision_changed"
    if status == 0:
        return "network"
    if status == 401:
        return "session_expired"
    if status == 403:
        return "forbidden"
    if status == 404:
        return "not_found"
    if status == 409:
        return "claimed"
    if status >= 500:
        return "server"
    return "rejected"


# --- safety limits ------------------------------------------------------------------------------------------

#: The presets of the motion request of version 2.0, from the slowest to the fastest, and the motion types the server takes.
MOTION_PRESETS = ("slow", "medium", "fast")
MOTION_TYPES = ("joint", "jog", "home", "stop_ramp")
#: The ceiling of the speed of the tool that no file and no request can pass (mm/s); the server reports the same number.
MOTION_TCP_HARD_MM_S = 250


def _default_motion_tcp() -> dict[str, float]:
    return {"slow": 50.0, "medium": 150.0, "fast": 250.0}


@dataclass
class SafetyLimits:
    arm_required: bool = False
    arm_ttl_ms: float = 60_000
    jog_default_amount: float = 100
    jog_default_absolute: float = 1000
    # model key -> {"maxAmount": x, "maxAbsolute": y}
    jog_models: dict[str, dict[str, float]] = field(default_factory=dict)
    bed_default_c: float = 110
    # model key -> bedMaxC
    bed_models: dict[str, float] = field(default_factory=dict)
    require_controller_id: bool = False
    # How often a stream of jog commands is written to the audit record, in seconds (0 leaves the stream out).
    audit_motion_interval_s: int = 10
    # The motion request of version 2.0: off as shipped; the highest preset allowed (slow until the owner raises it), the preset used when a request names
    # none, the types it takes and the ceiling of the speed of the tool of each preset.
    motion_enabled: bool = False
    motion_max_preset: str = "slow"
    motion_default_preset: str = "slow"
    motion_allowed_types: list[str] = field(default_factory=lambda: list(MOTION_TYPES))
    motion_tcp_mm_s: dict[str, float] = field(default_factory=_default_motion_tcp)


@dataclass
class HardLimits:
    jog_max_amount: float = 1000
    jog_max_absolute: float = 10_000
    arm_ttl_min_ms: float = 1000
    arm_ttl_max_ms: float = 600_000
    bed_max_c: float = 300
    audit_motion_min_s: int = 0
    audit_motion_max_s: int = 3600


@dataclass
class SafetyState:
    limits: SafetyLimits = field(default_factory=SafetyLimits)
    defaults: SafetyLimits = field(default_factory=SafetyLimits)
    hard: HardLimits = field(default_factory=HardLimits)


def model_key(model: object) -> str:
    """"Parol6 (6-DOF)" and "parol6" name the same model."""
    return str(model or "").split("(")[0].strip().lower()


def _positive(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if number == number and number not in (float("inf"), float("-inf")) and number > 0 else None


def _whole_in_range(value: object, low: int, high: int) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if low <= value <= high else None


def _read_limits(raw: object, fallback: SafetyLimits) -> SafetyLimits:
    if not isinstance(raw, dict):
        return fallback
    jog = raw.get("jog") if isinstance(raw.get("jog"), dict) else {}
    temperature = raw.get("temperature") if isinstance(raw.get("temperature"), dict) else {}
    claims = raw.get("claims") if isinstance(raw.get("claims"), dict) else {}
    audit = raw.get("audit") if isinstance(raw.get("audit"), dict) else {}
    audit_interval = _whole_in_range(audit.get("motionIntervalSeconds"), 0, 3600)
    jog_default = jog.get("default") if isinstance(jog.get("default"), dict) else {}
    temp_default = temperature.get("default") if isinstance(temperature.get("default"), dict) else {}
    jog_models: dict[str, dict[str, float]] = {}
    if isinstance(jog.get("models"), dict):
        for key, entry in jog["models"].items():
            name = model_key(key)
            if not name or not isinstance(entry, dict):
                continue
            picked: dict[str, float] = {}
            for field_name in ("maxAmount", "maxAbsolute"):
                value = _positive(entry.get(field_name))
                if value is not None:
                    picked[field_name] = value
            jog_models[name] = picked
    bed_models: dict[str, float] = {}
    if isinstance(temperature.get("models"), dict):
        for key, entry in temperature["models"].items():
            name = model_key(key)
            value = _positive(entry.get("bedMaxC")) if isinstance(entry, dict) else None
            if name and value is not None:
                bed_models[name] = value
    motion_raw = raw.get("motion") if isinstance(raw.get("motion"), dict) else {}
    presets_raw = motion_raw.get("presets") if isinstance(motion_raw.get("presets"), dict) else {}
    motion_tcp = dict(fallback.motion_tcp_mm_s)
    for name in MOTION_PRESETS:
        entry = presets_raw.get(name)
        value = _positive(entry.get("tcp_speed_limit_mm_s")) if isinstance(entry, dict) else None
        if value is not None and value <= MOTION_TCP_HARD_MM_S:
            motion_tcp[name] = value
    types_raw = motion_raw.get("allowedTypes")
    motion_types = list(fallback.motion_allowed_types)
    if isinstance(types_raw, list):
        motion_types = list(dict.fromkeys(t for t in types_raw if isinstance(t, str) and t in MOTION_TYPES))
    return SafetyLimits(
        arm_required=jog["armRequired"] if isinstance(jog.get("armRequired"), bool) else fallback.arm_required,
        arm_ttl_ms=_positive(jog.get("armTtlMs")) or fallback.arm_ttl_ms,
        jog_default_amount=_positive(jog_default.get("maxAmount")) or fallback.jog_default_amount,
        jog_default_absolute=_positive(jog_default.get("maxAbsolute")) or fallback.jog_default_absolute,
        jog_models=jog_models,
        bed_default_c=_positive(temp_default.get("bedMaxC")) or fallback.bed_default_c,
        bed_models=bed_models,
        require_controller_id=claims["requireControllerId"] if isinstance(claims.get("requireControllerId"), bool) else fallback.require_controller_id,
        audit_motion_interval_s=fallback.audit_motion_interval_s if audit_interval is None else audit_interval,
        motion_enabled=motion_raw.get("enabled") is True,
        motion_max_preset=motion_raw["maxPreset"] if motion_raw.get("maxPreset") in MOTION_PRESETS else fallback.motion_max_preset,
        motion_default_preset=motion_raw["defaultPreset"] if motion_raw.get("defaultPreset") in MOTION_PRESETS else fallback.motion_default_preset,
        motion_allowed_types=motion_types,
        motion_tcp_mm_s=motion_tcp,
    )


def parse_safety_limits(body: object) -> SafetyState:
    """The answer of GET /api/safety-limits (or of the PUT, which carries the same fields); anything unreadable
    keeps the conservative defaults."""
    if not isinstance(body, dict):
        return SafetyState()
    base = SafetyLimits()
    hard_raw = body.get("hardLimits") if isinstance(body.get("hardLimits"), dict) else {}
    ttl = hard_raw.get("armTtlMs") if isinstance(hard_raw.get("armTtlMs"), dict) else {}
    audit_range = hard_raw.get("auditMotionIntervalSeconds") if isinstance(hard_raw.get("auditMotionIntervalSeconds"), dict) else {}
    defaults = HardLimits()
    audit_min = _whole_in_range(audit_range.get("min"), 0, 3600)
    audit_max = _whole_in_range(audit_range.get("max"), 0, 3600)
    return SafetyState(
        limits=_read_limits(body.get("limits"), base),
        defaults=_read_limits(body.get("defaults"), base),
        hard=HardLimits(
            jog_max_amount=_positive(hard_raw.get("jogMaxAmount")) or defaults.jog_max_amount,
            jog_max_absolute=_positive(hard_raw.get("jogMaxAbsolute")) or defaults.jog_max_absolute,
            arm_ttl_min_ms=_positive(ttl.get("min")) or defaults.arm_ttl_min_ms,
            arm_ttl_max_ms=_positive(ttl.get("max")) or defaults.arm_ttl_max_ms,
            bed_max_c=_positive(hard_raw.get("bedMaxC")) or defaults.bed_max_c,
            audit_motion_min_s=defaults.audit_motion_min_s if audit_min is None else audit_min,
            audit_motion_max_s=defaults.audit_motion_max_s if audit_max is None else audit_max,
        ),
    )


def jog_limits_for(limits: SafetyLimits, model: object) -> tuple[float, float]:
    """(largest relative jog, largest absolute position) that apply to a model: its own entry over the default."""
    own = limits.jog_models.get(model_key(model), {})
    return own.get("maxAmount", limits.jog_default_amount), own.get("maxAbsolute", limits.jog_default_absolute)


def bed_max_for(limits: SafetyLimits, model: object) -> float:
    """The heated-bed ceiling that applies to a model, in degrees Celsius."""
    return limits.bed_models.get(model_key(model), limits.bed_default_c)


def highest_bed_max(limits: SafetyLimits) -> float:
    """The hottest bed target any model may be given, for a panel that has no single robot."""
    return max([limits.bed_default_c, *limits.bed_models.values()])


def clamp_bed_target(value: object, ceiling: float) -> int:
    """A whole, finite target inside 0..ceiling (anything else becomes 0)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value or value in (float("inf"), float("-inf")):
        return 0
    return int(min(ceiling, max(0, round(value))))


@dataclass(frozen=True)
class JogCheck:
    ok: bool
    limit: float
    kind: str | None  # "amount" | "absolute" | None


def check_jog(limits: SafetyLimits, model: object, params: dict | None) -> JogCheck:
    """Whether a jog is inside the limits of the model before it is sent. A relative jog is bounded by its amount,
    an absolute one by the target position, in either direction. The server checks again; this only spares the
    trip and says why."""
    max_amount, max_absolute = jog_limits_for(limits, model)
    params = params or {}
    amount = params.get("amount")
    value = float(amount) if isinstance(amount, (int, float)) and not isinstance(amount, bool) else 0.0
    if params.get("absolute") is True:
        return JogCheck(abs(value) <= max_absolute, max_absolute, None if abs(value) <= max_absolute else "absolute")
    return JogCheck(abs(value) <= max_amount, max_amount, None if abs(value) <= max_amount else "amount")


def is_armed(armed_until: float | None, now: float | None = None) -> bool:
    """Whether an arming is still running (milliseconds since the epoch, as the server reports it)."""
    current = time.time() * 1000 if now is None else now
    return isinstance(armed_until, (int, float)) and not isinstance(armed_until, bool) and armed_until > current


# --- the form of the administration screen ---------------------------------------------------------------------


def _number(raw: object, maximum: float) -> tuple[float | None, str | None]:
    """(value, problem) of one typed number: problem is "number" or "range"."""
    text = str(raw).strip()
    if text == "":
        return None, "number"
    try:
        value = float(text)
    except ValueError:
        return None, "number"
    if value != value or value in (float("inf"), float("-inf")):
        return None, "number"
    if value <= 0 or value > maximum:
        return None, "range"
    return value, None


def build_patch(form: dict, hard: HardLimits) -> dict:
    """Turns the form of the administration screen into the body of PUT /api/admin/safety-limits, checking every
    number against the hard ceilings. Returns {"ok": True, "patch": {...}} or {"ok": False, "problem": "number" |
    "range" | "model" | "duplicate", "field": name}.

    The form: armRequired, armTtlSeconds, requireControllerId, defaultMaxAmount, defaultMaxAbsolute,
    auditMotionSeconds (a whole number from 0 up), defaultBedMaxC (typed text or numbers) and rows: [{model, maxAmount, maxAbsolute, bedMaxC}] (empty text means
    "use the default")."""

    def fail(problem: str, field_name: str) -> dict:
        return {"ok": False, "problem": problem, "field": field_name}

    ttl_text = str(form.get("armTtlSeconds", "")).strip()
    try:
        ttl_ms = round(float(ttl_text) * 1000)
    except ValueError:
        return fail("number", "armTtl")
    if ttl_ms < hard.arm_ttl_min_ms or ttl_ms > hard.arm_ttl_max_ms:
        return fail("range", "armTtl")
    audit_text = str(form.get("auditMotionSeconds", "")).strip()
    try:
        audit_seconds = float(audit_text)
    except ValueError:
        return fail("number", "auditMotionSeconds")
    if audit_seconds != audit_seconds or not audit_seconds.is_integer():
        return fail("number", "auditMotionSeconds")
    if audit_seconds < hard.audit_motion_min_s or audit_seconds > hard.audit_motion_max_s:
        return fail("range_from_zero", "auditMotionSeconds")
    amount, problem = _number(form.get("defaultMaxAmount", ""), hard.jog_max_amount)
    if problem:
        return fail(problem, "defaultMaxAmount")
    absolute, problem = _number(form.get("defaultMaxAbsolute", ""), hard.jog_max_absolute)
    if problem:
        return fail(problem, "defaultMaxAbsolute")
    bed, problem = _number(form.get("defaultBedMaxC", ""), hard.bed_max_c)
    if problem:
        return fail(problem, "defaultBedMaxC")

    jog_models: dict[str, dict[str, float]] = {}
    temp_models: dict[str, dict[str, float]] = {}
    seen: set[str] = set()
    for row in form.get("rows", []) or []:
        key = model_key(row.get("model", ""))
        if not key:
            return fail("model", "model")
        if key in seen:
            return fail("duplicate", key)
        seen.add(key)
        entry: dict[str, float] = {}
        for name, maximum, field_name in (("maxAmount", hard.jog_max_amount, "maxAmount"), ("maxAbsolute", hard.jog_max_absolute, "maxAbsolute")):
            if str(row.get(name, "")).strip() != "":
                value, problem = _number(row.get(name), maximum)
                if problem or value is None:
                    return fail(problem or "number", f"{key}.{field_name}")
                entry[name] = value
        if entry:
            jog_models[key] = entry
        if str(row.get("bedMaxC", "")).strip() != "":
            value, problem = _number(row.get("bedMaxC"), hard.bed_max_c)
            if problem or value is None:
                return fail(problem or "number", f"{key}.bedMaxC")
            temp_models[key] = {"bedMaxC": value}
    return {
        "ok": True,
        "patch": {
            "jog": {
                "armRequired": bool(form.get("armRequired", False)),
                "armTtlMs": ttl_ms,
                "default": {"maxAmount": amount, "maxAbsolute": absolute},
                "models": jog_models,
            },
            "temperature": {"default": {"bedMaxC": bed}, "models": temp_models},
            "claims": {"requireControllerId": bool(form.get("requireControllerId", False))},
            "audit": {"motionIntervalSeconds": int(audit_seconds)},
        },
    }


def _rank(preset: object) -> int:
    return MOTION_PRESETS.index(preset) if preset in MOTION_PRESETS else 0


def build_motion_patch(form: dict) -> dict:
    """The `motion` part of PUT /api/admin/safety-limits from the motion form (enabled, maxPreset, defaultPreset, allowedTypes and tcp: the ceiling of the
    speed of the tool of each preset as text). A ceiling is a number above 0 and at most 250, and a faster preset never has a lower ceiling than a slower one.
    Returns {"ok": True, "patch": {...}} or {"ok": False, "problem": "number" | "range" | "motion_order" | "motion_default_above_max", "field": name}."""

    def fail(problem: str, field_name: str) -> dict:
        return {"ok": False, "problem": problem, "field": field_name}

    tcp: dict[str, float] = {}
    typed = form.get("tcp") if isinstance(form.get("tcp"), dict) else {}
    for name in MOTION_PRESETS:
        value, problem = _number(typed.get(name, ""), MOTION_TCP_HARD_MM_S)
        if problem or value is None:
            return fail(problem or "number", f"motion.{name}")
        tcp[name] = value
    if tcp["slow"] > tcp["medium"] or tcp["medium"] > tcp["fast"]:
        return fail("motion_order", "motion.tcp")
    if _rank(form.get("defaultPreset")) > _rank(form.get("maxPreset")):
        return fail("motion_default_above_max", "motion.defaultPreset")
    allowed = form.get("allowedTypes") if isinstance(form.get("allowedTypes"), (list, tuple)) else []
    return {
        "ok": True,
        "patch": {
            "enabled": bool(form.get("enabled", False)),
            "maxPreset": form.get("maxPreset") if form.get("maxPreset") in MOTION_PRESETS else "slow",
            "defaultPreset": form.get("defaultPreset") if form.get("defaultPreset") in MOTION_PRESETS else "slow",
            "allowedTypes": [t for t in MOTION_TYPES if t in allowed],
            "presets": {name: {"tcp_speed_limit_mm_s": tcp[name]} for name in MOTION_PRESETS},
        },
    }


def build_full_patch(form: dict, hard: HardLimits) -> dict:
    """`build_patch` plus the motion section when the form has one (a form without it, from an older screen, sends no motion)."""
    built = build_patch(form, hard)
    if not built["ok"] or not isinstance(form.get("motion"), dict):
        return built
    motion = build_motion_patch(form["motion"])
    if not motion["ok"]:
        return motion
    built["patch"]["motion"] = motion["patch"]
    return built


def motion_lowers_protection(before: dict, after: dict) -> bool:
    """Whether the motion form `after` lowers the protection against `before`: turning the feature on, a higher highest preset, one more type or a higher
    ceiling of the speed of the tool."""
    if not isinstance(before, dict) or not isinstance(after, dict):
        return False
    if not before.get("enabled") and after.get("enabled"):
        return True
    if _rank(after.get("maxPreset")) > _rank(before.get("maxPreset")):
        return True
    if any(t not in (before.get("allowedTypes") or []) for t in after.get("allowedTypes") or []):
        return True
    old, new = before.get("tcp") or {}, after.get("tcp") or {}
    for name in MOTION_PRESETS:
        try:
            if float(str(new.get(name, "0")).strip() or 0) > float(str(old.get(name, "0")).strip() or 0):
                return True
        except ValueError:
            continue
    return False


def _raised_text(before: object, after: object) -> bool:
    """A text field raised or emptied (an emptied limit falls back to the default, which may be higher)."""
    b, a = str(before).strip(), str(after).strip()
    if b == "" or b == a:
        return False
    if a == "":
        return True
    try:
        return float(a) > float(b)
    except ValueError:
        return False


def lowers_protection(before: dict, after: dict) -> bool:
    """Whether saving the form `after` instead of `before` lowers the protection: the jog no longer has to be armed or a reservation no longer has to
    name its controller, the arming lasts longer, a limit is raised or removed, or the audit of motion is taken less often."""
    if before.get("armRequired") and not after.get("armRequired"):
        return True
    if before.get("requireControllerId") and not after.get("requireControllerId"):
        return True
    for name in ("armTtlSeconds", "auditMotionSeconds", "defaultMaxAmount", "defaultMaxAbsolute", "defaultBedMaxC"):
        if _raised_text(before.get(name, ""), after.get(name, "")):
            return True
    # Model by model, the limit that applied (its own, or the default when it has none) against the one that will apply:
    # a new row, or an empty field filled in, can raise a limit as much as editing an old one.
    was_rows = {model_key(r.get("model", "")): r for r in before.get("rows", []) or []}
    now_rows = {model_key(r.get("model", "")): r for r in after.get("rows", []) or []}
    columns = (("maxAmount", "defaultMaxAmount"), ("maxAbsolute", "defaultMaxAbsolute"), ("bedMaxC", "defaultBedMaxC"))
    for key in {**was_rows, **now_rows}:
        for column, fallback in columns:
            had = str(was_rows.get(key, {}).get(column, "")).strip() or before.get(fallback, "")
            will = str(now_rows.get(key, {}).get(column, "")).strip() or after.get(fallback, "")
            if _raised_text(had, will):
                return True
    return motion_lowers_protection(before.get("motion"), after.get("motion"))


def changed_only(base: dict, new: dict) -> dict:
    """Only what differs from `base` (the patch of the values the server reported): a save that changed the audit interval does not resend the jog arming,
    the reservation rule or the limits by model that were not touched. The `models` maps go whole when anything in them changed. Empty when nothing changed."""
    out: dict = {}
    for key, value in new.items():
        before = base.get(key)
        if isinstance(value, dict) and isinstance(before, dict) and key != "models":
            inner = changed_only(before, value)
            if inner:
                out[key] = inner
        elif before != value:
            out[key] = value
    return out


def form_from_limits(limits: SafetyLimits) -> dict:
    """The form values that show what the server holds (numbers as text, one row per model)."""

    def show(value: float | None) -> str:
        if value is None:
            return ""
        return str(int(value)) if float(value).is_integer() else str(value)

    keys = sorted({*limits.jog_models, *limits.bed_models})
    return {
        "armRequired": limits.arm_required,
        "armTtlSeconds": show(round(limits.arm_ttl_ms / 1000)),
        "requireControllerId": limits.require_controller_id,
        "auditMotionSeconds": str(limits.audit_motion_interval_s),
        "defaultMaxAmount": show(limits.jog_default_amount),
        "defaultMaxAbsolute": show(limits.jog_default_absolute),
        "defaultBedMaxC": show(limits.bed_default_c),
        "motion": {
            "enabled": limits.motion_enabled,
            "maxPreset": limits.motion_max_preset,
            "defaultPreset": limits.motion_default_preset,
            "allowedTypes": list(limits.motion_allowed_types),
            "tcp": {name: show(limits.motion_tcp_mm_s.get(name)) for name in MOTION_PRESETS},
        },
        "rows": [
            {
                "model": key,
                "maxAmount": show(limits.jog_models.get(key, {}).get("maxAmount")),
                "maxAbsolute": show(limits.jog_models.get(key, {}).get("maxAbsolute")),
                "bedMaxC": show(limits.bed_models.get(key)),
            }
            for key in keys
        ],
    }


# --- the warnings of the server --------------------------------------------------------------------------------


@dataclass
class ServerWarning:
    code: str | None = None
    field: str | None = None
    message: str | None = None
    requested: float | None = None
    applied: float | None = None
    robot_id: int | None = None

    @property
    def is_jog(self) -> bool:
        return self.field == "jog"

    @property
    def is_temperature(self) -> bool:
        return self.code == "temperature-limit"


def parse_warnings(body: object) -> list[ServerWarning]:
    """The structured warnings of an answer (objects with a code, a field or a message; plain strings become a
    message)."""
    listed = body.get("warnings") if isinstance(body, dict) else None
    if not isinstance(listed, list):
        return []
    out: list[ServerWarning] = []
    for item in listed:
        if isinstance(item, str):
            out.append(ServerWarning(message=item))
        elif isinstance(item, dict):

            def number(value: object) -> float | None:
                return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None

            robot_id = item.get("robotId")
            out.append(
                ServerWarning(
                    code=item["code"] if isinstance(item.get("code"), str) else None,
                    field=item["field"] if isinstance(item.get("field"), str) else None,
                    message=item["message"] if isinstance(item.get("message"), str) else None,
                    requested=number(item.get("requested")),
                    applied=number(item.get("applied")),
                    robot_id=int(robot_id) if isinstance(robot_id, (int, float)) and not isinstance(robot_id, bool) else None,
                )
            )
        else:
            out.append(ServerWarning())
    return out


# --- Live or Sim -------------------------------------------------------------------------------------------------

#: The commands that move a robot or switch something on: refused while the robot is in Sim.
REAL_COMMANDS = frozenset({"jog", "table", "play", "reset", "tool", "valve", "pump", "trajectory", "speed", "joints"})

#: The commands the server applies to one robot only; every other command reaches the robot and the robots combined with it.
SINGLE_ROBOT_COMMANDS = frozenset({"trajectory", "table", "enable", "disable"})


def is_real_command(command: str, params: dict | None = None) -> bool:
    """Whether a command moves the robot or switches something on. Resuming a paused playback (`pause` with `paused: false`) makes it move again."""
    return command in REAL_COMMANDS or (command == "pause" and isinstance(params, dict) and params.get("paused") is False)


def affected_robot_ids(command: str, target_id: int, combined_with: list | None, listed: list[int] | None = None) -> list[int]:
    """The robots a command reaches, worked out the way the server does: the target alone for a trajectory, a table move, enable and disable, and the
    target with the robots combined with it for everything else. The robots the caller already named are kept."""
    ids: list[int] = list(dict.fromkeys(list(listed) if listed else [target_id]))
    if target_id not in ids:
        ids.append(target_id)
    if command not in SINGLE_ROBOT_COMMANDS:
        for other in combined_with or []:
            try:
                number = int(other)
            except (TypeError, ValueError):
                continue
            if number not in ids:
                ids.append(number)
    return ids


def mode_key(scope: str, robot_id: int) -> str:
    """Robot ids repeat from one server to the next, so a choice is filed under the server and the robot."""
    return f"{scope}#{robot_id}"


@dataclass
class ModeState:
    """The Live or Sim choice of each robot (of each server), and the mode of a robot with no explicit choice
    (Live by default)."""

    modes: dict[str, str] = field(default_factory=dict)
    default_mode: str = "live"

    def mode_of(self, scope: str, robot_id: int) -> str:
        return self.modes.get(mode_key(scope, robot_id), self.default_mode)

    def blocked(self, scope: str, robot_ids: list[int], command: str, params: dict | None = None) -> bool:
        """Whether a command is refused: a real command while any of the robots is in Sim."""
        return is_real_command(command, params) and any(self.mode_of(scope, r) == "sim" for r in robot_ids)

    def set_mode(self, scope: str, robot_id: int, mode: str) -> None:
        if mode in ("live", "sim"):
            self.modes[mode_key(scope, robot_id)] = mode

    def set_default(self, mode: str) -> None:
        if mode in ("live", "sim"):
            self.default_mode = mode

    def to_config(self) -> dict:
        return {"robotModes": dict(self.modes), "defaultRobotMode": self.default_mode}

    @classmethod
    def from_config(cls, config: object) -> "ModeState":
        state = cls()
        if not isinstance(config, dict):
            return state
        if config.get("defaultRobotMode") == "sim":
            state.default_mode = "sim"
        raw = config.get("robotModes")
        if isinstance(raw, dict):
            for key, value in raw.items():
                if isinstance(key, str) and "#" in key and value in ("live", "sim"):
                    state.modes[key] = value
        return state


#: The Live or Sim choices of this program (one for all servers), loaded from the configuration at start.
MODES = ModeState()


# --- Listen only -------------------------------------------------------------------------------------------------

#: What still goes out in listen-only mode: STOP, and the safe-mode disable (refusing a stop would be the unsafe side).
LISTEN_ONLY_ALLOWED = frozenset({"stop", "disable"})


MAX_LISTEN_ONLY_SERVERS = 50


def _valid_scope(scope: object) -> bool:
    return isinstance(scope, str) and 0 < len(scope) <= 200 and scope.strip() == scope


@dataclass
class ListenOnlyState:
    """The listen-only switch of this program: one choice for every server and robot, off by default. While it is
    on the program shows the robots and their data and sends no command but STOP and the safe-mode disable."""

    enabled: bool = False
    #: Listen only for some servers only: their scopes ("host:port"), off by default. A server in the set is read-only
    #: even when the general switch is off; the general switch covers every server.
    servers: set[str] = field(default_factory=set)

    def applies(self, scope: str | None = None) -> bool:
        """Whether listen only holds for the server [scope]: the general switch, or that server in the set."""
        return self.enabled or (scope is not None and scope in self.servers)

    def blocks(self, command: str, scope: str | None = None) -> bool:
        return self.applies(scope) and command not in LISTEN_ONLY_ALLOWED

    def set(self, on: bool) -> None:
        self.enabled = bool(on)

    def set_server(self, scope: str, on: bool) -> None:
        if on and _valid_scope(scope):
            self.servers.add(scope)
        else:
            self.servers.discard(scope)

    def to_config(self) -> dict:
        return {"listenOnly": self.enabled, "listenOnlyServers": sorted(self.servers)}

    @classmethod
    def from_config(cls, config: object) -> "ListenOnlyState":
        # Only a real true switches it on: a damaged value leaves the program as it was before the option existed.
        state = cls(enabled=isinstance(config, dict) and config.get("listenOnly") is True)
        listed = config.get("listenOnlyServers") if isinstance(config, dict) else None
        if isinstance(listed, list):
            state.servers = {item for item in listed[:MAX_LISTEN_ONLY_SERVERS] if isinstance(item, str) and _valid_scope(item)}
        return state


#: The listen-only choice of this program, loaded from the configuration at start.
LISTEN_ONLY = ListenOnlyState()

_LISTEN_ONLY_SESSION = frozenset({"login", "refresh", "logout"})


def listen_only_allows(method: str, path: str, body: object = None) -> bool:
    """Whether a request may leave the program in listen-only mode: a read, STOP (the global one and a robot command that
    is stop or disable) and the sign-in, the renewal and the end of the session. Every other write to the server
    (settings, services, cameras, users, files) is refused. The path is read by its segments."""
    if method.upper() in ("GET", "HEAD"):
        return True
    parts = [p for p in path.split("?")[0].split("/") if p]
    if not parts or parts[0] != "api":
        return False
    rest = parts[1:]
    if len(rest) == 1 and (rest[0] in _LISTEN_ONLY_SESSION or rest[0] == "stop-all"):
        return True
    if len(rest) == 2 and rest == ["device", "login"]:
        return True
    if len(rest) == 3 and rest[0] == "robot" and rest[2] == "command":
        return isinstance(body, dict) and body.get("command") in LISTEN_ONLY_ALLOWED
    return False


# --- conditional writes (contract v2, block 2) ---------------------------------------------------------------
#
# The server gives every robot a revision (GET /api/robot/:id, and every answer of a command, a reservation or a
# release carries the new one). A write that sends it back as If-Match is refused with 412 when the robot changed
# in between, so this program never overwrites what someone else did to the robot without knowing it. The tracker
# keeps the last revision seen for each robot of one server and decides when it is sent:
#   - never when none is known (the first write learns it), when another write to the same robot is still on its
#     way (its answer is what makes the revision stale, not a change by someone else), or after this program
#     saved the whole settings tree (that save changes the robot too);
#   - never for STOP, which is never conditional;
#   - by the mode chosen in this program: off, standard (reservations, the table and the discrete commands; the
#     continuous ones - jog and speed - go unconditional) or strict (everything but STOP). The default is standard.

CONDITIONAL_MODES = ("off", "standard", "strict")
DEFAULT_CONDITIONAL_MODE = "standard"
#: Commands sent many times a second while a control is held: a revision can not follow them.
CONTINUOUS_COMMANDS = frozenset({"jog", "speed", "jogStep"})

_REVISION_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


def is_conditional(mode: str, command: str) -> bool:
    """Whether a command carries If-Match in a mode. Reservations are "claim" and "release". STOP and PAUSE never do (a playing robot changes at every step)."""
    if command in ("stop", "pause") or mode == "off":
        return False
    if mode == "strict":
        return True
    return command not in CONTINUOUS_COMMANDS


def revision_of(body: object) -> str | None:
    """The revision in the body of an answer (`revision`), or None."""
    value = body.get("revision") if isinstance(body, dict) else None
    return value if isinstance(value, str) and _REVISION_PATTERN.fullmatch(value) else None


def if_match_header(revision: str) -> str:
    """The value of the If-Match header for a revision (quoted, as an ETag is)."""
    return f'"{revision}"'


@dataclass
class ConditionalSetting:
    """The mode of this program, one for every server (kept in the configuration)."""

    mode: str = DEFAULT_CONDITIONAL_MODE

    def set(self, mode: str) -> None:
        if mode in CONDITIONAL_MODES:
            self.mode = mode

    def to_config(self) -> dict:
        return {"conditionalWrites": self.mode}

    @classmethod
    def from_config(cls, config: object) -> "ConditionalSetting":
        value = config.get("conditionalWrites") if isinstance(config, dict) else None
        return cls(value if value in CONDITIONAL_MODES else DEFAULT_CONDITIONAL_MODE)


#: The mode of this program, loaded from the configuration at start.
CONDITIONAL = ConditionalSetting()


@dataclass
class RevisionTicket:
    if_match: str | None
    seq: int


class RevisionTracker:
    """The last revision seen of each robot of one server. `begin` before a write, `finish` when it was answered."""

    def __init__(self, setting: ConditionalSetting | None = None) -> None:
        self._setting = setting if setting is not None else CONDITIONAL
        self._counter = 0
        self._known: dict[str, tuple[str, int]] = {}
        self._in_flight: dict[str, int] = {}

    def begin(self, robot_id: int | str, command: str) -> RevisionTicket:
        """The If-Match value for a write to a robot (None when none must be sent). Counts the write as on its way."""
        robot_id = str(robot_id)
        self._counter += 1
        seq = self._counter
        busy = self._in_flight.get(robot_id, 0) > 0
        self._in_flight[robot_id] = self._in_flight.get(robot_id, 0) + 1
        entry = self._known.get(robot_id)
        if not busy and entry is not None and is_conditional(self._setting.mode, command):
            return RevisionTicket(if_match_header(entry[0]), seq)
        return RevisionTicket(None, seq)

    def finish(self, robot_id: int | str, seq: int, revision: str | None) -> None:
        """The write was answered: keep the revision it carried (when it is the newest answer) and stop counting it."""
        robot_id = str(robot_id)
        left = self._in_flight.get(robot_id, 1) - 1
        if left <= 0:
            self._in_flight.pop(robot_id, None)
        else:
            self._in_flight[robot_id] = left
        if revision is None:
            # An answer without a revision (a refusal, an older server): what was known may be stale now.
            if left <= 0:
                self._known.pop(robot_id, None)
            return
        entry = self._known.get(robot_id)
        if entry is None or seq >= entry[1]:
            self._known[robot_id] = (revision, seq)

    def learn(self, robot_id: int | str, revision: str | None) -> None:
        """A revision learned some other way (the 412 answer, GET /api/robot/:id)."""
        robot_id = str(robot_id)
        if revision is None:
            self._known.pop(robot_id, None)
            return
        self._counter += 1
        self._known[robot_id] = (revision, self._counter)

    def forget(self, robot_id: int | str | None = None) -> None:
        """Forgets what was known (the whole tree was saved from this program)."""
        if robot_id is None:
            self._known.clear()
        else:
            self._known.pop(str(robot_id), None)

    def known(self, robot_id: int | str) -> str | None:
        entry = self._known.get(str(robot_id))
        return entry[0] if entry is not None else None


# --- the atomic move of the XY table (contract v2, block 3) ------------------------------------------------------
#
# The "table" command of the server moves the XY table of one robot in one request ({x, y, rz?, mode}) instead of
# one jog per axis: the server checks the whole move against the jog limits of the model and applies all of it or
# none of it. These helpers build and check that request here (the server checks again) and, for a server that
# predates the command, turn it into the jogs that did the same before.


def _finite(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value == value and value not in (float("inf"), float("-inf"))


def table_params(x: object, y: object, mode: str, rz: object = None) -> dict | None:
    """The parameters of a table move, or None when they are not numbers."""
    if not _finite(x) or not _finite(y) or (rz is not None and not _finite(rz)) or mode not in ("absolute", "relative"):
        return None
    params: dict = {"x": x, "y": y, "mode": mode}
    if rz is not None:
        params["rz"] = rz
    return params


def check_table(limits: SafetyLimits, model: object, params: dict | None, current: dict | None = None) -> JogCheck:
    """Whether a table move is inside the limits of the model before it is sent: every number of a relative move
    within the largest jog, every number of an absolute move (and the position a relative one ends in) within the
    largest absolute position."""
    max_amount, max_absolute = jog_limits_for(limits, model)
    params = params or {}
    relative = params.get("mode") == "relative"
    requested = [(axis, params.get(axis)) for axis in ("x", "y", "rz") if params.get(axis) is not None]
    limit = max_amount if relative else max_absolute
    for _axis, value in requested:
        if _finite(value) and abs(value) > limit:
            return JogCheck(False, limit, "amount" if relative else "absolute")
    if relative and current:
        for axis, value in requested:
            if _finite(value):
                base = current.get(axis)
                base = float(base) if _finite(base) else 0.0
                if abs(base + value) > max_absolute:
                    return JogCheck(False, max_absolute, "absolute")
    return JogCheck(True, limit, None)


def is_unknown_command(status: int, server_code: str | None, detail: str | None) -> bool:
    """An older server answers 400 "unknown command" to a command it does not have."""
    return status == 400 and server_code is None and "unknown command" in (detail or "").lower()


def table_as_jogs(params: dict) -> list[dict]:
    """The jogs that did the same on a server without the table command (one per axis that moves; no rotation)."""
    absolute = params.get("mode") != "relative"
    jogs: list[dict] = []
    for axis in ("x", "y"):
        amount = params.get(axis)
        if not _finite(amount):
            continue
        if not absolute and amount == 0:
            continue
        jog = {"axis": axis, "amount": amount, "target": "xytable"}
        if absolute:
            jog["absolute"] = True
        jogs.append(jog)
    return jogs


# --- the audit record (contract v2, block 4) -----------------------------------------------------------------------
#
# GET /api/audit (administrators only) gives the newest entries of an append-only log: every line carries the SHA-256
# of the line before it (`prev`) and its own (`hash`), so a line that is changed or removed later shows when the
# chain is checked. The server can check the whole record (?verify=1); this program can also check what it was
# given: every hash is computed again here and every line that follows its predecessor directly must name it.

AUDIT_TYPES = (
    "claim", "force-claim", "release", "force-release", "jog-arm", "safety-limits", "stop-all", "stop-all-release", "robot-enable",
    "robot-motion", "model-submit", "robot-disable", "bridge-command", "job-dispatcher-options", "job-dispatcher-reload", "push-device-registered", "push-device-removed", "remote-policy",
    "app-update", "assistant-tool-call", "atc-reset", "bridge-options", "connector-hub-gate-settings", "device-token-issued", "device-token-revoked", "droid-estop-switch",
    "fleet-update", "global-stop-signing-options", "hil-bridge-twin-pass", "human-confirmation", "ingest-scenario", "live-activity-registered", "live-activity-removed",
    "maintenance-run", "node-hold", "node-release", "operator-pin-reset", "ops-agent-proposal-decision", "orchestrator-options", "proposal-verify", "rate-limits-options",
    "read-only", "robot-command", "robot-motion-v2", "ros2-bridge-sros2", "self-update", "semantic-planner-settings", "server-restart", "service-identity-options",
    "settings-motion-held", "update-bundle", "update-guard",
)


@dataclass
class AuditEntry:
    seq: int
    ts: str
    type: str
    outcome: str
    username: str | None
    controller_id: str | None
    ip: str | None
    robot_id: int | None
    detail: dict | None
    prev: str
    hash: str
    # The line as the server sent it, without the hash: what the hash is the SHA-256 of.
    raw: dict = field(default_factory=dict)


@dataclass
class AuditRead:
    enabled: bool = True
    locked_off: bool = False
    entries: list[AuditEntry] = field(default_factory=list)
    # The verification of the server over the whole record ({"ok", "entries", "brokenAtSeq", "reason"}), if asked.
    verification: dict | None = None


def _parse_audit_entry(value: object) -> AuditEntry | None:
    if not isinstance(value, dict):
        return None
    seq, ts, kind, prev, digest = value.get("seq"), value.get("ts"), value.get("type"), value.get("prev"), value.get("hash")
    if isinstance(seq, bool) or not isinstance(seq, int) or not isinstance(ts, str) or not isinstance(kind, str):
        return None
    if not isinstance(prev, str) or not isinstance(digest, str):
        return None
    robot_id = value.get("robotId")
    outcome = value.get("outcome")
    return AuditEntry(
        seq=seq,
        ts=ts,
        type=kind,
        outcome=outcome if outcome in ("refused", "failed") else "ok",
        username=_text(value.get("username")),
        controller_id=_text(value.get("controllerId")),
        ip=_text(value.get("ip")),
        robot_id=int(robot_id) if isinstance(robot_id, (int, float)) and not isinstance(robot_id, bool) else None,
        detail=value["detail"] if isinstance(value.get("detail"), dict) else None,
        prev=prev,
        hash=digest,
        raw={k: v for k, v in value.items() if k != "hash"},
    )


def parse_audit(body: object) -> AuditRead:
    """The answer of GET /api/audit; lines that are not entries are dropped."""
    if not isinstance(body, dict):
        return AuditRead()
    listed = body.get("entries") if isinstance(body.get("entries"), list) else []
    entries = [entry for entry in (_parse_audit_entry(item) for item in listed) if entry is not None]
    verification = body.get("verification") if isinstance(body.get("verification"), dict) else None
    return AuditRead(
        enabled=body.get("enabled") is not False,
        locked_off=body.get("lockedOff") is True,
        entries=entries,
        verification=verification,
    )


@dataclass(frozen=True)
class ChainCheck:
    #: Every hash matched and every line that follows directly names its predecessor.
    ok: bool
    checked: int
    #: Links between neighbours that could be compared (a filter or a rotated file leaves gaps that can not).
    links: int
    gaps: int
    broken_at_seq: int | None = None
    reason: str | None = None  # "changed" | "link"


def hash_of_line(raw: dict) -> str:
    """The SHA-256 the server wrote for a line: of the line without `hash`, as compact JSON in the order it was written."""
    import hashlib

    return hashlib.sha256(_server_json(raw).encode("utf-8")).hexdigest()


def _server_number(value: float) -> str:
    """A number as the server (JavaScript) writes it: 0.00001 and not 1e-05, 1 and not 1.0, 1e-7 and not 1e-07."""
    import decimal

    if value != value or value in (float("inf"), float("-inf")):
        return "null"
    if value == 0:
        return "0"
    sign, digit_tuple, exponent = decimal.Decimal(repr(value)).as_tuple()
    digits = "".join(map(str, digit_tuple)).rstrip("0")
    point = len(digit_tuple) + exponent  # where the decimal point falls, counted from the first digit
    minus = "-" if sign else ""
    if len(digits) <= point <= 21:
        return minus + digits + "0" * (point - len(digits))
    if 0 < point <= 21:
        return f"{minus}{digits[:point]}.{digits[point:]}"
    if -6 < point <= 0:
        return f"{minus}0.{'0' * -point}{digits}"
    rest = f".{digits[1:]}" if len(digits) > 1 else ""
    return f"{minus}{digits[0]}{rest}e{point - 1:+d}"


def _server_json(value: object) -> str:
    import json

    if isinstance(value, float):
        return _server_number(value)
    if isinstance(value, dict):
        return "{" + ",".join(f"{json.dumps(str(k), ensure_ascii=False)}:{_server_json(v)}" for k, v in value.items()) + "}"
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(_server_json(v) for v in value) + "]"
    return json.dumps(value, ensure_ascii=False)


def check_chain(entries: list[AuditEntry]) -> ChainCheck:
    """Checks the hash of every line and the link between lines that are neighbours (sequence numbers one apart)."""
    links = 0
    gaps = 0
    for index, entry in enumerate(entries):
        if hash_of_line(entry.raw) != entry.hash:
            return ChainCheck(False, index, links, gaps, entry.seq, "changed")
        if index == 0:
            continue
        before = entries[index - 1]
        if entry.seq == before.seq + 1:
            links += 1
            if entry.prev != before.hash:
                return ChainCheck(False, index + 1, links, gaps, entry.seq, "link")
        else:
            gaps += 1
    return ChainCheck(True, len(entries), links, gaps)


def detail_line(detail: dict | None, maximum: int = 140, label=None) -> str:
    """A short line of the detail of an entry for the table: key=value pairs, bounded."""
    if not detail:
        return ""
    import json

    parts = [f"{label(k) if label else k}={json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v}" for k, v in detail.items()]
    joined = " ".join(parts)
    return joined if len(joined) <= maximum else joined[: maximum - 3] + "..."


def audit_query(limit: int | None = None, type: str | None = None, robot_id: int | None = None, verify: bool = False) -> str:
    """The query string of GET /api/audit for a filter (limit 1 to 1000)."""
    from urllib.parse import urlencode

    pairs: list[tuple[str, str]] = []
    if limit is not None:
        pairs.append(("limit", str(min(1000, max(1, int(limit))))))
    if type:
        pairs.append(("type", type))
    if robot_id is not None:
        pairs.append(("robotId", str(int(robot_id))))
    if verify:
        pairs.append(("verify", "1"))
    return "?" + urlencode(pairs) if pairs else ""
