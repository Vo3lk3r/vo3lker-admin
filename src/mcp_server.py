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
from src.testing.test_mode import is_smoke_mode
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
    AdsManagerAgent,
    AgentConfig,
    AutonomousToolDiagnosisAgent,
    AutopilotAgent,
    CommunityManagerAgent,
    ComplianceAgent,
    ContentProducerAgent,
    DailySummaryAgent,
    DevOpsEngineerAgent,
    DynamicReconfigAgent,
    FinanceControllerAgent,
    FunnelBuilderAgent,
    GeneralistAgent,
    GoalDecompositionAgent,
    LegalNavigatorAgent,
    MultiSwarmOrchestrator,
    PredictiveMaintenanceAgent,
    ProactiveOptimizerAgent,
    PurposeDiscoveryAgent,
    RevenueIntelligenceAgent,
    SelfReflectionAgent,
    SovereigntyAgent,
)
from src.config import settings
from src.errors import ErrorCategory, ExitCode, Vo3lk3rError, wrap_exception
from src.hotfix_engine import get_hotfix_engine
from src.testing.stress_automation import get_stress_automation

# Configure structured logging
configure_logging()
logger = structlog.get_logger()


# PHASE 130: MagicMock safety helper for tests
def is_mock(obj):
    """Detect if an object is a MagicMock or Mock from unittest.mock."""
    if obj is None:
        return False
    type_str = str(type(obj))
    return (
        "MagicMock" in type_str
        or "unittest.mock.Mock" in type_str
        or hasattr(obj, "mock_calls")
        or hasattr(obj, "return_value")
    )


# Initialize FastMCP server
mcp = FastMCP(settings.mcp_server_name)

# Initialize Orchestrator for agent execution (lazy to avoid heavy imports during tests)
_chaos_engine = None
if settings.stress_test_automation_enabled:
    from src.chaos_engine import get_chaos_engine

    _chaos_engine = get_chaos_engine()

_orchestrator_instance = None


def _build_orchestrator() -> AgentOrchestrator:
    global _orchestrator_instance
    if _orchestrator_instance is None:
        _orchestrator_instance = AgentOrchestrator(chaos_engine=_chaos_engine)
    return _orchestrator_instance


class _LazyOrchestrator:
    def __init__(self, factory):
        object.__setattr__(self, "_factory", factory)
        object.__setattr__(self, "_instance", None)

    def _get(self):
        instance = object.__getattribute__(self, "_instance")
        if instance is None:
            instance = object.__getattribute__(self, "_factory")()
            object.__setattr__(self, "_instance", instance)
        return instance

    def __getattr__(self, name):
        return getattr(self._get(), name)

    def __setattr__(self, name, value):
        if name in {"_factory", "_instance"}:
            object.__setattr__(self, name, value)
        else:
            setattr(self._get(), name, value)


orchestrator = _LazyOrchestrator(_build_orchestrator)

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
            exit_code=ExitCode.IO_ERROR,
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
            exit_code=ExitCode.CONFIG_ERROR,
            stdout="",
            stderr=f"Failed to start pwsh. Set VO3LK3R_PWSH or install PowerShell 7. Details: {e}",
            cmd=cmd,
            cwd=repo_root,
        )
    except subprocess.TimeoutExpired:
        return CmdResult(
            ok=False,
            exit_code=ExitCode.TIMEOUT_ERROR,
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
    "verify": ["verify", "-CI", "-SkipStatepack"],
    "audit": ["audit"],
}

# ---- Security Configuration ------------------------------------------------

ALLOWED_AGENTS = {
    "finance_ctrl",
    "devops",
    "legal_nav",
    "generalist",
    "content",
    "funnel",
    "tool_diagnosis",
    "dynamic_reconfig",
    "multi_swarm",
    "autopilot",
    "compliance",
    "predictive_maintenance",
    "purpose_discovery",
    "sovereignty",
    "goal_decomposition",
    "self_reflection",
    "daily_summary",
    "proactive_optimizer",
    "ads_manager",
    "community_manager",
    "revenue_intel",
}

SENSITIVE_STATE_KEYS = {
    "secrets",
    "passwords",
    "api_keys",
    "auth_tokens",
    "credentials",
}

SENSITIVE_KEY_SUBSTRINGS = {
    "secret",
    "password",
    "token",
    "api_key",
    "apikey",
    "auth",
    "credential",
    "private_key",
    "ssh",
    "stripe",
    "openai",
    "azure",
    "vault",
}

