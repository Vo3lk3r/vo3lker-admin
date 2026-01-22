"""
Script to aggregate performance metrics from existing autopilot runs into a history file.
This establishes the baseline for Phase 8.2 Performance Governance.
"""

import json
import logging
import statistics
from datetime import datetime
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def parse_summary(summary_path: Path) -> dict | None:
    """Extract metrics from AUTOPILOT_SUMMARY.json."""
    try:
        data = json.loads(summary_path.read_text(encoding="utf-8"))
        metrics = {
            "timestamp": data.get("started_at"),
            "run_id": data.get("run_id"),
            "metrics": {
                "verify_total_seconds": 0.0,
                "hashing_seconds": 0.0,
            },
        }

        steps = data.get("steps", [])
        for step in steps:
            if step["name"] == "verify":
                metrics["metrics"]["verify_total_seconds"] = step.get("duration_s", 0.0)
            elif step["name"] == "statepack":
                metrics["metrics"]["hashing_seconds"] = step.get("duration_s", 0.0)

        # Only valid if verify time > 0
        if metrics["metrics"]["verify_total_seconds"] > 0:
            return metrics

    except Exception as e:
        logger.warning(f"Failed to parse {summary_path}: {e}")

    return None


def main():
    root_dir = Path("output/autopilot")
    history_path = Path("performance_history.json")

    logger.info(f"Scanning {root_dir} for runs...")

    runs = []

    # Scan all subdirectories
    for run_dir in root_dir.iterdir():
        if not run_dir.is_dir():
            continue

        summary_path = run_dir / "AUTOPILOT_SUMMARY.json"
        if summary_path.exists():
            metrics = parse_summary(summary_path)
            if metrics:
                runs.append(metrics)

    # Sort by timestamp
    runs.sort(key=lambda x: x["timestamp"] or "")

    logger.info(f"Found {len(runs)} valid runs.")

    if not runs:
        logger.error("No runs found. Cannot establish baseline.")
        return

    # Calculate baseline stats
    verify_times = [r["metrics"]["verify_total_seconds"] for r in runs]
    avg_verify = statistics.mean(verify_times)
    p95_verify = statistics.quantiles(verify_times, n=20)[18] if len(verify_times) >= 20 else max(verify_times)

    logger.info("--- Baseline Statistics ---")
    logger.info(f"Average Verify Time: {avg_verify:.2f}s")
    logger.info(f"P95 Verify Time:     {p95_verify:.2f}s")
    logger.info(f"Threshold (1.5x Avg): {avg_verify * 1.5:.2f}s")

    # Write history file
    history_data = {
        "generated_at": datetime.now().isoformat(),
        "baseline": {
            "avg_verify_seconds": avg_verify,
            "p95_verify_seconds": p95_verify,
            "threshold_seconds": avg_verify * 1.5,
        },
        "runs": runs,
    }

    history_path.write_text(json.dumps(history_data, indent=2), encoding="utf-8")
    logger.info(f"Wrote history to {history_path.absolute()}")


if __name__ == "__main__":
    main()
