from __future__ import annotations

import datetime as dt
import json
import logging
import os
import re
import socket
import subprocess
import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

try:
    import psutil  # type: ignore
except Exception:
    psutil = None

APPROVAL_TOKEN = "APPROVE_DESTRUCTIVE_STEP"
ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
MONITORING_DIR = ROOT / "01_CORE" / "monitoring"
APP_DIR = MONITORING_DIR / "app"
STATIC_DIR = APP_DIR / "static"
DASHBOARD_FILE = STATIC_DIR / "dashboard.html"

QUEUE_DIR = ROOT / "01_CORE" / "queue"
QUEUE_FILE = QUEUE_DIR / "queue.json"
RUNNERS_DIR = ROOT / "01_CORE" / "runners"
RUNNERS_FILE = RUNNERS_DIR / "runners.json"
TRUST_DIR = ROOT / "01_CORE" / "trust"
TRUST_FILE = TRUST_DIR / "trust.json"
SYSTEM_MAP_DIR = ROOT / "01_CORE" / "system_map"
SYSTEM_MAP_FILE = SYSTEM_MAP_DIR / "system_map.json"
SYSTEM_ARCH_FILE = SYSTEM_MAP_DIR / "system_architecture.json"
SYSTEM_AUDIT_FILE = SYSTEM_MAP_DIR / "system_audit.json"
MCP_DIR = ROOT / "01_CORE" / "mcp"
MCP_REGISTRY_FILE = MCP_DIR / "mcp_registry.json"
MCP_STATUS_FILE = MCP_DIR / "logs" / "mcp_status.json"
CLUSTER_DIR = ROOT / "01_CORE" / "cluster"
CLUSTER_CONFIG_FILE = CLUSTER_DIR / "cluster_config.json"
NODE_REGISTRY_FILE = CLUSTER_DIR / "node_registry.json"
AGENTS_DIR = ROOT / "01_CORE" / "agents"
AGENTS_FILE = AGENTS_DIR / "agents.json"
PATCHSETS_DIR = ROOT / "01_CORE" / "patchsets"
GOVERNOR_DIR = ROOT / "01_CORE" / "governor"
GOVERNOR_STATUS_FILE = GOVERNOR_DIR / "status.json"
IMPROVEMENT_PLAN_FILE = GOVERNOR_DIR / "improvement_plan.json"
BRAIN_DIR = ROOT / "01_CORE" / "brain"
BRAIN_STATUS_FILE = BRAIN_DIR / "status.json"
BRAIN_DECISIONS_FILE = BRAIN_DIR / "decisions.json"
MEMORY_DIR = ROOT / "01_CORE" / "memory"
MEMORY_SYSTEM_EVENTS_FILE = MEMORY_DIR / "system_events.json"
MEMORY_DECISION_HISTORY_FILE = MEMORY_DIR / "decision_history.json"
MEMORY_TASK_HISTORY_FILE = MEMORY_DIR / "task_history.json"
WORLD_MODEL_DIR = ROOT / "01_CORE" / "world_model"
WORLD_STATE_FILE = WORLD_MODEL_DIR / "world_state.json"
WORLD_GRAPH_FILE = WORLD_MODEL_DIR / "world_graph.json"
WORLD_PROJECT_GRAPH_FILE = WORLD_MODEL_DIR / "project_graph.json"
WORLD_BUSINESS_GRAPH_FILE = WORLD_MODEL_DIR / "business_graph.json"
WORLD_MEMORY_FILE = WORLD_MODEL_DIR / "world_memory.json"
REALITY_DIR = ROOT / "01_CORE" / "reality_engine"
REALITY_GOALS_FILE = REALITY_DIR / "goals.json"
REALITY_STRATEGY_FILE = REALITY_DIR / "strategy.json"
REALITY_FINANCE_FILE = REALITY_DIR / "finance.json"
PRIME_DIR = ROOT / "01_CORE" / "prime_directive"
PRIME_STATUS_FILE = PRIME_DIR / "status.json"
PRIME_GOALS_FILE = PRIME_DIR / "goals.json"
PRIME_RULES_FILE = PRIME_DIR / "system_rules.json"
CONTROL_MATRIX_DIR = ROOT / "01_CORE" / "control_matrix"
CONTROL_MATRIX_DASHBOARD_FILE = CONTROL_MATRIX_DIR / "dashboard.html"
CONTROL_MATRIX_STATUS_FILE = CONTROL_MATRIX_DIR / "system_status.json"
CONTROL_MATRIX_AGENTS_FILE = CONTROL_MATRIX_DIR / "agent_monitor.json"
CONTROL_MATRIX_ACTIVITY_FILE = CONTROL_MATRIX_DIR / "activity_stream.json"
CONTROL_MATRIX_ALERTS_FILE = CONTROL_MATRIX_DIR / "alerts.json"
DEV_AGENT_DIR = ROOT / "01_CORE" / "dev_agent"
DEV_AGENT_DATA_DIR = DEV_AGENT_DIR / "data"
CONTROL_CENTER_DIR = ROOT / "01_CORE" / "control_center"
CONTROL_CENTER_MANIFEST_FILE = CONTROL_CENTER_DIR / "control_center_manifest.json"
CONTROL_CENTER_MANIFEST_LATEST_FILE = DEV_AGENT_DATA_DIR / "control_center_manifest_latest.json"
DEV_AGENT_RECOVERY_LATEST_FILE = DEV_AGENT_DATA_DIR / "recovery_latest.json"
DEV_AGENT_VERIFY_LATEST_FILE = DEV_AGENT_DATA_DIR / "verify_latest.json"
DEV_AGENT_PROBE_LATEST_FILE = DEV_AGENT_DATA_DIR / "control_center_probe_latest.json"
DEV_AGENT_RECOVERY_REPORT_FILE = DEV_AGENT_DATA_DIR / "recovery_report.json"
DEV_AGENT_VERIFY_REPORT_JSON_FILE = DEV_AGENT_DATA_DIR / "verify_report.json"
DEV_AGENT_VERIFY_REPORT_MD_FILE = DEV_AGENT_DATA_DIR / "verify_report.md"
DEV_AGENT_HISTORY_FILE = DEV_AGENT_DATA_DIR / "history.jsonl"
CONTROL_CENTER_DIAGNOSE_LATEST_FILE = DEV_AGENT_DATA_DIR / "control_center_diagnose_latest.json"
KEY_HEALTH_OUT_DIR = ROOT / "tools" / "healthcheck" / "out"
HEALTHCHECK_REPORT_ROOTS = [
    ROOT / "04_OUTPUT" / "output" / "task_logs" / "healthcheck",
    ROOT / "output" / "task_logs" / "healthcheck",
]
AGENT_FACTORY_DIR = ROOT / "01_CORE" / "agent_factory"
AGENT_TEMPLATES_DIR = ROOT / "01_CORE" / "agent_templates"
AGENT_REGISTRY_DIR = ROOT / "01_CORE" / "agent_registry"
AGENT_TESTS_DIR = ROOT / "01_CORE" / "agent_tests"
AGENT_DEPLOY_DIR = ROOT / "01_CORE" / "agent_deploy"
AGENT_FACTORY_DASHBOARD_FILE = AGENT_FACTORY_DIR / "factory_dashboard.html"
AGENT_REGISTRY_FILE = AGENT_REGISTRY_DIR / "registry.json"
AGENT_STATUS_FILE = AGENT_REGISTRY_DIR / "status.json"
AGENT_ACTIVITY_FILE = AGENT_FACTORY_DIR / "activity.json"
AGENT_REQUESTS_FILE = AGENT_FACTORY_DIR / "agent_requests.json"
COMMAND_LANGUAGE_DIR = ROOT / "01_CORE" / "command_language"
COMMAND_SCHEMA_FILE = COMMAND_LANGUAGE_DIR / "command_schema.json"
COMMAND_HELP_FILE = COMMAND_LANGUAGE_DIR / "help.md"
CIV_DIR = ROOT / "01_CORE" / "civilization"
CIV_ORG_FILE = CIV_DIR / "org" / "org_model.json"
CIV_ROLES_FILE = CIV_DIR / "roles" / "roles.json"
CIV_WORKFLOWS_FILE = CIV_DIR / "workflows" / "workflows.json"
CIV_TICKETS_FILE = CIV_DIR / "tickets" / "tickets.json"
CIV_VIOLATIONS_FILE = CIV_DIR / "governance" / "violations.json"
CIV_SCOREBOARD_FILE = CIV_DIR / "incentives" / "scoreboard.json"

LOGS_DIR = MONITORING_DIR / "logs"
PORT_FILE = LOGS_DIR / "port.txt"
COMMAND_LOG_FILE = LOGS_DIR / "command_log.json"
RUNTIME_LOG_FILE = LOGS_DIR / "control_center_runtime.log"
TELEMETRY_LOGS_DIR = ROOT / "telemetry" / "logs"

