import asyncio
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from src.analytics.trace_manager import trace_manager
from src.llm_client import LLMClient
from src.prompts import render
from src.shared_state import get_shared_state_manager

logger = logging.getLogger(__name__)


@dataclass
class Conflict:
    id: str
    key: str
    agents: list[str]
    values: list[Any]
    reasoning: dict[str, str]
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    status: str = "detected"  # detected, resolving, resolved, failed
    resolution: Any = None


class ConflictResolver:
    """
    PHASE 160: Self-Healing Logic for Swarm Conflicts.
    Detects and autonomously resolves conflicts between agents in the swarm.
    """

    _instance = None

    def __new__(cls, llm: LLMClient | None = None):
        if cls._instance is None:
            cls._instance = super(ConflictResolver, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, llm: LLMClient | None = None):
        if self._initialized:
            return
        self._initialized = True
        self.llm = llm or LLMClient()
        self.state = get_shared_state_manager()
        self.conflicts: list[Conflict] = []
        self._lock = asyncio.Lock()

        # Priority mapping for deterministic fallbacks (Phase 160)
        self.priority_map = {
            "AgentOrchestrator": 100,
            "GoalArchitect": 90,
            "LegalNavigatorAgent": 85,
            "FinanceControllerAgent": 85,
            "DevOpsEngineerAgent": 80,
            "ComplianceGuardrails": 95,
            "OmegaInterlock": 110,  # Absolute priority
            "GeneralistAgent": 10,
        }

        logger.info("PHASE 160: ConflictResolver initialized with priority mappings.")

    async def monitor_state_conflicts(self):
        """
        Continuously monitors the shared state for potential conflicts.
        A conflict is defined as multiple agents providing different values for the same key
        within a short time window.
        """
        # This would typically be called by the SharedStateManager or Orchestrator
        pass

    async def detect_conflict(
        self, key: str, agent_a: str, value_a: Any, agent_b: str, value_b: Any
    ) -> Conflict | None:
        """
        Explicitly detect a conflict between two agents for a specific key.
        """
        if value_a == value_b:
            return None

        async with self._lock:
            conflict_id = f"conflict_{len(self.conflicts) + 1}"

            # Extract reasoning from traces if available
            reasoning = {agent_a: self._get_last_reasoning(agent_a), agent_b: self._get_last_reasoning(agent_b)}

            conflict = Conflict(
                id=conflict_id, key=key, agents=[agent_a, agent_b], values=[value_a, value_b], reasoning=reasoning
            )
            self.conflicts.append(conflict)
            logger.warning(f"PHASE 160: Conflict detected on key '{key}' between {agent_a} and {agent_b}.")
            return conflict

    def _get_last_reasoning(self, agent_name: str) -> str:
        """Helper to get the last CoT reasoning for an agent."""
        # 1. Check active traces first
        active_traces = trace_manager.get_active_traces()
        for trace in reversed(list(active_traces.values())):
            if trace.agent_name == agent_name:
                for step in reversed(trace.steps):
                    if step.step_type == "llm_call":
                        # content in CoTStep is the content field
                        content = step.content
                        if isinstance(content, dict):
                            return content.get("prompt_preview", str(content))
                        return str(content)

        # 2. Check persisted traces
        recent_traces = trace_manager.get_recent_traces(limit=20)
        for trace in recent_traces:
            if trace.get("agent_name") == agent_name:
                for step in reversed(trace.get("steps", [])):
                    if step.get("step_type") == "llm_call":
                        content = step.get("content", {})
                        if isinstance(content, dict):
                            return content.get("prompt_preview", str(content))
                        return str(content)

        return "Reasoning unavailable."

    async def resolve_conflict(self, conflict_id: str) -> Any:
        """
        Autonomously resolves a conflict using LLM synthesis with multi-stage fallbacks.
        """
        conflict = next((c for c in self.conflicts if c.id == conflict_id), None)
        if not conflict:
            return None

        conflict.status = "resolving"

        prompt = render(
            "conflict_resolution",
            key=conflict.key,
            agent_a=conflict.agents[0],
            value_a=json.dumps(conflict.values[0]),
            reasoning_a=conflict.reasoning[conflict.agents[0]],
            agent_b=conflict.agents[1],
            value_b=json.dumps(conflict.values[1]),
            reasoning_b=conflict.reasoning[conflict.agents[1]],
        )

        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = await self.llm.generate_async(
                    system_prompt="You are VO3LK3R_CONFLICT_RESOLVER (Phase 160). Your goal is to reconcile conflicting agent outputs into a single optimal value.",
                    user_prompt=prompt,
                    json_mode=True,
                )

                resolution_data = json.loads(response["content"])
                resolved_value = resolution_data.get("resolved_value")
                rationale = resolution_data.get("rationale")
                confidence = resolution_data.get("confidence", 0.0)

                if resolved_value is not None:
                    conflict.resolution = resolved_value
                    conflict.status = "resolved"
                    logger.info(
                        f"PHASE 160: Conflict {conflict_id} resolved (LLM). Confidence: {confidence}. Rationale: {rationale}"
                    )
                    await self.state.set(conflict.key, resolved_value)
                    return resolved_value

            except Exception as e:
                logger.warning(f"PHASE 160: Conflict resolution attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(1)  # Simple backoff

        # --- Fallback Logic: Priority-Based Decision ---
        logger.info(f"PHASE 160: LLM resolution failed for {conflict_id}. Triggering priority-based fallback.")

        agent_a, agent_b = conflict.agents[0], conflict.agents[1]
        prio_a = self.priority_map.get(agent_a, 50)
        prio_b = self.priority_map.get(agent_b, 50)

        if prio_a >= prio_b:
            resolved_value = conflict.values[0]
            chosen_agent = agent_a
        else:
            resolved_value = conflict.values[1]
            chosen_agent = agent_b

        conflict.resolution = resolved_value
        conflict.status = "resolved_fallback"
        logger.info(
            f"PHASE 160: Conflict {conflict_id} resolved via fallback. Chose {chosen_agent} (Priority: {max(prio_a, prio_b)})"
        )

        await self.state.set(conflict.key, resolved_value)
        return resolved_value


def get_conflict_resolver(llm: LLMClient | None = None) -> ConflictResolver:
    return ConflictResolver(llm)


def reset_conflict_resolver_singleton():
    """Reset the singleton instance (for testing)."""
    ConflictResolver._instance = None
