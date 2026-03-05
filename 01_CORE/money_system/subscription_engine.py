from __future__ import annotations


def manage_subscriptions(raw: dict) -> dict:
  active = int(raw.get("active_subscriptions", 0))
  new = int(raw.get("new_subscriptions", 0))
  churn_rate = float(raw.get("churn_rate", 0.0))
  churned = int(active * churn_rate)
  return {"active_subscriptions": active, "new_subscriptions": new, "churn_rate": churn_rate, "net_growth": new - churned}
