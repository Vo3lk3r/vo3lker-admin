from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Iterable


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

    if _is_denied(input_path):
        return 1

    out_dir.mkdir(parents=True, exist_ok=True)
    files = list(_iter_txt_files(input_path))
    if not files:
        return 0

    skipped = 0
    for fpath in files:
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
