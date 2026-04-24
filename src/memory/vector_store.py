"""
Vector store implementation using ChromaDB.
"""

import hashlib
import uuid
from typing import Any

import chromadb
import structlog
from chromadb.utils import embedding_functions

from .base import MemoryInterface, MemoryItem

logger = structlog.get_logger()


class _OfflineHashEmbeddingFunction:
    """
    Simple offline embedding function that uses word-frequency hashing.

    Does not require any external downloads or network access. Suitable as a
    last-resort fallback when sentence_transformers and the ChromaDB default
    embedding function are unavailable or fail.
    """

    DIMENSION = 128

    def name(self) -> str:
        return "offline_hash"

    def __call__(self, input: list[str]) -> list[list[float]]:  # noqa: A002
        result = []
        for text in input:
            vec = [0.0] * self.DIMENSION
            words = (text or "").lower().split()
            for word in words:
                idx = int(hashlib.md5(word.encode()).hexdigest(), 16) % self.DIMENSION
                vec[idx] += 1.0
            norm = sum(v * v for v in vec) ** 0.5
            if norm > 0:
                vec = [v / norm for v in vec]
            result.append(vec)
        return result

    def embed_query(self, input: list[str]) -> list[list[float]]:  # noqa: A002
        return self.__call__(input)


class VectorMemory(MemoryInterface):
    """
    Persistent memory using ChromaDB for vector storage.
    """

    def __init__(
        self, collection_name: str = "vo3lkr_memory", persist_path: str = "./.chroma_db", use_ephemeral: bool = False
    ):
        """
        Initialize the vector memory.

        Args:
            collection_name: Name of the collection to use.
            persist_path: Directory to store the database.
            use_ephemeral: Force use of in-memory database (for testing).
        """
        self.collection_name = collection_name
        self.persist_path = persist_path

        # Initialize Client
        if use_ephemeral:
            self.client = chromadb.EphemeralClient()
        else:
            try:
                self.client = chromadb.PersistentClient(path=persist_path)
            except Exception as e:
                logger.warning("failed_to_init_chromadb_persistent", error=str(e))
                logger.info("falling_back_to_ephemeral_client")
                self.client = chromadb.EphemeralClient()

        # Initialize Embedding Function (using default sentence-transformers)
        # Note: This downloads the model on first run.
        try:
            self.embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
        except (ValueError, ImportError) as e:
            logger.warning("sentence_transformers_unavailable", error=str(e))
            logger.info("falling_back_to_default_embedding_function")
            try:
                default_ef = embedding_functions.DefaultEmbeddingFunction()
                # Verify it works offline with a probe call before accepting it
                default_ef(["probe"])
                self.embedding_fn = default_ef
            except Exception as fallback_e:
                logger.warning("default_embedding_function_unavailable", error=str(fallback_e))
                logger.info("falling_back_to_offline_hash_embedding_function")
                self.embedding_fn = _OfflineHashEmbeddingFunction()
        except Exception as e:
            logger.error("failed_to_load_embedding_model", error=str(e))
            raise

        # Get or Create Collection
        self.collection = self.client.get_or_create_collection(
            name=collection_name, embedding_function=self.embedding_fn, metadata={"hnsw:space": "cosine"}
        )

        logger.info("vector_memory_initialized", collection=collection_name, path=persist_path)

    def add(self, content: str, metadata: dict[str, Any] | None = None) -> str:
        """Add content to vector store."""
        doc_id = str(uuid.uuid4())
        meta = metadata or {}

        # Chroma requires non-empty metadata dicts or None?
        # Actually it handles empty dicts fine usually, but let's ensure it's safe.
        if not meta:
            meta = {"timestamp": "unknown"}

        try:
            self.collection.add(documents=[content], metadatas=[meta], ids=[doc_id])
            logger.debug("memory_added", id=doc_id)
            return doc_id
        except Exception as e:
            logger.error("failed_to_add_memory", error=str(e))
            raise

    def search(self, query: str, limit: int = 5, min_score: float = 0.0) -> list[MemoryItem]:
        """Search vector store."""
        try:
            results = self.collection.query(query_texts=[query], n_results=limit)

            items = []
            if results["documents"]:
                # results structure is list of lists (for batch queries)
                docs = results["documents"][0]
                metas = results["metadatas"][0]
                distances = results["distances"][0] if results["distances"] else [0.0] * len(docs)

                for i in range(len(docs)):
                    # Chroma returns distance. Convert to similarity score (approximate).
                    # Cosine distance: 0 is identical, 2 is opposite.
                    # Score = 1 - (distance / 2) roughly, or just use distance.
                    # For simplicity, we pass raw distance as score inverse or just 1-dist.
                    dist = distances[i]
                    score = 1.0 - dist  # Simple linear conversion, not mathematically perfect but usable.

                    if score >= min_score:
                        items.append(MemoryItem(content=docs[i], metadata=metas[i], score=score))

            return items

        except Exception as e:
            logger.error("failed_to_search_memory", error=str(e))
            return []

    def clear(self) -> None:
        """Delete and recreate collection."""
        try:
            self.client.delete_collection(self.collection_name)
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name, embedding_function=self.embedding_fn
            )
            logger.info("memory_cleared")
        except Exception as e:
            logger.error("failed_to_clear_memory", error=str(e))
