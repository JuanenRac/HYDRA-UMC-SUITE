# =============================================================================
# HYDRA-UMC SUITE - i18n.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0 - see LICENSE
#
# Same 7-language convention (English/Spanish/Italian/French/German/Chinese/
# Japanese) and
# the same plain KEY=Value language/<name>.lng file mechanism URTC-FLASHER
# and URTC-TESTER already use (see this project's own memory: "keep
# language files synced across all ecosystem projects") - deliberately
# NOT PySide6's own QTranslator/.ts/.qm system, so this app's own
# translation workflow stays identical to its Python siblings rather
# than introducing a second, Qt-specific one.
#
# Language switch requires an app restart (same as Flasher/Tester) rather
# than live-retranslating every already-built widget - simpler and less
# error-prone than tracking every QLabel/QPushButton that would need a
# re-set on the fly, at the cost of one restart per change (a rare
# action, not a hot path).
# =============================================================================
from __future__ import annotations

import json
import logging
import os
import shutil
import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    _base_dir = Path(sys.executable).resolve().parent
else:
    _base_dir = Path(__file__).resolve().parent.parent

LANGUAGE_FOLDER = _base_dir / "language"
# A package that installs the binary under /usr/local/bin keeps the language
# files in the shared data folder instead of next to it.
_SHARED_LANGUAGE_FOLDER = Path("/usr/share/hydra-umc-suite/language")
if getattr(sys, "frozen", False) and not LANGUAGE_FOLDER.is_dir() and _SHARED_LANGUAGE_FOLDER.is_dir():
    LANGUAGE_FOLDER = _SHARED_LANGUAGE_FOLDER


def _user_config_dir() -> Path:
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA") or Path.home()) / "HYDRA-UMC-SUITE"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "hydra-umc-suite"


# Next to the program while that folder can be written (a portable copy, a
# source checkout); in the user's own config folder when it cannot (the
# program installed under Program Files or /usr/local/bin).
if getattr(sys, "frozen", False) and not os.access(_base_dir, os.W_OK):
    CONFIG_FILE_PATH = _user_config_dir() / "hydra_suite_config.json"
else:
    CONFIG_FILE_PATH = _base_dir / "hydra_suite_config.json"
DEFAULT_LANGUAGE = "english"
AVAILABLE_LANGUAGES: list[tuple[str, str]] = [
    ("english", "English"),
    ("spanish", "Español"),
    ("italian", "Italiano"),
    ("french", "Français"),
    ("german", "Deutsch"),
    ("chinese", "简体中文"),
    ("japanese", "日本語"),
    ("portuguese", "Português"),
]


#: Where a settings file that could not be read was set aside in this run; None when none was.
damaged_config_path: Path | None = None


def _read_config(path: Path) -> dict | None:
    """The settings in `path`, or None when its content is not a settings object."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _set_aside_damaged_config() -> None:
    global damaged_config_path
    number = 1
    while True:
        target = CONFIG_FILE_PATH.with_name(f"{CONFIG_FILE_PATH.name}.damaged-{number}")
        if not target.exists():
            break
        number += 1
    os.replace(CONFIG_FILE_PATH, target)
    damaged_config_path = target
    logging.getLogger(__name__).warning("The settings file could not be read and was kept as %s", target)


def load_config() -> dict:
    if not CONFIG_FILE_PATH.is_file():
        return {}
    try:
        data = _read_config(CONFIG_FILE_PATH)
        if data is not None:
            return data
        _set_aside_damaged_config()
        backup = CONFIG_FILE_PATH.with_suffix(".json.bak")
        data = _read_config(backup) if backup.is_file() else None
        if data is None:
            return {}
        shutil.copyfile(backup, CONFIG_FILE_PATH)
        return data
    except OSError:
        return {}


def save_config(updates: dict) -> bool:
    """Merges updates into the existing config and writes it back
    atomically (temp file + os.replace()) - same reasoning as
    flasher_config.py's own save_config()."""
    current = load_config()
    current.update(updates)
    tmp_path = CONFIG_FILE_PATH.with_suffix(".json.tmp")
    try:
        # The folder of the user (an installed copy) does not exist until something creates it.
        CONFIG_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(current, f, indent=2)
        if CONFIG_FILE_PATH.is_file():  # read just above, so it is a good one: kept as the last good copy
            shutil.copyfile(CONFIG_FILE_PATH, CONFIG_FILE_PATH.with_suffix(".json.bak"))
        os.replace(tmp_path, CONFIG_FILE_PATH)
        return True
    except OSError as error:
        logging.getLogger(__name__).warning("The settings could not be saved in %s: %s", CONFIG_FILE_PATH, error)
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        return False


def load_language(name: str) -> dict[str, str]:
    """Reads language/<name>.lng - plain UTF-8 KEY=Value, one per line,
    '#'-prefixed/blank lines ignored, literal \\n unescaped to a real
    newline - same format URTC-FLASHER's own load_language() reads."""
    path = LANGUAGE_FOLDER / f"{name}.lng"
    result: dict[str, str] = {}
    try:
        with open(path, encoding="utf-8-sig") as f:
            for line in f:
                line = line.rstrip("\n").rstrip("\r")
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _sep, value = line.partition("=")
                result[key.strip()] = value.replace("\\n", "\n")
    except (OSError, UnicodeDecodeError):
        return {}
    return result


_config = load_config()
_current_language = _config.get("language", DEFAULT_LANGUAGE)
_translations = load_language(_current_language)
if not _translations and _current_language != DEFAULT_LANGUAGE:
    _current_language = DEFAULT_LANGUAGE
    _translations = load_language(DEFAULT_LANGUAGE)


def _(key: str, **kwargs) -> str:
    """Looks up key in the currently loaded language file, applying any
    keyword substitutions. Falls back to the key itself (visibly
    un-translated) if missing, rather than raising."""
    text = _translations.get(key, key)
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, IndexError):
            return text
    return text


def current_language() -> str:
    return _current_language
