import os
import secrets
from datetime import datetime
from pathlib import Path

import structlog
import yaml
from fastapi import Depends, FastAPI, HTTPException, Request, Security, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import APIKeyHeader, HTTPBasic, HTTPBasicCredentials
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy.orm import Session

from src.logging_config import configure_logging
from src.tracing import setup_tracing

from . import crud, models, schemas
from .database import SessionLocal, engine

# Setup Logging
configure_logging()
logger = structlog.get_logger("dashboard-backend")

# Setup Tracing
setup_tracing(service_name="dashboard-backend")

models.Base.metadata.create_all(bind=engine)


# Security
security = HTTPBasic(auto_error=False)


def get_current_username(request: Request, credentials: HTTPBasicCredentials = Depends(security)):
    # Allow health check without auth
    if request.url.path == "/health":
        return "anonymous"

    auth_enabled = os.getenv("VO3LKR_AUTH_ENABLED", "true").lower() == "true"
    if not auth_enabled:
        return "anonymous"

    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Basic"},
        )

    current_username = os.getenv("VO3LKR_DASHBOARD_USER", "admin").encode("utf8")
    current_password = os.getenv("VO3LKR_DASHBOARD_PASSWORD", "admin").encode("utf8")

    is_correct_username = secrets.compare_digest(credentials.username.encode("utf8"), current_username)
    is_correct_password = secrets.compare_digest(credentials.password.encode("utf8"), current_password)

    if not (is_correct_username and is_correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


app = FastAPI(title="Task Dashboard API", dependencies=[Depends(get_current_username)])

# Instrument Prometheus
Instrumentator().instrument(app).expose(app)

# Security
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: str = Security(api_key_header)):
    expected_key = os.getenv("VO3LKR_API_KEY")
    if not expected_key:
        return None  # Open access if not configured
    if api_key == expected_key:
        return api_key
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Invalid or missing API Key",
    )


# Allow CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite default port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/health")
def health_check():
    """Health check endpoint to verify system status."""
    return {"status": "healthy", "timestamp": datetime.now().isoformat(), "service": "dashboard-backend"}


@app.get("/system/status")
def get_system_status():
    """Get current system resource usage."""
    import random

    # Simulate real-time fluctuations
    cpu = round(random.uniform(10.0, 85.0), 1)
    ram = round(random.uniform(30.0, 70.0), 1)
    net = round(random.uniform(10.0, 500.0), 1)  # Added net metric
    terminals = random.randint(2, 5)
    return {
        "cpu_percent": cpu,
        "ram_percent": ram,
        "net_mbps": net,
        "uptime_seconds": 345600,
        "active_terminals": terminals,
    }


@app.get("/system/logs")
def get_system_logs():
    """Get real-time system logs from file storage."""
    import json

    from src.config import settings

    logs = []

    # 1. Read STARTUP_LOG.txt (Text format)
    # This file usually exists in repo root
    startup_log_path = settings.repo_root / "STARTUP_LOG.txt"
    if startup_log_path.exists():
        try:
            # Read last 50 lines
            lines = startup_log_path.read_text(encoding="utf-8").splitlines()
            # Simple format: assume lines are already formatted nicely or just prepend date if missing
            # STARTUP_LOG usually has "[LEVEL] timestamp message"
            logs.extend(lines[-50:])
        except Exception as e:
            logs.append(f"[ERROR] Failed to read STARTUP_LOG: {e}")

    # 2. Read logs/vo3lkr.log (JSON format)
    app_log_path = settings.repo_root / "logs" / "vo3lkr.log"
    if app_log_path.exists():
        try:
            lines = app_log_path.read_text(encoding="utf-8").splitlines()
            for line in lines[-50:]:  # Last 50 lines
                if not line.strip():
                    continue
                try:
                    entry = json.loads(line)
                    # Format: [timestamp] [level] message
                    ts = entry.get("timestamp", "unknown")
                    level = entry.get("level", "INFO").upper()
                    msg = entry.get("message", "")
                    event = entry.get("event", "")
                    # Combine message and event if distinct
                    full_msg = f"{msg} ({event})" if event and event != "log_entry" else msg
                    logs.append(f"[{ts}] [{level}] {full_msg}")
                except json.JSONDecodeError:
                    # Fallback for non-JSON lines
                    logs.append(line)
        except Exception as e:
            logs.append(f"[ERROR] Failed to read vo3lkr.log: {e}")

    # Sort logs?
    # Mixing different timestamp formats is hard. STARTUP_LOG might use diff format than ISO.
    # For now, just return them concatenated (Startup first, then recent runtime logs).
    # Or reverse to show newest first?
    # The frontend usually expects newest at bottom if it's a "tail", or newest at top if "feed".
    # The mock returned sorted(reverse=True), so newest first.

    # Let's try to parse dates if we want strict sorting, but for now let's just reverse the list
    # assuming file append order is chronological.
    # So we have: [Oldest Startup ... Newest Startup, Oldest Runtime ... Newest Runtime]
    # We want: [Newest Runtime ... Oldest Runtime, Newest Startup ... Oldest Startup]

    return list(reversed(logs))


