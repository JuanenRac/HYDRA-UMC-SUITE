# =============================================================================
# HYDRA-UMC SUITE - panel_logic/read_aloud.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# Reading the Help aloud, without any window toolkit: the same idea as the voice of the assistant of HYDRA-UMC STUDIO (the speech of the system itself,
# no server, no download, no microphone, no model). It is off until "Read the Help aloud" is turned on in the Preferences; the speed is one of three. A long
# text is cut into pieces at the ends of sentences and read one after the other, because some speech engines stop on a long one. Speech is an extra,
# never a requirement: a computer without a voice for the language simply does not read. Both choices are kept in the configuration file of the program,
# never sent to a server, and an unknown value there means the default.
# =============================================================================
from __future__ import annotations

import re

VOICE_KEY = "read_aloud"
SPEED_KEY = "read_aloud_speed"
SPEEDS = ("slow", "normal", "fast")
DEFAULT_SPEED = "normal"
#: Qt rates run from -1 (slowest) to 1 (fastest); these are the three speeds, the same ones as Studio (0.8, 1 and 1.25 times).
QT_RATES: dict[str, float] = {"slow": -0.25, "normal": 0.0, "fast": 0.25}
#: The pieces of a long text are read one after the other.
CHUNK_MAX = 180
#: The locale of the voice for each language file of the interface.
LOCALES: dict[str, str] = {
    "english": "en_US", "spanish": "es_ES", "german": "de_DE", "french": "fr_FR", "italian": "it_IT",
    "japanese": "ja_JP", "chinese": "zh_CN", "portuguese": "pt_PT",
}

_SENTENCE = re.compile(r"[^.!?。！？]+[.!?。！？]*\s*")


def enabled_from_config(config: object) -> bool:
    """Whether the Help is read aloud: only when the configuration says exactly true."""
    return isinstance(config, dict) and config.get(VOICE_KEY) is True


def speed_from_config(config: object) -> str:
    value = config.get(SPEED_KEY) if isinstance(config, dict) else None
    return value if isinstance(value, str) and value in SPEEDS else DEFAULT_SPEED


def config_update_enabled(on: bool) -> dict:
    return {VOICE_KEY: bool(on)}


def config_update_speed(speed: str) -> dict:
    return {SPEED_KEY: speed if speed in SPEEDS else DEFAULT_SPEED}


def locale_for(language: str) -> str:
    """The locale a voice is looked for in; an unknown language is read as English."""
    return LOCALES.get(language, LOCALES["english"])


def speakable(text: str) -> str:
    """Text without the numbering that is meant for the eye ("1. ", line breaks): read as sentences."""
    lines = [re.sub(r"^\d+[.)]\s*", "", line).strip() for line in text.split("\n")]
    return " ".join(line if line[-1] in ".!?。！？" else line + "." for line in lines if line)


def chunk_text(text: str, limit: int = CHUNK_MAX) -> list[str]:
    """Cuts a text at the ends of sentences (and, when a sentence is longer than `limit`, at a space or at `limit`), keeping the order and losing nothing but spaces."""
    limit = max(1, limit)
    sentences = _SENTENCE.findall(text) or [text]
    pieces: list[str] = []
    current = ""

    def push(piece: str) -> None:
        clean = piece.strip()
        if clean:
            pieces.append(clean)

    for sentence in sentences:
        if current and len(current) + len(sentence) > limit:
            push(current)
            current = ""
        if len(sentence) > limit:
            rest = sentence
            while len(rest) > limit:
                cut = rest.rfind(" ", 0, limit)
                at = cut if cut > 0 else limit
                push(rest[:at])
                rest = rest[at:]
            current = rest
        else:
            current += sentence
    push(current)
    return pieces


def pieces_of(text: str) -> list[str]:
    """What is handed to the voice one after the other for a text of the Help."""
    return chunk_text(speakable(text))
