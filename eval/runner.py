"""
Main evaluation runner for vo3lkr automation framework.

Usage:
  python eval/runner.py [--output <path>] [--verbose]

This script:
1. Loads queries.json and responses.json
2. Converts to JSONL format (required by azure-ai-evaluation SDK)
3. Initializes three custom evaluators:
   - StepAccuracyEvaluator: Exit codes and step execution
   - DataIntegrityEvaluator: CSV register schema validation
   - CompletionRateEvaluator: Pipeline success rate
4. Runs evaluation using azure-ai-evaluation SDK
5. Generates comprehensive report
"""

from __future__ import annotations

import argparse
import importlib
import inspect
import json
import logging
import math  # For checking NaN values
import pkgutil
import sys
import time  # For evaluator timing (Phase 8.1)
from pathlib import Path

# Add eval directory to sys.path for trend_tracker import
sys.path.append(str(Path(__file__).parent))
try:
    from trend_tracker import TrendTracker
except ImportError:
    # Fallback for different execution contexts
    from eval.trend_tracker import TrendTracker

from eval.evaluators.base import BaseEvaluator
from src.diagnostics import DiagnosticAgent
from src.events import Event, EventBus
from src.performance_metrics import PerformanceMetrics, append_to_history
from src.state import SharedState

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


def load_evaluators() -> list[BaseEvaluator]:
    """Dynamically discover and load all evaluator plugins."""
    evaluators = []
    # Path to evaluators directory
    package_path = Path(__file__).parent / "evaluators"
    package_name = "eval.evaluators"

    logger.info(f"Discovering evaluators in {package_path}")

    # Ensure the directory exists
    if not package_path.exists():
        logger.warning(f"Evaluators directory not found: {package_path}")
        return []

    for _, name, _ in pkgutil.iter_modules([str(package_path)]):
        if name == "base" or name == "__init__" or name.startswith("_") or name.startswith("template_"):
            continue

        try:
            module = importlib.import_module(f"{package_name}.{name}")
            for _, obj in inspect.getmembers(module):
                if inspect.isclass(obj) and issubclass(obj, BaseEvaluator) and obj is not BaseEvaluator:
                    logger.info(f"Loaded evaluator plugin: {obj.__name__} ({name})")
                    evaluators.append(obj())
        except Exception as e:
            logger.error(f"Failed to load evaluator module {name}: {e}")

    return evaluators


def load_queries(queries_path: Path) -> list[dict]:
    """Load queries from JSON file."""
    logger.info(f"Loading queries from {queries_path}")
    with open(queries_path) as f:
        queries = json.load(f)
    logger.info(f"Loaded {len(queries)} queries")
    return queries


def load_responses(responses_path: Path) -> dict:
    """Load responses from JSON file and index by query_id."""
    logger.info(f"Loading responses from {responses_path}")
    with open(responses_path) as f:
        responses = json.load(f)
    response_map = {r.get("query_id"): r for r in responses}
    logger.info(f"Loaded {len(response_map)} responses")
    return response_map


def detect_dataset_type(dataset: list[dict]) -> tuple[str, bool]:
    """
    Auto-detect dataset type based on artifact presence.

    Args:
        dataset: List of query/response records

    Returns:
        Tuple of (dataset_type, data_integrity_applicable)
        - dataset_type: "artifactless" | "artifactbased" | "mixed"
        - data_integrity_applicable: True if artifacts present, False otherwise
    """
    has_artifacts = False
    has_no_artifacts = False

    for item in dataset or []:
        # Check for case_dir or artifact_paths (with fallback aliases)
        case_dir = item.get("case_dir") or item.get("casePath")
        artifact_paths = item.get("artifact_paths") or item.get("assets") or []

        if case_dir or (isinstance(artifact_paths, list) and len(artifact_paths) > 0):
            has_artifacts = True
        else:
            has_no_artifacts = True

    # Determine type
    if has_artifacts and has_no_artifacts:
        return "mixed", True
    elif has_artifacts:
        return "artifactbased", True
    else:
        return "artifactless", False


