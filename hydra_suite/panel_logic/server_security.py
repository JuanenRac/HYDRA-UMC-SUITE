# =============================================================================
# HYDRA-UMC SUITE - panel_logic/server_security.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The access options of the Server Admin screen (GET/PUT /api/admin/server-config), without any window toolkit:
# who may use the local AI relay, whether the host information asks for a sign-in, TLS and the Bluetooth LE
# service. Reading is tolerant: a server that predates the options answers without them and the screen shows
# no section; one that predates only the Bluetooth service shows the other three.
# =============================================================================
from __future__ import annotations

import re

from hydra_suite.i18n import _

SOURCES = ("env", "config", "default")
BLE_MODES = ("off", "state", "commands")
JWT_ALGORITHMS = ("HS256", "EdDSA")
MQTT_MODES = ("off", "state", "commands")

#: The language-file key of the label of each switch of the machine bridges (`bridge.option`), and of the words of a choice.
BRIDGE_OPTION_TEXT = {
    "droids.globalStop": "LBL_SECURITY_BRIDGES_OPT_DROIDS_GLOBAL_STOP",
    "droids.cutOnGlobalStop": "LBL_SECURITY_BRIDGES_OPT_DROIDS_CUT",
    "droids.confirmationRequired": "LBL_SECURITY_BRIDGES_OPT_DROIDS_CONFIRM",
    "droids.returnHomeAlways": "LBL_SECURITY_BRIDGES_OPT_DROIDS_HOME",
    "uav.missionUploadEnabled": "LBL_SECURITY_BRIDGES_OPT_UAV_MISSION",
    "uav.envelopeRequired": "LBL_SECURITY_BRIDGES_OPT_UAV_ENVELOPE",
    "uav.confirmationRequired": "LBL_SECURITY_BRIDGES_OPT_UAV_CONFIRM",
    "uav.chainInFlight": "LBL_SECURITY_BRIDGES_OPT_UAV_CHAIN",
    "uav.uploadGeofence": "LBL_SECURITY_BRIDGES_OPT_UAV_FENCE",
    "amr.publishState": "LBL_SECURITY_BRIDGES_OPT_AMR_STATE",
    "amr.publishOpcua": "LBL_SECURITY_BRIDGES_OPT_AMR_OPCUA",
    "amr.zoneInterlock": "LBL_SECURITY_BRIDGES_OPT_AMR_INTERLOCK",
    "amr.zoneUnknown": "LBL_SECURITY_BRIDGES_OPT_AMR_UNKNOWN",
    "openpnp.boardCode": "LBL_SECURITY_BRIDGES_OPT_OPENPNP_BOARD",
}
BRIDGE_CHOICE_TEXT = {
    "pause": "LBL_SECURITY_BRIDGES_CHOICE_PAUSE",
    "ignore": "LBL_SECURITY_BRIDGES_CHOICE_IGNORE",
    "off": "LBL_SECURITY_BRIDGES_CHOICE_OFF",
    "advisory": "LBL_SECURITY_BRIDGES_CHOICE_ADVISORY",
    "required": "LBL_SECURITY_BRIDGES_CHOICE_REQUIRED",
}


#: The six numbers of the request limiters per address, in the order of the screen, with the key of the label of each.
RATE_LIMIT_KEYS = {
    "loginMax": "LBL_SECURITY_RL_LOGIN_MAX",
    "loginWindowSeconds": "LBL_SECURITY_RL_LOGIN_WINDOW",
    "refreshMax": "LBL_SECURITY_RL_REFRESH_MAX",
    "apiMax": "LBL_SECURITY_RL_API_MAX",
    "sensitiveMax": "LBL_SECURITY_RL_SENSITIVE_MAX",
    "apiWindowSeconds": "LBL_SECURITY_RL_API_WINDOW",
}


def _source(value: object) -> str | None:
    return value if isinstance(value, str) and value in SOURCES else None


def _option(raw: object, kind: type | tuple[type, ...], allowed: tuple[str, ...] | None = None) -> dict | None:
    if not isinstance(raw, dict):
        return None
    value, source = raw.get("value"), _source(raw.get("source"))
    if source is None or isinstance(value, bool) != (kind is bool) or not isinstance(value, kind):
        return None
    if allowed is not None and value not in allowed:
        return None
    return {"value": value, "source": source}


def _bridge_scalar(value: object) -> bool:
    return isinstance(value, (bool, str))


def _bridge_signing(raw: object) -> list:
    """The state of the key that signs the settings of each bridge (never the key itself); empty for a server that predates it, and an entry that is damaged is left out."""
    if not isinstance(raw, dict):
        return []
    out = []
    for bridge, entry in raw.items():
        if not isinstance(entry, dict) or not isinstance(entry.get("keyFile"), str) or entry.get("key") not in ("present", "missing", "unusable"):
            continue
        last = entry.get("lastSignedAt")
        out.append({"bridge": bridge, "keyFile": entry["keyFile"], "key": entry["key"], "lastSignedAt": last if isinstance(last, str) else None})
    return out


def _bridges(raw: object, signing: object = None) -> dict | None:
    """The switches of the machine bridges as the server reports them; None for a server that predates them or reports one damaged."""
    if not isinstance(raw, dict) or raw.get("delivery") not in ("gateway_on", "gateway_off"):
        return None
    options = []
    for bridge, body in raw.items():
        if bridge == "delivery":
            continue
        if not isinstance(body, dict):
            return None
        for key, entry in body.items():
            if not isinstance(entry, dict):
                return None
            risky, choices = entry.get("risky"), entry.get("choices")
            if (
                not _bridge_scalar(entry.get("value")) or not _bridge_scalar(entry.get("default"))
                or entry.get("source") not in ("config", "default") or not isinstance(risky, list)
                or not all(_bridge_scalar(item) for item in risky) or not isinstance(entry.get("localName"), str)
            ):
                return None
            options.append({
                "id": f"{bridge}.{key}", "bridge": bridge, "key": key, "value": entry["value"], "source": entry["source"],
                "default": entry["default"], "risky": risky, "localName": entry["localName"],
                "choices": choices if isinstance(choices, list) and all(isinstance(c, str) for c in choices) else None,
            })
    return {"delivery": raw["delivery"], "options": options, "signing": _bridge_signing(signing)} if options else None


def _rate_limits(raw: object) -> dict | None:
    """The switch and the six numbers of the request limiters, each with where it comes from and its range; None when damaged."""
    if not isinstance(raw, dict):
        return None
    enabled = _option(raw.get("enabled"), bool)
    if enabled is None:
        return None
    numbers: dict = {}
    for key in RATE_LIMIT_KEYS:
        entry = raw.get(key)
        if not isinstance(entry, dict):
            return None
        value, low, high, source = entry.get("value"), entry.get("min"), entry.get("max"), _source(entry.get("source"))
        if source is None or any(isinstance(n, bool) or not isinstance(n, int) for n in (value, low, high)):
            return None
        numbers[key] = {"value": value, "min": low, "max": high, "source": source}
    return {"enabled": enabled, "numbers": numbers}


def _confidence_option(raw: object) -> dict | None:
    """A minimum confidence: a number from 0 to 1 (a switch is not a number) and where it comes from."""
    if not isinstance(raw, dict):
        return None
    value, source = raw.get("value"), _source(raw.get("source"))
    if source is None or isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
        return None
    return {"value": float(value), "source": source}


#: The four exposure options: view name -> (section, key) in the answer of the server.
EXPOSURE_FIELDS = {
    "cameraOpen": ("camera", "open"),
    "wsQueryToken": ("websocket", "allowQueryToken"),
    "logRedaction": ("logging", "redactSecrets"),
    "voiceSignature": ("voice", "requireSignature"),
}


def _exposure(body: dict) -> dict | None:
    """The four exposure options (open camera pictures, a token in the WebSocket address, blanking of secrets in the log,
    signature of a spoken confirmation); None unless the server offers all four, so a half-known set is never shown."""
    found = {}
    for name, (section, key) in EXPOSURE_FIELDS.items():
        raw = body.get(section)
        option = _option(raw.get(key), bool) if isinstance(raw, dict) else None
        if option is None:
            return None
        found[name] = option
    return found


#: The two installation options: view name -> (section, key) in the answer of the server.
INSTALL_FIELDS = {
    "cameraCredentialsViaEnv": ("camera", "credentialsViaEnv"),
    "newInstallTls": ("install", "newInstallTls"),
}


#: What came of the last request to the job dispatcher to read its file again. "none": nothing asked yet (no chip).
RELOAD_STATES: tuple[str, ...] = ("none", "pending", "applied", "failed", "not_configured")


def parse_dispatcher_reload(raw: object) -> str:
    """The state the server reports, or "none" when it predates the field or sends something unknown."""
    return raw if isinstance(raw, str) and raw in RELOAD_STATES else "none"


#: What the server may do with the stop of a robot it has not heard from: leave it unacknowledged, or acknowledge it from its own state.
SILENT_ROBOT_CHOICES = ("withhold", "server-state")


