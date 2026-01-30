"""
Evaluation Runner for Vo3lk3r Auto-Generator Framework

Orchestrates evaluation workflow:
1. Loads test queries and expected responses
2. Runs custom evaluators against test scenarios
3. Aggregates results into summary report
4. Generates comprehensive evaluation metrics

Run with:
  python eval/run_eval.py
  python eval/run_eval.py --verbose
  python eval/run_eval.py --output custom_dir
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from typing import Any

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def get_repo_root() -> Path:
    """Get repository root directory."""
    return Path(__file__).resolve().parents[1]


def load_json_file(path: Path) -> Any:
    """Load JSON file safely."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        logger.error(f"File not found: {path}")
        raise SystemExit(f"ERROR: {path} not found") from e
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in {path}: {e}")
        raise SystemExit(f"ERROR: Invalid JSON in {path}") from e


def main(output_dir: Path | str | None = None, verbose: bool = False) -> int:
    """
    Main evaluation runner.

    Args:
        output_dir: Directory to save evaluation results (default: eval/results)
        verbose: Enable verbose logging

    Returns:
        Exit code (0=success, 1=failure)
    """
    repo_root = get_repo_root()

    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    logger.info("=" * 70)
    logger.info("🚀 VO3LK3R EVALUATION FRAMEWORK - RUNNER")
    logger.info("=" * 70)

    # Add eval directory to Python path for imports
    eval_dir = repo_root / "eval"
    if str(eval_dir) not in sys.path:
        sys.path.insert(0, str(eval_dir))

    # Determine output directory
    if output_dir is None:
        output_dir = repo_root / "eval" / "results"
    else:
        output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"📁 Output directory: {output_dir}")

    # Load test data
    eval_dir = repo_root / "eval"
    queries_path = eval_dir / "evaluation_queries.json"
    responses_path = eval_dir / "evaluation_responses.json"

    logger.info("\n📂 Loading test datasets...")

    queries = load_json_file(queries_path)
    expected_responses = load_json_file(responses_path)

    logger.info(f"  ✅ Loaded {len(queries)} queries from {queries_path.name}")
    logger.info(f"  ✅ Loaded {len(expected_responses)} expected responses from {responses_path.name}")

    # Import evaluators directly (avoid __init__.py)
    logger.info("\n🔧 Loading evaluators...")
    try:
        # Import directly without using package __init__
        import importlib.util

        scoring_module = importlib.util.spec_from_file_location(
            "scoring_accuracy", eval_dir / "evaluators" / "scoring_accuracy.py"
        )
        scoring_mod = importlib.util.module_from_spec(scoring_module)
        scoring_module.loader.exec_module(scoring_mod)
        ScoringAccuracyEvaluator = scoring_mod.ScoringAccuracyEvaluator

        forecast_module = importlib.util.spec_from_file_location(
            "forecast_correctness", eval_dir / "evaluators" / "forecast_correctness.py"
        )
        forecast_mod = importlib.util.module_from_spec(forecast_module)
        forecast_module.loader.exec_module(forecast_mod)
        ForecastCorrectnessEvaluator = forecast_mod.ForecastCorrectnessEvaluator

        complete_module = importlib.util.spec_from_file_location(
            "decision_completeness", eval_dir / "evaluators" / "decision_completeness.py"
        )
        complete_mod = importlib.util.module_from_spec(complete_module)
        complete_module.loader.exec_module(complete_mod)
        DecisionCompletenessEvaluator = complete_mod.DecisionCompletenessEvaluator

        logger.info("  ✅ Scoring Accuracy Evaluator loaded")
        logger.info("  ✅ Forecast Correctness Evaluator loaded")
        logger.info("  ✅ Decision Completeness Evaluator loaded")
    except Exception as e:
        logger.error(f"Failed to import evaluators: {e}")
        import traceback

        traceback.print_exc()
        return 1

    # Initialize evaluators
    logger.info("\n⚙️  Initializing evaluators...")
    scoring_accuracy = ScoringAccuracyEvaluator()
    forecast_correctness = ForecastCorrectnessEvaluator()
    decision_completeness = DecisionCompletenessEvaluator()

    logger.info("  ✅ All evaluators initialized")

    # Run evaluation
    logger.info("\n🔄 Running evaluation on test scenarios...")
    logger.info("-" * 70)

    all_results = []
    evaluator_scores = {
        "scoring_accuracy": {"pass": 0, "partial": 0, "fail": 0},
        "forecast_correctness": {"pass": 0, "partial": 0, "fail": 0},
        "decision_completeness": {"pass": 0, "partial": 0, "fail": 0},
    }

    for query_idx, (query, expected) in enumerate(zip(queries, expected_responses, strict=False), 1):
        query_id = query.get("id", f"Q{query_idx:03d}")
        idea_id = query.get("idea_id", "UNKNOWN")
        title = query.get("title", "Untitled")

        logger.info(f"\n[{query_idx:2d}/15] Testing {query_id}: {title}")

        # Run each evaluator
        result_scoring = scoring_accuracy(query=query, expected_response=expected)
        result_forecast = forecast_correctness(query=query, expected_response=expected)
        result_completeness = decision_completeness(expected_response=expected)

        # Log results
        status_scoring = result_scoring.get("status", "unknown")
        score_scoring = result_scoring.get("score", 0.0)
        logger.info(f"  📊 Scoring Accuracy:     {status_scoring:12s} (score: {score_scoring:.2f})")

        status_forecast = result_forecast.get("status", "unknown")
        score_forecast = result_forecast.get("score", 0.0)
        logger.info(f"  💹 Forecast Correctness: {status_forecast:12s} (score: {score_forecast:.2f})")

        status_complete = result_completeness.get("status", "unknown")
        score_complete = result_completeness.get("score", 0.0)
        logger.info(f"  ✓ Decision Completeness: {status_complete:12s} (score: {score_complete:.2f})")

        # Aggregate scores
        for status_key, status_val in [
            ("scoring_accuracy", status_scoring),
            ("forecast_correctness", status_forecast),
            ("decision_completeness", status_complete),
        ]:
            evaluator_scores[status_key][status_val] = evaluator_scores[status_key].get(status_val, 0) + 1

        # Collect result
        all_results.append(
            {
                "query_id": query_id,
                "idea_id": idea_id,
                "title": title,
                "scoring_accuracy": result_scoring,
                "forecast_correctness": result_forecast,
                "decision_completeness": result_completeness,
            }
        )

    # Save detailed results
    logger.info("\n" + "=" * 70)
    logger.info("📊 EVALUATION RESULTS")
    logger.info("=" * 70)

    results_path = output_dir / "evaluation_results.json"
    results_path.write_text(json.dumps(all_results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    logger.info(f"✅ Detailed results saved: {results_path.relative_to(repo_root)}")

    # Generate summary
    total_queries = len(all_results)
    summary = {
        "generated_at": __import__("datetime").datetime.now().isoformat(),
        "total_scenarios": total_queries,
        "metrics": {
            "scoring_accuracy": evaluator_scores["scoring_accuracy"],
            "forecast_correctness": evaluator_scores["forecast_correctness"],
            "decision_completeness": evaluator_scores["decision_completeness"],
        },
        "overall_pass_rate_percent": (
            sum(evaluator_scores[key]["pass"] for key in evaluator_scores) / (total_queries * 3) * 100
        ),
    }

    summary_path = output_dir / "evaluation_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    logger.info(f"✅ Summary saved: {summary_path.relative_to(repo_root)}")

    # Print summary
    logger.info("\n" + "-" * 70)
    logger.info("📈 METRIC SUMMARY")
    logger.info("-" * 70)

    for metric_name, scores in summary["metrics"].items():
        pass_count = scores["pass"]
        partial_count = scores["partial"]
        fail_count = scores["fail"]
        logger.info(
            f"\n{metric_name}:"
            f"\n  ✅ PASS:    {pass_count:2d}/15"
            f"\n  🟡 PARTIAL: {partial_count:2d}/15"
            f"\n  🔴 FAIL:    {fail_count:2d}/15"
        )

    overall_pass = summary["overall_pass_rate_percent"]
    logger.info(f"\n🎯 Overall Pass Rate: {overall_pass:.1f}%")

    if overall_pass >= 70:
        logger.info("   ✅ EXCELLENT - Framework is production-ready")
    elif overall_pass >= 50:
        logger.info("   🟡 ACCEPTABLE - Some improvements needed")
    else:
        logger.info("   🔴 NEEDS IMPROVEMENT - Review failures")

    logger.info("\n" + "=" * 70)
    logger.info("✨ EVALUATION COMPLETE!")
    logger.info("=" * 70)

    return 0


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run vo3lkr evaluation with custom evaluators")
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        default=None,
        help="Output directory for evaluation results (default: eval/results)",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args()
    sys.exit(main(output_dir=args.output, verbose=args.verbose))
