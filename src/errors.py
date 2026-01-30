"""
Error Taxonomy for vo3lkr Automation Orchestrator.

Comprehensive typed exception hierarchy mapping all error conditions to:
- Structured error types (ConfigError, ValidationError, IntegrityError, etc.)
- Exit codes (0-2 for success variants, 1-127 for errors)
- Error categories (Config, Validation, Runtime, Compliance)
- Traceable error contexts (file paths, line numbers, affected data)

Usage Example:
    from src.errors import ConfigError, ExitCode

    try:
        config = load_config()
    except ConfigError as e:
        print(f"Config error: {e}")
        sys.exit(e.exit_code)  # Exit with 2
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any

from src.cli_exit_codes import ExitCode


class ErrorCategory(IntEnum):
    """Categorize errors by domain."""

    CONFIG = 1
    VALIDATION = 2
    INTEGRITY = 3
    RUNTIME = 4
    COMPLIANCE = 5
    IO = 6
    STATE = 7
    DEPENDENCY = 8
    LLM = 9
    UNKNOWN = 127


@dataclass(frozen=True)
class ErrorContext:
    """Context information for errors (frozen for immutability)."""

    file_path: str | None = None
    line_number: int | None = None
    function_name: str | None = None
    affected_data: dict[str, Any] | None = None
    original_exception: Exception | None = None
    custom_fields: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert context to dict for logging/reporting."""
        return {
            "file_path": self.file_path,
            "line_number": self.line_number,
            "function_name": self.function_name,
            "affected_data": self.affected_data,
            "original_exception_type": type(self.original_exception).__name__ if self.original_exception else None,
            "original_exception_msg": str(self.original_exception) if self.original_exception else None,
            **self.custom_fields,
        }


class Vo3lk3rError(Exception):
    """Base exception for all vo3lkr automation errors.

    Provides:
    - Structured error messages
    - Exit codes following Unix conventions
    - Error categorization
    - Context tracking (file, line, function, affected data)
    - Chainable exception support
    """

    category: ErrorCategory = ErrorCategory.UNKNOWN
    exit_code: ExitCode = ExitCode.GENERAL_ERROR

    def __init__(
        self,
        message: str,
        *,
        exit_code: ExitCode | int | None = None,
        category: ErrorCategory | int | None = None,
        context: ErrorContext | None = None,
        details: dict[str, Any] | None = None,
    ):
        """Initialize error with structured information.

        Args:
            message: Human-readable error message
            exit_code: Override default exit code for this instance
            category: Override default category for this instance
            context: ErrorContext with file/line/function info
            details: Additional structured details (logged but not in message)
        """
        super().__init__(message)
        self.message = message
        self.context = context or ErrorContext()
        self.details = details or {}

        # Allow instance-level override of class defaults
        if exit_code is not None:
            self.exit_code = ExitCode(exit_code) if isinstance(exit_code, int) else exit_code

        if category is not None:
            self.category = ErrorCategory(category) if isinstance(category, int) else category

    def __str__(self) -> str:
        """User-friendly error message."""
        return self.message

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return (
            f"{self.__class__.__name__}("
            f"message={self.message!r}, "
            f"exit_code={self.exit_code.name}, "
            f"category={self.category.name})"
        )

    def to_dict(self) -> dict[str, Any]:
        """Convert error to structured dict for JSON logging."""
        return {
            "error_type": self.__class__.__name__,
            "message": self.message,
            "exit_code": int(self.exit_code),
            "category": self.category.name,
            "context": self.context.to_dict(),
            "details": self.details,
        }


# ============================================================================
# Configuration Errors (Exit Code 2)
# ============================================================================


class ConfigError(Vo3lk3rError):
    """Configuration loading or validation failed."""

    category = ErrorCategory.CONFIG
    exit_code = ExitCode.CONFIG_ERROR


class ConfigNotFoundError(ConfigError):
    """Required configuration file or setting missing."""

    pass


class ConfigInvalidError(ConfigError):
    """Configuration is malformed or invalid."""

    pass


class ConfigMissingFieldError(ConfigError):
    """Required configuration field is missing."""

    def __init__(self, field_name: str, *, context: ErrorContext | None = None, **kwargs):
        message = f"Missing required configuration field: {field_name}"
        super().__init__(message, context=context, **kwargs)
        self.field_name = field_name


# ============================================================================
# Validation Errors (Exit Code 3)
# ============================================================================


class ValidationError(Vo3lk3rError):
    """Data validation failed."""

    category = ErrorCategory.VALIDATION
    exit_code = ExitCode.VALIDATION_ERROR


class SchemaValidationError(ValidationError):
    """JSON schema validation failed."""

    def __init__(self, schema_name: str, reason: str, *, context: ErrorContext | None = None, **kwargs):
        message = f"Schema validation failed for {schema_name}: {reason}"
        super().__init__(message, context=context, **kwargs)
        self.schema_name = schema_name
        self.reason = reason


