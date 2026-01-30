"""
Phase 110: Predictive Context Pre-fetching.
Uses the ForecastingEngine to predict future memory needs and pre-loads them into the cache.
"""

import asyncio
import logging
from datetime import datetime
from typing import Any

from src.memory.manager import get_memory_manager
from src.speculative_engine import get_speculative_engine
from src.utils.forecasting import ForecastingEngine

logger = logging.getLogger("ContextPrefetcher")


class ContextPrefetcher:
    """
    Predicts and pre-fetches memory contexts based on current system activity
    and speculative execution paths.
    """

    def __init__(self, memory_manager=None, forecasting_engine=None):
        self.memory = memory_manager or get_memory_manager()
        self.forecaster = forecasting_engine or ForecastingEngine()
        self.spec_engine = get_speculative_engine()
        self._prefetch_cache: dict[str, Any] = {}
        self._lock = asyncio.Lock()

    async def prefetch_for_workflow(self, workflow: list[str], completed_agents: list[str]):
        """
        Predicts the next agents and pre-fetches their likely required contexts.
        """
        # 1. Predict next agents using SpeculativeEngine
        next_agents = self.spec_engine.predict_next_agents(workflow, completed_agents)
        if not next_agents:
            return

        logger.info(f"PHASE 110: Prefetching context for predicted agents: {next_agents}")

        tasks = []
        for agent_name in next_agents:
            # 2. Search memory for relevant context for these agents
            # We use the agent name as a primary search term
            tasks.append(self._prefetch_agent_context(agent_name))

        await asyncio.gather(*tasks)

    async def prefetch_context(self, agent_name: str):
        """
        Public interface for pre-fetching context for a specific agent.
        """
        return await self._prefetch_agent_context(agent_name)

    async def _prefetch_agent_context(self, agent_name: str):
        """
        Searches and caches context for a specific agent.
        """
        try:
            # Search memory for the agent's typical tasks or domain
            results = self.memory.search(query=f"context for {agent_name} agent tasks", limit=5)

            async with self._lock:
                self._prefetch_cache[agent_name] = {
                    "timestamp": datetime.now().isoformat(),
                    "results": [r.content for r in results],
                }

            logger.debug(f"Prefetched {len(results)} items for agent {agent_name}")
        except Exception as e:
            logger.error(f"Prefetch failed for {agent_name}: {e}")

    def get_prefetched_context(self, agent_name: str) -> list[str] | None:
        """
        Returns prefetched context for an agent if available.
        """
        data = self._prefetch_cache.get(agent_name)
        if data:
            # Optional: Check TTL here
            return data["results"]
        return None


# Singleton accessor
_prefetcher = None


def get_context_prefetcher():
    global _prefetcher
    if _prefetcher is None:
        _prefetcher = ContextPrefetcher()
    return _prefetcher
