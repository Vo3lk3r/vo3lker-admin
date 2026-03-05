from __future__ import annotations


def analyze_performance(strategies: dict) -> dict:
  feeds = strategies.get("feeds", {})
  revenue = feeds.get("revenue_feed.json", {}).get("revenue", {}).get("total_revenue", 0)
  growth_score = feeds.get("growth_feed.json", {}).get("analytics", {}).get("growth_score", 0)
  throughput = feeds.get("distribution_feed.json", {}).get("analytics", {}).get("throughput_score", 0)
  score = round((float(growth_score) * 0.45) + (float(throughput) * 8) + (float(revenue) / 2000), 2)
  return {"growth_score": growth_score, "distribution_throughput": throughput, "revenue_total": revenue, "business_performance_score": score}
