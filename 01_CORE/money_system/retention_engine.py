from __future__ import annotations


def improve_retention(raw: dict) -> dict:
  retention_30d = float(raw.get("retention_30d", 0.0))
  action = "maintain"
  if retention_30d < 30:
    action = "launch winback campaigns"
  elif retention_30d < 45:
    action = "improve onboarding and education"
  return {"retention_30d": retention_30d, "retention_action": action}
