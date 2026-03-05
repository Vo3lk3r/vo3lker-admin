from __future__ import annotations

import json
import re
from pathlib import Path


TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9_]{2,}")


class KnowledgeGraph:
  def __init__(self, storage_path: Path) -> None:
    self.storage_path = storage_path
    self.storage_path.parent.mkdir(parents=True, exist_ok=True)
    if not self.storage_path.exists():
      self.storage_path.write_text(json.dumps({"nodes": [], "edges": []}, indent=2), encoding="utf-8")

  def _load(self) -> dict:
    return json.loads(self.storage_path.read_text(encoding="utf-8"))

  def _save(self, graph: dict) -> None:
    self.storage_path.write_text(json.dumps(graph, indent=2), encoding="utf-8")

  def build_from_documents(self, docs: list[dict]) -> dict:
    graph = {"nodes": [], "edges": []}
    node_set: set[str] = set()
    edge_set: set[tuple[str, str]] = set()

    for doc in docs:
      doc_node = f"doc:{doc['id']}"
      node_set.add(doc_node)
      terms = sorted({token.lower() for token in TOKEN_RE.findall(doc.get("content", ""))})
      for term in terms[:40]:
        term_node = f"term:{term}"
        node_set.add(term_node)
        edge_set.add((doc_node, term_node))

    graph["nodes"] = [{"id": n} for n in sorted(node_set)]
    graph["edges"] = [{"from": a, "to": b} for a, b in sorted(edge_set)]
    self._save(graph)
    return graph
