import json
import logging
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any

from src.llm_client import LLMClient
from src.prompts import render

logger = logging.getLogger("NeuralSyncEngine")


@dataclass
class NeuralState:
    """
    Represents the 'neural' state of a swarm - its patterns, insights, and performance.
    """

    swarm_id: str
    goal: str
    patterns: list[str]
    success_rate: float
    avg_latency: float
    config_snapshot: dict[str, Any]
    timestamp: float


class NeuralSyncEngine:
    """
    PHASE 133: Cross-Swarm Neural Synchronization.
    Synchronizes kognitive patterns and performance data across swarms.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        from src.memory.holographic_index import get_holographic_memory

        self.memory = get_holographic_memory()
        self.llm = LLMClient()
        logger.info("PHASE 133: NeuralSyncEngine initialized with Holographic Memory.")

    async def broadcast_swarm_state(self, state: NeuralState):
        """
        Broadcasts a swarm's neural state to the federated memory mesh.
        """
        try:
            content = (
                f"TYPE: neural_state\n"
                f"NEURAL STATE: Swarm {state.swarm_id}\n"
                f"GOAL: {state.goal}\n"
                f"PATTERNS: {', '.join(state.patterns)}\n"
                f"SUCCESS RATE: {state.success_rate:.2f}\n"
                f"LATENCY: {state.avg_latency:.2f}s"
            )
            metadata = {
                "type": "neural_state",
                "swarm_id": state.swarm_id,
                "goal": state.goal[:100],
                "success_rate": state.success_rate,
                "timestamp": state.timestamp,
                "data": json.dumps(asdict(state)),
            }
            self.memory.add(content, metadata)
            logger.info(f"PHASE 133: Broadcasted neural state for swarm {state.swarm_id}")
        except Exception as e:
            logger.error(f"PHASE 133: Failed to broadcast neural state: {e}")

    async def get_relevant_neural_context(self, current_goal: str, limit: int = 5) -> list[NeuralState]:
        """
        Retrieves relevant neural states from other swarms to inform current operations.
        PHASE 139: Prefers holographic nodes for condensed cross-swarm context.
        """
        try:
            # Search for both raw states and holographic summaries
            search_query = f"TYPE: neural_state GOAL: {current_goal}"
            items = self.memory.search(search_query, limit=limit)

            states = []
            for item in items:
                # If it's a holographic node, it represents multiple states condensed
                if item.metadata.get("type") == "holographic_node":
                    # We create a pseudo-NeuralState from the holographic summary
                    # This allows the existing synthesis logic to work with condensed data
                    states.append(
                        NeuralState(
                            swarm_id=f"hologram_{item.metadata.get('topic', 'unknown')}",
                            goal=current_goal,
                            patterns=[item.content[:200] + "..."],  # Patterns are in the summary
                            success_rate=item.metadata.get("avg_success_rate", 0.0),
                            avg_latency=item.metadata.get("avg_latency", 0.0),
                            config_snapshot={"is_holographic": True},
                            timestamp=datetime.now().timestamp(),
                        )
                    )
                elif "data" in item.metadata:
                    data = json.loads(item.metadata["data"])
                    states.append(NeuralState(**data))

            return states
        except Exception as e:
            logger.error(f"PHASE 133: Failed to retrieve neural context: {e}")
            return []

    async def synthesize_collective_insight(self, goal: str) -> str | None:
        """
        Uses LLM to synthesize a collective insight from multiple synced neural states.
        """
        states = await self.get_relevant_neural_context(goal)
        if not states:
            return None

        states_summary = "\n".join(
            [f"- Swarm {s.swarm_id}: Success {s.success_rate:.2f}, Patterns: {s.patterns}" for s in states]
        )

        system_prompt = render("neural_sync_insight_system")
        user_prompt = render("neural_sync_insight_user", goal=goal, states_summary=states_summary)

        try:
            response = await self.llm.generate_async(
                system_prompt=system_prompt, user_prompt=user_prompt, max_tokens=500
            )
            return response["content"]
        except Exception as e:
            logger.error(f"PHASE 133: Failed to synthesize collective insight: {e}")
            return None


def get_neural_sync_engine() -> NeuralSyncEngine:
    return NeuralSyncEngine()


def reset_neural_sync_engine_singleton():
    """Reset the global neural sync engine instance (for testing)."""
    NeuralSyncEngine._instance = None
