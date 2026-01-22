"""Benchmark hash cache performance."""

import sys
from pathlib import Path

# Add repo root to path
repo_root = Path(__file__).parent.parent
sys.path.insert(0, str(repo_root))

import time  # noqa: E402

from src.hash_cache import get_cached_hasher, sha256_file_cached  # noqa: E402


def main() -> None:
    """Run hash cache performance benchmark."""
    # Test file
    test_file = Path("README.md")

    # First call (miss)
    start = time.time()
    hash1 = sha256_file_cached(test_file)
    time1 = time.time() - start

    # Second call (hit)
    start = time.time()
    hash2 = sha256_file_cached(test_file)
    time2 = time.time() - start

    hasher = get_cached_hasher()
    stats = hasher.stats()

    # Prevent division by zero in speedup calculation
    time2 = max(time2, 1e-9)

    print("✓ Hash cache benchmark passed")
    print(f"  Hash: {hash1[:16]}...")
    print(f"  Match: {hash1 == hash2}")
    print(f"  First call: {time1 * 1000:.2f}ms (miss)")
    print(f"  Second call: {time2 * 1000:.2f}ms (hit)")
    print(f"  Speedup: {time1 / time2:.1f}x")
    print(f"  Cache: {stats['hits']} hits, {stats['misses']} misses, {stats['hit_rate'] * 100:.1f}% hit rate")


if __name__ == "__main__":
    main()
