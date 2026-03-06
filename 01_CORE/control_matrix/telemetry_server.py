from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI
import uvicorn

ROOT = Path(os.environ.get("VO3LKR_ROOT", Path(__file__).resolve().parents[2])).resolve()
CONTROL_DIR = ROOT / "01_CORE" / "control_matrix"
QUEUE_FILE = ROOT / "01_CORE" / "queue" / "queue.json"
OBSERVABILITY_SUMMARY_FILE = ROOT / "01_CORE" / "observability" / "data" / "observability_summary.json"

SYSTEM_STATUS_FILE = CONTROL_DIR / "system_status.json"
AGENT_MONITOR_FILE = CONTROL_DIR / "agent_monitor.json"
ACTIVITY_STREAM_FILE = CONTROL_DIR / "activity_stream.json"


def _read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


app = FastAPI(title="VO3LK3R Control Matrix Telemetry", version="11.0.0")


@app.get("/api/system/status")
def api_system_status() -> dict[str, Any]:
    data = _read_json(SYSTEM_STATUS_FILE, {})
    return data if isinstance(data, dict) else {}


@app.get("/api/system/agents")
def api_system_agents() -> dict[str, Any]:
    data = _read_json(AGENT_MONITOR_FILE, {})
    return data if isinstance(data, dict) else {}


@app.get("/api/system/activity")
def api_system_activity() -> dict[str, Any]:
    data = _read_json(ACTIVITY_STREAM_FILE, {})
    return data if isinstance(data, dict) else {"events": []}


@app.get("/api/system/queue")
def api_system_queue() -> dict[str, Any]:
    queue = _read_json(QUEUE_FILE, [])
    if not isinstance(queue, list):
        queue = []
    return {"size": len(queue), "items": queue[-50:]}


@app.get("/api/system/observability")
def api_system_observability() -> dict[str, Any]:
    data = _read_json(OBSERVABILITY_SUMMARY_FILE, {})
    if not isinstance(data, dict):
        return {}
    command_bus = data.get("command_bus")
    agent_kernel = data.get("agent_kernel")
    module_summary = data.get("module_summary")
    dashboard = data.get("dashboard")
    return {
        "generated_at_utc": data.get("generated_at_utc"),
        "sync_status": data.get("sync_status"),
        "observed_system_status": data.get("observed_system_status"),
        "module_summary": module_summary if isinstance(module_summary, dict) else {},
        "command_bus": command_bus if isinstance(command_bus, dict) else {},
        "agent_kernel": agent_kernel if isinstance(agent_kernel, dict) else {},
        "dashboard": dashboard if isinstance(dashboard, dict) else {},
    }


def run(host: str = "127.0.0.1", port: int = 8788) -> None:
    uvicorn.run(app, host=host, port=port, log_level="info")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run VO3LK3R Control Matrix telemetry server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8788)
    args = parser.parse_args()
    run(host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
