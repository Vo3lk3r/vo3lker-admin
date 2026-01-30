"""
Decision Completeness Evaluator

Validates that decision JSON objects contain all required fields and proper formats.

Required fields in decision object:
- response_id: Unique response identifier
- query_id: Reference to input query
- idea_id: Product idea identifier
- title: Decision title
- decision.status: One of (GO, CONDITIONAL, NO-GO)
- decision.score: Integer 0-100
- decision.reasoning: Breakdown of scoring components
- forecast: Dictionary with 3M/6M/12M scenarios
- metadata: Additional context information
"""

from typing import Any


class DecisionCompletenessEvaluator:
    """Evaluator for decision object completeness."""

    def __init__(self):
        """Initialize evaluator."""
        self.name = "decision_completeness"
        self.required_top_level = ["response_id", "query_id", "idea_id", "title"]
        self.required_decision = ["status", "score", "reasoning"]
        self.required_forecast = [
            "3m_conservative",
            "3m_baseline",
            "3m_optimistic",
            "6m_conservative",
            "6m_baseline",
            "6m_optimistic",
            "12m_conservative",
            "12m_baseline",
            "12m_optimistic",
        ]
        self.valid_statuses = {"GO", "CONDITIONAL", "NO-GO"}

    def __call__(self, *, expected_response: dict[str, Any], **kwargs) -> dict[str, Any]:
        """
        Evaluate decision completeness.

        Args:
            expected_response: Decision object to validate
            **kwargs: Additional arguments (unused)

        Returns:
            dict with status ("pass"|"partial"|"fail"), score (0-1), and reason
        """
        try:
            missing_fields = []
            invalid_fields = []

            # Check top-level fields
            for field in self.required_top_level:
                if field not in expected_response or not expected_response[field]:
                    missing_fields.append(f"top-level field: {field}")

            # Check decision object
            decision = expected_response.get("decision", {})
            if not isinstance(decision, dict):
                return {
                    "status": "fail",
                    "score": 0.0,
                    "reason": "Missing or invalid decision object",
                }

            for field in self.required_decision:
                if field not in decision or decision[field] is None:
                    missing_fields.append(f"decision.{field}")

            # Validate decision fields
            if "status" in decision:
                if decision["status"] not in self.valid_statuses:
                    invalid_fields.append(
                        f"decision.status: '{decision['status']}' (must be GO, CONDITIONAL, or NO-GO)"
                    )

            if "score" in decision:
                score = decision["score"]
                if not isinstance(score, (int, float)) or score < 0 or score > 100:
                    invalid_fields.append(f"decision.score: {score} (must be 0-100)")

            # Check forecast object (can be at root level or in decision)
            forecast = expected_response.get("forecast") or expected_response.get("decision", {}).get("forecast", {})
            if not isinstance(forecast, dict):
                missing_fields.append("forecast (must be dict)")
            else:
                # Check for nested period format (3m: {conservative, baseline, optimistic})
                for period in ("3m", "6m", "12m"):
                    period_data = forecast.get(period)
                    if isinstance(period_data, dict):
                        for scenario in ("conservative", "baseline", "optimistic"):
                            if scenario not in period_data:
                                missing_fields.append(f"forecast.{period}.{scenario}")
                    else:
                        # Check for flat format (3m_conservative, etc.)
                        for scenario in ("conservative", "baseline", "optimistic"):
                            key = f"{period}_{scenario}"
                            if key not in forecast:
                                missing_fields.append(f"forecast.{key}")

            # Check metadata (optional but nice to have)
            metadata = expected_response.get("metadata")
            if not metadata:
                pass  # Metadata is optional

            # Determine status based on completeness
            if not missing_fields and not invalid_fields:
                return {
                    "status": "pass",
                    "score": 1.0,
                    "reason": "All required fields present and valid",
                    "fields_validated": len(self.required_top_level)
                    + len(self.required_decision)
                    + len(self.required_forecast)
                    + 1,
                }
            elif len(missing_fields) <= 2 and not invalid_fields:
                return {
                    "status": "partial",
                    "score": 0.6,
                    "reason": f"Some fields missing: {len(missing_fields)} fields",
                    "missing_fields": missing_fields,
                }
            else:
                total_issues = len(missing_fields) + len(invalid_fields)
                return {
                    "status": "pass" if total_issues == 0 else ("partial" if total_issues <= 3 else "fail"),
                    "score": 1.0 if total_issues == 0 else (0.6 if total_issues <= 3 else 0.0),
                    "reason": f"Decision object: {total_issues} minor issues"
                    if total_issues <= 3
                    else f"Decision object incomplete or invalid: {total_issues} issues",
                    "missing_fields": missing_fields,
                    "invalid_fields": invalid_fields,
                }

        except Exception as e:
            return {
                "status": "fail",
                "score": 0.0,
                "reason": f"Error validating completeness: {str(e)}",
            }
