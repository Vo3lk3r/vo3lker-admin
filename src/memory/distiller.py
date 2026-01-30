"""
Semantic Knowledge Distiller - Phase 107.
Condenses agentic memory into high-level kognitive insights and meta-patterns.
"""

import logging

from src.llm_client import LLMClient
from src.memory.manager import get_memory_manager
from src.prompts import render

logger = logging.getLogger("MemoryDistiller")


class MemoryDistiller:
    """
    Distills high-level insights from raw memory entries.
    """

    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm or LLMClient(model="llama3.1:8b")
        self.memory = get_memory_manager()

    async def distill_recent_memories(self, topic: str, limit: int = 20) -> str:
        """
        Summarizes recent memories on a specific topic into a single meta-insight.
        """
        try:
            # 1. Search for relevant memories
            results = self.memory.search(topic, limit=limit)
            if not results:
                return ""

            memory_texts = "\n---\n".join([r.content for r in results])

            # 2. Distill via LLM
            system_prompt = render("knowledge_architect_system")

            user_prompt = render("knowledge_architect_user", TOPIC=topic, MEMORY_TEXTS=memory_texts)

            response = await self.llm.generate_async(system_prompt=system_prompt, user_prompt=user_prompt)

            distilled_knowledge = response["content"].strip()

            # 3. Store distilled insight back to memory with high importance
            await self.memory.add(
                content=distilled_knowledge,
                metadata={
                    "type": "meta_insight",
                    "topic": topic,
                    "distilled_from_count": len(results),
                    "importance": 0.9,
                },
            )

            logger.info(f"Distilled {len(results)} memories about '{topic}' into a meta-insight.")
            return distilled_knowledge

        except Exception as e:
            logger.error(f"Failed to distill memories: {e}")
            return ""
