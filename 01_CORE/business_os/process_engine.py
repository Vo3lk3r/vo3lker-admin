from __future__ import annotations


def manage_business_processes(strategies: dict, resources: dict) -> dict:
  ready = int(strategies.get("ready_feeds", 0))
  process_health = "good" if ready >= 3 else "degraded"
  cadence = "daily" if resources.get("automation_budget_share", 0) >= 0.4 else "weekly"
  return {
    "process_health": process_health,
    "execution_cadence": cadence,
    "strategy_inputs": ready,
  }