def _orchestrator(raw: object) -> dict | None:
    """The global stop retry of the orchestrator; None for a server that predates it or answers something else."""
    if not isinstance(raw, dict):
        return None
    retry = _option(raw.get("retryServer"), bool)
    return None if retry is None else {"retry": retry, "editable": raw.get("editable") is True}


def not_applied(patch: dict, state: dict) -> list[str]:
    """The options of `patch` ("section.option") whose value in the state the server answered with is not the one asked for.
    An option that state does not report cannot be compared and is not listed."""
    missing = []
    for section, wanted in patch.items():
        saved = state.get(section)
        if not isinstance(wanted, dict) or not isinstance(saved, dict):
            continue
        for key, value in wanted.items():
            if section == "orchestrator" and key == "retryServer":
                current = saved.get("retry")
            elif section == "ingest":
                entry = saved.get("keysFile") if key == "proposalKeysFile" else saved.get("switches", {}).get(key)
                current = entry.get("value") if isinstance(entry, dict) else None
            else:
                entry = saved.get(key)
                current = entry.get("value") if isinstance(entry, dict) else None
            if isinstance(value, (bool, int, str)) and current is not None and current != value:
                missing.append(f"{section}.{key}")
    return missing


def orchestrator_patch(retry: bool) -> dict:
    """The request body for the global stop retry of the orchestrator (on by default; the orchestrator reads it when it starts)."""
    return {"orchestrator": {"retryServer": bool(retry)}}


def orchestrator_needs_confirmation(current: bool, new: bool) -> bool:
    """Switching the retry off leaves a stop the server did not confirm unasked: ask first."""
    return bool(current) and not new


def _job_dispatcher(raw: object) -> dict | None:
    """The options of the job dispatcher in the answer of the server; None for a server that predates them or answers nonsense."""
    if not isinstance(raw, dict):
        return None
    relay, replan = raw.get("stopRelay"), raw.get("replan")
    if not isinstance(relay, dict) or not isinstance(replan, dict):
        return None
    enabled = _option(relay.get("enabled"), bool)
    allow = _option(replan.get("allowUnconfirmed"), bool)
    timeout = _option(replan.get("stopAckTimeoutSeconds"), (int, float))
    if enabled is None or allow is None or timeout is None:
        return None
    robot_map: dict[str, int] = {}
    raw_map = relay.get("robotMap")
    if isinstance(raw_map, dict):
        for dispatcher_id, number in raw_map.items():
            if isinstance(dispatcher_id, str) and isinstance(number, int) and not isinstance(number, bool):
                robot_map[dispatcher_id] = number
    silent = _option(relay.get("silentRobot"), str, SILENT_ROBOT_CHOICES)
    executor = None
    raw_executor = raw.get("executor")
    if isinstance(raw_executor, dict):
        exec_enabled, exec_live = _option(raw_executor.get("enabled"), bool), _option(raw_executor.get("live"), bool)
        if exec_enabled is not None and exec_live is not None:
            executor = {"enabled": exec_enabled, "live": exec_live, "appliesOnRestart": raw_executor.get("appliesOnRestart") is True}
    return {
        "relay": enabled,
        "robotMap": robot_map,
        "executor": executor,
        "silent": silent,
        "relayAppliesOnRestart": relay.get("appliesOnRestart") is True,
        "allow": allow,
        "timeout": timeout,
        "editable": replan.get("editable") is True,
        "reload": parse_dispatcher_reload(replan.get("reload")),
    }


def _install(body: dict) -> dict | None:
    """The two installation options (the password of an IP camera handed over through the environment, TLS switched on by a new
    installation); None unless the server offers both, so a half-known set is never shown."""
    found = {}
    for name, (section, key) in INSTALL_FIELDS.items():
        raw = body.get(section)
        option = _option(raw.get(key), bool) if isinstance(raw, dict) else None
        if option is None:
            return None
        found[name] = option
    return found


def parse_state(body: object) -> dict | None:
    """The options in a GET/PUT answer; None for a server that predates them or answers nonsense."""
    if not isinstance(body, dict):
        return None
    ai = _option(body.get("aiAccess"), str, ("open", "admin"))
    info = _option(body.get("infoAuth"), bool)
    tls = body.get("tls")
    if ai is None or info is None or not isinstance(tls, dict):
        return None
    tls_source = _source(tls.get("source"))
    if tls_source is None or not isinstance(tls.get("enabled"), bool):
        return None
    state = {
        "ai": ai,
        "info": info,
        "tls": {
            "enabled": tls["enabled"],
            "source": tls_source,
            "certPath": tls.get("certPath") if isinstance(tls.get("certPath"), str) else "",
            "keyPath": tls.get("keyPath") if isinstance(tls.get("keyPath"), str) else "",
            "fingerprint": tls.get("fingerprint256") if isinstance(tls.get("fingerprint256"), str) else None,
            "active": tls.get("active") is True,
            "appliesOnRestart": tls.get("appliesOnRestart") is True,
        },
        "ble": None,
        "mqtt": None,
        "voice": None,
        "robots": None,
        "auth": None,
        "health": None,
        "ecosystemHealth": None,
        "nodeHealth": None,
        "twinRelay": None,
        "trustedNetworks": None,
        "rul": None,
        "safety": None,
        "jobDispatcher": None,
        "orchestrator": None,
        "production": None,
        "ingest": None,
        "connections": None,
        "exposure": None,
        "install": None,
        "mavlink": None,
        "bridges": _bridges(body.get("bridges"), body.get("bridgeSigning")),
    }
    ble = body.get("ble")
    if isinstance(ble, dict):
        mode = _option(ble.get("mode"), str, BLE_MODES)
        encryption = _option(ble.get("requireEncryption"), bool)
        if mode is not None and encryption is not None:
            active = ble.get("activeMode")
            state["ble"] = {
                "mode": mode,
                "encryption": encryption,
                "activeMode": active if active in BLE_MODES else "off",
                "appliesOnRestart": ble.get("appliesOnRestart") is True,
            }
    mqtt = body.get("mqtt")
    if isinstance(mqtt, dict):
        mode = _option(mqtt.get("mode"), str, MQTT_MODES)
        if mode is not None:
            active = mqtt.get("activeMode")

            def text(key: str) -> str:
                return mqtt[key] if isinstance(mqtt.get(key), str) else ""

            state["mqtt"] = {
                "mode": mode,
                "url": text("url"),
                "prefix": text("prefix"),
                "username": text("username"),
                "commandUser": text("commandUser"),
                "activeMode": active if active in MQTT_MODES else "off",
                "appliesOnRestart": mqtt.get("appliesOnRestart") is True,
            }
    voice = body.get("voice")
    if isinstance(voice, dict):
        heard = _option(voice.get("includeHeardText"), bool)
        confidence = _confidence_option(voice.get("minConfidence"))
        if heard is not None and confidence is not None:
            state["voice"] = {"heard": heard, "confidence": confidence}
    robots = body.get("robots")
    if isinstance(robots, dict):
        allow = _option(robots.get("allowEnable"), bool)
        if allow is not None:
            state["robots"] = {"allowEnable": allow}
    auth = body.get("auth")
    if isinstance(auth, dict):
        algorithm = _option(auth.get("jwtAlgorithm"), str, JWT_ALGORITHMS)
        accept = _option(auth.get("acceptHs256"), bool)
        if algorithm is not None and accept is not None:
            state["auth"] = {"jwtAlgorithm": algorithm, "acceptHs256": accept}
    health = body.get("health")
    if isinstance(health, dict):
        opened = _option(health.get("open"), bool)
        if opened is not None:
            state["health"] = {"open": opened}
    ecosystem_health = body.get("ecosystemHealth")
    if isinstance(ecosystem_health, dict):
        enabled = _option(ecosystem_health.get("enabled"), bool)
        if enabled is not None:
            state["ecosystemHealth"] = {"enabled": enabled}
    node_health = body.get("nodeHealth")
    if isinstance(node_health, dict):
        node_enabled = _option(node_health.get("enabled"), bool)
        if node_enabled is not None:
            state["nodeHealth"] = {"enabled": node_enabled}
    twin_relay = body.get("twinRelay")
    if isinstance(twin_relay, dict):
        relay_enabled = _option(twin_relay.get("enabled"), bool)
        if relay_enabled is not None:
            state["twinRelay"] = {"enabled": relay_enabled}
    trusted = body.get("trustedNetworks")
    if isinstance(trusted, dict):
        trusted_enabled = _option(trusted.get("enabled"), bool)
        if trusted_enabled is not None:
            state["trustedNetworks"] = {"enabled": trusted_enabled}
    rul = body.get("rul")
    if isinstance(rul, dict):
        rul_enabled = _option(rul.get("enabled"), bool)
        if rul_enabled is not None:
            state["rul"] = {"enabled": rul_enabled}
    safety = body.get("safety")
    if isinstance(safety, dict):
        publish = _option(safety.get("publishGlobalStop"), bool)
        if publish is not None:
            state["safety"] = {"publishGlobalStop": publish}
            # absent on a server that predates them: shown only when the server reports them
            latch = _option(safety.get("latchGlobalStop"), bool)
            if latch is not None:
                state["safety"]["latchGlobalStop"] = latch
            fram_erase = _option(safety.get("framErase"), bool)
            if fram_erase is not None:
                state["safety"]["framErase"] = fram_erase
            watch = _option(safety.get("estopWatchMs"), int)
            if watch is not None and valid_estop_watch_ms(watch["value"]):
                state["safety"]["estopWatchMs"] = watch
            signing = safety.get("globalStopSigning")
            checked = _option(signing, bool)
            if checked is not None:
                state["safety"]["globalStopSigning"] = {**checked, "keyStored": signing.get("keyStored") is True, "external": signing.get("external") is True}
    state["orchestrator"] = _orchestrator(body.get("orchestrator"))
    job_dispatcher = _job_dispatcher(body.get("jobDispatcher"))
    if job_dispatcher is not None:
        state["jobDispatcher"] = job_dispatcher
    production = body.get("production")
    if isinstance(production, dict):
        level = _option(production.get("rdpLevel"), int)
        if level is not None and level["value"] in (0, 1):
            state["production"] = {"rdpLevel": level}
            asymmetric = _option(production.get("requireAsymmetricSignature"), bool)
            if asymmetric is not None:
                state["production"]["requireAsymmetricSignature"] = asymmetric
    connections = body.get("connections")
    if isinstance(connections, dict):
        record = _option(connections.get("recordAddress"), bool)
        if record is not None:
            state["connections"] = {"recordAddress": record}
    rate_limits = _rate_limits(body.get("rateLimits"))
    if rate_limits is not None:
        state["rateLimits"] = rate_limits
    exposure = _exposure(body)
    if exposure is not None:
        state["exposure"] = exposure
    install = _install(body)
    if install is not None:
        state["install"] = install
    ingest = _ingest(body.get("ingest"))
    if ingest is not None:
        state["ingest"] = ingest
    mavlink = body.get("mavlink")
    if isinstance(mavlink, dict):
        key = _option(mavlink.get("signingKeyFile"), str)
        unsigned = _option(mavlink.get("signingAllowUnsigned"), bool)
        if key is not None and unsigned is not None:
            state["mavlink"] = {"key": key, "unsigned": unsigned, "appliesOnRestart": mavlink.get("appliesOnRestart") is True}
    return state


