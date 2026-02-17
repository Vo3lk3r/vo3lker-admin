"""
Semantic Cache - Caching layer for AI evaluation results.

This module implements a persistent cache for SemanticQualityEvaluator results.
It maps unique query signatures (command + exit_code + output) to AI evaluation scores,
preventing redundant API calls for identical outputs.

Features:
- SHA256 content addressing
- JSON persistence
- Thread-safe (single writer pattern)
- Automatic saving on exit

Usage:
    from src.semantic_cache import SemanticCache

    cache = SemanticCache()
    key = cache.generate_key(command, exit_code, output)

    if result := cache.get(key):
        return result

    # ... call AI ...
    cache.put(key, result)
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


class SemanticCache:
    """
    Persistent cache for semantic evaluation results.

    Attributes:
        cache_path (Path): Path to the JSON cache file.
        max_entries (int): Maximum number of entries to retain (LRU-ish).
    """

    def __init__(
        self,
        cache_path: Path | None = None,
        max_entries: int = 5000,
        auto_save: bool = True,
        salt: str | None = None,
        ttl_seconds: int = 86400,  # Default 24 hours
    ):
        """
        Initialize the semantic cache.

        Args:
            cache_path: Custom path for cache file (default: .cache/semantic_cache.json)
            max_entries: Max entries to keep
            auto_save: Whether to register atexit handler
            salt: Optional salt for key generation (cache invalidation)
            ttl_seconds: Time-to-live for cache entries in seconds
        """
        if cache_path is None:
            # Default to repo_root/.cache/semantic_cache.json
            # Assuming this file is in src/, repo root is 1 level up
            repo_root = Path(__file__).resolve().parent.parent
            cache_path = repo_root / ".cache" / "semantic_cache.json"

        self.cache_path = cache_path
        self.max_entries = max_entries
        self.salt = salt or ""
        self.ttl_seconds = ttl_seconds
        self._cache: dict[str, dict[str, Any]] = {}
        self._modified = False

        # Metrics
        self.hits = 0
        self.misses = 0

        self._load()

        if auto_save:
            atexit.register(self.save)

    def _load(self) -> None:
        """Load cache from disk."""
        if not self.cache_path.exists():
            return

        try:
            content = self.cache_path.read_text(encoding="utf-8")
            data = json.loads(content)

            # Validation: ensure it's a dict
            if isinstance(data, dict):
                self._cache = data.get("entries", {})
                logger.info(f"Loaded {len(self._cache)} semantic cache entries")
            else:
                logger.warning("Invalid semantic cache format, starting fresh")

        except Exception as e:
            logger.warning(f"Failed to load semantic cache: {e}")
            # Don't crash on cache error, just start empty

    def save(self) -> None:
        """Save cache to disk if modified."""
        if not self._modified:
            return

        try:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)

            # Simple eviction if too large (remove oldest by insertion order in Python 3.7+)
            if len(self._cache) > self.max_entries:
                excess = len(self._cache) - self.max_entries
                # Create new dict with last max_entries
                # (This is a naive approach; a real LRU would update on access)
                keys = list(self._cache.keys())[excess:]
                self._cache = {k: self._cache[k] for k in keys}

            data = {"version": "1.0", "timestamp": int(time.time()), "entries": self._cache}

            self.cache_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
            self._modified = False
            # Logging in atexit is risky as stdout might be closed

        except Exception as e:
            logger.error(f"Failed to save semantic cache: {e}")

    def generate_key(self, command_type: str, exit_code: int, status: str, output_sample: str | None) -> str:
        """
        Generate a unique cache key for an evaluation inputs.

        Key = sha256(command_type | exit_code | status | output_sample | salt)
        """
        # Normalize inputs
        cmd = str(command_type).strip().lower()
        code = str(exit_code)
        stat = str(status).strip().lower()
        out = str(output_sample or "").strip()

        # Create stable signature
        payload = f"{cmd}|{code}|{stat}|{out}|{self.salt}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def generate_holographic_key(self, command: str, state_snapshot: dict[str, Any]) -> str:
        """
        PHASE 175: Holographic State Hashing.
        Generates a key that includes the system state to ensure context-aware caching.
        """
        import json

        state_str = json.dumps(state_snapshot, sort_keys=True)
        raw = f"{self.salt}:HOLOGRAPHIC:{command}:{state_str}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def get(self, key: str) -> dict[str, Any] | None:
        """Retrieve a cached result, checking for TTL."""
        result = self._cache.get(key)
        if result:
            # Check TTL
            cached_at = result.get("_cached_at", 0)
            if time.time() - cached_at <= self.ttl_seconds:
                self.hits += 1
                return result
            else:
                logger.info(f"PHASE 135: Semantic cache expired for key {key[:8]}...")
                del self._cache[key]
                self._modified = True

        self.misses += 1
        return None

    def put(self, key: str, result: dict[str, Any]) -> None:
        """Store a result in the cache."""
        # Add metadata
        stored_value = result.copy()
        stored_value["_cached_at"] = int(time.time())

        self._cache[key] = stored_value
        self._modified = True
