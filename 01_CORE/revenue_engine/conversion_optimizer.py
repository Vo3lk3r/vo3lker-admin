from __future__ import annotations


def optimize_conversions(checkout_state: dict, funnel_state: dict) -> dict:
  orders = max(1, int(checkout_state.get("orders", 0)))
  successful = int(checkout_state.get("successful_orders", 0))
  conv_rate = round((successful / orders) * 100, 2)
  action = "maintain"
  if conv_rate < 80:
    action = "simplify checkout flow"
  elif conv_rate < 92:
    action = "test trust badges"
  return {"conversion_rate": conv_rate, "action": action, "funnel_count": funnel_state.get("count", 0)}
