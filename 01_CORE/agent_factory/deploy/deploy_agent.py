from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
REGISTRY_FILE = ROOT / "01_CORE" / "agent_factory" / "registry" / "agents_registry.json"
PIDS_DIR = ROOT / "01_CORE" / "agent_factory" / "deploy" / "pids"
DEPLOY_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "agent_factory_deploy.log"

try:
    from guardian.guardian_engine import validate_action, validate_path, record_violation
    GUARDIAN_AVAILABLE = True
except Exception:  # pragma: no cover
    GUARDIAN_AVAILABLE = False

    def validate_action(action: str, params: dict[str, Any] | None, approval_token: str) -> dict[str, Any]:
        return {"allowed": True, "reason": "guardian_unavailable"}

    def validate_path(path: str) -> dict[str, Any]:
        return {"allowed": True, "reason": "guardian_unavailable"}

    def record_violation(event: dict[str, Any]) -> None:
        _ = event

try:
    from agent_factory.security.agent_sandbox_enforcer import allowed_paths_for
except Exception:
    core_dir = ROOT / "01_CORE"
    if str(core_dir) not in sys.path:
        sys.path.insert(0, str(core_dir))
    try:
        from agent_factory.security.agent_sandbox_enforcer import allowed_paths_for
    except Exception:  # pragma: no cover
        def allowed_paths_for(_agent_id: str) -> list[str]:
            return []

try:
    from agent_factory.security.rate_limiter import ensure_state_file
except Exception:
    core_dir = ROOT / "01_CORE"
    if str(core_dir) not in sys.path:
        sys.path.insert(0, str(core_dir))
    try:
        from agent_factory.security.rate_limiter import ensure_state_file
    except Exception:  # pragma: no cover
        def ensure_state_file() -> dict[str, Any]:
            return {"last_run": {}}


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


def _update_registry_status(agent_id: str, status: str) -> None:
    data = _read_json(REGISTRY_FILE, {"agents": []})
    rows = data.get("agents", []) if isinstance(data, dict) else []
    if not isinstance(rows, list):
        rows = []
    for row in rows:
        if isinstance(row, dict) and str(row.get("agent_id")) == agent_id:
            row["status"] = status
            break
    _write_json(REGISTRY_FILE, {"agents": rows})


def _find_registry_agent(agent_id: str) -> dict[str, Any]:
    data = _read_json(REGISTRY_FILE, {"agents": []})
    rows = data.get("agents", []) if isinstance(data, dict) else []
    if not isinstance(rows, list):
        raise ValueError("agents_registry.json invalid")
    for row in rows:
        if isinstance(row, dict) and str(row.get("agent_id")) == agent_id:
            return row
    raise ValueError(f"agent not found in registry: {agent_id}")


def _guard_before_deploy(agent_dir: Path) -> tuple[bool, str]:
    if not GUARDIAN_AVAILABLE:
        return True, "guardian_unavailable"

    path_check = validate_path(str(agent_dir))
    if not path_check.get("allowed", False):
        reason = str(path_check.get("reason", "path_blocked"))
        record_violation({"source": "agent_factory_deploy", "decision": "block", "reason": reason, "path": str(agent_dir)})
        return False, reason

    action_check = validate_action(
        action="healthcheck",
        params={"path": str(agent_dir), "network": False, "destructive": False, "write_mb": 1},
        approval_token="",
    )
    if not action_check.get("allowed", False):
        reason = str(action_check.get("reason", "action_blocked"))
        record_violation({"source": "agent_factory_deploy", "decision": "block", "reason": reason, "path": str(agent_dir)})
        return False, reason

    return True, "guardian_pass"


