# =============================================================================
# HYDRA-UMC SUITE - tests/verify_clients_tips.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# Verifies, without any window, the tooltips of the Connected apps screen: the two counters and the role and the time open of each connection
# ask for a tooltip, every tooltip the screen asks for exists in the eight languages, is translated, short and free of folders, addresses and
# keys, and no tooltip of the language files is left without a control.
# =============================================================================
import re
import sys
from pathlib import Path

failures = 0


def check(label, actual, expected):
    global failures
    if actual != expected:
        print(f"FAIL {label}: expected {expected!r}, got {actual!r}")
        failures += 1
    else:
        print(f"ok   {label}")


def read(path):
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            values[key] = value
    return values


source = Path("assets/qml/Main.qml").read_text(encoding="utf-8")
used = sorted(set(re.findall(r'uiText\("(TIP_CLIENTS_[A-Z_]+)"\)', source)))
check("the screen asks for the tooltips of the counters, the role and the time open", used, ["TIP_CLIENTS_ROLE", "TIP_CLIENTS_SINCE", "TIP_CLIENTS_STAT_ADMINS", "TIP_CLIENTS_STAT_CONNECTED"])

english = read(Path("language/english.lng"))
check("English has no tooltip without a control", sorted(k for k in english if k.startswith("TIP_CLIENTS_")), used)
plain = re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b|[A-Za-z]:\\|/home/|/Users/|password=|token=|secret", re.IGNORECASE)
for path in sorted(Path("language").glob("*.lng")):
    values = read(path)
    check(f"{path.name} has every tooltip", [k for k in used if len(values.get(k, "").strip()) <= 8], [])
    check(f"{path.name} keeps every tooltip short and plain", [k for k in used if len(values.get(k, "")) >= 200 or plain.search(values.get(k, ""))], [])
    if path.name != "english.lng":
        check(f"{path.name} translates the tooltips", [k for k in used if values.get(k) == english[k]], [])

print(f"FAILURES: {failures}")
sys.exit(1 if failures else 0)