def is_locked(source: str) -> bool:
    """A value fixed by the environment of the server cannot be changed from the screen."""
    return source == "env"


#: What the services hand to the server, one switch each (all off by default); the order is the order of the screen.
INGEST_KEYS = ("faultFeed", "scenario", "developerNode", "anomalyFeed", "anomalyVoiceRelay", "voiceChain", "proposalVerify")
_INGEST_FILE_CHARS = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-")


def valid_keys_file_name(name: str) -> bool:
    """The same rule as the server: empty, or a plain file name (letters, digits, dot, dash, underscore; at most 64; not starting with a dot or a dash)."""
    if name == "":
        return True
    return 0 < len(name) <= 64 and name[0].isalnum() and name.isascii() and all(c in _INGEST_FILE_CHARS for c in name) and ".." not in name


def _ingest(raw: object) -> dict | None:
    """The ingest block of the answer; None when it does not have the shape (a server that predates it)."""
    if not isinstance(raw, dict):
        return None
    switches = {}
    for key in INGEST_KEYS:
        option = _option(raw.get(key), bool)
        if option is None:
            return None
        switches[key] = option
    keys_file = _option(raw.get("proposalKeysFile"), str)
    if keys_file is None:
        return None
    return {"switches": switches, "keysFile": keys_file, "appliesOnRestart": raw.get("appliesOnRestart") is True}


def ingest_changes(state: dict, wanted: object, keys_file: object = None) -> dict:
    """What differs from the saved state: {"switches": {key: bool}, "keysFile": str | absent}. A switch fixed by the environment is never listed."""
    ingest = state["ingest"]
    changes: dict = {"switches": {}}
    if isinstance(wanted, dict):
        for key in INGEST_KEYS:
            value = wanted.get(key)
            if isinstance(value, bool) and value != ingest["switches"][key]["value"] and not is_locked(ingest["switches"][key]["source"]):
                changes["switches"][key] = value
    if isinstance(keys_file, str) and keys_file != ingest["keysFile"]["value"] and not is_locked(ingest["keysFile"]["source"]):
        changes["keysFile"] = keys_file
    return changes


def ingest_needs_confirmation(state: dict, wanted: object, keys_file: object = None) -> bool:
    """Turning a switch on, or choosing another keys file, asks first. Turning one off, or removing the file, never asks."""
    changes = ingest_changes(state, wanted, keys_file)
    return any(changes["switches"].values()) or bool(changes.get("keysFile"))


def ingest_patch(state: dict, wanted: object, keys_file: object = None) -> dict | None:
    """The request body with only what changes (and confirm: true when it needs it); None when nothing changes or the file name is not acceptable."""
    changes = ingest_changes(state, wanted, keys_file)
    if "keysFile" in changes and not valid_keys_file_name(changes["keysFile"]):
        return None
    body: dict = dict(changes["switches"])
    if "keysFile" in changes:
        body["proposalKeysFile"] = changes["keysFile"]
    if not body:
        return None
    if ingest_needs_confirmation(state, wanted, keys_file):
        body["confirm"] = True
    return {"ingest": body}


def tls_needs_confirmation(current: bool, new: bool) -> bool:
    """Switching TLS off sends the session token and the passwords in the clear: ask first. Switching it on never asks."""
    return bool(current) and not new


def trusted_networks_needs_confirmation(current: bool, new: bool) -> bool:
    """Switching off the restriction to the house network and the VPN opens the administration to every address: ask first. Switching it on never asks."""
    return bool(current) and not new


def info_auth_needs_confirmation(current: bool, new: bool) -> bool:
    """Turning the sign-in requirement of the host information off asks first."""
    return current and not new


def ble_needs_confirmation(mode: str, require_encryption: bool) -> bool:
    """Commands over Bluetooth carry the access token of the account in each one: allowing them over a link that
    is not encrypted asks first."""
    return mode == "commands" and not require_encryption


def mqtt_needs_confirmation(current: str, new: str) -> bool:
    """Carrying out the commands that arrive on the broker asks first."""
    return new == "commands" and current != "commands"


def mqtt_patch(mode: str, url: str, prefix: str, username: str, command_user: str) -> dict | None:
    """The request body for the MQTT bridge; None when the mode is unknown, the address is not a broker address or commands
    are asked for without the account that carries them out. The passwords are never part of it: the server reads them from its environment."""
    address = url.strip()
    if mode not in MQTT_MODES:
        return None
    if address and not re.fullmatch(r"(?i)(mqtts?|wss?)://\S+", address):
        return None
    if mode == "commands" and not command_user.strip():
        return None
    return {"mqtt": {"mode": mode, "url": address, "prefix": prefix.strip(), "username": username.strip(), "commandUser": command_user.strip()}}


def parse_confidence(text: str) -> float | None:
    """What was typed as a confidence: a number from 0 to 1 (a comma counts as the decimal point); None otherwise."""
    cleaned = text.strip().replace(",", ".")
    if not re.fullmatch(r"\d*\.?\d+|\d+\.", cleaned):
        return None
    value = float(cleaned)
    return value if 0 <= value <= 1 else None


def voice_patch(include_heard_text: bool, min_confidence: str) -> dict | None:
    """The request body for the voice options; None when the confidence is not a number from 0 to 1 (empty is not 0)."""
    value = parse_confidence(min_confidence)
    if value is None:
        return None
    return {"voice": {"includeHeardText": bool(include_heard_text), "minConfidence": value}}


def voice_needs_confirmation(current_heard: bool, current_confidence: float, patch: dict) -> bool:
    """Showing what was said, or switching the confidence check off, lowers the protection of the voice commands: ask first."""
    new = patch["voice"]
    return (not current_heard and new["includeHeardText"]) or (current_confidence > 0 and new["minConfidence"] == 0)


def robots_patch(allow_enable: bool) -> dict:
    """The request body for the option that lets a client bring a robot in safe mode back (off by default)."""
    return {"robots": {"allowEnable": bool(allow_enable)}}


def auth_patch(algorithm: str | None = None, accept_hs256: bool | None = None) -> dict | None:
    """The request body for how the sign-in tokens are signed (HS256 by default) and whether HS256 tokens are still accepted while
    EdDSA is in use (yes by default). Only what is given is sent; None when the algorithm is not one the server offers."""
    if algorithm is not None and algorithm not in JWT_ALGORITHMS:
        return None
    auth: dict = {}
    if algorithm is not None:
        auth["jwtAlgorithm"] = algorithm
    if accept_hs256 is not None:
        auth["acceptHs256"] = bool(accept_hs256)
    return {"auth": auth}


