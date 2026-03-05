from __future__ import annotations


def visualize_workflows(modules: list[dict]) -> dict:
  workflow_nodes = []
  for m in modules:
    name = m["name"].lower()
    if any(x in name for x in ("orchestrator", "workflow", "planner", "queue", "engine")):
      workflow_nodes.append(m["name"])
  workflow_nodes = sorted(set(workflow_nodes))
  edges = []
  for i in range(len(workflow_nodes) - 1):
    edges.append({"from": workflow_nodes[i], "to": workflow_nodes[i + 1], "type": "sequence"})
  return {"nodes": workflow_nodes, "edges": edges}
