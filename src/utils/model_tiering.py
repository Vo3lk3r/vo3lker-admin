"""
Model Tiering Engine - Phase 109.
Dynamically routes requests to the most cost-effective and capable LLM.
"""

import logging

from src.llm_client import LLMClient

logger = logging.getLogger("ModelTiering")


class ModelTieringEngine:
    """
    Phasen 104+ Optimierung: Dynamische Auswahl des passenden LLM basierend auf der Task-Komplexität.
    """

    def __init__(self, large_model: str = "llama3.1:8b", small_model: str = "qwen2.5-coder:1.5b-base"):
        self.large_llm = LLMClient(model=large_model)
        self.small_llm = LLMClient(model=small_model)

        self.complex_keywords = [
            "architect",
            "design",
            "refactor",
            "security",
            "ethics",
            "optimization",
            "complex",
            "analysis",
            "synthesis",
        ]

    def select_llm(self, task_description: str, system_overloaded: bool = False) -> LLMClient:
        """
        Selects the appropriate LLM for a given task.
        """
        # If system is overloaded, always prefer small model
        if system_overloaded:
            logger.info("System overloaded: Routing to SMALL model for efficiency.")
            return self.small_llm

        normalized_task = str(task_description or "")

        # Check for complexity keywords
        task_lower = normalized_task.lower()
        is_complex = any(kw in task_lower for kw in self.complex_keywords)

        # Long prompts or specific instructions also trigger large model
        if is_complex or len(normalized_task) > 500:
            large_model_name = getattr(self.large_llm, "model", "<unknown>")
            logger.debug(f"Task complexity detected. Routing to LARGE model: {large_model_name}")
            return self.large_llm

        small_model_name = getattr(self.small_llm, "model", "<unknown>")
        logger.debug(f"Simple task detected. Routing to SMALL model: {small_model_name}")
        return self.small_llm

    async def generate_smart(self, system_prompt: str, user_prompt: str, **kwargs):
        """
        Wrapper that automatically selects the model and generates response.
        """
        normalized_system = str(system_prompt or "")
        normalized_user = str(user_prompt or "")
        llm = self.select_llm(normalized_system + " " + normalized_user)
        return await llm.generate_async(system_prompt=normalized_system, user_prompt=normalized_user, **kwargs)
