from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Iterable

try:
    from src.tracing import get_tracer
    _tracer = get_tracer(__name__)
    _tracing_available = True
except Exception:
    _tracer = None
    _tracing_available = False


_DENYLIST = {"output", "out", "backup", ".venv", "__pycache__", ".git"}


def _is_denied(path: Path) -> bool:
    return any(part in _DENYLIST for part in path.parts)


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
) -> int:
    _ = project_root
    _ = zip_enabled
    input_path = Path(input_path_str)
    out_dir = Path(output_dir_str)

    # Start tracing span for entire automation run
    if _tracing_available and _tracer:
        with _tracer.start_as_current_span("run_automation") as span:
            span.set_attribute("input_path", str(input_path))
            span.set_attribute("output_dir", str(out_dir))
            span.set_attribute("zip_enabled", zip_enabled or False)
            return _run_automation_impl(input_path, out_dir)
    else:
        return _run_automation_impl(input_path, out_dir)


def _run_automation_impl(input_path: Path, out_dir: Path) -> int:
    """Implementation of run_automation (separated for tracing wrapper)."""
    if _is_denied(input_path):
        if _tracing_available and _tracer:
            with _tracer.start_as_current_span("denied_path_check") as span:
                span.set_attribute("denied", True)
                span.set_attribute("path", str(input_path))
        return 1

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
                except Exception as exc:
                    skipped += 1
                    span.set_attribute("status", "error")
                    span.set_attribute("error_type", type(exc).__name__)
                    content = f"Skip reason: io_error:{type(exc).__name__}\n"
                    _write_report(out_dir, fpath.stem, content)
                    span.record_exception(exc)
                    continue
                content = f"OK\nCharacters: {len(text)}\n"
                _write_report(out_dir, fpath.stem, content)
        else:
            # Non-tracing path
            try:
                text = fpath.read_text(encoding="utf-8")
            except Exception as exc:
                skipped += 1
                content = f"Skip reason: io_error:{type(exc).__name__}\n"
                _write_report(out_dir, fpath.stem, content)
                continue
            content = f"OK\nCharacters: {len(text)}\n"
            _write_report(out_dir, fpath.stem, content)

    return 2 if skipped else 0
