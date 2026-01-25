"""
MCP Server Entry Point for Vo3lk3r.

This module exposes the Vo3lk3r agents as MCP tools with robust error handling,
validation, and logging.
"""

import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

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


from src.agent_orchestrator import AgentOrchestrator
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
from src.testing.stress_automation import get_stress_automation

# Configure structured logging
configure_logging()
logger = structlog.get_logger()

# Initialize FastMCP server
mcp = FastMCP(settings.mcp_server_name)

# Initialize Orchestrator for agent execution
orchestrator = AgentOrchestrator()

# ---- PowerShell Execution Helpers ------------------------------------------


@dataclass
class CmdResult:
    ok: bool
    exit_code: int
    stdout: str
    stderr: str
    cmd: list[str]
    cwd: str


def _run_pwsh(repo_root: str, args: list[str], timeout_s: int = 900) -> CmdResult:
    """
    Execute vo3lkr.ps1 with a fixed subcommand list.
    Uses argument arrays (no shell=True) to avoid quoting/injection issues.
    """
    repo_root = os.path.abspath(repo_root)

    script = os.path.join(repo_root, "vo3lkr.ps1")
    if not os.path.isfile(script):
        return CmdResult(
            ok=False,
            exit_code=2,
            stdout="",
            stderr=f"vo3lkr.ps1 not found at: {script}",
            cmd=[],
            cwd=repo_root,
        )

    # Prefer pwsh, allow override
    pwsh = os.getenv("VO3LK3R_PWSH") or "pwsh"

    cmd = [pwsh, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script] + args

    try:
        p = subprocess.run(
            cmd,
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
        )
        return CmdResult(
            ok=(p.returncode == 0),
            exit_code=p.returncode,
            stdout=p.stdout.strip(),
            stderr=p.stderr.strip(),
            cmd=cmd,
            cwd=repo_root,
        )
    except FileNotFoundError as e:
        return CmdResult(
            ok=False,
            exit_code=2,
            stdout="",
            stderr=f"Failed to start pwsh. Set VO3LK3R_PWSH or install PowerShell 7. Details: {e}",
            cmd=cmd,
            cwd=repo_root,
        )
    except subprocess.TimeoutExpired:
        return CmdResult(
            ok=False,
            exit_code=124,
            stdout="",
            stderr=f"Timeout after {timeout_s}s",
            cmd=cmd,
            cwd=repo_root,
        )


def _resolve_repo_root(repo_root: str | None) -> str:
    return repo_root or str(settings.repo_root)


ALLOWED_COMMANDS = {
    "doctor": ["doctor"],
    "doctor_install": ["doctor:install"],
    "meta_governor": ["meta:governor"],
}

# ---- Security Configuration ------------------------------------------------

ALLOWED_AGENTS = {
    "finance_ctrl",
    "devops",
    "legal",
    "generalist",
    "content_gen",
    "funnel_opt",
}

SENSITIVE_STATE_KEYS = {
    "secrets",
    "passwords",
    "api_keys",
    "auth_tokens",
    "credentials",
}


# ---- Config Loading --------------------------------------------------------


def load_meta_config() -> dict:
    """Load meta governor configuration."""
    config_path = Path(settings.repo_root) / "meta_governor_config.yaml"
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
    Helper to run an agent with validation and error handling via AgentOrchestrator.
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

    logger.info("Starting agent execution", name=name, agent_type=agent_type)

    try:
        # Dynamic registration if needed
        if name not in orchestrator._agents:
            config = AgentConfig(name=name, agent_type=agent_type)
            agent_instance = agent_class(config)
            orchestrator.register_agent(name, agent_instance, use_smart_retry=True)

        input_data = {"request": request}
        if context:
            input_data.update(context)

        # Run via orchestrator
        workflow_result = await orchestrator.run_workflow(workflow=[name], initial_state=input_data)

        if workflow_result.success:
            agent_res = workflow_result.agent_results[name]
            logger.info("Agent execution succeeded", name=name)
            return json.dumps(agent_res.output, ensure_ascii=False, indent=2)
        else:
            # Safely get error message
            agent_res = workflow_result.agent_results.get(name)
            error_msg = workflow_result.error or (agent_res.error if agent_res else "Unknown error")
            logger.error("Agent execution failed", name=name, error=error_msg)
            return json.dumps({"status": "failure", "error": str(error_msg)})

    except Exception as e:
        logger.exception("Unexpected error in agent orchestration", name=name)
        return json.dumps({"status": "system_error", "error": str(e)})


@mcp.tool()
async def execute_workflow(agents: list[str], initial_state_json: str | None = None) -> str:
    """
    Execute a complex multi-agent workflow with dependency resolution.

    Args:
        agents: List of agent names to include in the workflow.
        initial_state_json: Optional JSON string for initial state.
    """
    # Security check: Validate agents
    forbidden = [a for a in agents if a not in ALLOWED_AGENTS]
    if forbidden:
        logger.warning("Unauthorized agent requested in workflow", forbidden=forbidden)
        return json.dumps({"status": "error", "error": f"Unauthorized agents requested: {forbidden}"})

    with trace_operation("execute_workflow", {"agents": agents}):
        initial_state = await _parse_context(initial_state_json)
        logger.info("Starting multi-agent workflow", agents=agents)

        try:
            workflow_result = await orchestrator.run_workflow(workflow=agents, initial_state=initial_state)

            status = "success" if workflow_result.success else "failure"
            return json.dumps(
                {
                    "status": status,
                    "success": workflow_result.success,
                    "results": {name: res.output for name, res in workflow_result.agent_results.items()},
                    "error": workflow_result.error,
                    "duration": workflow_result.duration_seconds,
                },
                ensure_ascii=False,
                indent=2,
            )

        except Exception as e:
            logger.exception("Workflow execution failed")
            return json.dumps({"status": "error", "error": str(e)})


