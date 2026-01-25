import json

import pytest

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import Agent, AgentConfig, AgentResult
from src.optimization.meta_optimizer import MetaOptimizer


class MockSlowAgent(Agent):
    async def run(self, state):
        return AgentResult(
            agent_name=self.config.name,
            status="success",
            output={},
            duration_seconds=15.0,  # Slow
        )


@pytest.mark.asyncio
async def test_meta_optimization_cycle(tmp_path):
    # 1. Setup paths
    history_path = tmp_path / "performance_history.json"

    # 2. Create mock performance history with a slow run
    history_data = {
        "runs": [
            {
                "timestamp": "2026-01-24T10:00:00",
                "metrics": {
                    "verify_total_seconds": 20.0,
                    "hashing_ratio_percent": 10.0,  # High
                    "total_tokens": 6000,  # High
                    "evaluator_durations": {
                        "slow_eval": 12.0  # Slow
                    },
                },
                "governance_violations": ["HASHING_RATIO_HIGH", "TOKEN_USAGE_HIGH"],
            }
        ]
    }
    history_path.write_text(json.dumps(history_data))

    # 3. Setup orchestrator and agent
    orchestrator = AgentOrchestrator()
    agent = MockSlowAgent(AgentConfig(name="slow_agent", agent_type="mock", timeout=10))
    orchestrator.register_agent("slow_agent", agent)

    # 4. Run optimizer
    optimizer = MetaOptimizer(history_path=history_path)
    suggestions = optimizer.run_optimization_cycle()

    # 5. Verify suggestions
    assert len(suggestions) >= 2
    targets = [s.target for s in suggestions]
    assert "system:hashing" in targets
    assert "system:llm" in targets

    # 6. Apply suggestions (mocking an agent-specific suggestion for test)
    from src.optimization.engine import OptimizationSuggestion

    suggestions.append(
        OptimizationSuggestion(target="agent:slow_agent", action="increase_timeout", reason="Consistently slow")
    )

    applied = optimizer.apply_suggestions(orchestrator)
    assert applied >= 1
    assert orchestrator._agents["slow_agent"].timeout == 15  # 10 * 1.5
