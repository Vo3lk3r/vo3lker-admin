"""
Phase 74: Swarm-based Predictive Resource Forecasting.
Predicts future resource requirements based on historical swarm activity.
"""

import statistics
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import structlog

from src.shared_state import get_shared_state_manager

logger = structlog.get_logger(__name__)


@dataclass
class ResourceForecast:
    swarm_id: str
    predicted_cpu: float
    predicted_tokens: int
    confidence_score: float
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class ResourceForecastingEngine:
    """
    Engine for predictive resource forecasting across swarms.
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
        self.state_manager = get_shared_state_manager()
        self.history: dict[str, list[dict[str, Any]]] = {}
        self._initialized = True
        logger.info("ResourceForecastingEngine (Phase 74) initialized.")

    async def record_usage(self, swarm_id: str, cpu: float, tokens: int):
        """Record usage data for forecasting."""
        if swarm_id not in self.history:
            self.history[swarm_id] = []

        self.history[swarm_id].append({"timestamp": datetime.now().isoformat(), "cpu": cpu, "tokens": tokens})

        # Keep only last 50 data points
        if len(self.history[swarm_id]) > 50:
            self.history[swarm_id].pop(0)

    async def generate_forecast(self, swarm_id: str) -> ResourceForecast | None:
        """Generate a resource forecast for a swarm."""
        if swarm_id not in self.history or len(self.history[swarm_id]) < 3:
            logger.warning(f"PHASE 74: Insufficient data for forecasting swarm '{swarm_id}'")
            return None

        data = self.history[swarm_id]
        cpus = [d["cpu"] for d in data]
        tokens = [d["tokens"] for d in data]

        # Simple moving average for prediction
        avg_cpu = statistics.mean(cpus)
        avg_tokens = statistics.mean(tokens)

        # Add a trend factor if enough data
        trend_cpu = 0.0
        if len(cpus) >= 5:
            trend_cpu = (cpus[-1] - cpus[0]) / len(cpus)

        predicted_cpu = min(1.0, max(0.0, avg_cpu + trend_cpu))
        predicted_tokens = int(avg_tokens * 1.2)  # Buffer of 20%

        forecast = ResourceForecast(
            swarm_id=swarm_id,
            predicted_cpu=predicted_cpu,
            predicted_tokens=predicted_tokens,
            confidence_score=0.8 if len(data) > 10 else 0.5,
        )

        await self.state_manager.set(
            f"resources:forecast:{swarm_id}",
            {
                "predicted_cpu": forecast.predicted_cpu,
                "predicted_tokens": forecast.predicted_tokens,
                "confidence": forecast.confidence_score,
                "timestamp": forecast.timestamp,
            },
        )

        logger.info(
            f"PHASE 74: Generated forecast for swarm '{swarm_id}': CPU={predicted_cpu:.2f}, Tokens={predicted_tokens}"
        )
        return forecast


def get_resource_forecasting_engine() -> ResourceForecastingEngine:
    return ResourceForecastingEngine()
