from __future__ import annotations


def plan_workflows(task_state: dict) -> dict:
  steps = []
  for task in sorted(task_state.get("tasks", []), key=lambda x: x.get("priority", 2)):
    steps.append(
      {
        "step_id": f"s_{task['task_id']}",
        "task_id": task["task_id"],
        "name": task["name"],
        "status": "planned",
      }
    )
  return {"steps": steps, "count": len(steps)}