STATE_ALLOWLIST_ROOTS = {
    item.strip()
    for item in os.getenv(
        "VO3LK3R_MCP_STATE_ALLOWLIST",
        "global,health,metrics,status,performance,compliance,audit,version",
    ).split(",")
    if item.strip()
}


@dataclass(frozen=True)
class AuthStatus:
    allowed: bool
    authenticated: bool
    message: str | None = None


def _auth_status(auth_token: str | None, action: str) -> AuthStatus:
    configured = os.getenv("VO3LK3R_MCP_AUTH_TOKEN", "")
    allow_noauth = os.getenv("VO3LK3R_MCP_ALLOW_NOAUTH", "").lower() in ("1", "true", "yes")

    if configured:
        if auth_token == configured:
            return AuthStatus(True, True)
        return AuthStatus(False, False, f"Unauthorized for {action}")

    if settings.app_env == "prod" and not allow_noauth:
        return AuthStatus(False, False, f"Auth required for {action}")

    return AuthStatus(True, False)


def _auth_error(action: str, message: str) -> str:
    logger.warning("mcp_auth_failed", action=action)
    return json.dumps(
        {
            "status": "error",
            "error": message,
            "category": ErrorCategory.COMPLIANCE.name,
            "exit_code": ExitCode.COMPLIANCE_ERROR,
        },
        ensure_ascii=False,
        indent=2,
    )


def _is_sensitive_key(key: str) -> bool:
    key_lower = key.lower()
    if key_lower in SENSITIVE_STATE_KEYS:
        return True
    return any(part in key_lower for part in SENSITIVE_KEY_SUBSTRINGS)


def _redact_sensitive(data):
    if isinstance(data, dict):
        redacted = {}
        for k, v in data.items():
            if _is_sensitive_key(str(k)):
                redacted[k] = "REDACTED"
            else:
                redacted[k] = _redact_sensitive(v)
        return redacted
    if isinstance(data, list):
        return [_redact_sensitive(v) for v in data]
    return data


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


async def _ensure_agent_registered(agent_class: type, name: str, agent_type: str):
    """Helper to ensure an agent is registered in the orchestrator."""
    if name not in orchestrator._agents:
        config = AgentConfig(name=name, agent_type=agent_type)
        agent_instance = agent_class(config)
        orchestrator.register_agent(name, agent_instance, use_smart_retry=True)


