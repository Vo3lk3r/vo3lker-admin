from unittest.mock import patch

import pytest

from src.compliance.inventory import build_inventory
from src.errors import ExitCode, FileAccessError


def test_inventory_silent_failure_reproduction(tmp_path):
    """
    Simulates a PermissionError during inventory build.
    BEFORE FIX: This would return an entry with size=0 and empty sha256 (Silent Failure).
    AFTER FIX: This must raise FileAccessError (Fail-Fast).
    """
    # Setup: Create a dummy file
    test_file = tmp_path / "protected_file.txt"
    test_file.write_text("secret content")

    # Mock stat() to work fine (so we get to the open() call)
    # and mock open() to raise PermissionError
    with patch("pathlib.Path.stat") as mock_stat:
        mock_stat.return_value.st_size = 100
        mock_stat.return_value.st_mtime = 1234567890.0

        # We need to patch open() where it is used.
        # Since inventory.py uses 'open(fpath, "rb")', we patch builtins.open
        with patch("builtins.open", side_effect=PermissionError("Access denied")):
            # Expectation: Should raise FileAccessError with COMPLIANCE_ERROR exit code
            with pytest.raises(FileAccessError) as excinfo:
                build_inventory(tmp_path, tmp_path)

            # Verify the error details
            assert "Cannot read_bytes" in str(excinfo.value) or "Access denied" in str(excinfo.value)
            assert excinfo.value.exit_code == ExitCode.COMPLIANCE_ERROR
            assert excinfo.value.context.file_path == str(test_file)


def test_inventory_os_error_fail_fast(tmp_path):
    """
    Simulates an OSError (e.g. disk error) during inventory build.
    Must fail fast.
    """
    test_file = tmp_path / "corrupt_file.txt"
    test_file.write_text("corrupt content")

    with patch("pathlib.Path.stat") as mock_stat:
        mock_stat.return_value.st_size = 100
        mock_stat.return_value.st_mtime = 1234567890.0

        with patch("builtins.open", side_effect=OSError("Disk error")):
            with pytest.raises(FileAccessError) as excinfo:
                build_inventory(tmp_path, tmp_path)

            assert excinfo.value.exit_code == ExitCode.COMPLIANCE_ERROR
            assert "Disk error" in str(excinfo.value)
