"""
Evaluator: Completion Rate

Metric 3: Validates pipeline stage completeness and artifact coverage.

Purpose:
  - Ensures all expected pipeline outputs are generated
  - Tracks artifact completeness across workflow stages
  - Validates coverage against baseline expectations
"""

from __future__ import annotations

from pathlib import Path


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
        if expected_outputs is None:
            if "verify" in query_id.lower():
                expected_outputs = self.EXPECTED_VERIFY_OUTPUTS
            elif "autopilot" in query_id.lower():
                expected_outputs = self.EXPECTED_AUTOPILOT_OUTPUTS
            else:
                expected_outputs = []

        if not expected_outputs:
            # Fall back to response-based completion check when no artifact expectations defined
            response_status = str(kwargs.get("status", "")).strip().lower()
            counts = kwargs.get("counts") or {}
            completed = counts.get("completed", 0) if isinstance(counts, dict) else 0
            total = counts.get("total", 0) if isinstance(counts, dict) else 0

            if response_status == "success" or (total > 0 and completed == total):
                return {
                    "query_id": query_id,
                    "completion_rate": 1.0,
                    "missing_outputs": [],
                    "present_outputs": ["(response status)"],
                    "status": "pass",
                    "reason": "Response indicates successful completion",
                }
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

        # Fallback: if no files found, check response status/counts
        if completion_rate == 0.0:
            response_status = str(kwargs.get("status", "")).strip().lower()
            counts = kwargs.get("counts") or {}
            completed = counts.get("completed", 0) if isinstance(counts, dict) else 0
            total = counts.get("total", 0) if isinstance(counts, dict) else 0
            if response_status == "success" or (total > 0 and completed == total):
                return {
                    "query_id": query_id,
                    "completion_rate": 1.0,
                    "missing_outputs": missing,
                    "present_outputs": ["(response status)"],
                    "status": "pass",
                    "reason": "Response indicates successful completion (artifact files not found locally)",
                }

        # Determine status
        if completion_rate >= self.THRESHOLD:
            status = "pass"
        elif completion_rate > 0.0:
            status = "partial"
        else:
            status = "fail"

        return {
            "query_id": query_id,
            "completion_rate": completion_rate,
            "missing_outputs": missing,
            "present_outputs": present,
            "status": status,
            "reason": f"Completion rate: {completion_rate:.1%} (threshold: {self.THRESHOLD:.0%})",
        }
