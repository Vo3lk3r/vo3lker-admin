from __future__ import annotations


def run_upsells(checkout: dict, take_rate: float = 0.2, upsell_price: float = 29.0) -> dict:
  base = int(checkout.get("successful_orders", 0))
  upsell_orders = int(base * take_rate)
  return {"upsell_orders": upsell_orders, "upsell_revenue": round(upsell_orders * upsell_price, 2), "take_rate": take_rate}
