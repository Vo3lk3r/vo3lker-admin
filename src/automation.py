from datetime import datetime
from pathlib import Path
from typing import Optional


def run_automation(
    project_root: Optional[Path] = None,
    input_path_str: str = "data/input.txt",
    output_dir_str: str = "output",
) -> int:
    """Read an input text file and write a timestamped report.

    - `input_path_str` may be absolute or relative to the project root.
    - `output_dir_str` may be absolute or relative to the project root.

    Returns 0 on success, non-zero on error.
    """
    root = (Path(project_root).resolve() if project_root else Path(__file__).resolve().parents[1])

    input_candidate = Path(input_path_str)
    if input_candidate.is_absolute():
        input_path = input_candidate.resolve()
    else:
        input_path = (root / input_candidate).resolve()

    if not input_path.exists():
        print(f"Error: input file not found: {input_path}")
        return 1

    try:
        text = input_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        print(f"Error: cannot decode file as UTF-8: {input_path}")
        return 2

    out_candidate = Path(output_dir_str)
    if out_candidate.is_absolute():
        out_dir = out_candidate.resolve()
    else:
        out_dir = (root / out_candidate).resolve()

    out_dir.mkdir(parents=True, exist_ok=True)

    timestamp_iso = datetime.now().isoformat()
    timestamp_file = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    report_path = out_dir / f"report_{timestamp_file}.txt"

    char_count = len(text)
    line_count = len(text.splitlines())
    preview = text[:200]

    report_lines = [
        f"Report generated at {timestamp_iso}",
        f"Project root: {root}",
        f"Input file: {input_path}",
        f"Characters: {char_count}",
        f"Lines: {line_count}",
        f"Preview:\n{preview}",
    ]

    report_path.write_text("\n".join(report_lines), encoding="utf-8")
    print(f"Report written: {report_path}")
    return 0
