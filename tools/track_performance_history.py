"""
Script to track performance history from CLI.
Invoked by CI/CD pipelines to persist performance metrics.
"""

import argparse
import json
import sys
from pathlib import Path

# Add repo root to path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.performance_metrics import PerformanceMetrics, append_to_history


def main():
    parser = argparse.ArgumentParser(description="Track performance history")
    parser.add_argument("--summary", required=True, type=Path, help="Path to PERFORMANCE_SUMMARY.json")
    parser.add_argument("--history", required=True, type=Path, help="Path to performance_history.json")
    args = parser.parse_args()

    if not args.summary.exists():
        print(f"Summary file not found: {args.summary}", file=sys.stderr)
        sys.exit(1)

    try:
        summary_data = json.loads(args.summary.read_text(encoding="utf-8"))
        metrics_dict = summary_data.get("metrics", {})

        # Filter to valid keys only to avoid TypeError on extra fields
        valid_keys = PerformanceMetrics.__annotations__.keys()
        filtered_metrics = {k: v for k, v in metrics_dict.items() if k in valid_keys}

        metrics = PerformanceMetrics(**filtered_metrics)
        append_to_history(args.history, metrics)
        print(f"Appended metrics to history: {args.history}")

    except Exception as e:
        print(f"Error tracking performance: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
