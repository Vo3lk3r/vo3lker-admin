from __future__ import annotations


def analyze_revenue(checkout: dict, affiliate: dict, upsell: dict, subscriptions: dict) -> dict:
  checkout_revenue = float(checkout.get("gross_revenue", 0.0))
  affiliate_net = float(affiliate.get("affiliate_net", 0.0))
  upsell_revenue = float(upsell.get("upsell_revenue", 0.0))
  total = round(checkout_revenue + affiliate_net + upsell_revenue, 2)
  mrr_proxy = round(float(subscriptions.get("active_subscriptions", 0)) * 34.0, 2)
  return {"total_revenue": total, "checkout_revenue": checkout_revenue, "mrr_proxy": mrr_proxy}
