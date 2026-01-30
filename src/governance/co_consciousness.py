import asyncio
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class CoConsciousnessEngine:
    """
    PHASE 129: Human-Agent Co-Consciousness Loops.
    Integrates human intuition and ethical feedback into agent cognition.
    Enables agents to request human intervention for critical decisions.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(CoConsciousnessEngine, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.intuition_dir = Path("data/intuition")
        self.intuition_dir.mkdir(parents=True, exist_ok=True)
        self.intuition_memory: list[dict[str, Any]] = []
        self.pending_interventions: dict[str, asyncio.Future] = {}
        self._load_memory()
        logger.info("PHASE 129: CoConsciousnessEngine initialized.")

    def _load_memory(self):
        memory_file = self.intuition_dir / "memory.json"
        if memory_file.exists():
            try:
                with open(memory_file, encoding="utf-8") as f:
                    self.intuition_memory = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load intuition memory: {e}")

    def _save_memory(self):
        memory_file = self.intuition_dir / "memory.json"
        try:
            with open(memory_file, "w", encoding="utf-8") as f:
                json.dump(self.intuition_memory, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save intuition memory: {e}")

    def record_human_insight(self, task_context: str, insight: str, sentiment: float = 1.0, source: str = "human"):
        """
        Record a human insight or ethical guidance.
        """
        entry = {
            "id": f"insight_{int(datetime.now(timezone.utc).timestamp())}",
            "task_context": task_context,
            "insight": insight,
            "sentiment": max(-1.0, min(1.0, sentiment)),
            "source": source,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        self.intuition_memory.append(entry)
        self._save_memory()

        logger.info(f"PHASE 129: Recorded human insight for context '{task_context[:30]}...'")
        return entry

    def clear_memory(self):
        """Clear intuition memory for testing/reset purposes."""
        self.intuition_memory = []
        memory_file = self.intuition_dir / "memory.json"
        if memory_file.exists():
            memory_file.unlink()
        logger.info("PHASE 129: CoConsciousness memory cleared.")

    async def request_human_intervention(self, agent_name: str, problem: str, options: list[str]) -> str:
        """
        Request human intervention. In a real system, this would wait for a UI/CLI input.
        In simulation/test mode, it might use a mock or environment variable.
        """
        intervention_id = f"intervene_{int(datetime.now(timezone.utc).timestamp())}_{agent_name}"
        logger.warning(f"PHASE 129: INTERVENTION REQUESTED by '{agent_name}': {problem}")

        # In a real dashboard, we would emit a signal/event here.
        # For now, we'll check if we are in test mode.
        if "VO3LK3R_TEST_MODE" in os.environ:
            # Auto-resolve in test mode with first option
            choice = options[0]
            self.record_human_insight(problem, f"Auto-resolved: {choice}", sentiment=0.5, source="test_runner")
            return choice

        future = asyncio.get_event_loop().create_future()
        self.pending_interventions[intervention_id] = future

        try:
            # Wait for human to provide response via resolve_intervention
            # Timeout after 5 minutes
            choice = await asyncio.wait_for(future, timeout=300)
            return choice
        except asyncio.TimeoutError:
            logger.error(f"PHASE 129: Intervention timeout for {intervention_id}. Using default.")
            return options[0]
        finally:
            if intervention_id in self.pending_interventions:
                del self.pending_interventions[intervention_id]

    def resolve_intervention(self, intervention_id: str, choice: str):
        """Resolve a pending human intervention request."""
        if intervention_id in self.pending_interventions:
            future = self.pending_interventions[intervention_id]
            if not future.done():
                future.set_result(choice)
                logger.info(f"PHASE 129: Intervention {intervention_id} resolved with choice: {choice}")

    def get_intuition_for_context(self, context_query: str) -> list[dict[str, Any]]:
        """
        Retrieve relevant human insights for a given context.
        """
        results = []
        query = context_query.lower()
        for entry in self.intuition_memory:
            if query in entry["task_context"].lower() or query in entry["insight"].lower():
                results.append(entry)
        return results

    def calculate_alignment_drift(self) -> float:
        """
        Calculate overall alignment drift based on sentiment of recent insights.
        Returns a score from 0.0 (perfectly aligned) to 1.0 (extreme drift).
        """
        if not self.intuition_memory:
            return 0.0

        recent = self.intuition_memory[-10:]
        avg_sentiment = sum(e["sentiment"] for e in recent) / len(recent)

        # Drift is the distance from perfect alignment (1.0)
        drift = 1.0 - ((avg_sentiment + 1.0) / 2.0)
        return max(0.0, min(1.0, drift))

    def reset(self):
        """Reset the co-consciousness history."""
        self.intuition_memory = []
        self._save_memory()
        logger.info("PHASE 129: Co-Consciousness history reset.")


import os


def get_co_consciousness() -> CoConsciousnessEngine:
    return CoConsciousnessEngine()


def get_co_consciousness_engine() -> CoConsciousnessEngine:
    return CoConsciousnessEngine()
