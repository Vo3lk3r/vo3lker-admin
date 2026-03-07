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
