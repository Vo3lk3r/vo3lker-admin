from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[2]
STATUS_FILE = ROOT / "01_CORE" / "monitoring" / "system_status.json"
OBSERVABILITY_FILE = ROOT / "01_CORE" / "observability" / "data" / "current_observability.json"
SYSTEM_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "system.log"
WORKFLOW_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "workflow.log"
COMMAND_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "command.log"
TICKETS_FILE = ROOT / "01_CORE" / "civilization" / "tickets" / "tickets.json"
WORKFLOWS_FILE = ROOT / "01_CORE" / "civilization" / "workflows" / "workflows.json"
ACTION_LOG = ROOT / "01_CORE" / "civilization" / "scripts" / "civilization_actions.log.jsonl"
DASHBOARD_FILE = ROOT / "01_CORE" / "control_matrix" / "dashboard.html"
CLIENT_FILE = ROOT / "01_CORE" / "control_matrix" / "telemetry_client.js"
STATIC_DIR = ROOT / "01_CORE" / "control_matrix" / "static"
GUARDIAN_TAB_JS = STATIC_DIR / "guardian_tab.js"
GUARDIAN_TAB_CSS = STATIC_DIR / "guardian_tab.css"
AGENT_FACTORY_TAB_JS = STATIC_DIR / "agent_factory_tab.js"
AGENT_FACTORY_TAB_CSS = STATIC_DIR / "agent_factory_tab.css"
AGENT_ACTIVITY_TAB_JS = STATIC_DIR / "agent_activity_tab.js"
AGENT_ACTIVITY_TAB_CSS = STATIC_DIR / "agent_activity_tab.css"
AGENT_OUTPUT_VIEWER_JS = STATIC_DIR / "agent_output_viewer.js"
AGENT_OUTPUT_VIEWER_CSS = STATIC_DIR / "agent_output_viewer.css"
AGENT_KPI_TAB_JS = STATIC_DIR / "agent_kpi_tab.js"
AGENT_KPI_TAB_CSS = STATIC_DIR / "agent_kpi_tab.css"
PIPELINE_KPI_TAB_JS = STATIC_DIR / "pipeline_kpi_tab.js"
PIPELINE_KPI_TAB_CSS = STATIC_DIR / "pipeline_kpi_tab.css"
CONTENT_FACTORY_TAB_JS = STATIC_DIR / "content_factory_tab.js"
CONTENT_FACTORY_TAB_CSS = STATIC_DIR / "content_factory_tab.css"
RUN_TOPICS_TAB_JS = STATIC_DIR / "run_topics_tab.js"
RUN_TOPICS_TAB_CSS = STATIC_DIR / "run_topics_tab.css"
RESTORE_TAB_JS = STATIC_DIR / "restore_tab.js"
RESTORE_TAB_CSS = STATIC_DIR / "restore_tab.css"
SYSTEM_TAB_JS = STATIC_DIR / "system_tab.js"
RUNNER_TAB_JS = STATIC_DIR / "runner_tab.js"
QUEUE_TAB_JS = STATIC_DIR / "queue_tab.js"
RECOVERY_TAB_JS = STATIC_DIR / "recovery_tab.js"
FACTORY_TAB_JS = STATIC_DIR / "factory_tab.js"
GUARDIAN_POLICY = ROOT / "01_CORE" / "guardian" / "guardian_policy.json"
GUARDIAN_ALLOWLIST = ROOT / "01_CORE" / "guardian" / "action_allowlist.json"
GUARDIAN_VIOLATIONS = ROOT / "01_CORE" / "guardian" / "violations.json"
GUARDIAN_LOG = ROOT / "01_CORE" / "guardian" / "logs" / "guardian.log"
CONTROL_MATRIX_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "control_matrix.log"
QUARANTINE_ON_PS = ROOT / "05_SCRIPTS" / "vo3lkr_quarantine_on.ps1"
QUARANTINE_OFF_PS = ROOT / "05_SCRIPTS" / "vo3lkr_quarantine_off.ps1"
AGENT_REGISTRY_FILE = ROOT / "01_CORE" / "agent_factory" / "registry" / "agents_registry.json"
AGENT_REQUESTS_FILE = ROOT / "01_CORE" / "agent_factory" / "requests" / "agent_requests.json"
AGENT_TEMPLATES_DIR = ROOT / "01_CORE" / "agent_factory" / "templates"
AGENT_LOGS_DIR = ROOT / "01_CORE" / "monitoring" / "logs" / "agents"
KPI_STATE_FILE = ROOT / "01_CORE" / "agent_factory" / "telemetry" / "kpi_state.json"
PIPELINE_KPI_STATE_FILE = ROOT / "01_CORE" / "pipelines" / "revenue_v1" / "kpi_state.json"
CONTENT_FACTORY_KPI_FILE = ROOT / "01_CORE" / "content_factory" / "kpi.json"
CONTENT_FACTORY_RUNS_DIR = ROOT / "04_OUTPUT" / "content_factory_runs"
CONTENT_FACTORY_RUN_SCRIPT = ROOT / "05_SCRIPTS" / "vo3lkr_content_factory.ps1"
TOPIC_RUNNER_SCRIPT = ROOT / "05_SCRIPTS" / "vo3lkr_topics_run.ps1"
TOPIC_STOP_SCRIPT = ROOT / "01_CORE" / "orchestrator" / "stop_manager.py"
TOPIC_RUNS_DIR = ROOT / "04_OUTPUT" / "topic_runs"
TOPIC_ORCHESTRATOR_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "topic_orchestrator.log"
TOPIC_ORCHESTRATOR_CONFIG = ROOT / "01_CORE" / "orchestrator" / "orchestrator_config.json"
TOPIC_API_STATE = ROOT / "01_CORE" / "orchestrator" / "topic_api_runs.json"
TOPIC_API_RUN_LOG_DIR = ROOT / "01_CORE" / "orchestrator" / "runs"
TOPIC_RUN_STATE = ROOT / "01_CORE" / "orchestrator" / "run_state.json"
BACKUP_DIR = ROOT / "04_OUTPUT" / "backups"
BACKUP_INDEX_FILE = ROOT / "01_CORE" / "backup" / "backup_index.json"
RESTORE_UI_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "restore_ui.log"
SERVER_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "server.log"
RUNNER_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "runner.log"
SELF_HEAL_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "self_heal.log"
RECOVERY_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "recovery.log"
RUNNERS_FILE = ROOT / "01_CORE" / "runners" / "runners.json"
QUEUE_FILE = ROOT / "01_CORE" / "queue" / "queue.json"
START_DASHBOARD_SCRIPT = ROOT / "01_CORE" / "monitoring" / "scripts" / "start_dashboard.ps1"
STOP_DASHBOARD_SCRIPT = ROOT / "01_CORE" / "monitoring" / "scripts" / "stop_dashboard.ps1"
QUEUE_WORKER_SCRIPT = ROOT / "01_CORE" / "monitoring" / "scripts" / "queue_worker.ps1"
VALID_AGENT_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
ALLOWED_TEXT_EXTENSIONS = {".txt", ".md", ".json", ".csv", ".log"}
MAX_READ_BYTES = 200 * 1024
STRICT_OUTPUT_ROOTS = {
    (ROOT / "04_OUTPUT" / "research").resolve(strict=False),
    (ROOT / "04_OUTPUT" / "content").resolve(strict=False),
    (ROOT / "04_OUTPUT" / "revenue").resolve(strict=False),
    (ROOT / "04_OUTPUT" / "agents").resolve(strict=False),
}

