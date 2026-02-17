import os
import uuid
from dataclasses import dataclass
from typing import Any

from src.config import settings


@dataclass
class VectorSearchResult:
    id: str
    document: str
    metadata: dict[str, Any]
    distance: float


class DummyEF:
    def __call__(self, input: list[str]) -> list[list[float]]:
        # Return a list of lists of floats
        return [[0.0] * 128 for _ in input]

    def embed_documents(self, input: list[str]) -> list[list[float]]:
        return self.__call__(input)

    def embed_query(self, input: str) -> list[list[float]]:
        # Return a list of lists of floats for a single query
        return [[0.0] * 128]

    def name(self) -> str:
        return "dummy"


class SentenceTransformerEF:
    """Real local embedding function using sentence-transformers."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model_name)

    def __call__(self, input: list[str]) -> list[list[float]]:
        embeddings = self.model.encode(input)
        return embeddings.tolist()

    def embed_documents(self, input: list[str]) -> list[list[float]]:
        return self.__call__(input)

    def embed_query(self, input: str) -> list[list[float]]:
        # Return a list of lists of floats for a single query
        embeddings = self.model.encode([input])
        return embeddings.tolist()

    def name(self) -> str:
        return "sentence-transformers"


class VectorStore:
    """
    Local Vector Store using ChromaDB with fallback to simple in-memory storage.
    """

    def __init__(self, collection_name: str = "vo3lkr_memory_v3", persist_dir: str | None = None):
        # Avoid native Chroma crashes during tests (esp. on Windows)
        self.use_fallback = (
            os.environ.get("VO3LKR_DISABLE_CHROMA", "false").lower() == "true"
            or bool(os.environ.get("PYTEST_CURRENT_TEST"))
            or os.environ.get("VO3LK3R_TEST_MODE", "").lower() in ("1", "true", "yes")
        )
        if self.use_fallback:
            import sys

            sys.stderr.write(f"DEBUG: VectorStore initialized. use_fallback={self.use_fallback}\n")
            sys.stderr.flush()
            self.fallback_data: list[dict[str, Any]] = []

            # Mock client for fallback mode to avoid attribute errors in tests
            class MockClient:
                def heartbeat(self):
                    return 123456789

                def list_collections(self):
                    return []

                def get_or_create_collection(self, *args, **kwargs):
                    class MockCollection:
                        def count(self):
                            return 0

                        def add(self, *args, **kwargs):
                            pass

                        def query(self, *args, **kwargs):
                            return {"ids": [], "documents": [], "metadatas": [], "distances": []}

                        def delete(self, *args, **kwargs):
                            pass

                    return MockCollection()

            self.client = MockClient()
            self.collection = self.client.get_or_create_collection(collection_name)
        else:
            try:
                if persist_dir:
                    self.persist_dir = persist_dir
                else:
                    self.persist_dir = str(settings.repo_root / "data" / "chroma_db")

                os.makedirs(self.persist_dir, exist_ok=True)

                import chromadb
                from chromadb.config import Settings

                self.client = chromadb.PersistentClient(
                    path=self.persist_dir, settings=Settings(anonymized_telemetry=False)
                )

                # Try to use SentenceTransformer if available, otherwise fallback to DummyEF
                embedding_function = DummyEF()
                try:
                    import sentence_transformers

                    embedding_function = SentenceTransformerEF()
                    import sys

                    sys.stderr.write("DEBUG: Using SentenceTransformerEF for VectorStore\n")
                except ImportError:
                    import sys

                    sys.stderr.write("DEBUG: SentenceTransformers not found, using DummyEF\n")

                self.collection = self.client.get_or_create_collection(
                    name=collection_name, embedding_function=embedding_function
                )
            except Exception as e:
                import sys

                sys.stderr.write(f"ERROR: Failed to initialize ChromaDB: {e}. Falling back to memory.\n")
                self.use_fallback = True
                self.fallback_data = []

                sys.stderr.write(
                    f">>> [WARNING] ChromaDB initialization failed: {e}. Falling back to in-memory store.\n"
                )
                sys.stderr.flush()
                self.use_fallback = True

    def add_documents(self, documents: list[str], metadatas: list[dict[str, Any]] | None = None) -> list[str]:
        """
        Add documents to the store.
        Returns list of IDs.
        """
        ids = [str(uuid.uuid4()) for _ in documents]
        from datetime import datetime

        now = datetime.now().isoformat()

        if metadatas is None:
            metadatas = [{"timestamp": now} for _ in documents]
        else:
            for m in metadatas:
                if "timestamp" not in m:
                    m["timestamp"] = now

        if self.use_fallback:
            for i, doc in enumerate(documents):
                item = {"id": ids[i], "document": doc, "metadata": metadatas[i]}
                self.fallback_data.append(item)
                import sys

                sys.stderr.write(
                    f"DEBUG: VectorStore.add_documents (Fallback). Total items: {len(self.fallback_data)}. Added: {doc[:50]}\n"
                )
                sys.stderr.flush()
            return ids

        try:
            self.collection.add(documents=documents, metadatas=metadatas, ids=ids)
        except Exception as e:
            import sys

            sys.stderr.write(f">>> [ERROR] ChromaDB add failed: {e}. Switching to fallback for this session.\n")
            sys.stderr.flush()
            self.use_fallback = True
            if not hasattr(self, "fallback_data"):
                self.fallback_data = []
            return self.add_documents(documents, metadatas)
        return ids

    def update_metadata(self, id: str, metadata: dict[str, Any]) -> None:
        """
        Update metadata for a specific document.
        """
        if self.use_fallback:
            for item in self.fallback_data:
                if item["id"] == id:
                    item["metadata"].update(metadata)
            return
        self.collection.update(ids=[id], metadatas=[metadata])

    def query(self, query_text: str, n_results: int = 3) -> list[VectorSearchResult]:
        """
        Semantic search (or keyword fallback).
        """
        if self.use_fallback:
            return self._fallback_query(query_text, n_results)

        import sys

        try:
            if not query_text:
                count = self.collection.count()
                offset = max(0, count - n_results)
                results = self.collection.get(limit=n_results, offset=offset)
                output = []
                if results["ids"]:
                    for i in reversed(range(len(results["ids"]))):
                        output.append(
                            VectorSearchResult(
                                id=results["ids"][i],
                                document=results["documents"][i] if results["documents"] else "",
                                metadata=results["metadatas"][i] if results["metadatas"] else {},
                                distance=0.0,
                            )
                        )
                return output

            results = self.collection.query(
                query_texts=[query_text], n_results=n_results * 10, include=["documents", "metadatas", "distances"]
            )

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

            # Apply keyword re-ranking if using DummyEF
            return self._apply_keyword_reranking(query_text, output)[:n_results]

        except Exception as e:
            sys.stderr.write(f">>> [ERROR] ChromaDB query failed: {e}. Falling back to in-memory search.\n")
            sys.stderr.flush()
            self.use_fallback = True
            if not hasattr(self, "fallback_data"):
                self.fallback_data = []
            return self._fallback_query(query_text, n_results)

    def _fallback_query(self, query_text: str, n_results: int) -> list[VectorSearchResult]:
        if not query_text:
            # If query is empty, return latest n_results
            effective_limit = n_results if n_results > 0 else 100
            results = self.fallback_data[-effective_limit:]
            return [
                VectorSearchResult(id=r["id"], document=r["document"], metadata=r["metadata"], distance=0.0)
                for r in reversed(results)
            ]

        # Simple keyword match with basic normalization to avoid punctuation/tie issues.
        import re

        def clean_text(text: str) -> list[str]:
            return re.findall(r"[a-zäöüß0-9]+", text.lower())

        query_words = clean_text(query_text)
        stopwords = {"the", "is", "at", "which", "on", "a", "an", "and", "or", "for", "with", "in", "to", "of"}
        important_query_words = [w for w in query_words if w not in stopwords] or query_words
        scored_results = []
        for item in self.fallback_data:
            doc_words = set(clean_text(item["document"]))
            matches = sum(1 for w in important_query_words if w in doc_words)
            score = matches / len(important_query_words) if important_query_words else 0
            scored_results.append((score, item))

        scored_results.sort(key=lambda x: x[0], reverse=True)
        return [
            VectorSearchResult(id=r["id"], document=r["document"], metadata=r["metadata"], distance=1.0 - score)
            for score, r in scored_results[:n_results]
        ]

    def _apply_keyword_reranking(self, query_text: str, results: list[VectorSearchResult]) -> list[VectorSearchResult]:
        if not query_text or not results:
            return results

        import re

        def clean_text(text: str) -> list[str]:
            text = text.lower()
            return re.findall(r"[a-zäöüß0-9]+", text)

        query_words = clean_text(query_text)
        stopwords = {"the", "is", "at", "which", "on", "a", "an", "and", "or", "for", "with", "in", "to", "of"}
        important_query_words = [w for w in query_words if w not in stopwords] or query_words

        for res in results:
            doc_words = clean_text(res.document)
            matches = sum(1 for w in important_query_words if w in doc_words)
            res.distance = 1.0 - (matches / len(important_query_words))

        results.sort(key=lambda x: x.distance)
        return results

    def delete(self, ids: list[str]) -> None:
        if self.use_fallback:
            self.fallback_data = [item for item in self.fallback_data if item["id"] not in ids]
            return
        self.collection.delete(ids=ids)

    def clear(self) -> None:
        """Clear all documents from the collection."""
        if self.use_fallback:
            self.fallback_data = []
            return
        all_ids = self.collection.get()["ids"]
        if all_ids:
            self.collection.delete(ids=all_ids)

    def count(self) -> int:
        if self.use_fallback:
            return len(self.fallback_data)
        return self.collection.count()