def create_evaluation_dataset(
    queries: list[dict], responses: dict, performance_metrics: dict | None = None
) -> list[dict]:
    """
    Create evaluation dataset by merging queries with responses.

    Args:
        queries: List of query dictionaries
        responses: Dictionary of responses indexed by query_id
        performance_metrics: Optional performance metrics to inject into records (Phase 8.2)

    Returns:
        List of combined query+response dictionaries for evaluation
    """
    logger.info("Creating evaluation dataset")
    dataset = []

    for query in queries:
        query_id = query.get("query_id")
        response = responses.get(query_id)

        if not response:
            logger.warning(f"No response found for query {query_id}, skipping")
            continue

        # Merge query and response
        record = {**query, **response}

        # Ensure performance_metrics exists for the evaluator
        if "performance_metrics" not in record:
            record["performance_metrics"] = performance_metrics

        # Phase 8.2: Ensure required fields for evaluators exist (fix for missing inputs error)
        # DataIntegrityEvaluator requirements
        if "validation_results" not in record:
            record["validation_results"] = {}
        if "file_to_check" not in record:
            record["file_to_check"] = None
        if "schema_file" not in record:
            record["schema_file"] = None
        if "validation_rules" not in record:
            record["validation_rules"] = None

        # CompletionRateEvaluator requirements
        if "counts" not in record:
            record["counts"] = {}
        if "artifacts" not in record:
            record["artifacts"] = 0
        if "artifacts_generated" not in record:
            record["artifacts_generated"] = None
        if "steps_executed" not in record:
            record["steps_executed"] = []
        if "test_environment" not in record:
            record["test_environment"] = True

        # SemanticQualityEvaluator requirements
        if "command_type" not in record:
            # Try to extract from query_id
            parts = str(query_id).split("_")
            record["command_type"] = parts[0] if parts else "unknown"
        if "output_sample" not in record:
            # Fallback to description if output_sample is missing
            record["output_sample"] = record.get("description", "")
        if "error_category" not in record:
            record["error_category"] = None
        if "expected_exit_code" not in record:
            record["expected_exit_code"] = None

        dataset.append(record)

    logger.info(f"Created evaluation dataset with {len(dataset)} records")
    return dataset


def save_jsonl(data: list[dict], path: Path) -> None:
    """Save data in JSONL format (required by azure-ai-evaluation SDK)."""
    logger.info(f"Saving JSONL dataset to {path}")
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w") as f:
        for record in data:
            f.write(json.dumps(record) + "\n")

    logger.info(f"Saved {len(data)} records to {path}")


