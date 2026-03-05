from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
POLICY_FILE = ROOT / "01_CORE" / "agent_factory" / "security" / "rate_limit_policy.json"
STATE_FILE = ROOT / "01_CORE" / "agent_factory" / "security" / "rate_limit_state.json"
RATE_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "agent_rate_limit.log"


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
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def _log(event: str, payload: dict[str, Any]) -> None:
    RATE_LOG.parent.mkdir(parents=True, exist_ok=True)
    row = {"time": _now_iso8601(), "event": event, "payload": payload}
    with RATE_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def ensure_state_file() -> dict[str, Any]:
    payload = _read_json(STATE_FILE, {"last_run": {}})
    if not isinstance(payload, dict) or not isinstance(payload.get("last_run"), dict):
        payload = {"last_run": {}}
    _write_json(STATE_FILE, payload)
    return payload


def _policy_interval(agent_id: str) -> int:
    policy = _read_json(POLICY_FILE, {})
    default_interval = int(policy.get("default_min_interval_seconds", 60)) if isinstance(policy, dict) else 60
    if default_interval < 1:
        default_interval = 1
    agents = policy.get("agents", {}) if isinstance(policy, dict) else {}
    if not isinstance(agents, dict):
        return default_interval
    specific = agents.get(str(agent_id))
    if specific is None:
        return default_interval
    try:
        value = int(specific)
    except (TypeError, ValueError):
        return default_interval
    return value if value > 0 else default_interval


def can_run(agent_id: str) -> dict[str, Any]:
    safe_id = str(agent_id).strip()
    if not safe_id:
        return {"allowed": False, "wait_seconds": 0, "reason": "invalid_agent_id"}

    state = ensure_state_file()
    last_run = state.get("last_run", {})
    interval = _policy_interval(safe_id)
    now = datetime.now(timezone.utc)

    last_text = str(last_run.get(safe_id, "")).strip()
    if last_text:
        try:
            last_time = datetime.fromisoformat(last_text)
            if last_time.tzinfo is None:
                last_time = last_time.replace(tzinfo=timezone.utc)
        except ValueError:
            last_time = now
        elapsed = (now - last_time).total_seconds()
    else:
        elapsed = interval

    wait_seconds = int(max(0, interval - elapsed))
    allowed = wait_seconds == 0
    result = {
        "allowed": allowed,
        "wait_seconds": wait_seconds,
        "interval_seconds": interval,
        "agent_id": safe_id,
        "reason": "allowed" if allowed else "rate_limited",
    }
    _log("can_run", result)
    return result


def mark_run(agent_id: str) -> dict[str, Any]:
    safe_id = str(agent_id).strip()
    if not safe_id:
        return {"ok": False, "error": "invalid_agent_id"}
    state = ensure_state_file()
    last_run = state.get("last_run", {})
    if not isinstance(last_run, dict):
        last_run = {}
    timestamp = _now_iso8601()
    last_run[safe_id] = timestamp
    _write_json(STATE_FILE, {"last_run": last_run})
    payload = {"ok": True, "agent_id": safe_id, "time": timestamp}
    _log("mark_run", payload)
    return payload

