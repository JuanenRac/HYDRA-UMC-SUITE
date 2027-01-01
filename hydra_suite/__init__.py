# =============================================================================
# HYDRA-UMC SUITE - package marker
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0 - see LICENSE
# =============================================================================

__version__ = "0.8.1.6"

import os as _os

# qasync picks a Qt binding by itself when it is imported first, and a computer with PyQt5 installed gave it that one:
# the two bindings in one process end the program. This program is PySide6.
_os.environ["QT_API"] = "pyside6"
