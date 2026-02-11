"""
pytest config: make repository imports predictable.

Why:
- Some tests import modules as `src.<module>` (e.g. `src.automation`)
- That requires the repo root on sys.path (so `src/` is importable as a package/namespace).
"""

from __future__ import annotations

import asyncio
import contextlib
import inspect
import os
import sys
import tempfile
import uuid
from pathlib import Path

import pytest

from src.testing.test_mode import is_test_mode

# PHASE 101/120: Enable Test Mode for Governance Bypass
os.environ["VO3LK3R_TEST_MODE"] = "1"
os.environ["VO3LK3R_ENV"] = "dev"
os.environ["VO3LK3R_SECRET_BACKEND"] = "stub"
os.environ["OPENAI_API_KEY"] = ""
os.environ["AZURE_OPENAI_API_KEY"] = ""
os.environ["AZURE_OPENAI_ENDPOINT"] = ""
os.environ["AZURE_OPENAI_DEPLOYMENT"] = ""

# Ensure stdout/stderr can handle Unicode in Windows consoles during tests.
try:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
PROMPTOPS = ROOT / "promptops"

# Force tempfile usage into a repo-local dir to avoid Windows ACL issues in %TEMP%.
SAFE_TEMP_ROOT = (ROOT / ".tmp_tests").resolve()
SAFE_TEMP_ROOT.mkdir(parents=True, exist_ok=True)
for _key in ("TMPDIR", "TEMP", "TMP"):
    os.environ[_key] = str(SAFE_TEMP_ROOT)
tempfile.tempdir = str(SAFE_TEMP_ROOT)

# Baseline env isolation for tests to avoid cross-test leakage.
_ENV_BASE_KEYS = [
    "VO3LK3R_TEST_MODE",
    "VO3LK3R_FORCE_GOVERNANCE",
    "VO3LK3R_FORCE_POLICY_CHECK",
    "VO3LK3R_DISABLE_SPECULATION",
    "VO3LK3R_ENABLE_SPECULATION_IN_TESTS",
    "VO3LK3R_ALLOW_SUB_SWARM",
    "VO3LK3R_AUTO_SIMULATE",
    "VO3LK3R_STRICT_MODE",
    "VO3LK3R_ENV",
    "OPENAI_API_KEY",
    "AZURE_OPENAI_API_KEY",
    "AZURE_OPENAI_ENDPOINT",
    "AZURE_OPENAI_DEPLOYMENT",
]
_ENV_BASELINE = {key: os.environ.get(key) for key in _ENV_BASE_KEYS}
_ENV_BASELINE["VO3LK3R_TEST_MODE"] = "1"
os.environ["VO3LK3R_TEST_MODE"] = "1"


def _safe_temp_base(dir_path: str | None) -> Path:
    base = Path(dir_path) if dir_path else SAFE_TEMP_ROOT
    base.mkdir(parents=True, exist_ok=True)
    return base


def _safe_mkdtemp(suffix: str | None = None, prefix: str | None = None, dir: str | None = None) -> str:
    base = _safe_temp_base(dir)
    prefix = prefix or "tmp"
    suffix = suffix or ""
    while True:
        name = f"{prefix}{uuid.uuid4().hex}{suffix}"
        candidate = base / name
        try:
            candidate.mkdir(parents=True, exist_ok=False)
            return str(candidate)
        except FileExistsError:
            continue


def _safe_mkstemp(
    suffix: str | None = None,
    prefix: str | None = None,
    dir: str | None = None,
    text: bool = False,
):
    base = _safe_temp_base(dir)
    prefix = prefix or "tmp"
    suffix = suffix or ""
    flags = os.O_RDWR | os.O_CREAT | os.O_EXCL
    if not text and hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY
    while True:
        name = f"{prefix}{uuid.uuid4().hex}{suffix}"
        candidate = base / name
        try:
            fd = os.open(candidate, flags, 0o600)
            return fd, str(candidate)
        except FileExistsError:
            continue


class _SafeTemporaryDirectory:
    def __init__(self, suffix=None, prefix=None, dir=None, ignore_cleanup_errors=False):
        self.name = _safe_mkdtemp(suffix=suffix, prefix=prefix, dir=dir)
        self._ignore_cleanup_errors = ignore_cleanup_errors

    def __enter__(self):
        return self.name

    def cleanup(self):
        import shutil

        try:
            shutil.rmtree(self.name)
        except Exception:
            if not self._ignore_cleanup_errors:
                raise

    def __exit__(self, exc_type, exc, tb):
        self.cleanup()


tempfile.mkdtemp = _safe_mkdtemp
tempfile.mkstemp = _safe_mkstemp
tempfile.TemporaryDirectory = _SafeTemporaryDirectory

# PHASE 301: Initialize Dependency Injection Container
from src.container import AppContainer, initialize_vo3lkr  # noqa: E402


def _should_wire_container() -> bool:
    """Skip heavy container wiring for smoke tests to avoid long startup hangs.

    Override with VO3LKR_PYTEST_WIRE=1/0.
    """
    env = os.environ.get("VO3LKR_PYTEST_WIRE")
    if env is not None:
        return env.strip().lower() in {"1", "true", "yes", "on"}

    argv_source = " ".join(_PYTEST_ARGS) if _PYTEST_ARGS else " ".join(sys.argv)
    argv = argv_source.lower().replace("\\", "/")
    return not ("tests/smoke" in argv or "test_smoke.py" in argv)


