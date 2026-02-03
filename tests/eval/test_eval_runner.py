import json

import pytest

from eval.runner import generate_summary_report, run_evaluation


@pytest.fixture
def sample_dataset(tmp_path):
    data = [
        {
            "query_id": "test_1",
            "expected_response": "The sky is blue.",
            "actual_response": "The sky is azure blue.",
            "expected_steps": ["step1", "step2"],
            "steps_executed": [{"name": "step1"}, {"name": "step2"}],
            # Fields required by runner.py config
            "schema_file": "",
            "validation_rules": [],
            "file_to_check": "",
            "validation_results": {},
            "exit_code": 0,
            "expected_exit_code": 0,
            "artifacts": [],
            "status": "success",
            "counts": {},
            "description": "Test description",
            # Phase 4/5 required fields
            "output_sample": "Pipeline execution status: success (Exit code: 0)",
            "dataset_type": "artifactless",
            "ignore_artifacts": False,
            "artifact_paths": [],
            "case_dir": str(tmp_path),
            "output_dir": str(tmp_path),
            "expected_outputs": [],
            "threshold": 0.7,
            "token_usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
        },
        {
            "query_id": "test_2",
            "expected_response": "Cats are mammals.",
            "actual_response": "Dogs are mammals.",
            "expected_steps": ["stepA"],
            "steps_executed": [{"name": "stepB"}],
            # Fields required by runner.py config
            "schema_file": "",
            "validation_rules": [],
            "file_to_check": "",
            "validation_results": {},
            "exit_code": 1,
            "expected_exit_code": 0,
            "artifacts": [],
            "status": "fail",
            "counts": {},
            "description": "Test description",
            # Phase 4/5 required fields
            "output_sample": "Pipeline execution status: fail (Exit code: 1)",
            "dataset_type": "artifactless",
            "ignore_artifacts": False,
            "artifact_paths": [],
            "case_dir": str(tmp_path),
            "output_dir": str(tmp_path),
            "expected_outputs": [],
            "threshold": 0.7,
            "token_usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
        },
    ]

    dataset_path = tmp_path / "dataset.jsonl"
    with open(dataset_path, "w") as f:
        for item in data:
            f.write(json.dumps(item) + "\n")

    return dataset_path


def test_evaluation_flow(sample_dataset, tmp_path):
    output_dir = tmp_path / "output"
    output_dir.mkdir()

    # Run Evaluation
    result = run_evaluation(sample_dataset, output_dir)

    # Check for rows (Azure AI Eval SDK standard)
    assert "rows" in result
    assert len(result["rows"]) == 2

    res1 = result["rows"][0]
    res2 = result["rows"][1]

    # Debug: Print keys to see structure
    print(f"Result keys: {res1.keys()}")

    # Check Semantic Similarity
    # Handle flat structure (Azure AI Eval standard) or nested (legacy)
    if "evaluators" in res1:
        score1 = res1["evaluators"]["semantic_quality"]["score"]
    else:
        score1 = res1.get("outputs.semantic_quality.score")

    assert score1 is not None, f"Could not find semantic score in {res1.keys()}"
    assert score1 > 0.6  # Azure blue is close to blue

    if "evaluators" in res2:
        _ = res2["evaluators"]["semantic_quality"]["score"]
    else:
        _ = res2.get("outputs.semantic_quality.score")

    # Check Step Accuracy
    if "evaluators" in res1:
        match_rate1 = res1["evaluators"]["step_accuracy"]["steps_match_rate"]
    else:
        match_rate1 = res1.get("outputs.step_accuracy.steps_match_rate")
    assert match_rate1 == 1.0

    if "evaluators" in res2:
        match_rate2 = res2["evaluators"]["step_accuracy"]["steps_match_rate"]
    else:
        match_rate2 = res2.get("outputs.step_accuracy.steps_match_rate")
    assert match_rate2 == 0.0

    # Generate Summary
    summary = generate_summary_report(result, output_dir)

    assert summary["total_evaluated"] == 2
    # Check pass rate instead of raw passed_queries count since that key is missing
    # One query passed fully, one failed step_accuracy
    # Step accuracy pass: 1 pass, 1 fail
    assert summary["metrics"]["step_accuracy"]["pass"] == 1
    assert summary["metrics"]["step_accuracy"]["fail"] == 1

    # Check semantic score average is present
    assert summary["metrics"]["semantic_quality"]["avg_score"] >= 0

    # Check files created
    assert (output_dir / "evaluation_results.json").exists()
    assert (output_dir / "evaluation_summary.json").exists()