class TypeValidationError(ValidationError):
    """Type validation failed."""

    def __init__(self, field_name: str, expected: str, actual: str, *, context: ErrorContext | None = None, **kwargs):
        message = f"Type validation failed for {field_name}: expected {expected}, got {actual}"
        super().__init__(message, context=context, **kwargs)
        self.field_name = field_name
        self.expected = expected
        self.actual = actual


class RangeValidationError(ValidationError):
    """Value is out of valid range."""

    def __init__(
        self,
        field_name: str,
        min_val: Any = None,
        max_val: Any = None,
        actual: Any = None,
        *,
        context: ErrorContext | None = None,
        **kwargs,
    ):
        bounds = []
        if min_val is not None:
            bounds.append(f">= {min_val}")
        if max_val is not None:
            bounds.append(f"<= {max_val}")
        bounds_str = " and ".join(bounds) if bounds else "valid range"
        message = f"Validation failed for {field_name}: expected {bounds_str}, got {actual}"
        super().__init__(message, context=context, **kwargs)
        self.field_name = field_name
        self.min_val = min_val
        self.max_val = max_val
        self.actual = actual


# ============================================================================
# Integrity Errors (Exit Code 4)
# ============================================================================


class IntegrityError(Vo3lk3rError):
    """Data integrity check failed."""

    category = ErrorCategory.INTEGRITY
    exit_code = ExitCode.INTEGRITY_ERROR


class HashMismatchError(IntegrityError):
    """SHA256 hash does not match expected value."""

    def __init__(self, file_path: str, expected: str, actual: str, *, context: ErrorContext | None = None, **kwargs):
        message = f"Hash mismatch for {file_path}: expected {expected[:8]}..., got {actual[:8]}..."
        super().__init__(message, context=context, **kwargs)
        self.file_path = file_path
        self.expected = expected
        self.actual = actual


class ManifestInvalidError(IntegrityError):
    """Manifest file is invalid or corrupted."""

    def __init__(self, manifest_path: str, reason: str, *, context: ErrorContext | None = None, **kwargs):
        message = f"Invalid manifest {manifest_path}: {reason}"
        super().__init__(message, context=context, **kwargs)
        self.manifest_path = manifest_path
        self.reason = reason


class MissingArtifactError(IntegrityError):
    """Expected artifact file is missing."""

    def __init__(self, artifact_path: str, expected_by: str = "", *, context: ErrorContext | None = None, **kwargs):
        source = f" (expected by {expected_by})" if expected_by else ""
        message = f"Missing artifact: {artifact_path}{source}"
        super().__init__(message, context=context, **kwargs)
        self.artifact_path = artifact_path
        self.expected_by = expected_by


# ============================================================================
# Runtime Errors (Exit Code 5)
# ============================================================================


class AutomationRuntimeError(Vo3lk3rError):
    """Runtime execution failed (rename to avoid shadowing builtin)."""

    category = ErrorCategory.RUNTIME
    exit_code = ExitCode.RUNTIME_ERROR


class ExecutionError(AutomationRuntimeError):
    """Command or task execution failed."""

    def __init__(
        self, command: str, exit_code: int, stderr: str = "", *, context: ErrorContext | None = None, **kwargs
    ):
        message = f"Execution failed: {command} (exit code {exit_code})"
        if stderr:
            message += f"\n  stderr: {stderr[:200]}"
        super().__init__(message, context=context, **kwargs)
        self.command = command
        self.exit_code_from_command = exit_code
        self.stderr = stderr


class TimeoutExceededError(AutomationRuntimeError):
    """Operation timed out."""

    def __init__(self, operation: str, timeout_seconds: float, *, context: ErrorContext | None = None, **kwargs):
        message = f"Timeout: {operation} exceeded {timeout_seconds}s"
        super().__init__(message, context=context, **kwargs)
        self.operation = operation
        self.timeout_seconds = timeout_seconds


# ============================================================================
# Compliance Errors (Exit Code 10)
# ============================================================================


class ComplianceError(Vo3lk3rError):
    """Compliance check failed."""

    category = ErrorCategory.COMPLIANCE
    exit_code = ExitCode.COMPLIANCE_ERROR


class GuardrailViolationError(ComplianceError):
    """Guardrail policy violated."""

    def __init__(self, guardrail_name: str, reason: str, *, context: ErrorContext | None = None, **kwargs):
        message = f"Guardrail violation '{guardrail_name}': {reason}"
        super().__init__(message, context=context, **kwargs)
        self.guardrail_name = guardrail_name
        self.reason = reason


class AuditTrailError(ComplianceError):
    """Audit trail validation failed."""

    def __init__(self, expected: str, actual: str, *, context: ErrorContext | None = None, **kwargs):
        message = f"Audit trail mismatch: expected {expected}, got {actual}"
        super().__init__(message, context=context, **kwargs)
        self.expected = expected
        self.actual = actual


# ============================================================================
# IO Errors (Exit Code 11)
# ============================================================================


class FileSystemError(Vo3lk3rError):
    """File or I/O operation failed."""

    category = ErrorCategory.IO
    exit_code = ExitCode.IO_ERROR


