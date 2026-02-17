"""
Phase 110: Predictive Context Pre-fetching.
Uses the ForecastingEngine to predict future memory needs and pre-loads them into the cache.
"""

import asyncio
import logging
from datetime import datetime
from typing import Any

from src.governance.budget_auditor import get_budget_auditor
from src.llm_client import LLMClient
from src.memory.manager import get_memory_manager
from src.shared_state import get_shared_state_manager
from src.speculative_engine import get_speculative_engine
from src.utils.forecasting import ForecastingEngine

logger = logging.getLogger("ContextPrefetcher")


class ContextPrefetcher:
    """
    Predicts and pre-fetches memory contexts based on current system activity
    and speculative execution paths.
    """

    def __init__(self, memory_manager=None, forecasting_engine=None, llm_client=None, budget_auditor=None):
        self.memory = memory_manager or get_memory_manager()
        self.forecaster = forecasting_engine or ForecastingEngine()
        self.spec_engine = get_speculative_engine()
        self.state_manager = get_shared_state_manager()
        self.llm = llm_client or LLMClient()
        self.budget_auditor = budget_auditor or get_budget_auditor()
        self._prefetch_cache: dict[str, Any] = {}
        self._lock = asyncio.Lock()

    async def prefetch_for_workflow(
        self, workflow: list[str], completed_agents: list[str], workflow_context: str | None = None
    ):
        """
        Predicts the next agents and pre-fetches their likely required contexts.
        Also prefetches context for the overall workflow goal if provided.
        """
        # PHASE 110: Budget-Aware Prefetching
        usage = self.budget_auditor.get_budget_usage()
        if usage > 0.95:
            logger.warning(f"PHASE 110: Skipping prefetch due to high budget usage ({usage:.2%})")
            return

        # 1. Predict next agents using SpeculativeEngine
        workflow = workflow if isinstance(workflow, list) else []
        completed_agents = completed_agents if isinstance(completed_agents, list) else []
        next_agents = self.spec_engine.predict_next_agents(workflow, completed_agents)
        if not isinstance(next_agents, list):
            next_agents = []

        logger.info(f"PHASE 110: Prefetching context for predicted agents: {next_agents}")

        tasks = []
        # Prefetch for agents
        for agent_name in next_agents:
            if not agent_name:
                continue
            tasks.append(self._prefetch_agent_context(str(agent_name)))

        # 2. Prefetch for workflow context/goal if provided
        if workflow_context:
            tasks.append(self._prefetch_query_context(workflow_context))

        if tasks:
            await asyncio.gather(*tasks)

        # PHASE 118: Persist prefetch cache to shared state if distributed
        if not isinstance(self.state_manager.backend, (dict, type(None))):
            await self.state_manager.set("memory.prefetch_cache", self._prefetch_cache, agent_name="ContextPrefetcher")

    async def _prefetch_query_context(self, query: str):
        """Searches and caches context for a generic query/goal."""
        query = str(query or "").strip()
        if not query or len(query) < 3:
            return
        try:
            results = self.memory.search(query=query, limit=5)
            async with self._lock:
                self._prefetch_cache[query] = {
                    "timestamp": datetime.now().isoformat(),
                    "results": [str(getattr(r, "content", "")) for r in results if getattr(r, "content", "")],
                    "type": "query",
                }
            logger.debug(f"Prefetched {len(results)} items for query: {query[:30]}...")
        except Exception as e:
            logger.error(f"Query prefetch failed for {query[:30]}: {e}")

    async def prefetch_context(self, agent_name: str):
        """
        Public interface for pre-fetching context for a specific agent.
        """
        return await self._prefetch_agent_context(agent_name)

    async def _prefetch_agent_context(self, agent_name: str):
        """
        Searches and caches context for a specific agent based on its capabilities.
        """
        agent_name = str(agent_name or "").strip()
        if not agent_name:
            return
        try:
            # Phase 110: Capability-Aware Search
            query = f"context for {agent_name} agent tasks"

            # Optimization: Specific queries for known agents
            if "Legal" in agent_name:
                query = "regulatory compliance GDPR data residency social media law"
            elif "Finance" in agent_name:
                query = "financial audit budget allocation expense approval"
            elif "DevOps" in agent_name:
                query = "infrastructure deployment automation CI/CD diagnostics"
            elif "Content" in agent_name:
                query = "content creation SEO strategy platform drafts"

            results = self.memory.search(query=query, limit=5)
            if not isinstance(results, list):
                results = []

            async with self._lock:
                self._prefetch_cache[agent_name] = {
                    "timestamp": datetime.now().isoformat(),
                    "results": [str(getattr(r, "content", "")) for r in results if getattr(r, "content", "")],
                    "type": "agent",
                }

            logger.debug(f"Prefetched {len(results)} items for agent {agent_name} (query: {query})")
        except Exception as e:
            logger.error(f"Prefetch failed for {agent_name}: {e}")

    async def holographic_synthesis(self):
        """
        PHASE 132: Summarizes pre-fetched contexts to save space/tokens using LLM.
        """
        if not self.llm.is_available():
            logger.warning("LLM not available for holographic synthesis, using fallback.")
            return await self._fallback_synthesis()

        async with self._lock:
            items_to_synthesize = []
            for key, data in self._prefetch_cache.items():
                results = data.get("results", [])
                if len(results) > 1 and not data.get("synthesized_at"):
                    items_to_synthesize.append((key, results))

            if not items_to_synthesize:
                return

            logger.info(f"PHASE 132: Synthesizing {len(items_to_synthesize)} prefetch entries.")

            for key, results in items_to_synthesize:
                context_str = "\n".join([f"- {r}" for r in results])
                system_prompt = "You are VO3LK3R_MEMORY_COMPRESSOR. Condense the following context into a single, high-density paragraph that preserves all key facts, entities, and decisions."
                user_prompt = f"Context for '{key}':\n\n{context_str}"

                try:
                    response = await self.llm.generate_async(
                        system_prompt=system_prompt, user_prompt=user_prompt, max_tokens=300, temperature=0.3
                    )

                    if response and "content" in response:
                        self._prefetch_cache[key]["results"] = [f"[SYNTHESIZED] {response['content']}"]
                        self._prefetch_cache[key]["synthesized_at"] = datetime.now().isoformat()
                        logger.debug(f"Synthesized context for {key}")
                except Exception as e:
                    logger.error(f"Synthesis failed for {key}: {e}")

        # Persist update
        if not isinstance(self.state_manager.backend, (dict, type(None))):
            await self.state_manager.set("memory.prefetch_cache", self._prefetch_cache, agent_name="ContextPrefetcher")

    async def _fallback_synthesis(self):
        """Fallback simulation for holographic synthesis."""
        async with self._lock:
            for _, data in self._prefetch_cache.items():
                results = data.get("results", [])
                if len(results) > 2:
                    combined = " | ".join(results[:3])
                    data["results"] = [f"[SYNTHESIZED-FALLBACK] {combined[:500]}..."]
                    data["synthesized_at"] = datetime.now().isoformat()
        logger.info("PHASE 132: Fallback holographic synthesis completed.")

    def get_prefetched_context(self, agent_name: str) -> list[str] | None:
        """
        Returns prefetched context for an agent if available.
        Checks both local cache and shared state.
        """
        # Try local cache first
        data = self._prefetch_cache.get(str(agent_name))

        # Try shared state if not in local cache
        if not data:
            remote_cache = self.state_manager.get("memory.prefetch_cache", {})
            data = remote_cache.get(str(agent_name))
            if data:
                # Sync back to local
                self._prefetch_cache[str(agent_name)] = data

        if isinstance(data, dict):
            results = data.get("results")
            if isinstance(results, list):
                return results
        return None


# Singleton accessor
_prefetcher = None


def get_context_prefetcher():
    global _prefetcher
    if _prefetcher is None:
        _prefetcher = ContextPrefetcher()
    return _prefetcher
