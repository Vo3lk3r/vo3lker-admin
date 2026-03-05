from __future__ import annotations

import argparse
import json
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from agent_factory.deploy.stop_agent import stop_agent

ROOT = Path(__file__).resolve().parents[3]
VIOLATIONS_FILE = ROOT / "01_CORE" / "guardian" / "violations.json"
STATE_FILE = ROOT / "01_CORE" / "agent_factory" / "deploy" / "auto_stop_state.json"
AUTO_STOP_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "agent_autostop.log"
QUARANTINE_ON_SCRIPT = ROOT / "05_SCRIPTS" / "vo3lkr_quarantine_on.ps1"
INCIDENT_RULES_FILE = ROOT / "01_CORE" / "incident" / "incident_rules.json"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _now_iso8601() -> str:
    return _now().isoformat()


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
    AUTO_STOP_LOG.parent.mkdir(parents=True, exist_ok=True)
    row = {"time": _now_iso8601(), "event": event, "payload": payload}
    with AUTO_STOP_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _parse_time(ts: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(ts)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed
    except Exception:
        return None


def _load_thresholds() -> tuple[int, int]:
    rules = _read_json(INCIDENT_RULES_FILE, {})
    if not isinstance(rules, dict):
        return 3, 10
    threshold = int(rules.get("violation_threshold", 3))
    window_minutes = int(rules.get("window_minutes", 10))
    return max(1, threshold), max(1, window_minutes)


def _extract_path_candidates(row: dict[str, Any]) -> list[str]:
    paths = []
    for key in ("path",):
        value = row.get(key)
        if isinstance(value, str) and value.strip():
            paths.append(value.strip())

    params = row.get("params")
    if isinstance(params, dict):
        value = params.get("path")
        if isinstance(value, str) and value.strip():
            paths.append(value.strip())

    event = row.get("event")
    if isinstance(event, dict):
        value = event.get("path")
        if isinstance(value, str) and value.strip():
            paths.append(value.strip())
        eparams = event.get("params")
        if isinstance(eparams, dict):
            v2 = eparams.get("path")
            if isinstance(v2, str) and v2.strip():
                paths.append(v2.strip())
    return paths


def _infer_agent_id_from_path(path_value: str) -> str:
    normalized = path_value.replace("/", "\\")
    marker = "\\01_CORE\\agents\\"
    low = normalized.lower()
    idx = low.find(marker.lower())
    if idx < 0:
        return ""
    sub = normalized[idx + len(marker):]
    parts = [p for p in sub.split("\\") if p]
    return parts[0] if parts else ""


def _extract_agent_id(row: dict[str, Any]) -> str:
    direct = row.get("agent_id")
    if isinstance(direct, str) and direct.strip():
        return direct.strip()

    for path in _extract_path_candidates(row):
        inferred = _infer_agent_id_from_path(path)
        if inferred:
            return inferred
    return ""


def _enable_quarantine(reason: str) -> dict[str, Any]:
    if not QUARANTINE_ON_SCRIPT.exists():
        return {"ok": False, "error": "quarantine_script_missing", "path": str(QUARANTINE_ON_SCRIPT)}

    proc = subprocess.run(
        ["pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(QUARANTINE_ON_SCRIPT), "-Reason", reason],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    return {
        "ok": proc.returncode == 0,
        "exit_code": proc.returncode,
        "stdout": proc.stdout[-400:],
        "stderr": proc.stderr[-400:],
    }


def _count_recent_violations(rows: list[dict[str, Any]], window_minutes: int) -> int:
    start = _now() - timedelta(minutes=window_minutes)
    count = 0
    for row in rows:
        if not isinstance(row, dict):
            continue
        ts = _parse_time(str(row.get("time", "")))
        if ts is None:
            continue
        if ts >= start:
            count += 1
    return count


def process_once() -> dict[str, Any]:
    rows = _read_json(VIOLATIONS_FILE, [])
    if not isinstance(rows, list):
        rows = []
    state = _read_json(STATE_FILE, {"last_index": -1, "last_quarantine_at": ""})
    if not isinstance(state, dict):
        state = {"last_index": -1, "last_quarantine_at": ""}

    last_index = int(state.get("last_index", -1))
    new_rows = rows[last_index + 1:]
    actions_taken: list[dict[str, Any]] = []

    for idx, row in enumerate(new_rows, start=last_index + 1):
        if not isinstance(row, dict):
            continue
        agent_id = _extract_agent_id(row)
        if not agent_id:
            continue

        reason = str(row.get("reason", "guardian_violation"))
        stop_result = stop_agent(agent_id=agent_id, target_status="blocked", reason=f"auto_stop:{reason}")
        action = {
            "index": idx,
            "agent_id": agent_id,
            "reason": reason,
            "stop_ok": bool(stop_result.get("ok", False)),
            "stop_payload": stop_result,
        }
        actions_taken.append(action)
        _log("agent_auto_stopped", action)

    threshold, window_minutes = _load_thresholds()
    recent_count = _count_recent_violations(rows, window_minutes=window_minutes)
    quarantine_result = None

    last_q = _parse_time(str(state.get("last_quarantine_at", "")))
    can_quarantine = (last_q is None) or (last_q < (_now() - timedelta(minutes=window_minutes)))
    if recent_count >= threshold and can_quarantine:
        quarantine_result = _enable_quarantine(reason="agent_violation_burst")
        state["last_quarantine_at"] = _now_iso8601()
        _log("quarantine_triggered", {"recent_count": recent_count, "threshold": threshold, "window_minutes": window_minutes, "result": quarantine_result})

    state["last_index"] = len(rows) - 1
    _write_json(STATE_FILE, state)

    result = {
        "ok": True,
        "processed_rows": len(new_rows),
        "auto_stops": len(actions_taken),
        "recent_violations": recent_count,
        "threshold": threshold,
        "window_minutes": window_minutes,
        "quarantine_triggered": quarantine_result is not None,
    }
    _log("agent_watch_cycle", result)
    return result


def run_loop() -> None:
    _log("agent_watch_start", {"interval_seconds": 30})
    while True:
        try:
            process_once()
        except Exception as exc:
            _log("agent_watch_error", {"error": str(exc)})
        time.sleep(30)


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R Agent Auto-Stop on Guardian violation")
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    if args.once:
        print(json.dumps(process_once(), ensure_ascii=True, indent=2))
        return 0
    run_loop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