def deploy_agent(agent_id: str) -> dict[str, Any]:
    row = _find_registry_agent(agent_id)
    status = str(row.get("status", "")).lower()
    if status != "inactive":
        return {"ok": False, "error": "agent_not_inactive", "agent_id": agent_id, "status": status}

    rel_path = str(row.get("path", "")).strip()
    agent_dir = (ROOT / rel_path).resolve(strict=False)
    agent_py = agent_dir / "agent.py"
    if not agent_py.exists():
        _update_registry_status(agent_id, "blocked")
        return {"ok": False, "error": "agent_file_missing", "agent_id": agent_id, "path": str(agent_py)}

    allowed, reason = _guard_before_deploy(agent_dir)
    if not allowed:
        _update_registry_status(agent_id, "blocked")
        _log("deploy_blocked", {"agent_id": agent_id, "reason": reason, "path": str(agent_dir)})
        return {"ok": False, "error": "guardian_blocked", "reason": reason, "agent_id": agent_id}

    write_roots = allowed_paths_for(agent_id)
    if not write_roots:
        _update_registry_status(agent_id, "blocked")
        _log("deploy_blocked", {"agent_id": agent_id, "reason": "no_write_roots", "path": str(agent_dir)})
        return {"ok": False, "error": "no_write_roots", "agent_id": agent_id}

    for root in write_roots:
        root_check = validate_path(root)
        if not root_check.get("allowed", False):
            reason = str(root_check.get("reason", "write_root_blocked"))
            record_violation(
                {"source": "agent_factory_deploy", "decision": "block", "reason": reason, "path": root, "agent_id": agent_id}
            )
            _update_registry_status(agent_id, "blocked")
            _log("deploy_blocked", {"agent_id": agent_id, "reason": reason, "write_root": root})
            return {"ok": False, "error": "write_root_blocked", "reason": reason, "agent_id": agent_id}

    try:
        ensure_state_file()
    except Exception as exc:
        _update_registry_status(agent_id, "blocked")
        _log("deploy_blocked", {"agent_id": agent_id, "reason": "rate_limit_state_unwritable", "error": str(exc)})
        return {"ok": False, "error": "rate_limit_state_unwritable", "agent_id": agent_id}

    runtime_code = (
        "import importlib.util, signal, time, sys\n"
        "agent_file = sys.argv[1]\n"
        "spec = importlib.util.spec_from_file_location('agent_runtime_mod', agent_file)\n"
        "mod = importlib.util.module_from_spec(spec)\n"
        "spec.loader.exec_module(mod)\n"
        "running = True\n"
        "def _stop(_sig, _frm):\n"
        "    global running\n"
        "    running = False\n"
        "signal.signal(signal.SIGTERM, _stop)\n"
        "signal.signal(signal.SIGINT, _stop)\n"
        "while running:\n"
        "    try:\n"
        "        if hasattr(mod, 'run'):\n"
        "            mod.run('healthcheck')\n"
        "    except Exception:\n"
        "        pass\n"
        "    time.sleep(30)\n"
    )

    proc = subprocess.Popen(
        [sys.executable, "-c", runtime_code, str(agent_py)],
        cwd=str(ROOT),
        env={
            **os.environ,
            "VO3LKR_AGENT_ID": agent_id,
            "VO3LKR_AGENT_WRITE_ROOTS": ";".join(write_roots),
        },
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    time.sleep(0.5)
    if proc.poll() is not None:
        _update_registry_status(agent_id, "blocked")
        _log("deploy_failed", {"agent_id": agent_id, "reason": "process_exited_immediately"})
        return {"ok": False, "error": "process_exited_immediately", "agent_id": agent_id}

    PIDS_DIR.mkdir(parents=True, exist_ok=True)
    pid_file = PIDS_DIR / f"{agent_id}.pid"
    pid_file.write_text(str(proc.pid), encoding="ascii")

    _update_registry_status(agent_id, "active")
    _log("deploy_success", {"agent_id": agent_id, "pid": proc.pid, "pid_file": str(pid_file), "write_roots": write_roots})
    return {"ok": True, "agent_id": agent_id, "pid": proc.pid, "pid_file": str(pid_file), "write_roots": write_roots}


def main() -> int:
    parser = argparse.ArgumentParser(description="Deploy VO3LK3R agent")
    parser.add_argument("--agent-id", required=True)
    args = parser.parse_args()
    result = deploy_agent(args.agent_id)
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0 if result.get("ok", False) else 1


if __name__ == "__main__":
    raise SystemExit(main())
