import json
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.cost_control import get_token_budget
from src.hash_cache import get_cached_hasher
from src.performance_metrics import PerformanceMetrics, append_to_history


class TestGovernanceHealing(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.history_path = Path("output/test_healing_history.json")
        if self.history_path.exists():
            self.history_path.unlink()

        self.hasher = get_cached_hasher()
        self.hasher.clear()
        self.hasher.max_entries = 1000  # Start with 1000

    def test_cache_resize_healing(self):
        """Test that low cache hit rate triggers cache resizing."""
        # 1. Simulate metrics with low cache hit rate (50% < 70% threshold)
        metrics = PerformanceMetrics(
            verify_total_seconds=10.0,
            hashing_seconds=1.0,
            cache_hit_rate=50.0,  # 50%
        )

        # 2. Append to history (this triggers governance and healing)
        append_to_history(self.history_path, metrics)

        # 3. Verify hasher was resized
        self.assertEqual(self.hasher.max_entries, 2000, "Cache should have been doubled")

        # 4. Verify history records the action
        data = json.loads(self.history_path.read_text(encoding="utf-8"))
        last_run = data["runs"][-1]
        self.assertIn("CACHE_HIT_RATE_LOW", last_run["governance_violations"])
        self.assertIn("CACHE_RESIZED (1000 -> 2000)", last_run["healing_actions"])

    def test_critical_cache_clear_healing(self):
        """Test that critically low hit rate clears the cache."""
        # 1. Pre-fill cache with some dummy entries to trigger the "many entries" condition
        for i in range(100):
            self.hasher._cache[f"key_{i}"] = f"hash_{i}"

        # 2. Simulate metrics with critically low hit rate (5% < 10% threshold)
        metrics = PerformanceMetrics(verify_total_seconds=10.0, hashing_seconds=1.0, cache_hit_rate=5.0)

        # 3. Append to history
        append_to_history(self.history_path, metrics)

        # 4. Verify cache was cleared
        self.assertEqual(len(self.hasher._cache), 0, "Cache should have been cleared")

        # 5. Verify history records the action
        data = json.loads(self.history_path.read_text(encoding="utf-8"))
        last_run = data["runs"][-1]
        self.assertIn("CACHE_CLEARED (Critical low hit rate)", last_run["healing_actions"])

    def test_token_limit_healing(self):
        """Test that high token usage triggers budget actions."""
        # 1. Simulate high usage in budget manager
        budget = get_token_budget()
        budget.reset()
        budget.set_limit(1000)
        budget.consume(900)  # 90% usage

        # 2. Simulate metrics with high tokens
        metrics = PerformanceMetrics(
            verify_total_seconds=10.0,
            total_tokens=6000,  # Exceeds 5000 limit
        )

        # 3. Append to history
        append_to_history(self.history_path, metrics)

        # 4. Verify action
        data = json.loads(self.history_path.read_text(encoding="utf-8"))
        last_run = data["runs"][-1]
        self.assertIn("TOKEN_USAGE_HIGH", last_run["governance_violations"])
        self.assertTrue(any("TOKEN_THROTTLING_ACTIVE" in action for action in last_run["healing_actions"]))

    @patch("src.llm_client.AZURE_AVAILABLE", False)
    @patch("src.llm_client.AsyncAzureOpenAI")
    async def test_dynamic_token_throttling(self, mock_async_openai):
        """Test that LLMClient throttles max_tokens when budget is low."""
        from src.cost_control import get_token_budget
        from src.llm_client import LLMClient

        # 1. Initialize client first (it calls budget.reset() in __init__ if not prod)
        mock_client = MagicMock()
        mock_async_openai.return_value = mock_client
        client = LLMClient()
        client.async_client = mock_client

        # 2. Setup low budget AFTER initialization
        budget = get_token_budget()
        budget.reset()
        budget.set_limit(1000)
        budget.consume(850)  # 85% usage (> 80%)

        # 3. Mock LLM response
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content='{"ok": true}'))]
        mock_response.usage = MagicMock(prompt_tokens=10, completion_tokens=10, total_tokens=20)
        mock_response.model = "test-model"

        # Make the create call async
        async def mock_create(**kwargs):
            # Verify max_tokens was throttled
            self.assertEqual(kwargs["max_tokens"], 250)  # 500 * 0.5
            return mock_response

        mock_client.chat.completions.create = mock_create

        # 4. Call LLMClient
        await client.generate_async("system", "user", max_tokens=500)


if __name__ == "__main__":
    unittest.main()
