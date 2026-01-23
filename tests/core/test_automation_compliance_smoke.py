from datetime import date
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.automation import _is_denied, _iter_txt_files
from src.compliance_snapshot import _parse_date, _safe_filename
from src.tracing import setup_tracing, trace_operation

# --- Tracing Tests ---


def test_tracing_context_manager():
    """Verify trace_operation yields a span and handles attributes."""
    # We don't want to actually export spans, so we can mock get_tracer or rely on no-op default
    with patch("src.tracing.get_tracer") as mock_get_tracer:
        mock_tracer = MagicMock()
        mock_span = MagicMock()
        mock_get_tracer.return_value = mock_tracer
        mock_tracer.start_as_current_span.return_value.__enter__.return_value = mock_span

        with trace_operation("test_op", {"key": "value"}) as span:
            assert span == mock_span
            span.set_attribute.assert_called_with("key", "value")


def test_tracing_setup_smoke():
    """Verify setup_tracing runs without error (smoke test)."""
    # This might try to connect to localhost, but logic handles unreachable endpoints gracefully
    try:
        setup_tracing(service_name="test_service")
    except Exception as e:
        pytest.fail(f"setup_tracing raised exception: {e}")


# --- Automation Tests ---


def test_automation_is_denied():
    """Verify _is_denied logic."""
    # Patch the settings object in src.automation module
    with patch("src.automation.settings") as mock_settings:
        mock_settings.denylist = ["denied_folder", ".git"]

        # Safe path
        assert _is_denied(Path("safe/folder/file.txt")) is False

        # Denied path (raises ComplianceError)
        from src.errors import ComplianceError

        with pytest.raises(ComplianceError):
            _is_denied(Path("safe/denied_folder/file.txt"))


def test_iter_txt_files(tmp_path):
    """Verify _iter_txt_files finds .txt files (shallow search)."""
    (tmp_path / "a.txt").touch()
    (tmp_path / "b.log").touch()
    (tmp_path / "subdir").mkdir()
    (tmp_path / "subdir" / "c.txt").touch()

    files = list(_iter_txt_files(tmp_path))
    filenames = [f.name for f in files]

    assert "a.txt" in filenames
    assert "b.log" not in filenames
    # Current implementation is non-recursive
    assert "c.txt" not in filenames


# --- Compliance Snapshot Tests ---


def test_safe_filename():
    """Verify filename sanitization."""
    assert _safe_filename("Normal-File.txt") == "Normal-File.txt"
    assert _safe_filename("File With Spaces") == "File_With_Spaces"
    assert _safe_filename("Invalid/Chars\\Here") == "Invalid_Chars_Here"


def test_parse_date():
    """Verify date parsing."""
    assert _parse_date("2023-01-01") == date(2023, 1, 1)
    with pytest.raises(ValueError):
        _parse_date("invalid-date")
