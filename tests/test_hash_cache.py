"""
Tests for SHA256 hash caching system.

Test coverage:
- Cache hit/miss behavior
- mtime/size invalidation
- LRU eviction
- Persistence (load/save)
- Concurrent access patterns
"""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

import pytest

from src.hash_cache import CachedHasher, CacheKey


@pytest.fixture
def temp_file(tmp_path: Path) -> Path:
    """Create temporary test file."""
    f = tmp_path / "test.txt"
    f.write_text("Hello, World!", encoding="utf-8")
    return f


@pytest.fixture
def temp_cache_path(tmp_path: Path) -> Path:
    """Temporary cache file path."""
    return tmp_path / "test_cache.json"


def test_cache_key_from_path(temp_file: Path):
    """Test CacheKey creation from file stats."""
    key = CacheKey.from_path(temp_file)

    assert key.path == str(temp_file.resolve())
    assert key.size == temp_file.stat().st_size
    assert key.mtime_ns == temp_file.stat().st_mtime_ns


def test_cache_key_serialization(temp_file: Path):
    """Test CacheKey to_dict/from_dict roundtrip."""
    key1 = CacheKey.from_path(temp_file)
    d = key1.to_dict()
    key2 = CacheKey.from_dict(d)

    assert key1.path == key2.path
    assert key1.mtime_ns == key2.mtime_ns
    assert key1.size == key2.size


def test_basic_caching(temp_file: Path, temp_cache_path: Path):
    """Test cache hit on repeated hash."""
    hasher = CachedHasher(cache_path=temp_cache_path, auto_save=False)

    # First call - cache miss
    sha1 = hasher.sha256_file(temp_file)
    assert sha1  # Non-empty
    assert hasher.stats()["misses"] == 1
    assert hasher.stats()["hits"] == 0

    # Second call - cache hit
    sha2 = hasher.sha256_file(temp_file)
    assert sha2 == sha1
    assert hasher.stats()["misses"] == 1
    assert hasher.stats()["hits"] == 1


def test_mtime_invalidation(temp_file: Path, temp_cache_path: Path):
    """Test cache invalidation when mtime changes."""
    hasher = CachedHasher(cache_path=temp_cache_path, auto_save=False)

    # Initial hash
    sha1 = hasher.sha256_file(temp_file)
    assert hasher.stats()["hits"] == 0

    # Modify file (change mtime + content)
    time.sleep(0.01)  # Ensure mtime changes
    temp_file.write_text("Modified content", encoding="utf-8")

    # Hash again - cache miss due to mtime change
    sha2 = hasher.sha256_file(temp_file)
    assert sha2 != sha1  # Different content
    assert hasher.stats()["misses"] == 2  # Two misses total


def test_size_invalidation(temp_file: Path, temp_cache_path: Path):
    """Test cache invalidation when size changes."""
    hasher = CachedHasher(cache_path=temp_cache_path, auto_save=False)

    sha1 = hasher.sha256_file(temp_file)

    # Change size without changing mtime (rare but possible)
    time.sleep(0.01)
    temp_file.write_text("X", encoding="utf-8")

    sha2 = hasher.sha256_file(temp_file)
    assert sha2 != sha1
    assert hasher.stats()["misses"] == 2


def test_persistence(temp_file: Path, temp_cache_path: Path):
    """Test cache save/load across instances."""
    # Create hasher, compute hash, save
    hasher1 = CachedHasher(cache_path=temp_cache_path, auto_save=False)
    sha1 = hasher1.sha256_file(temp_file)
    hasher1.save()

    # New hasher instance, load cache
    hasher2 = CachedHasher(cache_path=temp_cache_path, auto_save=False)
    sha2 = hasher2.sha256_file(temp_file)

    # Should be cache hit from persisted cache
    assert sha2 == sha1
    assert hasher2.stats()["hits"] == 1
    assert hasher2.stats()["misses"] == 0