def auth_needs_confirmation(current_accept: bool, new_accept: bool) -> bool:
    """Refusing HS256 tokens signs out every session that still holds one: ask first. Accepting them again never asks."""
    return bool(current_accept) and not new_accept


def health_patch(open_: bool) -> dict:
    """The request body for the option that lets anyone on the network read GET /health without signing in (off by default)."""
    return {"health": {"open": bool(open_)}}


def health_needs_confirmation(current_open: bool, new_open: bool) -> bool:
    """Opening the health route to clients that are not signed in widens what the network can read: ask first. Closing it never asks."""
    return (not current_open) and bool(new_open)


def rul_patch(enabled: bool) -> dict:
    """The request body for the option that lets operators ask the anomaly detector for a remaining-useful-life estimate through the
    relay (off by default: only an administrator may then). Turning it on never asks: only that one request is opened, with a limit on its
    size and time, and every other write to the detector stays for administrators."""
    return {"rul": {"enabled": bool(enabled)}}


def trusted_networks_patch(enabled: bool) -> dict:
    """The request body for the option that refuses to administer the server from outside the house network and the VPN (off by default).
    The ranges, the policy for the outside and the second-factor rule are edited in the configuration file of the server, not here."""
    return {"trustedNetworks": {"enabled": bool(enabled)}}


def node_health_patch(enabled: bool) -> dict:
    """The request body for the option that lets operators and administrators read GET /api/ecosystem/node-health (off by default). Turning it on never asks:
    the route is read only and sends nothing to the boards."""
    return {"nodeHealth": {"enabled": bool(enabled)}}


def ecosystem_health_patch(enabled: bool) -> dict:
    """The request body for the option that lets operators and administrators read GET /api/ecosystem/health (off by default). Turning
    it on never asks: the route is read only and shows no port, address or unit to anyone but an administrator."""
    return {"ecosystemHealth": {"enabled": bool(enabled)}}


def twin_relay_patch(enabled: bool) -> dict:
    """The request body for the option that lets the panels follow the live state of the twin through the server (off by default).
    Turning it on never asks: nothing a panel sends reaches the twin."""
    return {"twinRelay": {"enabled": bool(enabled)}}


MAX_STOP_ACK_TIMEOUT_SECONDS = 86400
_DISPATCHER_ROBOT_ID = re.compile(r"[A-Za-z0-9._:-]{1,64}")


def robot_map_text(robot_map: dict) -> str:
    """The robot map as text, one `id = number` per line, in the order of the ids."""
    return "\n".join(f"{dispatcher_id} = {robot_map[dispatcher_id]}" for dispatcher_id in sorted(robot_map))


def parse_robot_map_text(text: str) -> dict | None:
    """The text back to a map; None when a line is not `id = number`, an id is not valid, a number is not a whole number of 0 or more or an id repeats."""
    result: dict[str, int] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = re.fullmatch(r"([^=\s]+)\s*=\s*(\d+)", line)
        if match is None or _DISPATCHER_ROBOT_ID.fullmatch(match.group(1)) is None or match.group(1) in result:
            return None
        result[match.group(1)] = int(match.group(2))
    return result if len(result) <= 1000 else None


def parse_timeout(text: str) -> float | None:
    """What was typed as the wait for the confirmed stop: a number greater than 0 and at most 86400 (a comma counts as the decimal point); None otherwise."""
    cleaned = text.strip().replace(",", ".")
    if not re.fullmatch(r"\d*\.?\d+|\d+\.", cleaned):
        return None
    value = float(cleaned)
    return value if 0 < value <= MAX_STOP_ACK_TIMEOUT_SECONDS else None


def job_dispatcher_patch(relay_enabled: bool, map_text: str, replan_editable: bool, allow_unconfirmed: bool, timeout_text: str, *, executor_enabled: bool | None = None, executor_live: bool | None = None, silent_robot: str | None = None) -> dict | None:
    """The request body for the job dispatcher options; None when the robot map or the wait is not valid. The replanning part is left out when the server cannot write the file of the dispatcher."""
    robot_map = parse_robot_map_text(map_text)
    if robot_map is None:
        return None
    body: dict = {"stopRelay": {"enabled": bool(relay_enabled), "robotMap": robot_map}}
    if silent_robot is not None:
        # only sent when the server offers the choice, and only a value it knows
        if silent_robot not in SILENT_ROBOT_CHOICES:
            return None
        body["stopRelay"]["silentRobot"] = silent_robot
    if executor_enabled is not None or executor_live is not None:
        # only the switches that are not locked by the environment; `live` false is the dry run
        body["executor"] = {}
        if executor_enabled is not None:
            body["executor"]["enabled"] = bool(executor_enabled)
        if executor_live is not None:
            body["executor"]["live"] = bool(executor_live)
    if replan_editable:
        seconds = parse_timeout(timeout_text)
        if seconds is None:
            return None
        body["replan"] = {"allowUnconfirmed": bool(allow_unconfirmed), "stopAckTimeoutSeconds": seconds}
    return {"jobDispatcher": body}


def job_dispatcher_needs_confirmation(current: dict, patch: dict) -> bool:
    """Switching the delivery on, or letting a job go to another robot without a confirmed stop, asks first."""
    new = patch["jobDispatcher"]
    relay_on = not current["relay"]["value"] and new["stopRelay"]["enabled"]
    unconfirmed = "replan" in new and not current["allow"]["value"] and new["replan"]["allowUnconfirmed"]
    return bool(relay_on or unconfirmed or job_executor_goes_live(current, patch))


def job_executor_goes_live(current: dict, patch: dict) -> bool:
    """Letting the executor of the assigned jobs move the robots by itself (it was off or a dry run) asks first, with its own words."""
    executor = patch["jobDispatcher"].get("executor")
    was_live = bool(current["executor"]["live"]["value"]) if current.get("executor") else False
    return bool(executor and executor.get("live") is True and not was_live)


def valid_estop_watch_ms(value: object) -> bool:
    """0 (the watch is off) or a whole number of milliseconds from 500 to 60000: what the server accepts for the interval of the emergency stop watch."""
    return isinstance(value, int) and not isinstance(value, bool) and (value == 0 or 500 <= value <= 60000)


def parse_estop_watch_text(text: str) -> int | None:
    """The interval typed in the box as a number the server accepts ("" is 0, the watch off), or None when the text is not one."""
    trimmed = (text or "").strip()
    if trimmed == "":
        return 0
    if not (trimmed.isascii() and trimmed.isdigit()):
        return None
    value = int(trimmed)
    return value if valid_estop_watch_ms(value) else None


def safety_patch(publish_global_stop: bool | None, fram_erase: bool | None = None, estop_watch_ms: int | None = None, latch_global_stop: bool | None = None) -> dict:
    """The request body for the options of the safety block: the announcement of a global stop on the MQTT bridge (off by default; announcing a stop never
    asks) and, only when given, the F-RAM erase of the kinematic brain (off by default; turning it on carries the confirmation the server asks for) and the
    interval of the emergency stop watch, and the latch of the global stop (on by default in the server: while the stop is on the server refuses every command that moves a
    robot; stop and disable still work). None leaves the announcement out: a server that has it fixed by its environment refuses a request that names it."""
    safety: dict = {}
    if publish_global_stop is not None:
        safety["publishGlobalStop"] = bool(publish_global_stop)
    if fram_erase is not None:
        safety["framErase"] = bool(fram_erase)
        if fram_erase:
            safety["confirm"] = True
    if estop_watch_ms is not None:
        safety["estopWatchMs"] = int(estop_watch_ms)
    if latch_global_stop is not None:
        safety["latchGlobalStop"] = bool(latch_global_stop)
    return {"safety": safety}


def valid_stop_key(text: str) -> bool:
    """What the server accepts as the key of the signed release: 32 to 256 printable ASCII characters without spaces."""
    return re.fullmatch(r"[\x21-\x7e]{32,256}", text) is not None


def stop_signing_patch(current: dict, sign: bool, key_text: str) -> dict | None:
    """The request for the switch of the signed release and, when one was typed, the new key. None when there is nothing to send or the server would refuse
    it: a typed key that is not a key, the switch on without any key, or a key file of the server that decides."""
    if current["external"] or (key_text and not valid_stop_key(key_text)) or (sign and not key_text and not current["keyStored"]):
        return None
    safety: dict = {}
    if key_text:
        safety["globalStopKey"] = key_text
    if bool(sign) != current["value"]:
        safety["signGlobalStop"] = bool(sign)
    return {"safety": safety} if safety else None


def remove_stop_key_patch() -> dict:
    """Removing the stored key turns the switch off with it."""
    return {"safety": {"signGlobalStop": False, "globalStopKey": None}}


def fram_erase_needs_confirmation(current: bool, new: bool) -> bool:
    """Offering the erase of the F-RAM asks first; switching it off never does."""
    return bool(new) and not current


