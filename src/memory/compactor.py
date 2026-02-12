import asyncio

import structlog

from src.memory.compressor import get_memory_compressor
from src.memory.manager import get_memory_manager

logger = structlog.get_logger(__name__)


class MemoryCompactor:
    """
    Holographic Memory Compression Logic.
    Summarizes redundant memories and optimizes vector density.
    """

    def __init__(self, threshold: int = 10000):
        try:
            normalized_threshold = int(threshold)
        except Exception:
            normalized_threshold = 10000
        self.threshold = max(1, normalized_threshold)
        self.is_running = False
        self._lock = asyncio.Lock()
        self._memory = None
        self._compressor = None

    def _get_memory(self):
        if self._memory is None:
            self._memory = get_memory_manager()
        return self._memory

    def _get_compressor(self):
        if self._compressor is None:
            self._compressor = get_memory_compressor()
        return self._compressor

    def _get_current_count(self) -> int:
        """
        Reads current memory count from storage.
        """
        try:
            memory = self._get_memory()
            # MemoryManager uses VectorStore which has count()
            if hasattr(memory, "vector_store"):
                return memory.vector_store.count()
            # For federated manager, we might need a different approach,
            # but usually it has a local_manager.
            if hasattr(memory, "local_manager") and hasattr(memory.local_manager, "vector_store"):
                return memory.local_manager.vector_store.count()
            return 0
        except Exception as e:
            logger.error("failed_to_get_memory_count", error=str(e))
            return 0

    async def check_and_compact(self):
        """
        Monitors memory size and triggers compaction if threshold is exceeded.
        """
        try:
            current_count = self._get_current_count()
        except Exception as e:
            logger.warning("memory_count_probe_failed", error=str(e))
            return

        if current_count > self.threshold and not self.is_running:
            await self.run_compaction()

    async def run_compaction(self):
        """
        Performs the holographic compression (summarization and deduplication).
        """
        if self.is_running:
            return
        async with self._lock:
            if self.is_running:
                return
            self.is_running = True
            logger.info("memory_compaction_started", threshold=self.threshold)

            try:
                compressor = self._get_compressor()
                # Run cross-topic compression
                await compressor.compress_memory(query="", threshold=0.85)

                logger.info("memory_compaction_completed")
            except Exception as e:
                logger.error("memory_compaction_failed", error=str(e))
            finally:
                self.is_running = False


# Global instance
compactor = MemoryCompactor()