_PYTEST_ARGS: list[str] | None = None
_container: AppContainer | None = None


def _get_container() -> AppContainer:
    global _container
    if _container is None:
        _container = initialize_vo3lkr() if _should_wire_container() else AppContainer()
    return _container


# Ensure repo-root is first so `import src.*` works reliably.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Optional compatibility: allow `import <module>` for modules living directly under src/
if SRC.is_dir() and str(SRC) not in sys.path:
    sys.path.insert(1, str(SRC))

# Allow importing the promptops package (nested under promptops/).
if PROMPTOPS.is_dir() and str(PROMPTOPS) not in sys.path:
    sys.path.insert(2, str(PROMPTOPS))


def pytest_configure(config):
    """Guard pytest temp cleanup against Windows permission issues."""
    try:
        global _PYTEST_ARGS
        _PYTEST_ARGS = list(getattr(config, "args", []) or [])
        argv_source = " ".join(_PYTEST_ARGS).lower().replace("\\", "/")
        if "tests/smoke" in argv_source or "test_smoke.py" in argv_source:
            os.environ["VO3LK3R_SMOKE_TEST"] = "1"
        else:
            os.environ["VO3LK3R_SMOKE_TEST"] = "0"

        from datetime import datetime

        import _pytest.pathlib as pytest_pathlib
        import _pytest.tmpdir as tmpdir

        basetemp_root = Path(getattr(config.option, "basetemp", "") or ".pytest_tmp_root")
        if not basetemp_root.is_absolute():
            basetemp_root = (ROOT / basetemp_root).resolve()
        # Use a unique per-run temp root to avoid cleanup issues with locked dirs.
        unique_root = basetemp_root / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        unique_root.parent.mkdir(parents=True, exist_ok=True)
        config.option.basetemp = str(unique_root)

        original_cleanup = tmpdir.cleanup_dead_symlinks

        original_make_numbered_dir = pytest_pathlib.make_numbered_dir

        def safe_cleanup_dead_symlinks(root):
            # Best-effort cleanup; avoid failing the suite on temp dir access issues.
            with contextlib.suppress(PermissionError):
                original_cleanup(root)

        def safe_make_numbered_dir(root, prefix, mode=0o777):
            # Avoid restrictive permissions on Windows that can make the dir unreadable.
            return original_make_numbered_dir(root, prefix, 0o777)

        tmpdir.cleanup_dead_symlinks = safe_cleanup_dead_symlinks
        pytest_pathlib.make_numbered_dir = safe_make_numbered_dir
    except Exception:
        # If pytest internals change, don't fail test collection.
        pass


@pytest.fixture(autouse=True)
def restore_vo3lkr_env():
    """Reset critical VO3LK3R env vars between tests to avoid leakage."""
    try:
        yield
    finally:
        for key, value in _ENV_BASELINE.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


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


@pytest.fixture
def tmp_path():
    """Custom tmp_path fixture to avoid Windows permission issues with pytest's tmpdir plugin."""
    base = ROOT / ".tmp_tests"
    base.mkdir(parents=True, exist_ok=True)
    path = _make_tmp_dir(base, "pytest-")
    try:
        yield path
    finally:
        import shutil

        shutil.rmtree(path, ignore_errors=True)


@pytest.fixture
def tmp_path_factory():
    """Minimal tmp_path_factory replacement for tests that might request it."""

    class _Factory:
        def __init__(self, base_dir: Path):
            self.base_dir = base_dir
            self.base_dir.mkdir(parents=True, exist_ok=True)

        def mktemp(self, name: str, numbered: bool = True) -> Path:
            prefix = f"{name}-" if numbered else f"{name}"
            return _make_tmp_dir(self.base_dir, prefix)

    return _Factory(ROOT / ".tmp_tests")


def _make_tmp_dir(base_dir: Path, prefix: str) -> Path:
    while True:
        candidate = base_dir / f"{prefix}{uuid.uuid4().hex[:8]}"
        try:
            candidate.mkdir(parents=True, exist_ok=False)
            return candidate
        except FileExistsError:
            continue


def _truthy(value: str | None) -> bool:
    if not value:
        return False
    return value.strip().lower() in {"1", "true", "yes", "on"}


def pytest_collection_modifyitems(config, items):
    """Skip external tests unless explicitly enabled."""
    allow_external = _truthy(os.getenv("VO3LK3R_ALLOW_EXTERNAL"))
    skip_external = _truthy(os.getenv("VO3LK3R_SKIP_EXTERNAL")) or (is_test_mode() and not allow_external)
    if not skip_external:
        return

    marker = pytest.mark.skip(reason="External tests disabled (set VO3LK3R_ALLOW_EXTERNAL=1 to enable).")
    for item in items:
        if "external" in item.keywords:
            item.add_marker(marker)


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

    container_obj = _get_container()
    container_obj.reset_singletons()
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

    yield container_obj
    container_obj.reset_singletons()
