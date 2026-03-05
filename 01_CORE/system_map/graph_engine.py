from __future__ import annotations


def generate_system_graphs(scan: dict, deps: dict, workflows: dict, data_flows: dict) -> dict:
  nodes = [{"id": m["name"], "type": "module"} for m in scan.get("modules", [])]
  edges = []
  for dep in deps.get("dependencies", []):
    edges.append({"from": dep["from"], "to": dep["to"], "type": "dependency"})
  for wf in workflows.get("edges", []):
    edges.append({"from": wf["from"], "to": wf["to"], "type": "workflow"})
  for flow in data_flows.get("flows", []):
    edges.append({"from": flow["from"], "to": flow["to"], "type": f"data:{flow['payload']}"})
  return {"nodes": nodes, "edges": edges, "node_count": len(nodes), "edge_count": len(edges)}
