from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class DependencyEdge:
  source: str
  target: str
  relation: str
  metadata: dict[str, Any] = field(default_factory=dict)


class DependencyGraph:
  def __init__(self) -> None:
    self._nodes: dict[str, dict[str, Any]] = {}
    self._edges: list[DependencyEdge] = []

  def add_node(self, node_id: str, node_type: str, metadata: dict[str, Any] | None = None) -> None:
    self._nodes[node_id] = {
      "id": node_id,
      "type": node_type,
      "metadata": dict(metadata or {}),
    }

  def add_edge(
    self,
    source: str,
    target: str,
    relation: str,
    metadata: dict[str, Any] | None = None,
  ) -> None:
    self._edges.append(
      DependencyEdge(
        source=source,
        target=target,
        relation=relation,
        metadata=dict(metadata or {}),
      )
    )

  def build(
    self,
    modules: list[dict[str, Any]],
    agents: list[dict[str, Any]],
    tools: list[dict[str, Any]],
    workflows: list[dict[str, Any]],
  ) -> dict[str, Any]:
    tool_by_path = {t["path"]: t for t in tools}
    workflow_paths = {w["path"] for w in workflows}

    for module in modules:
      self.add_node(f"module:{module['name']}", "module", module)
    for agent in agents:
      self.add_node(f"agent:{agent['agent_id']}:{agent['path']}", "agent", agent)
    for tool in tools:
      self.add_node(f"tool:{tool['path']}", "tool", tool)
    for workflow in workflows:
      self.add_node(f"workflow:{workflow['path']}", "workflow", workflow)

    for agent in agents:
      agent_node = f"agent:{agent['agent_id']}:{agent['path']}"
      for mem in agent.get("memory_bindings", []):
        self.add_edge(agent_node, mem, "agent_to_memory", {"binding": mem})
      for wf in agent.get("workflow_bindings", []):
        self.add_edge(agent_node, wf, "agent_to_workflow", {"binding": wf})

      files_blob = " ".join(agent.get("files", [])).lower()
      for tool in tools:
        hint = tool["tool_id"].lower()
        if hint and (hint in files_blob or tool["path"].lower() in files_blob):
          self.add_edge(agent_node, f"tool:{tool['path']}", "agent_to_tool")

    for workflow_path in workflow_paths:
      workflow_node = f"workflow:{workflow_path}"
      if workflow_path in tool_by_path:
        self.add_edge(workflow_node, f"tool:{workflow_path}", "workflow_uses_tool")

    return self.to_dict()

  def to_dict(self) -> dict[str, Any]:
    return {
      "nodes": list(self._nodes.values()),
      "edges": [
        {
          "source": x.source,
          "target": x.target,
          "relation": x.relation,
          "metadata": x.metadata,
        }
        for x in self._edges
      ],
      "summary": {
        "node_count": len(self._nodes),
        "edge_count": len(self._edges),
      },
    }