def production_patch(on: bool) -> dict:
    """The request body for the read-out protection level of a production flash: 1 turns it on, 0 off (the default; level 2 is permanent and never offered)."""
    return {"production": {"rdpLevel": 1 if on else 0}}


def asymmetric_signature_patch(on: bool) -> dict:
    """The request body of the switch that makes a firmware flash require the Ed25519 signature of its image (off by default; turning it on never asks, it only refuses more)."""
    return {"production": {"requireAsymmetricSignature": bool(on)}}


def production_needs_confirmation(current: bool, new: bool) -> bool:
    """Turning the protection on is the change only a full erase of the chip undoes: ask first. Turning it off never asks."""
    return (not current) and bool(new)


def connections_patch(record_address: bool) -> dict:
    """The request body for the option that keeps the address and user agent of each client in the history of connections (off by default)."""
    return {"connections": {"recordAddress": bool(record_address)}}


def connections_needs_confirmation(current: bool, new: bool) -> bool:
    """Keeping the address of the clients stores personal data: ask first. Turning it off never asks."""
    return (not current) and bool(new)


def exposure_patch(current: dict, new: dict) -> dict | None:
    """The request body for the exposure options: only what changed (an option fixed by the server environment must not be sent
    again); None when nothing changed or a value is missing."""
    body: dict = {}
    for name, (section, key) in EXPOSURE_FIELDS.items():
        if name not in current or name not in new:
            return None
        if bool(current[name]) != bool(new[name]):
            body.setdefault(section, {})[key] = bool(new[name])
    return body or None


def exposure_needs_confirmation(current: dict, new: dict) -> bool:
    """Opening the camera pictures, accepting a token in the WebSocket address, writing secrets in the log or dropping the signature
    of a spoken confirmation lowers the protection: ask first. The other direction never asks."""
    return bool(
        (not current["cameraOpen"] and new["cameraOpen"])
        or (not current["wsQueryToken"] and new["wsQueryToken"])
        or (current["logRedaction"] and not new["logRedaction"])
        or (current["voiceSignature"] and not new["voiceSignature"])
    )


def install_patch(current: dict, new: dict) -> dict | None:
    """The request body for the installation options: only what changed (an option fixed by the server environment must not be sent
    again); None when nothing changed or a value is missing."""
    body: dict = {}
    for name, (section, key) in INSTALL_FIELDS.items():
        if name not in current or name not in new:
            return None
        if bool(current[name]) != bool(new[name]):
            body.setdefault(section, {})[key] = bool(new[name])
    return body or None


def install_needs_confirmation(current: dict, new: dict) -> bool:
    """Putting a camera password on a command line, or taking TLS away from a new installation, lowers the protection: ask first.
    The other direction never asks."""
    return bool((current["cameraCredentialsViaEnv"] and not new["cameraCredentialsViaEnv"]) or (current["newInstallTls"] and not new["newInstallTls"]))


def robots_needs_confirmation(current_allow: bool, new_allow: bool) -> bool:
    """Allowing a client to enable a robot lowers the protection of safe mode: ask first. Turning it off never asks."""
    return not current_allow and bool(new_allow)


def mavlink_patch(signing_key_file: str, allow_unsigned: bool) -> dict:
    """The request body for the MAVLink signing options: only the path of the key file travels, never the key."""
    return {"mavlink": {"signingKeyFile": signing_key_file.strip(), "signingAllowUnsigned": bool(allow_unsigned)}}


def mavlink_needs_confirmation(current_signing: bool, current_unsigned: bool, patch: dict) -> bool:
    """Switching signing off, or accepting unsigned messages while it is on, leaves the link to the vehicle open: ask first."""
    new = patch["mavlink"]
    signing = new["signingKeyFile"] != ""
    return (current_signing and not signing) or (signing and new["signingAllowUnsigned"] and not current_unsigned)


def tls_patch(enabled: bool, cert_path: str, key_path: str) -> dict | None:
    cert, key = cert_path.strip(), key_path.strip()
    if enabled and (not cert or not key):
        return None
    return {"tls": {"enabled": enabled, "certPath": cert, "keyPath": key}}


def ble_patch(mode: str, require_encryption: bool) -> dict | None:
    if mode not in BLE_MODES:
        return None
    return {"ble": {"mode": mode, "requireEncryption": bool(require_encryption)}}


def known_warning(warnings: object) -> str:
    """The sentences for every warning of a PUT answer that this screen knows, one per line ("" when there is none)."""
    if not isinstance(warnings, list):
        return ""
    sentences: list[str] = []
    if "global_stop_key_stored" in warnings:
        sentences.append(_("SECURITY_STOPSIGN_KEY_WARNING"))
    if "global_stop_signed" in warnings:
        sentences.append(_("SECURITY_STOPSIGN_ON_WARNING"))
    if "global_stop_unsigned" in warnings:
        sentences.append(_("SECURITY_STOPSIGN_OFF_WARNING"))
    if "info_auth_off" in warnings:
        sentences.append(_("SECURITY_INFO_OFF_WARNING"))
    if "ble_commands_unencrypted" in warnings:
        sentences.append(_("SECURITY_BLE_UNENCRYPTED_WARNING"))
    if "mqtt_commands_on" in warnings:
        sentences.append(_("SECURITY_MQTT_COMMANDS_WARNING"))
    if "voice_heard_text_on" in warnings:
        sentences.append(_("SECURITY_VOICE_HEARD_WARNING"))
    if "voice_confidence_off" in warnings:
        sentences.append(_("SECURITY_VOICE_CONFIDENCE_WARNING"))
    if "robot_enable_allowed" in warnings:
        sentences.append(_("SECURITY_ROBOTS_WARNING"))
    if "health_open" in warnings:
        sentences.append(_("SECURITY_HEALTH_WARNING"))
    if "jwt_eddsa_on" in warnings:
        sentences.append(_("SECURITY_AUTH_EDDSA_WARNING"))
    if "jwt_hs256_refused" in warnings:
        sentences.append(_("SECURITY_AUTH_HS256_REFUSED_WARNING"))
    if "trusted_networks_on" in warnings:
        sentences.append(_("SECURITY_TRUSTED_WARNING"))
    if "connection_address_recorded" in warnings:
        sentences.append(_("SECURITY_CONNECTIONS_WARNING"))
    if "camera_open" in warnings:
        sentences.append(_("SECURITY_EXPOSURE_CAMERA_WARNING"))
    if "ws_query_token_allowed" in warnings:
        sentences.append(_("SECURITY_EXPOSURE_WS_WARNING"))
    if "log_redaction_off" in warnings:
        sentences.append(_("SECURITY_EXPOSURE_LOG_WARNING"))
    if "camera_credentials_in_arguments" in warnings:
        sentences.append(_("SECURITY_INSTALL_CAMERA_WARNING"))
    if "new_install_tls_off" in warnings:
        sentences.append(_("SECURITY_INSTALL_TLS_WARNING"))
    if "job_stop_relay_on" in warnings:
        sentences.append(_("SECURITY_JD_WARNING_RELAY"))
    if "job_executor_on" in warnings:
        sentences.append(_("SECURITY_JD_WARNING_EXEC"))
    if "job_executor_live" in warnings:
        sentences.append(_("SECURITY_JD_WARNING_EXEC_LIVE"))
    if "job_stop_silent_server_state" in warnings:
        sentences.append(_("SECURITY_JD_WARNING_SILENT"))
    if "replan_unconfirmed_allowed" in warnings:
        sentences.append(_("SECURITY_JD_WARNING_REPLAN"))
    if "orchestrator_stop_retry_off" in warnings:
        sentences.append(_("SECURITY_ORCH_WARNING"))
    if "mavlink_unsigned_allowed" in warnings:
        sentences.append(_("SECURITY_MAVLINK_UNSIGNED_WARNING"))
    if "mavlink_signing_off" in warnings:
        sentences.append(_("SECURITY_MAVLINK_OFF_WARNING"))
    if "rate_limits_loose" in warnings:
        sentences.append(_("SECURITY_RL_LOOSE_WARNING"))
    if "rate_limits_off" in warnings:
        sentences.append(_("SECURITY_RL_OFF_WARNING"))
    if any(isinstance(item, str) and item.startswith("bridge_") for item in warnings):
        sentences.append(_("SECURITY_BRIDGES_WARNING"))
    return "\n".join(dict.fromkeys(sentences))


def _bridge_word(value: object) -> str:
    if isinstance(value, bool):
        return _("SECURITY_BRIDGES_ON") if value else _("SECURITY_BRIDGES_OFF")
    return _(BRIDGE_CHOICE_TEXT.get(str(value), "LBL_SECURITY_BRIDGES_CHOICE_OFF"))


