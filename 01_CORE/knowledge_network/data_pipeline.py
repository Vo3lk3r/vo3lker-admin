from __future__ import annotations

import datetime as dt
from pathlib import Path

from data_index import DataIndex
from document_store import DocumentStore
from knowledge_graph import KnowledgeGraph
from vector_store import VectorStore


class DataPipeline:
  def __init__(self, base_dir: Path) -> None:
    data_dir = base_dir / "data"
    self.document_store = DocumentStore(data_dir / "documents.json")
    self.vector_store = VectorStore(data_dir / "vectors.json")
    self.graph = KnowledgeGraph(data_dir / "graph.json")
    self.index = DataIndex(data_dir / "index.json")

  def ingest_document(self, doc: dict) -> dict:
    if "id" not in doc:
      stamp = dt.datetime.now(dt.UTC).strftime("%Y%m%d%H%M%S")
      doc["id"] = f"doc_{stamp}"
    if "source" not in doc:
      doc["source"] = "manual"
    self.document_store.add_document(doc)
    self.vector_store.upsert(doc["id"], doc.get("content", ""), {"source": doc.get("source", "unknown")})
    return doc

  def rebuild_indexes(self) -> dict:
    docs = self.document_store.list_documents()
    index = self.index.build(docs)
    graph = self.graph.build_from_documents(docs)
    return {"documents": len(docs), "index_sources": len(index), "graph_nodes": len(graph["nodes"]), "graph_edges": len(graph["edges"])}
