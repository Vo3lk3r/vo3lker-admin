from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock

from task_graph_engine import TaskGraphEngine


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class WorkflowTick:
  ready_task_ids: list[str] = field(default_factory=list)
  blocked_task_ids: list[str] = field(default_factory=list)
  completed: bool = False
  timestamp: str = field(default_factory=_utc_now_iso)


class WorkflowEngine:
  def __init__(self, graph: TaskGraphEngine) -> None:
    self._lock = RLock()
    self._graph = graph

  def next_tick(self) -> WorkflowTick:
    with self._lock:
      ready = self._graph.ready_tasks()
      ready_ids = [node.task_id for node in ready]
      blocked_ids = [
        task_id
        for task_id in self._graph.topological_order()
        if task_id not in ready_ids
      ]
      return WorkflowTick(
        ready_task_ids=ready_ids,
        blocked_task_ids=blocked_ids,
        completed=self._graph.all_tasks_completed(),
      )

  def mark_running(self, task_id: str) -> None:
    with self._lock:
      self._graph.mark_status(task_id, "running")

  def mark_completed(self, task_id: str) -> None:
    with self._lock:
      self._graph.mark_status(task_id, "completed")

  def mark_failed(self, task_id: str) -> None:
    with self._lock:
      self._graph.mark_status(task_id, "failed")
