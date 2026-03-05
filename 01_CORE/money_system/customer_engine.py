from __future__ import annotations


def manage_customers(raw: dict, conversions: dict) -> dict:
  active_customers = int(raw.get("active_customers", 0))
  conversion_rate = float(conversions.get("conversion_rate", 0.0))
  health = "strong" if conversion_rate >= 90 else "watch"
  return {"active_customers": active_customers, "customer_health": health}