def _bridges_signing_text(signing: list) -> str:
    """The state of the signing keys as plain lines: the title and the help, then one line per bridge. Empty when the server does not report it."""
    if not signing:
        return ""
    lines = [_("LBL_SECURITY_BRIDGES_SIGNING"), _("SECURITY_BRIDGES_SIGNING_HELP")]
    for item in signing:
        key_word = _({"present": "SECURITY_BRIDGES_SIGNING_KEY_PRESENT", "missing": "SECURITY_BRIDGES_SIGNING_KEY_MISSING"}.get(item["key"], "SECURITY_BRIDGES_SIGNING_KEY_UNUSABLE"))
        lines.append(f'BRIDGE-{item["bridge"].upper()}: {key_word} - {_("SECURITY_BRIDGES_SIGNING_LAST")}: {item["lastSignedAt"] or _("SECURITY_BRIDGES_SIGNING_NEVER")} - {_("SECURITY_BRIDGES_SIGNING_FILE")}: {item["keyFile"]}')
    return "\n".join(lines)


def _bridge_option_view(option: dict) -> dict:
    """One row of the list: its label, the current value, the words to choose from, and the origin, default and local name in plain text."""
    choices = [{"label": _bridge_word(c), "value": c} for c in option["choices"]] if option["choices"] else []
    return {
        "id": option["id"],
        "bridge": "BRIDGE-" + option["bridge"].upper(),
        "label": _(BRIDGE_OPTION_TEXT.get(option["id"], "LBL_SECURITY_BRIDGES")),
        "isChoice": bool(choices),
        "value": option["value"],
        "choices": choices,
        "note": f'{source_text(option["source"])} - {_("LBL_SECURITY_BRIDGES_DEFAULT")}: {_bridge_word(option["default"])} - {_("LBL_SECURITY_BRIDGES_LOCAL")}: {option["localName"]}',
    }


def bridges_patch(state: dict, values: object) -> dict | None:
    """Only what differs from what the server reports; None when nothing does or the values are not the shape of the switches."""
    if not isinstance(values, dict):
        return None
    body: dict = {}
    for option in state["bridges"]["options"]:
        new = values.get(option["id"])
        if new is None or type(new) is not type(option["value"]) or new == option["value"]:
            continue
        if option["choices"] is not None and new not in option["choices"]:
            return None
        body.setdefault(option["bridge"], {})[option["key"]] = new
    return {"bridges": body} if body else None


def bridges_needs_confirmation(state: dict, patch: dict) -> bool:
    """Turning on a function that moves hardware, or taking a protection away, is asked about first."""
    for option in state["bridges"]["options"]:
        new = patch.get("bridges", {}).get(option["bridge"], {}).get(option["key"])
        if new is not None and any(type(new) is type(risky) and new == risky for risky in option["risky"]):
            return True
    return False


def parse_rate_limit_text(text: str, entry: dict) -> int | None:
    """The number typed in a box, or None when it is not a whole number inside the range of its limiter."""
    trimmed = str(text).strip()
    if not re.fullmatch(r"[0-9]{1,9}", trimmed):
        return None
    number = int(trimmed)
    return number if entry["min"] <= number <= entry["max"] else None


def rate_limit_texts_valid(state: dict, texts: object) -> bool:
    """Whether every number that is not fixed by the environment of the server is a whole number inside its range."""
    if not isinstance(texts, dict):
        return False
    return all(
        is_locked(entry["source"]) or parse_rate_limit_text(texts.get(key, ""), entry) is not None
        for key, entry in state["rateLimits"]["numbers"].items()
    )


def rate_limits_patch(state: dict, enabled: bool, texts: object) -> dict | None:
    """Only what changed and is not fixed by the environment of the server; None when a typed number is not valid or nothing changed."""
    if not isinstance(texts, dict):
        return None
    current = state["rateLimits"]
    body: dict = {}
    if not is_locked(current["enabled"]["source"]) and bool(enabled) != current["enabled"]["value"]:
        body["enabled"] = bool(enabled)
    for key, entry in current["numbers"].items():
        if is_locked(entry["source"]):
            continue
        number = parse_rate_limit_text(texts.get(key, ""), entry)
        if number is None:
            return None
        if number != entry["value"]:
            body[key] = number
    return {"rateLimits": body} if body else None


def rate_limits_need_confirmation(state: dict, enabled: bool) -> bool:
    """Switching the limiters off lowers the protection: ask first. Switching them on never asks."""
    return state["rateLimits"]["enabled"]["value"] and not enabled


def source_text(source: str) -> str:
    return _("SECURITY_SOURCE_" + source.upper())


#: Every key the screen reads, with a value that shows nothing: the screen binds to all of them before any server answered.
EMPTY_VIEW: dict = {
    "available": False,
    "aiValue": "open", "aiLocked": False, "aiSource": "",
    "infoValue": False, "infoLocked": False, "infoSource": "",
    "tlsEnabled": False, "tlsLocked": False, "tlsSource": "", "tlsCert": "", "tlsKey": "", "tlsFingerprint": "-", "tlsStatus": "",
    "bleAvailable": False, "bleMode": "off", "bleModeLocked": False, "bleModeSource": "",
    "bleEncryption": True, "bleEncryptionLocked": False, "bleEncryptionSource": "", "bleRunning": "",
    "mqttAvailable": False, "mqttMode": "off", "mqttModeLocked": False, "mqttModeSource": "", "mqttUrl": "", "mqttPrefix": "",
    "mqttUser": "", "mqttCommandUser": "", "mqttRunning": "",
    "voiceAvailable": False, "voiceHeard": False, "voiceHeardLocked": False, "voiceHeardSource": "",
    "voiceConfidence": "0.6", "voiceConfidenceLocked": False, "voiceConfidenceSource": "",
    "robotsAvailable": False, "robotsAllowEnable": False, "robotsAllowEnableLocked": False, "robotsAllowEnableSource": "",
    "authAvailable": False, "authAlgorithm": "HS256", "authAlgorithmLocked": False, "authAlgorithmSource": "",
    "authAcceptHs256": True, "authAcceptHs256Locked": False, "authAcceptHs256Source": "",
    "healthAvailable": False, "healthOpen": False, "healthOpenLocked": False, "healthOpenSource": "",
    "trustedNetworksAvailable": False, "trustedNetworksEnabled": False, "trustedNetworksEnabledLocked": False, "trustedNetworksEnabledSource": "",
    "nodeHealthAvailable": False, "nodeHealthEnabled": False, "nodeHealthEnabledLocked": False, "nodeHealthEnabledSource": "",
    "ecosystemHealthAvailable": False, "ecosystemHealthEnabled": False, "ecosystemHealthEnabledLocked": False, "ecosystemHealthEnabledSource": "",
    "twinRelayAvailable": False, "twinRelayEnabled": False, "twinRelayEnabledLocked": False, "twinRelayEnabledSource": "",
    "orchAvailable": False, "orchRetry": True, "orchEditable": False, "orchNote": "",
    "rulAvailable": False, "rulEnabled": False, "rulEnabledLocked": False, "rulEnabledSource": "",
    "safetySignAvailable": False, "safetySignStop": False, "safetySignExternal": False, "safetySignKeyStored": False, "safetySignSource": "",
    "safetyAvailable": False, "safetyPublishStop": False, "safetyPublishStopLocked": False, "safetyPublishStopSource": "",
    "safetyLatchAvailable": False, "safetyLatchStop": False, "safetyLatchStopLocked": False, "safetyLatchStopSource": "",
    "safetyFramAvailable": False, "safetyFramErase": False, "safetyFramEraseLocked": False, "safetyFramEraseSource": "",
    "safetyEstopWatchAvailable": False, "safetyEstopWatchText": "", "safetyEstopWatchLocked": False, "safetyEstopWatchSource": "",
    "jdAvailable": False, "jdRelay": False, "jdRelayLocked": False, "jdRelaySource": "", "jdMapText": "", "jdSilentAvailable": False, "jdSilent": "withhold", "jdSilentLocked": False, "jdSilentSource": "", "jdAllow": False, "jdTimeout": "30",
    "jdReplanEditable": False, "jdReplanNote": "",
    "jdExecAvailable": False, "jdExecEnabled": False, "jdExecEnabledLocked": False, "jdExecEnabledSource": "", "jdExecLive": False, "jdExecLiveLocked": False, "jdExecLiveSource": "",
    "productionAvailable": False, "productionRdp": False, "productionRdpLocked": False, "productionRdpSource": "",
    "productionAsymAvailable": False, "productionAsym": False, "productionAsymLocked": False, "productionAsymSource": "",
    "ingestAvailable": False, "ingestRows": [], "ingestKeysFile": "", "ingestKeysLocked": False, "ingestKeysSource": "", "ingestRestart": "",
    "connectionsAvailable": False, "connectionsRecord": False, "connectionsRecordLocked": False, "connectionsRecordSource": "",
    "exposureAvailable": False,
    "exposureCameraOpen": False, "exposureCameraOpenLocked": False, "exposureCameraOpenSource": "",
    "exposureWsQueryToken": False, "exposureWsQueryTokenLocked": False, "exposureWsQueryTokenSource": "",
    "exposureLogRedaction": True, "exposureLogRedactionLocked": False, "exposureLogRedactionSource": "",
    "exposureVoiceSignature": False, "exposureVoiceSignatureLocked": False, "exposureVoiceSignatureSource": "",
    "installAvailable": False,
    "installCameraCredentialsViaEnv": True, "installCameraCredentialsViaEnvLocked": False, "installCameraCredentialsViaEnvSource": "",
    "installNewInstallTls": True, "installNewInstallTlsLocked": False, "installNewInstallTlsSource": "",
    "mavlinkAvailable": False, "mavlinkKey": "", "mavlinkKeyLocked": False, "mavlinkKeySource": "",
    "mavlinkUnsigned": False, "mavlinkUnsignedLocked": False, "mavlinkUnsignedSource": "", "mavlinkStatus": "",
    "bridgesAvailable": False, "bridgesDelivery": "", "bridgesOptions": [], "bridgesSigning": "",
    "rlAvailable": False, "rlEnabled": False, "rlEnabledLocked": False, "rlEnabledSource": "", "rlRows": [],
}


