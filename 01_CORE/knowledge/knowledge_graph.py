from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock
from typing import Any


@dataclass(slots=True)
class GraphEdge:
  source: str
  target: str
  relation: str
  metadata: dict[str, Any] = field(default_factory=dict)


class KnowledgeGraph:
  def __init__(self) -> None:
    self._lock = RLock()
    self._nodes: dict[str, dict[str, Any]] = {}
    self._edges: list[GraphEdge] = []

  def add_node(self, node_id: str, payload: dict[str, Any] | None = None) -> None:
    with self._lock:
      self._nodes[node_id] = dict(payload or {})

  def add_edge(self, source: str, target: str, relation: str, metadata: dict[str, Any] | None = None) -> None:
    with self._lock:
      self._edges.append(
        GraphEdge(
          source=source,
          target=target,
          relation=relation,
          metadata=dict(metadata or {}),
        )
      )

  def build_knowledge_graph(self, documents: list[dict[str, Any]]) -> dict[str, Any]:
    with self._lock:
      self._nodes.clear()
      self._edges.clear()
      for item in documents:
        doc_id = str(item.get("document_id", ""))
        if not doc_id:
          continue
        self.add_node(doc_id, {"title": item.get("title", ""), "metadata": item.get("metadata", {})})
      doc_ids = list(self._nodes.keys())
      for i in range(len(doc_ids) - 1):
        self.add_edge(doc_ids[i], doc_ids[i + 1], "related_to")
      return self.to_dict()

  def to_dict(self) -> dict[str, Any]:
    return {
      "nodes": [{"node_id": node_id, **payload} for node_id, payload in self._nodes.items()],
      "edges": [
        {
          "source": edge.source,
          "target": edge.target,
          "relation": edge.relation,
          "metadata": edge.metadata,
        }
        for edge in self._edges
      ],
    }
