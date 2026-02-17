"""
Predictive Forecasting Engine - Phase 13/102.
Predicts system trends, costs, and performance drift using linear regression.
"""

import logging
import time
from typing import Any

import numpy as np

logger = logging.getLogger("ForecastingEngine")


class ForecastingEngine:
    """
    Analyzes time-series data to predict future system states.
    """

    @staticmethod
    def predict_linear_trend(data: list[float], timestamps: list[float], future_timestamp: float) -> float:
        """
        Performs simple linear regression to predict a value at a future timestamp.
        """
        clean_pairs: list[tuple[float, float]] = []
        for t, d in zip(timestamps, data, strict=False):
            try:
                clean_pairs.append((float(t), float(d)))
            except (TypeError, ValueError):
                continue
        if len(clean_pairs) < 2:
            return max(0.0, float(data[-1])) if data else 0.0

        x = np.array([p[0] for p in clean_pairs])
        y = np.array([p[1] for p in clean_pairs])
        try:
            future = float(future_timestamp)
        except (TypeError, ValueError):
            future = x[-1]

        # Linear regression: y = mx + c
        design_matrix = np.vstack([x, np.ones(len(x))]).T
        m, c = np.linalg.lstsq(design_matrix, y, rcond=None)[0]

        prediction = m * future + c
        return max(0.0, prediction)  # Ensure no negative predictions for costs/time

    def forecast_completion(self, current_progress: float, start_time: float, target: float = 1.0) -> dict[str, Any]:
        """
        Predicts the completion time based on current progress.
        """
        now = time.time()
        try:
            progress = float(current_progress)
        except (TypeError, ValueError):
            progress = 0.0
        try:
            start = float(start_time)
        except (TypeError, ValueError):
            start = now
        try:
            target_value = float(target)
        except (TypeError, ValueError):
            target_value = 1.0

        elapsed = max(0.0, now - start)

        if progress <= 0 or elapsed <= 0:
            return {"remaining_seconds": float("inf"), "eta_timestamp": None}

        # Velocity = progress / time
        velocity = progress / elapsed
        remaining_progress = max(0.0, target_value - progress)

        if velocity <= 0:
            return {"remaining_seconds": float("inf"), "eta_timestamp": None}

        remaining_seconds = remaining_progress / velocity
        eta = now + remaining_seconds

        return {
            "elapsed_seconds": round(elapsed, 1),
            "remaining_seconds": round(remaining_seconds, 1),
            "eta_timestamp": eta,
            "velocity_per_hour": round(velocity * 3600, 4),
        }

    def forecast_costs(self, daily_costs: list[float], target_days: int = 30) -> dict[str, Any]:
        """
        Forecasts total costs for the next N days.
        """
        clean_costs = []
        for value in daily_costs:
            try:
                clean_costs.append(float(value))
            except (TypeError, ValueError):
                continue
        if not clean_costs:
            return {"total_forecast": 0.0, "avg_daily": 0.0}

        days = max(0, int(target_days))
        avg_daily = sum(clean_costs) / len(clean_costs)
        forecast = avg_daily * days

        return {
            "avg_daily_cost": round(avg_daily, 2),
            "monthly_forecast": round(forecast, 2),
            "trend": "up" if len(clean_costs) > 1 and clean_costs[-1] > clean_costs[0] else "down",
        }
