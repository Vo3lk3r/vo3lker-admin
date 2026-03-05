from __future__ import annotations


def process_payments(pricing_state: dict, raw_sales: dict) -> dict:
  orders = int(raw_sales.get("orders", 0))
  successful = int(orders * (1.0 - float(raw_sales.get("payment_failure_rate", 0.0))))
  avg_order_value = float(raw_sales.get("avg_order_value", 0.0))
  gross_revenue = round(successful * avg_order_value, 2)
  return {"orders": orders, "successful_orders": successful, "gross_revenue": gross_revenue}
