from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

import logging
import sys
import time
import uuid
import zipfile

from .evidence import write_manifest_for_primary


SCHEMA_VERSION = "1.0"
DEFAULT_DENY_DIRS = {"output", "out", "backup", ".venv", "__pycache__", ".git"}


def _get_logger() -> logging.Logger:
    logger = logging.getLogger(__name__)
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    logger.propagate = False
    formatter = logging.Formatter("%(message)s")
    handler_out = logging.StreamHandler(sys.stdout)
    handler_out.setLevel(logging.INFO)
    handler_out.addFilter(lambda record: record.levelno < logging.ERROR)
    handler_out.setFormatter(formatter)
    handler_err = logging.StreamHandler(sys.stderr)
    handler_err.setLevel(logging.ERROR)
    handler_err.setFormatter(formatter)
    logger.addHandler(handler_out)
    logger.addHandler(handler_err)
    return logger


logger = _get_logger()


def _display_path(path: Path, root: Path) -> str:
    """Render paths relative to project root when possible."""
    try:
        rel = path.resolve().relative_to(root.resolve())
        return str(rel)
    except Exception:
        return str(path)


def _resolve_against_root(path_str: str, root: Path) -> Path:
    p = Path(path_str)
    return p.resolve() if p.is_absolute() else (root / p).resolve()


def _safe_stem(stem: str) -> str:
    # Keep filenames simple and Windows-friendly
    safe = []
    for ch in stem:
        if ch.isalnum() or ch in ("_", "-"):
            safe.append(ch)
        else:
            safe.append("_")
    return "".join(safe) or "input"


def _unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    base = path.stem
    suffix = path.suffix
    parent = path.parent
    for i in range(1, 1000):
        candidate = parent / f"{base}__{i}{suffix}"
        if not candidate.exists():
            return candidate
    raise RuntimeError(f"Could not find a unique filename for: {path}")


def _read_utf8_or_skip(path: Path) -> tuple[bool, str, str]:
    """Returns (ok, text, skip_reason)."""
    try:
        return True, path.read_text(encoding="utf-8"), ""
    except UnicodeError:
        return False, "", "invalid_utf8"
    except (PermissionError, OSError) as e:
        return False, "", f"io_error:{e.__class__.__name__}"


def _iter_inputs(input_path: Path) -> tuple[str, list[Path], Optional[str]]:
    """Return (input_type, files, error_reason)."""
    if input_path.is_dir():
        files = sorted(input_path.glob("*.txt"))
        if not files:
            return "dir", [], "no_txt_files"
        return "dir", files, None
    return "file", [input_path], None


@dataclass(frozen=True)
class RunMeta:
    run_id: str
    schema_version: str
    generated_at_iso: str
    workspace_root: Path
    input_type: str  # file | dir
    input_root: Path
    output_dir: Path
    zip_enabled: bool


def _denylist_hit(path: Path, *, root: Path, denylist: set[str]) -> Optional[str]:
    """Return the first matching denied directory part, if any."""

    try:
        parts = path.resolve().relative_to(root.resolve()).parts
    except Exception:
        parts = path.resolve().parts

    for part in parts:
        if part in denylist:
            return part
    return None


def _write_report(
    *,
    meta: RunMeta,
    input_file: Path,
    out_dir: Path,
    preview_chars: int,
    totals_processed: int,
    totals_skipped: int,
    duration_ms: int,
    ok_utf8: bool,
    text: str,
    skip_reason: str,
) -> tuple[Path, bool]:
    now = datetime.now()
    timestamp_iso = now.isoformat()
    timestamp_file = now.strftime("%Y-%m-%d_%H%M%S")

    base_stem = _safe_stem(input_file.stem)
    report_path = _unique_path(out_dir / f"report_{timestamp_file}__{base_stem}.txt")

    status_line = "OK" if ok_utf8 else "SKIPPED"
    char_count = len(text) if ok_utf8 else 0
    line_count = len(text.splitlines()) if ok_utf8 else 0
    preview = text[: max(0, int(preview_chars))] if ok_utf8 else ""

    # Backwards compatibility: keep original marker line too.
    report_lines = [
        "VO3LK3R SETUP CHECK — REPORT",
        f"Schema-Version: {meta.schema_version}",
        f"Run-ID: {meta.run_id}",
        f"Generated at: {timestamp_iso}",
        f"Report generated at {timestamp_iso}",
        f"Workspace root: {meta.workspace_root}",
        f"Project root: {meta.workspace_root}",
        f"Input type: {meta.input_type}",
        f"Input root: {meta.input_root}",
        f"Input file: {input_file}",
        f"Output directory: {out_dir}",
        f"ZIP enabled: {str(meta.zip_enabled).lower()}",
        f"Status: {status_line}",
    ]

    if not ok_utf8:
        report_lines.append(f"Skip reason: {skip_reason}")

    report_lines += [
        f"Characters: {char_count}",
        f"Lines: {line_count}",
        f"Totals processed: {totals_processed}",
        f"Totals skipped: {totals_skipped}",
        f"Duration ms: {duration_ms}",
        "Preview:",
        preview,
    ]

    report_path.write_text("\n".join(report_lines), encoding="utf-8")
    return report_path, ok_utf8


