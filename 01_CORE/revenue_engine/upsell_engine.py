from __future__ import annotations


def run_upsells(checkout_state: dict, take_rate: float = 0.18, upsell_price: float = 39.0) -> dict:
  base_orders = int(checkout_state.get("successful_orders", 0))
  upsell_orders = int(base_orders * take_rate)
  upsell_revenue = round(upsell_orders * upsell_price, 2)
  return {"upsell_orders": upsell_orders, "upsell_revenue": upsell_revenue, "take_rate": take_rate}
