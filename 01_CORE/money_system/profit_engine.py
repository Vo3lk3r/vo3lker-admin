from __future__ import annotations


def calculate_profit(revenue: dict, products: dict) -> dict:
  total_revenue = float(revenue.get("total_revenue", 0.0))
  product_cost = sum(float(p.get("unit_cost", 0.0)) for p in products.get("products", [])) * 110
  ops_cost = 3200.0
  profit = round(total_revenue - product_cost - ops_cost, 2)
  margin = round((profit / total_revenue) * 100, 2) if total_revenue > 0 else 0.0
  return {"profit": profit, "margin_percent": margin, "action": "scale" if margin >= 30 else "optimize_costs"}
