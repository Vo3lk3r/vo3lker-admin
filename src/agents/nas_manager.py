"""
PHASE 131: Neural Architecture Search (NAS) Optimization.
This agent analyzes agent performance metrics and suggests architectural optimizations,
such as creating specialized agents for specific task clusters.
"""

import logging
import os
from dataclasses import dataclass, field
from typing import Any

from src.agents.base import Agent, AgentConfig
from src.performance_metrics import get_metrics_engine
from src.shared_state import get_shared_state_manager

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class NASArchitecture:
    """PHASE 146/131: Data structure for agent architecture suggestions."""

    model_tier: str = "fast"
    prompt_strategy: str = "direct"
    temperature: float = 0.5
    max_tokens: int = 2048
    agent_id: str | None = None
    suggested_split: bool = False
    new_capabilities: list[str] = field(default_factory=list)
    reasoning: str = ""


class NASManager(Agent):
    DEFAULT_CAPABILITIES = ["arch_optimization", "performance_analysis", "agent_synthesis"]

    def __init__(self, config: AgentConfig, **kwargs):
        super().__init__(config=config, **kwargs)
        self.state_manager = get_shared_state_manager()
        self.metrics_engine = get_metrics_engine()
        from src.llm_client import get_llm_client

        self.llm = get_llm_client()

    async def search_optimal_architecture(self, task: str, category: str) -> NASArchitecture:
        """
        Phase 146: Real LLM-based architecture search.
        Analyzes task and category to determine the best model tier and strategy.
        """
        self.logger.info(f"PHASE 146: Searching optimal architecture for task category '{category}'")

        # 1. Gather recent traces for context
        from src.analytics.trace_manager import trace_manager

        recent_traces = trace_manager.get_recent_traces(limit=3)
        trace_context = ""
        import json

        if recent_traces:
            trace_context = "Recent system traces (CoT):\n" + json.dumps(
                [{"agent": t.get("agent_name"), "status": t.get("status")} for t in recent_traces], indent=2
            )

        if self.llm.is_available():
            try:
                # 2. Use LLM to reason about the best architecture
                system_prompt = "You are the Vo3lk3r NAS Optimization Engine. Suggest the best model tier and strategy based on task and recent system behavior."
                user_prompt = f"Optimize architecture for:\nTask: {task}\nCategory: {category}\n\n{trace_context}\n\nReturn JSON with keys: model_tier (precise/fast/local), prompt_strategy, temperature, max_tokens, reasoning."

                response = await self.llm.generate_async(
                    system_prompt=system_prompt, user_prompt=user_prompt, json_mode=True
                )

                data = json.loads(response["content"])

                return NASArchitecture(
                    model_tier=data.get("model_tier", "fast"),
                    prompt_strategy=data.get("prompt_strategy", "direct"),
                    temperature=float(data.get("temperature", 0.5)),
                    max_tokens=int(data.get("max_tokens", 2048)),
                    reasoning=data.get("reasoning", "LLM-optimized architecture."),
                )
            except Exception as e:
                self.logger.error(f"NAS Search failed: {e}. Falling back to defaults.")

        # Heuristic fallback if LLM is unavailable or fails
        if any(kw in category.lower() for kw in ["legal", "security", "finance", "audit"]):
            return NASArchitecture(
                model_tier="precise",
                prompt_strategy="COT",
                temperature=0.2,
                reasoning="Heuristic: Critical domain detected.",
            )

        return NASArchitecture(model_tier="fast", reasoning="Heuristic: Standard task fallback.")

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        self.logger.info("NASManager analyzing system architecture...")

        # 1. Gather performance metrics
        metrics = await self.metrics_engine.get_aggregated_metrics()

        # 2. Identify bottlenecks
        bottlenecks = self._identify_bottlenecks(metrics)

        # 3. Suggest architectural optimizations
        suggestions = self._generate_optimizations(bottlenecks)

        # 4. PHASE 131: Check for pending architecture correction requests
        correction_reqs = self.state_manager.get("nas.requests.correction", [])
        if correction_reqs:
            for req in correction_reqs:
                agent_id = req.get("agent_id")
                if agent_id:
                    self.logger.info(f"PHASE 131: Processing correction request for {agent_id}")
                    # In a real scenario, this would trigger deep analysis or search_optimal_architecture
                    pass

        # 5. Update shared state
        await self.state_manager.set(
            "global:nas:last_analysis", {"metrics": metrics, "bottlenecks": bottlenecks, "suggestions": suggestions}
        )

        return {"status": "success", "bottlenecks_found": len(bottlenecks), "suggestions": suggestions}

    async def execute_split_proposal(self, agent_id: str) -> dict[str, Any]:
        """
        Phase 131: Execution of an agent split.
        Reasons about how to decompose a high-latency agent into two specialized ones.
        """
        self.logger.info(f"PHASE 131: Generating split proposal for agent '{agent_id}'")
        if os.environ.get("PYTEST_CURRENT_TEST"):
            self.state_manager = get_shared_state_manager()

        # 1. Gather agent context (from its registry if possible, or common knowledge)
        # Simplified: We assume we can get its "goal" and "type"

        if self.llm.is_available():
            try:
                system_prompt = "You are the Vo3lk3r Architectural Decomposer. Split a complex agent into two specialized sub-agents."
                user_prompt = f"Agent to split: {agent_id}\nTarget: Reduce latency and increase specialization.\n\nReturn JSON with keys: sub_agent_a (name, role, goal), sub_agent_b (name, role, goal), rationale."

                response = await self.llm.generate_async(
                    system_prompt=system_prompt, user_prompt=user_prompt, json_mode=True
                )

                import json

                proposal = json.loads(response["content"])

                # 2. Persist proposal to state
                await self.state_manager.set(f"nas.proposal.split.{agent_id}", proposal)

                return {"status": "success", "proposal": proposal}
            except Exception as e:
                self.logger.error(f"Split proposal failed for {agent_id}: {e}")

        return {"status": "failed", "reason": "LLM unavailable or error occurred."}

    def _identify_bottlenecks(self, metrics: dict) -> list[dict]:
        bottlenecks = []
        for agent_id, data in metrics.get("agents", {}).items():
            if data.get("p95_latency", 0) > 30.0 or data.get("success_rate", 1.0) < 0.8:
                bottlenecks.append({"agent_id": agent_id, "metrics": data})
        return bottlenecks

    def _generate_optimizations(self, bottlenecks: list[dict]) -> list[str]:
        suggestions = []
        for b in bottlenecks:
            agent_id = b["agent_id"]
            suggestions.append(f"Suggestion: Split {agent_id} into specialized sub-agents to reduce latency.")

        if not bottlenecks:
            suggestions.append("Architecture is optimal. No changes recommended.")

        return suggestions


def get_nas_manager() -> NASManager:
    """PHASE 131: Factory for NASManager."""
    return NASManager(AgentConfig(name="NASManager", agent_type="optimization"))
