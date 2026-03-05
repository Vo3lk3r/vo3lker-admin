from __future__ import annotations

import argparse
import datetime as dt
import json
import socket
import sys
import time
from pathlib import Path
from typing import Any

try:
    import psutil  # type: ignore
except Exception:
    psutil = None

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
CORE_DIR = ROOT / "01_CORE"
CONTROL_DIR = CORE_DIR / "control_matrix"
LOGS_DIR = CORE_DIR / "monitoring" / "logs"

SYSTEM_STATUS_FILE = CONTROL_DIR / "system_status.json"
AGENT_MONITOR_FILE = CONTROL_DIR / "agent_monitor.json"
AUTOMATION_CONTROL_FILE = CONTROL_DIR / "automation_control.json"
ACTIVITY_STREAM_FILE = CONTROL_DIR / "activity_stream.json"
ALERTS_FILE = CONTROL_DIR / "alerts.json"
QUEUE_FILE = CORE_DIR / "queue" / "queue.json"
RUNNERS_FILE = CORE_DIR / "runners" / "runners.json"
AGENTS_FILE = CORE_DIR / "agents" / "agents.json"
TRUST_FILE = CORE_DIR / "trust" / "trust.json"
PORT_FILE = LOGS_DIR / "port.txt"

CONTROL_LOG = LOGS_DIR / "control_matrix.log"
ACTIVITY_LOG = LOGS_DIR / "activity_stream.log"
ALERTS_LOG = LOGS_DIR / "alerts.log"

if str(CONTROL_DIR) not in sys.path:
    sys.path.insert(0, str(CONTROL_DIR))

from command_router import CommandRouter  # noqa: E402


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def _ensure_under_root(path: Path) -> Path:
    resolved = path.resolve()
    if resolved != ROOT and ROOT not in resolved.parents:
        raise RuntimeError(f"Path outside sandbox root is not allowed: {resolved}")
    return resolved


def _read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(_ensure_under_root(path).read_text(encoding="utf-8"))
    except Exception:
        return default


def _write_json_atomic(path: Path, payload: Any) -> None:
    safe = _ensure_under_root(path)
    safe.parent.mkdir(parents=True, exist_ok=True)
    tmp = safe.with_suffix(safe.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")
    tmp.replace(safe)


def _append_log(path: Path, message: str) -> None:
    safe = _ensure_under_root(path)
    safe.parent.mkdir(parents=True, exist_ok=True)
    with safe.open("a", encoding="utf-8") as fh:
        fh.write(f"{_now()} {message}\n")


def _seed_defaults() -> None:
    defaults: dict[Path, Any] = {
        SYSTEM_STATUS_FILE: {
            "time": "",
            "cpu_percent": 0.0,
            "ram_percent": 0.0,
            "disk_percent": 0.0,
            "queue_size": 0,
            "trust_score": 0.0,
            "runner_status": {},
            "agent_status": {},
        },
        AGENT_MONITOR_FILE: {
            "meta_governor": "unknown",
            "system_brain": "unknown",
            "autopilot_engine": "unknown",
            "reality_engine": "unknown",
            "prompt_engine": "unknown",
            "updated_at": "",
        },
        AUTOMATION_CONTROL_FILE: {"allowed_modules": ["dashboard", "runner", "autopilot", "repair"], "last_commands": [], "updated_at": ""},
        ACTIVITY_STREAM_FILE: {"events": []},
        ALERTS_FILE: {"alerts": []},
    }
    for path, data in defaults.items():
        if not _ensure_under_root(path).exists():
            _write_json_atomic(path, data)
    for log_path in [CONTROL_LOG, ACTIVITY_LOG, ALERTS_LOG]:
        _ensure_under_root(log_path).parent.mkdir(parents=True, exist_ok=True)
        _ensure_under_root(log_path).touch(exist_ok=True)


def _collect_metrics() -> tuple[float, float, float]:
    if psutil is None:
        return (0.0, 0.0, 0.0)
    try:
        disk_anchor = str(ROOT.drive + "\\") if ROOT.drive else "/"
        return (
            float(psutil.cpu_percent(interval=0.1)),
            float(psutil.virtual_memory().percent),
            float(psutil.disk_usage(disk_anchor).percent),
        )
    except Exception:
        return (0.0, 0.0, 0.0)


def _dashboard_online() -> bool:
    port_raw = PORT_FILE.read_text(encoding="utf-8").strip() if PORT_FILE.exists() else "8787"
    port = int(port_raw) if port_raw.isdigit() else 8787
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.6)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def _update_activity(event: dict[str, Any]) -> None:
    data = _read_json(ACTIVITY_STREAM_FILE, {"events": []})
    events = data.get("events", [])
    if not isinstance(events, list):
        events = []
    events.append(event)
    data["events"] = events[-500:]
    _write_json_atomic(ACTIVITY_STREAM_FILE, data)
    _append_log(ACTIVITY_LOG, f"event={event.get('event', 'unknown')} detail={event.get('detail', '')}")


