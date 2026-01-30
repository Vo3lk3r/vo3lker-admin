import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from src.agent_orchestrator import AgentOrchestrator
from src.agents.nas_manager import get_nas_manager, NASArchitecture

@pytest.mark.asyncio
async def test_nas_end_to_end_optimization():
    """
    Phase 131: Comprehensive NAS Optimization Cycle.
    Tests: Metrics -> Bottleneck Detection -> Split Proposal -> Execution.
    """
    orchestrator = AgentOrchestrator()
    nas_manager = get_nas_manager()

    # 1. Mock Metrics with a bottleneck
    # Agent 'HeavyResearcher' has p95_latency > 30s
    mock_metrics = {
        "agents": {
            "HeavyResearcher": {
                "p95_latency": 45.0,
                "success_rate": 0.75,
                "run_count": 10
            }
        }
    }

    with patch("src.performance_metrics.MetricsEngine.get_aggregated_metrics", new_callable=AsyncMock) as mock_get_metrics:
        mock_get_metrics.return_value = mock_metrics

        # 2. Run NAS Analysis
        result = await nas_manager._execute({})
        assert result["bottlenecks_found"] == 1
        assert "Split HeavyResearcher" in result["suggestions"][0]

    # 3. Trigger Split Proposal
    # Mock LLM for split proposal
    mock_proposal = {
        "sub_agent_a": {"name": "DataGatherer", "role": "researcher", "goal": "Scrub raw sources"},
        "sub_agent_b": {"name": "InsightExtractor", "role": "analyst", "goal": "Extract key points from scrubbed data"},
        "rationale": "Separating IO-heavy scrubbing from compute-heavy extraction."
    }

    with patch("src.llm_client.LLMClient.generate_async", new_callable=AsyncMock) as mock_llm:
        import json
        mock_llm.return_value = {"content": json.dumps(mock_proposal)}

        # We need LLM to be 'available'
        with patch("src.llm_client.LLMClient.is_available", return_value=True):
            proposal_result = await nas_manager.execute_split_proposal("HeavyResearcher")
            assert proposal_result["status"] == "success"
            assert proposal_result["proposal"]["sub_agent_a"]["name"] == "DataGatherer"

            # 4. Apply the split via Orchestrator
            # We need to mock synthesize_optimized_specialist to avoid full LLM synthesis
            mock_agent_a = MagicMock()
            mock_agent_a.config.name = "DataGatherer"
            mock_agent_b = MagicMock()
            mock_agent_b.config.name = "InsightExtractor"

            with patch.object(orchestrator, "synthesize_optimized_specialist", side_effect=[mock_agent_a, mock_agent_b]):
                success = await orchestrator.apply_nas_split_proposal("HeavyResearcher")
                assert success is True

                # Check if new agents are registered
                assert "DataGatherer" in orchestrator._agents
                assert "InsightExtractor" in orchestrator._agents

                print("\nPHASE 131: NAS End-to-End Optimization Cycle Verified.")
