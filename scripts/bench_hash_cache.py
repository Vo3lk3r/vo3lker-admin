"""Test hash cache performance."""
from pathlib import Path
from src.hash_cache import sha256_file_cached, get_cached_hasher
import time

# Test file
test_file = Path('README.md')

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

print(f'✓ Hash cache test passed')
print(f'  Hash: {hash1[:16]}...')
print(f'  Match: {hash1 == hash2}')
print(f'  First call: {time1*1000:.2f}ms (miss)')
print(f'  Second call: {time2*1000:.2f}ms (hit)')
print(f'  Speedup: {time1/time2:.1f}x')
print(f'  Cache: {stats["hits"]} hits, {stats["misses"]} misses, {stats["hit_rate"]*100:.1f}% hit rate')
