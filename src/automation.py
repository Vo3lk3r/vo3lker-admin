from __future__ import annotations

import time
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

from src.config import settings
from src.errors import (
    ComplianceError,
    ErrorContext,
    FileAccessError,
    FileSystemError,
    MissingFileError,
    wrap_exception,
)
from src.run_context import run_context
from src.run_summary import save_run_summary
from src.shared_state import SharedStateManager
from src.version import __version__


def _is_denied(path: Path) -> bool:
    """Check if path is in denylist; raise ComplianceError if denied."""
    if any(part in settings.denylist for part in path.parts):
        ctx = ErrorContext(
            file_path=str(path),
            function_name="_is_denied",
            affected_data={"denylist": sorted(settings.denylist)},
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

    start_time = time.time()
    state = SharedStateManager()
    # Try to load existing state if it exists (though run_id separation usually prevents this)
    state_path = out_dir / "shared_state.json"
    if state_path.exists():
        state.load_from_file(state_path)

    exit_code = 0

    with run_context() as run_id:
        try:
            # Start tracing span for entire automation run
            if _tracing_available and _tracer:
                with _tracer.start_as_current_span("run_automation") as span:
                    span.set_attribute("version", __version__)
                    span.set_attribute("input_path", str(input_path))
                    span.set_attribute("output_dir", str(out_dir))
                    span.set_attribute("zip_enabled", zip_enabled or False)
                    span.set_attribute("dry_run", dry_run)
                    span.set_attribute("run_id", run_id)
                    exit_code = _run_automation_impl(input_path, out_dir, dry_run=dry_run, state=state)
            else:
                exit_code = _run_automation_impl(input_path, out_dir, dry_run=dry_run, state=state)
            return exit_code
        except ComplianceError as e:
            if _tracing_available and _tracer:
                with _tracer.start_as_current_span("error_handler") as span:
                    span.set_attribute("error_type", "ComplianceError")
                    span.set_attribute("message", e.message)
                    span.record_exception(e)
            exit_code = e.exit_code
            return exit_code
        except FileAccessError as e:
            if _tracing_available and _tracer:
                with _tracer.start_as_current_span("error_handler") as span:
                    span.set_attribute("error_type", "FileAccessError")
                    span.set_attribute("message", e.message)
                    span.record_exception(e)
            exit_code = e.exit_code
            return exit_code
        except Exception as e:
            import traceback

            traceback.print_exc()
            # Wrap unexpected errors
            ctx = ErrorContext(
                function_name="run_automation",
                affected_data={"input_path": str(input_path)},
            )
            wrapped = wrap_exception(e, f"{type(e).__name__}: {e}", error_class=FileSystemError, context=ctx)
            if _tracing_available and _tracer:
                with _tracer.start_as_current_span("error_handler") as span:
                    span.set_attribute("error_type", type(wrapped).__name__)
                    span.record_exception(wrapped)
            exit_code = wrapped.exit_code
            return exit_code
        finally:
            end_time = time.time()

            # Extract metrics from state
            files_total = state.get("autopilot.files_total") or 0
            files_processed = state.get("autopilot.files_processed") or 0

            save_run_summary(
                run_id=run_id,
                output_dir=out_dir,
                exit_code=exit_code,
                start_time=start_time,
                end_time=end_time,
                modules_executed=["automation"],
                input_files=files_total,
                processed_files=files_processed,
                config_snapshot={
                    "input": str(input_path),
                    "output": str(out_dir),
                    "dry_run": dry_run,
                    "zip_enabled": zip_enabled,
                },
            )


def _run_automation_impl(
    input_path: Path, out_dir: Path, dry_run: bool = False, state: SharedStateManager | None = None
) -> int:
    """Implementation of run_automation (separated for tracing wrapper).

    Args:
        input_path: Input file/directory
        out_dir: Output directory
        dry_run: If True, do not write output files
        state: Optional shared state manager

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

    # Initialize Shared State
    state_path = out_dir / "shared_state.json"
    if state is None:
        state = SharedStateManager()
        if state_path.exists():
            state.load_from_file(state_path)

    state.set_sync("autopilot.input_path", str(input_path), agent_name="autopilot")
    state.set_sync("autopilot.output_dir", str(out_dir), agent_name="autopilot")
    state.set_sync("autopilot.status", "running", agent_name="autopilot")
    state.set_sync("autopilot.start_time", datetime.now().isoformat(), agent_name="autopilot")

    if not dry_run:
        state.save_to_file(state_path)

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
                    err = wrap_exception(exc, f"{type(exc).__name__}: {exc}", error_class=FileSystemError, context=ctx)
                    content = f"Skip reason: {err.message}\n"
                    if not dry_run:
                        _write_report(out_dir, fpath.stem, content)
                    span.record_exception(err)
                    continue
                except FileNotFoundError as exc:
                    skipped += 1
                    span.set_attribute("status", "not_found")
                    ctx = ErrorContext(file_path=str(fpath), function_name="_run_automation_impl")
                    err = wrap_exception(exc, f"{type(exc).__name__}: {exc}", error_class=MissingFileError, context=ctx)
                    content = f"Skip reason: {err.message}\n"
                    if not dry_run:
                        _write_report(out_dir, fpath.stem, content)
                    span.record_exception(err)
                    continue
                except Exception as exc:
                    skipped += 1
                    span.set_attribute("status", "error")
                    span.set_attribute("error_type", type(exc).__name__)
                    ctx = ErrorContext(file_path=str(fpath), function_name="_run_automation_impl")
                    err = wrap_exception(exc, f"{type(exc).__name__}: {exc}", error_class=FileSystemError, context=ctx)
                    content = f"Skip reason: {err.message}\n"
                    if not dry_run:
                        _write_report(out_dir, fpath.stem, content)
                    span.record_exception(err)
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
                err = wrap_exception(exc, f"{type(exc).__name__}: {exc}", error_class=FileSystemError, context=ctx)
                content = f"Skip reason: {err.message}\n"
                if not dry_run:
                    _write_report(out_dir, fpath.stem, content)
                continue
            content = f"OK\nCharacters: {len(text)}\n"
            if not dry_run:
                _write_report(out_dir, fpath.stem, content)

    # Finalize Shared State
    state.set_sync("autopilot.files_total", len(files), agent_name="autopilot")
    state.set_sync("autopilot.files_skipped", skipped, agent_name="autopilot")
    state.set_sync("autopilot.files_processed", len(files) - skipped, agent_name="autopilot")
    state.set_sync("autopilot.status", "completed", agent_name="autopilot")
    state.set_sync("autopilot.end_time", datetime.now().isoformat(), agent_name="autopilot")

    if not dry_run:
        state.save_to_file(state_path)

    return 2 if skipped else 0


if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="Vo3lk3r Automation Agent")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--input", required=True, help="Input file or directory")
    parser.add_argument("--out", required=True, help="Output directory")
    parser.add_argument("--dry-run", action="store_true", help="Dry run mode")

    args = parser.parse_args()

    # We assume project root is current working directory or parent of src
    project_root = Path.cwd()

    sys.exit(
        run_automation(
            project_root=project_root, input_path_str=args.input, output_dir_str=args.out, dry_run=args.dry_run
        )
    )
