from __future__ import annotations


def analyze_revenue(checkout: dict, affiliate: dict, upsell: dict, subscriptions: dict) -> dict:
  gross = float(checkout.get("gross_revenue", 0.0))
  total = round(gross + float(affiliate.get("affiliate_net", 0.0)) + float(upsell.get("upsell_revenue", 0.0)), 2)
  mrr_proxy = round(max(0.0, float(subscriptions.get("active_subscriptions", 0)) * 39.0), 2)
  return {"total_revenue": total, "gross_checkout_revenue": gross, "mrr_proxy": mrr_proxy}
