#!/usr/bin/env python3
# =============================================================================
# HYDRA-UMC-SUITE - tools/make_third_party_licenses.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Writes the list of the libraries the packaged program carries, with their licences, from what is installed.

    python tools/make_third_party_licenses.py --out THIRD_PARTY_LICENSES.txt

Every line of requirements.txt that applies to this system must be installed: a missing one stops the run, so a
package can never be published with a shorter list than what it ships.
"""
from __future__ import annotations

import argparse
import re
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LICENSE_FILE = re.compile(r"(licen[cs]e|copying|notice)", re.IGNORECASE)
HEADER = """THIRD-PARTY SOFTWARE CARRIED BY THE HYDRA-UMC SUITE PACKAGE

The program itself is GPL-3.0-or-later (see LICENSE). It is packed together with the Python interpreter
(Python Software Foundation License, https://docs.python.org/3/license.html) and the libraries below. Qt and
PySide6 are used under the GNU LGPL v3 (https://www.gnu.org/licenses/lgpl-3.0.html); their sources are at
https://download.qt.io/ and https://code.qt.io/cgit/pyside/pyside-setup.git/.
"""


def requirements(text: str, platform: str = sys.platform) -> list[str]:
    """The names of the requirement lines that apply to `platform` (only the `sys_platform ==` marker is used)."""
    names = []
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        requirement, _, marker = line.partition(";")
        wanted = re.search(r"sys_platform\s*==\s*[\"']([^\"']+)[\"']", marker)
        if wanted and wanted[1] != platform:
            continue
        names.append(re.split(r"[=<>!~\[ ]", requirement.strip(), maxsplit=1)[0])
    return names


def entry(name: str) -> str:
    distribution = metadata.distribution(name)
    fields = distribution.metadata
    classifiers = [c.rsplit("::", 1)[-1].strip() for c in fields.get_all("Classifier") or [] if c.startswith("License ::")]
    licence = fields.get("License-Expression") or ", ".join(classifiers) or (fields.get("License") or "").strip().split("\n")[0]
    home = fields.get("Home-page") or ", ".join(fields.get_all("Project-URL") or [])[:200]
    lines = [f"{fields['Name']} {distribution.version}", f"Licence: {licence or 'see the project page'}"]
    if home:
        lines.append(f"Project: {home}")
    for path in distribution.files or []:
        if LICENSE_FILE.search(path.name) and not path.name.endswith((".py", ".pyc")):
            try:
                lines.append(f"\n[{path.name}]\n" + Path(distribution.locate_file(path)).read_text(encoding="utf-8", errors="replace").strip())
            except OSError:
                continue
    return "\n".join(lines)


def build(text: str) -> str:
    return HEADER + "".join(f"\n{'=' * 78}\n{entry(name)}\n" for name in sorted(requirements(text), key=str.lower))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requirements", default=str(ROOT / "requirements.txt"))
    parser.add_argument("--out", required=True)
    options = parser.parse_args(argv)
    try:
        report = build(Path(options.requirements).read_text(encoding="utf-8"))
    except metadata.PackageNotFoundError as error:
        print(f"LICENSES=FAIL {error.name} is listed in the requirements and is not installed", file=sys.stderr)
        return 1
    Path(options.out).write_text(report, encoding="utf-8", newline="\n")
    print("LICENSES=PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