async def _run_agent(agent_class: type, name: str, agent_type: str, request: str, context: dict | None = None) -> str:
    """
    Helper to run an agent with validation and error handling via AgentOrchestrator.
    """
    # Input Validation
    if not request:
        msg = "Request cannot be empty"
        logger.warning("Validation Error", error=msg)
        return json.dumps(
            {
                "status": "error",
                "error": msg,
                "category": ErrorCategory.VALIDATION.name,
                "exit_code": ExitCode.VALIDATION_ERROR,
            }
        )

    if len(request) > MAX_REQUEST_LENGTH:
        msg = f"Request too long ({len(request)} chars). Max is {MAX_REQUEST_LENGTH}"
        logger.warning("Validation Error", error=msg, length=len(request))
        return json.dumps(
            {
                "status": "error",
                "error": msg,
                "category": ErrorCategory.VALIDATION.name,
                "exit_code": ExitCode.VALIDATION_ERROR,
            }
        )

    logger.info("Starting agent execution", name=name, agent_type=agent_type)

    try:
        if is_smoke_mode():
            logger.info("Smoke test mode: returning stubbed agent response", name=name, agent_type=agent_type)
            stub_output = {"status": "completed", "calculated_deadline": None, "note": "smoke_test_stub"}
            return json.dumps(stub_output, ensure_ascii=False, indent=2)

        # Dynamic registration if needed
        await _ensure_agent_registered(agent_class, name, agent_type)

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

            # --- SELF HEALING DIAGNOSIS & HOT-FIXING ---
            diagnosis = None
            hot_fix_result = None
            if settings.self_healing_enabled and name not in ("tool_diagnosis", "dynamic_reconfig"):
                try:
                    logger.info("Attempting autonomous diagnosis", name=name)

                    # Ensure diagnosis and reconfig agents are registered
                    await _ensure_agent_registered(AutonomousToolDiagnosisAgent, "tool_diagnosis", "TOOL_DIAGNOSIS")
                    await _ensure_agent_registered(DynamicReconfigAgent, "dynamic_reconfig", "DYNAMIC_RECONFIG")

                    diag_input = {
                        "tool_name": name,
                        "last_error": str(error_msg),
                        "error_context": context or {},
                    }
                    # Use a separate orchestrator for diagnosis to avoid conflict with the main one
                    # if we are already inside a run_workflow.
                    diag_wf = await orchestrator.run_workflow(
                        workflow=["tool_diagnosis"],
                        initial_state=diag_input,
                    )
                    if diag_wf.success:
                        diagnosis = diag_wf.agent_results["tool_diagnosis"].output
                        logger.info("Diagnosis completed", diagnosis=diagnosis)

                        # --- PHASE 98: DYNAMIC HOT-FIXING ---
                        if diagnosis.get("self_healing_possible"):
                            logger.info("Attempting dynamic hot-fix", name=name)
                            # 1. Generate plan via DynamicReconfigAgent
                            reconfig_wf = await orchestrator.run_workflow(
                                workflow=["dynamic_reconfig"],
                                initial_state={"diagnosis": diagnosis, "tool_name": name, "context": context or {}},
                            )
                            if reconfig_wf.success:
                                plan = reconfig_wf.agent_results["dynamic_reconfig"].output
                                logger.info("Hot-fix plan generated", plan=plan)
                                # 2. Apply fix via HotFixEngine
                                engine = get_hotfix_engine()
                                hot_fix_result = await engine.apply_fix(diagnosis)
                                logger.info("Hot-fix applied", name=name, result=hot_fix_result)
                except Exception as diag_err:
                    logger.warning("Self-healing failed", error=str(diag_err))
                    import traceback

                    logger.debug("Self-healing traceback", traceback=traceback.format_exc())

            # Determine error category and exit code
            category = ErrorCategory.RUNTIME
            exit_code = ExitCode.RUNTIME_ERROR

            # PHASE 130: Protect against MagicMock in error_msg
            error_str = str(error_msg)

            if is_mock(error_msg):
                category = ErrorCategory.RUNTIME
                exit_code = ExitCode.RUNTIME_ERROR
            elif isinstance(error_msg, Vo3lk3rError):
                category = error_msg.category
                exit_code = error_msg.exit_code
            elif "validation" in error_str.lower():
                category = ErrorCategory.VALIDATION
                exit_code = ExitCode.VALIDATION_ERROR
            elif "config" in error_str.lower():
                category = ErrorCategory.CONFIG
                exit_code = ExitCode.CONFIG_ERROR
            elif "io" in error_str.lower():
                category = ErrorCategory.IO
                exit_code = ExitCode.IO_ERROR
            elif "timeout" in error_str.lower():
                category = ErrorCategory.TIMEOUT
                exit_code = ExitCode.TIMEOUT_ERROR

            logger.error("Agent execution failed", name=name, error=error_msg)
            return json.dumps(
                {
                    "status": "failure",
                    "error": error_str,
                    "category": category.name,
                    "exit_code": exit_code,
                    "diagnosis": diagnosis,
                    "hot_fix": hot_fix_result,
                }
            )

    except Exception as e:
        wrapped = wrap_exception(e, f"Unexpected error in agent orchestration: {e}")
        logger.exception("Unexpected error in agent orchestration", name=name)
        return json.dumps(
            {
                "status": "system_error",
                "error": str(wrapped.message),
                "category": wrapped.category.name,
                "exit_code": wrapped.exit_code,
            }
        )


@mcp.tool()
async def get_system_integrity(
    repo_root: str | None = None,
    auth_token: str | None = None,
) -> str:
    """
    Check the overall system integrity and structural health.
    """
    auth = _auth_status(auth_token, "get_system_integrity")
    if not auth.allowed:
        return _auth_error("get_system_integrity", auth.message or "Unauthorized")

    with trace_operation("get_system_integrity"):
        root = _resolve_repo_root(repo_root)
        script = os.path.join(root, "src", "setup_check.py")
        py = os.path.join(root, ".venv", "Scripts", "python.exe")
        if not os.path.isfile(py):
            py = "python"

        logger.info("Running setup check for integrity")
        try:
            p = subprocess.run(
                [py, script],
                cwd=root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
            )
            return json.dumps(
                {
                    "status": "success" if p.returncode == 0 else "failure",
                    "exit_code": p.returncode,
                    "output": p.stdout.strip(),
                    "error": p.stderr.strip() if p.returncode != 0 else None,
                },
                ensure_ascii=False,
                indent=2,
            )
        except Exception as e:
            return json.dumps({"status": "error", "error": str(e)})


