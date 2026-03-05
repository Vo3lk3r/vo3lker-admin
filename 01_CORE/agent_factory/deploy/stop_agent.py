from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
REGISTRY_FILE = ROOT / "01_CORE" / "agent_factory" / "registry" / "agents_registry.json"
PIDS_DIR = ROOT / "01_CORE" / "agent_factory" / "deploy" / "pids"
DEPLOY_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "agent_factory_deploy.log"


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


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


def _log(event: str, payload: dict[str, Any]) -> None:
    DEPLOY_LOG.parent.mkdir(parents=True, exist_ok=True)
    row = {"time": _now_iso8601(), "event": event, "payload": payload}
    with DEPLOY_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _update_registry_status(agent_id: str, status: str, reason: str = "") -> None:
    data = _read_json(REGISTRY_FILE, {"agents": []})
    rows = data.get("agents", []) if isinstance(data, dict) else []
    if not isinstance(rows, list):
        rows = []
    for row in rows:
        if isinstance(row, dict) and str(row.get("agent_id")) == agent_id:
            row["status"] = status
            row["updated_at"] = _now_iso8601()
            if reason:
                row["last_status_reason"] = reason
            break
    _write_json(REGISTRY_FILE, {"agents": rows})


def stop_agent(agent_id: str, target_status: str = "inactive", reason: str = "manual_stop") -> dict[str, Any]:
    if target_status not in {"inactive", "blocked"}:
        raise ValueError("target_status must be 'inactive' or 'blocked'")

    pid_file = PIDS_DIR / f"{agent_id}.pid"
    if not pid_file.exists():
        _update_registry_status(agent_id, target_status, reason=reason)
        payload = {"agent_id": agent_id, "ok": True, "status": "already_stopped", "target_status": target_status, "reason": reason}
        _log("stop_no_pid", payload)
        return payload

    raw = pid_file.read_text(encoding="ascii", errors="ignore").strip()
    if not raw.isdigit():
        _update_registry_status(agent_id, target_status, reason=reason)
        pid_file.unlink(missing_ok=True)
        payload = {"agent_id": agent_id, "ok": True, "status": "already_stopped", "invalid_pid": raw, "target_status": target_status, "reason": reason}
        _log("stop_invalid_pid", payload)
        return payload

    pid = int(raw)

    def _pid_running(pid_value: int) -> bool:
        check = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid_value}"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        text = (check.stdout or "") + (check.stderr or "")
        return str(pid_value) in text and "No tasks are running" not in text and "Keine Aufgaben" not in text

    proc = subprocess.run(
        ["taskkill", "/PID", str(pid), "/F", "/T"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )

    if proc.returncode != 0:
        fallback = subprocess.run(
            ["pwsh", "-NoProfile", "-Command", f"Stop-Process -Id {pid} -Force -ErrorAction SilentlyContinue"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        # If fallback returns 0, treat stop as success.
        if fallback.returncode == 0:
            proc = subprocess.CompletedProcess(
                args=proc.args,
                returncode=0,
                stdout=(proc.stdout or "") + (fallback.stdout or ""),
                stderr=(proc.stderr or "") + (fallback.stderr or ""),
            )

    pid_file.unlink(missing_ok=True)
    _update_registry_status(agent_id, target_status, reason=reason)

    # Accept as success when process is already absent or kill succeeded.
    stderr_text = (proc.stderr or "").lower()
    stdout_text = (proc.stdout or "").lower()
    already_gone = "not found" in stderr_text or "nicht gefunden" in stderr_text or "no process" in stderr_text or "not found" in stdout_text
    no_longer_running = not _pid_running(pid)
    ok = (proc.returncode == 0) or already_gone or no_longer_running
    payload = {
        "agent_id": agent_id,
        "pid": pid,
        "ok": ok,
        "target_status": target_status,
        "reason": reason,
        "exit_code": proc.returncode,
        "stdout": proc.stdout[-400:],
        "stderr": proc.stderr[-400:],
    }
    _log("stop_result", payload)
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Stop VO3LK3R agent")
    parser.add_argument("--agent-id", required=True)
    parser.add_argument("--target-status", default="inactive", choices=["inactive", "blocked"])
    parser.add_argument("--reason", default="manual_stop")
    args = parser.parse_args()
    result = stop_agent(args.agent_id, target_status=args.target_status, reason=args.reason)
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0 if result.get("ok", False) else 1


if __name__ == "__main__":
    raise SystemExit(main())
