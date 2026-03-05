from __future__ import annotations

import argparse
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
RUN_STATE_FILE = ROOT / "01_CORE" / "orchestrator" / "run_state.json"
CANCEL_FLAG_FILE = ROOT / "01_CORE" / "orchestrator" / "cancel.flag"
TOPIC_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "topic_orchestrator.log"
WAIT_SECONDS = 10


def _now_iso() -> str:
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


def _append_log(event: str, payload: dict[str, Any], run_id: str = "") -> None:
    TOPIC_LOG.parent.mkdir(parents=True, exist_ok=True)
    row: dict[str, Any] = {"time": _now_iso(), "event": event, "payload": payload}
    if run_id:
        row["run_id"] = run_id
    with TOPIC_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _pid_running(pid: int) -> bool:
    if pid <= 0:
        return False
    proc = subprocess.run(
        ["pwsh", "-NoProfile", "-Command", f"Get-Process -Id {pid} -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=8,
        check=False,
    )
    return proc.returncode == 0 and bool(proc.stdout.strip())


def _stop_pid(pid: int) -> tuple[bool, str]:
    if pid <= 0:
        return (False, "invalid_pid")
    proc = subprocess.run(
        ["pwsh", "-NoProfile", "-Command", f"Stop-Process -Id {pid} -Force -ErrorAction Stop"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=12,
        check=False,
    )
    return (proc.returncode == 0, (proc.stderr or proc.stdout or "").strip()[-500:])


def request_stop(expected_run_id: str) -> dict[str, Any]:
    state = _read_json(RUN_STATE_FILE, {})
    if not isinstance(state, dict):
        raise RuntimeError("invalid_run_state")

    run_id = str(state.get("run_id", "")).strip()
    pid = int(state.get("pid", 0))
    status = str(state.get("status", "")).strip().lower()
    if not run_id:
        raise RuntimeError("no_active_run")
    if expected_run_id and expected_run_id != run_id:
        raise RuntimeError("run_id_mismatch")
    if status in {"completed", "failed", "cancelled", "stopped"}:
        return {"ok": True, "run_id": run_id, "status": status, "message": "run_not_active"}

    cancel_payload = {
        "run_id": run_id,
        "requested_at": _now_iso(),
        "requested_by": "stop_manager",
    }
    _write_json(CANCEL_FLAG_FILE, cancel_payload)
    _append_log("stop_requested", {"run_id": run_id, "pid": pid}, run_id=run_id)

    graceful = False
    deadline = time.time() + WAIT_SECONDS
    while time.time() < deadline:
        if not _pid_running(pid):
            graceful = True
            break
        time.sleep(1)

    forced = False
    force_output = ""
    if not graceful and _pid_running(pid):
        forced, force_output = _stop_pid(pid)

    new_status = "stopped"
    if graceful:
        new_status = "cancelled"
    elif forced:
        new_status = "forced_stopped"
    else:
        new_status = "stop_failed"

    state["status"] = new_status
    state["stopped_at"] = _now_iso()
    state["updated_at"] = _now_iso()
    _write_json(RUN_STATE_FILE, state)

    result = {
        "ok": new_status in {"cancelled", "forced_stopped", "stopped"},
        "run_id": run_id,
        "pid": pid,
        "status": new_status,
        "graceful": graceful,
        "forced": forced,
        "force_output": force_output,
    }
    _append_log("stop_result", result, run_id=run_id)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Stop manager for VO3LK3R topic orchestrator")
    parser.add_argument("--run-id", default="", help="Expected run_id to stop")
    args = parser.parse_args()

    try:
        payload = request_stop(str(args.run_id or "").strip())
        print(json.dumps(payload, ensure_ascii=True, indent=2))
        return 0 if payload.get("ok", False) else 1
    except Exception as exc:
        payload = {"ok": False, "error": str(exc)}
        print(json.dumps(payload, ensure_ascii=True, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