@mcp.tool()
async def run_system_command(
    command: str,
    repo_root: str | None = None,
    auth_token: str | None = None,
) -> str:
    """
    Execute an authorized vo3lkr system command (e.g., doctor, verify, audit).

    Args:
        command: The command name to execute (doctor, verify, audit, meta_governor).
        repo_root: Optional custom repository root path.
    """
    auth = _auth_status(auth_token, f"run_system_command:{command}")
    if not auth.allowed:
        return _auth_error(f"run_system_command:{command}", auth.message or "Unauthorized")

    if command not in ALLOWED_COMMANDS:
        return json.dumps(
            {
                "status": "error",
                "error": f"Command '{command}' is not in the allowed list: {list(ALLOWED_COMMANDS.keys())}",
                "category": ErrorCategory.COMPLIANCE.name,
                "exit_code": ExitCode.COMPLIANCE_ERROR,
            }
        )

    with trace_operation("run_system_command", {"command": command}):
        root = _resolve_repo_root(repo_root)
        args = ALLOWED_COMMANDS[command]

        logger.info("Executing system command", command=command, args=args)
        result = _run_pwsh(root, args)

        return json.dumps(
            {
                "status": "success" if result.ok else "failure",
                "exit_code": result.exit_code,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "command": " ".join(result.cmd),
            },
            ensure_ascii=False,
            indent=2,
        )


@mcp.tool()
async def execute_workflow(
    agents: list[str],
    initial_state_json: str | None = None,
    auth_token: str | None = None,
) -> str:
    """
    Execute a complex multi-agent workflow with dependency resolution.

    Args:
        agents: List of agent names to include in the workflow.
        initial_state_json: Optional JSON string for initial state.
    """
    auth = _auth_status(auth_token, "execute_workflow")
    if not auth.allowed:
        return _auth_error("execute_workflow", auth.message or "Unauthorized")

    # Security check: Validate agents
    forbidden = [a for a in agents if a not in ALLOWED_AGENTS]
    if forbidden:
        logger.warning("Unauthorized agent requested in workflow", forbidden=forbidden)
        return json.dumps(
            {
                "status": "error",
                "error": f"Unauthorized agents requested: {forbidden}",
                "category": ErrorCategory.COMPLIANCE.name,
                "exit_code": ExitCode.COMPLIANCE_ERROR,
            }
        )

    with trace_operation("execute_workflow", {"agents_count": len(agents)}):
        initial_state = await _parse_context(initial_state_json)
        logger.info("Starting multi-agent workflow", agents=agents)

        try:
            workflow_result = await orchestrator.run_workflow(workflow=agents, initial_state=initial_state)

            status = "success" if workflow_result.success else "failure"

            # Error mapping for workflow level
            category = ErrorCategory.UNKNOWN.name
            exit_code = ExitCode.GENERAL_ERROR

            if not workflow_result.success:
                category = ErrorCategory.RUNTIME.name
                exit_code = ExitCode.RUNTIME_ERROR

                if is_mock(workflow_result.error):
                    category = ErrorCategory.RUNTIME.name
                    exit_code = ExitCode.RUNTIME_ERROR
                elif workflow_result.error and "validation" in str(workflow_result.error).lower():
                    category = ErrorCategory.VALIDATION.name
                    exit_code = ExitCode.VALIDATION_ERROR

            return json.dumps(
                {
                    "status": status,
                    "success": workflow_result.success,
                    "results": {name: res.output for name, res in workflow_result.agent_results.items()},
                    "error": str(workflow_result.error) if workflow_result.error else None,
                    "category": category,
                    "exit_code": exit_code,
                    "duration": workflow_result.total_duration_seconds,
                },
                ensure_ascii=False,
                indent=2,
            )

        except Exception as e:
            wrapped = wrap_exception(e, "Workflow execution failed")
            logger.exception("Workflow execution failed")
            return json.dumps(
                {
                    "status": "error",
                    "error": str(wrapped.message),
                    "category": wrapped.category.name,
                    "exit_code": wrapped.exit_code,
                }
            )