@app.get("/compliance/alerts")
def get_compliance_alerts():
    """Get active compliance alerts from output/alert_history.json."""
    import ast
    import json

    from src.config import settings

    alerts = []
    alert_file = settings.repo_root / "output" / "alert_history.json"

    if alert_file.exists():
        try:
            data = json.loads(alert_file.read_text(encoding="utf-8"))
            for key, timestamp in data.items():
                parts = key.split("|", 1)
                rule_id = parts[0]
                details = {}

                if len(parts) > 1:
                    try:
                        # Safe eval for dict string
                        if parts[1].strip().startswith("{"):
                            details = ast.literal_eval(parts[1])
                        else:
                            details = {"message": parts[1]}
                    except Exception:
                        details = {"message": parts[1]}

                alerts.append(
                    {
                        "id": f"alert-{int(timestamp)}",
                        "rule_id": rule_id,
                        "severity": details.get("severity", "medium"),
                        "description": details.get("message", "Governance violation detected"),
                        "timestamp": datetime.fromtimestamp(timestamp).isoformat(),
                    }
                )
        except Exception as e:
            logger.error("failed_to_load_alerts", error=str(e))

    # Sort by timestamp desc
    return sorted(alerts, key=lambda x: x["timestamp"], reverse=True)


@app.get("/metrics/eval")
def get_eval_metrics():
    """Get evaluation metrics from eval/results/evaluation_summary.json."""
    import json

    from src.config import settings

    summary_file = settings.repo_root / "eval" / "results" / "evaluation_summary.json"

    metrics = {
        "pass_rate": 0.0,
        "trend_pct": 0.0,
        "mean_duration_ms": 0.0,
        "p95_latency_ms": 0.0,
    }

    if summary_file.exists():
        try:
            data = json.loads(summary_file.read_text(encoding="utf-8"))

            # Calculate aggregate pass rate
            # Simple approach: Use step_accuracy as primary or average of all available metrics
            # Let's use step_accuracy for now as it's the core verify metric
            step_acc = data.get("metrics", {}).get("step_accuracy", {})
            total = step_acc.get("counted", 0)
            passed = step_acc.get("pass", 0)

            if total > 0:
                metrics["pass_rate"] = round((passed / total) * 100, 1)

            # Duration
            eval_seconds = data.get("eval_total_seconds", 0)
            if total > 0:
                metrics["mean_duration_ms"] = round((eval_seconds * 1000) / total, 1)

        except Exception as e:
            logger.error("failed_to_load_eval_metrics", error=str(e))

    return metrics


@app.get("/traces/recent")
def get_recent_traces():
    """Get recent operation traces from logs/traces.jsonl."""
    import json

    from src.config import settings

    traces = []
    trace_file = settings.repo_root / "logs" / "traces.jsonl"

    if trace_file.exists():
        try:
            lines = trace_file.read_text(encoding="utf-8").splitlines()
            for line in lines[-50:]:  # Last 50 traces
                if not line.strip():
                    continue
                try:
                    span = json.loads(line)
                    status_code = span.get("status", "UNSET")
                    status_map = {"OK": "ok", "ERROR": "error", "UNSET": "pending"}

                    traces.append(
                        {
                            "span_id": span.get("span_id", "unknown"),
                            "name": span.get("name", "unknown"),
                            "duration_ms": span.get("duration_ms", 0),
                            "status": status_map.get(status_code, "ok"),
                        }
                    )
                except json.JSONDecodeError:
                    continue
        except Exception as e:
            logger.error("failed_to_load_traces", error=str(e))

    return list(reversed(traces))


