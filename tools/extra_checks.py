# =============================================================================
# HYDRA-UMC-SUITE - tools/extra_checks.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The checks of this repository beyond the shared ones: the two pictures of the README and the file tree, and no path into a user profile.

`docs/architecture.json` draws `images/architecture.svg` and `docs/structure.json` draws `images/repository-structure.svg` and the text tree of the eight
READMEs; both checks fail when the picture, the JSON or the code it points to disagree (see docs/README_PICTURES.md of the A.R.M.O.R. common repository for the tools).
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

# A path into the home folder of a person on Windows (or the same seen from WSL): `<drive>:/Users/<name>` or `/mnt/<drive>/Users/<name>`.
# The placeholder names a document or a test uses instead of a real one are fine.
_PROFILE_PATH = re.compile(
    r"(?:(?<![A-Za-z0-9])[A-Za-z]:|/mnt/[A-Za-z])[\\/]+Users[\\/]+(?!(?:x|y|user|username|name|you|me|public|default|someone)(?![A-Za-z0-9_])|[<%${\[])[^\\/\s'\"`<>:*?|]+",
    re.IGNORECASE,
)
_MAX_BYTES = 2_000_000


def profile_path_hits(root: Path) -> list[str]:
    """`file:line` of every versioned text file that names a folder of a person's profile."""
    listing = subprocess.run(
        ("git", "ls-files", "-z"), cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False
    )
    if listing.returncode != 0:
        return ["could not list the versioned files"]
    hits: list[str] = []
    for name in (item for item in listing.stdout.decode("utf-8", errors="replace").split("\0") if item):
        path = root / name
        try:
            if not path.is_file() or path.stat().st_size > _MAX_BYTES:
                continue
            data = path.read_bytes()
        except OSError:
            continue
        if b"\0" in data[:8192]:
            continue
        for number, line in enumerate(data.decode("utf-8", errors="replace").splitlines(), 1):
            if _PROFILE_PATH.search(line):
                hits.append(f"{name}:{number}")
    return hits


CHECKS = (
    ("make_architecture.py", ["--check"]),
    ("make_structure.py", ["--check", "--readmes"]),
)


def check(root: Path) -> list[str]:
    problems: list[str] = []
    for script, arguments in CHECKS:
        path = root / "tools" / script
        if not path.is_file() or not (root / "docs" / ("architecture.json" if "architecture" in script else "structure.json")).is_file():
            continue
        result = subprocess.run([sys.executable, "-I", str(path), *arguments],
                                cwd=root, text=True, encoding="utf-8", errors="replace", capture_output=True, check=False)
        if result.returncode != 0:
            problems.append(f"tools/{script} {' '.join(arguments)}: " + (result.stdout + result.stderr).strip().splitlines()[-1][:300])
    hits = profile_path_hits(root)
    if hits:
        problems.append(f"versioned files must not name a folder of a user profile ({len(hits)}: {', '.join(hits[:3])})")
    return problems
