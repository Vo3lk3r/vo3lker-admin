import json
import sys
import types
from unittest.mock import MagicMock, patch

import pytest

from src.agents import FinanceControllerAgent, LegalNavigatorAgent
from src.tracing import shutdown_tracing

# Use a lightweight FastMCP stub during tests to avoid side effects from
# real MCP server initialization (threads/event-loop resources).
_fake_mcp = types.ModuleType("mcp")
_fake_server = types.ModuleType("mcp.server")
_fake_fastmcp = types.ModuleType("mcp.server.fastmcp")


class _DummyFastMCP:
    def __init__(self, *args, **kwargs):
        pass

    def tool(self, *args, **kwargs):
        return lambda f: f

    def run(self, *args, **kwargs):
        return None


_fake_fastmcp.FastMCP = _DummyFastMCP
_fake_mcp.server = _fake_server
_fake_server.fastmcp = _fake_fastmcp
sys.modules.setdefault("mcp", _fake_mcp)
sys.modules.setdefault("mcp.server", _fake_server)
sys.modules.setdefault("mcp.server.fastmcp", _fake_fastmcp)

from src.mcp_server import (  # noqa: E402
    MAX_REQUEST_LENGTH,
    _parse_context,
    _run_agent,
    consult_finance,
    consult_generalist,
    consult_legal,
    generate_content,
    load_meta_config,
    optimize_funnel,
    orchestrator,
    run_devops_task,
)


@pytest.fixture(autouse=True)
def disable_speculation():
    """Disable speculation for MCP server tests to avoid double execution counts."""
    with patch.dict("os.environ", {"VO3LK3R_DISABLE_SPECULATION": "1"}):
        yield


@pytest.fixture(autouse=True)
def reset_singletons():
    """
    Override global heavy singleton reset for this module to avoid long
    teardown chains and hanging pytest shutdown in MCP integration tests.
    """
    yield


@pytest.fixture(autouse=True)
def container():
    """Override heavy global container fixture for this module."""
    yield


@pytest.fixture(autouse=True)
def clear_orchestrator():
    """Clear cached orchestrator agents without forcing lazy initialization."""
    if hasattr(orchestrator, "_instance"):
        instance = object.__getattribute__(orchestrator, "_instance")
        if instance is not None and hasattr(instance, "_agents"):
            instance._agents.clear()
    yield
    # Ensure telemetry background workers are stopped so pytest can exit cleanly.
    shutdown_tracing()


# --- load_meta_config Tests ---


def test_load_meta_config_missing():
    with patch("src.mcp_server.Path.exists", return_value=False):
        assert load_meta_config() == {}


def test_load_meta_config_valid():
    with (
        patch("src.mcp_server.Path.exists", return_value=True),
        patch("src.mcp_server.Path.read_text", return_value="key: value"),
    ):
        assert load_meta_config() == {"key": "value"}


def test_load_meta_config_invalid_yaml():
    with (
        patch("src.mcp_server.Path.exists", return_value=True),
        patch("src.mcp_server.Path.read_text", return_value=": invalid yaml"),
    ):
        assert load_meta_config() == {}


# --- _run_agent Validation Tests ---


@pytest.mark.asyncio
async def test_run_agent_empty_request():
    result_str = await _run_agent(MagicMock(), "test", "TEST", "")
    result = json.loads(result_str)
    assert result["status"] == "error"
    assert "Request cannot be empty" in result["error"]


@pytest.mark.asyncio
async def test_run_agent_too_long():
    long_request = "a" * (MAX_REQUEST_LENGTH + 1)
    result_str = await _run_agent(MagicMock(), "test", "TEST", long_request)
    result = json.loads(result_str)
    assert result["status"] == "error"
    assert "Request too long" in result["error"]


@pytest.mark.asyncio
async def test_run_agent_context_merging():
    mock_agent_instance = MagicMock()
    # Mocking necessary attributes for SmartRetryAgent and Orchestrator
    mock_agent_instance._execute = MagicMock()
    mock_agent_instance.config = MagicMock()
    mock_agent_instance.config.retries = 0
    mock_agent_instance.config.name = "test"
    mock_agent_instance.memory = None

    # PHASE 130: Ensure budget-related attributes are NOT MagicMocks
    # to avoid TypeError: <= not supported between MagicMock and int
    mock_agent_instance.budget = 100.0
    mock_agent_instance.spent = 0.0

    async def async_return(*args, **kwargs):
        return {"response": "ok"}

    # Use AsyncMock behavior for _execute
    mock_agent_instance._execute.side_effect = async_return
    mock_agent_class = MagicMock(return_value=mock_agent_instance)

    context = {"extra": "data"}

    # Mock orchestrator.run_workflow to avoid real agent execution
    from src.agents.base import AgentResult

    mock_result = AgentResult(agent_name="test", status="success", output={"response": "ok"}, duration_seconds=0.1)

    from src.agent_orchestrator import WorkflowResult

    wf_result = WorkflowResult(
        success=True, agent_results={"test": mock_result}, execution_order=["test"], total_duration_seconds=0.1
    )

    from types import SimpleNamespace

    fake_orchestrator = SimpleNamespace(_agents={})

    def _register_agent(name, agent_instance, **_kwargs):
        fake_orchestrator._agents[name] = agent_instance

    fake_orchestrator.register_agent = _register_agent
    fake_orchestrator.run_workflow = MagicMock()

    async def async_wf_return(*args, **kwargs):
        return wf_result

    fake_orchestrator.run_workflow.side_effect = async_wf_return

    with patch("src.mcp_server.orchestrator", fake_orchestrator):
        result_str = await _run_agent(mock_agent_class, "test", "TEST", "req", context=context)
        result = json.loads(result_str)

    assert result["response"] == "ok"
    # Verify orchestrator was called with correct data
    fake_orchestrator.run_workflow.assert_called_once()
    call_args = fake_orchestrator.run_workflow.call_args[1]
    assert call_args["initial_state"]["request"] == "req"
    assert call_args["initial_state"]["extra"] == "data"