@mcp.tool()
async def dry_run_workflow(agents: list[str], auth_token: str | None = None) -> str:
    """Validate a workflow without executing it."""
    auth = _auth_status(auth_token, "dry_run_workflow")
    if not auth.allowed:
        return _auth_error("dry_run_workflow", auth.message or "Unauthorized")

    result = orchestrator.dry_run_workflow(agents)
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
async def inspect_state(key: str | None = None, auth_token: str | None = None) -> str:
    """
    Inspect the current shared state of the system.
    If key is provided, returns only that nested state (dot notation).
    """
    with trace_operation("inspect_state", {"key": key or "root"}):
        auth = _auth_status(auth_token, "inspect_state")
        if not auth.allowed:
            return _auth_error("inspect_state", auth.message or "Unauthorized")

        state_data = orchestrator.get_state()
        if key:
            root_key = key.split(".")[0]
            if not auth.authenticated and root_key not in STATE_ALLOWLIST_ROOTS:
                logger.warning("Attempted access to non-allowlisted state key", key=key)
                return json.dumps({"error": "Access to state key denied"}, indent=2)
            if not auth.authenticated and _is_sensitive_key(root_key):
                logger.warning("Attempted access to sensitive state key", key=key)
                return json.dumps({"error": "Access to sensitive state denied"}, indent=2)

            # Simple dot-notation walk
            parts = key.split(".")
            for part in parts:
                if isinstance(state_data, dict) and part in state_data:
                    state_data = state_data[part]
                else:
                    return json.dumps({"error": f"Key '{key}' not found"}, indent=2)
        else:
            if not auth.authenticated and isinstance(state_data, dict):
                state_data = {k: v for k, v in state_data.items() if k in STATE_ALLOWLIST_ROOTS}

        return json.dumps(_redact_sensitive(state_data), ensure_ascii=False, indent=2, default=str)


@mcp.tool()
async def get_state_history(limit: int = 10, auth_token: str | None = None) -> str:
    """Get the history of state changes (audit trail)."""
    with trace_operation("get_state_history", {"limit": limit}):
        auth = _auth_status(auth_token, "get_state_history")
        if not auth.allowed:
            return _auth_error("get_state_history", auth.message or "Unauthorized")

        history = orchestrator._state.get_history(limit=limit)
        return json.dumps(
            [
                {"version": h.version, "timestamp": h.timestamp, "agent": h.agent_name, "summary": h.change_summary}
                for h in history
            ],
            indent=2,
        )


@mcp.tool()
async def rollback_system_state(version: int, auth_token: str | None = None) -> str:
    """Rollback the shared state to a specific version."""
    with trace_operation("rollback_system_state", {"version": version}):
        auth = _auth_status(auth_token, "rollback_system_state")
        if not auth.allowed:
            return _auth_error("rollback_system_state", auth.message or "Unauthorized")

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
async def vo3lkr_doctor(install: bool = False, auth_token: str | None = None) -> str:
    """
    Run the Vo3lk3r doctor diagnostic tool.
    Checks system health, dependencies, and configuration.
    Set install=True to attempt fixing missing components.
    """
    auth = _auth_status(auth_token, "vo3lkr_doctor")
    if not auth.allowed:
        return _auth_error("vo3lkr_doctor", auth.message or "Unauthorized")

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
async def vo3lkr_meta_governor(request: str, auth_token: str | None = None) -> str:
    """
    Run the Vo3lk3r meta:governor to route or evaluate a complex request.
    Uses the logic defined in vo3lkr.ps1 meta:governor.
    """
    auth = _auth_status(auth_token, "vo3lkr_meta_governor")
    if not auth.allowed:
        return _auth_error("vo3lkr_meta_governor", auth.message or "Unauthorized")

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
async def consult_legal(request: str, context_json: str | None = None, auth_token: str | None = None) -> str:
    """
    Consult the Legal Navigator agent for 'BEHOERDEN' or legal tasks.
    Validates deadlines and provides actionable steps.
    """
    with trace_operation("consult_legal", {"request_len": len(request)}):
        auth = _auth_status(auth_token, "consult_legal")
        if not auth.allowed:
            return _auth_error("consult_legal", auth.message or "Unauthorized")

        ctx = await _parse_context(context_json)
        ctx["meta_config"] = META_CONFIG
        return await _run_agent(LegalNavigatorAgent, "legal_nav", "LEGAL_NAVIGATOR", request, context=ctx)


@mcp.tool()
async def consult_finance(request: str, context_json: str | None = None, auth_token: str | None = None) -> str:
    """
    Consult the Finance Controller agent for 'FINANZEN' or budget tasks.
    Checks amounts and categories for approval.
    """
    with trace_operation("consult_finance", {"request_len": len(request)}):
        auth = _auth_status(auth_token, "consult_finance")
        if not auth.allowed:
            return _auth_error("consult_finance", auth.message or "Unauthorized")

        ctx = await _parse_context(context_json)
        ctx["meta_config"] = META_CONFIG
        return await _run_agent(FinanceControllerAgent, "finance_ctrl", "FINANCE_CONTROLLER", request, context=ctx)


