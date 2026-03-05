from __future__ import annotations

from dataclasses import dataclass, field

from task_decomposer import DecomposedTask


@dataclass(slots=True)
class TaskDependency:
  task_id: str
  depends_on: set[str] = field(default_factory=set)


class DependencyEngine:
  def define_task_order(self, tasks: list[DecomposedTask]) -> list[TaskDependency]:
    dependencies: list[TaskDependency] = []
    previous_id: str | None = None
    for task in tasks:
      depends = {previous_id} if previous_id else set()
      dependencies.append(TaskDependency(task_id=task.task_id, depends_on=depends))
      previous_id = task.task_id
    return dependencies

  def topological_order(self, dependencies: list[TaskDependency]) -> list[str]:
    unresolved = {x.task_id: set(x.depends_on) for x in dependencies}
    resolved: list[str] = []
    while unresolved:
      ready = sorted([task_id for task_id, deps in unresolved.items() if not deps])
      if not ready:
        raise RuntimeError("Cyclic dependency detected.")
      for task_id in ready:
        resolved.append(task_id)
        unresolved.pop(task_id, None)
      for deps in unresolved.values():
        deps.difference_update(set(ready))
    return resolved
