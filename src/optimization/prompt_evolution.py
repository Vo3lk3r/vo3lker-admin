import json
import logging
from typing import Any

from src.agents.base import AgentConfig
from src.agents.neural_synthesis import NeuralSynthesisAgent
from src.config import settings
from src.optimization.prompt_optimizer import PromptOptimizer

logger = logging.getLogger(__name__)


class PromptEvolutionEngine:
    """
    PHASE 140: Autonomous Prompt Evolution Loop.
    Periodically analyzes traces to identify weak prompts and evolves them using NeuralSynthesis.
    """

    def __init__(self):
        self.trace_dir = settings.repo_root / "docs" / "traces"
        self.prompts_file = settings.repo_root / "promptops" / "prompts.json"
        self.optimizer = PromptOptimizer()

        # Setup NeuralSynthesisAgent for high-level evolution
        config = AgentConfig(
            name="EvolutionArchitect",
            role="prompt_evolver",
            goal="Evolve system prompts based on real-world execution traces.",
            backstory="A recursive meta-intelligence focused on maximizing LLM efficiency.",
        )
        self.evolver = NeuralSynthesisAgent(config)

    async def run_evolution_cycle(self):
        """Executes one full evolution cycle."""
        logger.info("PHASE 140: Starting Autonomous Prompt Evolution Cycle...")

        # 1. Gather traces
        traces = self._load_recent_traces()
        if not traces:
            logger.info("PHASE 140: No recent traces found. Skipping cycle.")
            return

        # 2. Identify candidates for evolution
        candidates = self._analyze_performance(traces)
        if not candidates:
            logger.info("PHASE 140: No prompt candidates identified for evolution.")
            return

        # 3. Evolve candidates
        updates_made = 0
        for prompt_id in candidates:
            success = await self._evolve_prompt(prompt_id, traces[prompt_id])
            if success:
                updates_made += 1

        logger.info(f"PHASE 140: Evolution Cycle Complete. Updates made: {updates_made}")

    def _load_recent_traces(self) -> dict[str, list[dict[str, Any]]]:
        """Loads and groups traces by prompt_id."""
        trace_data: dict[str, list[dict[str, Any]]] = {}
        if not self.trace_dir.exists():
            return {}

        for trace_file in self.trace_dir.glob("trace_*.json"):
            try:
                data = json.loads(trace_file.read_text(encoding="utf-8"))
                if not isinstance(data, dict):
                    continue
                # Traces from base.py use add_step("llm_call", ...)
                steps = data.get("steps", [])
                if not isinstance(steps, list):
                    continue
                for step in steps:
                    if not isinstance(step, dict):
                        continue
                    if step.get("type") == "llm_call":
                        metadata = step.get("metadata", {})
                        if not isinstance(metadata, dict):
                            continue
                        prompt_id = metadata.get("prompt_id")
                        if prompt_id:
                            if prompt_id not in trace_data:
                                trace_data[prompt_id] = []
                            trace_data[prompt_id].append(step)
            except Exception as e:
                logger.error(f"Error loading trace {trace_file}: {e}")

        return trace_data

    def _analyze_performance(self, traces: dict[str, list[dict[str, Any]]]) -> list[str]:
        """Identifies prompts with high failure rates or suboptimal patterns."""
        candidates = []
        for prompt_id, steps in traces.items():
            failures = [s for s in steps if s.get("status") == "failure"]
            retries = 0.0
            for s in steps:
                metadata = s.get("metadata", {})
                if not isinstance(metadata, dict):
                    continue
                retry_value = metadata.get("retry_count", 0)
                try:
                    retries += float(retry_value)
                except (TypeError, ValueError):
                    continue

            # Heuristic: >20% failure rate or >2 retries on average
            failure_rate = len(failures) / len(steps) if steps else 0
            avg_retries = retries / len(steps) if steps else 0

            if failure_rate > 0.2 or avg_retries > 0.5:
                logger.warning(
                    f"PHASE 140: Prompt '{prompt_id}' identified as candidate (Failure Rate: {failure_rate:.2f}, Avg Retries: {avg_retries:.2f})"
                )
                candidates.append(prompt_id)

        return candidates

    async def _evolve_prompt(self, prompt_id: str, relevant_traces: list[dict[str, Any]]) -> bool:
        """Uses NeuralSynthesis to propose and apply a better prompt."""
        logger.info(f"PHASE 140: Evolving prompt '{prompt_id}'...")

        # Prepare context for evolution
        error_context = "\n".join([f"Error: {t.get('error')}" for t in relevant_traces if t.get("status") == "failure"])

        # Phase 141: Meta-Prompt for Evolution
        evolution_input = {
            "task": f"Optimize the system prompt for ID '{prompt_id}'",
            "context": f"Execution data shows frequent issues:\n{error_context}",
            "prompt_id": prompt_id,
        }

        try:
            # Recursive call to NeuralSynthesisAgent
            result = await self.evolver.run(evolution_input)

            if isinstance(result, dict) and result.get("status") == "success" and "optimized_prompt" in result:
                new_prompt_text = result["optimized_prompt"]
                if not isinstance(new_prompt_text, str) or not new_prompt_text.strip():
                    logger.warning(f"PHASE 140: Evolution result for '{prompt_id}' had invalid optimized_prompt")
                    return False

                # Apply update via PromptOptimizer (which handles backups)
                if hasattr(self.optimizer, "update_prompt"):
                    self.optimizer.update_prompt(prompt_id, new_prompt_text)
                else:
                    self.optimizer.apply_optimization(prompt_id, new_prompt_text)
                logger.info(f"PHASE 140: Successfully evolved and updated prompt '{prompt_id}'")
                return True

        except Exception as e:
            logger.error(f"PHASE 140: Failed to evolve prompt '{prompt_id}': {e}")

        return False