def view(state: dict | None) -> dict:
    """What the screen shows, with the sentences already in the language of the interface."""
    if state is None:
        return dict(EMPTY_VIEW)
    tls = state["tls"]
    status = _("SECURITY_TLS_ACTIVE") if tls["active"] else _("SECURITY_TLS_INACTIVE")
    if tls["appliesOnRestart"]:
        status += " " + _("SECURITY_RESTART_NOTE")
    out: dict = {
        **EMPTY_VIEW,
        "available": True,
        "aiValue": state["ai"]["value"],
        "aiLocked": is_locked(state["ai"]["source"]),
        "aiSource": source_text(state["ai"]["source"]),
        "infoValue": state["info"]["value"],
        "infoLocked": is_locked(state["info"]["source"]),
        "infoSource": source_text(state["info"]["source"]),
        "tlsEnabled": tls["enabled"],
        "tlsLocked": is_locked(tls["source"]),
        "tlsSource": source_text(tls["source"]),
        "tlsCert": tls["certPath"],
        "tlsKey": tls["keyPath"],
        "tlsFingerprint": tls["fingerprint"] or "-",
        "tlsStatus": status,
        "bleAvailable": state["ble"] is not None,
    }
    ble = state["ble"]
    if ble is not None:
        running = _("SECURITY_BLE_RUNNING", mode=_("SECURITY_BLE_" + ble["activeMode"].upper()))
        if ble["appliesOnRestart"]:
            running += " " + _("SECURITY_RESTART_NOTE")
        out.update(
            {
                "bleMode": ble["mode"]["value"],
                "bleModeLocked": is_locked(ble["mode"]["source"]),
                "bleModeSource": source_text(ble["mode"]["source"]),
                "bleEncryption": ble["encryption"]["value"],
                "bleEncryptionLocked": is_locked(ble["encryption"]["source"]),
                "bleEncryptionSource": source_text(ble["encryption"]["source"]),
                "bleRunning": running,
            }
        )
    mqtt = state.get("mqtt")
    if mqtt is not None:
        running = _("SECURITY_MQTT_RUNNING", mode=_("SECURITY_MQTT_" + mqtt["activeMode"].upper()))
        if mqtt["appliesOnRestart"]:
            running += " " + _("SECURITY_RESTART_NOTE")
        out.update(
            {
                "mqttAvailable": True,
                "mqttMode": mqtt["mode"]["value"],
                "mqttModeLocked": is_locked(mqtt["mode"]["source"]),
                "mqttModeSource": source_text(mqtt["mode"]["source"]),
                "mqttUrl": mqtt["url"],
                "mqttPrefix": mqtt["prefix"],
                "mqttUser": mqtt["username"],
                "mqttCommandUser": mqtt["commandUser"],
                "mqttRunning": running,
            }
        )
    voice = state.get("voice")
    if voice is not None:
        out.update(
            {
                "voiceAvailable": True,
                "voiceHeard": voice["heard"]["value"],
                "voiceHeardLocked": is_locked(voice["heard"]["source"]),
                "voiceHeardSource": source_text(voice["heard"]["source"]),
                "voiceConfidence": f"{voice['confidence']['value']:g}",
                "voiceConfidenceLocked": is_locked(voice["confidence"]["source"]),
                "voiceConfidenceSource": source_text(voice["confidence"]["source"]),
            }
        )
    robots = state.get("robots")
    if robots is not None:
        out.update(
            {
                "robotsAvailable": True,
                "robotsAllowEnable": robots["allowEnable"]["value"],
                "robotsAllowEnableLocked": is_locked(robots["allowEnable"]["source"]),
                "robotsAllowEnableSource": source_text(robots["allowEnable"]["source"]),
            }
        )
    auth = state.get("auth")
    if auth is not None:
        out.update(
            {
                "authAvailable": True,
                "authAlgorithm": auth["jwtAlgorithm"]["value"],
                "authAlgorithmLocked": is_locked(auth["jwtAlgorithm"]["source"]),
                "authAlgorithmSource": source_text(auth["jwtAlgorithm"]["source"]),
                "authAcceptHs256": auth["acceptHs256"]["value"],
                "authAcceptHs256Locked": is_locked(auth["acceptHs256"]["source"]),
                "authAcceptHs256Source": source_text(auth["acceptHs256"]["source"]),
            }
        )
    health = state.get("health")
    if health is not None:
        out.update(
            {
                "healthAvailable": True,
                "healthOpen": health["open"]["value"],
                "healthOpenLocked": is_locked(health["open"]["source"]),
                "healthOpenSource": source_text(health["open"]["source"]),
            }
        )
    node_health = state.get("nodeHealth")
    if node_health is not None:
        out.update(
            {
                "nodeHealthAvailable": True,
                "nodeHealthEnabled": node_health["enabled"]["value"],
                "nodeHealthEnabledLocked": is_locked(node_health["enabled"]["source"]),
                "nodeHealthEnabledSource": source_text(node_health["enabled"]["source"]),
            }
        )
    ecosystem_health = state.get("ecosystemHealth")
    if ecosystem_health is not None:
        out.update(
            {
                "ecosystemHealthAvailable": True,
                "ecosystemHealthEnabled": ecosystem_health["enabled"]["value"],
                "ecosystemHealthEnabledLocked": is_locked(ecosystem_health["enabled"]["source"]),
                "ecosystemHealthEnabledSource": source_text(ecosystem_health["enabled"]["source"]),
            }
        )
    twin_relay = state.get("twinRelay")
    if twin_relay is not None:
        out.update(
            {
                "twinRelayAvailable": True,
                "twinRelayEnabled": twin_relay["enabled"]["value"],
                "twinRelayEnabledLocked": is_locked(twin_relay["enabled"]["source"]),
                "twinRelayEnabledSource": source_text(twin_relay["enabled"]["source"]),
            }
        )
    rate_limits = state.get("rateLimits")
    if rate_limits is not None:
        out.update(
            {
                "rlAvailable": True,
                "rlEnabled": rate_limits["enabled"]["value"],
                "rlEnabledLocked": is_locked(rate_limits["enabled"]["source"]),
                "rlEnabledSource": source_text(rate_limits["enabled"]["source"]),
                "rlRows": [
                    {
                        "key": key,
                        "label": _(RATE_LIMIT_KEYS[key]),
                        "value": str(entry["value"]),
                        "locked": is_locked(entry["source"]),
                        "note": f"{entry['min']} - {entry['max']} · {source_text(entry['source'])}",
                    }
                    for key, entry in rate_limits["numbers"].items()
                ],
            }
        )
    bridges = state.get("bridges")
    if bridges is not None:
        out.update(
            {
                "bridgesAvailable": True,
                "bridgesDelivery": _("SECURITY_BRIDGES_DELIVERY_ON") if bridges["delivery"] == "gateway_on" else _("SECURITY_BRIDGES_DELIVERY_OFF"),
                "bridgesOptions": [_bridge_option_view(option) for option in bridges["options"]],
                "bridgesSigning": _bridges_signing_text(bridges["signing"]),
            }
        )
    trusted = state.get("trustedNetworks")
    if trusted is not None:
        out.update(
            {
                "trustedNetworksAvailable": True,
                "trustedNetworksEnabled": trusted["enabled"]["value"],
                "trustedNetworksEnabledLocked": is_locked(trusted["enabled"]["source"]),
                "trustedNetworksEnabledSource": source_text(trusted["enabled"]["source"]),
            }
        )
    orchestrator = state.get("orchestrator")
    if orchestrator is not None:
        out.update(
            {
                "orchAvailable": True,
                "orchRetry": orchestrator["retry"]["value"],
                "orchEditable": orchestrator["editable"],
                "orchNote": _("LBL_SECURITY_ORCH_HELP") if orchestrator["editable"] else _("LBL_SECURITY_ORCH_NOT_EDITABLE"),
            }
        )
    rul = state.get("rul")
    if rul is not None:
        out.update(
            {
                "rulAvailable": True,
                "rulEnabled": rul["enabled"]["value"],
                "rulEnabledLocked": is_locked(rul["enabled"]["source"]),
                "rulEnabledSource": source_text(rul["enabled"]["source"]),
            }
        )
    safety = state.get("safety")
    if safety is not None:
        out.update(
            {
                "safetyAvailable": True,
                "safetyPublishStop": safety["publishGlobalStop"]["value"],
                "safetyPublishStopLocked": is_locked(safety["publishGlobalStop"]["source"]),
                "safetyPublishStopSource": source_text(safety["publishGlobalStop"]["source"]),
            }
        )
        if "latchGlobalStop" in safety:
            out.update(
                {
                    "safetyLatchAvailable": True,
                    "safetyLatchStop": safety["latchGlobalStop"]["value"],
                    "safetyLatchStopLocked": is_locked(safety["latchGlobalStop"]["source"]),
                    "safetyLatchStopSource": source_text(safety["latchGlobalStop"]["source"]),
                }
            )
        if "framErase" in safety:
            out.update(
                {
                    "safetyFramAvailable": True,
                    "safetyFramErase": safety["framErase"]["value"],
                    "safetyFramEraseLocked": is_locked(safety["framErase"]["source"]),
                    "safetyFramEraseSource": source_text(safety["framErase"]["source"]),
                }
            )
        if "globalStopSigning" in safety:
            signing = safety["globalStopSigning"]
            out.update(
                {
                    "safetySignAvailable": True,
                    "safetySignStop": signing["value"],
                    "safetySignExternal": signing["external"],
                    "safetySignKeyStored": signing["keyStored"],
                    "safetySignSource": source_text(signing["source"]),
                }
            )
        if "estopWatchMs" in safety:
            out.update(
                {
                    "safetyEstopWatchAvailable": True,
                    "safetyEstopWatchText": str(safety["estopWatchMs"]["value"]) if safety["estopWatchMs"]["value"] else "",
                    "safetyEstopWatchLocked": is_locked(safety["estopWatchMs"]["source"]),
                    "safetyEstopWatchSource": source_text(safety["estopWatchMs"]["source"]),
                }
            )
    job_dispatcher = state.get("jobDispatcher")
    if job_dispatcher is not None:
        out.update(
            {
                "jdAvailable": True,
                "jdRelay": job_dispatcher["relay"]["value"],
                "jdRelayLocked": is_locked(job_dispatcher["relay"]["source"]),
                "jdRelaySource": source_text(job_dispatcher["relay"]["source"]) + (" " + _("SECURITY_RESTART_NOTE") if job_dispatcher["relayAppliesOnRestart"] else ""),
                "jdMapText": robot_map_text(job_dispatcher["robotMap"]),
                "jdSilentAvailable": job_dispatcher.get("silent") is not None,
                "jdSilent": job_dispatcher["silent"]["value"] if job_dispatcher.get("silent") else "withhold",
                "jdSilentLocked": bool(job_dispatcher.get("silent") and is_locked(job_dispatcher["silent"]["source"])),
                "jdSilentSource": (source_text(job_dispatcher["silent"]["source"]) + " " + _("SECURITY_RESTART_NOTE")) if job_dispatcher.get("silent") else "",
                "jdAllow": job_dispatcher["allow"]["value"],
                "jdTimeout": f"{job_dispatcher['timeout']['value']:g}",
                "jdReplanEditable": job_dispatcher["editable"],
                "jdReplanNote": _("LBL_SECURITY_JD_REPLAN_HELP") if job_dispatcher["editable"] else _("LBL_SECURITY_JD_NOT_EDITABLE"),
                "jdExecAvailable": job_dispatcher.get("executor") is not None,
                "jdExecEnabled": bool(job_dispatcher.get("executor") and job_dispatcher["executor"]["enabled"]["value"]),
                "jdExecEnabledLocked": bool(job_dispatcher.get("executor") and is_locked(job_dispatcher["executor"]["enabled"]["source"])),
                "jdExecEnabledSource": (source_text(job_dispatcher["executor"]["enabled"]["source"]) + (" " + _("SECURITY_RESTART_NOTE") if job_dispatcher["executor"]["appliesOnRestart"] else "")) if job_dispatcher.get("executor") else "",
                "jdExecLive": bool(job_dispatcher.get("executor") and job_dispatcher["executor"]["live"]["value"]),
                "jdExecLiveLocked": bool(job_dispatcher.get("executor") and is_locked(job_dispatcher["executor"]["live"]["source"])),
                "jdExecLiveSource": source_text(job_dispatcher["executor"]["live"]["source"]) if job_dispatcher.get("executor") else "",
                "jdReloadState": job_dispatcher["reload"],
                "jdReloadText": "" if job_dispatcher["reload"] == "none" else _("LBL_JD_RELOAD") + ": " + _("LBL_JD_RELOAD_" + job_dispatcher["reload"].upper()),
            }
        )
    production = state.get("production")
    if production is not None:
        out.update(
            {
                "productionAvailable": True,
                "productionRdp": production["rdpLevel"]["value"] == 1,
                "productionRdpLocked": is_locked(production["rdpLevel"]["source"]),
                "productionRdpSource": source_text(production["rdpLevel"]["source"]),
            }
        )
        asymmetric = production.get("requireAsymmetricSignature")
        if asymmetric is not None:
            out.update(
                {
                    "productionAsymAvailable": True,
                    "productionAsym": asymmetric["value"] is True,
                    "productionAsymLocked": is_locked(asymmetric["source"]),
                    "productionAsymSource": source_text(asymmetric["source"]),
                }
            )
    ingest = state.get("ingest")
    if ingest is not None:
        out.update(
            {
                "ingestAvailable": True,
                "ingestRows": [
                    {
                        "key": key,
                        "label": _("LBL_SECURITY_INGEST_" + key.upper()),
                        "hint": _("LBL_SECURITY_INGEST_" + key.upper() + "_HINT"),
                        "checked": ingest["switches"][key]["value"],
                        "locked": is_locked(ingest["switches"][key]["source"]),
                        "source": source_text(ingest["switches"][key]["source"]),
                    }
                    for key in INGEST_KEYS
                ],
                "ingestKeysFile": ingest["keysFile"]["value"],
                "ingestKeysLocked": is_locked(ingest["keysFile"]["source"]),
                "ingestKeysSource": source_text(ingest["keysFile"]["source"]),
                "ingestRestart": _("LBL_SECURITY_INGEST_RESTART") if ingest["appliesOnRestart"] else "",
            }
        )
    connections = state.get("connections")
    if connections is not None:
        out.update(
            {
                "connectionsAvailable": True,
                "connectionsRecord": connections["recordAddress"]["value"],
                "connectionsRecordLocked": is_locked(connections["recordAddress"]["source"]),
                "connectionsRecordSource": source_text(connections["recordAddress"]["source"]),
            }
        )
    exposure = state.get("exposure")
    if exposure is not None:
        out["exposureAvailable"] = True
        for name, option in exposure.items():
            suffix = name[0].upper() + name[1:]
            out.update(
                {
                    "exposure" + suffix: option["value"],
                    "exposure" + suffix + "Locked": is_locked(option["source"]),
                    "exposure" + suffix + "Source": source_text(option["source"]),
                }
            )
    install = state.get("install")
    if install is not None:
        out["installAvailable"] = True
        for name, option in install.items():
            suffix = name[0].upper() + name[1:]
            out.update(
                {
                    "install" + suffix: option["value"],
                    "install" + suffix + "Locked": is_locked(option["source"]),
                    "install" + suffix + "Source": source_text(option["source"]),
                }
            )
    mavlink = state.get("mavlink")
    if mavlink is not None:
        status = _("SECURITY_MAVLINK_SIGNING_ON") if mavlink["key"]["value"] else _("SECURITY_MAVLINK_SIGNING_OFF")
        if mavlink["appliesOnRestart"]:
            status += " " + _("SECURITY_RESTART_NOTE")
        out.update(
            {
                "mavlinkAvailable": True,
                "mavlinkKey": mavlink["key"]["value"],
                "mavlinkKeyLocked": is_locked(mavlink["key"]["source"]),
                "mavlinkKeySource": source_text(mavlink["key"]["source"]),
                "mavlinkUnsigned": mavlink["unsigned"]["value"],
                "mavlinkUnsignedLocked": is_locked(mavlink["unsigned"]["source"]),
                "mavlinkUnsignedSource": source_text(mavlink["unsigned"]["source"]),
                "mavlinkStatus": status,
            }
        )
    return out


def mqtt_mode_options() -> list[dict[str, str]]:
    return [{"value": mode, "label": _("SECURITY_MQTT_" + mode.upper())} for mode in MQTT_MODES]


def ble_mode_options() -> list[dict[str, str]]:
    return [{"value": mode, "label": _("SECURITY_BLE_" + mode.upper())} for mode in BLE_MODES]


def ai_options() -> list[dict[str, str]]:
    return [{"value": "open", "label": _("SECURITY_AI_OPEN")}, {"value": "admin", "label": _("SECURITY_AI_ADMIN")}]
