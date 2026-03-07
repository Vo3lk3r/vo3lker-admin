"""
pytest config: make repository imports predictable.

Why:
- Some tests import modules as `src.<module>` (e.g. `src.automation`)
- That requires the repo root on sys.path (so `src/` is importable as a package/namespace).
"""

from __future__ import annotations

import os
import sys
import tempfile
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

# Use a repo-local, per-process temp root to avoid flaky/locked OS temp dirs on Windows.
PYTEST_TMP_ROOT = ROOT / ".pytest_tmp_run" / f"pytest-{os.getpid()}"
PYTEST_TMP_ROOT.mkdir(parents=True, exist_ok=True)
os.environ["TEMP"] = str(PYTEST_TMP_ROOT)
os.environ["TMP"] = str(PYTEST_TMP_ROOT)
os.environ["TMPDIR"] = str(PYTEST_TMP_ROOT)
tempfile.tempdir = str(PYTEST_TMP_ROOT)

# Skip tests for optional heavy dependencies that may not be installed or
# have compatibility issues with the current Python version.
collect_ignore_glob: list[str] = []

try:
    import chromadb  # noqa: F401
except Exception:
    collect_ignore_glob.append("tests/test_memory_integration.py")

try:
    import mcp  # noqa: F401
    from mcp.server.fastmcp import FastMCP  # noqa: F401
except Exception:
    collect_ignore_glob.append("tests/smoke/test_mcp_hardening.py")

try:
    import prometheus_fastapi_instrumentator  # noqa: F401
    import sqlalchemy  # noqa: F401
except Exception:
    collect_ignore_glob.append("tests/test_dashboard_api.py")

