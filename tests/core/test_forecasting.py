from __future__ import annotations

from src.utils.forecasting import ForecastingEngine


def test_predict_linear_trend_handles_invalid_points():
    eng = ForecastingEngine()
    out = eng.predict_linear_trend(
        data=[1.0, "bad", 3.0],  # type: ignore[list-item]
        timestamps=[0, 1, 2],
        future_timestamp="bad",  # type: ignore[arg-type]
    )
    assert out >= 0.0


def test_forecast_completion_handles_invalid_and_over_target_values():
    eng = ForecastingEngine()
    inf_out = eng.forecast_completion(current_progress="bad", start_time="bad")  # type: ignore[arg-type]
    assert inf_out["eta_timestamp"] is None

    over = eng.forecast_completion(current_progress=2.0, start_time=0.0, target=1.0)
    assert over["remaining_seconds"] == 0.0


def test_forecast_costs_filters_invalid_values_and_negative_days():
    eng = ForecastingEngine()
    out = eng.forecast_costs([1.0, "bad", 3.0], target_days=-10)  # type: ignore[list-item]
    assert out["avg_daily_cost"] == 2.0
    assert out["monthly_forecast"] == 0.0
