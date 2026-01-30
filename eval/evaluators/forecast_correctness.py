"""
Forecast Correctness Evaluator

Validates that revenue forecasts (3M/6M/12M) calculate correctly based on score.

Forecast calculation:
- baseline_3m = score × 50
- baseline_6m = baseline_3m × 2
- baseline_12m = baseline_6m × 2
- conservative = baseline × 0.7
- optimistic = baseline × 1.5
"""

from typing import Any


class ForecastCorrectnessEvaluator:
    """Evaluator for revenue forecast correctness."""

    def __init__(self):
        """Initialize evaluator."""
        self.name = "forecast_correctness"

    def __call__(self, *, query: dict[str, Any], expected_response: dict[str, Any], **kwargs) -> dict[str, Any]:
        """
        Evaluate forecast correctness.

        Args:
            query: Input product idea from test dataset
            expected_response: Expected decision object with forecast
            **kwargs: Additional arguments (unused)

        Returns:
            dict with status ("pass"|"partial"|"fail"), score (0-1), and reason
        """
        try:
            # Extract score and expected forecast
            expected_score = expected_response.get("decision", {}).get("score")
            expected_forecast = expected_response.get("forecast", {})

            if not expected_forecast or not expected_score:
                return {
                    "status": "fail",
                    "score": 0.0,
                    "reason": "Expected response missing forecast or score",
                }

            # Calculate expected forecasts
            calculated_forecast = self._calculate_forecast(expected_score)

            # Validate each scenario
            mismatches = []
            tolerance = 1.0  # EUR tolerance

            # Handle both nested format (3m: {conservative, baseline, optimistic}) and flat format
            for period in ("3m", "6m", "12m"):
                period_data = expected_forecast.get(period, {})
                for scenario in ("conservative", "baseline", "optimistic"):
                    expected_val = period_data.get(scenario) if isinstance(period_data, dict) else None
                    if expected_val is None:
                        # Try flat format
                        key = f"{period}_{scenario}"
                        expected_val = expected_forecast.get(key)

                    if expected_val is not None:
                        calculated_val = calculated_forecast[f"{period}_{scenario}"]
                        diff = abs(float(calculated_val) - float(expected_val))

                        if diff > tolerance:
                            mismatches.append(
                                {
                                    "key": f"{period}_{scenario}",
                                    "expected": expected_val,
                                    "calculated": calculated_val,
                                    "difference": diff,
                                }
                            )

            if not mismatches:
                return {
                    "status": "pass",
                    "score": 1.0,
                    "reason": f"All forecast values correct for score {expected_score}",
                    "calculated": calculated_forecast,
                    "expected": expected_forecast,
                }
            elif len(mismatches) <= 2:
                return {
                    "status": "partial",
                    "score": 0.5,
                    "reason": f"{len(mismatches)} forecast values off tolerance",
                    "mismatches": mismatches,
                    "calculated": calculated_forecast,
                    "expected": expected_forecast,
                }
            else:
                return {
                    "status": "fail",
                    "score": 0.0,
                    "reason": f"{len(mismatches)} forecast values incorrect",
                    "mismatches": mismatches,
                    "calculated": calculated_forecast,
                    "expected": expected_forecast,
                }

        except Exception as e:
            return {
                "status": "fail",
                "score": 0.0,
                "reason": f"Error validating forecast: {str(e)}",
            }

    def _calculate_forecast(self, score: int | float) -> dict[str, float]:
        """
        Calculate expected revenue forecast values.

        Formulas:
        - baseline_3m = score × 50
        - baseline_6m = baseline_3m × 2
        - baseline_12m = baseline_6m × 2
        - conservative = baseline × 0.7
        - optimistic = baseline × 1.5
        """
        baseline_3m = score * 50
        baseline_6m = baseline_3m * 2
        baseline_12m = baseline_6m * 2

        return {
            "3m_conservative": round(baseline_3m * 0.7, 2),
            "3m_baseline": round(baseline_3m, 2),
            "3m_optimistic": round(baseline_3m * 1.5, 2),
            "6m_conservative": round(baseline_6m * 0.7, 2),
            "6m_baseline": round(baseline_6m, 2),
            "6m_optimistic": round(baseline_6m * 1.5, 2),
            "12m_conservative": round(baseline_12m * 0.7, 2),
            "12m_baseline": round(baseline_12m, 2),
            "12m_optimistic": round(baseline_12m * 1.5, 2),
        }
