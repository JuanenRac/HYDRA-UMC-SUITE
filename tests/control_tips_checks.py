# =============================================================================
# HYDRA-UMC SUITE - tests/control_tips_checks.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# Every control of the window explains itself: a button, field, box, list, slider or clickable surface written in Main.qml has a tooltip of
# its own. A new control without one fails here, with its line. The TIP_UI_ texts are all in use and written in the eight languages.
# No window is needed. Run by tests/verify_client_messages_translated.py, or alone: python tests/control_tips_checks.py
# =============================================================================
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("english", "spanish", "german", "french", "italian", "japanese", "chinese", "portuguese")
CONTROL_TYPES = {
    "Button", "ToolButton", "RoundButton", "DelayButton", "CheckBox", "RadioButton", "Switch", "ComboBox", "SpinBox", "DoubleSpinBox",
    "Slider", "RangeSlider", "Dial", "TextField", "TextArea", "TextInput", "TextEdit", "TabButton", "MenuItem", "MouseArea", "TapHandler",
    "ItemDelegate", "CheckDelegate", "SwitchDelegate",
}
# Screens whose tooltips are written apart (tool changer, XY table and firmware): their controls are not asked for one here.
EXPLAINED_APART = re.compile(r"\b(?:xy|atc|flasher)\w*Dialog\b|suiteBackend\.\w*(?:Xy|Atc|Flasher|xy[A-Z]|atc[A-Z]|flasher[A-Z])")


def mask(source):
    """Blank out comments and the inside of strings, keeping offsets and line breaks."""
    out = []
    at = 0
    while at < len(source):
        char = source[at]
        if source.startswith("//", at):
            end = source.find("\n", at)
            end = len(source) if end < 0 else end
            out.append(" " * (end - at))
        elif source.startswith("/*", at):
            end = source.index("*/", at) + 2
            out.append(re.sub(r"[^\n]", " ", source[at:end]))
        elif char in "\"'`":
            end = at + 1
            while source[end] != char:
                end += 2 if source[end] == "\\" else 1
            out.append(char + re.sub(r"[^\n]", " ", source[at + 1:end]) + char)
            end += 1
        else:
            out.append(char)
            end = at + 1
        at = end
    return "".join(out)


def controls(source):
    """Yields (line, type, own text) of every control: its text without that of the elements inside it."""
    masked = mask(source)
    opened, close = [], {}
    for at, char in enumerate(masked):
        if char == "{":
            opened.append(at)
        elif char == "}":
            close[opened.pop()] = at
    components = dict(re.findall(r"component\s+(\w+)\s*:\s*(\w+)\s*\{", masked))
    elements = [(m.group(1), m.start(), m.end() - 1, close[m.end() - 1]) for m in re.finditer(r"(?<![\w.])([A-Z]\w*)[ \t]*\{", masked)]
    for index, (name, start, brace, end) in enumerate(elements):
        base = name
        while base in components:
            base = components[base]
        if base not in CONTROL_TYPES or re.search(r"component\s+\w+\s*:\s*$", masked[max(0, start - 60):start]):
            continue
        parts, at = [], brace + 1
        for _, inner_start, _, inner_end in elements[index + 1:]:
            if inner_start >= end:
                break
            if inner_start >= at:
                parts.append(source[at:inner_start])
                at = inner_end + 1
        parts.append(source[at:end])
        own = "".join(parts)
        definition = components.get(name)
        if definition and "ToolTip.text" in _definition_body(source, masked, close, name):
            continue
        yield source.count("\n", 0, start) + 1, name, own


def _definition_body(source, masked, close, name):
    found = re.search(rf"component\s+{name}\s*:\s*\w+\s*\{{", masked)
    return source[found.end():close[found.end() - 1]]


def without_tooltip(source):
    return [(line, name, own) for line, name, own in controls(source)
            if "ToolTip.text" not in own and not re.search(r"\bvisible\s*:\s*false\b", own) and not EXPLAINED_APART.search(own)]


def read(path):
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            values[key] = value
    return values


def run(root=ROOT):
    """Returns the number of failed checks (and prints each one)."""
    failures = []
    source = (root / "assets" / "qml" / "Main.qml").read_text(encoding="utf-8")
    sample = 'Item { Button { text: "a" } TextField { ToolTip.text: "b" } CheckBox { visible: false } }'
    if [name for _, name, _ in without_tooltip(sample)] != ["Button"]:
        failures.append("the check does not see a control without a tooltip")
    if sum(1 for _ in controls(source)) < 450:
        failures.append("the controls of Main.qml were not found")
    failures += [f"Main.qml:{line} {name} has no tooltip" for line, name, _ in without_tooltip(source)]
    used = set(re.findall(r'"(TIP_UI_[A-Z0-9_]+)"', source))
    english = read(root / "language" / "english.lng")
    for language in LANGUAGES:
        table = read(root / "language" / f"{language}.lng")
        written = {key for key in table if key.startswith("TIP_UI_")}
        failures += [f"{language}: {key} is missing" for key in sorted(used - written)]
        failures += [f"{language}: {key} has no control" for key in sorted(written - used)]
        for key in sorted(used & written):
            text = table[key]
            if not 3 < len(text.strip()) < 200:
                failures.append(f"{language}: {key} is empty or too long")
            if language != "english" and text == english.get(key):
                failures.append(f"{language}: {key} is left in English")
    for failure in failures:
        print(f"control_tips_checks: {failure}")
    return len(failures)


if __name__ == "__main__":
    sys.exit(1 if run() else 0)
