from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from document_store import DocumentStore
from embedding_engine import EmbeddingEngine
from knowledge_graph import KnowledgeGraph
from learning_engine import LearningEngine
from retrieval_engine import RetrievalEngine
from vector_store import VectorStore


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


class KnowledgeEngine:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    base = self.root / "01_CORE" / "knowledge"
    self.log_path = base / "knowledge.log"
    self.document_store = DocumentStore(base / "document_store.json")
    self.embedding_engine = EmbeddingEngine()
    self.vector_store = VectorStore()
    self.retrieval_engine = RetrievalEngine(self.embedding_engine, self.vector_store)
    self.knowledge_graph = KnowledgeGraph()
    self.learning_engine = LearningEngine()

  def store_documents(self, title: str, content: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
    doc = self.document_store.store_documents(title, content, metadata=metadata)
    vector = self.embedding_engine.generate_embeddings(doc.content)
    self.vector_store.upsert_vector(
      vector_id=f"vec-{doc.document_id}",
      document_id=doc.document_id,
      vector=vector,
      metadata={"title": doc.title, **doc.metadata},
    )
    self.retrieval_engine.clear_cache()
    self.learning_engine.update_knowledge(doc.document_id, "document_stored", {"title": doc.title})
    self._log("store_documents", {"document_id": doc.document_id, "title": doc.title})
    return asdict(doc)

  def retrieve_knowledge(self, query: str, limit: int = 5) -> dict[str, Any]:
    hits = self.retrieval_engine.retrieve_knowledge(query, limit=limit)
    documents = []
    for hit in hits:
      try:
        doc = self.document_store.get_document(hit.document_id)
      except KeyError:
        continue
      documents.append(
        {
          "document_id": doc.document_id,
          "title": doc.title,
          "content": doc.content,
          "metadata": doc.metadata,
          "score": hit.score,
        }
      )
    self._log("retrieve_knowledge", {"query": query, "hits": len(documents)})
    return {"query": query, "results": documents}

  def build_knowledge_graph(self) -> dict[str, Any]:
    docs = [asdict(x) for x in self.document_store.list_documents()]
    graph = self.knowledge_graph.build_knowledge_graph(docs)
    self._log("build_knowledge_graph", {"nodes": len(graph.get("nodes", [])), "edges": len(graph.get("edges", []))})
    return graph

  def update_knowledge(self, document_id: str, action: str, details: dict[str, Any] | None = None) -> dict[str, Any]:
    row = self.learning_engine.update_knowledge(document_id, action, details)
    self._log("update_knowledge", {"document_id": document_id, "action": action})
    return asdict(row)

  def cache_results(self) -> dict[str, Any]:
    # RetrievalEngine handles in-memory cache internally; expose simple cache stats.
    stats = {"cached_queries": "internal", "time": _utc_now_iso()}
    self._log("cache_results", stats)
    return stats

  def _log(self, event: str, payload: dict[str, Any]) -> None:
    self.log_path.parent.mkdir(parents=True, exist_ok=True)
    self.log_path.touch(exist_ok=True)
    with self.log_path.open("a", encoding="utf-8") as fp:
      fp.write(json.dumps({"time": _utc_now_iso(), "event": event, "payload": payload}, ensure_ascii=True) + "\n")


def main() -> int:
  root = Path(__file__).resolve().parents[2]
  engine = KnowledgeEngine(root)
  doc = engine.store_documents(
    title="VO3LK3R Knowledge Core",
    content="VO3LK3R uses modular engines for planning orchestration and recovery.",
    metadata={"source": "demo"},
  )
  _ = engine.retrieve_knowledge("planning recovery modular engines", limit=3)
  _ = engine.build_knowledge_graph()
  _ = engine.update_knowledge(doc["document_id"], "indexed", {"index": "vector"})
  print("ok")
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
