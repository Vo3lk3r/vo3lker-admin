from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class ValidationReport:
  valid: bool
  issues: list[str] = field(default_factory=list)
  warnings: list[str] = field(default_factory=list)


class PlanValidator:
  def verify_plan_integrity(self, plan: dict[str, Any]) -> ValidationReport:
    issues: list[str] = []
    warnings: list[str] = []

    tasks = plan.get("tasks", [])
    dependencies = plan.get("dependencies", [])
    order = plan.get("task_order", [])
    mapping = plan.get("agent_mapping", [])

    if not tasks:
      issues.append("No tasks generated.")
    task_ids = {x.get("task_id") for x in tasks if isinstance(x, dict)}
    if len(task_ids) != len(tasks):
      issues.append("Duplicate or missing task ids detected.")

    dep_ids = {x.get("task_id") for x in dependencies if isinstance(x, dict)}
    if not dep_ids.issubset(task_ids):
      issues.append("Dependency entries reference unknown tasks.")

    if set(order) != task_ids:
      issues.append("Task order does not include all tasks.")

    mapped_ids = {x.get("task_id") for x in mapping if isinstance(x, dict)}
    unmapped = task_ids.difference(mapped_ids)
    if unmapped:
      warnings.append(f"Unmapped tasks: {sorted(unmapped)}")

    return ValidationReport(valid=len(issues) == 0, issues=issues, warnings=warnings)
