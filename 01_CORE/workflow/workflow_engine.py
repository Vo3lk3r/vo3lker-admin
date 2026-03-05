from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

from workflow_definition import WorkflowDefinition, WorkflowStep, define_workflow
from workflow_executor import WorkflowExecutor
from workflow_graph import WorkflowGraph
from workflow_monitor import WorkflowMonitor
from workflow_recovery import WorkflowRecovery
from workflow_state import WorkflowState


class WorkflowEngine:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    self.monitor = WorkflowMonitor(self.root / "01_CORE" / "workflow" / "workflow.log")
    self.recovery = WorkflowRecovery()
    self.executor = WorkflowExecutor(max_workers=6)

  def define_workflow(self, workflow_id: str, name: str, steps: list[WorkflowStep]) -> WorkflowDefinition:
    definition = define_workflow(workflow_id=workflow_id, name=name, steps=steps)
    self.monitor.monitor_progress("workflow_defined", {"workflow_id": workflow_id, "steps": len(steps)})
    return definition

  def register_handler(self, task_type: str, handler) -> None:
    self.executor.register_handler(task_type, handler)

  def execute(self, definition: WorkflowDefinition) -> dict[str, Any]:
    graph = WorkflowGraph(definition)
    state = WorkflowState(definition)
    step_index = {x.step_id: x for x in definition.steps}
    self.monitor.monitor_progress("workflow_started", {"workflow_id": definition.workflow_id})

    while True:
      if state.status == "failed":
        break
      status_map = state.status_map()
      ready_ids = graph.ready_steps(status_map)
      if not ready_ids:
        if all(status == "completed" for status in status_map.values()):
          state.status = "completed"
        break

      batch = []
      for step_id in ready_ids:
        step = step_index[step_id]
        state.mark_running(step_id)
        self.monitor.monitor_progress("step_running", {"workflow_id": definition.workflow_id, "step_id": step_id})
        batch.append(
          {
            "step_id": step.step_id,
            "task_type": step.task_type,
            "payload": step.payload,
          }
        )

      futures = self.executor.execute_steps_parallel(batch)
      for step_id, future in futures.items():
        step = step_index[step_id]
        try:
          result = dict(future.result())
          state.mark_completed(step_id, result)
          self.monitor.monitor_progress(
            "step_completed",
            {"workflow_id": definition.workflow_id, "step_id": step_id},
          )
        except Exception as exc:
          attempt = state.steps[step_id].attempts
          action = self.recovery.handle_error(
            workflow_id=definition.workflow_id,
            step_id=step_id,
            attempt=attempt,
            retry_limit=step.retry_limit,
            reason=str(exc),
          )
          self.monitor.monitor_progress(
            "step_error",
            {
              "workflow_id": definition.workflow_id,
              "step_id": step_id,
              "attempt": attempt,
              "action": action.action,
              "reason": str(exc),
            },
          )
          if action.action == "retry":
            state.mark_retry(step_id)
          else:
            state.mark_failed(step_id, str(exc))
            break

    self.monitor.monitor_progress("workflow_finished", {"workflow_id": definition.workflow_id, "status": state.status})
    return {
      "workflow": asdict(definition),
      "state": state.to_dict(),
      "recovery": [asdict(x) for x in self.recovery.history()],
    }

  def shutdown(self) -> None:
    self.executor.shutdown()
    self.monitor.monitor_progress("workflow_shutdown", {})


def _default_handler(step_id: str, payload: dict[str, Any]) -> dict[str, Any]:
  return {"step_id": step_id, "ok": True, "payload": payload}


def main() -> int:
  root = Path(__file__).resolve().parents[2]
  engine = WorkflowEngine(root)
  engine.register_handler("default", _default_handler)
  steps = [
    WorkflowStep(step_id="s1", name="prepare", payload={"phase": "prepare"}, task_type="default"),
    WorkflowStep(step_id="s2", name="execute-a", payload={"phase": "execute-a"}, task_type="default", depends_on=["s1"]),
    WorkflowStep(step_id="s3", name="execute-b", payload={"phase": "execute-b"}, task_type="default", depends_on=["s1"]),
    WorkflowStep(step_id="s4", name="finalize", payload={"phase": "finalize"}, task_type="default", depends_on=["s2", "s3"]),
  ]
  wf = engine.define_workflow("wf-demo", "demo workflow", steps)
  result = engine.execute(wf)
  print(result["state"]["status"])
  engine.shutdown()
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
