from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from api_connector import connect_api
from data_pipeline import DataPipeline
from knowledge_cache import KnowledgeCache
from knowledge_synthesizer import synthesize_knowledge
from web_collector import collect_web_data

BASE_DIR = Path(__file__).resolve().parent
LOG_PATH = BASE_DIR / "knowledge.log"


def _log(message: str) -> None:
  LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
  with LOG_PATH.open("a", encoding="utf-8") as handle:
    handle.write(f"{dt.datetime.now(dt.UTC).isoformat()} {message}\n")


class KnowledgeNetwork:
  def __init__(self, base_dir: Path) -> None:
    self.base_dir = base_dir
    self.pipeline = DataPipeline(base_dir)
    self.cache = KnowledgeCache(base_dir / "data" / "cache.json")

  def store_document(self, title: str, content: str, source: str = "manual") -> dict:
    doc = {
      "id": f"doc_{dt.datetime.now(dt.UTC).strftime('%Y%m%d_%H%M%S_%f')}",
      "title": title,
      "source": source,
      "content": content,
      "created_at": dt.datetime.now(dt.UTC).isoformat(),
    }
    stored = self.pipeline.ingest_document(doc)
    _log(f"stored document id={stored['id']} source={source}")
    return stored

  def collect_web(self, url: str) -> dict:
    doc = collect_web_data(url)
    self.pipeline.ingest_document(doc)
    _log(f"collected web url={url}")
    return doc

  def collect_api(self, url: str) -> dict:
    doc = connect_api(url)
    self.pipeline.ingest_document(doc)
    _log(f"collected api url={url}")
    return doc

  def index_data(self) -> dict:
    stats = self.pipeline.rebuild_indexes()
    _log(f"index rebuild docs={stats['documents']} nodes={stats['graph_nodes']}")
    return stats

  def vector_search(self, query: str, top_k: int = 5) -> list[dict]:
    results = self.pipeline.vector_store.search(query, top_k=top_k)
    _log(f"vector search query='{query}' top_k={top_k}")
    return results

  def synthesize(self, query: str, top_k: int = 5) -> dict:
    cached = self.cache.get(query)
    if cached:
      _log(f"cache hit query='{query}'")
      return {"cached": True, **cached}

    docs = self.pipeline.document_store.list_documents()
    matches = self.vector_search(query, top_k=top_k)
    synthesis = synthesize_knowledge(query, docs, matches)
    self.cache.put(query, synthesis)
    _log(f"synthesized query='{query}'")
    return {"cached": False, **synthesis}


def _build_parser() -> argparse.ArgumentParser:
  parser = argparse.ArgumentParser(description="VO3LK3R Knowledge Network")
  parser.add_argument("--demo", action="store_true", help="Run local demo workflow")
  parser.add_argument("--query", default="vo3lkr operations status", help="Synthesis query")
  return parser


def _run_demo(network: KnowledgeNetwork, query: str) -> dict:
  network.store_document(
    title="VO3LK3R Mission",
    content="VO3LK3R AI OS prioritizes reliability, traceability, and safe automation across operations modules.",
    source="seed",
  )
  network.store_document(
    title="Agent Factory Status",
    content="Agent factory now supports blueprint generation, code generation, deployment, and evolution pipeline.",
    source="seed",
  )
  index_stats = network.index_data()
  synthesis = network.synthesize(query)
  return {"index_stats": index_stats, "synthesis": synthesis}


def main() -> None:
  args = _build_parser().parse_args()
  network = KnowledgeNetwork(BASE_DIR)
  if args.demo:
    result = _run_demo(network, args.query)
    print(json.dumps(result, indent=2))
    return
  print("Knowledge network ready. Use KnowledgeNetwork class for operations.")


if __name__ == "__main__":
  main()
