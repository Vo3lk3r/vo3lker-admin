from __future__ import annotations


def build_workflow(agent_state: dict) -> dict:
  steps = []
  for task in agent_state.get("tasks", []):
    steps.append(
      {
        "step_id": f"s_{task['id']}",
        "name": task["name"],
        "agent": task["agent"],
        "status": "pending",
        "priority": task.get("priority", 2),
      }
    )
  steps.sort(key=lambda x: x["priority"])
  return {"steps": steps, "count": len(steps)}
