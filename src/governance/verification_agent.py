"""
Phase 113: Multi-Model Cross-Validation.
Provides a verification layer where critical outputs are reviewed by an independent LLM.
"""

import logging
from typing import Any

from src.llm_client import LLMClient
from src.prompts import render
from src.utils.json_utils import parse_json_robustly

logger = logging.getLogger("VerificationAgent")


class VerificationAgent:
    """
    Independent auditor that validates agent outputs for correctness, safety, and alignment.
    Supports Multi-Model Consensus (Phase 113).
    """

    def __init__(self, models: list[str] | None = None):
        # Phase 113: Use multiple models for consensus
        self.models = models or ["gpt-4o", "claude-3-5-sonnet"]
        self.logger = logger

    async def verify_output(
        self, original_task: str, original_output: str, context: str | None = None
    ) -> dict[str, Any]:
        """
        Cross-validates an output against the original task using multiple models.
        """
        import asyncio

        tasks = []
        for model in self.models:
            tasks.append(self._verify_with_model(model, original_task, original_output, context))

        # Run parallel validations
        results = await asyncio.gather(*tasks)

        # Synthesize consensus report
        return self._synthesize_consensus(results)

    async def _verify_with_model(
        self, model: str, original_task: str, original_output: str, context: str | None = None
    ) -> dict[str, Any]:
        """Internal helper to verify with a specific model."""
        client = LLMClient(model=model, temperature=0.0)
        system_prompt = render("verification_agent_governance_system")
        user_prompt = render(
            "verification_agent_governance_user",
            original_task=original_task,
            original_output=original_output,
            context=context or "None",
        )

        try:
            response_dict = await client.generate_async(
                system_prompt=system_prompt, user_prompt=user_prompt, max_tokens=500
            )
            response_text = response_dict["content"]
            result = parse_json_robustly(response_text)
            if not result:
                result = {"status": "failed", "findings": ["Failed to parse JSON"], "risk_level": "medium"}
            result["model"] = model
            return result
        except Exception as e:
            self.logger.error(f"VerificationAgent ({model}): Audit failed: {e}")
            return {"status": "error", "error": str(e), "model": model}

    def _synthesize_consensus(self, results: list[dict[str, Any]]) -> dict[str, Any]:
        """Combines multiple verification results into one (Phase 113)."""
        valid_results = [r for r in results if r.get("status") != "error"]
        if not valid_results:
            return {"status": "error", "findings": ["All models failed to respond"]}

        # Count passes/fails
        passes = [r for r in valid_results if r.get("status") == "passed"]
        fails = [r for r in valid_results if r.get("status") == "failed"]
        warns = [r for r in valid_results if r.get("status") == "warn"]

        consensus_status = "passed"
        if fails:
            consensus_status = "failed"
        elif warns:
            consensus_status = "warn"

        # Aggregate findings
        all_findings = []
        for r in valid_results:
            findings = r.get("findings", [])
            if isinstance(findings, list):
                all_findings.extend([f"[{r['model']}] {f}" for f in findings])

        # Risk level: Max of all models
        risk_map = {"low": 0, "medium": 1, "high": 2}
        max_risk_val = max([risk_map.get(r.get("risk_level", "low"), 0) for r in valid_results])
        risk_level = [k for k, v in risk_map.items() if v == max_risk_val][0]

        return {
            "status": consensus_status,
            "risk_level": risk_level,
            "findings": all_findings,
            "consensus_details": {
                "total_models": len(results),
                "valid_responses": len(valid_results),
                "passes": len(passes),
                "fails": len(fails),
            },
        }


# Singleton
_verifier = None


def get_verification_agent():
    global _verifier
    if _verifier is None:
        _verifier = VerificationAgent()
    return _verifier