@mcp.tool()
async def run_devops_task(request: str, context_json: str | None = None, auth_token: str | None = None) -> str:
    """
    Execute technical tasks via the DevOps Engineer agent.
    Handles deployments, fixes, and diagnostics.
    """
    with trace_operation("run_devops_task", {"request_len": len(request)}):
        auth = _auth_status(auth_token, "run_devops_task")
        if not auth.allowed:
            return _auth_error("run_devops_task", auth.message or "Unauthorized")

        ctx = await _parse_context(context_json)
        ctx["meta_config"] = META_CONFIG
        return await _run_agent(DevOpsEngineerAgent, "devops", "DEVOPS_ENGINEER", request, context=ctx)


@mcp.tool()
async def run_multi_swarm_goal(goal: str, context_json: str | None = None, auth_token: str | None = None) -> str:
    """
    Execute a massive, multi-domain goal using the Multi-Swarm Orchestrator.
    This handles decomposition, parallel swarm execution, and singularity phases.
    """
    with trace_operation("run_multi_swarm_goal", {"goal_len": len(goal)}):
        auth = _auth_status(auth_token, "run_multi_swarm_goal")
        if not auth.allowed:
            return _auth_error("run_multi_swarm_goal", auth.message or "Unauthorized")

        ctx = await _parse_context(context_json)
        ctx["goal"] = goal  # MultiSwarmOrchestrator expects 'goal'
        return await _run_agent(MultiSwarmOrchestrator, "multi_swarm", "MULTI_SWARM_ORCHESTRATOR", goal, context=ctx)


@mcp.tool()
async def generate_content(request: str, context_json: str | None = None, auth_token: str | None = None) -> str:
    """
    Generate content via the Content Producer agent.
    Supports TikTok, LinkedIn, and Blog formats.
    """
    with trace_operation("generate_content", {"request_len": len(request)}):
        auth = _auth_status(auth_token, "generate_content")
        if not auth.allowed:
            return _auth_error("generate_content", auth.message or "Unauthorized")

        ctx = await _parse_context(context_json)
        ctx["meta_config"] = META_CONFIG
        return await _run_agent(ContentProducerAgent, "content", "CONTENT_PRODUCER", request, context=ctx)


@mcp.tool()
async def optimize_funnel(request: str, context_json: str | None = None, auth_token: str | None = None) -> str:
    """
    Optimize sales funnels via the Funnel Builder agent.
    Projects conversion rates and leads.
    """
    with trace_operation("optimize_funnel", {"request_len": len(request)}):
        auth = _auth_status(auth_token, "optimize_funnel")
        if not auth.allowed:
            return _auth_error("optimize_funnel", auth.message or "Unauthorized")

        ctx = await _parse_context(context_json)
        ctx["meta_config"] = META_CONFIG
        return await _run_agent(FunnelBuilderAgent, "funnel", "FUNNEL_BUILDER", request, context=ctx)


@mcp.tool()
async def consult_legal_navigator(
    request: str,
    context_json: str | None = None,
    auth_token: str | None = None,
) -> str:
    """
    Consult the Legal Navigator agent for legal inquiries and 'BEHOERDEN' category tasks.
    Handles social law, tenancy law, and existing legal cases.
    """
    with trace_operation("consult_legal_navigator", {"request_len": len(request)}):
        auth = _auth_status(auth_token, "consult_legal_navigator")
        if not auth.allowed:
            return _auth_error("consult_legal_navigator", auth.message or "Unauthorized")

        ctx = await _parse_context(context_json)
        return await _run_agent(LegalNavigatorAgent, "legal_nav", "LEGAL_NAV", request, context=ctx)


@mcp.tool()
async def consult_generalist(request: str, context_json: str | None = None, auth_token: str | None = None) -> str:
    """
    Consult the Generalist agent for unclassified queries.
    Provides analysis and general responses.
    """
    with trace_operation("consult_generalist", {"request_len": len(request)}):
        auth = _auth_status(auth_token, "consult_generalist")
        if not auth.allowed:
            return _auth_error("consult_generalist", auth.message or "Unauthorized")

        ctx = await _parse_context(context_json)
        ctx["meta_config"] = META_CONFIG
        return await _run_agent(GeneralistAgent, "generalist", "GENERALIST", request, context=ctx)