class MissingFileError(FileSystemError):
    """Required file not found."""

    def __init__(
        self, file_path: str, expected_description: str = "", *, context: ErrorContext | None = None, **kwargs
    ):
        desc = f" ({expected_description})" if expected_description else ""
        message = f"File not found: {file_path}{desc}"
        super().__init__(message, context=context, **kwargs)
        self.file_path = file_path
        self.expected_description = expected_description


class FileAccessError(FileSystemError):
    """Cannot read or write file (permissions, locks, etc)."""

    def __init__(self, file_path: str, operation: str, reason: str, *, context: ErrorContext | None = None, **kwargs):
        message = f"Cannot {operation} {file_path}: {reason}"
        super().__init__(message, context=context, **kwargs)
        self.file_path = file_path
        self.operation = operation
        self.reason = reason


class DirectoryNotFoundError(FileSystemError):
    """Required directory not found."""

    def __init__(self, dir_path: str, *, context: ErrorContext | None = None, **kwargs):
        message = f"Directory not found: {dir_path}"
        super().__init__(message, context=context, **kwargs)
        self.dir_path = dir_path


# ============================================================================
# State Errors (Exit Code 13)
# ============================================================================


class StateError(Vo3lk3rError):
    """Application or data state is invalid."""

    category = ErrorCategory.STATE
    exit_code = ExitCode.STATE_ERROR


class InvalidStateTransitionError(StateError):
    """Cannot transition to requested state."""

    def __init__(
        self, from_state: str, to_state: str, reason: str = "", *, context: ErrorContext | None = None, **kwargs
    ):
        msg = f"Invalid state transition: {from_state} → {to_state}"
        if reason:
            msg += f" ({reason})"
        super().__init__(msg, context=context, **kwargs)
        self.from_state = from_state
        self.to_state = to_state
        self.reason = reason


class DependencyError(StateError):
    """Required dependency missing or unavailable."""

    def __init__(self, dependency_name: str, reason: str = "", *, context: ErrorContext | None = None, **kwargs):
        msg = f"Dependency missing: {dependency_name}"
        if reason:
            msg += f" ({reason})"
        super().__init__(msg, context=context, **kwargs)
        self.dependency_name = dependency_name
        self.reason = reason


# ============================================================================
# Error Recovery & Handling
# ============================================================================


def wrap_exception(
    exception: Exception,
    message: str,
    *,
    error_class: type[Vo3lk3rError] = Vo3lk3rError,
    exit_code: ExitCode | int | None = None,
    context: ErrorContext | None = None,
) -> Vo3lk3rError:
    """Wrap a generic exception as Vo3lk3rError for consistent handling.

    Usage:
        try:
            value = json.loads(text)
        except json.JSONDecodeError as e:
            raise wrap_exception(
                e,
                "Failed to parse JSON",
                error_class=ConfigInvalidError,
                context=ErrorContext(file_path="config.json")
            )
    """
    if context is None:
        context = ErrorContext(original_exception=exception)
    else:
        # Create new context with original exception if not already set
        if context.original_exception is None:
            context = ErrorContext(
                file_path=context.file_path,
                line_number=context.line_number,
                function_name=context.function_name,
                affected_data=context.affected_data,
                original_exception=exception,
                custom_fields=context.custom_fields,
            )

    return error_class(
        message,
        exit_code=exit_code or error_class.exit_code,
        context=context,
    )


# ============================================================================
# LLM Errors (Exit Code 14)
# ============================================================================


class LLMError(Vo3lk3rError):
    """Base class for LLM-related errors."""

    category = ErrorCategory.LLM
    exit_code = ExitCode.LLM_ERROR


class LLMTransientError(LLMError):
    """Errors that are temporary and should be retried (e.g. Rate Limit, Timeout)."""

    pass


class LLMLogicError(LLMError):
    """Errors that indicate a failure in reasoning or validation (should trigger Refactor)."""

    pass


# ============================================================================
# Exports
# ============================================================================

__all__ = [
    # Enums
    "ExitCode",
    "ErrorCategory",
    "ErrorContext",
    # Base
    "Vo3lk3rError",
    # Config (2)
    "ConfigError",
    "ConfigNotFoundError",
    "ConfigInvalidError",
    "ConfigMissingFieldError",
    # Validation (3)
    "ValidationError",
    "SchemaValidationError",
    "TypeValidationError",
    "RangeValidationError",
    # Integrity (4)
    "IntegrityError",
    "HashMismatchError",
    "ManifestInvalidError",
    "MissingArtifactError",
    # Runtime (5)
    "AutomationRuntimeError",
    "ExecutionError",
    "TimeoutExceededError",
    # Compliance (10)
    "ComplianceError",
    "GuardrailViolationError",
    "AuditTrailError",
    # IO (11)
    "FileSystemError",
    "MissingFileError",
    "FileAccessError",
    "DirectoryNotFoundError",
    # State (13)
    "StateError",
    "InvalidStateTransitionError",
    "DependencyError",
    # LLM (14)
    "LLMError",
    "LLMTransientError",
    "LLMLogicError",
    # Recovery
    "wrap_exception",
]