def _update_alerts(alerts_to_add: list[dict[str, Any]]) -> None:
    if not alerts_to_add:
        return
    data = _read_json(ALERTS_FILE, {"alerts": []})
    alerts = data.get("alerts", [])
    if not isinstance(alerts, list):
        alerts = []
    alerts.extend(alerts_to_add)
    data["alerts"] = alerts[-200:]
    _write_json_atomic(ALERTS_FILE, data)
    for row in alerts_to_add:
        _append_log(ALERTS_LOG, f"alert={row.get('type', 'unknown')} severity={row.get('severity', 'info')}")


def _agent_monitor_payload() -> dict[str, Any]:
    status = _read_json(CORE_DIR / "governor" / "status.json", {})
    brain = _read_json(CORE_DIR / "brain" / "status.json", {})
    reality = _read_json(CORE_DIR / "reality_engine" / "state.json", {})
    return {
        "meta_governor": "running" if bool(status.get("active", False)) else "standby",
        "system_brain": "running" if bool(brain.get("active", False)) else "standby",
        "autopilot_engine": "active",
        "reality_engine": "running" if bool(reality.get("active", False)) else "standby",
        "prompt_engine": "active",
        "updated_at": _now(),
    }


def run_loop(sleep_seconds: int, max_loops: int | None = None) -> None:
    _seed_defaults()
    router = CommandRouter()
    loop_count = 0
    errors = 0
    _append_log(CONTROL_LOG, "control_matrix_start active=true")
    _ = router  # keep command router initialized for future command bridging.

    while True:
        loop_count += 1
        try:
            cpu, ram, disk = _collect_metrics()
            queue = _read_json(QUEUE_FILE, [])
            runners = _read_json(RUNNERS_FILE, [])
            agents = _read_json(AGENTS_FILE, [])
            trust = _read_json(TRUST_FILE, {})
            queue_size = len(queue) if isinstance(queue, list) else 0
            trust_score = float(trust.get("trust_score", 0.0)) if isinstance(trust, dict) else 0.0

            runner_status = {}
            if isinstance(runners, list):
                for row in runners:
                    if isinstance(row, dict) and row.get("id"):
                        runner_status[str(row["id"])] = str(row.get("state", "unknown"))

            agent_status = {}
            if isinstance(agents, list):
                for row in agents:
                    if isinstance(row, dict) and row.get("id"):
                        agent_status[str(row["id"])] = str(row.get("state", "unknown"))

            status_payload = {
                "time": _now(),
                "cpu_percent": cpu,
                "ram_percent": ram,
                "disk_percent": disk,
                "queue_size": queue_size,
                "trust_score": trust_score,
                "runner_status": runner_status,
                "agent_status": agent_status,
            }
            _write_json_atomic(SYSTEM_STATUS_FILE, status_payload)

            monitor_payload = _agent_monitor_payload()
            _write_json_atomic(AGENT_MONITOR_FILE, monitor_payload)

            _update_activity(
                {
                    "event": "control_matrix_cycle",
                    "time": _now(),
                    "detail": f"queue={queue_size} trust={trust_score:.2f}",
                }
            )

            alerts: list[dict[str, Any]] = []
            if queue_size > 20:
                alerts.append({"type": "queue_overload", "severity": "warn", "time": _now(), "detail": f"queue_size={queue_size}"})
            if not _dashboard_online():
                alerts.append({"type": "dashboard_offline", "severity": "high", "time": _now(), "detail": "dashboard not reachable"})
            failed_runners = [name for name, state in runner_status.items() if state.lower() in {"failed", "error", "offline"}]
            if failed_runners:
                alerts.append({"type": "runner_failure", "severity": "high", "time": _now(), "detail": ",".join(failed_runners)})
            _update_alerts(alerts)

            _append_log(CONTROL_LOG, f"control_matrix_cycle_ok loop={loop_count} queue={queue_size}")
        except Exception as exc:
            errors += 1
            _append_log(CONTROL_LOG, f"control_matrix_cycle_error loop={loop_count} errors={errors} message={str(exc)}")

        if max_loops is not None and loop_count >= max_loops:
            break
        time.sleep(sleep_seconds)

    _append_log(CONTROL_LOG, f"control_matrix_stop active=false loops={loop_count} errors={errors}")


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R CONTROL MATRIX XOmega11")
    parser.add_argument("--sleep-seconds", type=int, default=2, help="Control loop refresh interval in seconds.")
    parser.add_argument("--max-loops", type=int, default=None, help="Optional loop cap for smoke checks.")
    args = parser.parse_args()
    if args.sleep_seconds < 1:
        raise SystemExit("--sleep-seconds must be >= 1")

    try:
        run_loop(sleep_seconds=args.sleep_seconds, max_loops=args.max_loops)
    except KeyboardInterrupt:
        _append_log(CONTROL_LOG, "control_matrix_interrupt keyboard_interrupt=true")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
