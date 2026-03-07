"""Tests to increase coverage for src/setup_check.py."""
import importlib
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from src.setup_check import (
    check_cache_access,
    check_config_files,
    check_dependencies,
    check_directories,
    check_logging_handlers,
    check_python_version,
    check_run_id_propagation,
    write_audit_shim,
)


# ── check_python_version ──────────────────────────────────────────────────────

def test_check_python_version_passes():
    # We're running Python 3.8+, so this should pass
    result = check_python_version()
    assert result is True


def test_check_python_version_fails_on_old():
    with patch.object(sys, "version_info", (2, 7, 18, "final", 0)):
        result = check_python_version()
        assert result is False


# ── check_dependencies ────────────────────────────────────────────────────────

def test_check_dependencies_passes():
    # All required modules should be installed in the venv
    result = check_dependencies()
    assert result is True


def test_check_dependencies_fails_with_missing(monkeypatch):
    original_find_spec = importlib.util.find_spec

    def fake_find_spec(name):
        if name == "yaml":
            return None
        return original_find_spec(name)

    monkeypatch.setattr(importlib.util, "find_spec", fake_find_spec)
    result = check_dependencies()
    assert result is False


# ── check_run_id_propagation ──────────────────────────────────────────────────

def test_check_run_id_propagation_without_env():
    with patch.dict(os.environ, {}, clear=False):
        os.environ.pop("VO3LKR_RUN_ID", None)
        os.environ.pop("VO3LK3R_RUN_ID", None)
        result = check_run_id_propagation()
    assert result is True


def test_check_run_id_propagation_with_env():
    with patch.dict(os.environ, {"VO3LK3R_RUN_ID": "test-run-123"}):
        result = check_run_id_propagation()
    assert result is True


# ── check_config_files ────────────────────────────────────────────────────────

def test_check_config_files_missing(tmp_path):
    result = check_config_files(tmp_path)
    assert result is False


def test_check_config_files_valid_yaml(tmp_path):
    (tmp_path / "meta_governor_config.yaml").write_text("key: value\n", encoding="utf-8")
    result = check_config_files(tmp_path)
    assert result is True


def test_check_config_files_invalid_yaml(tmp_path):
    (tmp_path / "meta_governor_config.yaml").write_text("key: [bad yaml\n", encoding="utf-8")
    result = check_config_files(tmp_path)
    assert result is False


# ── check_directories ─────────────────────────────────────────────────────────

def test_check_directories_creates_missing(tmp_path):
    result = check_directories(tmp_path)
    assert result is True
    assert (tmp_path / "src").is_dir()
    assert (tmp_path / "output").is_dir()


def test_check_directories_existing(tmp_path):
    for d in ["src", "eval", "output", "output/audit"]:
        (tmp_path / d).mkdir(parents=True, exist_ok=True)
    result = check_directories(tmp_path)
    assert result is True


def test_check_directories_path_is_file_not_dir(tmp_path):
    # Create a file where 'src' directory is expected
    (tmp_path / "src").write_text("I am a file", encoding="utf-8")
    result = check_directories(tmp_path)
    assert result is False


# ── check_cache_access ────────────────────────────────────────────────────────

def test_check_cache_access_creates_and_writes(tmp_path):
    result = check_cache_access(tmp_path)
    assert result is True
    assert (tmp_path / ".cache").is_dir()


def test_check_cache_access_existing_dir(tmp_path):
    (tmp_path / ".cache").mkdir()
    result = check_cache_access(tmp_path)
    assert result is True


# ── check_logging_handlers ────────────────────────────────────────────────────

def test_check_logging_handlers_returns_true():
    result = check_logging_handlers()
    assert result is True


# ── write_audit_shim ──────────────────────────────────────────────────────────

def test_write_audit_shim_creates_file(tmp_path, capsys):
    write_audit_shim(tmp_path)
    shim = tmp_path / "output" / "audit" / "AUDIT_SHIM.txt"
    assert shim.exists()
    content = shim.read_text()
    assert "AUDIT_SHIM=1" in content
    assert "STATUS=OK" in content
    captured = capsys.readouterr()
    assert "AUDIT_REPORT_PATH=" in captured.out


def test_write_audit_shim_timestamps(tmp_path):
    write_audit_shim(tmp_path)
    shim = tmp_path / "output" / "audit" / "AUDIT_SHIM.txt"
    content = shim.read_text()
    assert "UTC=" in content


def test_write_audit_shim_exception_is_suppressed(tmp_path):
    """Covers lines 207-208: exception handler in write_audit_shim."""
    with patch.object(Path, "write_text", side_effect=Exception("disk full")):
        write_audit_shim(tmp_path)  # must not propagate


