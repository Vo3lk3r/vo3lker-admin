from __future__ import annotations


def analyze_profits(revenue: dict, growth: dict) -> dict:
  revenue_total = float(revenue.get("revenue", {}).get("total_revenue", 0.0))
  profit_value = float(
    revenue.get("profit", {}).get("profit", revenue.get("profit", {}).get("profit", 0.0))
  )
  growth_score = float(growth.get("analytics", {}).get("growth_score", 0.0))
  efficiency = round((profit_value / revenue_total) * 100, 2) if revenue_total > 0 else 0.0
  return {
    "revenue_total": revenue_total,
    "profit_value": profit_value,
    "profit_efficiency_percent": efficiency,
    "growth_score": growth_score,
  }
