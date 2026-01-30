"""
Predictive Maintenance Agent - Proactive failure prevention for Phase 99.

This agent analyzes performance trends and system metrics to anticipate
potential failures and suggests proactive maintenance tasks.
"""

from typing import Any

from src.agents.base import Agent, AgentConfig
from src.logging_config import get_logger
from src.performance_metrics import GovernanceTriggers, PerformanceMetrics

logger = get_logger(__name__)


class PredictiveMaintenanceAgent(Agent):
    """Agent specialized in predicting system degradation and planning maintenance."""

    def __init__(self, config: AgentConfig | None = None):
        super().__init__(
            config
            or AgentConfig(
                name="PredictiveMaintenanceAgent",
                agent_type="PREDICTIVE_MAINTENANCE",
                goal="Anticipate system failures and suggest proactive maintenance to ensure swarm stability.",
            )
        )

    async def _execute(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        Analyzes performance history and metrics to generate a maintenance plan.

        Input expected:
        {
            "current_metrics": { ... },
            "history": [ ... ],
            "system_state": { ... }
        }
        """
        metrics_data = input_data.get("current_metrics", {})
        history = input_data.get("history", [])

        # Convert dict to PerformanceMetrics object if needed
        if isinstance(metrics_data, dict):
            # Clean up dict for PerformanceMetrics constructor if needed
            valid_keys = {
                "verify_total_seconds",
                "hashing_seconds",
                "files_hashed_count",
                "cache_hit_rate",
                "total_tokens",
                "eval_seconds",
                "tests_seconds",
                "audit_seconds",
                "evaluator_durations",
            }
            clean_metrics = {k: v for k, v in metrics_data.items() if k in valid_keys}
            metrics = PerformanceMetrics(**clean_metrics)
        else:
            metrics = metrics_data

        triggers = GovernanceTriggers()
        status = triggers.check_triggers(metrics, history=history)

        violations = status.get("triggers_violated", [])
        forecast = status.get("forecast", {})

        maintenance_tasks = []

        # 1. Proactive Cache Optimization
        # If cache hit rate is trending down or near threshold
        cache_hit_rate = getattr(metrics, "cache_hit_rate", 100.0)
        if cache_hit_rate < 85.0 or "CACHE_HIT_RATE_LOW" in violations:
            maintenance_tasks.append(
                {
                    "type": "optimize_cache",
                    "reason": f"Cache hit rate is {cache_hit_rate:.1f}%, trending towards violation.",
                    "params": {"force_clear": cache_hit_rate < 50.0},
                }
            )

        # 2. Anticipatory Performance Scaling
        # If trend slope indicates we will hit P95 regression in < 5 runs
        slope = forecast.get("slope", 0.0)
        if slope > 0.05:  # Rising latency trend
            maintenance_tasks.append(
                {
                    "type": "clear_stale_locks",
                    "reason": f"Latency trend (slope={slope:.3f}) suggests potential resource contention.",
                    "params": {},
                }
            )

        # 3. State Vacuuming
        # Periodically suggest vacuuming if history is long
        if len(history) > 50:
            maintenance_tasks.append(
                {
                    "type": "vacuum_state",
                    "reason": f"Shared state history has {len(history)} entries. Pruning recommended.",
                    "params": {"retention_days": 7},
                }
            )

        plan = {
            "prediction_summary": {
                "active_violations": violations,
                "latency_trend": slope,
                "confidence": 0.85 if history else 0.5,
            },
            "tasks": maintenance_tasks,
            "maintenance_required": len(maintenance_tasks) > 0,
        }

        logger.info(f"Predictive maintenance plan generated: {len(maintenance_tasks)} tasks identified.")

        return plan
