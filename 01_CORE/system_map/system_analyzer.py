from __future__ import annotations


def analyze_system_structure(scan: dict, deps: dict, graph: dict, agents: dict) -> dict:
  module_count = scan.get("count", 0)
  dep_count = deps.get("count", 0)
  agent_count = agents.get("count", 0)
  density = round(dep_count / max(1, module_count), 2)
  complexity = "high" if density > 2.5 else "medium" if density > 1.2 else "low"
  return {
    "module_count": module_count,
    "dependency_count": dep_count,
    "graph_edges": graph.get("edge_count", 0),
    "agent_modules": agent_count,
    "dependency_density": density,
    "complexity": complexity,
  }
