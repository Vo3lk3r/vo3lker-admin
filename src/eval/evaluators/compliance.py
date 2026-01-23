from typing import Any

from src.eval.evaluators.base import BaseEvaluator, EvaluationResult


class ComplianceEvaluator(BaseEvaluator):
    """
    Evaluates content against a list of mandatory constraints (regex or keywords).
    Deterministic check (no LLM).
    """

    async def evaluate(self, content: str, context: dict[str, Any] | None = None) -> EvaluationResult:
        context = context or {}
        must_contain = context.get("must_contain", [])
        must_not_contain = context.get("must_not_contain", [])

        failures = []

        # Check mandatory items
        for item in must_contain:
            if item.lower() not in content.lower():
                failures.append(f"Missing required phrase: '{item}'")

        # Check forbidden items
        for item in must_not_contain:
            if item.lower() in content.lower():
                failures.append(f"Contains forbidden phrase: '{item}'")

        if not failures:
            return EvaluationResult(score=1.0, reason="All compliance checks passed")
        else:
            score = max(0.0, 1.0 - (len(failures) * 0.2))  # Penalize 0.2 per failure
            return EvaluationResult(score=score, reason="Compliance violations found", metadata={"failures": failures})
