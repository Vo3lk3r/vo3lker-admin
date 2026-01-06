"""
pytest config: make repository imports predictable.

Why:
- Some tests import modules as `src.<module>` (e.g. `src.automation`)
- That requires the repo root on sys.path (so `src/` is importable as a package/namespace).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
PROMPTOPS = ROOT / "promptops"

# Ensure repo-root is first so `import src.*` works reliably.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Optional compatibility: allow `import <module>` for modules living directly under src/
if SRC.is_dir() and str(SRC) not in sys.path:
    sys.path.insert(1, str(SRC))

# Allow importing the promptops package (nested under promptops/).
if PROMPTOPS.is_dir() and str(PROMPTOPS) not in sys.path:
    sys.path.insert(2, str(PROMPTOPS))
