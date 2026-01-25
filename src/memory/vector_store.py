import os
import uuid
from contextlib import suppress
from dataclasses import dataclass
from typing import Any

import chromadb

from src.config import settings


@dataclass
class VectorSearchResult:
    id: str
    document: str
    metadata: dict[str, Any]
    distance: float


class VectorStore:
    """
    Local Vector Store using ChromaDB.
    """

    def __init__(self, collection_name: str = "vo3lkr_memory", persist_dir: str | None = None):
        if persist_dir:
            self.persist_dir = persist_dir
        else:
            self.persist_dir = str(settings.repo_root / "data" / "chroma_db")

        os.makedirs(self.persist_dir, exist_ok=True)

        self.client = chromadb.PersistentClient(path=self.persist_dir)

        # Use default embedding function for now (SentenceTransformer)
        # In prod, we might want OpenAIEmbeddingFunction if we have the key
        self.collection = self.client.get_or_create_collection(name=collection_name)

    def add_documents(self, documents: list[str], metadatas: list[dict[str, Any]] | None = None) -> list[str]:
        """
        Add documents to the store.
        Returns list of IDs.
        """
        ids = [str(uuid.uuid4()) for _ in documents]

        # Ensure metadatas is a list if provided
        if metadatas is None:
            metadatas = [{"timestamp": "unknown"} for _ in documents]

        self.collection.add(documents=documents, metadatas=metadatas, ids=ids)
        return ids

    def query(self, query_text: str, n_results: int = 3) -> list[VectorSearchResult]:
        """
        Semantic search.
        """
        results = self.collection.query(query_texts=[query_text], n_results=n_results)

        # Parse Chroma result structure
        # results is a dict of lists of lists (batch format)
        output = []
        if results["ids"] and results["ids"][0]:
            count = len(results["ids"][0])
            for i in range(count):
                output.append(
                    VectorSearchResult(
                        id=results["ids"][0][i],
                        document=results["documents"][0][i] if results["documents"] else "",
                        metadata=results["metadatas"][0][i] if results["metadatas"] else {},
                        distance=results["distances"][0][i] if results["distances"] else 0.0,
                    )
                )

        return output

    def delete(self, ids: list[str]) -> None:
        self.collection.delete(ids=ids)

    def clear(self) -> None:
        """Clear all documents from the collection."""
        all_ids = self.collection.get()["ids"]
        if all_ids:
            self.collection.delete(ids=all_ids)

    def count(self) -> int:
        return self.collection.count()


class VectorMemory:
    def __init__(self, collection_name: str = "vo3lkr_memory", use_ephemeral: bool = False):
        self.collection_name = collection_name
        if use_ephemeral:
            self.client = chromadb.EphemeralClient()
        else:
            persist_dir = str(settings.memory_path)
            os.makedirs(persist_dir, exist_ok=True)
            self.client = chromadb.PersistentClient(path=persist_dir)
        self.collection = self.client.get_or_create_collection(name=self.collection_name)

    def add(self, content: str, metadata: dict[str, Any] | None = None) -> str:
        id_ = str(uuid.uuid4())
        self.collection.add(documents=[content], metadatas=[metadata] if metadata else None, ids=[id_])
        return id_

    def search(self, query: str, limit: int = 5, min_score: float = 0.0):
        results = self.collection.query(query_texts=[query], n_results=limit)
        out = []
        if results.get("ids") and results["ids"][0]:
            docs = results.get("documents", [[]])[0]
            metas = results.get("metadatas", [[]])[0]
            dists = results.get("distances", [[]])[0] if "distances" in results else [0.0] * len(docs)
            for i in range(len(results["ids"][0])):
                score = 1.0 - float(dists[i] or 0.0)
                if score < min_score:
                    continue
                out.append(
                    type(
                        "Result",
                        (),
                        {
                            "content": docs[i] if i < len(docs) else "",
                            "metadata": metas[i] if i < len(metas) else {},
                            "score": score,
                        },
                    )
                )
        return out

    def clear(self) -> None:
        with suppress(Exception):
            self.client.delete_collection(self.collection_name)
        self.collection = self.client.get_or_create_collection(name=self.collection_name)
