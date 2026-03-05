from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any, Callable
from uuid import uuid4


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


TaskRunner = Callable[[str, dict[str, Any]], dict[str, Any]]


@dataclass(slots=True)
class AgentProcess:
  agent_id: str
  profile: dict[str, Any] = field(default_factory=dict)
  status: str = "active"
  spawned_at: str = field(default_factory=_utc_now_iso)
  active_tasks: int = 0


@dataclass(slots=True)
class TaskRunRecord:
  run_id: str
  task_id: str
  agent_id: str
  status: str = "queued"
  started_at: str | None = None
  finished_at: str | None = None
  result: dict[str, Any] = field(default_factory=dict)
  error: str | None = None


class AgentRuntime:
  def __init__(self) -> None:
    self._lock = RLock()
    self._agents: dict[str, AgentProcess] = {}
    self._runners: dict[str, TaskRunner] = {}
    self._runs: dict[str, TaskRunRecord] = {}

  def spawn_agent(self, profile: dict[str, Any] | None = None, agent_id: str | None = None) -> AgentProcess:
    process = AgentProcess(agent_id=agent_id or f"agent-{uuid4()}", profile=dict(profile or {}))
    with self._lock:
      if process.agent_id in self._agents:
        raise ValueError(f"Agent already exists: {process.agent_id}")
      self._agents[process.agent_id] = process
    return process

  def register_task_runner(self, agent_id: str, runner: TaskRunner) -> None:
    with self._lock:
      if agent_id not in self._agents:
        raise KeyError(f"Unknown agent id: {agent_id}")
      self._runners[agent_id] = runner

  def run_task(self, agent_id: str, task_id: str, context: dict[str, Any] | None = None) -> TaskRunRecord:
    with self._lock:
      process = self._agents.get(agent_id)
      if process is None or process.status != "active":
        raise RuntimeError(f"Agent unavailable: {agent_id}")
      runner = self._runners.get(agent_id)
      if runner is None:
        raise KeyError(f"No task runner registered for agent: {agent_id}")
      record = TaskRunRecord(run_id=f"run-{uuid4()}", task_id=task_id, agent_id=agent_id)
      self._runs[record.run_id] = record
      process.active_tasks += 1
      record.status = "running"
      record.started_at = _utc_now_iso()

    try:
      result = runner(task_id, dict(context or {}))
      with self._lock:
        record.status = "completed"
        record.result = dict(result or {})
        record.finished_at = _utc_now_iso()
        process = self._agents[agent_id]
        process.active_tasks = max(0, process.active_tasks - 1)
      return record
    except Exception as exc:
      with self._lock:
        record.status = "failed"
        record.error = str(exc)
        record.finished_at = _utc_now_iso()
        process = self._agents[agent_id]
        process.active_tasks = max(0, process.active_tasks - 1)
      return record

  def stop_agent(self, agent_id: str) -> AgentProcess:
    with self._lock:
      process = self._agents.get(agent_id)
      if process is None:
        raise KeyError(f"Unknown agent id: {agent_id}")
      process.status = "inactive"
      return process

  def list_agents(self, status: str | None = None) -> list[AgentProcess]:
    with self._lock:
      values = list(self._agents.values())
      if status is None:
        return values
      return [item for item in values if item.status == status]
