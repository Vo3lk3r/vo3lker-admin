from __future__ import annotations

import re
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
PORT_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "port.txt"
STATE_ENGINE_CURRENT = ROOT / "01_CORE" / "state_engine" / "data" / "current_state.json"
TICKETS_FILE = ROOT / "01_CORE" / "civilization" / "tickets" / "tickets.json"
WORKFLOWS_FILE = ROOT / "01_CORE" / "civilization" / "workflows" / "workflows.json"
BACKUP_LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "backup.log"


def _http_200(url: str) -> tuple[bool, int]:
    try:
        with urlopen(url, timeout=5) as response:
            return response.status == 200, int(response.status)
    except URLError:
        return False, 0


def _extract_report_path(stdout: str, key: str) -> str:
    match = re.search(rf"{re.escape(key)}=(.+)", stdout)
    return match.group(1).strip() if match else ""


def verify_task(task: dict, execution: dict) -> dict:
    task_type = str(task.get("task_type", "")).strip().lower()
    exit_code = int(execution.get("exit_code", -1))

    if task_type == "healthcheck":
        report_json = _extract_report_path(execution.get("stdout", ""), "REPORT_JSON")
        report_exists = Path(report_json).exists() if report_json else False
        return {
            "ok": exit_code in (0, 1) and report_exists,
            "mode": "healthcheck_report",
            "exit_code": exit_code,
            "report_json": report_json,
            "report_exists": report_exists,
        }

    if task_type == "repo_guardian_preflight":
        report_json = ROOT / "tools" / "repo_guardian" / "out" / "repo_guardian_preflight_latest.json"
        report_txt = ROOT / "tools" / "repo_guardian" / "out" / "repo_guardian_preflight_latest.txt"
        rj_exists = report_json.exists()
        rt_exists = report_txt.exists()
        return {
            "ok": exit_code in (0, 1) and rj_exists and rt_exists,
            "mode": "repo_guardian_report",
            "exit_code": exit_code,
            "report_status": "warn" if exit_code == 1 else "pass",
            "report_json": str(report_json),
            "report_txt": str(report_txt),
            "report_json_exists": rj_exists,
            "report_txt_exists": rt_exists,
        }

    if task_type == "dashboard_start":
        port = "8787"
        if PORT_FILE.exists():
            raw = PORT_FILE.read_text(encoding="utf-8", errors="replace").strip()
            if raw.isdigit():
                port = raw
        api_ok, api_status = _http_200(f"http://127.0.0.1:{port}/api/status")
        dashboard_ok, dashboard_status = _http_200(f"http://127.0.0.1:{port}/dashboard.html")
        return {
            "ok": exit_code == 0 and api_ok and dashboard_ok,
            "mode": "dashboard_http",
            "exit_code": exit_code,
            "port": int(port),
            "api_status": api_status,
            "dashboard_status": dashboard_status,
        }

    if task_type == "self_test":
        return {
            "ok": exit_code == 0,
            "mode": "runner_self_test",
            "exit_code": exit_code,
        }

    if task_type == "queue_worker_once":
        log_path = ROOT / "01_CORE" / "monitoring" / "logs" / "runner.log"
        tail = log_path.read_text(encoding="utf-8", errors="replace")[-4000:] if log_path.exists() else ""
        return {
            "ok": exit_code == 0 and "queue_worker" in tail,
            "mode": "log_append",
            "exit_code": exit_code,
            "log_path": str(log_path),
            "log_contains_queue_worker": "queue_worker" in tail,
        }

    if task_type == "system_scan":
        state_exists = STATE_ENGINE_CURRENT.exists()
        return {
            "ok": exit_code == 0 and state_exists,
            "mode": "state_engine_report",
            "exit_code": exit_code,
            "current_state": str(STATE_ENGINE_CURRENT),
            "current_state_exists": state_exists,
        }

    if task_type == "backup":
        tail = BACKUP_LOG_FILE.read_text(encoding="utf-8", errors="replace")[-4000:] if BACKUP_LOG_FILE.exists() else ""
        backup_logged = "backup_created" in tail and "backup_script_run" in tail
        return {
            "ok": exit_code == 0 and backup_logged,
            "mode": "backup_report",
            "exit_code": exit_code,
            "backup_log": str(BACKUP_LOG_FILE),
            "backup_log_exists": BACKUP_LOG_FILE.exists(),
            "backup_logged": backup_logged,
        }

    if task_type == "status_snapshot":
        internal = execution.get("internal_result", {})
        return {
            "ok": bool(internal.get("status_file_exists", False)),
            "mode": "status_snapshot",
            "exit_code": exit_code,
            "status_file": internal.get("status_file", str(STATE_ENGINE_CURRENT)),
            "status_file_exists": bool(internal.get("status_file_exists", False)),
        }

    if task_type == "workflow_evidence":
        internal = execution.get("internal_result", {})
        workflow_id = str(internal.get("workflow_id", ""))
        return {
            "ok": bool(internal.get("workflow_exists", False)),
            "mode": "workflow_evidence",
            "exit_code": exit_code,
            "workflow_id": workflow_id,
            "workflow_exists": bool(internal.get("workflow_exists", False)),
            "workflow_log_seen": bool(internal.get("workflow_log_seen", False)),
            "workflows_file": str(WORKFLOWS_FILE),
        }

    if task_type == "ticket_evidence":
        internal = execution.get("internal_result", {})
        return {
            "ok": bool(internal.get("ticket_exists", False)),
            "mode": "ticket_evidence",
            "exit_code": exit_code,
            "ticket_id": str(internal.get("ticket_id", "")),
            "ticket_exists": bool(internal.get("ticket_exists", False)),
            "tickets_file": str(TICKETS_FILE),
        }

    if task_type == "incident_evidence":
        internal = execution.get("internal_result", {})
        return {
            "ok": bool(internal.get("quarantine_seen", False) and internal.get("ticket_exists", False)),
            "mode": "incident_evidence",
            "exit_code": exit_code,
            "ticket_id": str(internal.get("ticket_id", "")),
            "quarantine_seen": bool(internal.get("quarantine_seen", False)),
            "ticket_exists": bool(internal.get("ticket_exists", False)),
        }

    return {
        "ok": False,
        "mode": "command_success",
        "exit_code": exit_code,
        "error": "verification_mode_not_defined",
    }
