from abc import ABC, abstractmethod
from typing import Any

import structlog

logger = structlog.get_logger(__name__)


class VectorStoreProvider(ABC):
    @abstractmethod
    async def add_documents(self, documents: list[str], metadatas: list[dict[str, Any]], ids: list[str]):
        pass

    @abstractmethod
    async def query(self, query_text: str, n_results: int = 5) -> dict[str, Any]:
        pass


class ChromaProvider(VectorStoreProvider):
    def __init__(self, collection_name: str = "vo3lkr_main"):
        import chromadb

        self.client = chromadb.PersistentClient(path="./logs/data/chroma")
        self.collection = self.client.get_or_create_collection(name=collection_name)
        logger.info("chroma_provider_initialized")

    async def add_documents(self, documents: list[str], metadatas: list[dict[str, Any]], ids: list[str]):
        self.collection.add(documents=documents, metadatas=metadatas, ids=ids)

    async def query(self, query_text: str, n_results: int = 5) -> dict[str, Any]:
        return self.collection.query(query_texts=[query_text], n_results=n_results)


class PineconeProvider(VectorStoreProvider):
    def __init__(self, api_key: str, environment: str, index_name: str):
        from pinecone import Pinecone

        self.pc = Pinecone(api_key=api_key)
        self.index = self.pc.Index(index_name)
        logger.info("pinecone_provider_initialized", index=index_name)

    async def add_documents(self, documents: list[str], metadatas: list[dict[str, Any]], ids: list[str]):
        # Implementation depends on embedding model integration
        pass

    async def query(self, query_text: str, n_results: int = 5) -> dict[str, Any]:
        # Implementation depends on embedding model integration
        pass


class HybridVectorManager:
    """
    Manages multiple vector stores with automatic fallback and hybrid sync.
    """

    def __init__(self):
        self.providers: list[VectorStoreProvider] = []
        self._init_providers()

    def _init_providers(self):
        # Always add local Chroma
        try:
            self.providers.append(ChromaProvider())
        except Exception as e:
            logger.error("failed_to_init_chroma", error=str(e))

        # Add Pinecone if API Key exists (Cloud Fallback)
        import os

        pinecone_key = os.getenv("PINECONE_API_KEY")
        if pinecone_key:
            try:
                self.providers.append(
                    PineconeProvider(
                        api_key=pinecone_key,
                        environment=os.getenv("PINECONE_ENV", "us-east-1"),
                        index_name=os.getenv("PINECONE_INDEX", "vo3lkr-main"),
                    )
                )
            except Exception as e:
                logger.error("failed_to_init_pinecone", error=str(e))

    async def add_to_all(self, documents: list[str], metadatas: list[dict[str, Any]], ids: list[str]):
        if not documents:
            return
        if not (len(documents) == len(metadatas) == len(ids)):
            logger.error(
                "vector_input_mismatch",
                documents=len(documents),
                metadatas=len(metadatas),
                ids=len(ids),
            )
            return
        for provider in self.providers:
            try:
                await provider.add_documents(documents, metadatas, ids)
            except Exception as e:
                logger.error("provider_sync_error", provider=type(provider).__name__, error=str(e))

    async def smart_query(self, query_text: str, n_results: int = 5) -> dict[str, Any]:
        """
        Queries the first available provider (Fallback logic).
        """
        if not isinstance(query_text, str) or not query_text.strip():
            return {"error": "Empty query text"}

        for provider in self.providers:
            try:
                result = await provider.query(query_text, n_results)
                if result is None:
                    raise ValueError("empty_query_result")
                if not isinstance(result, dict):
                    result = {"result": result}
                logger.info("query_success", provider=type(provider).__name__)
                return result
            except Exception as e:
                logger.warning("provider_query_failed", provider=type(provider).__name__, error=str(e))

        return {"error": "No vector providers available"}


# Global instance
vector_mesh = HybridVectorManager()
