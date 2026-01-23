"""
Integration tests for case_pack error handling, ErrorContext, and exit code mapping.

Tests verify:
- Error exceptions are raised with correct exit codes
- ErrorContext contains expected stable fields
- Exit code mapping follows policy (SUCCESS=0, CONFIG=2, IO=11, etc.)
- Error paths execute without side effects (tmp_path isolation)

Coverage Target: case_pack.py error handling paths (80-120 lines)
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Import case_pack for testing
from src.case_pack import (
    _main_impl,
    build_case_pack,
    main,
)

# Import errors module for exception types and exit codes
from src.errors import (
    ConfigError,
    ErrorContext,
    ExitCode,
    FileAccessError,
    FileSystemError,
    IntegrityError,
    MissingFileError,
)


class TestCasePackConfigErrors:
    """Test configuration errors and exit code 2 (CONFIG_ERROR)."""

    def test_missing_case_id_raises_config_error(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        """Missing --case-id and --from-msg raises SystemExit with code 2 (argparse)."""
        ssot_root = tmp_path / "ssot"
        ssot_root.mkdir()

        # Mock sys.argv to simulate missing case_id
        test_args = [
            "case_pack.py",
            "--ssot-root",
            str(ssot_root),
        ]
        monkeypatch.setattr(sys, "argv", test_args)

        # argparse raises SystemExit(2) for missing required arguments
        with pytest.raises(SystemExit) as exc_info:
            _main_impl()

        # Verify exit code 2 (CONFIG_ERROR convention from argparse)
        assert exc_info.value.code == 2

    def test_main_wrapper_catches_config_error_and_returns_exit_code(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ):
        """main() wrapper catches SystemExit from argparse and re-raises."""
        ssot_root = tmp_path / "ssot"
        ssot_root.mkdir()

        # Mock sys.argv to simulate missing case_id
        test_args = [
            "case_pack.py",
            "--ssot-root",
            str(ssot_root),
        ]
        monkeypatch.setattr(sys, "argv", test_args)

        # argparse raises SystemExit(2), main() doesn't catch SystemExit
        with pytest.raises(SystemExit) as exc_info:
            main()

        # Verify exit code 2 (CONFIG_ERROR from argparse)
        assert exc_info.value.code == 2


class TestCasePackIOErrors:
    """Test I/O errors and exit code 11 (IO_ERROR)."""

    def test_missing_ssot_root_raises_file_access_error(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        """Missing SSOT root directory triggers MissingFileError."""
        # Use non-existent SSOT root (don't create it)
        ssot_root = tmp_path / "nonexistent_ssot"
        out_dir = tmp_path / "output"
        out_dir.mkdir()

        # Attempt to build case pack without creating ssot_root
        # This should fail early with MissingFileError
        with pytest.raises(MissingFileError):
            build_case_pack(
                case_id="test_case_001",
                ssot_root=ssot_root,
                out_dir=out_dir,
                include_statepack=False,
                pdf=False,
            )

    def test_main_wrapper_catches_io_error_and_returns_exit_code(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        """main() wrapper catches ValueError (missing case) and returns exit code."""
        ssot_root = tmp_path / "ssot"
        ssot_root.mkdir()
        registers_dir = ssot_root / "registers"
        registers_dir.mkdir()

        # Create legal_cases.csv that references non-existent case
        legal_cases_csv = registers_dir / "legal_cases.csv"
        legal_cases_csv.write_text(
            "id,authority,aktenzeichen,deadline,doc_type,created_at,artifact_path,source,extra_paths,status\n",
            encoding="utf-8",
        )

        # Mock sys.argv for case that doesn't exist
        test_args = [
            "case_pack.py",
            "--case-id",
            "nonexistent_case",
            "--ssot-root",
            str(ssot_root),
            "--out",
            str(tmp_path / "output"),
        ]
        monkeypatch.setattr(sys, "argv", test_args)

        # Capture context passed into wrap_exception to verify function_name key
        captured: dict[str, ErrorContext | None] = {"ctx": None}

        def fake_wrap_exception(
            exception: Exception, message: object, *, error_class=None, exit_code=None, context=None
        ):
            captured["ctx"] = context

            class Dummy:
                def __init__(self, code: int, msg: object) -> None:
                    self.exit_code = code
                    self.message = str(msg)

            return Dummy(exit_code or ExitCode.GENERAL_ERROR, message)

        monkeypatch.setattr("src.case_pack.wrap_exception", fake_wrap_exception)

        exit_code = main()

        # Verify exit code and ErrorContext mapping
        assert exit_code == ExitCode.GENERAL_ERROR
        assert captured["ctx"] is not None
        assert captured["ctx"].function_name == "case_pack_main"


class TestErrorContextStableFields:
    """Test ErrorContext contains expected stable fields."""

    def test_error_context_has_stable_keys(self):
        """ErrorContext dataclass has expected fields (not testing volatile strings)."""
        # Create ErrorContext with all stable fields
        ctx = ErrorContext(
            file_path="test_file.py",
            line_number=42,
            function_name="test_function",
            affected_data={"key": "value"},
        )

        # Verify stable fields exist (not checking exact string values)
        assert ctx.file_path == "test_file.py"
        assert ctx.line_number == 42
        assert ctx.function_name == "test_function"
        assert ctx.affected_data == {"key": "value"}

        # Verify to_dict() contains expected keys
        ctx_dict = ctx.to_dict()
        expected_keys = {
            "file_path",
            "line_number",
            "function_name",
            "affected_data",
            "original_exception_type",
            "original_exception_msg",
        }
        assert expected_keys.issubset(set(ctx_dict.keys()))

    def test_config_error_preserves_error_context(self):
        """ConfigError preserves ErrorContext across exception chain."""
        ctx = ErrorContext(
            function_name="test_operation",
            affected_data={"test_key": "test_value"},
        )

        # Raise ConfigError with context
        with pytest.raises(ConfigError) as exc_info:
            raise ConfigError("Test config error", context=ctx)

        # Verify context is preserved
        error = exc_info.value
        assert error.context is not None
        assert error.context.function_name == "test_operation"
        assert error.context.affected_data == {"test_key": "test_value"}

        # Verify exit code is CONFIG_ERROR (2)
        assert error.exit_code == ExitCode.CONFIG_ERROR
        assert error.exit_code == 2


class TestExitCodeMapping:
    """Test exit code constants match policy."""

    def test_exit_code_enum_values(self):
        """Verify ExitCode enum matches documented policy."""
        # Standard Unix exit codes
        assert ExitCode.SUCCESS == 0
        assert ExitCode.GENERAL_ERROR == 1
        assert ExitCode.CONFIG_ERROR == 2

        # Custom application exit codes (as documented in errors.py)
        assert ExitCode.VALIDATION_ERROR == 3
        assert ExitCode.INTEGRITY_ERROR == 4
        assert ExitCode.RUNTIME_ERROR == 5
        assert ExitCode.COMPLIANCE_ERROR == 10
        assert ExitCode.IO_ERROR == 11

    def test_error_classes_have_correct_exit_codes(self):
        """Verify error classes default to correct exit codes."""
        # ConfigError should have exit code 2
        config_err = ConfigError("test")
        assert config_err.exit_code == ExitCode.CONFIG_ERROR
        assert config_err.exit_code == 2

        # IntegrityError should have exit code 4
        integrity_err = IntegrityError("test")
        assert integrity_err.exit_code == ExitCode.INTEGRITY_ERROR
        assert integrity_err.exit_code == 4

        # FileSystemError should have exit code 11
        io_err = FileSystemError("test")
        assert io_err.exit_code == ExitCode.IO_ERROR
        assert io_err.exit_code == 11


class TestCasePackIntegrationErrorFlow:
    """Integration test: Full case pack flow with intentional errors."""

    def test_case_pack_integration_missing_registry(self, tmp_path: Path):
        """Integration: Case pack fails gracefully when registry is missing."""
        ssot_root = tmp_path / "ssot"
        ssot_root.mkdir()
        # Deliberately omit registers/ directory

        out_dir = tmp_path / "output"
        out_dir.mkdir()

        # Attempt to build case pack (should fail with MissingFileError or FileSystemError)
        with pytest.raises((MissingFileError, FileSystemError, FileAccessError)):
            build_case_pack(
                case_id="test_case",
                ssot_root=ssot_root,
                out_dir=out_dir,
                include_statepack=False,
                pdf=False,
            )

    def test_case_pack_integration_invalid_case_id(self, tmp_path: Path):
        """Integration: Case pack fails when case_id not found in registry."""
        ssot_root = tmp_path / "ssot"
        ssot_root.mkdir()
        registers_dir = ssot_root / "registers"
        registers_dir.mkdir()

        # Create empty legal_cases.csv
        legal_cases_csv = registers_dir / "legal_cases.csv"
        legal_cases_csv.write_text(
            "id,authority,aktenzeichen,deadline,doc_type,created_at,artifact_path,source,extra_paths,status\n",
            encoding="utf-8",
        )

        out_dir = tmp_path / "output"
        out_dir.mkdir()

        # Attempt to build case pack with non-existent case_id
        with pytest.raises(ValueError) as exc_info:
            build_case_pack(
                case_id="nonexistent_case_id",
                ssot_root=ssot_root,
                out_dir=out_dir,
                include_statepack=False,
                pdf=False,
            )

        # Verify error message contains case ID reference
        assert "not found" in str(exc_info.value).lower() or "nonexistent" in str(exc_info.value).lower()
