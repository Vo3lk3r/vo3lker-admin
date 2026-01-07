"""
Evaluator: Pipeline Completion Rate

Metric 3: Measures automation pipeline success rate and artifact generation.

Purpose:
  - Tracks percentage of successful autopilot runs
  - Measures artifact generation (ingested, built, casepacks)
  - Calculates overall pipeline completion metrics
"""

from __future__ import annotations


class CompletionRateEvaluator:
    """
    Code-based evaluator for pipeline completion rate.

    Measures success rate of automation pipelines and tracks artifact generation.
    """

    def __init__(self):
        """Initialize completion rate evaluator."""
        pass

    def __call__(
        self,
        *,
        query_id: str,
        status: str,
        exit_code: int,
        counts: dict | None = None,
        steps_executed: list[dict] | None = None,
        artifacts: list[dict] | None = None,
        **kwargs,
    ) -> dict:
        """
        Evaluate pipeline completion rate.

        Args:
            query_id: Unique identifier for the test query
            status: Overall execution status (success, fail, partial)
            exit_code: Exit code from execution (0=success)
            counts: Dictionary with ingested_count, queued_count, built_count, casepacks_count
            steps_executed: List of executed steps with status
            artifacts: List of generated artifacts
            **kwargs: Additional arguments (ignored)

        Returns:
            Dictionary with evaluation results:
            - completion_success: bool (exit_code == 0)
            - artifact_generation_rate: float (0.0-1.0)
            - step_completion_rate: float (0.0-1.0)
            - work_output_score: float (0.0-1.0)
            - pipeline_score: float (0.0-1.0)
            - status: str (pass/fail/partial)
        """
        # Ensure types are correct
        try:
            exit_code = int(exit_code) if exit_code is not None else 1
        except (ValueError, TypeError):
            exit_code = 1

        # Ensure counts is dict or None
        if counts is not None and not isinstance(counts, dict):
            counts = None

        # Ensure steps_executed is list or None
        if steps_executed is not None and not isinstance(steps_executed, list):
            steps_executed = None

        # Ensure artifacts is list or None
        if artifacts is not None and not isinstance(artifacts, list):
            artifacts = None

        results = {
            "query_id": query_id,
            "actual_status": status,
            "exit_code": exit_code,
            "completion_success": exit_code == 0,
            "artifact_generation_rate": 0.0,
            "step_completion_rate": 0.0,
            "work_output_score": 0.0,
            "pipeline_score": 0.0,
            "status": "fail",
            "details": {},
        }

        # Artifact generation rate (how many artifacts were created)
        if artifacts:
            results["artifact_generation_rate"] = min(
                1.0, len(artifacts) / max(1, len(artifacts))
            )  # 1.0 if any artifacts
            results["details"]["artifact_count"] = len(artifacts)
            results["details"]["artifact_types"] = [a.get("type") for a in artifacts]

        # Step completion rate
        if steps_executed:
            successful_steps = sum(
                1 for s in steps_executed if s.get("status") in ["ok", "dryrun"]
            )
            total_steps = len(steps_executed)
            results["step_completion_rate"] = (
                successful_steps / total_steps if total_steps > 0 else 0.0
            )
            results["details"]["successful_steps"] = successful_steps
            results["details"]["total_steps"] = total_steps

        # Work output score (based on counts)
        if counts:
            ingested = counts.get("ingested_count", 0)
            built = counts.get("built_count", 0)
            casepacks = counts.get("casepacks_count", 0)
            errors = counts.get("errors_count", 0)

            # Normalize: max 3 per category (ingested, built, casepacks)
            work_sum = min(ingested, 3) + min(built, 3) + min(casepacks, 3)
            max_work = 9  # 3 + 3 + 3
            results["work_output_score"] = work_sum / max_work if max_work > 0 else 0.0

            results["details"]["ingested_count"] = ingested
            results["details"]["built_count"] = built
            results["details"]["casepacks_count"] = casepacks
            results["details"]["errors_count"] = errors

            # Flag if no work was done
            if work_sum == 0:
                results["details"]["no_work_done"] = True

        # Calculate overall pipeline score
        # 40% completion_success, 30% step_completion, 30% work_output
        completion_weight = 0.4
        step_weight = 0.3
        work_weight = 0.3

        pipeline_score = (
            float(results["completion_success"]) * completion_weight
            + results["step_completion_rate"] * step_weight
            + results["work_output_score"] * work_weight
        )
        results["pipeline_score"] = pipeline_score

        # Determine status
        if pipeline_score >= 0.8:
            results["status"] = "pass"
        elif pipeline_score >= 0.5:
            results["status"] = "partial"
        else:
            results["status"] = "fail"

        return results
