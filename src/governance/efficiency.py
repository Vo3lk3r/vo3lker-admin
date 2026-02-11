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
        workflow_id_norm = self._safe_workflow_id(workflow_id)
        tokens_in_norm = self._to_non_negative_int(tokens_in)
        tokens_out_norm = self._to_non_negative_int(tokens_out)
        cost_norm = self._to_non_negative_float(cost)
        duration_norm = self._to_non_negative_float(duration)
        success_norm = self._to_bool(success)

        metric = EfficiencyMetric(
            workflow_id=workflow_id_norm,
            tokens_input=tokens_in_norm,
            tokens_output=tokens_out_norm,
            cost_usd=cost_norm,
            duration_sec=duration_norm,
            success=success_norm,
        )
        self.history.append(metric)

        # Calculate Efficiency Score (Lower is better: Cost per success)
        efficiency_score = cost_norm if success_norm else 999.0
        try:
            await self.state.set(
                f"efficiency:workflow:{workflow_id_norm}",
                {
                    "score": efficiency_score,
                    "cost": cost_norm,
                    "tokens": tokens_in_norm + tokens_out_norm,
                    "success": success_norm,
                },
                agent_name="efficiency_monitor",
            )
        except Exception as e:
            logger.warning("efficiency_state_set_failed", error=str(e), workflow_id=workflow_id_norm)

        logger.info(f"PHASE 111: Efficiency for {workflow_id_norm}: ${cost_norm:.4f}, Score: {efficiency_score:.4f}")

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
            if isinstance(content, dict | list):
                content = json.dumps(content)
            if not isinstance(content, str):
                content = str(content)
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

    @staticmethod
    def _to_bool(value: Any) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes", "on"}
        return bool(value)

    @staticmethod
    def _to_non_negative_int(value: Any, default: int = 0) -> int:
        try:
            parsed = int(value)
        except (TypeError, ValueError):
            return default
        return max(0, parsed)

    @staticmethod
    def _to_non_negative_float(value: Any, default: float = 0.0) -> float:
        try:
            parsed = float(value)
        except (TypeError, ValueError):
            return default
        return max(0.0, parsed)

    @staticmethod
    def _safe_workflow_id(value: Any) -> str:
        text = str(value).strip() if value is not None else ""
        return text or "unknown_workflow"


_monitor = None


def get_efficiency_monitor():
    global _monitor
    if _monitor is None:
        _monitor = EfficiencyMonitor()
    return _monitor
