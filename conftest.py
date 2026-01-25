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


import pytest

# Ensure repo-root is first so `import src.*` works reliably.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Optional compatibility: allow `import <module>` for modules living directly under src/
if SRC.is_dir() and str(SRC) not in sys.path:
    sys.path.insert(1, str(SRC))

# Allow importing the promptops package (nested under promptops/).
if PROMPTOPS.is_dir() and str(PROMPTOPS) not in sys.path:
    sys.path.insert(2, str(PROMPTOPS))


@pytest.fixture(autouse=True)
def mock_alignment_monitor(monkeypatch):
    """Mock AlignmentMonitor from both singularity and purpose_engine to always return True for tests."""
    # 1. Mock singularity AlignmentMonitor
    try:
        from src.governance.singularity import AlignmentMonitor as SingularityMonitor

        async def mock_check_action_alignment(*args, **kwargs):
            return True

        monkeypatch.setattr(
            "src.governance.singularity.AlignmentMonitor.check_action_alignment", mock_check_action_alignment
        )
    except (ImportError, AttributeError):
        pass

    # 2. Mock purpose_engine AlignmentMonitor
    try:
        from src.purpose_engine import AlignmentMonitor as PurposeMonitor

        def mock_check_alignment(*args, **kwargs):
            return {"alignment_score": 1.0, "violations": []}

        monkeypatch.setattr("src.purpose_engine.AlignmentMonitor.check_alignment", mock_check_alignment)
    except (ImportError, AttributeError):
        pass
