from __future__ import annotations


def optimize_growth(
  funnel: dict,
  experiments: dict,
  retention: dict,
  monetization: dict,
  analytics: dict,
) -> dict:
  actions = []
  actions.append(f"address_{funnel.get('bottleneck', 'activation')}")
  actions.extend(experiments.get("experiments", [])[:2])
  actions.append(retention.get("retention_action", "maintain"))
  actions.append(monetization.get("monetization_move", "hold"))
  priority = "high" if analytics.get("growth_score", 0) < 55 else "normal"
  return {"priority": priority, "actions": actions}
