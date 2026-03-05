from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from threading import RLock
from typing import Any


@dataclass(slots=True)
class GraphTaskNode:
  task_id: str
  payload: dict[str, Any] = field(default_factory=dict)
  status: str = "pending"


class TaskGraphEngine:
  def __init__(self) -> None:
    self._lock = RLock()
    self._nodes: dict[str, GraphTaskNode] = {}
    self._dependencies: dict[str, set[str]] = defaultdict(set)
    self._dependents: dict[str, set[str]] = defaultdict(set)

  def add_task(self, task_id: str, payload: dict[str, Any] | None = None) -> GraphTaskNode:
    if not task_id.strip():
      raise ValueError("Task id is required.")
    with self._lock:
      if task_id in self._nodes:
        raise ValueError(f"Task already exists: {task_id}")
      node = GraphTaskNode(task_id=task_id, payload=dict(payload or {}))
      self._nodes[task_id] = node
      self._dependencies.setdefault(task_id, set())
      self._dependents.setdefault(task_id, set())
      return node

  def add_dependency(self, task_id: str, depends_on: str) -> None:
    with self._lock:
      if task_id not in self._nodes or depends_on not in self._nodes:
        raise KeyError("Both task and dependency must exist in graph.")
      self._dependencies[task_id].add(depends_on)
      self._dependents[depends_on].add(task_id)
      if self._has_cycle():
        self._dependencies[task_id].remove(depends_on)
        self._dependents[depends_on].remove(task_id)
        raise ValueError(f"Dependency would introduce a cycle: {task_id} -> {depends_on}")

  def mark_status(self, task_id: str, status: str) -> GraphTaskNode:
    with self._lock:
      node = self._nodes.get(task_id)
      if node is None:
        raise KeyError(f"Unknown task id: {task_id}")
      node.status = status
      return node

  def ready_tasks(self) -> list[GraphTaskNode]:
    with self._lock:
      ready: list[GraphTaskNode] = []
      for task_id, node in self._nodes.items():
        if node.status != "pending":
          continue
        deps = self._dependencies[task_id]
        if all(self._nodes[dep].status == "completed" for dep in deps):
          ready.append(node)
      return ready

  def topological_order(self) -> list[str]:
    with self._lock:
      indegree = {tid: len(deps) for tid, deps in self._dependencies.items()}
      queue = deque([tid for tid, deg in indegree.items() if deg == 0])
      ordered: list[str] = []
      while queue:
        current = queue.popleft()
        ordered.append(current)
        for child in self._dependents[current]:
          indegree[child] -= 1
          if indegree[child] == 0:
            queue.append(child)
      if len(ordered) != len(self._nodes):
        raise RuntimeError("Task graph is not acyclic.")
      return ordered

  def all_tasks_completed(self) -> bool:
    with self._lock:
      return bool(self._nodes) and all(node.status == "completed" for node in self._nodes.values())

  def _has_cycle(self) -> bool:
    try:
      self.topological_order()
      return False
    except RuntimeError:
      return True
