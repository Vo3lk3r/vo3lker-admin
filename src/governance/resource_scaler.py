"""
Phase 117: Predictive Resource Scaling for DBs.
Monitors database/state usage and predicts future scaling needs using EWMA, Z-Score, and Slope Analysis.
"""

import asyncio
import math
import time
from dataclasses import dataclass
from typing import Any

from src.logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class ResourceMetrics:
    resource_id: str
    timestamp: float
    usage_count: int
    latency_avg: float
    error_count: int


class ResourceScaler:
    """
    Predictive scaling engine for databases and state backends.
    Uses advanced statistical methods (EWMA, Z-Score) for proactive management.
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
        self.metrics_history: dict[str, list[ResourceMetrics]] = {}
        self.scaling_thresholds = {
            "latency_ms": 200,
            "error_rate": 0.05,
            "usage_trend": 1.5,  # 50% increase
            "z_score_threshold": 2.5,  # Anomaly detection
            "slope_threshold": 0.1,  # Prediction slope (per sample)
        }
        self.ewma_alpha = 0.3  # Smoothing factor for EWMA
        self.ewma_values: dict[str, dict[str, float]] = {}  # Track EWMA for latency, usage

        self.current_capacity: dict[str, int] = {}  # e.g., connection pool size
        self.scaling_callbacks: dict[str, list[callable]] = {}  # Phase 117: Adaptive Scaling
        self._initialized = True
        logger.info("PHASE 117: Advanced ResourceScaler initialized with EWMA and Z-Score logic.")

    def register_scaling_callback(self, resource_id: str, callback: callable):
        """Registers a callback to be executed when scaling is needed."""
        if resource_id not in self.scaling_callbacks:
            self.scaling_callbacks[resource_id] = []
        self.scaling_callbacks[resource_id].append(callback)
        logger.info(f"PHASE 117: Scaling callback registered for {resource_id}.")

    def record_metrics(self, resource_id: str, usage_count: int, latency_ms: float, errors: int = 0):
        """Records a metric snapshot and updates EWMA."""
        if resource_id not in self.metrics_history:
            self.metrics_history[resource_id] = []
            self.ewma_values[resource_id] = {"latency": latency_ms, "usage": float(usage_count)}

        # Update EWMA
        alpha = self.ewma_alpha
        self.ewma_values[resource_id]["latency"] = (alpha * latency_ms) + (1 - alpha) * self.ewma_values[resource_id][
            "latency"
        ]
        self.ewma_values[resource_id]["usage"] = (alpha * usage_count) + (1 - alpha) * self.ewma_values[resource_id][
            "usage"
        ]

        metric = ResourceMetrics(
            resource_id=resource_id,
            timestamp=time.time(),
            usage_count=usage_count,
            latency_avg=latency_ms,
            error_count=errors,
        )
        self.metrics_history[resource_id].append(metric)

        # Keep history manageable (last 100 snapshots)
        if len(self.metrics_history[resource_id]) > 100:
            self.metrics_history[resource_id].pop(0)

        # Phase 117: Auto-trigger prediction and scaling
        plan = self.predict_scaling_needs(resource_id)
        if plan:
            try:
                loop = asyncio.get_running_loop()
                if loop.is_running():
                    loop.create_task(self.apply_scaling(plan))
                else:
                    # Loop exists but not running (unlikely for get_running_loop)
                    asyncio.run(self.apply_scaling(plan))
            except RuntimeError:
                # No running loop - this happens in sync contexts like Streamlit or initial scripts
                try:
                    # One-off run
                    asyncio.run(self.apply_scaling(plan))
                except Exception as e:
                    logger.debug(f"PHASE 117: Could not run scaling task in sync context: {e}")

    def _calculate_z_score(self, values: list[float], current: float) -> float:
        if len(values) < 3:
            return 0.0
        avg = sum(values) / len(values)
        variance = sum((x - avg) ** 2 for x in values) / len(values)
        std_dev = math.sqrt(variance)
        if std_dev == 0:
            return 0.0
        return (current - avg) / std_dev

    def _calculate_slope(self, values: list[float]) -> float:
        """Simple linear regression slope."""
        if len(values) < 5:
            return 0.0
        n = len(values)
        x = list(range(n))
        y = values

        sum_x = sum(x)
        sum_y = sum(y)
        sum_xx = sum(xi * xi for xi in x)
        sum_xy = sum(xi * yi for xi, yi in zip(x, y, strict=False))

        denom = n * sum_xx - sum_x**2
        if denom == 0:
            return 0.0
        return (n * sum_xy - sum_x * sum_y) / denom

    def predict_scaling_needs(self, resource_id: str) -> dict[str, Any] | None:
        """Analyzes history using EWMA, Z-Score, and Slope to predict scaling."""
        history = self.metrics_history.get(resource_id, [])
        if len(history) < 10:
            return None

        recent_latencies = [m.latency_avg for m in history[-10:]]
        recent_usages = [float(m.usage_count) for m in history[-10:]]

        current_latency_ewma = self.ewma_values[resource_id]["latency"]
        current_usage_ewma = self.ewma_values[resource_id]["usage"]

        # 1. Z-Score Anomaly Detection
        latency_z = self._calculate_z_score(recent_latencies[:-1], recent_latencies[-1])
        self._calculate_z_score(recent_usages[:-1], recent_usages[-1])

        # 2. Slope Analysis (Trend Prediction)
        self._calculate_slope(recent_latencies)
        usage_slope = self._calculate_slope(recent_usages)

        needs_scaling = False
        reason = ""
        severity = "info"

        # Check Thresholds
        if current_latency_ewma > self.scaling_thresholds["latency_ms"]:
            needs_scaling = True
            reason = f"EWMA Latency high: {current_latency_ewma:.2f}ms"
            severity = "high"
        elif latency_z > self.scaling_thresholds["z_score_threshold"]:
            needs_scaling = True
            reason = f"Latency anomaly detected (Z-Score: {latency_z:.2f})"
            severity = "critical"
        elif usage_slope > self.scaling_thresholds["slope_threshold"]:
            needs_scaling = True
            reason = f"Predictive scaling: Usage rising (Slope: {usage_slope:.4f})"
            severity = "medium"

        if needs_scaling:
            return {
                "resource_id": resource_id,
                "action": "scale_up",
                "reason": reason,
                "severity": severity,
                "metrics": {
                    "latency_ewma": current_latency_ewma,
                    "usage_ewma": current_usage_ewma,
                    "latency_z": latency_z,
                    "usage_slope": usage_slope,
                },
            }

        return None

    async def apply_scaling(self, plan: dict[str, Any]):
        """Simulates applying a scaling action."""
        resource_id = plan["resource_id"]
        action = plan["action"]
        reason = plan["reason"]
        severity = plan.get("severity", "info")

        logger.warning(
            f"PHASE 117: [{severity.upper()}] APPLYING SCALING to {resource_id}: {action} (Reason: {reason})"
        )

        # Simulated scaling logic
        # In Phase 117 we would actually update the current_capacity or call a provider
        current = self.current_capacity.get(resource_id, 10)  # default 10 units
        new_capacity = current + 5 if action == "scale_up" else current
        self.current_capacity[resource_id] = new_capacity

        # Execute registered callbacks
        if resource_id in self.scaling_callbacks:
            for cb in self.scaling_callbacks[resource_id]:
                try:
                    if asyncio.iscoroutinefunction(cb):
                        await cb(plan)
                    else:
                        cb(plan)
                except Exception as e:
                    logger.error(f"PHASE 117: Error in scaling callback for {resource_id}: {e}")

        await asyncio.sleep(0.5)
        logger.info(f"PHASE 117: Scaling successful for {resource_id}. New capacity: {new_capacity}")


_scaler = None


def get_resource_scaler() -> ResourceScaler:
    global _scaler
    if _scaler is None:
        _scaler = ResourceScaler()
    return _scaler
