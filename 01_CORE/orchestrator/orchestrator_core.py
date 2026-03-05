from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any

from agent_selector import AgentProfile, AgentSelector
from error_recovery import ErrorRecovery
from execution_manager import ExecutionManager
from monitoring import OrchestratorMonitoring
from planner import Planner, PlannedTask
from task_queue import TaskQueue
from tool_router import ToolRouter


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class OrchestrationResult:
  goal: str
  started_at: str
  finished_at: str
  task_results: list[dict[str, Any]]
  status: str


class OrchestratorCore:
  def __init__(self, root: str | Path, max_workers: int = 4, max_retries: int = 2) -> None:
    self.root = Path(root).resolve()
    self.planner = Planner()
    self.task_queue = TaskQueue()
    self.agent_selector = AgentSelector()
    self.tool_router = ToolRouter()
    self.execution_manager = ExecutionManager(max_workers=max_workers)
    self.recovery = ErrorRecovery(max_retries=max_retries)
    self.monitoring = OrchestratorMonitoring(self.root / "01_CORE" / "orchestrator" / "orchestrator.log")
    self._lock = RLock()
    self._memory_store: dict[str, dict[str, Any]] = {}
    self._register_default_tools()

  def register_agent(
    self,
    agent_id: str,
    capabilities: set[str],
    handler,
    reliability: float = 0.8,
    max_parallel_tasks: int = 1,
  ) -> None:
    profile = AgentProfile(
      agent_id=agent_id,
      capabilities=set(capabilities),
      reliability=reliability,
      max_parallel_tasks=max_parallel_tasks,
    )
    self.agent_selector.register_agent(profile)
    self.execution_manager.register_agent_handler(agent_id, handler)
    self.monitoring.emit("agent_registered", {"agent_id": agent_id, "capabilities": sorted(capabilities)})

  def run_goal(
    self,
    goal: str,
    required_capabilities: list[str] | None = None,
    metadata: dict[str, Any] | None = None,
  ) -> OrchestrationResult:
    started_at = _utc_now_iso()
    plan = self.planner.plan_goal(goal=goal, capabilities=required_capabilities, metadata=metadata)
    for task in plan:
      self.task_queue.push(task.task_id, self._task_payload(task), task.priority)
    self.monitoring.emit("goal_planned", {"goal": goal, "tasks": len(plan)})

    results: list[dict[str, Any]] = []
    while self.task_queue.pending_count() > 0:
      item = self.task_queue.pop()
      task_data = item.payload
      task_id = item.task_id
      required = set(task_data.get("required_capabilities", []))
      self.monitoring.emit("task_started", {"task_id": task_id, "required_capabilities": sorted(required)})

      try:
        decision = self.agent_selector.select_agent(required)
        self.agent_selector.reserve_agent_slot(decision.agent_id)
      except Exception as exc:
        self.task_queue.mark_failed(task_id, str(exc))
        self.monitoring.emit("task_failed_no_agent", {"task_id": task_id, "error": str(exc)})
        results.append({"task_id": task_id, "status": "failed", "error": str(exc)})
        continue

      try:
        context = dict(task_data)
        if "tool_name" in context:
          context["tool_result"] = self.tool_router.call(str(context["tool_name"]), context)

        _record, future = self.execution_manager.spawn(task_id=task_id, agent_id=decision.agent_id, context=context)
        execution = future.result()
        if execution.status == "completed":
          self.task_queue.mark_completed(task_id)
          self._memory_write(task_id, execution.result)
          result_row = {
            "task_id": task_id,
            "agent_id": decision.agent_id,
            "status": "completed",
            "result": execution.result,
          }
          results.append(result_row)
          self.monitoring.emit("task_completed", result_row)
        else:
          decision_row = self.recovery.on_failure(task_id, execution.error or "execution_failed")
          if decision_row.action == "retry":
            self.task_queue.push(task_id, task_data, item.priority)
            self.monitoring.emit(
              "task_retry_scheduled",
              {"task_id": task_id, "attempt": decision_row.attempts, "reason": decision_row.reason},
            )
          else:
            self.task_queue.mark_failed(task_id, execution.error)
            fail_row = {
              "task_id": task_id,
              "agent_id": decision.agent_id,
              "status": "failed",
              "error": execution.error,
              "attempts": decision_row.attempts,
            }
            results.append(fail_row)
            self.monitoring.emit("task_failed", fail_row)
      finally:
        self.agent_selector.release_agent_slot(decision.agent_id)

    status = "completed" if all(x["status"] == "completed" for x in results) else "partial_failure"
    finished_at = _utc_now_iso()
    outcome = OrchestrationResult(
      goal=goal,
      started_at=started_at,
      finished_at=finished_at,
      task_results=results,
      status=status,
    )
    self.monitoring.emit("goal_finished", {"goal": goal, "status": status, "results": len(results)})
    return outcome

  def get_memory(self, task_id: str) -> dict[str, Any] | None:
    with self._lock:
      value = self._memory_store.get(task_id)
      return dict(value) if value is not None else None

  def shutdown(self) -> None:
    self.execution_manager.shutdown(wait=True)
    self.monitoring.emit("orchestrator_shutdown", {})

  def _task_payload(self, task: PlannedTask) -> dict[str, Any]:
    payload = dict(task.payload)
    payload["task_id"] = task.task_id
    payload["title"] = task.title
    payload["required_capabilities"] = sorted(task.required_capabilities)
    payload.setdefault("tool_name", "default_noop")
    return payload

  def _memory_write(self, task_id: str, result: dict[str, Any]) -> None:
    with self._lock:
      self._memory_store[task_id] = {
        "stored_at": _utc_now_iso(),
        "result": dict(result),
      }

  def _register_default_tools(self) -> None:
    self.tool_router.register_tool("default_noop", lambda payload: {"ok": True, "echo": payload.get("stage", "")})


def demo_agent_handler(task_id: str, context: dict[str, Any]) -> dict[str, Any]:
  return {
    "task_id": task_id,
    "processed": True,
    "stage": context.get("stage", ""),
    "tool_result": context.get("tool_result", {}),
  }


def main() -> int:
  root = Path(__file__).resolve().parents[2]
  orchestrator = OrchestratorCore(root=root)
  orchestrator.register_agent(
    agent_id="agent-core",
    capabilities={"analysis", "execution", "validation"},
    handler=demo_agent_handler,
  )
  result = orchestrator.run_goal("Bootstrap VO3LK3R orchestration engine")
  print(asdict(result))
  orchestrator.shutdown()
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
