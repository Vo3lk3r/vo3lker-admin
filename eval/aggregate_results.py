"""
Evaluation Results Aggregator

Aggregates individual evaluation result files into a single summary JSON
compatible with the dashboard generator.
"""

import argparse
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import structlog

logger = structlog.get_logger()


def load_result(path: Path) -> dict | None:
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.warning("Failed to load result file", path=str(path), error=str(e))
        return None


def aggregate_results(results_dir: Path, output_file: Path) -> None:
    results = []

    # 1. Load all result files
    if not results_dir.exists():
        logger.error("Results directory not found", path=str(results_dir))
        return

    files = list(results_dir.glob("eval_result_*.json"))
    if not files:
        logger.warning("No evaluation results found", path=str(results_dir))
        return

    logger.info("Found result files", count=len(files))

    # 2. Aggregate metrics
    metrics = defaultdict(lambda: {"pass": 0, "partial": 0, "fail": 0, "skipped": 0, "total": 0})
    total_evaluated = 0

    for file_path in files:
        data = load_result(file_path)
        if not data:
            continue

        results.append(data)
        total_evaluated += 1

        # Process each evaluator in the result
        evaluators = data.get("evaluators", {})
        for eval_name, eval_data in evaluators.items():
            status = eval_data.get("status", "skipped")
            metrics[eval_name][status] += 1
            metrics[eval_name]["total"] += 1

    # 3. Calculate overall stats
    summary = {
        "evaluation_timestamp": datetime.now().timestamp(),
        "total_evaluated": total_evaluated,
        "metrics": dict(metrics),
        "details": results,
    }

    # 4. Save summary
    try:
        with output_file.open("w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)
        logger.info("Summary written", path=str(output_file))
    except Exception as e:
        logger.error("Failed to write summary", error=str(e))


def main():
    parser = argparse.ArgumentParser(description="Aggregate evaluation results")
    parser.add_argument("--dir", default="eval_results", help="Directory containing eval_result_*.json files")
    parser.add_argument("--output", default="eval_results/evaluation_summary.json", help="Output summary JSON path")
    args = parser.parse_args()

    aggregate_results(Path(args.dir), Path(args.output))


if __name__ == "__main__":
    main()
