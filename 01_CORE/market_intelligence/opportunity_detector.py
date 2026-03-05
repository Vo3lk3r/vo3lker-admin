from __future__ import annotations


def detect_opportunities(processed_signal: dict, trends: dict, demand: dict) -> dict:
  opportunities: list[str] = []
  if processed_signal.get("signal") == "bullish":
    opportunities.append("scale acquisition campaigns")
    opportunities.append("accelerate product launches")
  if trends.get("trend") == "compression":
    opportunities.append("optimize operating costs")
  if demand.get("demand_tier") == "high":
    opportunities.append("expand premium offering")
  if not opportunities:
    opportunities.append("maintain baseline optimization")

  return {"count": len(opportunities), "items": opportunities}
