from __future__ import annotations


def optimize_profit(revenue_state: dict, product_state: dict) -> dict:
  total_revenue = float(revenue_state.get("total_revenue", 0.0))
  cogs = sum(float(p.get("cost", 0.0)) for p in product_state.get("products", [])) * 120
  operating_cost = 3500.0
  profit = round(total_revenue - cogs - operating_cost, 2)
  margin = round((profit / total_revenue) * 100, 2) if total_revenue > 0 else 0.0
  action = "reduce costs" if margin < 20 else "scale winning offers"
  return {"profit": profit, "margin_percent": margin, "profit_action": action}
