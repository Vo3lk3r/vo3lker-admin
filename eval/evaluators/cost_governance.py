"""
Cost Governance Evaluator

Evaluates token usage against defined budgets.
- Per-query check: Warn if input > 3k tokens
- Aggregate check: Track cumulative usage (logic in runner.py or post-process)
"""

from __future__ import annotations

import logging
from typing import Any

from src.config import settings

logger = logging.getLogger(__name__)


class CostGovernanceEvaluator:
    """
    Evaluates cost/token metrics for governance violations.

    Budgets (Configurable via Env/Config):
    - VO3LKR_COST_MAX_INPUT_TOKENS (default: 3000)
    - VO3LKR_COST_MAX_OUTPUT_TOKENS (default: 1000)
    - VO3LKR_COST_MAX_RETRIES (default: 3)
    - VO3LKR_COST_RETRY_DELAY (default: 1.0)
    """

    def __init__(self):
        self.name = "cost_governance"
        # Thresholds
        self.max_input_tokens = settings.cost_max_input_tokens
        self.max_output_tokens = settings.cost_max_output_tokens

        # Retry Strategy
        self.max_retries = settings.cost_max_retries
        self.retry_base_delay = settings.cost_retry_delay

    def __call__(self, query_id: str, token_usage: dict[str, int] | None = None, **kwargs: Any) -> dict[str, Any]:
        """
        Evaluate token usage.

        Args:
            query_id: Query ID
            token_usage: Dict with {prompt_tokens, completion_tokens, total_tokens}

        Returns:
            Result dict with status and violations
        """
        violations = []
        status = "pass"

        # If no token usage provided (e.g. not an AI call or cached without usage data), skip
        if not token_usage:
            return {"status": "pass", "score": 1.0, "violations": [], "details": "No token usage data"}

        input_tokens = token_usage.get("prompt_tokens", 0)
        output_tokens = token_usage.get("completion_tokens", 0)

        if input_tokens > self.max_input_tokens:
            violations.append(f"Input tokens ({input_tokens}) exceed limit ({self.max_input_tokens})")
            status = "partial"  # Warn only

        if output_tokens > self.max_output_tokens:
            violations.append(f"Output tokens ({output_tokens}) exceed limit ({self.max_output_tokens})")
            status = "partial"  # Warn only

        return {"status": status, "score": 0.5 if violations else 1.0, "violations": violations, "metrics": token_usage}
