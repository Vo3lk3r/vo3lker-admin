"""
PHASE 150: Prompt Auditor.
Evaluates the quality of communication between the user and the AI,
identifying ambiguities and providing feedback for better results.
"""

import logging
from typing import Any

from src.llm_client import LLMClient

logger = logging.getLogger(__name__)


class PromptAuditor:
    """
    Auditor to evaluate prompt clarity and effectiveness.
    """

    def __init__(self):
        self.llm = LLMClient()

    async def audit_interaction(self, user_prompt: str, ai_response: str) -> dict[str, Any]:
        """
        Analyzes a single interaction for quality and clarity.
        """
        prompt = f"""
Audit the following interaction between a human user and an AI assistant.

USER PROMPT:
{user_prompt}

AI RESPONSE:
{ai_response[:1000]}...

Please evaluate:
1. **Präzision des Prompts**: War die Anweisung klar oder mehrdeutig?
2. **Kontext-Abdeckung**: Hat der User alle notwendigen Informationen geliefert?
3. **Erfolgs-Quote**: Hat die KI das eigentliche Ziel des Users beim ersten Versuch verstanden?
4. **Verbesserungs-Vorschlag**: Wie hätte der User den Prompt formulieren müssen, um ein noch besseres Ergebnis zu erzielen?

Beantworte in Deutsch.
"""

        try:
            audit_raw = await self.llm.generate_async(
                system_prompt="You are VO3LK3R_PROMPT_AUDITOR. Your job is to improve the communication efficiency between humans and AI.",
                user_prompt=prompt,
                max_tokens=1000,
            )

            audit = audit_raw if isinstance(audit_raw, str) else audit_raw.get("content", "")

            return {"audit": audit, "score": self._calculate_heuristic_score(user_prompt, audit)}
        except Exception as e:
            logger.error(f"PHASE 150: Prompt audit failed: {e}")
            return {"error": str(e)}

    def _calculate_heuristic_score(self, prompt: str, audit: str) -> float:
        """Simple heuristic score based on prompt length and audit keywords."""
        score = 0.5
        if len(prompt) > 50:
            score += 0.1
        if len(prompt) > 200:
            score += 0.1
        if "klar" in audit.lower() or "präzise" in audit.lower():
            score += 0.2
        if "mehrdeutig" in audit.lower():
            score -= 0.2
        return min(1.0, max(0.0, score))