LOG_ALLOWLIST = {
    "server": LOGS_DIR / "server.log",
    "healthcheck": LOGS_DIR / "healthcheck.log",
    "runner": LOGS_DIR / "runner.log",
    "self_heal": LOGS_DIR / "self_heal.log",
    "recovery": LOGS_DIR / "recovery.log",
    "task_scheduler": LOGS_DIR / "task_scheduler.log",
    "system_map": LOGS_DIR / "system_map.log",
    "autopilot": LOGS_DIR / "autopilot.log",
    "repair": LOGS_DIR / "repair.log",
    "cluster": LOGS_DIR / "cluster.log",
    "agent_factory": LOGS_DIR / "agent_factory.log",
    "agent_creation": LOGS_DIR / "agent_creation.log",
    "agent_tests": LOGS_DIR / "agent_tests.log",
    "agent_deploy": LOGS_DIR / "agent_deploy.log",
    "civ_engine": LOGS_DIR / "civ_engine.log",
    "civ_governance": LOGS_DIR / "civ_governance.log",
    "civ_workflows": LOGS_DIR / "civ_workflows.log",
    "sandbox": LOGS_DIR / "sandbox.log",
}

ACTION_ALLOWLIST: dict[str, dict[str, Any]] = {
    "queue_worker_once": {
        "script": ROOT / "01_CORE" / "queue" / "queue_worker.ps1",
        "destructive": False,
    },
    "autopilot_cycle_once": {
        "script": ROOT / "05_SCRIPTS" / "vo3lkr_autopilot_once.ps1",
        "destructive": False,
    },
    "healthcheck": {
        "script": ROOT / "01_CORE" / "monitoring" / "scripts" / "healthcheck.ps1",
        "destructive": False,
    },
    "start_dashboard": {
        "script": ROOT / "01_CORE" / "monitoring" / "scripts" / "start_dashboard.ps1",
        "destructive": False,
    },
    "stop_dashboard": {
        "script": ROOT / "01_CORE" / "monitoring" / "scripts" / "stop_dashboard.ps1",
        "destructive": False,
    },
    "control_center_manifest": {
        "script": ROOT / "run_control_center_manifest.ps1",
        "destructive": False,
    },
    "dev_agent_recover": {
        "script": ROOT / "run_dev_agent_recover.ps1",
        "destructive": False,
    },
    "control_center_probe": {
        "script": ROOT / "run_control_center_http_probe.ps1",
        "destructive": False,
    },
    "control_center_diagnose": {
        "script": ROOT / "run_control_center_diagnose.ps1",
        "destructive": False,
    },
    "control_center_stabilize": {
        "script": ROOT / "run_control_center_stabilize.ps1",
        "destructive": False,
    },
    "key_health": {
        "script": ROOT / "run_key_health.ps1",
        "destructive": False,
    },
}

logger = logging.getLogger("vo3lkr_control_center")
if not logger.handlers:
    logger.setLevel(logging.INFO)
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(handler)

_resolved_app_dir = APP_DIR.resolve()
_resolved_static_dir = STATIC_DIR.resolve()
if _resolved_static_dir.parent != _resolved_app_dir or _resolved_static_dir.name != "static":
    raise RuntimeError("Static-Verzeichnis muss strikt unter 01_CORE/monitoring/app/static liegen.")

app = FastAPI(title="Vo3lk3r AI OS Builder v7", version="7.0.0")
app.mount("/static", StaticFiles(directory=str(_resolved_static_dir)), name="static")


@app.on_event("startup")
async def _on_startup() -> None:
    _log_runtime_event("app_startup", pid=os.getpid())


@app.on_event("shutdown")
async def _on_shutdown() -> None:
    _log_runtime_event("app_shutdown", pid=os.getpid())


@app.exception_handler(Exception)
async def _handle_unexpected_exception(request: Request, exc: Exception) -> JSONResponse:
    _log_runtime_event(
        "request_exception",
        pid=os.getpid(),
        method=request.method,
        path=str(request.url.path),
        error_type=type(exc).__name__,
        error=str(exc),
    )
    logger.exception("Unhandled request exception path=%s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "internal_server_error"})

if str(CONTROL_MATRIX_DIR) not in sys.path:
    sys.path.insert(0, str(CONTROL_MATRIX_DIR))
if str(COMMAND_LANGUAGE_DIR) not in sys.path:
    sys.path.insert(0, str(COMMAND_LANGUAGE_DIR))
if str(AGENT_DEPLOY_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DEPLOY_DIR))
if str(ROOT / "01_CORE") not in sys.path:
    sys.path.insert(0, str(ROOT / "01_CORE"))
try:
    from command_router import CommandRouter as ControlMatrixCommandRouter  # type: ignore
except Exception:
    ControlMatrixCommandRouter = None  # type: ignore
try:
    from deploy_agent import DeployAgentService  # type: ignore
except Exception:
    DeployAgentService = None  # type: ignore
try:
    from civilization.tickets.ticket_engine import create_ticket as civ_create_ticket  # type: ignore
except Exception:
    civ_create_ticket = None  # type: ignore
try:
    from civilization.workflows.workflow_engine import run_workflow as civ_run_workflow  # type: ignore
except Exception:
    civ_run_workflow = None  # type: ignore


class TaskRequest(BaseModel):
    type: str = Field(pattern=r"^(codex|automation|patch_engine|repo_guardian)$")
    title: str = Field(min_length=1, max_length=180)
    payload: dict[str, Any] = Field(default_factory=dict)


class ActionRequest(BaseModel):
    id: str = Field(min_length=1, max_length=80)
    args: dict[str, Any] = Field(default_factory=dict)
    approval_token: str = ""


class SystemCommandRequest(BaseModel):
    module: str = Field(min_length=1, max_length=40)
    action: str = Field(min_length=1, max_length=20)
    approval_token: str = ""


class AgentCreateRequest(BaseModel):
    agent_name: str = Field(min_length=3, max_length=80)
    purpose: str = Field(min_length=3, max_length=400)
    tools: list[str] = Field(default_factory=list)
    permissions: dict[str, Any] = Field(default_factory=dict)
    template: str = "analysis_agent"


class CivTicketCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    requester_role: str = Field(min_length=2, max_length=40)
    owner_role: str = Field(min_length=2, max_length=40)
    priority: str = Field(min_length=2, max_length=20, default="normal")
    risk: str = Field(pattern=r"^(low|medium|high|critical)$", default="low")
    workflow_id: str = Field(min_length=2, max_length=80)
    notes: list[dict[str, Any]] = Field(default_factory=list)
    artifacts: list[str] = Field(default_factory=list)
    approvals: list[dict[str, Any]] = Field(default_factory=list)


class CivWorkflowRunRequest(BaseModel):
    ticket_id: str = Field(min_length=2, max_length=120)
    workflow_id: str = Field(min_length=2, max_length=80)
    simulation: bool = False
    approval_token: str = ""


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def _log_runtime_event(event: str, **fields: Any) -> None:
    payload = {"ts": _now(), "event": event}
    payload.update(fields)
    try:
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        with RUNTIME_LOG_FILE.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=True) + "\n")
    except Exception as exc:
        logger.warning("runtime_log_write_failed event=%s error=%s", event, exc)


def _resolve_under_root(path: Path) -> Path:
    resolved = path.resolve()
    if resolved != ROOT and ROOT not in resolved.parents:
        raise HTTPException(status_code=403, detail="Pfad ausserhalb Sandbox ist nicht erlaubt.")
    return resolved


