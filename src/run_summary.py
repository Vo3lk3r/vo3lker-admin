import json
import os
import platform
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from src.logging_config import get_logger
from src.version import __version__

logger = get_logger(__name__)


def save_run_summary(
    *,
    run_id: str,
    output_dir: Path,
    exit_code: int,
    start_time: float,
    end_time: float,
    modules_executed: list[str],
    input_files: int,
    processed_files: int,
    config_snapshot: dict[str, Any] | None = None,
) -> Path:
    """
    Save a comprehensive run summary JSON file.

    Args:
        run_id: The unique run identifier.
        output_dir: Directory to save the summary.
        exit_code: The final exit code of the process.
        start_time: Timestamp (float) of start.
        end_time: Timestamp (float) of end.
        modules_executed: List of module names or tasks run.
        input_files: Count of input files found.
        processed_files: Count of files successfully processed.
        config_snapshot: Optional dictionary of configuration state.

    Returns:
        Path to the saved summary file.
    """
    duration = end_time - start_time

    summary = {
        "run_id": run_id,
        "vo3lkr_version": __version__,
        "timestamp_start_iso": datetime.fromtimestamp(start_time).isoformat(),
        "timestamp_end_iso": datetime.fromtimestamp(end_time).isoformat(),
        "duration_seconds": round(duration, 3),
        "exit_code": exit_code,
        "status": "SUCCESS" if exit_code == 0 else "FAILURE",
        "environment": {
            "python_version": sys.version.split()[0],
            "platform": platform.platform(),
            "user": os.environ.get("USERNAME") or os.environ.get("USER"),
        },
        "metrics": {
            "input_files": input_files,
            "processed_files": processed_files,
            "modules_executed": modules_executed,
        },
        "config_snapshot": config_snapshot or {},
    }

    # Ensure directory exists
    run_dir = output_dir / f"run_{run_id}"
    run_dir.mkdir(parents=True, exist_ok=True)

    summary_path = run_dir / "summary.json"

    try:
        summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
        logger.info(f"Run summary saved to {summary_path}")

        # Also update the latest link/copy for easy access
        latest_path = output_dir / "latest_summary.json"
        latest_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    except Exception as e:
        logger.error(f"Failed to save run summary: {e}")

    return summary_path
