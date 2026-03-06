from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PYTHON_CORE = ROOT.parent / "AppData" / "Local" / "Python" / "pythoncore-3.14-64" / "python.exe"
_PYTHON_CORE_EXISTS = PYTHON_CORE.exists()
RUNNERS_FILE = ROOT / "01_CORE" / "runners" / "runners.json"
TICKETS_FILE = ROOT / "01_CORE" / "civilization" / "tickets" / "tickets.json"
WORKFLOWS_FILE = ROOT / "01_CORE" / "civilization" / "workflows" / "workflows.json"
WORKFLOW_LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "workflow.log"
STATE_ENGINE_CURRENT = ROOT / "01_CORE" / "state_engine" / "data" / "current_state.json"

ACTION_MAP: dict[str, dict[str, Any]] = {
    "healthcheck": {
        "runner_id": "automation_runner",
        "command": [
            "pwsh",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ROOT / "run_healthcheck_hardened.ps1"),
        ],
        "cwd": str(ROOT),
        "expected_exit_codes": [0, 1],  # 0=ok, 1=warnings (same as repo_guardian)
    },
    "repo_guardian_preflight": {
        "runner_id": "repo_guardian_runner",
        "command": [
            "pwsh",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ROOT / "tools" / "repo_guardian" / "repo_guardian.ps1"),
            "-Mode",
            "preflight",
        ],
        "cwd": str(ROOT),
        "expected_exit_codes": [0, 1],
    },
    "dashboard_start": {
        "runner_id": "automation_runner",
        "command": [
            "pwsh",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ROOT / "01_CORE" / "monitoring" / "scripts" / "start_dashboard.ps1"),
            "-MaxAttempts",
            "1",
        ],
        "cwd": str(ROOT),
        "expected_exit_codes": [0],
    },
    "self_test": {
        "runner_id": "automation_runner",
        "command": [
            "pwsh",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ROOT / "01_CORE" / "vo3lkr_runner_pack_BC_telemetry_trust_v1" / "scripts" / "self_test.ps1"),
        ],
        "cwd": str(ROOT),
        "expected_exit_codes": [0],
    },
    "queue_worker_once": {
        "runner_id": "automation_runner",
        "command": [
            "pwsh",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ROOT / "01_CORE" / "queue" / "queue_worker.ps1"),
            "-MaxTasks",
            "1",
        ],
        "cwd": str(ROOT),
        "expected_exit_codes": [0],
    },
    "system_scan": {
        "runner_id": "automation_runner",
        "command": [
            "pwsh",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ROOT / "run_state_engine.ps1"),
        ],
        "cwd": str(ROOT),
        "expected_exit_codes": [0],
    },
    "backup": {
        "runner_id": "automation_runner",
        "command": [
            "pwsh",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ROOT / "05_SCRIPTS" / "vo3lkr_backup.ps1"),
            "-Once",
        ],
        "cwd": str(ROOT),
        "expected_exit_codes": [0],
    },
    "status_snapshot": {
        "runner_id": "automation_runner",
        "handler": "status_snapshot",
    },
    "workflow_evidence": {
        "runner_id": "automation_runner",
        "handler": "workflow_evidence",
    },
    "ticket_evidence": {
        "runner_id": "automation_runner",
        "handler": "ticket_evidence",
    },
    "incident_evidence": {
        "runner_id": "automation_runner",
        "handler": "incident_evidence",
    },
}


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def _update_runner_state(runner_id: str, state: str, last_result: str, runners_path: Path) -> None:
    rows = _read_json(runners_path, [])
    if not isinstance(rows, list):
        rows = []
    found = None
    for row in rows:
        if isinstance(row, dict) and row.get("id") == runner_id:
            found = row
            break
    if found is None:
        found = {"id": runner_id, "state": "idle", "last_update": "", "last_result": "none"}
        rows.append(found)
    found["state"] = state
    found["last_update"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    found["last_result"] = last_result
    _write_json(runners_path, rows)


def _nested_payload_map(task_payload: dict[str, Any]) -> dict[str, Any]:
    nested_task = task_payload.get("task", {}) if isinstance(task_payload.get("task", {}), dict) else {}
    nested_payload = nested_task.get("payload", {}) if isinstance(nested_task.get("payload", {}), dict) else {}
    inner_payload = nested_payload.get("payload", {}) if isinstance(nested_payload.get("payload", {}), dict) else {}
    return {
        "task": nested_task,
        "payload": nested_payload,
        "inner_payload": inner_payload,
    }


def _extract_workflow_id(task_payload: dict[str, Any]) -> str:
    nested = _nested_payload_map(task_payload)
    candidates = [
        task_payload.get("workflow_id", ""),
        nested["task"].get("workflow_id", ""),
        nested["payload"].get("workflow_id", ""),
        nested["inner_payload"].get("workflow_id", ""),
    ]
    for value in candidates:
        workflow_id = str(value).strip()
        if workflow_id:
            return workflow_id
    return ""


def _extract_ticket_id(task_payload: dict[str, Any]) -> str:
    nested = _nested_payload_map(task_payload)
    candidates = [
        task_payload.get("ticket_id", ""),
        nested["task"].get("ticket_id", ""),
        nested["payload"].get("ticket_id", ""),
        nested["inner_payload"].get("ticket_id", ""),
    ]
    for value in candidates:
        ticket_id = str(value).strip()
        if ticket_id:
            return ticket_id
    return ""


def _run_internal_handler(handler: str, task: dict[str, Any]) -> dict[str, Any]:
    payload = task.get("payload", {})
    if not isinstance(payload, dict):
        payload = {}
    nested = _nested_payload_map(payload)
    nested_task = nested["task"]

    if handler == "status_snapshot":
        state_exists = STATE_ENGINE_CURRENT.exists()
        result: dict[str, Any] = {
            "ok": True,
            "status_file": str(STATE_ENGINE_CURRENT),
            "status_file_exists": state_exists,
        }
        if state_exists:
            result["status"] = _read_json(STATE_ENGINE_CURRENT, {})
        return result

    if handler == "workflow_evidence":
        workflow_id = _extract_workflow_id(payload)
        workflows = _read_json(WORKFLOWS_FILE, {"workflows": []})
        workflow_exists = any(str(row.get("id", "")) == workflow_id for row in workflows.get("workflows", []) if isinstance(row, dict))
        workflow_log_tail = WORKFLOW_LOG_FILE.read_text(encoding="utf-8", errors="replace")[-4000:] if WORKFLOW_LOG_FILE.exists() else ""
        return {
            "ok": workflow_exists,
            "workflow_id": workflow_id,
            "workflow_exists": workflow_exists,
            "workflow_log_seen": workflow_id in workflow_log_tail if workflow_id else False,
        }

    if handler == "ticket_evidence":
        ticket_id = _extract_ticket_id(payload)
        tickets = _read_json(TICKETS_FILE, [])
        ticket = next((row for row in tickets if isinstance(row, dict) and str(row.get("id", "")) == ticket_id), None)
        return {
            "ok": ticket is not None,
            "ticket_id": ticket_id,
            "ticket_exists": ticket is not None,
            "ticket": ticket or {},
        }

    if handler == "incident_evidence":
        actions = payload.get("task", {}).get("payload", {}).get("actions_executed", []) if isinstance(payload.get("task", {}), dict) else []
        ticket_id = ""
        quarantine_seen = False
        for row in actions:
            if not isinstance(row, dict):
                continue
            if row.get("action") == "enable_quarantine":
                quarantine_seen = True
            if row.get("action") == "create_incident_ticket":
                ticket_id = str(row.get("ticket_id", "")).strip()
        tickets = _read_json(TICKETS_FILE, [])
        ticket_exists = any(isinstance(row, dict) and str(row.get("id", "")) == ticket_id for row in tickets)
        return {
            "ok": quarantine_seen and ticket_exists,
            "ticket_id": ticket_id,
            "quarantine_seen": quarantine_seen,
            "ticket_exists": ticket_exists,
        }

    raise ValueError(f"Unknown internal handler: {handler}")


def execute_task(task: dict[str, Any], runners_path: Path | None = None) -> dict[str, Any]:
    task_type = str(task.get("task_type", "")).strip().lower()
    spec = ACTION_MAP.get(task_type)
    if spec is None:
        raise ValueError(f"Unsupported task_type: {task_type}")

    payload = task.get("payload", {})
    if not isinstance(payload, dict):
        payload = {}

    runners_file = runners_path or RUNNERS_FILE
    env = os.environ.copy()
    env["PYTHONNOUSERSITE"] = "1"
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    env["VO3LKR_AUTOPILOT_TASK_ID"] = str(task.get("task_id", ""))
    env["VO3LKR_ROOT"] = str(ROOT)
    if _PYTHON_CORE_EXISTS:
        env["VO3LKR_PYTHON"] = str(PYTHON_CORE)

    runner_id = str(spec["runner_id"])
    _update_runner_state(runner_id, "running", f"task={task.get('task_id', '')}", runners_file)
    if "handler" in spec:
        internal = _run_internal_handler(str(spec["handler"]), task)
        ok = bool(internal.get("ok", False))
        last_result = f"done:{task.get('task_id', '')}" if ok else f"failed:{task.get('task_id', '')}"
        _update_runner_state(runner_id, "idle", last_result, runners_file)
        return {
            "ok": ok,
            "runner_id": runner_id,
            "command": ["internal_handler", str(spec["handler"])],
            "cwd": str(ROOT),
            "exit_code": 0 if ok else 1,
            "expected_exit_codes": [0],
            "stdout": json.dumps(internal, ensure_ascii=True),
            "stderr": "",
            "duration_seconds": 0.0,
            "internal_result": internal,
        }

    started = time.time()
    proc = subprocess.run(
        spec["command"],
        cwd=spec["cwd"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=int(payload.get("timeout_seconds", 900)),
        check=False,
    )
    duration = round(time.time() - started, 3)
    last_result = f"done:{task.get('task_id', '')}" if proc.returncode in spec["expected_exit_codes"] else f"failed:{task.get('task_id', '')}"
    _update_runner_state(runner_id, "idle", last_result, runners_file)

    return {
        "ok": proc.returncode in spec["expected_exit_codes"],
        "runner_id": runner_id,
        "command": spec["command"],
        "cwd": spec["cwd"],
        "exit_code": proc.returncode,
        "expected_exit_codes": spec["expected_exit_codes"],
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "duration_seconds": duration,
    }
