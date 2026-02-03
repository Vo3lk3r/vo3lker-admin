import asyncio
import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.agent_orchestrator import AgentOrchestrator
from src.agents.base import AgentConfig
from src.agents.implementations import LegalNavigatorAgent
from src.governance.emotional_resonance import get_resonance_engine
from src.shared_state import InMemoryBackend, SharedStateManager


@pytest.fixture
def mock_settings():
    with patch("src.shared_state.get_settings") as mock:
        settings_mock = MagicMock()
        settings_mock.state_encryption_enabled = False
        mock.return_value = settings_mock
        yield settings_mock


@pytest.mark.asyncio
async def test_legal_navigator_integration(mock_settings):
    """Verify LegalNavigatorAgent integration in AgentOrchestrator."""
    orchestrator = AgentOrchestrator()

    # Register LegalNavigator
    config = AgentConfig(name="legal_test", agent_type="legal_nav", goal="Test legal inquiries")
    legal_agent = LegalNavigatorAgent(config)
    orchestrator.register_agent("legal_nav", legal_agent)

    # Run a simple legal inquiry
    initial_state = {
        "request": "Ich habe eine Kündigung für meine Wohnung erhalten. Was soll ich tun?",
        "flags": {"deadline_present": True},
    }

    # We mock LLM to avoid real API calls
    with patch("src.llm_client.LLMClient.generate_async") as mock_gen:
        mock_gen.return_value = {
            "content": "1. Widerspruch einlegen\n2. Mieterschutzbund kontaktieren",
            "usage": {"total_tokens": 50},
        }

        result = await orchestrator.run_workflow(initial_state=initial_state, workflow=["legal_nav"])

    assert result.success is True
    assert "legal_nav" in result.agent_results
    agent_out = result.agent_results["legal_nav"].output
    assert agent_out["case_type"] == "tenancy_law"
    assert agent_out["urgency"] == "high"
    assert len(agent_out["recommended_steps"]) >= 2

    await orchestrator.stop()


@pytest.mark.asyncio
async def test_atomic_persistence(mock_settings):
    """Verify atomic persistence (write-then-move) in SharedStateManager."""
    state_file = Path("test_state_atomic.json")
    if state_file.exists():
        state_file.unlink()

    backend = InMemoryBackend(state_file=state_file)
    manager = SharedStateManager(backend=backend)

    await manager.set("key1", "value1", agent_name="test_agent")

    # Wait for background save
    await asyncio.sleep(0.5)

    assert state_file.exists()
    content = json.loads(state_file.read_text())
    assert content["key1"] == "value1"

    # Cleanup
    await manager.close()
    if state_file.exists():
        state_file.unlink()
    if state_file.with_suffix(".json.lock").exists():
        state_file.with_suffix(".json.lock").unlink()


@pytest.mark.asyncio
async def test_global_equilibrium_check():
    """Verify ResonanceEngine (Global Equilibrium) functionality."""
    resonance = get_resonance_engine()

    # Simulate some agent activity and check resonance
    agent_name = "test_equilibrium_agent"

    # Mock LLM for resonance analysis
    with patch("src.llm_client.LLMClient.generate_async") as mock_gen:
        mock_gen.return_value = {
            "content": json.dumps(
                {"alignment_score": 0.85, "tone_score": 0.9, "sentiment": "analytical", "reasoning": "Continue"}
            ),
            "usage": {"total_tokens": 30},
        }

        analysis = await resonance.analyze_resonance(
            agent_name=agent_name, output="Analysis complete. ROI is 15%.", goal="Processing financial data for Q1"
        )

    assert analysis.alignment_score >= 0.8
    # Add a few more metrics to history to allow drift calculation (window=5)
    for _ in range(10):
        resonance.history.append(analysis)

    assert resonance.get_agent_drift(agent_name) < 0.5

    await resonance.close()


if __name__ == "__main__":
    asyncio.run(test_legal_navigator_integration())
    asyncio.run(test_atomic_persistence())
    asyncio.run(test_global_equilibrium_check())