def test_lru_eviction(temp_cache_path: Path, tmp_path: Path):
    """Test LRU eviction when max_entries exceeded."""
    hasher = CachedHasher(
        cache_path=temp_cache_path, max_entries=5, auto_save=False
    )

    # Create 10 files, hash them
    files = [tmp_path / f"file_{i}.txt" for i in range(10)]
    for f in files:
        f.write_text(f"Content {f.name}", encoding="utf-8")
        hasher.sha256_file(f)

    # Force save (triggers eviction)
    hasher.save()

    # Reload - should have max 5 entries
    hasher2 = CachedHasher(
        cache_path=temp_cache_path, max_entries=5, auto_save=False
    )
    assert len(hasher2._cache) <= 5


def test_clear_cache(temp_file: Path, temp_cache_path: Path):
    """Test cache clearing."""
    hasher = CachedHasher(cache_path=temp_cache_path, auto_save=False)

    hasher.sha256_file(temp_file)
    assert len(hasher._cache) > 0

    hasher.clear()
    assert len(hasher._cache) == 0
    assert hasher.stats()["hits"] == 0
    assert hasher.stats()["misses"] == 0


def test_missing_file_handling(temp_cache_path: Path):
    """Test graceful handling of missing files."""
    hasher = CachedHasher(cache_path=temp_cache_path, auto_save=False)

    missing = Path("/nonexistent/file.txt")
    sha = hasher.sha256_file(missing)

    assert sha == ""  # Empty string on error
    assert hasher.stats()["misses"] == 0  # Error doesn't count as miss


def test_concurrent_reads(temp_file: Path, temp_cache_path: Path):
    """Test concurrent read access (single hasher, multiple threads)."""
    from concurrent.futures import ThreadPoolExecutor

    hasher = CachedHasher(cache_path=temp_cache_path, auto_save=False)

    # Pre-populate cache
    expected_sha = hasher.sha256_file(temp_file)

    # Concurrent reads
    def read_hash() -> str:
        return hasher.sha256_file(temp_file)

    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(lambda _: read_hash(), range(20)))

    # All should return same hash
    assert all(sha == expected_sha for sha in results)
    assert hasher.stats()["hits"] >= 19  # At least 19 hits (1 miss initially)


def test_global_singleton():
    """Test global singleton hasher."""
    from src.hash_cache import get_cached_hasher, sha256_file_cached

    hasher1 = get_cached_hasher()
    hasher2 = get_cached_hasher()

    assert hasher1 is hasher2  # Same instance

    # Convenience function uses singleton
    with tempfile.NamedTemporaryFile(mode="w", delete=False) as f:
        f.write("test")
        path = Path(f.name)

    try:
        sha = sha256_file_cached(path)
        assert len(sha) == 64  # Valid SHA256
    finally:
        path.unlink()


def test_cache_stats(temp_file: Path, temp_cache_path: Path):
    """Test stats reporting."""
    hasher = CachedHasher(cache_path=temp_cache_path, auto_save=False)

    hasher.sha256_file(temp_file)
    hasher.sha256_file(temp_file)
    hasher.sha256_file(temp_file)

    stats = hasher.stats()
    assert stats["entries"] == 1
    assert stats["hits"] == 2
    assert stats["misses"] == 1
    assert stats["hit_rate"] == 0.667  # 2/3
    assert "cache_path" in stats


@pytest.mark.slow
def test_performance_improvement(tmp_path: Path, temp_cache_path: Path):
    """Test performance improvement from caching (slow test)."""
    import hashlib

    # Create large file (10 MB)
    large_file = tmp_path / "large.bin"
    large_file.write_bytes(b"X" * (10 * 1024 * 1024))

    # Uncached timing
    hasher = CachedHasher(cache_path=temp_cache_path, auto_save=False)

    start = time.time()
    sha1 = hasher.sha256_file(large_file)
    uncached_time = time.time() - start

    # Cached timing
    start = time.time()
    sha2 = hasher.sha256_file(large_file)
    cached_time = time.time() - start

    assert sha1 == sha2
    assert (
        cached_time < uncached_time * 0.1
    )  # Cached should be >10x faster
    assert hasher.stats()["hits"] == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