def _zip_report(report_path: Path, extra_files: list[Path]) -> Path:
    zip_path = _unique_path(report_path.with_suffix(".zip"))
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(report_path, arcname=report_path.name)
        for p in extra_files:
            zf.write(p, arcname=p.name)
    return zip_path


def run_automation(
    project_root: Optional[Path] = None,
    input_path_str: str = "data/input.txt",
    output_dir_str: str = "output",
    zip_enabled: bool = False,
    preview_chars: int = 200,
) -> int:
    """Text -> report (+ optional zip) automation.

    Contract:
    - Input may be a single file OR a directory.
    - Directory scanning is non-recursive and includes only *.txt files.
    - Encoding: assume UTF-8; invalid UTF-8 files are skipped with a clear status and reason.
    - Report includes run metadata (schema/run_id/root/input/output/counts/duration) and a preview.
    - Optional ZIP includes the corresponding report file + evidence manifest.

    Exit codes:
    - 0 = success (no skips)
    - 1 = fatal error (missing input)
    - 2 = partial success (one or more inputs skipped due to UTF-8 decode errors)
    - 3 = directory input had no *.txt files
    """

    root = (Path(project_root).resolve() if project_root else Path(__file__).resolve().parents[1])
    input_path = _resolve_against_root(input_path_str, root)
    out_dir = _resolve_against_root(output_dir_str, root)

    if not input_path.exists():
        logger.error(f"Error: input path not found: {_display_path(input_path, root)}")
        return 1

    if input_path.is_dir():
        hit = _denylist_hit(input_path, root=root, denylist=DEFAULT_DENY_DIRS)
        if hit:
            logger.error(
                f"Error: directory input is excluded by denylist ({hit}): {_display_path(input_path, root)}"
            )
            return 1

    out_dir.mkdir(parents=True, exist_ok=True)

    input_type, files, err = _iter_inputs(input_path)
    if err == "no_txt_files":
        logger.error(f"Error: no *.txt files found in: {_display_path(input_path, root)}")
        return 3

    meta = RunMeta(
        run_id=str(uuid.uuid4()),
        schema_version=SCHEMA_VERSION,
        generated_at_iso=datetime.now().isoformat(),
        workspace_root=root,
        input_type=input_type,
        input_root=input_path,
        output_dir=out_dir,
        zip_enabled=zip_enabled,
    )

    t0 = time.time()
    processed = 0
    skipped = 0

    for f in files:
        duration_ms = int((time.time() - t0) * 1000)

        ok_utf8, text, skip_reason = _read_utf8_or_skip(f)
        processed += 1
        totals_skipped = skipped + (0 if ok_utf8 else 1)

        report_path, ok_utf8 = _write_report(
            meta=meta,
            input_file=f,
            out_dir=out_dir,
            preview_chars=preview_chars,
            totals_processed=processed,
            totals_skipped=totals_skipped,
            duration_ms=duration_ms,
            ok_utf8=ok_utf8,
            text=text,
            skip_reason=skip_reason,
        )

        if not ok_utf8:
            skipped += 1
            reason = skip_reason or "invalid_utf8"
            logger.info(
                f"[SKIP] {reason}: {_display_path(f, root)} -> {_display_path(report_path, root)}"
            )
        else:
            logger.info(f"[OK] report: {_display_path(report_path, root)}")

        input_manifest_path, input_manifest_sha_path = write_manifest_for_primary(
            primary_path=f,
            artifacts=[f],
            context={
                "pipeline": "automation_input",
                "run_id": meta.run_id,
                "input_type": meta.input_type,
                "input_root": str(meta.input_root),
                "input_file": str(f),
            },
            schema_version=SCHEMA_VERSION,
        )
        logger.info(f"[OK] input manifest: {_display_path(input_manifest_path, root)}")

        manifest_path, manifest_sha_path = write_manifest_for_primary(
            primary_path=report_path,
            artifacts=[report_path],
            context={
                "pipeline": "automation",
                "run_id": meta.run_id,
                "input_type": meta.input_type,
                "input_root": str(meta.input_root),
                "input_file": str(f),
                "output_dir": str(out_dir),
                "status": "OK" if ok_utf8 else "SKIPPED",
            },
            schema_version=SCHEMA_VERSION,
        )
        logger.info(f"[OK] manifest: {_display_path(manifest_path, root)}")

        if zip_enabled:
            zip_path = _zip_report(
                report_path,
                [
                    manifest_path,
                    manifest_sha_path,
                    input_manifest_path,
                    input_manifest_sha_path,
                ],
            )
            logger.info(f"[OK] zip: {_display_path(zip_path, root)}")

    duration_ms = int((time.time() - t0) * 1000)
    if skipped:
        logger.info(f"Done with skips: {skipped}/{processed} file(s) were invalid UTF-8. Duration: {duration_ms}ms")
        return 2
    logger.info(f"Done: {processed} report(s) written. Duration: {duration_ms}ms")
    return 0