# --- Original Tests ---


@pytest.mark.asyncio
async def test_parse_context_valid():
    context_json = '{"key": "value"}'
    result = await _parse_context(context_json)
    assert result == {"key": "value"}


@pytest.mark.asyncio
async def test_parse_context_invalid_json():
    context_json = "invalid-json"
    result = await _parse_context(context_json)
    assert result == {}


@pytest.mark.asyncio
async def test_parse_context_none():
    result = await _parse_context(None)
    assert result == {}


@pytest.mark.asyncio
async def test_run_devops_task_smoke():
    with patch("src.mcp_server._run_agent") as mock_run:
        mock_run.return_value = '{"status": "success"}'
        result_str = await run_devops_task("Check logs")
        result = json.loads(result_str)
        assert isinstance(result, dict)


@pytest.mark.asyncio
async def test_generate_content_smoke():
    with patch("src.mcp_server._run_agent") as mock_run:
        mock_run.return_value = '{"status": "success"}'
        result_str = await generate_content("Write a blog post")
        result = json.loads(result_str)
        assert isinstance(result, dict)


@pytest.mark.asyncio
async def test_optimize_funnel_smoke():
    with patch("src.mcp_server._run_agent") as mock_run:
        mock_run.return_value = '{"status": "success"}'
        result_str = await optimize_funnel("Optimize landing page")
        result = json.loads(result_str)
        assert isinstance(result, dict)


@pytest.mark.asyncio
async def test_consult_generalist_smoke():
    with patch("src.mcp_server._run_agent") as mock_run:
        mock_run.return_value = '{"status": "success"}'
        result_str = await consult_generalist("Hello world")
        result = json.loads(result_str)
        assert isinstance(result, dict)


@pytest.mark.asyncio
async def test_run_agent_unexpected_exception():
    mock_agent_class = MagicMock()
    mock_agent_class.side_effect = Exception("Boom")

    result_str = await _run_agent(mock_agent_class, "test_agent", "TEST", "request")
    result = json.loads(result_str)

    assert result["status"] == "system_error"
    assert "Boom" in result["error"]


@pytest.mark.asyncio
async def test_run_agent_failure_result():
    mock_agent_instance = MagicMock()
    mock_agent_instance._execute = MagicMock()
    mock_agent_instance.config = MagicMock()
    mock_agent_instance.config.retries = 0
    mock_agent_instance.config.timeout = 60
    mock_agent_instance.config.name = "test_agent"
    mock_agent_instance.memory = None

    # PHASE 130: Ensure budget-related attributes are NOT MagicMocks
    mock_agent_instance.budget = 100.0
    mock_agent_instance.spent = 0.0

    async def async_fail(*args, **kwargs):
        raise RuntimeError("Some error")

    mock_agent_instance._execute.side_effect = async_fail
    mock_agent_class = MagicMock(return_value=mock_agent_instance)

    from types import SimpleNamespace

    fake_orchestrator = SimpleNamespace(_agents={})

    def _register_agent(name, agent_instance, **_kwargs):
        fake_orchestrator._agents[name] = agent_instance

    async def _run_workflow(*_args, **_kwargs):
        res = MagicMock()
        res.success = False
        agent_res = MagicMock()
        agent_res.error = "Some error"
        res.agent_results = {"test_agent": agent_res}
        res.error = "Some error"
        return res

    fake_orchestrator.register_agent = _register_agent
    fake_orchestrator.run_workflow = _run_workflow

    with patch("src.mcp_server.orchestrator", fake_orchestrator):
        result_str = await _run_agent(mock_agent_class, "test_agent", "TEST", "request")
        result = json.loads(result_str)

    assert result["status"] == "failure"
    assert "Some error" in result["error"]


# --- New Tool Tests ---


@pytest.mark.asyncio
async def test_consult_legal_smoke():
    with patch("src.mcp_server._run_agent") as mock_run:
        mock_run.return_value = '{"status": "success"}'
        await consult_legal("Check contract")
        mock_run.assert_called_once()
        args = mock_run.call_args
        assert args[0][0] == LegalNavigatorAgent
        assert args[0][3] == "Check contract"
        assert "meta_config" in args[1]["context"]


@pytest.mark.asyncio
async def test_consult_finance_smoke():
    with patch("src.mcp_server._run_agent") as mock_run:
        mock_run.return_value = '{"status": "success"}'
        await consult_finance("Approve budget")
        mock_run.assert_called_once()
        args = mock_run.call_args
        assert args[0][0] == FinanceControllerAgent
        assert args[0][3] == "Approve budget"
        assert "meta_config" in args[1]["context"]
