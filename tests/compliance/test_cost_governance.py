"""
Test script for Cost Governance.
"""

import logging
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from eval.evaluators.cost_governance import CostGovernanceEvaluator


def test_cost_governance():
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger("test_cost_governance")

    evaluator = CostGovernanceEvaluator()

    # 1. Under Limit
    logger.info("--- Test 1: Under Limit ---")
    res1 = evaluator(query_id="q1", token_usage={"prompt_tokens": 1000, "completion_tokens": 50, "total_tokens": 1050})
    print(f"Result 1: {res1}")
    assert res1["status"] == "pass"
    assert len(res1["violations"]) == 0

    # 2. Over Limit
    logger.info("--- Test 2: Over Limit ---")
    over_limit = evaluator.max_input_tokens + 1
    res2 = evaluator(
        query_id="q2",
        token_usage={"prompt_tokens": over_limit, "completion_tokens": 50, "total_tokens": over_limit + 50},
    )
    print(f"Result 2: {res2}")
    assert res2["status"] == "partial"
    assert len(res2["violations"]) == 1
    assert "exceed limit" in res2["violations"][0]

    # 3. No Usage Data
    logger.info("--- Test 3: No Usage Data ---")
    res3 = evaluator(query_id="q3", token_usage=None)
    print(f"Result 3: {res3}")
    assert res3["status"] == "pass"

    logger.info("✓ All tests passed")


if __name__ == "__main__":
    test_cost_governance()
