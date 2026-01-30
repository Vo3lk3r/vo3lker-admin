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
        if len(data) < 2 or len(data) != len(timestamps):
            return data[-1] if data else 0.0

        x = np.array(timestamps)
        y = np.array(data)

        # Linear regression: y = mx + c
        A = np.vstack([x, np.ones(len(x))]).T
        m, c = np.linalg.lstsq(A, y, rcond=None)[0]

        prediction = m * future_timestamp + c
        return max(0.0, prediction)  # Ensure no negative predictions for costs/time

    def forecast_completion(self, current_progress: float, start_time: float, target: float = 1.0) -> dict[str, Any]:
        """
        Predicts the completion time based on current progress.
        """
        now = time.time()
        elapsed = now - start_time

        if current_progress <= 0:
            return {"remaining_seconds": float("inf"), "eta_timestamp": None}

        # Velocity = progress / time
        velocity = current_progress / elapsed
        remaining_progress = target - current_progress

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
        if not daily_costs:
            return {"total_forecast": 0.0, "avg_daily": 0.0}

        avg_daily = sum(daily_costs) / len(daily_costs)
        forecast = avg_daily * target_days

        return {
            "avg_daily_cost": round(avg_daily, 2),
            "monthly_forecast": round(forecast, 2),
            "trend": "up" if len(daily_costs) > 1 and daily_costs[-1] > daily_costs[0] else "down",
        }
