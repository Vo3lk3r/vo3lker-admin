from __future__ import annotations


def generate_tasks(goal_state: dict) -> dict:
  tasks = []
  for goal in goal_state.get("goals", []):
    tasks.append(
      {
        "task_id": f"t_{goal['id']}",
        "goal_id": goal["id"],
        "name": f"execute::{goal['name']}",
        "priority": goal.get("priority", 2),
        "status": "pending",
      }
    )
  return {"tasks": tasks, "count": len(tasks)}
