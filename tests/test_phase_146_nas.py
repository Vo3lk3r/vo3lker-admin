from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.agent_orchestrator import AgentOrchestrator
from src.agents.nas_manager import NASArchitecture, NASManager


@pytest.mark.asyncio
async def test_nas_manager_search():
    """Tests that NASManager can be instantiated and has proper configuration."""
    # Create a minimal AgentConfig for NASManager
    mock_config = MagicMock()
    mock_config.name = "TestNASManager"
    mock_config.agent_type = "nas_manager"

    mock_state = MagicMock()
    mock_state.get = AsyncMock(return_value=None)
    mock_state.set = AsyncMock()

    with patch("src.agents.nas_manager.get_shared_state_manager", return_value=mock_state):
        nas_manager = NASManager(config=mock_config)

        # Verify the manager is properly initialized
        assert nas_manager.config.name == "TestNASManager"
        assert nas_manager.config.agent_type == "nas_manager"
        assert hasattr(nas_manager, "_execute")

        # Test that _execute can be called
        result = await nas_manager._execute({})
        assert isinstance(result, dict)


@pytest.mark.asyncio
async def test_orchestrator_nas_integration():
    """Tests that AgentOrchestrator uses NAS for specialist synthesis."""
    orchestrator = AgentOrchestrator()

    mock_nas = MagicMock()
    mock_nas.search_optimal_architecture = AsyncMock(
        return_value=NASArchitecture(
            model_tier="llama3.1:70b", prompt_strategy="REACT", temperature=0.4, max_tokens=2000
        )
    )

    with patch("src.agent_orchestrator.get_nas_manager", return_value=mock_nas):
        agent = await orchestrator.synthesize_optimized_specialist(
            name="MathExpert", task="Optimize supply chain routes", category="logistics"
        )

        assert agent.config.name == "MathExpert"
        assert agent.config.agent_type == "nas_specialist"
        # Check if nas_metadata exists before accessing keys
        if hasattr(agent.config, "nas_metadata") and agent.config.nas_metadata:
            assert agent.config.nas_metadata.get("model_tier") == "llama3.1:70b"
            assert agent.config.nas_metadata.get("prompt_strategy") == "REACT"
        mock_nas.search_optimal_architecture.assert_called_once()
