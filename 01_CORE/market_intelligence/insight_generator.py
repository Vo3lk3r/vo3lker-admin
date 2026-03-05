from __future__ import annotations

import datetime as dt


def generate_market_insights(
  trends: dict,
  competitors: dict,
  demand: dict,
  pricing: dict,
  opportunities: dict,
  processed_signal: dict,
) -> dict:
  narrative = (
    f"Trend={trends.get('trend')}, demand={demand.get('demand_tier')}, "
    f"competition={competitors.get('risk_level')}, pricing={pricing.get('pricing_action')}, "
    f"signal={processed_signal.get('signal')}."
  )
  return {
    "generated_at": dt.datetime.now(dt.UTC).isoformat(),
    "narrative": narrative,
    "opportunities": opportunities.get("items", []),
    "priority": "high" if processed_signal.get("signal") == "bullish" else "normal",
  }
