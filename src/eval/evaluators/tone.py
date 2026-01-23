from typing import Any

from src.eval.evaluators.base import BaseEvaluator, EvaluationResult
from src.llm_client import LLMClient


class ToneEvaluator(BaseEvaluator):
    """
    Evaluates if the content matches a specific tone/persona.
    Uses LLM for semantic analysis.
    """

    def __init__(self, llm_client: LLMClient | None = None):
        self.llm = llm_client or LLMClient()

    async def evaluate(self, content: str, context: dict[str, Any] | None = None) -> EvaluationResult:
        context = context or {}
        target_tone = context.get("target_tone", "professional")

        prompt = f"""
        Analyze the text below. Does it match the target tone: "{target_tone}"?

        Text:
        "{content[:1000]}"

        Return JSON only:
        {{
            "score": <float 0.0 to 1.0>,
            "reason": "<brief explanation>"
        }}
        """

        try:
            response = self.llm.generate(
                system_prompt="You are a tone analysis expert.", user_prompt=prompt, json_mode=True
            )

            import json

            data = json.loads(response["content"])
            return EvaluationResult(score=data.get("score", 0.0), reason=data.get("reason", "No reason provided"))
        except Exception as e:
            return EvaluationResult(score=0.0, reason=f"Evaluation failed: {str(e)}")
