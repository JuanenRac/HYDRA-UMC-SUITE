# =============================================================================
# HYDRA-UMC SUITE - tests/module_tips_checks.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
#
# The tooltips of the tool changer, XY table and firmware screens, checked without any window: every tooltip the screens ask for exists in the eight
# languages, is translated and short, and no tooltip of these groups is left without a control. Run by tests/verify_language_files.py, or alone.
# =============================================================================
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASKED = re.compile(r'"(TIP_(?:MOD|FLASH)_[A-Z_]+)"')


def read(path):
    return dict(line.split("=", 1) for line in path.read_text(encoding="utf-8").splitlines() if "=" in line and not line.startswith("#"))


def run(root=ROOT):
    """Returns the number of failed checks (and prints each one)."""
    failures = 0

    def check(label, actual, expected):
        nonlocal failures
        if actual != expected:
            print(f"FAIL {label}: expected {expected!r}, got {actual!r}")
            failures += 1
        else:
            print(f"ok   {label}")

    used = sorted(set(ASKED.findall((root / "assets" / "qml" / "Main.qml").read_text(encoding="utf-8"))))
    check("the screens ask for their tooltips", len(used), 33)
    english = read(root / "language" / "english.lng")
    for path in sorted((root / "language").glob("*.lng")):
        values = read(path)
        check(f"{path.name} has exactly these tooltips", sorted(k for k in values if k.startswith(("TIP_MOD_", "TIP_FLASH_"))), used)
        check(f"{path.name} keeps them short", [k for k in used if not 5 < len(values.get(k, "")) < 120], [])
        if path.name != "english.lng":
            check(f"{path.name} translates them", [k for k in used if values.get(k) == english.get(k)], [])
    return failures


if __name__ == "__main__":
    sys.exit(1 if run() else 0)
