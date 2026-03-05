from __future__ import annotations


def manage_subscriptions(raw_sales: dict) -> dict:
  active = int(raw_sales.get("active_subscriptions", 0))
  churn_rate = float(raw_sales.get("churn_rate", 0.0))
  new_subs = int(raw_sales.get("new_subscriptions", 0))
  net_growth = int(new_subs - (active * churn_rate))
  return {"active_subscriptions": active, "new_subscriptions": new_subs, "churn_rate": churn_rate, "net_growth": net_growth}
