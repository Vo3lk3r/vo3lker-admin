import os
import uuid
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

    def __init__(self, collection_name: str = "vo3lkr_memory"):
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

    def count(self) -> int:
        return self.collection.count()
