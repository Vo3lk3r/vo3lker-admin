"""
Phase 113: Multi-Model Cross-Validation & Verification Agent.
Implements an agent that uses multiple models to verify results for high-stakes tasks.
"""

import asyncio
from typing import Any

from src.agents.base import Agent
from src.llm_client import LLMClient
from src.prompts import render


class VerificationAgent(Agent):
    """
    Agent specialized in cross-validating results using multiple LLM models.
    """

    DEFAULT_CAPABILITIES = ["cross_validation", "result_verification", "consensus_analysis"]

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        result_to_verify = input_data.get("result_to_verify")
        criteria = input_data.get("criteria", "Accuracy, completeness, and alignment with goals.")

        if not result_to_verify:
            raise ValueError("Missing 'result_to_verify' in input_data")

        # Define models to use for verification
        # In a real scenario, we might use a large model and a medium model
        models = [
            "gpt-4o",  # Primary (High reasoning)
            "claude-3-5-sonnet",  # Secondary (High precision)
        ]

        # In this environment, we might be limited to what's available or mocked
        # We'll use LLMClient which handles routing.

        verification_tasks = []
        for model in models:
            verification_tasks.append(self._verify_with_model(model, result_to_verify, criteria))

        # Run parallel validations
        validation_results = await asyncio.gather(*verification_tasks)

        # Synthesize consensus
        report = await self._synthesize_consensus(validation_results, result_to_verify)

        return report

    async def _verify_with_model(self, model: str, result_to_verify: Any, criteria: str) -> dict[str, Any]:
        """Performs verification using a specific model."""
        # Use a temperature of 0.0 for consistent verification results
        client = LLMClient(model=model, temperature=0.0)

        system_prompt = render("verification_specialist_system", criteria=criteria)
        user_prompt = render("verification_specialist_user", result=result_to_verify)

        try:
            response = await client.generate_async(system_prompt=system_prompt, user_prompt=user_prompt, max_tokens=500)

            # Try to parse JSON from response
            import json
            import re

            content = response["content"]
            # Basic JSON extraction
            json_match = re.search(r"\{.*\}", content, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group(0))
                data["model"] = model
                return data
            else:
                return {"model": model, "score": 50, "recommendation": "FAIL", "error": "Failed to parse JSON response"}
        except Exception as e:
            return {"model": model, "score": 0, "recommendation": "FAIL", "error": str(e)}

    async def _synthesize_consensus(self, results: list[dict[str, Any]], original_result: Any) -> dict[str, Any]:
        """Synthesizes multiple validation results into a single consensus report."""
        avg_score = sum(r.get("score", 0) for r in results) / len(results)
        pass_count = sum(1 for r in results if r.get("recommendation") == "PASS")

        consensus = "FAIL"
        if pass_count == len(results):
            consensus = "PASS"
        elif pass_count > 0:
            consensus = "PARTIAL_CONSENSUS"

        return {
            "consensus_status": consensus,
            "average_score": avg_score,
            "individual_results": results,
            "verified": consensus == "PASS" and avg_score >= 80,
        }

    def _validate_input(self, input_data: dict[str, Any]) -> None:
        if "result_to_verify" not in input_data:
            raise ValueError("Input must contain 'result_to_verify'")
