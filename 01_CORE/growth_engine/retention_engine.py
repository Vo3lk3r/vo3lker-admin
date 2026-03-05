from __future__ import annotations


def improve_retention(raw: dict) -> dict:
  retained_30d = float(raw.get("retention_30d", 0.0))
  action = "maintain"
  if retained_30d < 25:
    action = "launch reactivation flow"
  elif retained_30d < 40:
    action = "optimize onboarding milestones"
  return {"retention_30d": retained_30d, "retention_action": action}
