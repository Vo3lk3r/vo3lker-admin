"""
Speculative Execution Engine (Phase 103) - Pre-caching agent results to reduce latency.
"""

import asyncio
import hashlib
import json
import time
from dataclasses import dataclass, field
from typing import Any

from src.agents.base import Agent, AgentResult
from src.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class SpeculativeResult:
    """Result of a speculative execution."""

    agent_name: str
    input_hash: str
    result: AgentResult
    timestamp: float = field(default_factory=time.time)
    used: bool = False


class SpeculativeExecutionEngine:
    """
    Handles speculative execution of agents to reduce workflow latency.

    Predicts next agents in a workflow and pre-executes them if resources allow.
    """

    def __init__(self, ttl_seconds: int = 300, max_cache_size: int = 50):
        self.ttl_seconds = ttl_seconds
        self.max_cache_size = max_cache_size
        self._cache: dict[str, SpeculativeResult] = {}
        self._in_progress: dict[str, asyncio.Task] = {}
        self._transition_history: dict[str, dict[str, int]] = {}  # (current_agent) -> {next_agent: count}
        self._lock = asyncio.Lock()
        self.logger = get_logger(__name__)

    def _generate_input_hash(self, input_data: dict[str, Any], relevant_agents: list[str] | None = None) -> str:
        """Generates a stable hash for input data."""
        try:
            # Phase 103: Optimized Hashing
            if relevant_agents:
                relevant_set = set(relevant_agents)
                prefixes = tuple(f"{agent}." for agent in relevant_agents)

                filtered_data = {k: v for k, v in input_data.items() if k in relevant_set or k.startswith(prefixes)}
            else:
                # Filter out volatile fields
                exclude = {"logs", "history", "trace_id", "timestamp", "duration_seconds"}
                filtered_data = {k: v for k, v in input_data.items() if k not in exclude}

            serialized = json.dumps(filtered_data, sort_keys=True, default=str)
            return hashlib.sha256(serialized.encode()).hexdigest()
        except Exception as e:
            self.logger.warning(f"Failed to hash input data: {e}")
            return str(hash(str(input_data)))

    async def get_result(
        self, agent_name: str, input_data: dict[str, Any], relevant_agents: list[str] | None = None
    ) -> AgentResult | None:
        """
        Retrieves a speculative result if available and valid.
        If a speculation is in progress, waits for it.
        """
        input_hash = self._generate_input_hash(input_data, relevant_agents)
        cache_key = f"{agent_name}:{input_hash}"

        # 1. Check cache
        async with self._lock:
            if cache_key in self._cache:
                spec_res = self._cache[cache_key]
                if time.time() - spec_res.timestamp <= self.ttl_seconds:
                    spec_res.used = True
                    self.logger.info(f"Speculative cache HIT for {agent_name}")
                    return spec_res.result
                else:
                    self.logger.info(f"Speculative cache expired for {agent_name}")
                    del self._cache[cache_key]

        # 2. Check in-progress
        task = None
        async with self._lock:
            if cache_key in self._in_progress:
                task = self._in_progress[cache_key]
                self.logger.info(f"Speculation in progress for {agent_name}, waiting...")

        if task:
            try:
                # Wait for the existing speculation task
                await task
                # After waiting, check cache again
                async with self._lock:
                    if cache_key in self._cache:
                        return self._cache[cache_key].result
            except Exception as e:
                self.logger.error(f"Waiting for speculation failed: {e}")

        return None

    async def store_result(
        self, agent_name: str, input_data: dict[str, Any], result: AgentResult, relevant_agents: list[str] | None = None
    ):
        """
        Stores a speculative result in the cache.
        """
        input_hash = self._generate_input_hash(input_data, relevant_agents)
        cache_key = f"{agent_name}:{input_hash}"

        async with self._lock:
            # Eviction if cache is full
            if len(self._cache) >= self.max_cache_size:
                # Remove oldest or already used entry
                oldest_key = min(self._cache.keys(), key=lambda k: self._cache[k].timestamp)
                del self._cache[oldest_key]

            self._cache[cache_key] = SpeculativeResult(agent_name=agent_name, input_hash=input_hash, result=result)
            self.logger.info(f"Speculative result cached for {agent_name}")

    async def speculate(
        self, agent_name: str, agent: Agent, input_data: dict[str, Any], relevant_agents: list[str] | None = None
    ):
        """
        Performs speculative execution of an agent.
        """
        input_hash = self._generate_input_hash(input_data, relevant_agents)
        cache_key = f"{agent_name}:{input_hash}"

        async with self._lock:
            if cache_key in self._cache or cache_key in self._in_progress:
                return  # Already done or in progress

            # Start speculation
            task = asyncio.create_task(self._run_speculation(agent_name, agent, input_data, cache_key, relevant_agents))
            self._in_progress[cache_key] = task

    async def _run_speculation(
        self,
        agent_name: str,
        agent: Agent,
        input_data: dict[str, Any],
        cache_key: str,
        relevant_agents: list[str] | None = None,
    ):
        t_start = time.time()
        self.logger.info(f"Speculating execution for agent: {agent_name}")
        try:
            t_run_start = time.time()
            # PHASE 103: Add _speculative flag to input data for tracking
            speculative_input = input_data.copy()
            speculative_input["_speculative"] = True

            # Ensure we pass the actual result object, not just the output dict
            # If agent.run returns a dict, wrap it.
            raw_result = await agent.run(speculative_input)

            if isinstance(raw_result, AgentResult):
                result = raw_result
            else:
                # Wrap dict into AgentResult
                result = AgentResult(
                    agent_name=agent_name,
                    status="success",
                    output=raw_result,
                    duration_seconds=time.time() - t_run_start,
                )

            t_run_end = time.time()
            duration = t_run_end - t_run_start
            self.logger.info(
                f"Speculation for {agent_name} finished in {duration:.4f}s (Total: {time.time() - t_start:.4f}s)"
            )
            await self.store_result_by_key(cache_key, agent_name, result)
        except Exception as e:
            self.logger.error(f"Speculative execution failed for {agent_name}: {e}")
        finally:
            async with self._lock:
                if cache_key in self._in_progress:
                    del self._in_progress[cache_key]

    async def store_result_by_key(self, cache_key: str, agent_name: str, result: AgentResult):
        async with self._lock:
            # Eviction if cache is full
            if len(self._cache) >= self.max_cache_size:
                oldest_key = min(self._cache.keys(), key=lambda k: self._cache[k].timestamp)
                del self._cache[oldest_key]

            self._cache[cache_key] = SpeculativeResult(
                agent_name=agent_name, input_hash=cache_key.split(":")[-1], result=result
            )
            self.logger.info(f"Speculative result cached for {agent_name}")

    async def record_transition(self, from_agent: str, to_agent: str):
        """Records a transition between agents to improve future predictions."""
        async with self._lock:
            self.logger.info(f"PHASE 103: Recording transition {from_agent} -> {to_agent}")
            if from_agent not in self._transition_history:
                self._transition_history[from_agent] = {}
            self._transition_history[from_agent][to_agent] = self._transition_history[from_agent].get(to_agent, 0) + 1

    def predict_next_agents(self, current_workflow: list[str], completed_agents: list[str]) -> list[str]:
        """
        Predicts which agents are likely to run next.
        Phase 103 Refined: 3-step lookahead with probabilistic ranking.
        """
        if not current_workflow:
            return []

        remaining = [a for a in current_workflow if a not in completed_agents]
        if not remaining:
            return []

        # 1. Start with historical predictions
        predictions = []
        if completed_agents:
            last_agent = completed_agents[-1]
            if last_agent in self._transition_history:
                # Sort next potential agents by frequency
                historical_next = sorted(self._transition_history[last_agent].items(), key=lambda x: x[1], reverse=True)

                # Add historical candidates if they are in the workflow and not completed
                for next_agent, count in historical_next:
                    if next_agent in current_workflow and next_agent not in completed_agents:
                        if next_agent not in predictions:
                            predictions.append(next_agent)
                            if len(predictions) >= 3:
                                break

        # 2. Fill remaining slots with sequential workflow candidates
        for agent in remaining:
            if len(predictions) >= 3:
                break
            if agent not in predictions:
                predictions.append(agent)

        self.logger.info(
            f"PHASE 103: Predicted next agents for workflow {current_workflow} (completed: {completed_agents}): {predictions}"
        )
        return predictions

    async def clear(self):
        """Clears the speculative cache."""
        async with self._lock:
            self._cache.clear()


# Singleton instance accessor
_engine = None


def get_speculative_engine() -> SpeculativeExecutionEngine:
    global _engine
    if _engine is None:
        _engine = SpeculativeExecutionEngine()
    return _engine
