from __future__ import annotations

import json
from pathlib import Path


def _to_mermaid(graph: dict) -> str:
  lines = ["graph TD"]
  for node in graph.get("nodes", [])[:300]:
    nid = node["id"].replace("-", "_")
    lines.append(f"  {nid}[{node['id']}]")
  for edge in graph.get("edges", [])[:500]:
    src = edge["from"].replace("-", "_")
    dst = edge["to"].replace("-", "_")
    label = edge.get("type", "edge")
    lines.append(f"  {src} -->|{label}| {dst}")
  return "\n".join(lines) + "\n"


def export_visualizations(base_dir: Path, graph: dict, architecture: dict) -> dict:
  out_dir = base_dir / "out"
  out_dir.mkdir(parents=True, exist_ok=True)
  graph_json = out_dir / "SYSTEM_GRAPH.json"
  graph_mmd = out_dir / "SYSTEM_GRAPH.mmd"
  arch_json = out_dir / "SYSTEM_ARCHITECTURE.json"
  graph_json.write_text(json.dumps(graph, indent=2), encoding="utf-8")
  graph_mmd.write_text(_to_mermaid(graph), encoding="utf-8")
  arch_json.write_text(json.dumps(architecture, indent=2), encoding="utf-8")
  return {"graph_json": str(graph_json), "graph_mmd": str(graph_mmd), "architecture_json": str(arch_json)}