def _ensure_defaults() -> None:
    QUEUE_DIR.mkdir(parents=True, exist_ok=True)
    RUNNERS_DIR.mkdir(parents=True, exist_ok=True)
    TRUST_DIR.mkdir(parents=True, exist_ok=True)
    SYSTEM_MAP_DIR.mkdir(parents=True, exist_ok=True)
    MCP_DIR.mkdir(parents=True, exist_ok=True)
    (MCP_DIR / "servers").mkdir(parents=True, exist_ok=True)
    (MCP_DIR / "configs").mkdir(parents=True, exist_ok=True)
    (MCP_DIR / "logs").mkdir(parents=True, exist_ok=True)
    CLUSTER_DIR.mkdir(parents=True, exist_ok=True)
    AGENTS_DIR.mkdir(parents=True, exist_ok=True)
    BRAIN_DIR.mkdir(parents=True, exist_ok=True)
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    WORLD_MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REALITY_DIR.mkdir(parents=True, exist_ok=True)
    PRIME_DIR.mkdir(parents=True, exist_ok=True)
    CONTROL_MATRIX_DIR.mkdir(parents=True, exist_ok=True)
    AGENT_FACTORY_DIR.mkdir(parents=True, exist_ok=True)
    AGENT_TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
    AGENT_REGISTRY_DIR.mkdir(parents=True, exist_ok=True)
    AGENT_TESTS_DIR.mkdir(parents=True, exist_ok=True)
    AGENT_DEPLOY_DIR.mkdir(parents=True, exist_ok=True)
    COMMAND_LANGUAGE_DIR.mkdir(parents=True, exist_ok=True)
    CIV_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    if not QUEUE_FILE.exists():
        QUEUE_FILE.write_text("[]\n", encoding="utf-8")

    if not RUNNERS_FILE.exists():
        RUNNERS_FILE.write_text(
            json.dumps(
                [
                    {"id": "codex_runner", "state": "idle", "last_update": _now(), "last_result": "none"},
                    {"id": "automation_runner", "state": "idle", "last_update": _now(), "last_result": "none"},
                    {"id": "patch_engine_runner", "state": "idle", "last_update": _now(), "last_result": "none"},
                    {"id": "repo_guardian_runner", "state": "idle", "last_update": _now(), "last_result": "none"},
                ],
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not TRUST_FILE.exists():
        TRUST_FILE.write_text(
            json.dumps(
                {
                    "trust_score": 1.0,
                    "successful_runs": 0,
                    "failed_runs": 0,
                    "repairs": 0,
                    "policy_violations": 0,
                    "last_update": _now(),
                },
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not AGENTS_FILE.exists():
        AGENTS_FILE.write_text(
            json.dumps(
                [
                    {"id": "meta_governor", "role": "planner_guard_orchestrator", "state": "ready"},
                    {"id": "codex_runner", "role": "execution", "state": "ready"},
                    {"id": "automation_runner", "role": "execution", "state": "ready"},
                    {"id": "patch_engine_runner", "role": "patch", "state": "ready"},
                    {"id": "repo_guardian_runner", "role": "guard", "state": "ready"},
                ],
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not SYSTEM_MAP_FILE.exists():
        SYSTEM_MAP_FILE.write_text(
            json.dumps(
                {
                    "generated_at": _now(),
                    "root": str(ROOT),
                    "modules": [],
                    "runners": [],
                    "apis": [],
                    "agents": [],
                },
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not MCP_REGISTRY_FILE.exists():
        MCP_REGISTRY_FILE.write_text(
            json.dumps({"servers": []}, ensure_ascii=True, indent=2),
            encoding="utf-8",
        )

    if not MCP_STATUS_FILE.exists():
        MCP_STATUS_FILE.write_text(
            json.dumps(
                {
                    "generated_at": _now(),
                    "total_servers": 0,
                    "healthy_servers": 0,
                    "servers": [],
                },
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not SYSTEM_ARCH_FILE.exists():
        SYSTEM_ARCH_FILE.write_text(
            json.dumps(
                {
                    "generated_at": _now(),
                    "root": str(ROOT),
                    "modules": [],
                    "scripts_count": 0,
                    "runners": [],
                    "agents": [],
                    "apis": [],
                    "automation_pipelines": [],
                    "monitoring_components": [],
                },
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not SYSTEM_AUDIT_FILE.exists():
        SYSTEM_AUDIT_FILE.write_text(
            json.dumps(
                {
                    "generated_at": _now(),
                    "status": "unknown",
                    "missing_modules": [],
                    "redundant_modules": [],
                    "broken_scripts": [],
                    "policy_violations": [],
                    "performance_bottlenecks": [],
                },
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not IMPROVEMENT_PLAN_FILE.exists():
        IMPROVEMENT_PLAN_FILE.write_text(
            json.dumps(
                {
                    "generated_at": _now(),
                    "source": "architect_xo3",
                    "audit_status": "unknown",
                    "recommendations": [],
                },
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not CLUSTER_CONFIG_FILE.exists():
        CLUSTER_CONFIG_FILE.write_text(
            json.dumps(
                {
                    "nodes": [
                        {"id": "node1", "role": "control", "host": "127.0.0.1"},
                        {"id": "node2", "role": "worker", "host": "127.0.0.1"},
                        {"id": "node3", "role": "runner", "host": "127.0.0.1"},
                    ]
                },
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not NODE_REGISTRY_FILE.exists():
        NODE_REGISTRY_FILE.write_text(
            json.dumps(
                {
                    "nodes": [
                        {"id": "node1", "role": "control", "status": "online", "last_heartbeat": _now()},
                        {"id": "node2", "role": "worker", "status": "online", "last_heartbeat": _now()},
                        {"id": "node3", "role": "runner", "status": "online", "last_heartbeat": _now()},
                    ]
                },
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not BRAIN_STATUS_FILE.exists():
        BRAIN_STATUS_FILE.write_text(
            json.dumps(
                {
                    "active": False,
                    "loop_count": 0,
                    "last_run_at": "",
                    "dashboard_online": False,
                    "queue_size": 0,
                    "decisions_count": 0,
                    "errors": 0,
                },
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not BRAIN_DECISIONS_FILE.exists():
        BRAIN_DECISIONS_FILE.write_text(
            json.dumps(
                {
                    "generated_at": _now(),
                    "dashboard_online": False,
                    "reasoning": {"findings": [], "recommendations": []},
                    "decisions": [],
                    "agent_messages_count": 0,
                },
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not MEMORY_SYSTEM_EVENTS_FILE.exists():
        MEMORY_SYSTEM_EVENTS_FILE.write_text("[]\n", encoding="utf-8")

    if not MEMORY_DECISION_HISTORY_FILE.exists():
        MEMORY_DECISION_HISTORY_FILE.write_text("[]\n", encoding="utf-8")

    if not MEMORY_TASK_HISTORY_FILE.exists():
        MEMORY_TASK_HISTORY_FILE.write_text("[]\n", encoding="utf-8")

    if not WORLD_GRAPH_FILE.exists():
        WORLD_GRAPH_FILE.write_text(
            json.dumps(
                {
                    "nodes": [],
                    "edges": [],
                    "properties": {"version": "xo8", "updated_by": "world_model_xo8", "status": "active"},
                },
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not WORLD_PROJECT_GRAPH_FILE.exists():
        WORLD_PROJECT_GRAPH_FILE.write_text(
            json.dumps({"projects": []}, ensure_ascii=True, indent=2),
            encoding="utf-8",
        )

    if not WORLD_BUSINESS_GRAPH_FILE.exists():
        WORLD_BUSINESS_GRAPH_FILE.write_text(
            json.dumps(
                {"revenue_streams": [], "products": [], "platforms": [], "customers": {}},
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not WORLD_STATE_FILE.exists():
        WORLD_STATE_FILE.write_text(
            json.dumps(
                {"generated_at": _now(), "system": {}, "projects": {}, "business": {}},
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not WORLD_MEMORY_FILE.exists():
        WORLD_MEMORY_FILE.write_text(
            json.dumps(
                {"system_history": [], "project_history": [], "financial_events": []},
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not REALITY_GOALS_FILE.exists():
        REALITY_GOALS_FILE.write_text(
            json.dumps(
                {
                    "primary_goal": "autonomous income system",
                    "monthly_target": 10000,
                    "projects": ["vo3lk3r_ai_os", "youtube_automation", "pdf_products"],
                    "owner": "volker",
                    "currency": "EUR",
                    "updated_at": "",
                },
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not REALITY_STRATEGY_FILE.exists():
        REALITY_STRATEGY_FILE.write_text(
            json.dumps(
                {"generated_at": _now(), "findings": [], "recommendations": []},
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not REALITY_FINANCE_FILE.exists():
        REALITY_FINANCE_FILE.write_text(
            json.dumps(
                {"revenue": 0.0, "costs": 0.0, "profit": 0.0, "growth": 0.0, "target": 10000.0, "currency": "EUR", "updated_at": ""},
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not PRIME_GOALS_FILE.exists():
        PRIME_GOALS_FILE.write_text(
            json.dumps(
                {
                    "primary_goal": "autonomous digital ecosystem",
                    "financial_target_monthly": 10000,
                    "system_goal": "fully autonomous AI OS",
                    "updated_at": "",
                },
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not PRIME_RULES_FILE.exists():
        PRIME_RULES_FILE.write_text(
            json.dumps(
                {
                    "network_default": "off",
                    "destructive_actions": "approval_required",
                    "approval_token": "APPROVE_DESTRUCTIVE_STEP",
                    "sandbox_root": str(ROOT),
                    "updated_at": "",
                },
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not PRIME_STATUS_FILE.exists():
        PRIME_STATUS_FILE.write_text(
            json.dumps(
                {
                    "active": False,
                    "loop_count": 0,
                    "errors": 0,
                    "updated_at": "",
                },
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not CONTROL_MATRIX_STATUS_FILE.exists():
        CONTROL_MATRIX_STATUS_FILE.write_text(
            json.dumps(
                {
                    "time": "",
                    "cpu_percent": 0.0,
                    "ram_percent": 0.0,
                    "disk_percent": 0.0,
                    "queue_size": 0,
                    "trust_score": 0.0,
                    "runner_status": {},
                    "agent_status": {},
                },
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not CONTROL_MATRIX_AGENTS_FILE.exists():
        CONTROL_MATRIX_AGENTS_FILE.write_text(
            json.dumps(
                {
                    "meta_governor": "unknown",
                    "system_brain": "unknown",
                    "autopilot_engine": "unknown",
                    "reality_engine": "unknown",
                    "prompt_engine": "unknown",
                    "updated_at": "",
                },
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not CONTROL_MATRIX_ACTIVITY_FILE.exists():
        CONTROL_MATRIX_ACTIVITY_FILE.write_text(
            json.dumps({"events": []}, ensure_ascii=True, indent=2),
            encoding="utf-8",
        )

    if not CONTROL_MATRIX_ALERTS_FILE.exists():
        CONTROL_MATRIX_ALERTS_FILE.write_text(
            json.dumps({"alerts": []}, ensure_ascii=True, indent=2),
            encoding="utf-8",
        )

    if not AGENT_REGISTRY_FILE.exists():
        AGENT_REGISTRY_FILE.write_text(
            json.dumps(
                {"agents": ["meta_governor", "system_brain", "autopilot", "repair_agent"]},
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not AGENT_STATUS_FILE.exists():
        AGENT_STATUS_FILE.write_text(
            json.dumps({"status": {}, "updated_at": ""}, ensure_ascii=True, indent=2),
            encoding="utf-8",
        )

    if not AGENT_ACTIVITY_FILE.exists():
        AGENT_ACTIVITY_FILE.write_text(
            json.dumps({"events": []}, ensure_ascii=True, indent=2),
            encoding="utf-8",
        )

    if not AGENT_REQUESTS_FILE.exists():
        AGENT_REQUESTS_FILE.write_text("[]\n", encoding="utf-8")

    if not COMMAND_SCHEMA_FILE.exists():
        COMMAND_SCHEMA_FILE.write_text(
            json.dumps(
                {
                    "commands": ["status", "run", "stop", "restart", "analyze", "repair", "optimize", "help"],
                    "targets": ["autopilot", "dashboard", "runner", "system", "business", "repair", "brain", "reality"],
                    "destructive_commands": ["stop", "restart"],
                    "approval_token": APPROVAL_TOKEN,
                },
                ensure_ascii=True,
                indent=2,
            ),
            encoding="utf-8",
        )

    if not COMMAND_HELP_FILE.exists():
        COMMAND_HELP_FILE.write_text("vo3lkr help\n", encoding="utf-8")

    if not COMMAND_LOG_FILE.exists():
        COMMAND_LOG_FILE.write_text("[]\n", encoding="utf-8")

    for log_path in LOG_ALLOWLIST.values():
        if log_path.exists():
            continue
        try:
            log_path.touch(exist_ok=True)
        except Exception as exc:
            logger.warning("log_init_failed path=%s error=%s", log_path, exc)


_ensure_defaults()


def _read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _read_json_lines(path: Path, limit: int = 10) -> list[dict[str, Any]]:
    if limit <= 0 or not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    try:
        with path.open("r", encoding="utf-8", errors="replace") as handle:
            lines = handle.readlines()
    except Exception:
        return []
    for raw_line in lines[-limit:]:
        line = raw_line.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except Exception:
            continue
        if isinstance(payload, dict):
            rows.append(payload)
    return rows


def _write_json(path: Path, value: Any) -> None:
    _resolve_under_root(path)
    path.write_text(json.dumps(value, ensure_ascii=True, indent=2), encoding="utf-8")


def _append_cluster_log(message: str) -> None:
    log_path = LOGS_DIR / "cluster.log"
    _resolve_under_root(log_path)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(f"{_now()} {message}\n")


def _collect_metrics() -> tuple[float, float, float, bool]:
    if psutil is not None:
        try:
            disk_anchor = str(ROOT.drive + "\\") if ROOT.drive else "/"
            return (
                float(psutil.cpu_percent(interval=0.2)),
                float(psutil.virtual_memory().percent),
                float(psutil.disk_usage(disk_anchor).percent),
                True,
            )
        except Exception:
            pass
    return (0.0, 0.0, 0.0, False)


def _read_port() -> int:
    try:
        raw = PORT_FILE.read_text(encoding="utf-8").strip()
        return int(raw) if raw.isdigit() else 8787
    except Exception:
        return 8787


def _read_pid() -> int | None:
    try:
        pid_path = LOGS_DIR / "server.pid"
        raw = pid_path.read_text(encoding="utf-8").strip()
        return int(raw) if raw.isdigit() else None
    except Exception:
        return None


def _read_tail(path: Path, limit: int = 20) -> list[str]:
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()[-limit:]
    except Exception:
        return []


def _listener_active(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", int(port)), timeout=1.5):
            return True
    except OSError:
        return False


def _control_center_runtime_status() -> dict[str, Any]:
    port = _read_port()
    diagnose = _read_json(CONTROL_CENTER_DIAGNOSE_LATEST_FILE, {})
    if not isinstance(diagnose, dict):
        diagnose = {}
    diagnose_runtime = diagnose.get("runtime", {}) if isinstance(diagnose.get("runtime"), dict) else {}
    runtime_tail = _read_tail(RUNTIME_LOG_FILE, 8)
    server_err_tail = _read_tail(LOGS_DIR / "server.err.log", 8)
    last_startup = ""
    for line in reversed(runtime_tail):
        if '"event": "app_startup"' in line:
            last_startup = line
            break
    return {
        "pid": _read_pid(),
        "port": port,
        "listener_active": _listener_active(port),
        "listener_pid": diagnose_runtime.get("listener_pid"),
        "pid_matches_listener": diagnose_runtime.get("pid_matches_listener"),
        "diagnose_status": diagnose.get("overall_status"),
        "last_diagnose_at_utc": diagnose.get("updated_at_utc"),
        "last_startup_event": last_startup,
        "status_hint": (
            "listener_active"
            if _listener_active(port)
            else ("pid_mismatch" if diagnose_runtime.get("pid_matches_listener") is False else "listener_missing")
        ),
        "last_diagnose_report": str(CONTROL_CENTER_DIAGNOSE_LATEST_FILE) if CONTROL_CENTER_DIAGNOSE_LATEST_FILE.exists() else None,
        "runtime_log_tail": runtime_tail,
        "server_err_tail": server_err_tail,
    }


def _control_center_health_summary(
    runtime: dict[str, Any],
    probe: dict[str, Any],
    verify: dict[str, Any],
    recovery: dict[str, Any],
    key_health: dict[str, Any],
) -> dict[str, Any]:
    key_mode = str(key_health.get("mode", "") or "latest_report")
    checks = {
        "runtime": "ok" if runtime.get("listener_active") else "warn",
        "probe": str(probe.get("overall_status") or "warn"),
        "verify": str(verify.get("overall_status") or "warn"),
        "recovery": str(recovery.get("overall_status") or "warn"),
        "keys": "ok" if key_health.get("ok") is True else ("warn" if key_health else "fail"),
    }
    overall = "ok"
    if any(value == "fail" for value in checks.values()):
        overall = "fail"
    elif any(value not in {"ok", "pass"} for value in checks.values()):
        overall = "warn"
    return {
        "overall_status": overall,
        "checks": checks,
        "key_health_mode": key_mode,
        "key_health_reason": key_health.get("reason"),
        "runtime_hint": runtime.get("status_hint"),
        "last_diagnose_at_utc": runtime.get("last_diagnose_at_utc"),
    }


def _sanitize(text: str, limit: int = 4000) -> str:
    cleaned = re.sub(
        r"(?im)\\b(api[_-]?key|token|password|secret|authorization)\\b\\s*[:=]\\s*([^\\s\"']+)",
        r"\1=<redacted>",
        text,
    )
    return cleaned[-limit:]


def _infer_autopilot_task_type(row: dict[str, Any]) -> str:
    raw_type = str(row.get("type", "")).strip().lower()
    title = str(row.get("title", "")).strip().lower()
    goal = str(row.get("goal", "")).strip().lower()
    payload = row.get("payload", {})
    nested_task = payload.get("task", {}) if isinstance(payload, dict) and isinstance(payload.get("task"), dict) else {}
    nested_action = str(nested_task.get("action", "")).strip().lower()
    haystack = " ".join([raw_type, title, goal, nested_action])

    if raw_type == "repo_guardian" or "repo_guardian" in haystack:
        return "repo_guardian_preflight"
    if "healthcheck" in haystack:
        return "healthcheck"
    if "dashboard" in haystack and "start" in haystack:
        return "dashboard_start"
    if "runner_test" in haystack or "self_test" in haystack:
        return "self_test"
    if "queue_worker" in haystack:
        return "queue_worker_once"
    if "system_scan" in haystack:
        return "system_scan"
    if raw_type == "manual_command" and "status" in haystack:
        return "status_snapshot"
    if raw_type == "workflow_supervision":
        return "workflow_evidence"
    if raw_type == "manual_command" and "run_workflow" in haystack:
        return "workflow_evidence"
    if raw_type == "civilization_ticket":
        return "ticket_evidence"
    if raw_type == "manual_command" and "create_ticket" in haystack:
        return "ticket_evidence"
    if raw_type == "incident_response":
        return "incident_evidence"
    if "backup" in haystack:
        return "backup"
    if raw_type == "codex":
        return "codex"
    return "unknown"


def _summarize_queue_item(row: dict[str, Any]) -> dict[str, Any]:
    result = row.get("result", {})
    if not isinstance(result, dict):
        result = {}
    guard = result.get("guard", {})
    if not isinstance(guard, dict):
        guard = {}
    execution = result.get("execution", {})
    if not isinstance(execution, dict):
        execution = {}
    verification = result.get("verification", {})
    if not isinstance(verification, dict):
        verification = {}

    return {
        "id": str(row.get("id", "")),
        "title": str(row.get("title", "")),
        "status": str(row.get("status", "")),
        "type": str(row.get("type", "")),
        "normalized_type": _infer_autopilot_task_type(row),
        "risk": str(row.get("risk", "")),
        "runner": str(row.get("runner", "")),
        "created_at": str(row.get("created_at", "")),
        "planned_at": str(row.get("planned_at", "")),
        "started_at": str(row.get("started_at", "")),
        "ended_at": str(row.get("ended_at", "")),
        "guard_decision": str(guard.get("decision", "")),
        "guard_reason": str(guard.get("reason", "")),
        "verification_mode": str(verification.get("mode", "")),
        "verification_ok": bool(verification.get("ok", False)) if verification else False,
        "execution_ok": bool(execution.get("ok", False)) if execution else False,
        "exit_code": execution.get("exit_code"),
    }


def _latest_autopilot_cycle() -> dict[str, Any]:
    latest: Path | None = None
    if TELEMETRY_LOGS_DIR.exists():
        for candidate in TELEMETRY_LOGS_DIR.glob("**/run_*_autopilot_cycle.json"):
            if latest is None or candidate.stat().st_mtime > latest.stat().st_mtime:
                latest = candidate
    if latest is None:
        return {"available": False}

    payload = _read_json(latest, {})
    if not isinstance(payload, dict):
        payload = {}
    task = payload.get("task", {})
    verification = payload.get("verification", {})
    return {
        "available": True,
        "path": str(latest),
        "run_id": str(payload.get("run_id", "")),
        "status": str(payload.get("status", "")),
        "ok": bool(payload.get("ok", False)),
        "task_id": str(task.get("task_id", "")) if isinstance(task, dict) else "",
        "task_type": str(task.get("task_type", "")) if isinstance(task, dict) else "",
        "verification_mode": str(verification.get("mode", "")) if isinstance(verification, dict) else "",
    }


def _safe_run_ps(script: Path, args: dict[str, Any]) -> dict[str, Any]:
    script = _resolve_under_root(script)
    if not script.exists():
        raise HTTPException(status_code=404, detail=f"Skript fehlt: {script}")

    cmd = ["pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)]
    for key, value in args.items():
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", str(key)):
            raise HTTPException(status_code=400, detail="Ungueltiger Argumentname.")
        cmd.extend([f"-{key}", str(value)])

    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, timeout=300, check=False)
    return {
        "ok": proc.returncode == 0,
        "exit_code": proc.returncode,
        "stdout": _sanitize(proc.stdout),
        "stderr": _sanitize(proc.stderr),
    }


def _serve_static_file(filename: str) -> FileResponse:
    candidate = _resolve_under_root((STATIC_DIR / filename).resolve())
    if candidate.parent != _resolve_under_root(STATIC_DIR.resolve()):
        raise HTTPException(status_code=403, detail="Datei ausserhalb static ist nicht erlaubt.")
    if not candidate.exists() or not candidate.is_file():
        raise HTTPException(status_code=404, detail="Datei nicht gefunden.")
    return FileResponse(str(candidate))


@app.middleware("http")
async def localhost_only(request: Request, call_next):  # type: ignore[override]
    client_host = (request.client.host if request.client else "") or ""
    if client_host not in {"127.0.0.1", "::1", "localhost"}:
        return JSONResponse(status_code=403, content={"detail": "Nur lokaler Zugriff ist erlaubt."})
    return await call_next(request)


@app.get("/")
def root() -> FileResponse:
    return _serve_static_file("dashboard.html")


@app.get("/dashboard.html")
def dashboard() -> FileResponse:
    return _serve_static_file("dashboard.html")


@app.get("/control_matrix.html")
def control_matrix_dashboard() -> FileResponse:
    return _serve_static_file("control_matrix.html")


@app.get("/factory_dashboard.html")
def factory_dashboard() -> FileResponse:
    return _serve_static_file("factory_dashboard.html")


@app.get("/api/status")
def api_status() -> dict[str, Any]:
    cpu, ram, disk, has_psutil = _collect_metrics()
    queue = _read_json(QUEUE_FILE, [])
    return {
        "hostname": socket.gethostname(),
        "time": _now(),
        "port": _read_port(),
        "cpu_percent": cpu,
        "ram_percent": ram,
        "disk_percent": disk,
        "psutil": has_psutil,
        "queue_size": len(queue) if isinstance(queue, list) else 0,
    }


@app.get("/api/dashboard")
def api_dashboard() -> dict[str, Any]:
    status = api_status()
    queue = api_queue()
    runners = api_runners()
    trust = api_trust()
    control_center = api_control_center()
    return {
        "status": "ok",
        "system": status,
        "queue": queue,
        "runners": runners,
        "trust": trust,
        "control_center": control_center,
    }


@app.get("/api/control-center")
def api_control_center() -> dict[str, Any]:
    manifest = _read_json(CONTROL_CENTER_MANIFEST_FILE, {})
    latest = _read_json(CONTROL_CENTER_MANIFEST_LATEST_FILE, {})
    recovery = _read_json(DEV_AGENT_RECOVERY_LATEST_FILE, {})
    verify = _read_json(DEV_AGENT_VERIFY_LATEST_FILE, {})
    probe = _read_json(DEV_AGENT_PROBE_LATEST_FILE, {})
    diagnose = _read_json(CONTROL_CENTER_DIAGNOSE_LATEST_FILE, {})
    key_health = {}
    try:
        latest_key_health = sorted(KEY_HEALTH_OUT_DIR.glob("key_health_*.json"))[-1]
        key_health = _read_json(latest_key_health, {})
        if isinstance(key_health, dict):
            key_health["report_path"] = str(latest_key_health)
    except Exception:
        key_health = {}
    if not isinstance(manifest, dict):
        manifest = {}
    if not isinstance(latest, dict):
        latest = {}
    if not isinstance(recovery, dict):
        recovery = {}
    if not isinstance(verify, dict):
        verify = {}
    if not isinstance(probe, dict):
        probe = {}
    if not isinstance(diagnose, dict):
        diagnose = {}
    if not isinstance(key_health, dict):
        key_health = {}
    runtime = _control_center_runtime_status()
    health_summary = _control_center_health_summary(runtime, probe, verify, recovery, key_health)
    return {
        "manifest": manifest,
        "latest": latest,
        "recovery": recovery,
        "verify": verify,
        "probe": probe,
        "runtime": runtime,
        "diagnose": diagnose,
        "key_health": key_health,
        "health_summary": health_summary,
    }


@app.get("/api/key-health/latest")
def api_key_health_latest() -> dict[str, Any]:
    try:
        latest_key_health = sorted(KEY_HEALTH_OUT_DIR.glob("key_health_*.json"))[-1]
    except Exception:
        raise HTTPException(status_code=404, detail="key_health_report_not_found")
    payload = _read_json(latest_key_health, {})
    if not isinstance(payload, dict):
        payload = {}
    payload["report_path"] = str(latest_key_health)
    return payload


@app.get("/api/control-center/runtime")
def api_control_center_runtime() -> dict[str, Any]:
    return _control_center_runtime_status()


def _latest_healthcheck_report_path() -> Path | None:
    latest_dir: Path | None = None
    for root in HEALTHCHECK_REPORT_ROOTS:
        if not root.exists():
            continue
        candidates = [p for p in root.iterdir() if p.is_dir()]
        if not candidates:
            continue
        candidate = sorted(candidates, key=lambda p: p.stat().st_mtime)[-1]
        if latest_dir is None or candidate.stat().st_mtime > latest_dir.stat().st_mtime:
            latest_dir = candidate
    if latest_dir is None:
        return None
    report = latest_dir / "report.md"
    return report if report.exists() else None


@app.get("/api/healthcheck/latest")
def api_healthcheck_latest() -> dict[str, Any]:
    report_path = _latest_healthcheck_report_path()
    if report_path is None:
        raise HTTPException(status_code=404, detail="healthcheck_report_not_found")
    content = report_path.read_text(encoding="utf-8", errors="replace")
    return {
        "report_path": str(report_path),
        "content": content,
    }


@app.get("/api/verify/latest")
def api_verify_latest() -> dict[str, Any]:
    latest = _read_json(DEV_AGENT_VERIFY_LATEST_FILE, {})
    if not isinstance(latest, dict):
        latest = {}
    report_json = _read_json(DEV_AGENT_VERIFY_REPORT_JSON_FILE, {})
    if not isinstance(report_json, dict):
        report_json = {}
    report_md = ""
    if DEV_AGENT_VERIFY_REPORT_MD_FILE.exists():
        report_md = DEV_AGENT_VERIFY_REPORT_MD_FILE.read_text(encoding="utf-8", errors="replace")
    return {
        "latest": latest,
        "report_json_path": str(DEV_AGENT_VERIFY_REPORT_JSON_FILE),
        "report_md_path": str(DEV_AGENT_VERIFY_REPORT_MD_FILE),
        "report_json": report_json,
        "report_md": report_md,
    }


@app.get("/api/recovery/latest")
def api_recovery_latest() -> dict[str, Any]:
    latest = _read_json(DEV_AGENT_RECOVERY_LATEST_FILE, {})
    if not isinstance(latest, dict):
        latest = {}
    report_json = _read_json(DEV_AGENT_RECOVERY_REPORT_FILE, {})
    if not isinstance(report_json, dict):
        report_json = {}
    return {
        "latest": latest,
        "report_json_path": str(DEV_AGENT_RECOVERY_REPORT_FILE),
        "report_json": report_json,
    }


@app.get("/api/manifest/latest")
def api_manifest_latest() -> dict[str, Any]:
    manifest = _read_json(CONTROL_CENTER_MANIFEST_FILE, {})
    latest = _read_json(CONTROL_CENTER_MANIFEST_LATEST_FILE, {})
    if not isinstance(manifest, dict):
        manifest = {}
    if not isinstance(latest, dict):
        latest = {}
    return {
        "manifest_path": str(CONTROL_CENTER_MANIFEST_FILE),
        "latest_path": str(CONTROL_CENTER_MANIFEST_LATEST_FILE),
        "manifest": manifest,
        "latest": latest,
    }


@app.get("/api/probe/latest")
def api_probe_latest() -> dict[str, Any]:
    payload = _read_json(DEV_AGENT_PROBE_LATEST_FILE, {})
    if not isinstance(payload, dict):
        payload = {}
    payload["report_path"] = str(DEV_AGENT_PROBE_LATEST_FILE)
    return payload


@app.get("/api/dev-agent/history")
def api_dev_agent_history(limit: int = Query(default=8, ge=1, le=25)) -> dict[str, Any]:
    rows = _read_json_lines(DEV_AGENT_HISTORY_FILE, limit)
    entries: list[dict[str, Any]] = []
    status_counts: dict[str, int] = {}
    for row in reversed(rows):
        summary = row.get("summary") if isinstance(row.get("summary"), dict) else {}
        status = str(row.get("status") or "unknown")
        status_counts[status] = status_counts.get(status, 0) + 1
        entries.append(
            {
                "run_id": row.get("run_id"),
                "updated_at_utc": row.get("updated_at_utc"),
                "status": status,
                "system_map_modules": summary.get("system_map_modules"),
                "system_map_dependencies": summary.get("system_map_dependencies"),
                "registry_total_agents": summary.get("registry_total_agents"),
                "state_overall_status": summary.get("state_overall_status"),
                "control_center_component": summary.get("control_center_component"),
            }
        )
    return {
        "history_path": str(DEV_AGENT_HISTORY_FILE),
        "count": len(entries),
        "status_counts": status_counts,
        "latest_updated_at_utc": entries[0]["updated_at_utc"] if entries else None,
        "entries": entries,
    }


@app.get("/api/queue")
def api_queue() -> dict[str, Any]:
    data = _read_json(QUEUE_FILE, [])
    queue = data if isinstance(data, list) else []
    items = [_summarize_queue_item(row) for row in queue if isinstance(row, dict)]
    by_status: dict[str, int] = {}
    by_normalized_type: dict[str, int] = {}
    for item in items:
        by_status[item["status"]] = by_status.get(item["status"], 0) + 1
        by_normalized_type[item["normalized_type"]] = by_normalized_type.get(item["normalized_type"], 0) + 1
    return {
        "count": len(items),
        "queued": len([x for x in items if x["status"] == "queued"]),
        "running": len([x for x in items if x["status"] == "running"]),
        "done": len([x for x in items if x["status"] == "done"]),
        "failed": len([x for x in items if x["status"] == "failed"]),
        "blocked": len([x for x in items if x["status"] in {"blocked", "approval_required"}]),
        "by_status": by_status,
        "by_normalized_type": by_normalized_type,
        "latest_cycle": _latest_autopilot_cycle(),
        "items": items[-50:],
    }


@app.get("/api/runners")
def api_runners() -> list[dict[str, Any]]:
    data = _read_json(RUNNERS_FILE, [])
    return data if isinstance(data, list) else []


@app.get("/api/trust")
def api_trust() -> dict[str, Any]:
    data = _read_json(TRUST_FILE, {})
    return data if isinstance(data, dict) else {}


@app.get("/api/mcp/servers")
def api_mcp_servers() -> dict[str, Any]:
    data = _read_json(MCP_REGISTRY_FILE, {"servers": []})
    if not isinstance(data, dict):
        data = {"servers": []}
    servers = data.get("servers", [])
    if not isinstance(servers, list):
        servers = []
    return {"servers": servers}


@app.get("/api/mcp/status")
def api_mcp_status() -> dict[str, Any]:
    data = _read_json(MCP_STATUS_FILE, {})
    if isinstance(data, dict) and isinstance(data.get("servers"), list):
        return data

    registry = _read_json(MCP_REGISTRY_FILE, {"servers": []})
    servers = registry.get("servers", []) if isinstance(registry, dict) else []
    if not isinstance(servers, list):
        servers = []
    return {
        "generated_at": _now(),
        "total_servers": len(servers),
        "healthy_servers": 0,
        "servers": [],
    }


@app.get("/api/system_map")
def api_system_map_flat() -> dict[str, Any]:
    data = _read_json(SYSTEM_MAP_FILE, {})
    if not isinstance(data, dict):
        raise HTTPException(status_code=500, detail="System map nicht verfuegbar.")
    return data


@app.get("/api/system/map")
def api_system_map() -> dict[str, Any]:
    data = _read_json(SYSTEM_ARCH_FILE, {})
    if not isinstance(data, dict):
        raise HTTPException(status_code=500, detail="System map nicht verfuegbar.")
    return data


@app.get("/api/system/audit")
def api_system_audit() -> dict[str, Any]:
    data = _read_json(SYSTEM_AUDIT_FILE, {})
    if not isinstance(data, dict):
        raise HTTPException(status_code=500, detail="System audit nicht verfuegbar.")
    return data


@app.get("/api/system/improvements")
def api_system_improvements() -> dict[str, Any]:
    data = _read_json(IMPROVEMENT_PLAN_FILE, {})
    if not isinstance(data, dict):
        raise HTTPException(status_code=500, detail="Improvement-Plan nicht verfuegbar.")
    return data


@app.get("/api/system/trust")
def api_system_trust() -> dict[str, Any]:
    trust = _read_json(TRUST_FILE, {})
    if not isinstance(trust, dict):
        trust = {}
    trust_score = float(trust.get("trust_score", 0.0))
    return {
        "time": _now(),
        "trust_score": trust_score,
        "successful_runs": int(trust.get("successful_runs", 0)),
        "failed_runs": int(trust.get("failed_runs", 0)),
        "repairs": int(trust.get("repairs", 0)),
        "policy_violations": int(trust.get("policy_violations", 0)),
        "manual_approval_required": bool(trust_score < 0.5),
        "autopilot_allowed": bool(trust_score > 0.7),
        "last_update": str(trust.get("last_update", "")),
    }


@app.get("/api/cluster/status")
def api_cluster_status() -> dict[str, Any]:
    config = _read_json(CLUSTER_CONFIG_FILE, {})
    registry = _read_json(NODE_REGISTRY_FILE, {})
    config_nodes = config.get("nodes", []) if isinstance(config, dict) else []
    registry_nodes = registry.get("nodes", []) if isinstance(registry, dict) else []

    registry_by_id: dict[str, dict[str, Any]] = {}
    for row in registry_nodes:
        if isinstance(row, dict) and row.get("id"):
            registry_by_id[str(row["id"])] = row

    merged_nodes: list[dict[str, Any]] = []
    for row in config_nodes:
        if not isinstance(row, dict):
            continue
        node_id = str(row.get("id") or "")
        merged = dict(row)
        registry_row = registry_by_id.get(node_id, {})
        merged["status"] = str(registry_row.get("status") or "unknown")
        merged["last_heartbeat"] = str(registry_row.get("last_heartbeat") or "")
        merged_nodes.append(merged)

    online = sum(1 for row in merged_nodes if str(row.get("status") or "").lower() == "online")
    _append_cluster_log(f"cluster_status_request nodes={len(merged_nodes)} online={online}")

    return {
        "time": _now(),
        "nodes": merged_nodes,
        "summary": {
            "total_nodes": len(merged_nodes),
            "online_nodes": online,
            "offline_nodes": max(0, len(merged_nodes) - online),
        },
    }


@app.get("/api/agents")
def api_agents() -> dict[str, Any]:
    registry = _read_json(AGENT_REGISTRY_FILE, {"agents": []})
    status = _read_json(AGENT_STATUS_FILE, {"status": {}})
    reg_agents = registry.get("agents", []) if isinstance(registry, dict) else []
    status_map = status.get("status", {}) if isinstance(status, dict) else {}
    if not isinstance(reg_agents, list):
        reg_agents = []
    if not isinstance(status_map, dict):
        status_map = {}
    rows: list[dict[str, Any]] = []
    for name in reg_agents:
        agent_name = str(name)
        row = status_map.get(agent_name, {})
        rows.append(
            {
                "agent_name": agent_name,
                "state": str(row.get("state", "registered" if row else "unknown")),
                "updated_at": str(row.get("updated_at", "")),
                "last_exit_code": row.get("last_exit_code"),
            }
        )
    return {"agents": rows}


@app.get("/api/patches")
def api_patches() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for child in sorted(PATCHSETS_DIR.iterdir(), key=lambda p: p.name):
        if not child.is_dir():
            continue
        manifest = child / "manifest.json"
        if not manifest.exists():
            continue
        payload = _read_json(manifest, {})
        if not isinstance(payload, dict):
            continue
        rows.append(
            {
                "id": str(payload.get("id") or child.name),
                "requires_approval": bool(payload.get("requires_approval", False)),
                "changes_count": len(payload.get("changes", [])) if isinstance(payload.get("changes"), list) else 0,
            }
        )
    return rows


@app.get("/api/actions")
def api_actions() -> list[dict[str, Any]]:
    return [{"id": key, "destructive": bool(spec["destructive"])} for key, spec in ACTION_ALLOWLIST.items()]


@app.post("/api/task")
def api_task(payload: TaskRequest) -> dict[str, Any]:
    queue = _read_json(QUEUE_FILE, [])
    if not isinstance(queue, list):
        queue = []

    task_id = f"task_{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}_{payload.type}"
    task = {
        "id": task_id,
        "type": payload.type,
        "title": payload.title,
        "payload": payload.payload,
        "status": "queued",
        "created_at": _now(),
        "started_at": None,
        "ended_at": None,
        "result": "",
    }
    queue.append(task)
    _write_json(QUEUE_FILE, queue)
    return task


@app.post("/api/action")
def api_action(payload: ActionRequest) -> dict[str, Any]:
    spec = ACTION_ALLOWLIST.get(payload.id)
    if not spec:
        raise HTTPException(status_code=400, detail="Action nicht erlaubt.")

    if spec.get("destructive", False) and payload.approval_token != APPROVAL_TOKEN:
        raise HTTPException(status_code=403, detail="Destruktive Action nur mit Approval-Token.")

    result = _safe_run_ps(Path(spec["script"]), payload.args)
    return {"action": payload.id, **result}


@app.get("/api/logs")
def api_logs(name: str = Query("server", min_length=1, max_length=32), lines: int = Query(200, ge=1, le=2000)) -> dict[str, Any]:
    if name not in LOG_ALLOWLIST:
        raise HTTPException(status_code=400, detail="Log nicht erlaubt.")
    path = _resolve_under_root(LOG_ALLOWLIST[name])
    content = path.read_text(encoding="utf-8", errors="replace").splitlines() if path.exists() else []
    return {"name": name, "lines": content[-lines:]}


@app.get("/api/sandbox")
def api_sandbox_log() -> dict[str, Any]:
    path = _resolve_under_root(LOG_ALLOWLIST["sandbox"])
    content = path.read_text(encoding="utf-8", errors="replace").splitlines() if path.exists() else []
    return {"name": "sandbox", "lines": content[-200:]}


@app.get("/api/governor/status")
def api_governor_status() -> dict[str, Any]:
    status = _read_json(GOVERNOR_STATUS_FILE, {})
    if not isinstance(status, dict):
        status = {}
    return {
        "active": bool(status.get("active", False)),
        "loop_count": int(status.get("loop_count", 0)),
        "last_task_id": str(status.get("last_task_id", "")),
        "last_result": str(status.get("last_result", "none")),
        "autopilot_allowed": bool(status.get("autopilot_allowed", False)),
        "manual_approval_required": bool(status.get("manual_approval_required", False)),
        "trust_score": float(status.get("trust_score", 0.0)),
        "queue_size": int(status.get("queue_size", 0)),
        "updated_at": str(status.get("updated_at", "")),
    }


@app.get("/api/governor/tasks")
def api_governor_tasks() -> list[dict[str, Any]]:
    data = _read_json(QUEUE_FILE, [])
    return data if isinstance(data, list) else []


@app.get("/api/governor/trust")
def api_governor_trust() -> dict[str, Any]:
    data = _read_json(TRUST_FILE, {})
    return data if isinstance(data, dict) else {}


@app.get("/api/brain/status")
def api_brain_status() -> dict[str, Any]:
    data = _read_json(BRAIN_STATUS_FILE, {})
    if not isinstance(data, dict):
        data = {}
    return {
        "active": bool(data.get("active", False)),
        "loop_count": int(data.get("loop_count", 0)),
        "last_run_at": str(data.get("last_run_at", "")),
        "dashboard_online": bool(data.get("dashboard_online", False)),
        "queue_size": int(data.get("queue_size", 0)),
        "decisions_count": int(data.get("decisions_count", 0)),
        "errors": int(data.get("errors", 0)),
    }


@app.get("/api/brain/decisions")
def api_brain_decisions() -> dict[str, Any]:
    data = _read_json(BRAIN_DECISIONS_FILE, {})
    if not isinstance(data, dict):
        data = {}
    decisions = data.get("decisions", [])
    return {
        "generated_at": str(data.get("generated_at", "")),
        "dashboard_online": bool(data.get("dashboard_online", False)),
        "decisions": decisions if isinstance(decisions, list) else [],
        "reasoning": data.get("reasoning", {}),
        "agent_messages_count": int(data.get("agent_messages_count", 0)),
    }


@app.get("/api/brain/memory")
def api_brain_memory() -> dict[str, Any]:
    system_events = _read_json(MEMORY_SYSTEM_EVENTS_FILE, [])
    decision_history = _read_json(MEMORY_DECISION_HISTORY_FILE, [])
    task_history = _read_json(MEMORY_TASK_HISTORY_FILE, [])
    if not isinstance(system_events, list):
        system_events = []
    if not isinstance(decision_history, list):
        decision_history = []
    if not isinstance(task_history, list):
        task_history = []
    return {
        "system_events_count": len(system_events),
        "decision_history_count": len(decision_history),
        "task_history_count": len(task_history),
        "system_events_tail": system_events[-20:],
        "decision_history_tail": decision_history[-20:],
        "task_history_tail": task_history[-20:],
    }


@app.get("/api/world/state")
def api_world_state() -> dict[str, Any]:
    data = _read_json(WORLD_STATE_FILE, {})
    return data if isinstance(data, dict) else {}


@app.get("/api/world/graph")
def api_world_graph() -> dict[str, Any]:
    data = _read_json(WORLD_GRAPH_FILE, {})
    return data if isinstance(data, dict) else {"nodes": [], "edges": [], "properties": {}}


@app.get("/api/world/projects")
def api_world_projects() -> dict[str, Any]:
    data = _read_json(WORLD_PROJECT_GRAPH_FILE, {})
    return data if isinstance(data, dict) else {"projects": []}


@app.get("/api/world/business")
def api_world_business() -> dict[str, Any]:
    data = _read_json(WORLD_BUSINESS_GRAPH_FILE, {})
    return data if isinstance(data, dict) else {"revenue_streams": [], "products": [], "platforms": [], "customers": {}}


@app.get("/api/reality/goals")
def api_reality_goals() -> dict[str, Any]:
    data = _read_json(REALITY_GOALS_FILE, {})
    return data if isinstance(data, dict) else {}


@app.get("/api/reality/strategy")
def api_reality_strategy() -> dict[str, Any]:
    data = _read_json(REALITY_STRATEGY_FILE, {})
    return data if isinstance(data, dict) else {"generated_at": "", "findings": [], "recommendations": []}


@app.get("/api/reality/finance")
def api_reality_finance() -> dict[str, Any]:
    data = _read_json(REALITY_FINANCE_FILE, {})
    return data if isinstance(data, dict) else {"revenue": 0.0, "costs": 0.0, "profit": 0.0, "growth": 0.0, "target": 0.0}


@app.get("/api/directive/status")
def api_directive_status() -> dict[str, Any]:
    data = _read_json(PRIME_STATUS_FILE, {})
    return data if isinstance(data, dict) else {"active": False, "loop_count": 0, "errors": 0}


@app.get("/api/directive/goals")
def api_directive_goals() -> dict[str, Any]:
    data = _read_json(PRIME_GOALS_FILE, {})
    return data if isinstance(data, dict) else {}


@app.get("/api/directive/rules")
def api_directive_rules() -> dict[str, Any]:
    data = _read_json(PRIME_RULES_FILE, {})
    return data if isinstance(data, dict) else {}


@app.get("/api/system/status")
def api_system_status() -> dict[str, Any]:
    data = _read_json(CONTROL_MATRIX_STATUS_FILE, {})
    return data if isinstance(data, dict) else {}


@app.get("/api/system/agents")
def api_system_agents() -> dict[str, Any]:
    data = _read_json(CONTROL_MATRIX_AGENTS_FILE, {})
    return data if isinstance(data, dict) else {}


@app.get("/api/system/activity")
def api_system_activity() -> dict[str, Any]:
    data = _read_json(CONTROL_MATRIX_ACTIVITY_FILE, {})
    return data if isinstance(data, dict) else {"events": []}


@app.get("/api/system/queue")
def api_system_queue() -> dict[str, Any]:
    data = _read_json(QUEUE_FILE, [])
    queue = data if isinstance(data, list) else []
    return {"size": len(queue), "items": queue[-50:]}


@app.get("/api/system/alerts")
def api_system_alerts() -> dict[str, Any]:
    data = _read_json(CONTROL_MATRIX_ALERTS_FILE, {})
    return data if isinstance(data, dict) else {"alerts": []}


@app.post("/api/system/command")
def api_system_command(payload: SystemCommandRequest) -> dict[str, Any]:
    if ControlMatrixCommandRouter is None:
        raise HTTPException(status_code=500, detail="Command router unavailable.")
    router = ControlMatrixCommandRouter()
    result = router.send(module=payload.module, action=payload.action, approval_token=payload.approval_token)
    return result if isinstance(result, dict) else {"ok": False, "error": "invalid_router_response"}


@app.get("/api/agents/status")
def api_agents_status() -> dict[str, Any]:
    status = _read_json(AGENT_STATUS_FILE, {"status": {}, "updated_at": ""})
    if not isinstance(status, dict):
        status = {"status": {}, "updated_at": ""}
    activity = _read_json(AGENT_ACTIVITY_FILE, {"events": []})
    events = activity.get("events", []) if isinstance(activity, dict) else []
    if not isinstance(events, list):
        events = []
    return {
        "status": status.get("status", {}),
        "updated_at": status.get("updated_at", ""),
        "activity_tail": events[-30:],
    }


@app.post("/api/agents/create")
def api_agents_create(payload: AgentCreateRequest) -> dict[str, Any]:
    if DeployAgentService is None:
        raise HTTPException(status_code=500, detail="Deploy service unavailable.")
    spec = {
        "agent_name": payload.agent_name,
        "purpose": payload.purpose,
        "tools": payload.tools,
        "permissions": payload.permissions,
        "template": payload.template,
    }
    requests = _read_json(AGENT_REQUESTS_FILE, [])
    if not isinstance(requests, list):
        requests = []
    request_row = {
        "id": f"agent_req_{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "created_at": _now(),
        "status": "pending",
        "spec": spec,
    }
    requests.append(request_row)
    _write_json(AGENT_REQUESTS_FILE, requests)

    service = DeployAgentService()
    result = service.deploy(spec)
    request_row["status"] = "done" if bool(result.get("ok", False)) else "failed"
    request_row["processed_at"] = _now()
    request_row["result"] = result
    _write_json(AGENT_REQUESTS_FILE, requests)

    activity = _read_json(AGENT_ACTIVITY_FILE, {"events": []})
    events = activity.get("events", []) if isinstance(activity, dict) else []
    if not isinstance(events, list):
        events = []
    events.append(
        {
            "time": _now(),
            "event": "api_agent_create",
            "detail": f"name={payload.agent_name} ok={result.get('ok', False)}",
        }
    )
    _write_json(AGENT_ACTIVITY_FILE, {"events": events[-1000:]})
    return {"request": request_row, "result": result}


@app.get("/api/commands")
def api_commands() -> dict[str, Any]:
    schema = _read_json(COMMAND_SCHEMA_FILE, {})
    if not isinstance(schema, dict):
        schema = {}
    return {
        "schema": schema,
        "help_path": str(COMMAND_HELP_FILE),
    }


@app.get("/api/commands/history")
def api_commands_history(limit: int = Query(100, ge=1, le=2000)) -> dict[str, Any]:
    rows = _read_json(COMMAND_LOG_FILE, [])
    if not isinstance(rows, list):
        rows = []
    return {"count": len(rows), "items": rows[-limit:]}


@app.get("/api/civ/org")
def api_civ_org() -> dict[str, Any]:
    data = _read_json(CIV_ORG_FILE, {})
    return data if isinstance(data, dict) else {}


@app.get("/api/civ/roles")
def api_civ_roles() -> dict[str, Any]:
    data = _read_json(CIV_ROLES_FILE, {})
    return data if isinstance(data, dict) else {"roles": []}


@app.get("/api/civ/workflows")
def api_civ_workflows() -> dict[str, Any]:
    data = _read_json(CIV_WORKFLOWS_FILE, {})
    return data if isinstance(data, dict) else {"states": [], "workflows": []}


@app.get("/api/civ/tickets")
def api_civ_tickets() -> list[dict[str, Any]]:
    data = _read_json(CIV_TICKETS_FILE, [])
    return data if isinstance(data, list) else []


@app.get("/api/civ/violations")
def api_civ_violations() -> list[dict[str, Any]]:
    data = _read_json(CIV_VIOLATIONS_FILE, [])
    return data if isinstance(data, list) else []


@app.get("/api/civ/scoreboard")
def api_civ_scoreboard() -> dict[str, Any]:
    data = _read_json(CIV_SCOREBOARD_FILE, {})
    return data if isinstance(data, dict) else {}


@app.post("/api/civ/tickets/create")
def api_civ_ticket_create(payload: CivTicketCreateRequest) -> dict[str, Any]:
    if civ_create_ticket is None:
        raise HTTPException(status_code=500, detail="Civilization ticket engine unavailable.")
    ticket = civ_create_ticket(
        {
            "title": payload.title,
            "requester_role": payload.requester_role,
            "owner_role": payload.owner_role,
            "priority": payload.priority,
            "risk": payload.risk,
            "workflow_id": payload.workflow_id,
            "status": "queued",
            "notes": payload.notes,
            "artifacts": payload.artifacts,
            "approvals": payload.approvals,
        }
    )
    return {"ok": True, "ticket": ticket}


@app.post("/api/civ/workflows/run")
def api_civ_workflow_run(payload: CivWorkflowRunRequest) -> dict[str, Any]:
    if civ_run_workflow is None:
        raise HTTPException(status_code=500, detail="Civilization workflow engine unavailable.")
    result = civ_run_workflow(
        ticket_id=payload.ticket_id,
        workflow_id=payload.workflow_id,
        simulation=payload.simulation,
        approval_token=payload.approval_token,
    )
    return {"ok": True, "result": result}
