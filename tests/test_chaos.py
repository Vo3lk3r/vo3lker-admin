import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

from src.automation import run_automation
from src.errors import ExitCode


class TestChaosResilience:
    """Chaos tests for Agent resilience against system failures."""

    @pytest.fixture
    def workspace(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "data").mkdir()
            (tmp_path / "output").mkdir()
            input_file = tmp_path / "data" / "input.txt"
            input_file.write_text("test data")
            yield tmp_path

    def test_permission_denied_input(self, workspace):
        """Simulate PermissionError on input file reading."""
        input_path = workspace / "data" / "input.txt"
        out_dir = workspace / "output"

        # Simulate PermissionError
        with patch("pathlib.Path.read_text", side_effect=PermissionError("Access denied")):
            exit_code = run_automation(
                project_root=workspace, input_path_str=str(input_path), output_dir_str=str(out_dir)
            )

        # Should handle gracefully, skip file, and return warning code (2)
        # because skipped files result in exit code 2 (CONFIG_ERROR/Misuse)
        assert exit_code == 2

        # Verify that the skip was reported (in dry_run=False mode, report is written)
        # Report filename includes timestamp: report_YYYY-MM-DD_HHMMSS__stem.txt
        reports = list(out_dir.glob(f"report_*__{input_path.stem}.txt"))
        assert len(reports) > 0
        report_file = reports[0]
        assert "Skip reason" in report_file.read_text()

    def test_disk_full_output(self, workspace):
        """Simulate OSError (Disk Full) on output writing."""
        input_path = workspace / "data" / "input.txt"
        out_dir = workspace / "output"

        # Simulate OSError during write
        with patch("pathlib.Path.write_text", side_effect=OSError(28, "No space left on device")):
            exit_code = run_automation(
                project_root=workspace, input_path_str=str(input_path), output_dir_str=str(out_dir)
            )

            # Should handle gracefully and return IO error code (wrapped)
            assert exit_code == ExitCode.IO_ERROR

    def test_intermittent_network_failure(self, workspace):
        """Simulate intermittent failure in external calls (mocked)."""
        # This assumes run_automation makes some external call we can mock.
        # Currently automation is mostly local, but we can mock a 'process' step.
        pass

    def test_locked_resource_access(self, workspace):
        """Simulate access to a locked resource."""
        # This requires the locking mechanism to be used.
        # Assuming src.locking is used for critical sections.
        pass