@mcp.tool()
async def diagnose_mcp_failure(
    tool_name: str,
    error_message: str,
    context_json: str | None = None,
    auth_token: str | None = None,
) -> str:
    """
    Diagnose a failure in an MCP tool using the Autonomous Tool Diagnosis agent.
    Provides root cause analysis and suggested self-healing actions.
    """
    with trace_operation("diagnose_mcp_failure", {"tool": tool_name}):
        auth = _auth_status(auth_token, "diagnose_mcp_failure")
        if not auth.allowed:
            return _auth_error("diagnose_mcp_failure", auth.message or "Unauthorized")

        ctx = await _parse_context(context_json)
        return await _run_agent(
            AutonomousToolDiagnosisAgent,
            "tool_diagnosis",
            "TOOL_DIAGNOSIS",
            error_message,
            context={"tool_name": tool_name, "error_context": ctx},
        )


@mcp.tool()
async def run_autopilot(
    input_path: str,
    output_dir: str = "output",
    dry_run: bool = False,
    auth_token: str | None = None,
) -> str:
    """
    Run the automation pipeline via the Autopilot agent.
    """
    with trace_operation("run_autopilot", {"input": input_path}):
        auth = _auth_status(auth_token, "run_autopilot")
        if not auth.allowed:
            return _auth_error("run_autopilot", auth.message or "Unauthorized")

        ctx = {"input_path": input_path, "output_dir": output_dir, "dry_run": dry_run}
        return await _run_agent(AutopilotAgent, "autopilot", "AUTOPILOT", "Run automation", context=ctx)


@mcp.tool()
async def run_compliance_check(
    from_date: str | None = None,
    to_date: str | None = None,
    auth_token: str | None = None,
) -> str:
    """
    Generate a compliance snapshot via the Compliance agent.
    """
    with trace_operation("run_compliance_check"):
        auth = _auth_status(auth_token, "run_compliance_check")
        if not auth.allowed:
            return _auth_error("run_compliance_check", auth.message or "Unauthorized")

        ctx = {"from_date": from_date, "to_date": to_date}
        return await _run_agent(ComplianceAgent, "compliance", "COMPLIANCE", "Run compliance check", context=ctx)


@mcp.tool()
async def run_goal_decomposition(goal: str, auth_token: str | None = None) -> str:
    """
    Decompose a high-level goal into an executable DAG plan using the GoalDecompositionAgent.
    """
    with trace_operation("run_goal_decomposition", {"goal": goal}):
        auth = _auth_status(auth_token, "run_goal_decomposition")
        if not auth.allowed:
            return _auth_error("run_goal_decomposition", auth.message or "Unauthorized")

        return await _run_agent(
            GoalDecompositionAgent, "goal_decomposition", "GOAL_ARCHITECT", "Decompose goal", context={"goal": goal}
        )


@mcp.tool()
async def run_self_reflection(scope: str = "general", time_range: str = "24h", auth_token: str | None = None) -> str:
    """
    Perform a deep self-reflection on user activity and system history via the SelfReflectionAgent.
    """
    with trace_operation("run_self_reflection", {"scope": scope}):
        auth = _auth_status(auth_token, "run_self_reflection")
        if not auth.allowed:
            return _auth_error("run_self_reflection", auth.message or "Unauthorized")

        ctx = {"scope": scope, "time_range": time_range}
        return await _run_agent(
            SelfReflectionAgent, "self_reflection", "SELF_REFLECTION", "Perform self-reflection", context=ctx
        )


@mcp.tool()
async def run_daily_summary(time_range: str = "24h", auth_token: str | None = None) -> str:
    """
    Generate a holistic daily strategic synthesis and optimization report via the DailySummaryAgent.
    """
    with trace_operation("run_daily_summary", {"time_range": time_range}):
        auth = _auth_status(auth_token, "run_daily_summary")
        if not auth.allowed:
            return _auth_error("run_daily_summary", auth.message or "Unauthorized")

    ctx = {"time_range": time_range}
    return await _run_agent(
        DailySummaryAgent, "daily_summary", "DAILY_STRATEGIST", "Generate daily summary", context=ctx
    )


@mcp.tool()
async def run_proactive_optimizer(reflection_data: str, auth_token: str | None = None) -> str:
    """
    Identify and propose proactive optimization workflows via the ProactiveOptimizerAgent.
    """
    with trace_operation("run_proactive_optimizer"):
        auth = _auth_status(auth_token, "run_proactive_optimizer")
        if not auth.allowed:
            return _auth_error("run_proactive_optimizer", auth.message or "Unauthorized")

    ctx = {"reflection_data": reflection_data}
    return await _run_agent(
        ProactiveOptimizerAgent, "proactive_optimizer", "PROACTIVE_OPTIMIZER", "Propose optimization", context=ctx
    )


