"""
Scoring Accuracy Evaluator

Validates that the Auto-Generator produces correct 0-100 scores for product ideas.

Score calculation components:
- Category: 0-30 points (direct from query.category)
- Detail: 0-25 points (based on description.length)
- Ownership: 0-20 points (if owner assigned: +20, else: +5)
- Status: 0-10 points (reviewed: 10, analyzed: 7, drafted: 5, other: 3)
- Market: 0-15 points (conversion_rate*100 + traffic/200 - risk)
Total: 0-100 (capped)
"""

from typing import Any


class ScoringAccuracyEvaluator:
    """Evaluator for scoring algorithm correctness."""

    def __init__(self):
        """Initialize evaluator."""
        self.name = "scoring_accuracy"

    def __call__(self, *, query: dict[str, Any], expected_response: dict[str, Any], **kwargs) -> dict[str, Any]:
        """
        Evaluate scoring accuracy.

        Args:
            query: Input product idea from test dataset
            expected_response: Expected decision object with correct score
            **kwargs: Additional arguments (unused)

        Returns:
            dict with status ("pass"|"partial"|"fail"), score (0-1), and reason
        """
        try:
            # Extract actual and expected scores
            expected_score = expected_response.get("decision", {}).get("score")
            if expected_score is None:
                return {
                    "status": "fail",
                    "score": 0.0,
                    "reason": "Expected response missing decision.score",
                }

            # Recalculate score to verify correctness
            calculated_score = self._calculate_score(query)

            # Allow small tolerance for rounding (±1 point)
            tolerance = 1
            difference = abs(calculated_score - expected_score)

            if difference <= tolerance:
                return {
                    "status": "pass",
                    "score": 1.0,
                    "reason": f"Score correct: {calculated_score}/100 (expected: {expected_score})",
                    "calculated": calculated_score,
                    "expected": expected_score,
                    "difference": difference,
                }
            elif difference <= 3:
                return {
                    "status": "partial",
                    "score": 0.5,
                    "reason": f"Score off by {difference} points: {calculated_score}/100 (expected: {expected_score})",
                    "calculated": calculated_score,
                    "expected": expected_score,
                    "difference": difference,
                }
            else:
                return {
                    "status": "fail",
                    "score": 0.0,
                    "reason": f"Score mismatch by {difference} points: {calculated_score}/100 (expected: {expected_score})",
                    "calculated": calculated_score,
                    "expected": expected_score,
                    "difference": difference,
                }

        except Exception as e:
            return {
                "status": "fail",
                "score": 0.0,
                "reason": f"Error calculating score: {str(e)}",
            }

    def _calculate_score(self, idea: dict[str, Any]) -> int:
        """
        Calculate product idea score (0-100).

        Components (matching generate_eval_responses.py exactly):
        - Category: 0-30 (direct numeric)
        - Detail: 0-25 (description length / 10, min 25)
        - Ownership: 0-20 (owner assigned: +20, else: +5)
        - Status: 0-10 (reviewed: 10, analyzed: 7, drafted: 5, other: 3)
        - Market: 0-15 (conversion*100 + traffic/200 - risk, max 15, min 0)
        """
        score = 0

        # Category score (0-30) - direct value
        score += int(idea.get("category", 0))

        # Detail score (0-25) - description length / 10
        desc_length = len(str(idea.get("description", "")).strip())
        detail_score = min(25, desc_length // 10)
        score += detail_score

        # Ownership score (0-20)
        if idea.get("owner"):
            score += 20
        else:
            score += 5

        # Status score (0-10)
        status = str(idea.get("status", "")).lower().strip()
        if status == "reviewed":
            score += 10
        elif status == "analyzed":
            score += 7
        elif status == "drafted":
            score += 5
        else:
            score += 3

        # Market factors (0-15)
        conversion_rate = float(idea.get("conversion_rate", 0))
        traffic = float(idea.get("traffic_monthly", 0))
        risk = float(idea.get("risk", 5))

        market_score = min(15, max(0, int(conversion_rate * 100 + traffic / 200 - risk)))
        score += market_score

        # Final score: capped at 0-100
        return min(100, max(0, score))
