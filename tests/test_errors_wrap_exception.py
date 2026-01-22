from __future__ import annotations

from src.errors import (
    AuditTrailError,
    ConfigInvalidError,
    DependencyError,
    DirectoryNotFoundError,
    ErrorContext,
    ExecutionError,
    FileAccessError,
    GuardrailViolationError,
    HashMismatchError,
    InvalidStateTransitionError,
    ManifestInvalidError,
    MissingArtifactError,
    MissingFileError,
    RangeValidationError,
    SchemaValidationError,
    TimeoutExceededError,
    TypeValidationError,
    Vo3lk3rError,
    wrap_exception,
)


def test_wrap_exception_creates_context_when_missing():
    source_exc = ValueError("bad")
    wrapped = wrap_exception(source_exc, "failed parsing")

    assert isinstance(wrapped, Vo3lk3rError)
    assert wrapped.context.original_exception is source_exc
    assert wrapped.message == "failed parsing"


def test_wrap_exception_preserves_existing_original_exception():
    original_exc = RuntimeError("root cause")
    ctx = ErrorContext(file_path="/tmp/file", original_exception=original_exc)
    new_exc = KeyError("missing")

    wrapped = wrap_exception(new_exc, "failed config", error_class=ConfigInvalidError, context=ctx)

    assert isinstance(wrapped, ConfigInvalidError)
    assert wrapped.context.original_exception is original_exc
    assert wrapped.context.file_path == "/tmp/file"
    assert wrapped.exit_code == ConfigInvalidError.exit_code


def test_wrap_exception_clones_context_when_original_missing():
    ctx = ErrorContext(file_path="/x/y", function_name="func")
    wrapped = wrap_exception(RuntimeError("oops"), "msg", error_class=ConfigInvalidError, context=ctx)
    assert wrapped.context.original_exception is not None
    assert wrapped.context.file_path == "/x/y"


def test_error_subclasses_messages_and_repr():
    errors = [
        SchemaValidationError("schema", "bad"),
        TypeValidationError("field", "str", "int"),
        RangeValidationError("field", min_val=1, max_val=3, actual=5),
        HashMismatchError("file", "a" * 64, "b" * 64),
        ManifestInvalidError("manifest.json", "broken"),
        MissingArtifactError("artifact.txt", expected_by="system"),
        ExecutionError("cmd", 1, stderr="fail"),
        TimeoutExceededError("op", 0.1),
        GuardrailViolationError("gr", "reason"),
        AuditTrailError("expected", "actual"),
        MissingFileError("missing.txt", "desc"),
        FileAccessError("path.txt", "read", "denied"),
        DirectoryNotFoundError("/missing"),
        InvalidStateTransitionError("a", "b", "why"),
        DependencyError("dep", "needed"),
    ]

    for err in errors:
        text = repr(err)
        as_dict = err.to_dict()
        assert err.message in str(err)
        assert err.__class__.__name__ in text
        assert as_dict["message"] == err.message
