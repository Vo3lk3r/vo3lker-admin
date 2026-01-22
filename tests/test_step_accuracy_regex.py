from eval.evaluators.step_accuracy import StepAccuracyEvaluator


def test_step_accuracy_regex_matching():
    """Test regex matching capability in StepAccuracyEvaluator."""
    evaluator = StepAccuracyEvaluator()

    # Case 1: Regex pattern matching
    # Expected: "Build.*Success" (Regex)
    # Actual: "Build Project (Release) Success"
    # Current behavior: Fails (normalized mismatch)
    # Desired behavior: Pass (regex match)

    expected_steps = ["Build.*Success"]
    steps_executed = [{"name": "Build Project (Release) Success", "status": "ok", "exit_code": 0}]

    result = evaluator(
        query_id="test_regex_001",
        expected_exit_code=0,
        expected_steps=expected_steps,
        actual_exit_code=0,
        steps_executed=steps_executed,
    )

    # Check if match was found
    details = result["step_details"]["Build.*Success"]

    # Assert that we want this to pass
    assert details["accuracy"] == 1.0
    assert details["actual"] == "Build Project (Release) Success"


def test_step_accuracy_mixed_matching():
    """Test mixed exact, fuzzy, and regex matching."""
    evaluator = StepAccuracyEvaluator()

    expected_steps = [
        "Init",  # Exact
        "Install Deps",  # Fuzzy (case/punctuation)
        r"Test Run \d+",  # Regex
    ]

    steps_executed = [
        {"name": "Init", "status": "ok", "exit_code": 0},
        {"name": "install-deps", "status": "ok", "exit_code": 0},
        {"name": "Test Run 123", "status": "ok", "exit_code": 0},
    ]

    result = evaluator(
        query_id="test_regex_002",
        expected_exit_code=0,
        expected_steps=expected_steps,
        actual_exit_code=0,
        steps_executed=steps_executed,
    )

    assert result["step_details"]["Init"]["accuracy"] == 1.0
    assert result["step_details"]["Install Deps"]["accuracy"] == 1.0
    assert result["step_details"][r"Test Run \d+"]["accuracy"] == 1.0
    assert result["steps_match_rate"] == 1.0
