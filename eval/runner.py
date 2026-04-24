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
import json
import math  # For checking NaN values
import sys
import time  # For evaluator timing (Phase 8.1)
from datetime import datetime
from pathlib import Path

from src.logging_config import get_logger

# Set up logging
logger = get_logger(__name__)


class TimingWrapper:
    """Wrapper to measure execution time of evaluators (Phase 8.1)."""

    def __init__(self, name: str, evaluator, durations_dict: dict[str, float]):
        self.name = name
        self.evaluator = evaluator
        self.durations_dict = durations_dict
        if name not in self.durations_dict:
            self.durations_dict[name] = 0.0

    def __call__(self, *args, **kwargs):
        start = time.perf_counter()
        try:
            result = self.evaluator(*args, **kwargs)
        finally:
            duration = time.perf_counter() - start
            self.durations_dict[self.name] += duration
        return result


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


def create_evaluation_dataset(queries: list[dict], responses: dict) -> list[dict]:
    """
    Create evaluation dataset by merging queries with responses.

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


def _run_evaluation_local(dataset_path: Path, output_dir: Path) -> dict:
    """
    Local fallback evaluation that runs all evaluators directly without the Azure SDK.

    Used automatically when ``azure.ai.evaluation`` is not installed.  Produces the
    same ``{"rows": [...]}`` structure as the Azure SDK path so that
    ``generate_summary_report`` and callers work identically.
    """
    try:
        from evaluators import (
            CompletionRateEvaluator,
            CostGovernanceEvaluator,
            DataIntegrityEvaluator,
            PerformanceGovernanceEvaluator,
            SemanticQualityEvaluator,
            StepAccuracyEvaluator,
        )
    except ImportError:
        from eval.evaluators import (
            CompletionRateEvaluator,
            CostGovernanceEvaluator,
            DataIntegrityEvaluator,
            PerformanceGovernanceEvaluator,
            SemanticQualityEvaluator,
            StepAccuracyEvaluator,
        )

    evaluators_map = {
        "step_accuracy": StepAccuracyEvaluator(),
        "data_integrity": DataIntegrityEvaluator(),
        "completion_rate": CompletionRateEvaluator(),
        "semantic_quality": SemanticQualityEvaluator(),
        "performance_governance": PerformanceGovernanceEvaluator(),
        "cost_governance": CostGovernanceEvaluator(),
    }

    # column_mapping: param_name -> data field name (extracted from "${data.FIELD}")
    evaluator_column_maps: dict[str, dict[str, str]] = {
        "step_accuracy": {
            "query_id": "query_id",
            "expected_exit_code": "expected_exit_code",
            "expected_steps": "expected_steps",
            "actual_exit_code": "exit_code",
            "steps_executed": "steps_executed",
        },
        "data_integrity": {
            "query_id": "query_id",
            "file_to_check": "file_to_check",
            "schema_file": "schema_file",
            "validation_rules": "validation_rules",
            "validation_results": "validation_results",
        },
        "completion_rate": {
            "query_id": "query_id",
            "status": "status",
            "exit_code": "exit_code",
            "counts": "counts",
            "steps_executed": "steps_executed",
            "artifacts": "artifacts",
        },
        "semantic_quality": {
            "query_id": "query_id",
            "exit_code": "exit_code",
            "status": "status",
            "output_sample": "description",
        },
        "performance_governance": {
            "query_id": "query_id",
        },
        "cost_governance": {
            "query_id": "query_id",
            "token_usage": "token_usage",
        },
    }

    records: list[dict] = []
    with open(dataset_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))

    rows: list[dict] = []
    for record in records:
        row: dict = dict(record)
        for ev_name, evaluator in evaluators_map.items():
            col_map = evaluator_column_maps.get(ev_name, {})
            kwargs: dict = {param: record.get(field) for param, field in col_map.items()}
            try:
                ev_result = evaluator(**kwargs)
                if isinstance(ev_result, dict):
                    for k, v in ev_result.items():
                        row[f"outputs.{ev_name}.{k}"] = v
            except Exception as exc:
                logger.warning(f"Evaluator {ev_name} failed for {record.get('query_id')}: {exc}")
                row[f"outputs.{ev_name}.status"] = "fail"
                row[f"outputs.{ev_name}.error"] = str(exc)
        rows.append(row)

    result: dict = {"rows": rows}

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "evaluation_results.json"
    with open(output_path, "w") as f:
        json.dump(result, f, indent=2, default=str)

    logger.info(f"Local evaluation completed: {len(rows)} records → {output_path}")
    return result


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

        # Try relative import first, then absolute
        try:
            from evaluators import (
                CompletionRateEvaluator,
                CostGovernanceEvaluator,
                DataIntegrityEvaluator,
                PerformanceGovernanceEvaluator,
                SemanticQualityEvaluator,
                StepAccuracyEvaluator,
            )
        except ImportError:
            from eval.evaluators import (
                CompletionRateEvaluator,
                CostGovernanceEvaluator,
                DataIntegrityEvaluator,
                PerformanceGovernanceEvaluator,
                SemanticQualityEvaluator,
                StepAccuracyEvaluator,
            )
    except ImportError as e:
        logger.warning(f"azure.ai.evaluation not available ({e}); using local fallback evaluation")
        return _run_evaluation_local(dataset_path, output_dir)

    # Initialize evaluators
    logger.info("Initializing evaluators")
    step_accuracy_evaluator = StepAccuracyEvaluator()
    data_integrity_evaluator = DataIntegrityEvaluator()
    completion_rate_evaluator = CompletionRateEvaluator()
    semantic_quality_evaluator = SemanticQualityEvaluator()
    performance_governance_evaluator = PerformanceGovernanceEvaluator()
    cost_governance_evaluator = CostGovernanceEvaluator()

    # Configure evaluators for the evaluate() API
    evaluators = {
        "step_accuracy": step_accuracy_evaluator,
        "data_integrity": data_integrity_evaluator,
        "completion_rate": completion_rate_evaluator,
        "semantic_quality": semantic_quality_evaluator,
        "performance_governance": performance_governance_evaluator,
        "cost_governance": cost_governance_evaluator,
    }

    # Phase 8.1: Track evaluator durations
    evaluator_durations = {}

    evaluator_config = {
        "step_accuracy": {
            "column_mapping": {
                "query_id": "${data.query_id}",
                "expected_exit_code": "${data.expected_exit_code}",
                "expected_steps": "${data.expected_steps}",
                "actual_exit_code": "${data.exit_code}",
                "steps_executed": "${data.steps_executed}",
            }
        },
        "data_integrity": {
            "column_mapping": {
                "query_id": "${data.query_id}",
                "file_to_check": "${data.file_to_check}",
                "schema_file": "${data.schema_file}",
                "validation_rules": "${data.validation_rules}",
                "validation_results": "${data.validation_results}",
            }
        },
        "completion_rate": {
            "column_mapping": {
                "query_id": "${data.query_id}",
                "status": "${data.status}",
                "exit_code": "${data.exit_code}",
                "counts": "${data.counts}",
                "steps_executed": "${data.steps_executed}",
                "artifacts": "${data.artifacts}",
            }
        },
        "semantic_quality": {
            "column_mapping": {
                "query_id": "${data.query_id}",
                "exit_code": "${data.exit_code}",
                "status": "${data.status}",
                "output_sample": "${data.description}",
            }
        },
        "performance_governance": {
            "column_mapping": {
                "query_id": "${data.query_id}",
            }
        },
        "cost_governance": {
            "column_mapping": {
                "query_id": "${data.query_id}",
                # token_usage is optional; evaluator handles None
                "token_usage": "${data.token_usage}",
            }
        },
    }

    # Wrap evaluators for timing
    for name, evaluator in evaluators.items():
        evaluators[name] = TimingWrapper(name, evaluator, evaluator_durations)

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

        # Phase 8.1: Write PERFORMANCE_SUMMARY.json
        perf_summary = {
            "schema_version": "1.1",
            "generated_at": datetime.now().isoformat(),
            "metrics": {
                "eval_seconds": eval_total_seconds,
                "evaluator_durations": evaluator_durations,
                "verify_total_seconds": eval_total_seconds,  # Approximation for now
            },
        }
        perf_summary_path = output_dir / "PERFORMANCE_SUMMARY.json"
        with open(perf_summary_path, "w") as f:
            json.dump(perf_summary, f, indent=2, default=str)
        logger.info(f"Performance summary written to: {perf_summary_path}")

        # Manual save since we disabled SDK auto-save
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
        },
        "overall_pass_rate": 0.0,
        "details": result if verbose else None,
    }

    # Parse results and aggregate (assuming result is dict with evaluator results)
    governance_violations = []

    if isinstance(result, dict):
        # Results from evaluate() API include row-level and aggregate metrics
        if "rows" in result:
            summary["total_evaluated"] = len(result["rows"])

            # Check for governance violations in the first row (global check)
            if len(result["rows"]) > 0:
                first_row = result["rows"][0]
                # Try to get performance_governance output
                # It might be in 'outputs.performance_governance' (dict) or flattened keys
                pg_out = first_row.get("outputs.performance_governance")
                if isinstance(pg_out, dict):
                    governance_violations = pg_out.get("violations", [])

                # Also check for flattened keys if needed (though list values usually stay as lists in objects)
                # If we can't find it easily, we default to empty list

            # Aggregate metrics per evaluator
            # PATCH B: Track skipped results separately and exclude from pass_rate calculation
            for row in result["rows"]:
                # Evaluator results are flattened keys in the row (e.g., "outputs.step_accuracy.status")
                for metric_name in ["step_accuracy", "data_integrity", "completion_rate", "semantic_quality"]:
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

    # Phase 8.4: Add governance violations to summary
    summary["governance_violations"] = governance_violations

    # Calculate overall pass rate
    # PATCH B: Only count results where counted==true (exclude skipped)
    total_counted = sum(summary["metrics"][m]["counted"] for m in summary["metrics"])
    if total_counted > 0:
        total_passed = sum(summary["metrics"][m]["pass"] for m in summary["metrics"])
        summary["overall_pass_rate"] = total_passed / total_counted
    else:
        summary["overall_pass_rate"] = 0.0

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
            and "NaTType" in str(obj.__class__)
        ):
            return None
        else:
            return obj

    summary_clean = clean_for_json(summary)

    with open(report_path, "w") as f:
        json.dump(summary_clean, f, indent=2)

    logger.info(f"Summary report saved to {report_path}")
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

        # Create combined dataset
        dataset = create_evaluation_dataset(queries, responses)

        # Save as JSONL (required by SDK)
        dataset_jsonl = output_dir / "evaluation_dataset.jsonl"
        save_jsonl(dataset, dataset_jsonl)

        # Run evaluation
        result = run_evaluation(dataset_jsonl, output_dir, verbose=verbose)

        # Generate summary report
        summary = generate_summary_report(result, output_dir, verbose=verbose)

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
            logger.info(f"    Partial: {scores['partial']}")
            logger.info(f"    Fail:    {scores['fail']}")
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
