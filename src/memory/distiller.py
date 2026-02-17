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
            normalized_topic = str(topic or "").strip()
            if not normalized_topic:
                return ""
            try:
                safe_limit = max(1, int(limit))
            except Exception:
                safe_limit = 20

            # 1. Search for relevant memories
            results = self.memory.search(normalized_topic, limit=safe_limit)
            if not results:
                return ""

            memory_texts_list = []
            for r in results:
                content = str(getattr(r, "content", "") or "").strip()
                if content:
                    memory_texts_list.append(content)
            if not memory_texts_list:
                return ""
            memory_texts = "\n---\n".join(memory_texts_list)

            # 2. Distill via LLM
            system_prompt = render("knowledge_architect_system")

            user_prompt = render("knowledge_architect_user", TOPIC=normalized_topic, MEMORY_TEXTS=memory_texts)

            response = await self.llm.generate_async(system_prompt=system_prompt, user_prompt=user_prompt)

            if isinstance(response, dict):
                distilled_knowledge = str(response.get("content", "")).strip()
            else:
                distilled_knowledge = str(response or "").strip()
            if not distilled_knowledge:
                return ""

            # 3. Store distilled insight back to memory with high importance
            await self.memory.add(
                content=distilled_knowledge,
                metadata={
                    "type": "meta_insight",
                    "topic": normalized_topic,
                    "distilled_from_count": len(results),
                    "importance": 0.9,
                },
            )

            logger.info(f"Distilled {len(results)} memories about '{normalized_topic}' into a meta-insight.")
            return distilled_knowledge

        except Exception as e:
            logger.error(f"Failed to distill memories: {e}")
            return ""
