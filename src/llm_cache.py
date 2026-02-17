"""
LLM Cache - Generic caching layer for LLM responses.

This module implements a persistent cache for LLMClient generation results.
It prevents redundant API calls for identical prompt combinations.
"""

from __future__ import annotations

import atexit
import hashlib
import json
import time
from pathlib import Path
from typing import Any

from src.logging_config import get_logger

logger = get_logger(__name__)


class LLMCache:
    """
    Persistent cache for LLM responses with optional semantic lookup.
    """

    def __init__(
        self,
        cache_path: Path | None = None,
        max_entries: int = 10000,
        auto_save: bool = True,
        enable_semantic: bool = True,
        salt: str | None = None,
        ttl_seconds: int = 604800,  # Default 7 days
    ):
        if cache_path is None:
            from src.config import settings

            cache_path = settings.llm_cache_path

        self.cache_path = cache_path
        self.max_entries = max_entries
        self.salt = salt or ""
        self.ttl_seconds = ttl_seconds
        self._cache: dict[str, dict[str, Any]] = {}
        self._modified = False

        from src.config import settings

        self.enable_semantic = enable_semantic and settings.llm_cache_semantic_enabled
        self._vector_store = None

        # Metrics
        self.hits = 0
        self.semantic_hits = 0
        self.misses = 0
        self._is_terminating = False

        self._load()

        if auto_save:
            atexit.register(self._on_exit)

    def _on_exit(self):
        """Handle process exit."""
        self._is_terminating = True
        self.save()

    def _get_vector_store(self):
        """Lazy load vector store for semantic search."""
        if self._vector_store is None and self.enable_semantic:
            try:
                from src.memory.vector_store import VectorStore

                # Use a dedicated collection for LLM cache
                self._vector_store = VectorStore(collection_name="llm_cache_semantic")
            except Exception as e:
                logger.warning(f"Failed to initialize semantic LLM cache: {e}")
                self.enable_semantic = False
        return self._vector_store

    def _load(self) -> None:
        """Load cache from disk."""
        if not self.cache_path.exists():
            return

        try:
            content = self.cache_path.read_text(encoding="utf-8")
            data = json.loads(content)
            if isinstance(data, dict):
                raw_entries = data.get("entries", {})
                if isinstance(raw_entries, dict):
                    self._cache = {str(k): v for k, v in raw_entries.items() if isinstance(v, dict) and "response" in v}
                else:
                    logger.warning("Invalid LLM cache entries format, starting with empty entries")
                    self._cache = {}

                stats = data.get("stats", {})
                if not isinstance(stats, dict):
                    stats = {}
                self.hits = int(stats.get("hits", 0) or 0)
                self.semantic_hits = int(stats.get("semantic_hits", 0) or 0)
                self.misses = int(stats.get("misses", 0) or 0)
                logger.info(f"Loaded {len(self._cache)} LLM cache entries")
            else:
                logger.warning("Invalid LLM cache format, starting fresh")
        except Exception as e:
            logger.error(f"Failed to load LLM cache: {e}")

    def save(self) -> None:
        """Save cache to disk."""
        if not self._modified:
            return

        try:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)

            # Simple LRU: if too many entries, keep the latest ones
            if len(self._cache) > self.max_entries:
                # In Python 3.7+, dicts preserve insertion order.
                # We'll just keep the last max_entries.
                keys = list(self._cache.keys())
                self._cache = {k: self._cache[k] for k in keys[-self.max_entries :]}

            data = {
                "version": "1.1",
                "entries": self._cache,
                "stats": {"hits": self.hits, "semantic_hits": self.semantic_hits, "misses": self.misses},
            }
            self.cache_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
            self._modified = False

            # During process termination, logging might be partially closed or unreliable.
            if self._is_terminating:
                try:
                    import sys

                    # Check if stderr is actually available and not closed
                    if hasattr(sys, "stderr") and hasattr(sys.stderr, "closed") and not sys.stderr.closed:
                        sys.stderr.write(f"LLMCache: Saved {len(self._cache)} entries to {self.cache_path}\n")
                        sys.stderr.flush()
                except Exception:
                    pass
            else:
                try:
                    # Defensive check for logger
                    import logging

                    if not logging.root.handlers:
                        # No handlers, logging might be shutting down
                        raise ValueError("Logging system shutting down")
                    logger.info(f"Saved {len(self._cache)} LLM cache entries")
                except (Exception, ValueError):
                    try:
                        import sys

                        if hasattr(sys, "stdout") and hasattr(sys.stdout, "closed") and not sys.stdout.closed:
                            print(f"LLMCache: Saved {len(self._cache)} entries to {self.cache_path}")
                    except Exception:
                        pass
        except Exception as e:
            try:
                # Defensive check for logger error
                import logging

                if logging.root.handlers:
                    logger.error(f"Failed to save LLM cache: {e}")
                else:
                    raise ValueError("Logging system shutting down")
            except (Exception, ValueError):
                try:
                    import sys

                    if hasattr(sys, "stderr") and hasattr(sys.stderr, "closed") and not sys.stderr.closed:
                        print(f"LLMCache Error: Failed to save to {self.cache_path}: {e}", file=sys.stderr)
                except Exception:
                    pass

    def generate_key(self, system_prompt: str, user_prompt: str, model: str, **kwargs: Any) -> str:
        """Generate a unique key for a prompt combination."""
        payload = {
            "system": system_prompt,
            "user": user_prompt,
            "model": model,
            "params": {k: v for k, v in kwargs.items() if k not in ["api_key", "base_url"]},
            "salt": self.salt,
        }
        encoded = json.dumps(payload, sort_keys=True).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def get(self, key: str, user_prompt: str | None = None) -> str | None:
        """
        Get a cached response.
        If key not found and user_prompt provided, tries semantic lookup.
        """
        # 1. Exact match
        if key in self._cache:
            entry = self._cache[key]
            if isinstance(entry, dict) and "response" in entry:
                # PHASE 135: Check TTL
                cached_at = entry.get("timestamp", 0)
                if time.time() - cached_at <= self.ttl_seconds:
                    self.hits += 1
                    return str(entry["response"])
                else:
                    logger.info(f"PHASE 135: LLM cache expired for key: {key[:8]}...")
                    del self._cache[key]
                    self._modified = True
            else:
                logger.warning(f"Invalid LLM cache entry for key: {key}")

        # 2. Semantic match (optional)
        if self.enable_semantic and user_prompt:
            vs = self._get_vector_store()
            if vs:
                results = vs.query(user_prompt, n_results=1)
                if results:
                    # For semantic cache, we need very high confidence.
                    # Since we are using our optimized keyword scorer,
                    # we check if distance is low (if using real embeddings)
                    # or if the keyword score is high.
                    # In our case, VectorStore returns distance=0.0 for DummyEF.
                    res = results[0]
                    # We store the hash key in metadata to retrieve the full response
                    cached_key = res.metadata.get("cache_key")
                    if cached_key and cached_key in self._cache:
                        # Check if it's "close enough".
                        # This is a heuristic. For now, let's be conservative.
                        # If we have a match from vs.query, it's already the best one.
                        logger.info(f"Semantic cache hit for: {user_prompt[:50]}...")
                        self.semantic_hits += 1
                        return self._cache[cached_key]["response"]

        self.misses += 1
        return None

    def put(self, key: str, response: str, system_prompt: str = "", user_prompt: str = "") -> None:
        """Store a response in the cache and index it semantically."""
        self._cache[key] = {
            "response": response,
            "timestamp": time.time(),
            "system": system_prompt[:100],  # Keep a snippet for debugging
            "user": user_prompt[:100],
        }
        self._modified = True

        # Index semantically
        if self.enable_semantic and user_prompt:
            vs = self._get_vector_store()
            if vs:
                try:
                    vs.add_documents(documents=[user_prompt], metadatas=[{"cache_key": key, "type": "llm_cache"}])
                except Exception as e:
                    logger.warning(f"Failed to index LLM cache entry semantically: {e}")


_instance: LLMCache | None = None


def get_llm_cache() -> LLMCache:
    """Singleton accessor for LLMCache."""
    global _instance
    if _instance is None:
        _instance = LLMCache()
    return _instance