# ── check_run_id_propagation exception path ───────────────────────────────────

def test_check_run_id_propagation_exception(monkeypatch):
    """Covers lines 79-81: except block when os.environ raises."""
    import os as _os
    from unittest.mock import MagicMock

    mock_env = MagicMock()
    mock_env.get.side_effect = RuntimeError("forced env failure")
    monkeypatch.setattr(_os, "environ", mock_env)
    result = check_run_id_propagation()
    assert result is False


# ── check_denylist_load ───────────────────────────────────────────────────────

def test_check_denylist_load_success(tmp_path):
    """Covers line 89: sys.path.insert when project_root not in sys.path."""
    from src.setup_check import check_denylist_load

    # tmp_path is not in sys.path, so the insert branch will execute
    result = check_denylist_load(tmp_path)
    assert result is True  # settings.denylist is a list in the real project


def test_check_denylist_load_invalid_type(tmp_path):
    """Covers lines 94-95: denylist is not a list/tuple/set."""
    from src.setup_check import check_denylist_load
    from unittest.mock import MagicMock

    mock_settings = MagicMock()
    mock_settings.denylist = "not_a_list"  # not list/tuple/set
    with patch("src.config.settings", mock_settings):
        result = check_denylist_load(tmp_path)
    assert result is False


def test_check_denylist_load_import_error(tmp_path):
    """Covers lines 98-100: exception handler when settings import fails."""
    from src.setup_check import check_denylist_load

    with patch.dict("sys.modules", {"src.config": None}):
        result = check_denylist_load(tmp_path)
    assert result is False


# ── check_directories OSError paths ──────────────────────────────────────────

def test_check_directories_oserror_mkdir(tmp_path):
    """Covers lines 132-134: OSError when creating missing directory."""
    with patch.object(Path, "mkdir", side_effect=OSError("permission denied")):
        result = check_directories(tmp_path)
    assert result is False


def test_check_directories_write_test_fails(tmp_path):
    """Covers lines 147-149: OSError when write-testing output dir."""
    for d in ["src", "eval", "output", "output/audit"]:
        (tmp_path / d).mkdir(parents=True, exist_ok=True)
    with patch.object(Path, "touch", side_effect=OSError("read-only fs")):
        result = check_directories(tmp_path)
    assert result is False


# ── check_cache_access OSError paths ─────────────────────────────────────────

def test_check_cache_access_mkdir_oserror(tmp_path):
    """Covers lines 161-163: OSError when creating .cache directory."""
    with patch.object(Path, "mkdir", side_effect=OSError("permission denied")):
        result = check_cache_access(tmp_path)
    assert result is False


def test_check_cache_access_write_fails(tmp_path):
    """Covers lines 172-174: OSError when writing test file in cache dir."""
    (tmp_path / ".cache").mkdir()
    with patch.object(Path, "write_text", side_effect=OSError("read-only fs")):
        result = check_cache_access(tmp_path)
    assert result is False


# ── check_logging_handlers: no-handlers warning ───────────────────────────────

def test_check_logging_handlers_no_handlers():
    """Covers lines 184-186: warning path when root logger has no handlers."""
    import logging

    root = logging.getLogger()
    saved = root.handlers[:]
    try:
        for h in saved:
            root.removeHandler(h)
        result = check_logging_handlers()
        assert result is True  # still returns True
    finally:
        for h in saved:
            root.addHandler(h)


# ── main() paths ──────────────────────────────────────────────────────────────

def test_main_json_mode_outputs_json(monkeypatch, capsys):
    """Covers lines 267-277: JSON output mode in main()."""
    from src.setup_check import main

    monkeypatch.setattr(sys, "argv", ["setup_check", "--json"])
    with pytest.raises(SystemExit):
        main()
    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert "status" in data
    assert "checks" in data
    assert "version" in data


def test_main_json_mode_check_exception(monkeypatch, capsys):
    """Covers lines 261-265: exception handler inside main() check loop."""
    from src.setup_check import main

    monkeypatch.setattr(sys, "argv", ["setup_check", "--json"])
    with patch("src.setup_check.check_python_version", side_effect=RuntimeError("boom")):
        with pytest.raises(SystemExit) as exc:
            main()
    assert exc.value.code == 1
    data = json.loads(capsys.readouterr().out)
    assert "ERROR" in data["checks"].get("python_version", "")


def test_main_non_json_mode(monkeypatch):
    """Covers lines 222-223 and 279-285: non-JSON mode branch in main()."""
    from src.setup_check import main

    monkeypatch.setattr(sys, "argv", ["setup_check"])
    with pytest.raises(SystemExit):
        main()
