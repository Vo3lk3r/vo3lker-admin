"""
Evaluator Runner CLI - Orchestrates evaluation of automation outputs.

This module runs all registered evaluators against specified outputs and
aggregates results into a unified report.

Usage:
  python -m eval.run_evaluators --query verify_001 --output output/
  python -m eval.run_evaluators --query autopilot_001 --output output/ --full

Exit Codes:
  0 = All evaluators passed
  10 = One or more evaluators failed
  2 = Runtime error (invalid args, missing files, etc.)
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from eval.evaluators import (
    DataIntegrityEvaluator,
    CompletionRateEvaluator,
    StepAccuracyEvaluator,
    SemanticQualityEvaluator,
)

EXIT_SUCCESS = 0
EXIT_EVAL_FAIL = 10
EXIT_RUNTIME_ERR = 2

logger = logging.getLogger(__name__)


def _setup_logging(verbose: bool = False) -> None:
    """Configure logging."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )


def _write_json(path: Path, obj: dict[str, Any]) -> None:
    """Write JSON object to file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )


def run_evaluators(
    *,
    query_id: str,
    output_dir: Path,
    full: bool = False,
    **kwargs,
) -> dict[str, Any]:
    """
    Run all evaluators and aggregate results.

    Args:
        query_id: Test query identifier (e.g., "verify_001")
        output_dir: Directory containing automation outputs
        full: If True, run all evaluators; if False, run core subset
        **kwargs: Additional arguments passed to evaluators

    Returns:
        Aggregated evaluation results with pass/fail status per evaluator
    """
    results = {
        "query_id": query_id,
        "timestamp": datetime.now().isoformat(),
        "evaluators": {},
        "overall_status": "pass",
    }

    # Core evaluators (always run)
    evaluators = [
        ("data_integrity", DataIntegrityEvaluator()),
        ("completion_rate", CompletionRateEvaluator()),
    ]

    # Extended evaluators (run with --full)
    if full:
        evaluators.extend([
            ("step_accuracy", StepAccuracyEvaluator()),
            ("semantic_quality", SemanticQualityEvaluator()),
        ])

    # Run each evaluator
    for eval_name, evaluator in evaluators:
        try:
            logger.info(f"Running {eval_name} evaluator...")
            result = evaluator(
                query_id=query_id,
                output_dir=output_dir,
                **kwargs
            )
            results["evaluators"][eval_name] = result

            # Update overall status
            eval_status = result.get("status", "fail")
            if eval_status == "fail":
                results["overall_status"] = "fail"
            elif eval_status == "partial" and results["overall_status"] == "pass":
                results["overall_status"] = "partial"

            logger.info(f"  → {eval_name}: {eval_status}")

        except Exception as e:
            logger.error(f"  → {eval_name}: ERROR - {e}")
            results["evaluators"][eval_name] = {
                "status": "error",
                "error": str(e),
            }
            results["overall_status"] = "fail"

    return results


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Run vo3lkr automation evaluators"
    )
    parser.add_argument(
        "--query",
        required=True,
        help="Query ID (e.g., verify_001, autopilot_002)"
    )
    parser.add_argument(
        "--output",
        default="output",
        help="Output directory to evaluate (default: output/)"
    )
    parser.add_argument(
        "--out-dir",
        default="eval_results",
        help="Directory to write evaluation results (default: eval_results/)"
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Run all evaluators (including step_accuracy + semantic_quality)"
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging"
    )

    args = parser.parse_args()

    _setup_logging(args.verbose)

    try:
        output_dir = Path(args.output)
        if not output_dir.exists():
            logger.error(f"Output directory not found: {output_dir}")
            return EXIT_RUNTIME_ERR

        # Run evaluators
        results = run_evaluators(
            query_id=args.query,
            output_dir=output_dir,
            full=args.full,
        )

        # Write results
        out_dir = Path(args.out_dir)
        result_file = out_dir / f"eval_result_{args.query}.json"
        _write_json(result_file, results)

        logger.info(f"\nResults written to: {result_file}")
        logger.info(f"Overall status: {results['overall_status']}")

        # Determine exit code
        if results["overall_status"] == "pass":
            return EXIT_SUCCESS
        else:
            return EXIT_EVAL_FAIL

    except Exception as e:
        logger.exception("Runtime error during evaluation")
        return EXIT_RUNTIME_ERR


if __name__ == "__main__":
    sys.exit(main())
