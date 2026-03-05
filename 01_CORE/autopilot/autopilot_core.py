from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from agent_selector import AgentProfile, AgentSelector
from error_recovery import ErrorRecovery
from execution_loop import ExecutionLoop
from goal_manager import GoalManager
from memory_update import MemoryUpdate
from planner import Planner
from progress_monitor import ProgressMonitor
from task_queue import QueueTask, TaskQueue


@dataclass(slots=True)
class AutopilotResult:
  goal_id: str
  status: str
  completed: int
  failed: int
  task_results: list[dict[str, Any]]


class AutopilotCore:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    self.goal_manager = GoalManager()
    self.planner = Planner()
    self.task_queue = TaskQueue()
    self.agent_selector = AgentSelector()
    self.execution_loop = ExecutionLoop(max_workers=4)
    self.memory_update = MemoryUpdate()
    self.error_recovery = ErrorRecovery(max_retries=2)
    self.progress_monitor = ProgressMonitor(self.root / "01_CORE" / "autopilot" / "autopilot.log")

  def register_agent(
    self,
    agent_id: str,
    capabilities: set[str],
    handler,
    reliability: float = 0.8,
    max_parallel_tasks: int = 1,
  ) -> None:
    self.agent_selector.register(
      AgentProfile(
        agent_id=agent_id,
        capabilities=set(capabilities),
        reliability=reliability,
        max_parallel_tasks=max_parallel_tasks,
      )
    )
    self.execution_loop.register_handler(agent_id, handler)
    self.progress_monitor.track("agent_registered", {"agent_id": agent_id, "capabilities": sorted(capabilities)})

  def run_goal(
    self,
    title: str,
    objective: str,
    priority: int = 5,
    metadata: dict[str, Any] | None = None,
  ) -> AutopilotResult:
    goal = self.goal_manager.receive_goal(title=title, objective=objective, priority=priority, metadata=metadata)
    self.goal_manager.mark_status(goal.goal_id, "planned")
    tasks = self.planner.goal_to_tasks(goal.goal_id, goal.title, goal.objective, goal.priority)
    for task in tasks:
      self.task_queue.enqueue(
        QueueTask(
          task_id=task.task_id,
          goal_id=task.goal_id,
          priority=task.priority,
          payload={
            "title": task.title,
            "required_capabilities": sorted(task.required_capabilities),
            **task.payload,
          },
        )
      )
    self.progress_monitor.track("goal_planned", {"goal_id": goal.goal_id, "tasks": len(tasks)})
    self.goal_manager.mark_status(goal.goal_id, "running")

    results: list[dict[str, Any]] = []
    while self.task_queue.pending_count() > 0:
      queue_item = self.task_queue.dequeue()
      task_id = queue_item.task_id
      required = set(queue_item.payload.get("required_capabilities", []))
      self.progress_monitor.track("task_started", {"task_id": task_id, "required_capabilities": sorted(required)})

      try:
        agent = self.agent_selector.select(required)
        self.agent_selector.reserve(agent.agent_id)
      except Exception as exc:
        self.task_queue.mark_failed(task_id, str(exc))
        self.progress_monitor.track("task_failed_no_agent", {"task_id": task_id, "error": str(exc)})
        results.append({"task_id": task_id, "status": "failed", "error": str(exc)})
        continue

      try:
        future = self.execution_loop.run_task(task_id, agent.agent_id, queue_item.payload)
        execution = future.result()
        if execution.status == "completed":
          self.task_queue.mark_completed(task_id)
          self.memory_update.store_result(task_id, queue_item.goal_id, execution.result)
          row = {
            "task_id": task_id,
            "agent_id": agent.agent_id,
            "status": "completed",
            "result": execution.result,
          }
          results.append(row)
          self.progress_monitor.track("task_completed", row)
        else:
          decision = self.error_recovery.handle_failure(task_id, execution.error or "execution_failed")
          if decision.action == "retry":
            self.task_queue.enqueue(QueueTask(task_id=task_id, goal_id=queue_item.goal_id, priority=queue_item.priority, payload=queue_item.payload))
            self.progress_monitor.track("task_retry", {"task_id": task_id, "attempt": decision.attempt, "reason": decision.reason})
          else:
            self.task_queue.mark_failed(task_id, execution.error)
            fail_row = {
              "task_id": task_id,
              "agent_id": agent.agent_id,
              "status": "failed",
              "error": execution.error,
            }
            results.append(fail_row)
            self.progress_monitor.track("task_failed", fail_row)
      finally:
        self.agent_selector.release(agent.agent_id)

    completed = sum(1 for x in results if x["status"] == "completed")
    failed = sum(1 for x in results if x["status"] == "failed")
    status = "completed" if failed == 0 else "partial_failure"
    self.goal_manager.mark_status(goal.goal_id, status)
    self.progress_monitor.track("goal_finished", {"goal_id": goal.goal_id, "status": status, "completed": completed, "failed": failed})
    return AutopilotResult(goal_id=goal.goal_id, status=status, completed=completed, failed=failed, task_results=results)

  def shutdown(self) -> None:
    self.execution_loop.shutdown()
    self.progress_monitor.track("autopilot_shutdown", {})


def demo_handler(task_id: str, payload: dict[str, Any]) -> dict[str, Any]:
  return {
    "task_id": task_id,
    "phase": payload.get("phase", ""),
    "objective": payload.get("objective", ""),
    "ok": True,
  }


def main() -> int:
  root = Path(__file__).resolve().parents[2]
  engine = AutopilotCore(root)
  engine.register_agent(
    agent_id="agent-autopilot",
    capabilities={"analysis", "execution", "validation"},
    handler=demo_handler,
  )
  result = engine.run_goal(
    title="Autonomous system health objective",
    objective="Plan and execute self-check workflow",
    priority=8,
  )
  print(asdict(result))
  engine.shutdown()
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
