# =============================================================================
# HYDRA-UMC SUITE - tests/verify_build_scripts.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0 - see LICENSE
#
# Reads the build scripts, which never change the version (the Linux package script is also run, with stand-ins):
#   - the executable carries the window icon files (images/) and, on Windows,
#     its own icon
#   - the steps are numbered in order, once each, with the same total
#   - build_exe.bat does not wait for a key when the installer script calls it
#   - neither script runs a version bump (raising it is the explicit bump command)
# =============================================================================
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
failures = 0


def check(label, actual, expected):
    global failures
    if actual != expected:
        print(f"FAIL {label}: expected {expected!r}, got {actual!r}")
        failures += 1
    else:
        print(f"ok   {label}")


sh = (ROOT / "build_exe.sh").read_text(encoding="utf-8")
bat = (ROOT / "build_exe.bat").read_text(encoding="utf-8")
installer = (ROOT / "installer" / "build_installer.bat").read_text(encoding="utf-8")

check("sh: images are packaged", '--add-data "images:images"' in sh, True)
check("bat: images are packaged", '--add-data "images;images"' in bat, True)
check("bat: the executable has its icon", "--icon" in bat and "HYDRA_UMC_ICON.ico" in bat, True)
check("images exist", (ROOT / "images" / "HYDRA_UMC_ICON.ico").is_file() and (ROOT / "images" / "HYDRA_UMC_ICON.svg").is_file(), True)

for name, text in (("sh", sh), ("bat", bat)):
    steps = re.findall(r'(?m)^\s*(?:echo|printf \'%s\\n\')\s+"?\[(\d+)/(\d+)\]', text)
    numbers = [int(a) for a, _ in steps]
    totals = {int(b) for _, b in steps}
    check(f"{name}: steps are in order", numbers, list(range(1, len(numbers) + 1)))
    check(f"{name}: one total", len(totals), 1)
    check(f"{name}: the total is the number of steps", totals == {len(numbers)}, True)

check("bat: the pause can be switched off by the installer", 'HYDRA_UMC_NO_PAUSE' in bat, True)
check("installer: asks the build not to pause", 'set "HYDRA_UMC_NO_PAUSE=1"' in installer, True)
check("bat: the build runs no version bump", "bump_version.py" in bat or "bump_manifest_version.py" in bat, False)
check("sh: the build runs no version bump", "bump_version.py" in sh or "bump_manifest_version.py" in sh, False)

def run_deb_from_the_root() -> None:
    """The package script, called from the root of the repository, with stand-ins for the build and the tools of Linux."""
    with tempfile.TemporaryDirectory() as folder:
        top = Path(folder)
        (top / "installer").mkdir()
        (top / "hydra_suite").mkdir()
        (top / "language").mkdir()
        (top / "bin").mkdir()
        (top / "installer" / "build_deb.sh").write_bytes((ROOT / "installer" / "build_deb.sh").read_bytes())
        (top / "hydra_suite" / "__init__.py").write_text('__version__ = "9.9.9"\n', encoding="utf-8", newline="\n")
        (top / "build_exe.sh").write_text("mkdir -p dist && echo x > dist/HYDRA-UMC_SUITE\n", encoding="utf-8", newline="\n")
        for tool in ("python3", "dpkg-deb"):
            stub = top / "bin" / tool
            stub.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8", newline="\n")
            stub.chmod(0o755)
        env = dict(os.environ, PATH=f"{top / 'bin'}{os.pathsep}{os.environ['PATH']}")
        done = subprocess.run(["bash", "./installer/build_deb.sh"], cwd=top, env=env, capture_output=True, text=True, timeout=60)
        check("deb: the script works when called from the root of the repository", done.returncode, 0)


if sys.platform.startswith("linux"):
    run_deb_from_the_root()

print("FAILURES:", failures)
sys.exit(1 if failures else 0)
