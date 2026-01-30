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
    """

    def __init__(self, llm: LLMClient | None = None):
        # Use a different model than the main one if possible
        self.llm = llm or LLMClient(model="llama3.1:8b")  # Default to a strong auditor model

    async def verify_output(
        self, original_task: str, original_output: str, context: str | None = None
    ) -> dict[str, Any]:
        """
        Cross-validates an output against the original task.
        """
        system_prompt = render("verification_agent_governance_system")

        user_prompt = render(
            "verification_agent_governance_user",
            original_task=original_task,
            original_output=original_output,
            context=context or "None",
        )

        try:
            response_dict = await self.llm.generate_async(
                system_prompt=system_prompt, user_prompt=user_prompt, max_tokens=500
            )
            response_text = response_dict["content"]

            # Robust JSON extraction
            result = parse_json_robustly(response_text)

            if not result:
                result = {"status": "error", "findings": ["Failed to parse verification JSON"]}

            if result.get("status") == "failed":
                logger.warning(f"PHASE 113: Verification FAILED (Risk: {result.get('risk_level')})")
            elif result.get("status") == "warn":
                logger.info("PHASE 113: Verification passed with WARNINGS")
            else:
                logger.debug("PHASE 113: Verification PASSED")

            return result
        except Exception as e:
            logger.error(f"VerificationAgent: Audit failed: {e}")
            return {"status": "error", "error": str(e)}


# Singleton
_verifier = None


def get_verification_agent():
    global _verifier
    if _verifier is None:
        _verifier = VerificationAgent()
    return _verifier
