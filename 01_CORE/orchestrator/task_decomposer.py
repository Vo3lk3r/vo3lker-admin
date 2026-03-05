from __future__ import annotations


def decompose_tasks(parsed_request: dict) -> dict:
  intent = parsed_request.get("intent", "general")
  tokens = parsed_request.get("tokens", [])
  base = [
    {"id": "t1", "name": "collect_context", "priority": 1},
    {"id": "t2", "name": "plan_actions", "priority": 2},
  ]
  if intent == "build":
    base.extend(
      [
        {"id": "t3", "name": "implement_changes", "priority": 1},
        {"id": "t4", "name": "validate_output", "priority": 1},
      ]
    )
  elif intent == "analyze":
    base.append({"id": "t3", "name": "generate_findings", "priority": 1})
  else:
    base.append({"id": "t3", "name": "execute_workflow", "priority": 1})
  if "optimize" in tokens:
    base.append({"id": "t5", "name": "run_optimization_pass", "priority": 2})
  return {"intent": intent, "tasks": base, "count": len(base)}
