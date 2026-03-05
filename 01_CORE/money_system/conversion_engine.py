from __future__ import annotations


def optimize_conversions(checkout: dict, funnel: dict) -> dict:
  orders = max(1, int(checkout.get("orders", 0)))
  successful = int(checkout.get("successful_orders", 0))
  conversion_rate = round((successful / orders) * 100, 2)
  action = "maintain"
  if conversion_rate < 82:
    action = "reduce checkout friction"
  elif conversion_rate < 92:
    action = "add trust reinforcement"
  return {"conversion_rate": conversion_rate, "action": action, "funnel_count": funnel.get("count", 0)}
