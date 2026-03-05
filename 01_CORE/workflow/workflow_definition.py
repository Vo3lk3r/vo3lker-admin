from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class WorkflowStep:
  step_id: str
  name: str
  task_type: str = "default"
  payload: dict[str, Any] = field(default_factory=dict)
  depends_on: list[str] = field(default_factory=list)
  retry_limit: int = 1


@dataclass(slots=True)
class WorkflowDefinition:
  workflow_id: str
  name: str
  steps: list[WorkflowStep] = field(default_factory=list)


def define_workflow(workflow_id: str, name: str, steps: list[WorkflowStep]) -> WorkflowDefinition:
  if not workflow_id.strip() or not name.strip():
    raise ValueError("workflow_id and name are required.")
  if not steps:
    raise ValueError("workflow must contain at least one step.")
  return WorkflowDefinition(workflow_id=workflow_id.strip(), name=name.strip(), steps=steps)
