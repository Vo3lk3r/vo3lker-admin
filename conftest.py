"""
pytest config: make repository imports predictable.

Why:
- Some tests import modules as `src.<module>` (e.g. `src.automation`)
- That requires the repo root on sys.path (so `src/` is importable as a package/namespace).
"""

from __future__ import annotations

import asyncio
import inspect
import os
import sys
from pathlib import Path

import pytest

# PHASE 101/120: Enable Test Mode for Governance Bypass
os.environ["VO3LK3R_TEST_MODE"] = "1"

# PHASE 301: Initialize Dependency Injection Container
from src.container import initialize_vo3lkr

_container = initialize_vo3lkr()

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


@pytest.fixture(autouse=True)
def mock_alignment_monitor(monkeypatch):
    """Mock AlignmentMonitor from both singularity and purpose_engine to always return True for tests."""
    # 1. Mock singularity AlignmentMonitor
    try:
        from src.governance.singularity import AlignmentMonitor

        async def mock_check_action_alignment(*args, **kwargs):
            return True

        monkeypatch.setattr(
            "src.governance.singularity.AlignmentMonitor.check_action_alignment", mock_check_action_alignment
        )
    except (ImportError, AttributeError):
        pass

    # 2. Mock purpose_engine AlignmentMonitor
    try:
        from src.purpose_engine import AlignmentMonitor  # noqa: F401

        def mock_check_alignment(*args, **kwargs):
            return {"alignment_score": 1.0, "violations": []}

        monkeypatch.setattr("src.purpose_engine.AlignmentMonitor.check_alignment", mock_check_alignment)
    except (ImportError, AttributeError):
        pass


# Fallback: run coroutine-based test functions without requiring pytest-asyncio plugin.
# Some CI/dev setups may not have pytest-asyncio installed; run async tests using asyncio loop.


def pytest_pyfunc_call(pyfuncitem):
    """Execute coroutine test functions by running them in a fresh event loop."""
    testobj = pyfuncitem.obj
    if inspect.iscoroutinefunction(testobj):
        # Inspect function signature to avoid passing unexpected fixtures
        sig = inspect.signature(testobj)
        has_varkw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())

        if has_varkw:
            call_kwargs = dict(pyfuncitem.funcargs)
        else:
            call_kwargs = {k: v for k, v in pyfuncitem.funcargs.items() if k in sig.parameters}

        loop = asyncio.new_event_loop()
        try:
            asyncio.set_event_loop(loop)
            loop.run_until_complete(testobj(**call_kwargs))
            return True
        finally:
            loop.close()
    # Defer to default pytest behaviour for non-coroutine functions
    return None


@pytest.fixture(autouse=True)
def container():
    """Provides the DI container and resets it between tests."""

    # PHASE 120: Reset manual singletons that don't use dependency-injector
    for module_name, module in list(sys.modules.items()):
        if module_name.startswith("src"):
            try:
                for _, obj in inspect.getmembers(module):
                    if inspect.isclass(obj) and hasattr(obj, "_instance"):
                        # print(f"DEBUG: Resetting singleton {module_name}.{name}")
                        obj._instance = None
                        if hasattr(obj, "_initialized"):
                            obj._initialized = False
            except Exception:
                continue

    _container.reset_singletons()
    # Apply test-specific overrides if needed here

    # PHASE 129/130: Clear governance data directories
    import shutil

    data_paths = ["data/intuition", "data/checkpoints", "data/eval"]
    for p in data_paths:
        if os.path.exists(p):
            import contextlib

            with contextlib.suppress(Exception):
                shutil.rmtree(p)
        os.makedirs(p, exist_ok=True)

    yield _container
    _container.reset_singletons()
