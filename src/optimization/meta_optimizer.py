from __future__ import annotations

from pathlib import Path
from typing import Any

from src.logging_config import get_logger
from src.optimization.engine import OptimizationEngine, OptimizationSuggestion
from src.optimization.feedback import FeedbackCollector
from src.optimization.prompt_optimizer import PromptOptimizer

logger = get_logger(__name__)


class MetaOptimizer:
    """
    Main entry point for meta-optimization.
    Coordinates feedback collection, analysis, and application of optimizations.
    """

    def __init__(
        self,
        history_path: Path | None = None,
        eval_results_path: Path | None = None,
        thresholds: dict[str, Any] | None = None,
    ):
        self.collector = FeedbackCollector(history_path, eval_results_path)
        self.engine = OptimizationEngine(thresholds)
        self.prompt_opt = PromptOptimizer()
        self.suggestions: list[OptimizationSuggestion] = []

    def run_optimization_cycle(self) -> list[OptimizationSuggestion]:
        """
        Run a full optimization cycle.
        1. Collect feedback
        2. Analyze feedback
        3. Generate suggestions
        """
        logger.info("Starting meta-optimization cycle...")

        # 1. Collect
        feedback = self.collector.collect_all()
        logger.info(f"Collected {len(feedback.entries)} feedback entries.")

        # 2. Analyze
        self.suggestions = self.engine.analyze(feedback)
        logger.info(f"Generated {len(self.suggestions)} optimization suggestions.")

        for suggestion in self.suggestions:
            logger.info(
                f"Suggestion: [{suggestion.priority}] {suggestion.target} -> {suggestion.action}: {suggestion.reason}"
            )

        return self.suggestions

    def apply_suggestions(self, orchestrator: Any) -> int:
        """
        Apply suggestions to an AgentOrchestrator instance.
        Returns the number of applied optimizations.
        """
        if not hasattr(orchestrator, "_agents"):
            logger.warning("Provided orchestrator does not have agents to optimize.")
            return 0

        applied_count = 0
        for suggestion in self.suggestions:
            if suggestion.target.startswith("agent:"):
                agent_name = suggestion.target.split(":", 1)[1]
                if agent_name in orchestrator._agents:
                    applied = self._apply_agent_optimization(orchestrator, agent_name, suggestion)
                    if applied:
                        applied_count += 1

        logger.info(f"Applied {applied_count} optimizations to orchestrator.")
        return applied_count

    async def run_prompt_evolution(self) -> Dict[str, Any]:
        """
        Phase 23: Recursive Self-Evolution.
        Analyzes performance and evolves agent prompts.
        """
        logger.info("Starting recursive prompt evolution cycle...")
        feedback = self.collector.collect_all()

        # Filter for agents with low pass rates or high failures
        # (Logic to identify low performers from feedback)
        # For now, we'll look at the last evaluation summary
        eval_entries = [e for e in feedback.entries if e.source == "evaluation" and e.identifier == "summary"]

        results = {}
        if eval_entries:
            summary_metrics = eval_entries[0].metrics
            for agent_id, metrics in summary_metrics.items():
                pass_rate = metrics.get("pass", 0) / max(
                    1, (metrics.get("pass", 0) + metrics.get("partial", 0) + metrics.get("fail", 0))
                )
                if pass_rate < 0.7:  # Threshold for evolution
                    logger.info(f"Agent '{agent_id}' identified for prompt evolution (Pass Rate: {pass_rate:.1%})")

                    suggestion = await self.prompt_opt.optimize_agent_prompt(
                        agent_id, feedback=f"Pass rate is too low ({pass_rate:.1%}). Improve accuracy and completeness."
                    )

                    if suggestion:
                        results[agent_id] = suggestion
                        # Auto-apply if settings allow, otherwise just report
                        if settings.auto_optimize_prompts:
                            self.prompt_opt.apply_optimization(agent_id, suggestion["new_prompt"])
                            results[agent_id]["status"] = "applied"
                        else:
                            results[agent_id]["status"] = "proposed"

        return results

    def _apply_agent_optimization(self, orchestrator: Any, agent_name: str, suggestion: OptimizationSuggestion) -> bool:
        """Apply a specific optimization to an agent node."""
        node = orchestrator._agents[agent_name]

        if suggestion.action == "increase_timeout":
            old_timeout = node.timeout
            new_timeout = int(old_timeout * 1.5)
            node.timeout = new_timeout
            logger.info(f"Increased timeout for agent '{agent_name}' from {old_timeout} to {new_timeout}.")
            return True

        if suggestion.action == "increase_retries":
            old_retries = node.retries
            new_retries = old_retries + 1
            node.retries = new_retries
            logger.info(f"Increased retries for agent '{agent_name}' from {old_retries} to {new_retries}.")
            return True

        return False