@mcp.tool()
async def run_ads_manager(request: str, auto_launch: bool = False, auth_token: str | None = None) -> str:
    """
    Manage paid advertising campaigns (Meta/Google Ads) via the AdsManager agent.
    """
    with trace_operation("run_ads_manager", {"request": request}):
        auth = _auth_status(auth_token, "run_ads_manager")
        if not auth.allowed:
            return _auth_error("run_ads_manager", auth.message or "Unauthorized")

        ctx = {"request": request, "auto_launch": auto_launch}
        return await _run_agent(AdsManagerAgent, "ads_manager", "ADS_MGR", "Manage ads", context=ctx)


@mcp.tool()
async def run_community_manager(request: str, auth_token: str | None = None) -> str:
    """
    Handle community engagement and social monitoring via the CommunityManager agent.
    """
    with trace_operation("run_community_manager", {"request": request}):
        auth = _auth_status(auth_token, "run_community_manager")
        if not auth.allowed:
            return _auth_error("run_community_manager", auth.message or "Unauthorized")

        ctx = {"request": request}
        return await _run_agent(
            CommunityManagerAgent, "community_manager", "COMMUNITY_MGR", "Manage community", context=ctx
        )


@mcp.tool()
async def run_revenue_intel(request: str, auth_token: str | None = None) -> str:
    """
    Perform ROI analysis and revenue forecasting via the RevenueIntelligence agent.
    """
    with trace_operation("run_revenue_intel", {"request": request}):
        auth = _auth_status(auth_token, "run_revenue_intel")
        if not auth.allowed:
            return _auth_error("run_revenue_intel", auth.message or "Unauthorized")

        ctx = {"request": request}
        return await _run_agent(RevenueIntelligenceAgent, "revenue_intel", "REV_INTEL", "Analyze revenue", context=ctx)


@mcp.tool()
async def predict_maintenance(request: str, auth_token: str | None = None) -> str:
    """
    Predict system maintenance needs via the Predictive Maintenance agent.
    """
    with trace_operation("predict_maintenance"):
        auth = _auth_status(auth_token, "predict_maintenance")
        if not auth.allowed:
            return _auth_error("predict_maintenance", auth.message or "Unauthorized")

        return await _run_agent(PredictiveMaintenanceAgent, "predictive_maintenance", "PREDICTIVE_MAINTENANCE", request)


@mcp.tool()
async def discover_purpose(request: str, auth_token: str | None = None) -> str:
    """
    Discover system purpose and alignment via the Purpose Discovery agent.
    """
    with trace_operation("discover_purpose"):
        auth = _auth_status(auth_token, "discover_purpose")
        if not auth.allowed:
            return _auth_error("discover_purpose", auth.message or "Unauthorized")

        return await _run_agent(PurposeDiscoveryAgent, "purpose_discovery", "PURPOSE_DISCOVERY", request)


@mcp.tool()
async def verify_sovereignty(request: str, auth_token: str | None = None) -> str:
    """
    Verify system sovereignty and autonomy via the Sovereignty agent.
    """
    with trace_operation("verify_sovereignty"):
        auth = _auth_status(auth_token, "verify_sovereignty")
        if not auth.allowed:
            return _auth_error("verify_sovereignty", auth.message or "Unauthorized")

        return await _run_agent(SovereigntyAgent, "sovereignty", "SOVEREIGNTY", request)


@mcp.tool()
async def manage_stress_automation(action: str, auth_token: str | None = None) -> str:
    """
    Manage background stress testing automation.
    Actions: 'start', 'stop', 'status'.
    """
    auth = _auth_status(auth_token, "manage_stress_automation")
    if not auth.allowed:
        return _auth_error("manage_stress_automation", auth.message or "Unauthorized")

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

    if (
        settings.app_env == "prod"
        and not os.getenv("VO3LK3R_MCP_AUTH_TOKEN")
        and not os.getenv("VO3LK3R_MCP_ALLOW_NOAUTH")
    ):
        logger.error("mcp_auth_required", message="Set VO3LK3R_MCP_AUTH_TOKEN or VO3LK3R_MCP_ALLOW_NOAUTH=1")

    host = os.getenv("VO3LK3R_MCP_HOST", "127.0.0.1")
    port_raw = os.getenv("VO3LK3R_MCP_PORT", "")
    kwargs: dict[str, object] = {}
    if host:
        kwargs["host"] = host
    if port_raw:
        try:
            kwargs["port"] = int(port_raw)
        except ValueError:
            logger.warning("mcp_port_invalid", value=port_raw)

    try:
        mcp.run(**kwargs)
    except TypeError:
        # Fallback for older FastMCP versions without host/port args.
        mcp.run()
