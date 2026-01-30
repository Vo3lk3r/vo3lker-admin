import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import structlog

from src.llm_client import LLMClient
from src.prompts import render
from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


@dataclass
class EfficiencyMetric:
    workflow_id: str
    tokens_input: int
    tokens_output: int
    cost_usd: float
    duration_sec: float
    success: bool
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class EfficiencyMonitor:
    """
    PHASE 111: Energy & Token Efficiency Monitor
    Tracks and optimizes the cost-per-result ratio using LLM optimization advice.
    """

    def __init__(self):
        self.state = get_shared_state_manager()
        self.history: list[EfficiencyMetric] = []
        self.llm = LLMClient(tuning_mode="balanced")

    async def record_workflow_efficiency(
        self, workflow_id: str, tokens_in: int, tokens_out: int, cost: float, duration: float, success: bool
    ):
        """Records metrics for a completed workflow."""
        metric = EfficiencyMetric(
            workflow_id=workflow_id,
            tokens_input=tokens_in,
            tokens_output=tokens_out,
            cost_usd=cost,
            duration_sec=duration,
            success=success,
        )
        self.history.append(metric)

        # Calculate Efficiency Score (Lower is better: Cost per success)
        efficiency_score = (cost / 1.0) if success else 999.0

        await self.state.set(
            f"efficiency:workflow:{workflow_id}",
            {"score": efficiency_score, "cost": cost, "tokens": tokens_in + tokens_out, "success": success},
            agent_name="efficiency_monitor",
        )

        logger.info(f"PHASE 111: Efficiency for {workflow_id}: ${cost:.4f}, Score: {efficiency_score:.4f}")

    async def get_optimization_advice(self) -> dict[str, Any]:
        """Uses LLM to analyze efficiency history and suggest cost-saving measures."""
        stats = self.get_aggregate_stats()
        if stats.get("status") == "no_data":
            return {"advice": "Collect more data."}

        system_prompt = render("efficiency_optimizer_system")

        try:
            history_summary = json.dumps(stats, indent=2)
            response = await self.llm.generate_async(
                system_prompt=system_prompt,
                user_prompt=render("efficiency_optimizer_user", history_summary=history_summary),
                max_tokens=400,
            )
            content = response.get("content", "") if isinstance(response, dict) else response
            # Robust JSON extraction
            match = re.search(r"\{.*\}", content, re.DOTALL)
            if match:
                advice = json.loads(match.group(0))
            else:
                advice = {"error": "No JSON found in response"}
            return advice
        except Exception as e:
            logger.error(f"EfficiencyMonitor: Optimization advice failed: {e}")
            return {"error": str(e)}

    def get_aggregate_stats(self) -> dict[str, Any]:
        """Calculates global efficiency stats."""
        if not self.history:
            return {"status": "no_data"}

        total_cost = sum(m.cost_usd for m in self.history)
        total_tokens = sum(m.tokens_input + m.tokens_output for m in self.history)
        success_rate = sum(1 for m in self.history if m.success) / len(self.history)
        avg_cost_per_success = total_cost / max(1, sum(1 for m in self.history if m.success))

        return {
            "total_cost_usd": total_cost,
            "total_tokens": total_tokens,
            "success_rate": success_rate,
            "avg_cost_per_success": avg_cost_per_success,
            "efficiency_rating": "OPTIMAL" if avg_cost_per_success < 0.05 else "AVERAGE",
        }


_monitor = None


def get_efficiency_monitor():
    global _monitor
    if _monitor is None:
        _monitor = EfficiencyMonitor()
    return _monitor
