from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class ROIResult:
  roi: float
  payback_period_months: float


class ROIEngine:
  def compute_roi(self, profit: float, investment: float, monthly_profit: float | None = None) -> ROIResult:
    inv = max(1e-9, float(investment))
    roi = profit / inv
    monthly = float(monthly_profit if monthly_profit is not None else (profit / 12.0 if profit > 0 else 0.0))
    payback = float("inf") if monthly <= 0 else inv / monthly
    return ROIResult(roi=round(roi, 6), payback_period_months=round(payback, 6) if payback != float("inf") else payback)
