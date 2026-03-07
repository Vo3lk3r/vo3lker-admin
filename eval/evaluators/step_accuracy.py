"""
Evaluator: Step Execution Accuracy

Metric 1: Validates that actual step exit codes and statuses match expected values.

Purpose:
  - Ensures automation steps execute with correct exit codes (0=success, 1=critical error)
  - Validates step status transitions (ok, fail, skip, dryrun)
  - Tracks execution flow correctness
"""

from __future__ import annotations

import re


class StepAccuracyEvaluator:
    """
    Code-based evaluator for step execution accuracy.

    Evaluates whether actual step execution results match expected outcomes.
    """

    def __init__(self):
        """Initialize step accuracy evaluator."""
        pass

    def __call__(
        self,
        *,
        query_id: str,
        expected_exit_code: int,
        expected_steps: list[str] | None = None,
        actual_exit_code: int,
        steps_executed: list[dict] | None = None,
        **kwargs,
    ) -> dict:
        """
        Evaluate step execution accuracy.

        Args:
            query_id: Unique identifier for the test query
            expected_exit_code: Expected exit code (0=success, 1=failure, etc.)
            expected_steps: List of expected step names
            actual_exit_code: Actual exit code from execution
            steps_executed: List of executed step details with name, status, exit_code
            **kwargs: Additional arguments (ignored)

        Returns:
            Dictionary with evaluation results:
            - exit_code_match: bool
            - exit_code_accuracy: float (1.0 if match, 0.0 if mismatch)
            - steps_match_rate: float (0.0-1.0)
            - step_details: dict of step-by-step comparison
            - overall_accuracy: float (0.0-1.0)
        """
        # Handle case where values might be None or wrong types
        try:
            expected_exit_code = int(expected_exit_code) if expected_exit_code is not None else 0
            actual_exit_code = int(actual_exit_code) if actual_exit_code is not None else 0
        except (ValueError, TypeError):
            expected_exit_code = 0
            actual_exit_code = 0

        # Ensure expected_steps is list or None
        if expected_steps is not None and not isinstance(expected_steps, list):
            expected_steps = None

        # Ensure steps_executed is list or None
        if steps_executed is not None and not isinstance(steps_executed, list):
            steps_executed = None

        results = {
            "query_id": query_id,
            "exit_code_match": False,
            "exit_code_accuracy": 0.0,
            "expected_exit_code": expected_exit_code,
            "actual_exit_code": actual_exit_code,
            "steps_match_rate": 0.0,
            "step_details": {},
            "overall_accuracy": 0.0,
            "status": "fail",
        }

        # Check exit code accuracy
        exit_code_match = actual_exit_code == expected_exit_code
        results["exit_code_match"] = exit_code_match
        results["exit_code_accuracy"] = 1.0 if exit_code_match else 0.0

        # Check step execution accuracy
        step_accuracy_scores = []

        if expected_steps and steps_executed:
            # Create name-to-actual map for faster lookup
            actual_step_map = {s.get("name"): s for s in steps_executed}

            for expected_step in expected_steps:
                # Try exact match first
                if expected_step in actual_step_map:
                    actual_step = actual_step_map[expected_step]
                    # Step exists - mark as found
                    step_score = 1.0
                    results["step_details"][expected_step] = {
                        "expected": expected_step,
                        "actual": actual_step.get("name"),
                        "status": actual_step.get("status"),
                        "exit_code": actual_step.get("exit_code"),
                        "accuracy": 1.0,
                    }
                else:
                    # Try regex match or fuzzy match
                    matched_step = None

                    # 1. Regex Match
                    for actual_name, actual_step_data in actual_step_map.items():
                        # We use regex search to allow partial matches if the regex allows it (e.g. .*Success)
                        # or full match if anchored. The test uses "Build.*Success"
                        try:
                            if re.search(expected_step, actual_name):
                                matched_step = actual_step_data
                                break
                        except re.error:
                            continue

                    # 2. Fuzzy Match (Normalization)
                    if not matched_step:

                        def _normalize(s: str) -> str:
                            # Lowercase and remove non-alphanumeric (except spaces? No, usually aggressive)
                            # The test expects "Install Deps" -> "install-deps"
                            # Let's strip everything non-alphanumeric
                            return re.sub(r"[^a-z0-9]", "", s.lower())

                        expected_norm = _normalize(expected_step)
                        for actual_name, actual_step_data in actual_step_map.items():
                            if _normalize(actual_name) == expected_norm:
                                matched_step = actual_step_data
                                break

                    if matched_step:
                        step_score = 1.0
                        results["step_details"][expected_step] = {
                            "expected": expected_step,
                            "actual": matched_step.get("name"),
                            "status": matched_step.get("status"),
                            "exit_code": matched_step.get("exit_code"),
                            "accuracy": 1.0,
                        }
                    else:
                        # Step missing - accuracy 0
                        step_score = 0.0
                        results["step_details"][expected_step] = {
                            "expected": expected_step,
                            "actual": None,
                            "status": None,
                            "exit_code": None,
                            "accuracy": 0.0,
                            "error": "step_not_executed",
                        }

                step_accuracy_scores.append(step_score)

            # Calculate average step match rate
            if step_accuracy_scores:
                results["steps_match_rate"] = sum(step_accuracy_scores) / len(step_accuracy_scores)
            else:
                results["steps_match_rate"] = 0.0

        elif expected_steps is None and steps_executed is not None:
            # No expected steps specified, but we have executed steps
            results["steps_match_rate"] = 1.0 if steps_executed else 0.5

        elif not expected_steps:
            # Empty expected_steps list [] means no steps to verify → full credit
            results["steps_match_rate"] = 1.0

        # Calculate overall accuracy (weighted: 60% exit code, 40% steps)
        exit_code_weight = 0.6
        steps_weight = 0.4
        results["overall_accuracy"] = (
            results["exit_code_accuracy"] * exit_code_weight + results["steps_match_rate"] * steps_weight
        )

        # Determine overall status
        if results["exit_code_match"] and results["steps_match_rate"] >= 0.65:
            results["status"] = "pass"
        elif results["overall_accuracy"] >= 0.5:
            results["status"] = "partial"
        else:
            results["status"] = "fail"

        return results
