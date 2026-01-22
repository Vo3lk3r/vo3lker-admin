import argparse
import json
import sys
from pathlib import Path

import yaml

# Add project root to sys.path
project_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(project_root))

from eval.runner import generate_summary_report, run_evaluation  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Run evaluation suite")
    parser.add_argument("--suite", required=True, choices=["smoke", "core", "regression", "adversarial"])
    parser.add_argument("--output", default="eval/reports")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    # Load config
    config_path = project_root / "eval/configs/datasets.yaml"
    if not config_path.exists():
        print(f"Error: Config not found at {config_path}")
        return 1

    with open(config_path) as f:
        config = yaml.safe_load(f)

    suite_config = config["datasets"].get(args.suite)
    if not suite_config:
        print(f"Error: Suite '{args.suite}' not found in config")
        return 1

    dataset_rel_path = suite_config["path"]
    dataset_path = project_root / dataset_rel_path

    if not dataset_path.exists():
        print(f"Error: Dataset not found at {dataset_path}")
        print("Please ensure the dataset file exists before running the evaluation.")
        return 1

    output_dir = project_root / args.output
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Running suite: {args.suite}")
    print(f"Dataset: {dataset_path}")
    print(f"Output: {output_dir}")

    try:
        # Pre-process dataset to inject default values (similar to runner.create_evaluation_dataset)
        processed_records = []
        with open(dataset_path) as f:
            for line in f:
                if not line.strip():
                    continue
                record = json.loads(line)

                # Global fields
                if "output_dir" not in record:
                    record["output_dir"] = "output"

                # DataIntegrityEvaluator
                if "validation_results" not in record:
                    record["validation_results"] = {}
                if "file_to_check" not in record:
                    record["file_to_check"] = None
                if "schema_file" not in record:
                    record["schema_file"] = None
                if "validation_rules" not in record:
                    record["validation_rules"] = None
                if "case_dir" not in record:
                    record["case_dir"] = record.get("casePath")
                if "artifact_paths" not in record:
                    assets = record.get("assets")
                    record["artifact_paths"] = assets if assets else None

                # CompletionRateEvaluator
                if "expected_outputs" not in record:
                    record["expected_outputs"] = None
                if "counts" not in record:
                    record["counts"] = {}
                if "artifacts" not in record:
                    record["artifacts"] = 0
                if "artifacts_generated" not in record:
                    record["artifacts_generated"] = None
                if "test_environment" not in record:
                    record["test_environment"] = True

                # StepAccuracyEvaluator
                if "expected_steps" not in record or not record["expected_steps"]:
                    record["expected_steps"] = None
                if "steps_executed" not in record:
                    record["steps_executed"] = []

                # SemanticQualityEvaluator
                if "command_type" not in record:
                    parts = str(record.get("query_id", "")).split("_")
                    record["command_type"] = parts[0] if parts else "unknown"
                if "output_sample" not in record:
                    record["output_sample"] = record.get("description", "")
                if "error_category" not in record:
                    record["error_category"] = None
                if "expected_exit_code" not in record:
                    record["expected_exit_code"] = None

                # PerformanceGovernanceEvaluator
                if "performance_metrics" not in record:
                    record["performance_metrics"] = None

                processed_records.append(record)

        # Save processed dataset to temp file
        temp_dataset_path = output_dir / f"{dataset_path.stem}_processed.jsonl"
        with open(temp_dataset_path, "w") as f:
            for record in processed_records:
                f.write(json.dumps(record) + "\n")

        print(f"Processed dataset saved to {temp_dataset_path}")

        # Run eval on processed dataset
        result = run_evaluation(temp_dataset_path, output_dir, verbose=args.verbose)

        # Generate summary
        summary = generate_summary_report(result, output_dir, verbose=args.verbose)

        print(f"Evaluation complete. Pass rate: {summary['overall_pass_rate']:.1%}")
        return 0
    except Exception as e:
        print(f"Evaluation failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
