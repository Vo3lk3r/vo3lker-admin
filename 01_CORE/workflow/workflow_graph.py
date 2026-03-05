from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field

from workflow_definition import WorkflowDefinition


@dataclass(slots=True)
class GraphNode:
  step_id: str
  depends_on: set[str] = field(default_factory=set)
  dependents: set[str] = field(default_factory=set)


class WorkflowGraph:
  def __init__(self, definition: WorkflowDefinition) -> None:
    self.definition = definition
    self.nodes: dict[str, GraphNode] = {}
    self._build()

  def _build(self) -> None:
    step_ids = {x.step_id for x in self.definition.steps}
    for step in self.definition.steps:
      if step.step_id in self.nodes:
        raise ValueError(f"Duplicate step_id: {step.step_id}")
      unknown = [x for x in step.depends_on if x not in step_ids]
      if unknown:
        raise ValueError(f"Step {step.step_id} has unknown dependencies: {unknown}")
      self.nodes[step.step_id] = GraphNode(step_id=step.step_id, depends_on=set(step.depends_on))
    for node in self.nodes.values():
      for dep in node.depends_on:
        self.nodes[dep].dependents.add(node.step_id)
    self.topological_order()

  def topological_order(self) -> list[str]:
    indegree = {node.step_id: len(node.depends_on) for node in self.nodes.values()}
    queue = deque([step_id for step_id, deg in indegree.items() if deg == 0])
    ordered: list[str] = []
    while queue:
      current = queue.popleft()
      ordered.append(current)
      for child in self.nodes[current].dependents:
        indegree[child] -= 1
        if indegree[child] == 0:
          queue.append(child)
    if len(ordered) != len(self.nodes):
      raise RuntimeError("Workflow graph contains a cycle.")
    return ordered

  def ready_steps(self, status_by_step: dict[str, str]) -> list[str]:
    ready: list[str] = []
    for step_id, node in self.nodes.items():
      if status_by_step.get(step_id, "pending") != "pending":
        continue
      if all(status_by_step.get(dep) == "completed" for dep in node.depends_on):
        ready.append(step_id)
    return ready
