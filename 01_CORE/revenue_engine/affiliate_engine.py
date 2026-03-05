from __future__ import annotations


def track_affiliate_revenue(raw_sales: dict) -> dict:
  affiliate_orders = int(raw_sales.get("affiliate_orders", 0))
  avg_order_value = float(raw_sales.get("avg_order_value", 0.0))
  commission_rate = float(raw_sales.get("affiliate_commission_rate", 0.2))
  gross = round(affiliate_orders * avg_order_value, 2)
  commission = round(gross * commission_rate, 2)
  net = round(gross - commission, 2)
  return {"affiliate_gross": gross, "affiliate_commission": commission, "affiliate_net": net}
