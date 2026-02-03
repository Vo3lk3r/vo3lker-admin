"""
Evaluator: Completion Rate

Metric 3: Validates pipeline stage completeness and artifact coverage.

Purpose:
  - Ensures all expected pipeline outputs are generated
  - Tracks artifact completeness across workflow stages
  - Validates coverage against baseline expectations
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)


class CompletionRateEvaluator:
    """
    Code-based evaluator for pipeline completion rate.

    Evaluates whether all expected artifacts and outputs are generated.
    """

    # Expected artifacts for verification workflows
    EXPECTED_VERIFY_OUTPUTS = ["VERIFY_SUMMARY.json", "quality_gate_result.json", "AUDIT_SUMMARY.json"]

    # Expected artifacts for autopilot workflows
    EXPECTED_AUTOPILOT_OUTPUTS = [
        "AUTOPILOT_SUMMARY.json",
        "AUTOPILOT_SUMMARY.md",
        "statepack*.zip",  # glob pattern
    ]

    THRESHOLD = 0.70  # 70% minimum completion rate

    def __init__(self):
        """Initialize completion rate evaluator."""
        pass

    def __call__(
        self,
        *,
        query_id: str,
        expected_outputs: list[str] | None = None,
        output_dir: str | Path = "output",
        **kwargs,
    ) -> dict:
        """
        Evaluate pipeline completion rate.

        Args:
            query_id: Unique identifier for the test query
            expected_outputs: List of expected output file patterns
            output_dir: Directory containing pipeline outputs
            **kwargs: Additional arguments (ignored)

        Returns:
            Dictionary with evaluation results:
            - completion_rate: float (0.0-1.0)
            - missing_outputs: list of missing files
            - present_outputs: list of found files
            - status: "pass"|"partial"|"fail"
        """
        # Auto-detect expected outputs from query type
        dataset_type = kwargs.get("dataset_type", "")
        # Check if we should ignore artifacts (artifactless mode or specific flag)
        if dataset_type == "artifactless" or kwargs.get("ignore_artifacts") is True:
            # Artifactless runs aren't expected to produce standard artifacts
            return {
                "query_id": query_id,
                "completion_rate": 1.0,
                "missing_outputs": [],
                "present_outputs": [],
                "status": "pass",
                "reason": "Artifactless mode or ignore_artifacts=True",
            }

        if expected_outputs is None:
            # Check if this is an error test (which shouldn't have artifacts by default)
            is_error_test = kwargs.get("expected_exit_code", 0) != 0
            if is_error_test:
                return {
                    "query_id": query_id,
                    "completion_rate": 1.0,
                    "missing_outputs": [],
                    "present_outputs": [],
                    "status": "pass",
                    "reason": "Error test (expected_exit_code != 0) - no artifacts expected",
                }

            if "verify" in query_id.lower():
                expected_outputs = self.EXPECTED_VERIFY_OUTPUTS
            elif "autopilot" in query_id.lower():
                expected_outputs = self.EXPECTED_AUTOPILOT_OUTPUTS
            elif "paths" in query_id.lower():
                expected_outputs = ["PATH_SUMMARY.json"]
            elif "bootstrap" in query_id.lower():
                expected_outputs = ["BOOTSTRAP_LOG.json"]
            elif "audit" in query_id.lower():
                expected_outputs = ["AUDIT_SUMMARY.json"]
            else:
                expected_outputs = []

        if not expected_outputs:
            # Check if this is an error test (which shouldn't have artifacts)
            is_error_test = kwargs.get("expected_exit_code", 0) != 0
            if is_error_test:
                return {
                    "query_id": query_id,
                    "completion_rate": 1.0,
                    "missing_outputs": [],
                    "present_outputs": [],
                    "status": "pass",
                    "reason": "Error test (no outputs expected)",
                }

            # No expectations defined - mark as partial
            return {
                "query_id": query_id,
                "completion_rate": 0.0,
                "missing_outputs": [],
                "present_outputs": [],
                "status": "partial",
                "reason": "No expected outputs defined for query type",
            }

        output_path = Path(output_dir) if isinstance(output_dir, str) else output_dir
        if not output_path.exists():
            return {
                "query_id": query_id,
                "completion_rate": 0.0,
                "missing_outputs": expected_outputs,
                "present_outputs": [],
                "status": "fail",
                "reason": f"Output directory missing: {output_dir}",
            }

        present = []
        missing = []

        for expected in expected_outputs:
            # Handle glob patterns (e.g., "statepack*.zip")
            if "*" in expected:
                matches = list(output_path.glob(expected))
                if matches:
                    present.append(expected)
                else:
                    missing.append(expected)
            else:
                # Exact match
                if (output_path / expected).exists():
                    present.append(expected)
                else:
                    missing.append(expected)

        completion_rate = len(present) / len(expected_outputs) if expected_outputs else 0.0

        # Determine status
        threshold = kwargs.get("threshold", self.THRESHOLD)
        if completion_rate >= threshold:
            status = "pass"
        elif completion_rate > 0.0:
            status = "partial"
        else:
            status = "fail"

        # Detailed reason
        if status == "pass":
            reason = f"Completion rate: {completion_rate:.1%} (threshold: {threshold:.0%})"
        else:
            missing_str = ", ".join(missing[:3])
            if len(missing) > 3:
                missing_str += f" and {len(missing) - 3} more"
            reason = f"Missing {len(missing)} artifacts: {missing_str} ({completion_rate:.1%})"

        result = {
            "query_id": query_id,
            "completion_rate": completion_rate,
            "missing_outputs": missing,
            "present_outputs": present,
            "status": status,
            "reason": reason,
        }

        # PHASE 120: Optional mesh submission via environment variable or kwarg
        if kwargs.get("submit_to_mesh") or os.getenv("VO3LK3R_SUBMIT_TO_MESH") == "1":
            try:
                # We use a background task if an event loop is running, otherwise we run it sync
                import asyncio

                from src.governance.eval_mesh import get_eval_mesh

                mesh = get_eval_mesh()
                agent = kwargs.get("target_agent") or str(query_id).split("_")[0]

                coro = mesh.submit_evaluation(
                    target_agent=agent,
                    evaluator_agent="CompletionRateEvaluator",
                    score=completion_rate,
                    feedback=reason,
                    context={
                        "query_id": query_id,
                        "missing": missing,
                        "present": present,
                    },
                )

                try:
                    loop = asyncio.get_running_loop()
                    if loop.is_running():
                        loop.create_task(coro)
                    else:
                        asyncio.run(coro)
                except RuntimeError:
                    asyncio.run(coro)

            except Exception as e:
                logger.warning(f"Failed to submit evaluation to mesh: {e}")

        return result

    async def evaluate_async(
        self,
        *,
        query_id: str,
        expected_outputs: list[str] | None = None,
        output_dir: str | Path = "output",
        submit_to_mesh: bool = False,
        target_agent: str | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """
        Async version of evaluate.

        Args:
            query_id: Unique identifier for the test query
            expected_outputs: List of expected output file patterns
            output_dir: Directory containing pipeline outputs
            submit_to_mesh: Whether to submit results to EvaluationMesh
            target_agent: Name of the agent being evaluated
            **kwargs: Additional arguments

        Returns:
            Dictionary with evaluation results
        """
        result = self.__call__(
            query_id=query_id,
            expected_outputs=expected_outputs,
            output_dir=output_dir,
            **kwargs,
        )

        if submit_to_mesh:
            try:
                from src.governance.eval_mesh import get_eval_mesh

                mesh = get_eval_mesh()

                # Determine target agent (e.g., from query_id)
                agent = target_agent or str(query_id).split("_")[0]

                await mesh.submit_evaluation(
                    target_agent=agent,
                    evaluator_agent="CompletionRateEvaluator",
                    score=result["completion_rate"],
                    feedback=result["reason"],
                    context={
                        "query_id": query_id,
                        "missing": result["missing_outputs"],
                        "present": result["present_outputs"],
                    },
                )
            except Exception as e:
                logger.warning(f"Failed to submit evaluation to mesh: {e}")

        return result
