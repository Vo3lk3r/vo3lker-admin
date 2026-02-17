import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from src.config import settings
from src.llm_client import LLMClient
from src.memory.manager import get_memory_manager
from src.optimization.prompt_optimizer import PromptOptimizer

logger = logging.getLogger(__name__)


class RecursiveEvolutionEngine:
    """
    Phase 23: Recursive Self-Evolution.
    Coordinates the autonomous optimization of agent prompts based on meta-feedback loops.
    Enhanced with Phase 140 trace analysis.
    """

    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm or LLMClient()
        self.prompt_optimizer = PromptOptimizer(llm=self.llm)
        self.memory = get_memory_manager()
        self.trace_dir = settings.repo_root / "docs" / "traces"
        self.evolution_history_file = Path("promptops/evolution_history.json")
        self._ensure_history_file()

    def _ensure_history_file(self):
        """Ensures the evolution history file exists."""
        if not self.evolution_history_file.parent.exists():
            self.evolution_history_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.evolution_history_file.exists():
            self.evolution_history_file.write_text(json.dumps({"evolution_cycles": []}, indent=2), encoding="utf-8")

    async def run_evolution_cycle(self, agent_ids: list[str] | None = None) -> dict[str, Any]:
        """
        Runs a full evolution cycle for the specified agents or all active agents.
        Now incorporates trace-based performance data.
        """
        logger.info("Starting Recursive Evolution Cycle (Phase 23/140)...")

        # 1. Gather Trace Data (Phase 140)
        traces = self._load_recent_traces()

        # 2. Identify agents to optimize
        if not agent_ids:
            agent_ids = await self._identify_low_performers(traces)

        if not agent_ids:
            logger.info("No agents identified for optimization.")
            return {"status": "no_action_needed", "optimized_agents": []}

        results = []
        for agent_id in agent_ids:
            # 3. Collect agent-specific feedback from memory & traces
            feedback = await self._collect_agent_feedback(agent_id, traces.get(agent_id, []))
            if not feedback:
                continue

            # 4. Optimize prompt
            logger.info(f"Optimizing prompt for {agent_id} based on feedback and traces...")
            suggestion = await self.prompt_optimizer.optimize_agent_prompt(agent_id, feedback)

            if not suggestion:
                logger.warning(f"No optimization suggestion received for {agent_id}")
                continue

            # Be flexible with keys (optimized_prompt or new_prompt)
            new_prompt = suggestion.get("optimized_prompt") or suggestion.get("new_prompt")

            if new_prompt:
                # 5. Apply optimization
                logger.info(f"Applying optimization for {agent_id}...")
                success = self.prompt_optimizer.apply_optimization(agent_id, new_prompt)
                if success:
                    results.append(
                        {
                            "agent_id": agent_id,
                            "improvement_focus": suggestion.get("analysis", "General improvement"),
                            "status": "applied",
                        }
                    )
                    # 6. Record history
                    self._record_evolution(agent_id, suggestion)
                else:
                    logger.error(f"Failed to apply optimization for {agent_id}")
            else:
                logger.warning(f"Suggestion for {agent_id} missing optimization keys: {suggestion.keys()}")

        return {"status": "completed", "optimized_agents": results, "timestamp": datetime.now().isoformat()}

    def _load_recent_traces(self) -> dict[str, list[dict[str, Any]]]:
        """Phase 140: Loads and groups traces by agent_id."""
        trace_data: dict[str, list[dict[str, Any]]] = {}
        if not self.trace_dir.exists():
            return {}

        for trace_file in self.trace_dir.glob("trace_*.json"):
            try:
                data = json.loads(trace_file.read_text(encoding="utf-8"))
                if not isinstance(data, dict):
                    continue
                steps = data.get("steps", [])
                if not isinstance(steps, list):
                    continue
                for step in steps:
                    if not isinstance(step, dict):
                        continue
                    if step.get("type") == "llm_call":
                        metadata = step.get("metadata", {})
                        if not isinstance(metadata, dict):
                            metadata = {}
                        agent_id = metadata.get("agent_id") or data.get("agent_id")
                        if agent_id:
                            if agent_id not in trace_data:
                                trace_data[agent_id] = []
                            trace_data[agent_id].append(step)
            except Exception as e:
                logger.error(f"Error loading trace {trace_file}: {e}")
        return trace_data

    async def _identify_low_performers(self, traces: dict[str, list[dict[str, Any]]]) -> list[str]:
        """Identifies agents with failures in memory or high retry/error rates in traces."""
        low_performers = set()

        # 1. Check Memory (Existing Logic)
        results = self.memory.search("failure error", limit=20)
        for res in results:
            metadata = getattr(res, "metadata", {})
            if not isinstance(metadata, dict):
                metadata = {}
            agent_id = metadata.get("agent_id") or metadata.get("agent_name")
            if agent_id:
                low_performers.add(agent_id)

        # 2. Check Traces (Phase 140 Logic)
        for agent_id, steps in traces.items():
            failures = [s for s in steps if s.get("status") == "failure"]
            retries = 0.0
            for s in steps:
                metadata = s.get("metadata", {})
                if not isinstance(metadata, dict):
                    metadata = {}
                try:
                    retries += float(metadata.get("retry_count", 0) or 0)
                except (TypeError, ValueError):
                    retries += 0.0

            if len(steps) > 0:
                failure_rate = len(failures) / len(steps)
                avg_retries = retries / len(steps)

                if failure_rate > 0.15 or avg_retries > 0.4:
                    logger.warning(
                        f"PHASE 140: '{agent_id}' flagged by traces (Fail Rate: {failure_rate:.2f}, Retries: {avg_retries:.2f})"
                    )
                    low_performers.add(agent_id)

        return list(low_performers)

    async def _collect_agent_feedback(self, agent_id: str, agent_traces: list[dict[str, Any]] | None = None) -> str:
        """Collects combined feedback from memory and execution traces."""
        feedback_parts = []

        # 1. Memory Feedback
        query = f"performance feedback for agent {agent_id}"
        memory_context = self.memory.retrieve_context(query, limit=5)
        if memory_context and "No relevant context" not in memory_context:
            feedback_parts.append(f"Memory Insights:\n{memory_context}")

        # 2. Trace Feedback (Phase 140)
        if agent_traces:
            trace_summary = []
            for t in agent_traces[-10:]:  # Last 10 traces
                if not isinstance(t, dict):
                    continue
                status = t.get("status")
                error = t.get("error")
                try:
                    latency = float(t.get("duration_ms", 0) or 0)
                except (TypeError, ValueError):
                    latency = 0.0
                trace_summary.append(
                    f"- Status: {status}, Latency: {latency}ms" + (f", Error: {error}" if error else "")
                )

            if trace_summary:
                feedback_parts.append("Recent Trace Patterns:\n" + "\n".join(trace_summary))

        return "\n\n".join(feedback_parts) if feedback_parts else ""

    def _record_evolution(self, agent_id: str, suggestion: dict[str, Any]):
        """Records the evolution step in the history file."""
        try:
            history = json.loads(self.evolution_history_file.read_text(encoding="utf-8"))
            if not isinstance(history, dict):
                history = {"evolution_cycles": []}
            if not isinstance(history.get("evolution_cycles"), list):
                history["evolution_cycles"] = []
            history["evolution_cycles"].append(
                {
                    "timestamp": datetime.now().isoformat(),
                    "agent_id": agent_id,
                    "analysis": suggestion.get("analysis"),
                    "changes": suggestion.get("changes_made"),
                    "version_id": f"v_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                }
            )
            self.evolution_history_file.write_text(json.dumps(history, indent=2), encoding="utf-8")
        except Exception as e:
            logger.error(f"Failed to record evolution history: {e}")
