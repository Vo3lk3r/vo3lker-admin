"""
MCP Server Entry Point for Vo3lk3r.

This module exposes the Vo3lk3r agents as MCP tools with robust error handling,
validation, and logging.
"""

import json

import structlog
import yaml

from src.logging_config import configure_logging
from src.tracing import trace_operation

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    # Fallback if mcp is not installed (though it should be a core dependency now)
    class FastMCP:
        def __init__(self, *args, **kwargs):
            pass

        def tool(self, *args, **kwargs):
            return lambda f: f

        def run(self, *args, **kwargs):
            print("Error: 'mcp' package is missing. Please run 'pip install -e .'")


from src.agents import (
    AgentConfig,
    ContentProducerAgent,
    DevOpsEngineerAgent,
    FinanceControllerAgent,
    FunnelBuilderAgent,
    GeneralistAgent,
    LegalNavigatorAgent,
)
from src.config import settings

# Configure structured logging
configure_logging()
logger = structlog.get_logger()

# Initialize FastMCP server
mcp = FastMCP(settings.mcp_server_name)


def load_meta_config() -> dict:
    """Load meta governor configuration."""
    config_path = settings.repo_root / "meta_governor_config.yaml"
    if not config_path.exists():
        logger.warning("meta_governor_config.yaml not found, using defaults")
        return {}
    try:
        return yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except Exception as e:
        logger.error(f"Failed to load meta config: {e}")
        return {}


META_CONFIG = load_meta_config()

MAX_REQUEST_LENGTH = 5000


async def _parse_context(context_json: str | None) -> dict:
    """Safely parse optional JSON context string."""
    if not context_json:
        return {}
    try:
        return json.loads(context_json)
    except json.JSONDecodeError:
        logger.warning("Invalid JSON in context_json")
        return {}


async def _run_agent(agent_class: type, name: str, agent_type: str, request: str, context: dict | None = None) -> str:
    """
    Helper to run an agent with validation and error handling.

    Args:
        agent_class: The Agent class to instantiate
        name: Name of the agent instance
        agent_type: Type classification of the agent
        request: The user's natural language request
        context: Optional additional context/flags

    Returns:
        JSON string containing the agent's output or error details
    """
    # Input Validation
    if not request:
        msg = "Request cannot be empty"
        logger.warning("Validation Error", error=msg)
        return json.dumps({"status": "error", "error": msg})

    if len(request) > MAX_REQUEST_LENGTH:
        msg = f"Request too long ({len(request)} chars). Max is {MAX_REQUEST_LENGTH}"
        logger.warning("Validation Error", error=msg, length=len(request))
        return json.dumps({"status": "error", "error": msg})

    logger.info("Starting agent", name=name, agent_type=agent_type)

    try:
        with trace_operation("run_agent", {"agent.name": name, "agent.type": agent_type}):
            config = AgentConfig(name=name, agent_type=agent_type)
            agent = agent_class(config)

            input_data = {"request": request}
            if context:
                input_data.update(context)

            result = await agent.run(input_data)

            if result.status == "success":
                logger.info("Agent succeeded", name=name)
                return json.dumps(result.output, ensure_ascii=False, indent=2)
            else:
                logger.error("Agent failed", name=name, error=result.error)
                return json.dumps({"status": "failure", "error": result.error, "retries": result.retries_used})

    except Exception as e:
        logger.exception("Unexpected error in agent", name=name)
        return json.dumps({"status": "system_error", "error": str(e)})


@mcp.tool()
async def consult_legal(request: str, context_json: str | None = None) -> str:
    """
    Consult the Legal Navigator agent for 'BEHOERDEN' or legal tasks.
    Validates deadlines and provides actionable steps.
    """
    with trace_operation("consult_legal", {"request_len": len(request)}):
        ctx = await _parse_context(context_json)
        ctx["meta_config"] = META_CONFIG
        return await _run_agent(LegalNavigatorAgent, "legal_nav", "LEGAL_NAVIGATOR", request, context=ctx)


@mcp.tool()
async def consult_finance(request: str, context_json: str | None = None) -> str:
    """
    Consult the Finance Controller agent for 'FINANZEN' or budget tasks.
    Checks amounts and categories for approval.
    """
    with trace_operation("consult_finance", {"request_len": len(request)}):
        ctx = await _parse_context(context_json)
        ctx["meta_config"] = META_CONFIG
        return await _run_agent(FinanceControllerAgent, "finance_ctrl", "FINANCE_CONTROLLER", request, context=ctx)


@mcp.tool()
async def run_devops_task(request: str, context_json: str | None = None) -> str:
    """
    Execute technical tasks via the DevOps Engineer agent.
    Handles deployments, fixes, and diagnostics.
    """
    with trace_operation("run_devops_task", {"request_len": len(request)}):
        ctx = await _parse_context(context_json)
        ctx["meta_config"] = META_CONFIG
        return await _run_agent(DevOpsEngineerAgent, "devops", "DEVOPS_ENGINEER", request, context=ctx)


@mcp.tool()
async def generate_content(request: str, context_json: str | None = None) -> str:
    """
    Generate content via the Content Producer agent.
    Supports TikTok, LinkedIn, and Blog formats.
    """
    with trace_operation("generate_content", {"request_len": len(request)}):
        ctx = await _parse_context(context_json)
        ctx["meta_config"] = META_CONFIG
        return await _run_agent(ContentProducerAgent, "content", "CONTENT_PRODUCER", request, context=ctx)


@mcp.tool()
async def optimize_funnel(request: str, context_json: str | None = None) -> str:
    """
    Optimize sales funnels via the Funnel Builder agent.
    Projects conversion rates and leads.
    """
    with trace_operation("optimize_funnel", {"request_len": len(request)}):
        ctx = await _parse_context(context_json)
        ctx["meta_config"] = META_CONFIG
        return await _run_agent(FunnelBuilderAgent, "funnel", "FUNNEL_BUILDER", request, context=ctx)


@mcp.tool()
async def consult_generalist(request: str, context_json: str | None = None) -> str:
    """
    Consult the Generalist agent for unclassified queries.
    Provides analysis and general responses.
    """
    with trace_operation("consult_generalist", {"request_len": len(request)}):
        ctx = await _parse_context(context_json)
        ctx["meta_config"] = META_CONFIG
        return await _run_agent(GeneralistAgent, "generalist", "GENERALIST", request, context=ctx)


if __name__ == "__main__":
    # For local testing/running
    mcp.run()
