from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

try:
    from src.tracing import get_tracer

    _tracer = get_tracer(__name__)
    _tracing_available = True
except Exception:
    _tracer = None
    _tracing_available = False

from src.errors import (
    ComplianceError,
    ErrorContext,
    FileAccessError,
    IOError_,
    wrap_exception,
)

_DENYLIST = {"output", "out", "backup", ".venv", "__pycache__", ".git"}


def _is_denied(path: Path) -> bool:
    """Check if path is in denylist; raise ComplianceError if denied."""
    if any(part in _DENYLIST for part in path.parts):
        ctx = ErrorContext(
            file_path=str(path),
            function_name="_is_denied",
            affected_data={"denylist": sorted(_DENYLIST)},
        )
        raise ComplianceError(
            f"Path in denylist: {path}",
            context=ctx,
        )
    return False


def _iter_txt_files(path: Path) -> Iterable[Path]:
    if path.is_file():
        if path.suffix.lower() == ".txt":
            yield path
        return
    if path.is_dir():
        yield from sorted(path.glob("*.txt"))


def _write_report(out_dir: Path, stem: str, content: str) -> Path:
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    report_path = out_dir / f"report_{stamp}__{stem}.txt"
    report_path.write_text(content, encoding="utf-8")
    return report_path


def run_automation(
    *,
    project_root: Path,
    input_path_str: str,
    output_dir_str: str,
    zip_enabled: bool | None = None,
    dry_run: bool = False,
) -> int:
    """Run automation with comprehensive error handling.

    Args:
        project_root: Project root directory
        input_path_str: Input file/directory path
        output_dir_str: Output directory path
        zip_enabled: Optional zip flag
        dry_run: If True, do not write output files

    Returns:
        Exit code (0=success, other=error)
    """
    _ = project_root
    _ = zip_enabled
    input_path = Path(input_path_str)
    out_dir = Path(output_dir_str)

    try:
        # Start tracing span for entire automation run
        if _tracing_available and _tracer:
            with _tracer.start_as_current_span("run_automation") as span:
                span.set_attribute("input_path", str(input_path))
                span.set_attribute("output_dir", str(out_dir))
                span.set_attribute("zip_enabled", zip_enabled or False)
                span.set_attribute("dry_run", dry_run)
                return _run_automation_impl(input_path, out_dir, dry_run=dry_run)
        else:
            return _run_automation_impl(input_path, out_dir, dry_run=dry_run)
    except ComplianceError as e:
        if _tracing_available and _tracer:
            with _tracer.start_as_current_span("error_handler") as span:
                span.set_attribute("error_type", "ComplianceError")
                span.set_attribute("message", e.message)
                span.record_exception(e)
        return e.exit_code
    except FileAccessError as e:
        if _tracing_available and _tracer:
            with _tracer.start_as_current_span("error_handler") as span:
                span.set_attribute("error_type", "FileAccessError")
                span.set_attribute("message", e.message)
                span.record_exception(e)
        return e.exit_code
    except Exception as e:
        # Wrap unexpected errors
        ctx = ErrorContext(
            function_name="run_automation",
            affected_data={"input_path": str(input_path)},
        )
        wrapped = wrap_exception(e, f"{type(e).__name__}: {e}", error_class=IOError_, context=ctx)
        if _tracing_available and _tracer:
            with _tracer.start_as_current_span("error_handler") as span:
                span.set_attribute("error_type", type(wrapped).__name__)
                span.record_exception(wrapped)
        return wrapped.exit_code


def _run_automation_impl(input_path: Path, out_dir: Path, dry_run: bool = False) -> int:
    """Implementation of run_automation (separated for tracing wrapper).

    Args:
        input_path: Input file/directory
        out_dir: Output directory
        dry_run: If True, do not write output files

    Returns:
        Exit code
    """
    # Check for denied paths (raises ComplianceError)
    try:
        _is_denied(input_path)
    except ComplianceError:
        raise  # Re-raise to be caught by wrapper

    if not dry_run:
        out_dir.mkdir(parents=True, exist_ok=True)

    files = list(_iter_txt_files(input_path))

    if _tracing_available and _tracer:
        with _tracer.start_as_current_span("scan_files") as span:
            span.set_attribute("file_count", len(files))

    if not files:
        return 0

    skipped = 0
    for fpath in files:
        if _tracing_available and _tracer:
            with _tracer.start_as_current_span("process_file") as span:
                span.set_attribute("file_name", fpath.name)
                span.set_attribute("file_path", str(fpath))
                try:
                    text = fpath.read_text(encoding="utf-8")
                    span.set_attribute("char_count", len(text))
                    span.set_attribute("status", "success")
                except PermissionError as exc:
                    skipped += 1
                    span.set_attribute("status", "permission_error")
                    span.set_attribute("error_type", type(exc).__name__)
                    ctx = ErrorContext(
                        file_path=str(fpath),
                        function_name="_run_automation_impl",
                    )
                    err = wrap_exception(exc, f"{type(exc).__name__}: {exc}", error_class=IOError_, context=ctx)
                    content = f"Skip reason: {err.message}\n"
                    if not dry_run:
                        _write_report(out_dir, fpath.stem, content)
                    span.record_exception(exc)
                    continue
                except FileNotFoundError as exc:
                    skipped += 1
                    span.set_attribute("status", "not_found")
                    ctx = ErrorContext(file_path=str(fpath), function_name="_run_automation_impl")
                    err = wrap_exception(exc, f"{type(exc).__name__}: {exc}", error_class=IOError_, context=ctx)
                    content = f"Skip reason: {err.message}\n"
                    if not dry_run:
                        _write_report(out_dir, fpath.stem, content)
                    span.record_exception(exc)
                    continue
                except Exception as exc:
                    skipped += 1
                    span.set_attribute("status", "error")
                    span.set_attribute("error_type", type(exc).__name__)
                    ctx = ErrorContext(file_path=str(fpath), function_name="_run_automation_impl")
                    err = wrap_exception(exc, f"{type(exc).__name__}: {exc}", error_class=IOError_, context=ctx)
                    content = f"Skip reason: {err.message}\n"
                    if not dry_run:
                        _write_report(out_dir, fpath.stem, content)
                    span.record_exception(exc)
                    continue
                content = f"OK\nCharacters: {len(text)}\n"
                if not dry_run:
                    _write_report(out_dir, fpath.stem, content)
        else:
            # Non-tracing path
            try:
                text = fpath.read_text(encoding="utf-8")
            except Exception as exc:
                skipped += 1
                ctx = ErrorContext(file_path=str(fpath), function_name="_run_automation_impl")
                err = wrap_exception(exc, f"{type(exc).__name__}: {exc}", error_class=IOError_, context=ctx)
                content = f"Skip reason: {err.message}\n"
                if not dry_run:
                    _write_report(out_dir, fpath.stem, content)
                continue
            content = f"OK\nCharacters: {len(text)}\n"
            if not dry_run:
                _write_report(out_dir, fpath.stem, content)

    return 2 if skipped else 0
