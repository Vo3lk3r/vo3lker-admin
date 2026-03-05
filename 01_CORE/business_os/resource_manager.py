from __future__ import annotations


def allocate_resources(operations: dict) -> dict:
  critical = int(operations.get("critical_modules_online", 0))
  total = max(1, int(operations.get("module_count", 1)))
  automation_budget = round(min(0.8, 0.25 + (critical / total)), 2)
  growth_budget = round(min(0.6, 0.15 + (critical * 0.05)), 2)
  reserve_budget = round(max(0.1, 1.0 - automation_budget - growth_budget), 2)
  return {
    "automation_budget_share": automation_budget,
    "growth_budget_share": growth_budget,
    "reserve_budget_share": reserve_budget,
  }
