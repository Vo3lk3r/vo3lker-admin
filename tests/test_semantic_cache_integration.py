"""
Test script for Semantic Cache integration.
"""

import logging
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.evaluators.semantic_quality import SemanticQualityEvaluator
from src.semantic_cache import SemanticCache


# Mock Azure OpenAI Client
class MockResponse:
    def __init__(self, content):
        self.choices = [MockChoice(content)]
        self.usage = MockUsage(100, 20, 120)


class MockChoice:
    def __init__(self, content):
        self.message = MockMessage(content)


class MockMessage:
    def __init__(self, content):
        self.content = content


class MockUsage:
    def __init__(self, prompt, completion, total):
        self.prompt_tokens = prompt
        self.completion_tokens = completion
        self.total_tokens = total


class MockClient:
    def __init__(self):
        self.chat = MockChat()
        self.call_count = 0


class MockChat:
    def __init__(self):
        self.completions = MockCompletions()


class MockCompletions:
    def create(self, **kwargs):
        # Return a standard response
        return MockResponse('{"completeness": 80, "clarity": 90, "reason": "Mocked response"}')


def test_caching():
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger("test_semantic_cache")

    # Setup temporary cache
    cache_path = Path(".cache/test_semantic_cache.json")
    if cache_path.exists():
        cache_path.unlink()

    # Initialize Evaluator with Mock Client
    evaluator = SemanticQualityEvaluator()
    evaluator.client = MockClient()

    # Inject custom cache path
    evaluator.cache = SemanticCache(cache_path=cache_path)

    # 1. First Call (Should be a Miss -> Call API)
    logger.info("--- Test 1: First Call (Cache Miss) ---")

    # Hack to count calls on our mock client (we need to access the inner client)
    # Since we replaced the real client with MockClient, we can wrap the create method
    original_create = evaluator.client.chat.completions.create
    call_count = 0

    def counted_create(**kwargs):
        nonlocal call_count
        call_count += 1
        return original_create(**kwargs)

    evaluator.client.chat.completions.create = counted_create

    result1 = evaluator._score_with_claude(
        query_id="test_001", command_type="verify", exit_code=0, status="success", output_sample="Short output"
    )

    print(f"Result 1: {result1}")
    assert call_count == 1, f"Expected 1 API call, got {call_count}"
    assert result1["overall_score"] > 0

    # 2. Second Call (Should be a Hit -> No API)
    logger.info("--- Test 2: Second Call (Cache Hit) ---")
    result2 = evaluator._score_with_claude(
        query_id="test_001", command_type="verify", exit_code=0, status="success", output_sample="Short output"
    )

    print(f"Result 2: {result2}")
    assert call_count == 1, f"Expected 1 API call (cached), got {call_count}"

    # Remove metadata for comparison
    r1_clean = {k: v for k, v in result1.items() if k != "_cached_at"}
    r2_clean = {k: v for k, v in result2.items() if k != "_cached_at"}
    assert r1_clean == r2_clean, "Cached result should match original"

    # 3. Truncation Test
    logger.info("--- Test 3: Truncation ---")
    long_output = "A" * 5000
    # The cache key should be generated based on the truncated output.
    # We call it once to prime the cache for the truncated version
    _ = evaluator._score_with_claude(
        query_id="test_trunc", command_type="verify", exit_code=0, status="success", output_sample=long_output
    )

    assert call_count == 2, "Should trigger new API call for new content"

    # Verify key generation uses truncation
    truncated_sample = long_output[:2000] + "\n...[TRUNCATED]"
    key = evaluator.cache.generate_key("verify", 0, "success", truncated_sample)
    assert evaluator.cache.get(key) is not None, "Cache should contain key for truncated output"

    logger.info("✓ All tests passed")


if __name__ == "__main__":
    test_caching()
