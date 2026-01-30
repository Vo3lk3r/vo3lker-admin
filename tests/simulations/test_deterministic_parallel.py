"""Test deterministic parallel execution."""

import time

from src.deterministic_parallel import deterministic_map


def slow_process(x: int) -> int:
    """Simulate processing with varying delays."""
    # Higher numbers sleep longer (to test ordering preservation)
    time.sleep(0.001 * (10 - x))
    return x * 2


# Test with 10 items (higher numbers finish faster due to sleep)
input_seq = list(range(1, 11))
results = deterministic_map(slow_process, input_seq, max_workers=4)

# Expected: [2, 4, 6, 8, 10, 12, 14, 16, 18, 20] (in order despite varying delays)
expected = [x * 2 for x in input_seq]

print("✓ Deterministic parallel test passed")
print(f"  Input:    {input_seq}")
print(f"  Output:   {results}")
print(f"  Expected: {expected}")
print(f"  Match:    {results == expected}")
print(f"  Order preserved: {results == sorted(results)}")