try:
    from agent_factory.security.agent_sandbox_enforcer import allowed_paths_for
except Exception:
    def allowed_paths_for(_agent_id: str) -> list[str]:
        return []

try:
    from agent_factory.telemetry.kpi_engine import generate_kpi_state
except Exception:
    def generate_kpi_state() -> dict[str, Any]:
        return _read_json(KPI_STATE_FILE, {"generated_at": "", "agents": []})

try:
    from pipelines.revenue_v1.kpi_engine import generate_pipeline_kpi_state
except Exception:
    def generate_pipeline_kpi_state() -> dict[str, Any]:
        return _read_json(
            PIPELINE_KPI_STATE_FILE,
            {
                "generated_at": "",
                "runs_last_24h": 0,
                "runs_last_7d": 0,
                "success_rate": 0.0,
                "avg_duration_seconds": 0.0,
                "errors_last_24h": 0,
                "last_run_time": "",
                "outputs_created_last_24h": 0,
            },
        )

try:
    from backup.restore_engine import list_backups_metadata, restore_backup
except Exception:
    def list_backups_metadata() -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        if BACKUP_DIR.exists():
            for path in sorted(BACKUP_DIR.glob("backup_*.zip"), key=lambda p: p.stat().st_mtime, reverse=True):
                stat = path.stat()
                rows.append(
                    {
                        "name": path.name,
                        "path": str(path),
                        "size": int(stat.st_size),
                        "last_modified": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
                    }
                )
        _write_json(BACKUP_INDEX_FILE, {"updated_at": _now_iso8601(), "backups": rows})
        return rows

    def restore_backup(backup_file: str, confirm: bool = False) -> dict[str, Any]:
        raise RuntimeError("restore_engine_unavailable")


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ensure_logs() -> None:
    for path in (SYSTEM_LOG, WORKFLOW_LOG, COMMAND_LOG):
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_text("", encoding="utf-8")


def _append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def _log(path: Path, event: str, payload: dict[str, Any]) -> None:
    _append_jsonl(path, {"time": _now_iso8601(), "event": event, "payload": payload})


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def _read_jsonl_tail(path: Path, limit: int = 50) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines()[-limit:]:
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def _sanitize_requests(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    sanitized = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        sanitized.append(
            {
                "request_id": str(row.get("request_id", "")),
                "agent_name": str(row.get("agent_name", "")),
                "role": str(row.get("role", "")),
                "purpose": str(row.get("purpose", "")),
                "allowed_actions": row.get("allowed_actions", []),
                "risk_ceiling": str(row.get("risk_ceiling", "")),
                "status": str(row.get("status", "")),
            }
        )
    return sanitized


def _registry_agent_ids() -> set[str]:
    data = _read_json(AGENT_REGISTRY_FILE, {"agents": []})
    rows = data.get("agents", []) if isinstance(data, dict) else []
    result: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        agent_id = str(row.get("agent_id", "")).strip()
        if VALID_AGENT_ID.match(agent_id):
            result.add(agent_id)
    return result


def _read_agent_log(agent_id: str, lines: int, search: str) -> list[dict[str, Any]]:
    log_path = AGENT_LOGS_DIR / f"{agent_id}.jsonl"
    if not log_path.exists():
        return []
    query = search.strip().lower()
    selected = log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-lines:]
    rows: list[dict[str, Any]] = []
    for line in selected:
        text = line.strip()
        if not text:
            continue
        if query and query not in text.lower():
            continue
        try:
            row = json.loads(text)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def _within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def _allowed_output_roots(agent_id: str) -> list[Path]:
    roots: list[Path] = []
    for raw in allowed_paths_for(agent_id):
        candidate = Path(str(raw)).resolve(strict=False)
        if candidate in STRICT_OUTPUT_ROOTS:
            roots.append(candidate)
    if not roots:
        default_root = (ROOT / "04_OUTPUT" / "agents").resolve(strict=False)
        if default_root in STRICT_OUTPUT_ROOTS:
            roots.append(default_root)
    unique: list[Path] = []
    for root in roots:
        if root not in unique:
            unique.append(root)
    return unique


