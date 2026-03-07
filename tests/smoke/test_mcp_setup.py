import pytest

from src.agents import AgentConfig, LegalNavigatorAgent


@pytest.mark.asyncio
async def test_agent_instantiation():
    """Verify that new agents can be instantiated and run."""
    config = AgentConfig(name="test_legal", agent_type="LEGAL_NAVIGATOR")
    agent = LegalNavigatorAgent(config)

    result = await agent.run({"request": "Test request"})

    assert result.status == "success"
    assert result.agent_name == "test_legal"
    assert "assessment" in result.output


def test_mcp_server_import():
    """Verify that MCP server module can be imported."""
    pytest.importorskip("mcp", reason="mcp package not installed; skipping MCP server import test")
    try:
        from src import mcp_server

        assert mcp_server.mcp is not None
    except ImportError as e:
        pytest.fail(f"Failed to import mcp_server: {e}")
