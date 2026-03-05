from __future__ import annotations


def track_affiliate_revenue(raw: dict) -> dict:
  affiliate_orders = int(raw.get("affiliate_orders", 0))
  aov = float(raw.get("avg_order_value", 0.0))
  commission_rate = float(raw.get("affiliate_commission_rate", 0.2))
  gross = round(affiliate_orders * aov, 2)
  commission = round(gross * commission_rate, 2)
  return {"affiliate_gross": gross, "affiliate_commission": commission, "affiliate_net": round(gross - commission, 2)}