def _is_text_payload(data: bytes) -> bool:
    if b"\x00" in data:
        return False
    sample = data[:4096]
    if not sample:
        return True
    try:
        sample.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def _list_output_files(agent_id: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for root in _allowed_output_roots(agent_id):
        if not root.exists() or not root.is_dir():
            continue
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix.lower() not in ALLOWED_TEXT_EXTENSIONS:
                continue
            resolved = path.resolve(strict=False)
            if not _within(resolved, root):
                continue
            stat = path.stat()
            rows.append(
                {
                    "name": path.name,
                    "size": int(stat.st_size),
                    "modified": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
                    "relative_path": str(path.relative_to(root)).replace("\\", "/"),
                    "root": str(root.relative_to(ROOT)).replace("\\", "/"),
                }
            )
    rows.sort(key=lambda row: row["modified"], reverse=True)
    return rows


def _resolve_output_file(agent_id: str, rel_path: str) -> Path | None:
    value = str(rel_path or "").strip().replace("/", "\\")
    if not value or ".." in Path(value).parts or Path(value).is_absolute():
        return None
    if Path(value).suffix.lower() not in ALLOWED_TEXT_EXTENSIONS:
        return None
    for root in _allowed_output_roots(agent_id):
        candidate = (root / value).resolve(strict=False)
        if _within(candidate, root) and candidate.exists() and candidate.is_file():
            return candidate
    return None


def _pid_running(pid: int) -> bool:
    proc = subprocess.run(
        ["tasklist", "/FI", f"PID eq {pid}"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    text = (proc.stdout or "") + (proc.stderr or "")
    return str(pid) in text and "No tasks are running" not in text and "Keine Aufgaben" not in text


def _governor_stopped() -> bool:
    candidates = [
        ROOT / "01_CORE" / "governor" / "governor.pid",
        ROOT / "01_CORE" / "monitoring" / "logs" / "governor.pid",
    ]
    any_running = False
    for file in candidates:
        if not file.exists():
            continue
        raw = file.read_text(encoding="ascii", errors="ignore").strip()
        if raw.isdigit() and _pid_running(int(raw)):
            any_running = True
            break
    return not any_running


def _quarantine_enabled() -> bool:
    policy = _read_json(GUARDIAN_POLICY, {})
    return bool(policy.get("quarantine_enabled", False)) if isinstance(policy, dict) else False


def _latest_factory_run() -> Path | None:
    if not CONTENT_FACTORY_RUNS_DIR.exists() or not CONTENT_FACTORY_RUNS_DIR.is_dir():
        return None
    rows = [p for p in CONTENT_FACTORY_RUNS_DIR.iterdir() if p.is_dir() and p.name.startswith("CF-")]
    if not rows:
        return None
    rows.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return rows[0]


def _topic_config_topics() -> list[str]:
    data = _read_json(TOPIC_ORCHESTRATOR_CONFIG, {})
    rows = data.get("topics", []) if isinstance(data, dict) else []
    if not isinstance(rows, list):
        return []
    result: list[str] = []
    for row in rows:
        text = str(row).strip()
        if text:
            result.append(text)
    return result


def _topic_state() -> dict[str, Any]:
    data = _read_json(TOPIC_API_STATE, {"runs": {}})
    if not isinstance(data, dict):
        return {"runs": {}}
    runs = data.get("runs")
    if not isinstance(runs, dict):
        return {"runs": {}}
    return data


def _topic_state_save(state: dict[str, Any]) -> None:
    _write_json(TOPIC_API_STATE, state)


def _topic_progress(run_id: str) -> int:
    if not TOPIC_ORCHESTRATOR_LOG.exists():
        return 0
    done = 0
    for line in TOPIC_ORCHESTRATOR_LOG.read_text(encoding="utf-8", errors="replace").splitlines():
        text = line.strip()
        if not text:
            continue
        try:
            row = json.loads(text)
        except json.JSONDecodeError:
            continue
        if not isinstance(row, dict):
            continue
        if str(row.get("run_id", "")) != run_id:
            continue
        if str(row.get("event", "")) == "topic_run":
            done += 1
    return done


def _topic_refresh(row: dict[str, Any]) -> dict[str, Any]:
    done_file = Path(str(row.get("done_file", "")))
    status = str(row.get("status", "unknown"))
    if done_file.exists():
        code_text = done_file.read_text(encoding="utf-8", errors="replace").strip()
        try:
            code = int(code_text)
        except ValueError:
            code = 1
        row["exit_code"] = code
        row["status"] = "completed" if code == 0 else "failed"
        row["finished_at"] = row.get("finished_at", _now_iso8601())
        return row

    pid = int(row.get("pid", 0))
    if status == "running" and not _pid_running(pid):
        row["status"] = "failed"
        row["exit_code"] = int(row.get("exit_code", 1))
        row["finished_at"] = row.get("finished_at", _now_iso8601())
    return row


def _tail_text(path: Path, lines: int) -> list[str]:
    if not path.exists():
        return []
    rows = path.read_text(encoding="utf-8", errors="replace").splitlines()
    return rows[-lines:]


def _run_ps_script(script: Path, args: list[str] | None = None, timeout: int = 180) -> dict[str, Any]:
    if not script.exists():
        return {"ok": False, "error": "script_missing", "script": str(script)}
    cmd = ["pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)]
    if args:
        cmd.extend(args)
    proc = subprocess.run(
        cmd,
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    return {
        "ok": proc.returncode == 0,
        "exit_code": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "script": str(script),
    }


def _memory_status() -> dict[str, Any]:
    if os.name != "nt":
        return {"total_mb": None, "free_mb": None, "used_mb": None}

    # Windows memory query without external dependencies.
    import ctypes

    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    status = MEMORYSTATUSEX()
    status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return {"total_mb": None, "free_mb": None, "used_mb": None}

    total_mb = int(status.ullTotalPhys / (1024 * 1024))
    free_mb = int(status.ullAvailPhys / (1024 * 1024))
    return {"total_mb": total_mb, "free_mb": free_mb, "used_mb": total_mb - free_mb}


def build_status() -> dict[str, Any]:
    def _collect_status() -> dict[str, Any]:
        disk = shutil.disk_usage(str(ROOT))
        observability = _read_json(OBSERVABILITY_FILE, {})
        observability_summary = {}
        if isinstance(observability, dict):
            observability_summary = {
                "sync_status": str(observability.get("sync_status", "")),
                "observed_system_status": str(observability.get("observed_system_status", "")),
                "run_id": str(observability.get("run_id", "")),
                "module_summary": observability.get("module_summary", {}),
                "findings": observability.get("findings", {}),
                "dashboard": observability.get("dashboard", {}),
            }
        return {
            "CPU": {"cores": os.cpu_count()},
            "RAM": _memory_status(),
            "DISK": {
                "total_gb": round(disk.total / (1024**3), 2),
                "used_gb": round(disk.used / (1024**3), 2),
                "free_gb": round(disk.free / (1024**3), 2),
            },
            "TIME": _now_iso8601(),
            "observability": observability_summary,
        }

    from guardian.integration.runner_guard import execute_guarded

    guarded = execute_guarded(
        source="monitoring",
        action="system_scan",
        params={"path": str(ROOT), "network": False, "destructive": False, "write_mb": 0},
        approval_token="",
        executor=lambda: (True, "system_scan_allowed"),
    )
    if not guarded.get("ok", False):
        blocked = {
            "CPU": {},
            "RAM": {},
            "DISK": {},
            "TIME": _now_iso8601(),
            "guardian": {"status": "blocked", "reason": guarded.get("reason", "guardian_blocked")},
        }
        STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)
        STATUS_FILE.write_text(json.dumps(blocked, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
        return blocked

    status = _collect_status()
    STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATUS_FILE.write_text(json.dumps(status, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    return status


class TelemetryHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict[str, Any] | list[Any]) -> None:
        body = json.dumps(payload, ensure_ascii=True, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path, content_type: str) -> None:
        if not path.exists():
            self._send_json(404, {"error": "not_found", "path": str(path)})
            return
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, _format: str, *args: Any) -> None:
        _log(COMMAND_LOG, "http_access", {"message": _format % args})

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        _log(COMMAND_LOG, "http_request", {"method": "GET", "path": path})

        if path == "/api/status":
            self._send_json(200, build_status())
            return
        if path == "/api/observability":
            data = _read_json(OBSERVABILITY_FILE, {"error": "observability_unavailable"})
            self._send_json(200, data if isinstance(data, dict) else {"error": "observability_unavailable"})
            return
        if path == "/api/runners":
            data = _read_json(RUNNERS_FILE, [])
            self._send_json(200, data if isinstance(data, list) else [])
            return
        if path == "/api/queue":
            data = _read_json(QUEUE_FILE, [])
            self._send_json(200, data if isinstance(data, list) else [])
            return
        if path == "/api/logs":
            name = str((query.get("name", ["server"])[0])).strip().lower()
            lines_raw = str((query.get("lines", ["200"])[0])).strip()
            try:
                lines = int(lines_raw)
            except ValueError:
                lines = 200
            lines = max(1, min(lines, 2000))
            allowlist = {
                "server": SERVER_LOG,
                "runner": RUNNER_LOG,
                "self_heal": SELF_HEAL_LOG,
                "recovery": RECOVERY_LOG,
            }
            target = allowlist.get(name)
            if target is None:
                self._send_json(400, {"error": "log_not_allowed", "allowed": sorted(list(allowlist.keys()))})
                return
            self._send_json(200, {"name": name, "lines": _tail_text(target, lines)})
            return
        if path == "/api/agents":
            data = _read_json(AGENT_REGISTRY_FILE, {"agents": []})
            if not isinstance(data, dict):
                data = {"agents": []}
            if not isinstance(data.get("agents"), list):
                data["agents"] = []
            self._send_json(200, data)
            return
        if path == "/api/agents/requests":
            data = _read_json(AGENT_REQUESTS_FILE, {"requests": []})
            rows = data.get("requests", []) if isinstance(data, dict) else []
            if not isinstance(rows, list):
                rows = []
            self._send_json(200, {"requests": _sanitize_requests(rows)})
            return
        if path == "/api/agents/activity/list":
            registered = _registry_agent_ids()
            AGENT_LOGS_DIR.mkdir(parents=True, exist_ok=True)
            available = [p.stem for p in AGENT_LOGS_DIR.glob("*.jsonl") if p.stem in registered]
            available.sort()
            self._send_json(200, {"agent_ids": available})
            return
        if path == "/api/agents/activity":
            agent_id = str((query.get("agent_id", [""])[0])).strip()
            lines_raw = str((query.get("lines", ["200"])[0])).strip()
            search = str((query.get("search", [""])[0]))[:120]
            if not VALID_AGENT_ID.match(agent_id):
                self._send_json(400, {"error": "invalid_agent_id"})
                return
            if agent_id not in _registry_agent_ids():
                self._send_json(404, {"error": "agent_not_registered"})
                return
            try:
                lines = int(lines_raw)
            except ValueError:
                lines = 200
            safe_lines = max(1, min(lines, 1000))
            events = _read_agent_log(agent_id, safe_lines, search)
            self._send_json(200, {"agent_id": agent_id, "lines": safe_lines, "search": search, "events": events})
            return
        if path == "/api/agents/outputs/list":
            agent_id = str((query.get("agent_id", [""])[0])).strip()
            if not VALID_AGENT_ID.match(agent_id):
                self._send_json(400, {"error": "invalid_agent_id"})
                return
            if agent_id not in _registry_agent_ids():
                self._send_json(404, {"error": "agent_not_registered"})
                return
            self._send_json(200, {"agent_id": agent_id, "files": _list_output_files(agent_id)})
            return
        if path == "/api/agents/outputs/read":
            agent_id = str((query.get("agent_id", [""])[0])).strip()
            rel_path = str((query.get("path", [""])[0]))
            if not VALID_AGENT_ID.match(agent_id):
                self._send_json(400, {"error": "invalid_agent_id"})
                return
            if agent_id not in _registry_agent_ids():
                self._send_json(404, {"error": "agent_not_registered"})
                return
            raw = rel_path.strip().replace("/", "\\")
            if (not raw) or (".." in Path(raw).parts) or Path(raw).is_absolute():
                self._send_json(400, {"error": "invalid_path"})
                return
            if Path(raw).suffix.lower() not in ALLOWED_TEXT_EXTENSIONS:
                self._send_json(400, {"error": "extension_not_allowed"})
                return
            target = _resolve_output_file(agent_id, rel_path)
            if target is None:
                self._send_json(404, {"error": "file_not_found"})
                return
            size = target.stat().st_size
            if size > MAX_READ_BYTES:
                self._send_json(400, {"error": "file_too_large"})
                return
            data = target.read_bytes()
            if not _is_text_payload(data):
                self._send_json(400, {"error": "binary_not_allowed"})
                return
            self._send_json(
                200,
                {
                    "agent_id": agent_id,
                    "path": str(rel_path).replace("\\", "/"),
                    "size": size,
                    "content": data.decode("utf-8", errors="replace"),
                },
            )
            return
        if path == "/api/agents/kpi":
            try:
                payload = generate_kpi_state()
            except Exception as exc:
                _log(COMMAND_LOG, "kpi_error", {"error": str(exc)})
                payload = _read_json(KPI_STATE_FILE, {"generated_at": "", "agents": []})
            self._send_json(200, payload)
            return
        if path == "/api/pipeline/kpi":
            try:
                payload = generate_pipeline_kpi_state()
            except Exception as exc:
                _log(COMMAND_LOG, "pipeline_kpi_error", {"error": str(exc)})
                payload = _read_json(
                    PIPELINE_KPI_STATE_FILE,
                    {
                        "generated_at": "",
                        "runs_last_24h": 0,
                        "runs_last_7d": 0,
                        "success_rate": 0.0,
                        "avg_duration_seconds": 0.0,
                        "errors_last_24h": 0,
                        "last_run_time": "",
                        "outputs_created_last_24h": 0,
                    },
                )
            self._send_json(200, payload)
            return
        if path == "/api/factory/kpi":
            payload = _read_json(
                CONTENT_FACTORY_KPI_FILE,
                {
                    "runs_total": 0,
                    "packs_created_total": 0,
                    "shorts_packs_total": 0,
                    "ab_packs_total": 0,
                    "avg_duration_seconds": 0.0,
                    "last_run_time": "",
                },
            )
            if not isinstance(payload, dict):
                payload = {}
            self._send_json(200, payload)
            return
        if path == "/api/factory/last":
            run_dir = _latest_factory_run()
            if run_dir is None:
                self._send_json(404, {"error": "no_factory_run"})
                return
            manifest = _read_json(run_dir / "manifest.json", {})
            artifacts = manifest.get("artifacts", []) if isinstance(manifest, dict) else []
            artifact_rows = []
            if isinstance(artifacts, list):
                for row in artifacts[:50]:
                    if not isinstance(row, dict):
                        continue
                    artifact_rows.append(
                        {
                            "path": str(row.get("path", "")),
                            "type": str(row.get("type", "")),
                            "exists": bool(row.get("exists", False)),
                        }
                    )
            self._send_json(
                200,
                {
                    "run_id": str(manifest.get("run_id", run_dir.name)) if isinstance(manifest, dict) else run_dir.name,
                    "run_dir": str(run_dir),
                    "created_at": str(manifest.get("created_at", "")) if isinstance(manifest, dict) else "",
                    "topic": str(manifest.get("topic", "")) if isinstance(manifest, dict) else "",
                    "artifacts_count": len(artifacts) if isinstance(artifacts, list) else 0,
                    "artifacts": artifact_rows,
                },
            )
            return
        if path == "/api/topics/config":
            self._send_json(200, {"topics": _topic_config_topics()})
            return
        if path == "/api/topics/status":
            run_id = str((query.get("run_id", [""])[0])).strip()
            if not run_id or not re.fullmatch(r"[A-Za-z0-9._:-]+", run_id):
                self._send_json(400, {"error": "invalid_run_id"})
                return
            state = _topic_state()
            row = state.get("runs", {}).get(run_id)
            if not isinstance(row, dict):
                self._send_json(404, {"error": "run_not_found"})
                return
            row = _topic_refresh(row)
            state["runs"][run_id] = row
            _topic_state_save(state)
            topics = _topic_config_topics()
            log_file = Path(str(row.get("log_file", "")))
            self._send_json(
                200,
                {
                    "run_id": run_id,
                    "status": str(row.get("status", "unknown")),
                    "topic_index": _topic_progress(run_id),
                    "topic_total": len(topics),
                    "last_log_lines": _tail_text(log_file, 40),
                    "started_at": str(row.get("started_at", "")),
                    "finished_at": str(row.get("finished_at", "")),
                    "exit_code": row.get("exit_code"),
                },
            )
            return
        if path == "/api/topics/results":
            rows: list[dict[str, Any]] = []
            if TOPIC_RUNS_DIR.exists() and TOPIC_RUNS_DIR.is_dir():
                dirs = [p for p in TOPIC_RUNS_DIR.iterdir() if p.is_dir() and p.name.startswith("TOPIC-")]
                dirs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
                for row in dirs[:50]:
                    stat = row.stat()
                    kpi = _read_json(row / "kpi_score.json", {})
                    rows.append(
                        {
                            "name": row.name,
                            "path": str(row),
                            "modified": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
                            "score_0_100": int(kpi.get("score_0_100", 0)) if isinstance(kpi, dict) and isinstance(kpi.get("score_0_100"), int) else None,
                            "kpi_status": str(kpi.get("status", "")) if isinstance(kpi, dict) else "",
                        }
                    )
            self._send_json(200, {"results": rows})
            return
        if path == "/api/backup/list":
            backups = list_backups_metadata()
            last_restore = None
            restore_rows = _read_jsonl_tail(RESTORE_UI_LOG, limit=50)
            for row in reversed(restore_rows):
                if isinstance(row, dict) and str(row.get("event")) in {"restore_result", "restore_blocked"}:
                    last_restore = row.get("payload", {})
                    break
            self._send_json(200, {"backups": backups, "last_restore": last_restore})
            return
        if path == "/api/tickets":
            self._send_json(200, _read_json(TICKETS_FILE, []))
            return
        if path == "/api/workflow-activity":
            self._send_json(200, _read_jsonl_tail(WORKFLOW_LOG, limit=20))
            return
        if path == "/api/guardian/status":
            policy = _read_json(GUARDIAN_POLICY, {})
            self._send_json(
                200,
                {
                    "policy_exists": GUARDIAN_POLICY.exists(),
                    "allowlist_exists": GUARDIAN_ALLOWLIST.exists(),
                    "violations_file_exists": GUARDIAN_VIOLATIONS.exists(),
                    "quarantine_enabled": bool(policy.get("quarantine_enabled", False)) if isinstance(policy, dict) else False,
                    "quarantine_allowlist": policy.get("quarantine_allowlist", []) if isinstance(policy, dict) else [],
                    "quarantine_reason": policy.get("quarantine_reason", "") if isinstance(policy, dict) else "",
                },
            )
            return
        if path == "/api/guardian/violations":
            self._send_json(200, _read_json(GUARDIAN_VIOLATIONS, []))
            return
        if path == "/api/guardian/audit":
            self._send_json(200, _read_jsonl_tail(GUARDIAN_LOG, limit=20))
            return
        if path == "/dashboard.html" or path == "/":
            self._send_file(DASHBOARD_FILE, "text/html; charset=utf-8")
            return
        if path == "/telemetry_client.js":
            self._send_file(CLIENT_FILE, "application/javascript; charset=utf-8")
            return
        if path == "/static/guardian_tab.js":
            self._send_file(GUARDIAN_TAB_JS, "application/javascript; charset=utf-8")
            return
        if path == "/static/guardian_tab.css":
            self._send_file(GUARDIAN_TAB_CSS, "text/css; charset=utf-8")
            return
        if path == "/static/agent_factory_tab.js":
            self._send_file(AGENT_FACTORY_TAB_JS, "application/javascript; charset=utf-8")
            return
        if path == "/static/agent_factory_tab.css":
            self._send_file(AGENT_FACTORY_TAB_CSS, "text/css; charset=utf-8")
            return
        if path == "/static/agent_activity_tab.js":
            self._send_file(AGENT_ACTIVITY_TAB_JS, "application/javascript; charset=utf-8")
            return
        if path == "/static/agent_activity_tab.css":
            self._send_file(AGENT_ACTIVITY_TAB_CSS, "text/css; charset=utf-8")
            return
        if path == "/static/agent_output_viewer.js":
            self._send_file(AGENT_OUTPUT_VIEWER_JS, "application/javascript; charset=utf-8")
            return
        if path == "/static/agent_output_viewer.css":
            self._send_file(AGENT_OUTPUT_VIEWER_CSS, "text/css; charset=utf-8")
            return
        if path == "/static/agent_kpi_tab.js":
            self._send_file(AGENT_KPI_TAB_JS, "application/javascript; charset=utf-8")
            return
        if path == "/static/agent_kpi_tab.css":
            self._send_file(AGENT_KPI_TAB_CSS, "text/css; charset=utf-8")
            return
        if path == "/static/pipeline_kpi_tab.js":
            self._send_file(PIPELINE_KPI_TAB_JS, "application/javascript; charset=utf-8")
            return
        if path == "/static/pipeline_kpi_tab.css":
            self._send_file(PIPELINE_KPI_TAB_CSS, "text/css; charset=utf-8")
            return
        if path == "/static/content_factory_tab.js":
            self._send_file(CONTENT_FACTORY_TAB_JS, "application/javascript; charset=utf-8")
            return
        if path == "/static/content_factory_tab.css":
            self._send_file(CONTENT_FACTORY_TAB_CSS, "text/css; charset=utf-8")
            return
        if path == "/static/run_topics_tab.js":
            self._send_file(RUN_TOPICS_TAB_JS, "application/javascript; charset=utf-8")
            return
        if path == "/static/run_topics_tab.css":
            self._send_file(RUN_TOPICS_TAB_CSS, "text/css; charset=utf-8")
            return
        if path == "/static/restore_tab.js":
            self._send_file(RESTORE_TAB_JS, "application/javascript; charset=utf-8")
            return
        if path == "/static/restore_tab.css":
            self._send_file(RESTORE_TAB_CSS, "text/css; charset=utf-8")
            return
        if path == "/static/system_tab.js":
            self._send_file(SYSTEM_TAB_JS, "application/javascript; charset=utf-8")
            return
        if path == "/static/runner_tab.js":
            self._send_file(RUNNER_TAB_JS, "application/javascript; charset=utf-8")
            return
        if path == "/static/queue_tab.js":
            self._send_file(QUEUE_TAB_JS, "application/javascript; charset=utf-8")
            return
        if path == "/static/recovery_tab.js":
            self._send_file(RECOVERY_TAB_JS, "application/javascript; charset=utf-8")
            return
        if path == "/static/factory_tab.js":
            self._send_file(FACTORY_TAB_JS, "application/javascript; charset=utf-8")
            return

        self._send_json(404, {"error": "not_found", "path": path})

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        _log(COMMAND_LOG, "http_request", {"method": "POST", "path": path})
        if path == "/api/action":
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length) if content_length > 0 else b"{}"
            try:
                payload = json.loads(raw_body.decode("utf-8"))
            except json.JSONDecodeError:
                self._send_json(400, {"error": "invalid_json"})
                return
            action_id = str(payload.get("id", "")).strip().lower()
            mapping = {
                "start_dashboard": START_DASHBOARD_SCRIPT,
                "stop_dashboard": STOP_DASHBOARD_SCRIPT,
                "queue_worker_once": QUEUE_WORKER_SCRIPT,
            }
            script = mapping.get(action_id)
            if script is None:
                self._send_json(400, {"error": "action_not_allowed", "allowed": sorted(list(mapping.keys()))})
                return
            result = _run_ps_script(script)
            _log(CONTROL_MATRIX_LOG, "ui_action_script", {"action": action_id, "result": result})
            self._send_json(200 if result.get("ok", False) else 500, {"action": action_id, **result})
            return

        if path == "/api/system/command":
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length) if content_length > 0 else b"{}"
            try:
                payload = json.loads(raw_body.decode("utf-8"))
            except json.JSONDecodeError:
                self._send_json(400, {"error": "invalid_json"})
                return
            module = str(payload.get("module", "")).strip().lower()
            action = str(payload.get("action", "")).strip().lower()
            if action not in {"start", "stop", "restart"}:
                self._send_json(400, {"ok": False, "error": "action_not_allowed"})
                return
            if module == "runner":
                result = {
                    "ok": True,
                    "module": module,
                    "action": action,
                    "mode": "virtual",
                    "message": "Runner command accepted.",
                    "time": _now_iso8601(),
                }
                _log(CONTROL_MATRIX_LOG, "runner_virtual_command", result)
                self._send_json(200, result)
                return
            if module == "dashboard":
                if action == "start":
                    result = _run_ps_script(START_DASHBOARD_SCRIPT)
                elif action == "stop":
                    result = _run_ps_script(STOP_DASHBOARD_SCRIPT)
                else:
                    stop_result = _run_ps_script(STOP_DASHBOARD_SCRIPT)
                    start_result = _run_ps_script(START_DASHBOARD_SCRIPT)
                    result = {
                        "ok": bool(stop_result.get("ok", False) and start_result.get("ok", False)),
                        "module": module,
                        "action": action,
                        "stop": stop_result,
                        "start": start_result,
                    }
                _log(CONTROL_MATRIX_LOG, "dashboard_command", {"action": action, "result": result})
                self._send_json(200 if result.get("ok", False) else 500, result)
                return
            self._send_json(400, {"ok": False, "error": "module_not_allowed"})
            return

        if path == "/api/guardian/quarantine-toggle":
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length) if content_length > 0 else b"{}"
            try:
                payload = json.loads(raw_body.decode("utf-8"))
            except json.JSONDecodeError:
                self._send_json(400, {"error": "invalid_json"})
                return

            mode = str(payload.get("mode", "")).lower()
            allowed_modes = {"on": QUARANTINE_ON_PS, "off": QUARANTINE_OFF_PS}
            if mode not in allowed_modes:
                self._send_json(400, {"error": "invalid_mode", "allowed": ["on", "off"]})
                return

            script = allowed_modes[mode]
            if not script.exists():
                self._send_json(500, {"error": "script_missing", "script": str(script)})
                return

            proc = subprocess.run(
                ["pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
            _log(
                CONTROL_MATRIX_LOG,
                "guardian_quarantine_toggle",
                {"mode": mode, "exit_code": proc.returncode, "stdout": proc.stdout[-400:], "stderr": proc.stderr[-400:]},
            )
            self._send_json(
                200 if proc.returncode == 0 else 500,
                {"ok": proc.returncode == 0, "mode": mode, "exit_code": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr},
            )
            return

        if path == "/api/control-matrix/log":
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length) if content_length > 0 else b"{}"
            try:
                payload = json.loads(raw_body.decode("utf-8"))
            except json.JSONDecodeError:
                self._send_json(400, {"error": "invalid_json"})
                return
            action = str(payload.get("action", "")).strip()
            target = str(payload.get("target", "")).strip()
            _log(CONTROL_MATRIX_LOG, "ui_action", {"action": action, "target": target})
            self._send_json(200, {"ok": True})
            return

        if path == "/api/topics/run":
            if not TOPIC_RUNNER_SCRIPT.exists():
                self._send_json(500, {"error": "topics_runner_missing"})
                return
            run_id = f"TRUN-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}"
            TOPIC_API_RUN_LOG_DIR.mkdir(parents=True, exist_ok=True)
            TOPIC_RUNS_DIR.mkdir(parents=True, exist_ok=True)
            run_log = TOPIC_API_RUN_LOG_DIR / f"{run_id}.log"
            done_file = TOPIC_API_RUN_LOG_DIR / f"{run_id}.exit"
            if done_file.exists():
                done_file.unlink()

            command = (
                f"& '{TOPIC_RUNNER_SCRIPT}' ; "
                f"$code = $LASTEXITCODE ; "
                f"Set-Content -Path '{done_file}' -Value $code -Encoding ASCII ; "
                f"exit $code"
            )
            env = {**os.environ, "VO3LKR_TOPIC_RUN_ID": run_id}
            with run_log.open("a", encoding="utf-8") as sink:
                proc = subprocess.Popen(
                    ["pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command],
                    cwd=str(ROOT),
                    stdout=sink,
                    stderr=subprocess.STDOUT,
                    text=True,
                    env=env,
                )
            state = _topic_state()
            state["runs"][run_id] = {
                "run_id": run_id,
                "started_at": _now_iso8601(),
                "status": "running",
                "pid": proc.pid,
                "log_file": str(run_log),
                "done_file": str(done_file),
                "script": str(TOPIC_RUNNER_SCRIPT),
            }
            _topic_state_save(state)
            _log(CONTROL_MATRIX_LOG, "topics_run_started", {"run_id": run_id, "pid": proc.pid})
            self._send_json(200, {"run_id": run_id, "status": "running"})
            return

        if path == "/api/topics/stop":
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length) if content_length > 0 else b"{}"
            try:
                payload = json.loads(raw_body.decode("utf-8"))
            except json.JSONDecodeError:
                self._send_json(400, {"error": "invalid_json"})
                return
            run_id = str(payload.get("run_id", "")).strip()
            if not run_id or not re.fullmatch(r"[A-Za-z0-9._:-]+", run_id):
                self._send_json(400, {"error": "invalid_run_id"})
                return
            state = _read_json(TOPIC_RUN_STATE, {})
            state_run_id = str(state.get("run_id", "")).strip() if isinstance(state, dict) else ""
            if state_run_id != run_id:
                self._send_json(409, {"error": "run_id_mismatch_run_state", "expected": state_run_id, "received": run_id})
                return
            if not TOPIC_STOP_SCRIPT.exists():
                self._send_json(500, {"error": "stop_manager_missing"})
                return
            proc = subprocess.run(
                ["python", str(TOPIC_STOP_SCRIPT), "--run-id", run_id],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            stdout = (proc.stdout or "").strip()
            try:
                result = json.loads(stdout) if stdout else {}
            except json.JSONDecodeError:
                result = {"ok": False, "error": "invalid_stop_manager_output", "stdout": stdout}
            _log(CONTROL_MATRIX_LOG, "topics_run_stop", {"run_id": run_id, "exit_code": proc.returncode, "result": result})
            self._send_json(200 if result.get("ok", False) else 500, result)
            return

        if path == "/api/factory/run":
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length) if content_length > 0 else b"{}"
            try:
                payload = json.loads(raw_body.decode("utf-8"))
            except json.JSONDecodeError:
                self._send_json(400, {"error": "invalid_json"})
                return
            topic = str(payload.get("topic", "")).strip()
            if not topic:
                self._send_json(400, {"error": "missing_topic"})
                return
            safe_topic = re.sub(r"[^A-Za-z0-9 _\\-]", "", topic)[:120].strip()
            if not safe_topic:
                self._send_json(400, {"error": "invalid_topic"})
                return
            if not CONTENT_FACTORY_RUN_SCRIPT.exists():
                self._send_json(500, {"error": "factory_script_missing"})
                return
            proc = subprocess.run(
                [
                    "pwsh",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(CONTENT_FACTORY_RUN_SCRIPT),
                    "-Topic",
                    safe_topic,
                    "-Episodes",
                    "3",
                    "-Mode",
                    "full",
                ],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=600,
                check=False,
            )
            _log(
                CONTROL_MATRIX_LOG,
                "factory_run_ui",
                {"topic": safe_topic, "exit_code": proc.returncode, "stdout": proc.stdout[-600:], "stderr": proc.stderr[-600:]},
            )
            self._send_json(
                200 if proc.returncode == 0 else 500,
                {
                    "ok": proc.returncode == 0,
                    "exit_code": proc.returncode,
                    "stdout": proc.stdout,
                    "stderr": proc.stderr,
                },
            )
            return

        if path == "/api/agents/build":
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length) if content_length > 0 else b"{}"
            try:
                payload = json.loads(raw_body.decode("utf-8"))
            except json.JSONDecodeError:
                self._send_json(400, {"error": "invalid_json"})
                return
            request_id = str(payload.get("request_id", "")).strip()
            if not request_id:
                self._send_json(400, {"error": "missing_request_id"})
                return

            from agent_factory.agent_generator import generate_from_template
            from agent_factory.tests.agent_test_engine import test_single_agent

            req_data = _read_json(AGENT_REQUESTS_FILE, {"requests": []})
            rows = req_data.get("requests", []) if isinstance(req_data, dict) else []
            if not isinstance(rows, list):
                rows = []
            row = next((r for r in rows if isinstance(r, dict) and str(r.get("request_id")) == request_id), None)
            if row is None:
                self._send_json(404, {"error": "request_not_found", "request_id": request_id})
                return

            template_name = f"request_{request_id.lower()}.json"
            template_path = AGENT_TEMPLATES_DIR / template_name
            template = {
                "agent_id": str(row.get("agent_name", "")).strip().lower().replace(" ", "_"),
                "name": str(row.get("agent_name", "")).strip(),
                "role": str(row.get("role", "")).strip().lower(),
                "purpose": str(row.get("purpose", "")).strip(),
                "allowed_actions": row.get("allowed_actions", []),
                "risk_ceiling": str(row.get("risk_ceiling", "low")).strip().lower(),
                "entrypoint": "agent.py",
                "version": "1.0",
            }
            _write_json(template_path, template)

            generated = generate_from_template(template_name)
            test_result = test_single_agent(str(Path("01_CORE") / "agents" / template["agent_id"]))
            row["status"] = "built" if test_result.get("status") == "PASS" else "blocked"
            _write_json(AGENT_REQUESTS_FILE, {"requests": rows})

            _log(CONTROL_MATRIX_LOG, "agent_factory_build", {"request_id": request_id, "status": row["status"]})
            self._send_json(200, {"ok": test_result.get("status") == "PASS", "generated": generated, "test": test_result})
            return

        if path == "/api/agents/deploy":
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length) if content_length > 0 else b"{}"
            try:
                payload = json.loads(raw_body.decode("utf-8"))
            except json.JSONDecodeError:
                self._send_json(400, {"error": "invalid_json"})
                return
            agent_id = str(payload.get("agent_id", "")).strip()
            if not agent_id:
                self._send_json(400, {"error": "missing_agent_id"})
                return
            from agent_factory.deploy.deploy_agent import deploy_agent

            result = deploy_agent(agent_id)
            _log(CONTROL_MATRIX_LOG, "agent_factory_deploy", {"agent_id": agent_id, "ok": result.get("ok", False)})
            self._send_json(200 if result.get("ok", False) else 400, result)
            return

        if path == "/api/agents/stop":
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length) if content_length > 0 else b"{}"
            try:
                payload = json.loads(raw_body.decode("utf-8"))
            except json.JSONDecodeError:
                self._send_json(400, {"error": "invalid_json"})
                return
            agent_id = str(payload.get("agent_id", "")).strip()
            if not agent_id:
                self._send_json(400, {"error": "missing_agent_id"})
                return
            from agent_factory.deploy.stop_agent import stop_agent

            result = stop_agent(agent_id, target_status="inactive", reason="ui_stop")
            _log(CONTROL_MATRIX_LOG, "agent_factory_stop", {"agent_id": agent_id, "ok": result.get("ok", False)})
            self._send_json(200 if result.get("ok", False) else 400, result)
            return

        if path == "/api/backup/restore":
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length) if content_length > 0 else b"{}"
            try:
                payload = json.loads(raw_body.decode("utf-8"))
            except json.JSONDecodeError:
                self._send_json(400, {"error": "invalid_json"})
                return

            backup_name = str(payload.get("backup_name", "")).strip()
            confirm_token = str(payload.get("confirm_token", "")).strip()
            if not backup_name:
                self._send_json(400, {"error": "missing_backup_name"})
                return
            if confirm_token != "I_UNDERSTAND_RESTORE_OVERWRITES":
                _append_jsonl(
                    RESTORE_UI_LOG,
                    {
                        "time": _now_iso8601(),
                        "event": "restore_blocked",
                        "payload": {"backup_name": backup_name, "error": "invalid_confirm_token"},
                    },
                )
                self._send_json(403, {"error": "invalid_confirm_token"})
                return

            quarantine_on = _quarantine_enabled()
            governor_stopped = _governor_stopped()
            gate_ok = quarantine_on or governor_stopped
            if not gate_ok:
                result = {
                    "ok": False,
                    "error": "restore_gate_blocked",
                    "quarantine_enabled": quarantine_on,
                    "governor_stopped": governor_stopped,
                }
                _append_jsonl(RESTORE_UI_LOG, {"time": _now_iso8601(), "event": "restore_blocked", "payload": result})
                self._send_json(403, result)
                return

            try:
                restore_result = restore_backup(backup_name, confirm=True)
                result = {
                    "ok": True,
                    "backup_name": backup_name,
                    "quarantine_enabled": quarantine_on,
                    "governor_stopped": governor_stopped,
                    **restore_result,
                }
                _append_jsonl(RESTORE_UI_LOG, {"time": _now_iso8601(), "event": "restore_result", "payload": result})
                _log(CONTROL_MATRIX_LOG, "restore_ui_action", {"backup_name": backup_name, "ok": True})
                self._send_json(200, result)
            except Exception as exc:
                result = {
                    "ok": False,
                    "backup_name": backup_name,
                    "error": "restore_failed",
                    "message": str(exc)[:300],
                    "quarantine_enabled": quarantine_on,
                    "governor_stopped": governor_stopped,
                }
                _append_jsonl(RESTORE_UI_LOG, {"time": _now_iso8601(), "event": "restore_result", "payload": result})
                _log(CONTROL_MATRIX_LOG, "restore_ui_action", {"backup_name": backup_name, "ok": False})
                self._send_json(500, result)
            return

        if path != "/api/guardian/check":
            self._send_json(404, {"error": "not_found", "path": path})
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(content_length) if content_length > 0 else b"{}"
        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except json.JSONDecodeError:
            self._send_json(400, {"error": "invalid_json"})
            return

        from guardian.integration.runner_guard import guard_check

        result = guard_check(
            source=str(payload.get("source", "api_dry_run")),
            action=str(payload.get("action", "")),
            params=payload.get("params", {}),
            approval_token=str(payload.get("approval_token", "")),
        )
        self._send_json(200, result)


def run(host: str = "127.0.0.1", port: int = 8788) -> None:
    _ensure_logs()
    _log(SYSTEM_LOG, "monitoring_start", {"host": host, "port": port})
    server = ThreadingHTTPServer((host, port), TelemetryHandler)
    try:
        server.serve_forever()
    finally:
        _log(SYSTEM_LOG, "monitoring_stop", {"host": host, "port": port})
        server.server_close()


if __name__ == "__main__":
    run()
