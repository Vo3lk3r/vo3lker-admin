from __future__ import annotations


def map_data_flows(architecture: dict, workflows: dict) -> dict:
  flows = []
  core = architecture.get("layers", {}).get("core", [])
  intel = architecture.get("layers", {}).get("intelligence", [])
  growth = architecture.get("layers", {}).get("growth_revenue", [])
  if core and intel:
    flows.append({"from": core[0], "to": intel[0], "payload": "context"})
  if intel and growth:
    flows.append({"from": intel[0], "to": growth[0], "payload": "insights"})
  for edge in workflows.get("edges", [])[:5]:
    flows.append({"from": edge["from"], "to": edge["to"], "payload": "workflow_step"})
  return {"flows": flows, "count": len(flows)}