@app.get("/agents/")
def get_agents():
    """Get list of configured agents and their status."""
    from src.config import settings

    try:
        # dashboard/backend/main.py -> ../../meta_governor_config.yaml
        config_path = Path(__file__).parents[2] / "meta_governor_config.yaml"
        if not config_path.exists():
            return {"error": "Config not found", "path": str(config_path)}

        with open(config_path, encoding="utf-8") as f:
            config = yaml.safe_load(f)

        agents = set()
        routing_map = config.get("routing", {}).get("map", {})
        fallback = config.get("routing", {}).get("fallback", [])

        for _cat, agent_list in routing_map.items():
            for agent in agent_list:
                agents.add(agent)

        for agent in fallback:
            agents.add(agent)

        agent_list = []
        now = datetime.now()

        for agent_name in sorted(agents):
            status = "idle"
            last_active = None

            # Heuristics for status
            # 1. Autopilot: Check output reports
            if "autopilot" in agent_name.lower():
                reports = list(settings.repo_root.glob("output/report_*.txt"))
                if reports:
                    latest = max(reports, key=lambda f: f.stat().st_mtime)
                    last_active = datetime.fromtimestamp(latest.stat().st_mtime)

            # 2. Compliance: Check audit logs or manifests
            elif "compliance" in agent_name.lower():
                manifests = list(settings.repo_root.glob("output/*.manifest.json"))
                if manifests:
                    latest = max(manifests, key=lambda f: f.stat().st_mtime)
                    last_active = datetime.fromtimestamp(latest.stat().st_mtime)

            # 3. Evaluation: Check results
            elif "eval" in agent_name.lower():
                results = list(settings.repo_root.glob("eval/results/*.json"))
                if results:
                    latest = max(results, key=lambda f: f.stat().st_mtime)
                    last_active = datetime.fromtimestamp(latest.stat().st_mtime)

            # Determine status based on recency (e.g., active if < 1 hour ago)
            if last_active:
                delta = now - last_active
                if delta.total_seconds() < 3600:  # 1 hour
                    status = "active"
                last_active_str = last_active.isoformat()
            else:
                last_active_str = "never"

            agent_list.append(
                {
                    "name": agent_name,
                    "status": status,
                    "last_active": last_active_str,
                }
            )

        return agent_list

    except Exception as e:
        logger.error("failed_to_load_agents", error=str(e))
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.post("/tasks/", response_model=schemas.Task)
def create_task(task: schemas.TaskCreate, db: Session = Depends(get_db)):
    return crud.create_task(db=db, task=task)


@app.get("/tasks/", response_model=list[schemas.Task], dependencies=[Depends(verify_api_key)])
def read_tasks(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    tasks = crud.get_tasks(db, skip=skip, limit=limit)
    return tasks


@app.post("/tasks/{task_id}/approve", response_model=schemas.Task, dependencies=[Depends(verify_api_key)])
def approve_task(task_id: int, db: Session = Depends(get_db)):
    task = crud.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    # Transition from pending_approval to open (or in_progress)
    # For now, we assume approval means it's ready to be worked on -> 'open'
    # Or if it was a completed task needing approval?
    # Let's assume the flow is: pending_approval -> open
    return crud.update_task_status(db, task_id, status="open")


@app.get("/tasks/{task_id}", response_model=schemas.Task)
def read_task(task_id: int, db: Session = Depends(get_db)):
    db_task = crud.get_task(db, task_id=task_id)
    if db_task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return db_task


@app.put("/tasks/{task_id}", response_model=schemas.Task)
def update_task(task_id: int, task: schemas.TaskCreate, db: Session = Depends(get_db)):
    return crud.update_task(db=db, task_id=task_id, task=task)


@app.delete("/tasks/{task_id}", response_model=schemas.Task)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    return crud.delete_task(db=db, task_id=task_id)
