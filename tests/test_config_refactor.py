from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.automation import _is_denied
from src.compliance.inventory import build_inventory
from src.config import load_settings
from src.errors import ComplianceError


def test_config_denylist_defaults():
    """Verify that default denylist contains critical folders per SAFETY.md §1."""
    settings = load_settings()
    assert "output" in settings.denylist
    assert ".git" in settings.denylist
    assert ".venv" in settings.denylist
    assert "venv" in settings.denylist
    assert "node_modules" in settings.denylist
    assert "dist" in settings.denylist
    assert "build" in settings.denylist
    assert ".pytest_cache" in settings.denylist
    assert ".mypy_cache" in settings.denylist
    assert "reports" in settings.denylist
    assert ".pyc" in settings.denylist_ext


def test_inventory_respects_config_denylist(tmp_path):
    """
    Verify that build_inventory respects the configured denylist.
    We'll add a custom folder to the denylist via mock and check it's ignored.
    """
    # Setup structure:
    # root/
    #   allowed/file.txt
    #   ignored_custom/file.txt

    (tmp_path / "allowed").mkdir()
    (tmp_path / "allowed" / "file.txt").write_text("ok")

    (tmp_path / "ignored_custom").mkdir()
    (tmp_path / "ignored_custom" / "file.txt").write_text("ignore me")

    # Mock settings to include "ignored_custom" in denylist
    mock_settings = MagicMock()
    mock_settings.denylist = {"ignored_custom", ".git"}
    mock_settings.denylist_ext = {".pyc"}

    with patch("src.compliance.inventory.settings", mock_settings):
        inv = build_inventory(tmp_path, tmp_path)

        # Check entries
        paths = [e["path_rel"] for e in inv["entries"]]

        # Should contain ./allowed/file.txt
        assert any("allowed/file.txt" in p for p in paths)

        # Should NOT contain ./ignored_custom/file.txt
        assert not any("ignored_custom/file.txt" in p for p in paths)


def test_automation_respects_config_denylist():
    """Verify _is_denied uses the configured denylist."""
    mock_settings = MagicMock()
    mock_settings.denylist = {"custom_deny"}

    with patch("src.automation.settings", mock_settings):
        # Should raise ComplianceError
        with pytest.raises(ComplianceError) as exc:
            _is_denied(Path("some/path/custom_deny/file.txt"))

        assert "Path in denylist" in str(exc.value)
        assert "custom_deny" in str(exc.value.context.affected_data["denylist"])

        # Should pass
        assert _is_denied(Path("some/safe/path.txt")) is False
