from __future__ import annotations


def process_payments(raw: dict) -> dict:
  orders = int(raw.get("orders", 0))
  failure_rate = float(raw.get("payment_failure_rate", 0.0))
  successful_orders = int(orders * (1.0 - failure_rate))
  aov = float(raw.get("avg_order_value", 0.0))
  gross_revenue = round(successful_orders * aov, 2)
  return {"orders": orders, "successful_orders": successful_orders, "gross_revenue": gross_revenue}