def run_evaluation(dataset_path: Path, output_dir: Path, verbose: bool = False) -> dict:
    """
    Run evaluation using custom evaluators.

    Args:
        dataset_path: Path to JSONL dataset
        output_dir: Directory for evaluation output
        verbose: Enable verbose logging

    Returns:
        Evaluation results dictionary
    """
    logger.info("Starting evaluation run")

    try:
        from azure.ai.evaluation import evaluate
    except ImportError as e:
        logger.error(f"Failed to import azure.ai.evaluation: {e}")
        logger.error("Install dependencies: pip install -r eval/requirements_eval.txt")
        raise

    # Initialize evaluators dynamically
    logger.info("Initializing evaluators plugin system")
    loaded_evaluators = load_evaluators()

    if not loaded_evaluators:
        logger.warning("No evaluators loaded!")

    # Phase 8.1: Track evaluator durations
    evaluator_durations = {}

    class TimingWrapper:
        """Helper to measure time spent in evaluator calls."""

        def __init__(self, evaluator, durations_dict, name):
            self.evaluator = evaluator
            self.durations_dict = durations_dict
            self.name = name
            self.bus = EventBus.get_instance()

        def __call__(self, *args, **kwargs):
            start_time = time.perf_counter()
            # Notify start
            self.bus.publish(
                Event("EVAL_START", "runner", {"evaluator": self.name, "query_id": kwargs.get("query_id", "unknown")})
            )
            # Handle both __call__ and evaluate()
            if callable(self.evaluator):
                result = self.evaluator(*args, **kwargs)
            else:
                result = self.evaluator.evaluate(**kwargs)
            duration_for_event = time.perf_counter() - start_time

            # Notify completion
            status = result.get("status", "unknown") if isinstance(result, dict) else "unknown"
            score = result.get("score") if isinstance(result, dict) else None

            self.bus.publish(
                Event(
                    "EVAL_COMPLETE",
                    "runner",
                    {
                        "evaluator": self.name,
                        "query_id": kwargs.get("query_id", "unknown"),
                        "duration_ms": duration_for_event * 1000,
                        "status": status,
                        "score": score,
                        "result": result,
                    },
                )
            )

            duration_total = time.perf_counter() - start_time

            # Accumulate duration (includes wrapper + event overhead)
            self.durations_dict[self.name] = self.durations_dict.get(self.name, 0.0) + duration_total

            return result

    # Configure evaluators for the evaluate() API with timing wrappers
    evaluators = {}
    evaluator_config = {}

    for evaluator in loaded_evaluators:
        name = evaluator.name
        logger.info(f"Configuring evaluator: {name}")

        # Wrap with timing
        evaluators[name] = TimingWrapper(evaluator, evaluator_durations, name)

        # Set config mapping
        evaluator_config[name] = {"column_mapping": evaluator.config_mapping}

    # Run evaluation
    logger.info("Running evaluate() API")
    output_path = output_dir / "evaluation_results.json"
    output_dir.mkdir(parents=True, exist_ok=True)

    # Phase 8.1: Measure evaluation run timing
    eval_start_time = time.perf_counter()

    try:
        # Do NOT pass output_path - Azure SDK has JSON serialization issues with NaT
        result = evaluate(
            data=str(dataset_path),
            evaluators=evaluators,
            evaluator_config=evaluator_config,
        )

        # Phase 8.1: Calculate total evaluation time
        eval_end_time = time.perf_counter()
        eval_total_seconds = eval_end_time - eval_start_time

        logger.info("Evaluation completed successfully")
        logger.info(f"Evaluation duration: {eval_total_seconds:.2f}s")
        logger.info(f"Results saved to {output_path}")

        # Clean NaN/NaT values from result before returning
        # (Azure SDK may return pandas objects with NaT values)
        def clean_nat_values(obj):
            """Recursively replace NaN/NaT with None for JSON compatibility."""
            if isinstance(obj, dict):
                return {k: clean_nat_values(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [clean_nat_values(v) for v in obj]
            elif hasattr(obj, "__class__"):
                class_name = str(obj.__class__)
                if "NaTType" in class_name or "NaT" in class_name:
                    return None
                elif "Timestamp" in class_name:
                    return obj.isoformat()
                elif "DataFrame" in class_name:
                    # Convert DataFrame to dict without NaT
                    return obj.fillna("").to_dict(orient="records")
            try:
                if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
                    return None
            except (TypeError, ValueError):
                pass
            return obj

        result = clean_nat_values(result)

        # Phase 8.1: Add evaluator timing to result
        if isinstance(result, dict):
            result["eval_total_seconds"] = eval_total_seconds
            result["evaluator_durations"] = evaluator_durations
            durations_sum = sum(evaluator_durations.values())
            result["eval_overhead_seconds"] = max(0.0, eval_total_seconds - durations_sum)

        # Save results to file
        with open(output_path, "w") as f:
            json.dump(result, f, indent=2, default=str)

        return result
    except Exception as e:
        logger.error(f"Evaluation failed: {e}")
        raise


def get_semantic_mode() -> str:
    """
    Detect semantic evaluator mode based on Azure credentials.

    Returns:
        "azure" if AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_API_KEY are set, else "fallback"
    """
    import os

    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT", "").strip()
    api_key = os.getenv("AZURE_OPENAI_API_KEY", "").strip()

    if endpoint and api_key:
        return "azure"
    return "fallback"


def generate_summary_report(result: dict, output_dir: Path, verbose: bool = False) -> dict:
    """
    Generate human-readable summary report from evaluation results.

    Args:
        result: Evaluation results from evaluate() API
        output_dir: Directory to save report
        verbose: Enable verbose logging

    Returns:
        Summary report dictionary
    """
    logger.info("Generating summary report")

    # Detect dataset type from results (if available)
    dataset_type = "unknown"
    data_integrity_applicable = False
    expected_baseline = 0.40  # Default mixed baseline

    # Try to infer from result data if present
    if isinstance(result, dict) and "rows" in result:
        # Extract dataset from first few rows (sample-based detection)
        sample_dataset = result.get("rows", [])[:10]  # Sample first 10 rows
        dataset_type, data_integrity_applicable = detect_dataset_type(sample_dataset)

        # Set expected baseline based on type
        if dataset_type == "artifactless":
            expected_baseline = 0.33  # Artifact-less baseline ~33%
        elif dataset_type == "artifactbased":
            expected_baseline = 0.50  # Artifact-based baseline ~50%
        else:  # mixed
            expected_baseline = 0.40  # Mixed baseline ~40%

    summary = {
        "evaluation_timestamp": str(Path(output_dir).stat().st_mtime),
        "semantic_mode": get_semantic_mode(),
        "dataset_type": dataset_type,
        "data_integrity_applicable": data_integrity_applicable,
        "expected_baseline_pass_rate": expected_baseline,
        "total_evaluated": 0,
        "eval_total_seconds": result.get("eval_total_seconds", 0.0),  # Phase 8.1
        "evaluator_durations": result.get("evaluator_durations", {}),  # Phase 8.1
        "metrics": {
            "step_accuracy": {
                "pass": 0,
                "partial": 0,
                "fail": 0,
                "skipped": 0,
                "counted": 0,
                "avg_score": 0.0,
            },
            "data_integrity": {
                "pass": 0,
                "partial": 0,
                "fail": 0,
                "skipped": 0,
                "counted": 0,
                "avg_score": 0.0,
            },
            "completion_rate": {
                "pass": 0,
                "partial": 0,
                "fail": 0,
                "skipped": 0,
                "counted": 0,
                "avg_score": 0.0,
            },
            "semantic_quality": {
                "pass": 0,
                "partial": 0,
                "fail": 0,
                "skipped": 0,
                "counted": 0,
                "avg_score": 0.0,
            },
            "performance_governance": {
                "pass": 0,
                "partial": 0,
                "fail": 0,
                "skipped": 0,
                "counted": 0,
                "avg_score": 0.0,
            },
        },
        "overall_pass_rate": 0.0,
        "details": result if verbose else None,
    }

    # Parse results and aggregate (assuming result is dict with evaluator results)
    if isinstance(result, dict):
        # Results from evaluate() API include row-level and aggregate metrics
        if "rows" in result:
            summary["total_evaluated"] = len(result["rows"])

            # Aggregate metrics per evaluator
            # PATCH B: Track skipped results separately and exclude from pass_rate calculation
            for row in result["rows"]:
                # Evaluator results are flattened keys in the row (e.g., "outputs.step_accuracy.status")
                for metric_name in [
                    "step_accuracy",
                    "data_integrity",
                    "completion_rate",
                    "semantic_quality",
                    "performance_governance",
                ]:
                    status_key = f"outputs.{metric_name}.status"
                    if status_key in row:
                        status = row[status_key]
                        if status == "skipped":
                            summary["metrics"][metric_name]["skipped"] += 1
                        elif status in ["pass", "partial", "fail"]:
                            summary["metrics"][metric_name][status] += 1
                            summary["metrics"][metric_name]["counted"] += 1

        # Include aggregate metrics if present
        if "metrics" in result:
            summary["aggregate_metrics"] = result["metrics"]

    # Calculate overall pass rate
    # PATCH B: Only count results where counted==true (exclude skipped)
    total_counted = sum(summary["metrics"][m]["counted"] for m in summary["metrics"])
    if total_counted > 0:
        total_passed = sum(summary["metrics"][m]["pass"] for m in summary["metrics"])
        summary["overall_pass_rate"] = total_passed / total_counted
        summary["overall_pass_rate_percent"] = round(summary["overall_pass_rate"] * 100, 2)
    else:
        summary["overall_pass_rate"] = 0.0
        summary["overall_pass_rate_percent"] = 0.0

    # Save summary report (with NaN/NaT cleanup)
    report_path = output_dir / "evaluation_summary.json"

    def clean_for_json(obj):
        """Recursively clean NaN/NaT values for JSON serialization."""
        if isinstance(obj, dict):
            return {k: clean_for_json(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [clean_for_json(v) for v in obj]
        elif (
            isinstance(obj, float)
            and (math.isnan(obj) or math.isinf(obj))
            or hasattr(obj, "__class__")
            and ("NaTType" in str(obj.__class__) or "Timestamp" in str(obj.__class__))
        ):
            if hasattr(obj, "isoformat"):
                return obj.isoformat()
            return None
        else:
            return obj

    summary_clean = clean_for_json(summary)

    with open(report_path, "w") as f:
        json.dump(summary_clean, f, indent=2, default=str)

    logger.info(f"Summary report saved to {report_path}")

    # Phase 5: Track trends and detect regressions
    try:
        history_path = output_dir / "evaluation_history.json"
        tracker = TrendTracker(history_path=history_path)
        trend_results = tracker.track_run(summary_clean)

        if trend_results.get("alerts"):
            logger.warning("\n" + "!" * 30)
            logger.warning("REGRESSIONS DETECTED")
            for alert in trend_results["alerts"]:
                logger.warning(f"- {alert['message']}")
            logger.warning("!" * 30 + "\n")
        else:
            logger.info("No pass-rate regressions detected vs 7-day average.")

        summary["trend_analysis"] = trend_results
    except Exception as e:
        logger.warning(f"Trend tracking failed: {e}")

    return summary


def main(
    queries_path: Path = None,
    responses_path: Path = None,
    output_dir: Path = None,
    verbose: bool = False,
) -> int:
    """
    Main entry point for evaluation.

    Args:
        queries_path: Path to queries.json
        responses_path: Path to responses.json
        output_dir: Output directory for results
        verbose: Enable verbose logging

    Returns:
        Exit code (0=success, 1=failure)
    """
    try:
        # Use defaults if not provided
        repo_root = Path(__file__).parent.parent
        eval_dir = repo_root / "eval"

        queries_path = queries_path or (eval_dir / "queries.json")
        responses_path = responses_path or (eval_dir / "responses.json")
        output_dir = output_dir or (eval_dir / "results")

        logger.info("Evaluation Configuration:")
        logger.info(f"  Queries:   {queries_path}")
        logger.info(f"  Responses: {responses_path}")
        logger.info(f"  Output:    {output_dir}")

        # Validate input files exist
        if not queries_path.exists():
            raise FileNotFoundError(f"Queries file not found: {queries_path}")
        if not responses_path.exists():
            raise FileNotFoundError(f"Responses file not found: {responses_path}")

        # Load data
        queries = load_queries(queries_path)
        responses = load_responses(responses_path)

        # Load performance metrics (Phase 8.2)
        metrics_path = repo_root / "output" / "PERFORMANCE_SUMMARY.json"
        performance_metrics = None
        if metrics_path.exists():
            try:
                with open(metrics_path) as f:
                    performance_metrics = json.load(f)
                logger.info(f"Loaded performance metrics from {metrics_path}")
            except Exception as e:
                logger.warning(f"Failed to load performance metrics: {e}")
        else:
            logger.info(f"Performance metrics not found at {metrics_path} (skipping governance check)")

        # Create combined dataset
        dataset = create_evaluation_dataset(queries, responses, performance_metrics)

        # Save as JSONL (required by SDK)
        dataset_jsonl = output_dir / "evaluation_dataset.jsonl"
        save_jsonl(dataset, dataset_jsonl)

        # Run evaluation
        result = run_evaluation(dataset_jsonl, output_dir, verbose=verbose)

        # Generate summary report
        summary = generate_summary_report(result, output_dir, verbose=verbose)

        # Phase 8.3: Persist comprehensive performance history
        try:
            # Merge existing performance metrics (verify/hashing) with new eval metrics
            pm_data = performance_metrics or {}
            evaluator_durations = summary.get("evaluator_durations", {})

            # Construct metrics object
            metrics = PerformanceMetrics(
                verify_total_seconds=pm_data.get("verify_total_seconds", 0.0),
                hashing_seconds=pm_data.get("hashing_seconds", 0.0),
                files_hashed_count=pm_data.get("files_hashed_count", 0),
                cache_hit_rate=pm_data.get("cache_hit_rate", 0.0),
                tests_seconds=pm_data.get("tests_seconds", 0.0),
                audit_seconds=pm_data.get("audit_seconds", 0.0),
                # Eval metrics from current run
                eval_seconds=summary.get("eval_total_seconds", 0.0),
                eval_step_accuracy_seconds=evaluator_durations.get("step_accuracy"),
                eval_data_integrity_seconds=evaluator_durations.get("data_integrity"),
                eval_completion_rate_seconds=evaluator_durations.get("completion_rate"),
                eval_semantic_quality_seconds=evaluator_durations.get("semantic_quality"),
                eval_performance_governance_seconds=evaluator_durations.get("performance_governance"),
            )

            # Append to history
            history_path = repo_root / "output" / "performance_history.json"
            append_to_history(history_path, metrics)
            logger.info(f"Appended performance metrics to {history_path}")

        except Exception as e:
            logger.warning(f"Failed to persist performance history: {e}")

        # Print summary to console
        logger.info("\n" + "=" * 60)
        logger.info("EVALUATION SUMMARY")
        logger.info("=" * 60)
        logger.info(f"Total Evaluated:     {summary['total_evaluated']}")
        logger.info(f"Overall Pass Rate:   {summary['overall_pass_rate']:.1%}")
        logger.info("\nMetrics Breakdown:")
        for metric_name, scores in summary["metrics"].items():
            logger.info(f"  {metric_name}:")
            logger.info(f"    Pass:    {scores['pass']}")
            if scores.get("partial") is not None:
                logger.info(f"    Partial: {scores['partial']}")
            logger.info(f"    Fail:    {scores['fail']}")
        logger.info("=" * 60 + "\n")

        # Phase 3: Run Diagnostics
        state = SharedState.get_instance()
        # In a real run, state would be populated by the agents.
        # Here we just init diagnostics with current state
        diagnostics = DiagnosticAgent(state)
        findings = diagnostics.run_diagnostics(summary)

        if findings:
            logger.info("\n" + "=" * 60)
            logger.info("DIAGNOSTIC REPORT")
            logger.info("=" * 60)
            report = diagnostics.generate_report()
            # Print report lines cleaner
            for line in report.split("\n"):
                logger.info(line)
            logger.info("=" * 60 + "\n")

        return 0

    except Exception as e:
        logger.error(f"Evaluation failed: {e}", exc_info=verbose)
        return 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate vo3lkr automation using custom evaluators")
    parser.add_argument(
        "--queries",
        type=Path,
        help="Path to queries.json",
    )
    parser.add_argument(
        "--responses",
        type=Path,
        help="Path to responses.json",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Output directory for evaluation results",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args()
    exit_code = main(
        queries_path=args.queries,
        responses_path=args.responses,
        output_dir=args.output,
        verbose=args.verbose,
    )
    sys.exit(exit_code)
