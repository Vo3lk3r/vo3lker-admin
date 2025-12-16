"""Backward-compatible wrapper.

Prefer running tests via tests/run.py.
"""

import subprocess
import sys
from pathlib import Path


def main() -> int:
    project_root = Path(__file__).resolve().parents[1]
    runner = project_root / "tests" / "run.py"
    cmd = [sys.executable, str(runner), "--mode", "smoke"]
    return subprocess.call(cmd, cwd=str(project_root))


if __name__ == "__main__":
    raise SystemExit(main())