@mcp.tool()
async def inspect_state(key: str | None = None) -> str:
    """
    Inspect the current shared state of the system.
    If key is provided, returns only that nested state (dot notation).
    """
    # Security check: Prevent access to sensitive root keys
    if key:
        root_key = key.split(".")[0]
        if root_key in SENSITIVE_STATE_KEYS:
            logger.warning("Attempted access to sensitive state key", key=key)
            return json.dumps({"error": "Access to sensitive state denied"}, indent=2)

    state_data = orchestrator.get_state()
    if key:
        # Simple dot-notation walk
        parts = key.split(".")
        for part in parts:
            if isinstance(state_data, dict) and part in state_data:
                state_data = state_data[part]
            else:
                return json.dumps({"error": f"Key '{key}' not found"}, indent=2)

    # Redact sensitive info if returning full state
    if not key and isinstance(state_data, dict):
        redacted_state = {k: ("REDACTED" if k in SENSITIVE_STATE_KEYS else v) for k, v in state_data.items()}
        return json.dumps(redacted_state, ensure_ascii=False, indent=2, default=str)

    return json.dumps(state_data, ensure_ascii=False, indent=2, default=str)


@mcp.tool()
async def get_state_history(limit: int = 10) -> str:
    """Get the history of state changes (audit trail)."""
    history = orchestrator._state.get_history(limit=limit)
    return json.dumps(
        [
            {"version": h.version, "timestamp": h.timestamp, "agent": h.agent_name, "summary": h.change_summary}
            for h in history
        ],
        indent=2,
    )


@mcp.tool()
async def rollback_system_state(version: int) -> str:
    """Rollback the shared state to a specific version."""
    success = await orchestrator._state.rollback(version)
    return json.dumps({"success": success, "version": version})


# ---- PowerShell Tools -----------------------------------------------------


@mcp.tool()
async def vo3lkr_ping() -> str:
    """Lightweight diagnostic to check if the MCP server is responsive."""
    return json.dumps(
        {
            "status": "success",
            "server": settings.mcp_server_name,
            "hint": "Use vo3lkr_doctor, vo3lkr_meta_governor, or agent tools.",
        },
        ensure_ascii=False,
        indent=2,
    )


@mcp.tool()
async def vo3lkr_doctor(install: bool = False) -> str:
    """
    Run the Vo3lk3r doctor diagnostic tool.
    Checks system health, dependencies, and configuration.
    Set install=True to attempt fixing missing components.
    """
    cmd_key = "doctor_install" if install else "doctor"
    args = ALLOWED_COMMANDS[cmd_key]

    with trace_operation("vo3lkr_doctor", {"install": install}):
        result = _run_pwsh(_resolve_repo_root(None), args)

        status = "success" if result.ok else "failure"
        return json.dumps(
            {
                "status": status,
                "exit_code": result.exit_code,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "command": " ".join(result.cmd),
            },
            ensure_ascii=False,
            indent=2,
        )


@mcp.tool()
async def vo3lkr_meta_governor(request: str) -> str:
    """
    Run the Vo3lk3r meta:governor to route or evaluate a complex request.
    Uses the logic defined in vo3lkr.ps1 meta:governor.
    """
    args = ALLOWED_COMMANDS["meta_governor"] + [request]

    with trace_operation("vo3lkr_meta_governor", {"request_len": len(request)}):
        result = _run_pwsh(_resolve_repo_root(None), args)

        status = "success" if result.ok else "failure"
        return json.dumps(
            {
                "status": status,
                "exit_code": result.exit_code,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "command": " ".join(result.cmd),
            },
            ensure_ascii=False,
            indent=2,
        )


# ---- Agent Tools -----------------------------------------------------------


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


@mcp.tool()
async def manage_stress_automation(action: str) -> str:
    """
    Manage background stress testing automation.
    Actions: 'start', 'stop', 'status'.
    """
    automation = get_stress_automation()
    if action == "start":
        await automation.start()
        return "Stress automation started."
    elif action == "stop":
        await automation.stop()
        return "Stress automation stopped."
    elif action == "status":
        status = "Active" if automation.is_running else "Inactive"
        return f"Stress automation status: {status}"
    else:
        return "Invalid action. Use 'start', 'stop', or 'status'."


if __name__ == "__main__":
    # For local testing/running

    # We can't easily start a background task with mcp.run() because it blocks.
    # However, mcp.run() uses its own event loop.
    # A better way is to start the automation when a tool is first called,
    # or use a custom startup.

    print(f"Starting {settings.mcp_server_name}...")
    mcp.run()
