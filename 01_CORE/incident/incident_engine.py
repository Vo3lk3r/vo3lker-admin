from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from civilization.tickets.ticket_engine import create_ticket
from guardian.quarantine_mode import set_quarantine

ROOT = Path(__file__).resolve().parents[2]
RULES_FILE = ROOT / "01_CORE" / "incident" / "incident_rules.json"
INCIDENT_LOG_FILE = ROOT / "01_CORE" / "incident" / "incident_log.json"
VIOLATIONS_FILE = ROOT / "01_CORE" / "guardian" / "violations.json"
INCIDENT_TEXT_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "incident.log"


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


def _append_log(event: str, payload: dict[str, Any]) -> None:
    INCIDENT_TEXT_LOG.parent.mkdir(parents=True, exist_ok=True)
    row = {"time": _now_iso8601(), "event": event, "payload": payload}
    with INCIDENT_TEXT_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _parse_time(value: str) -> datetime | None:
    try:
        return datetime.fromisoformat(value)
    except Exception:
        return None


def _count_recent_violations(window_minutes: int) -> tuple[int, list[dict[str, Any]]]:
    rows = _read_json(VIOLATIONS_FILE, [])
    if not isinstance(rows, list):
        return 0, []

    start_time = _now() - timedelta(minutes=window_minutes)
    recent: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        ts = _parse_time(str(row.get("time", "")))
        if ts is None:
            continue
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        if ts >= start_time:
            recent.append(row)
    return len(recent), recent


def _already_triggered_recently(window_minutes: int) -> bool:
    incidents = _read_json(INCIDENT_LOG_FILE, [])
    if not isinstance(incidents, list) or not incidents:
        return False
    last = incidents[-1]
    if not isinstance(last, dict):
        return False
    ts = _parse_time(str(last.get("time", "")))
    if ts is None:
        return False
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return ts >= (_now() - timedelta(minutes=window_minutes))


def _record_incident(record: dict[str, Any]) -> None:
    incidents = _read_json(INCIDENT_LOG_FILE, [])
    if not isinstance(incidents, list):
        incidents = []
    incidents.append(record)
    _write_json(INCIDENT_LOG_FILE, incidents[-2000:])


def process_once() -> dict[str, Any]:
    rules = _read_json(RULES_FILE, {})
    if not isinstance(rules, dict):
        raise ValueError("incident_rules.json must be an object")

    threshold = int(rules.get("violation_threshold", 3))
    window_minutes = int(rules.get("window_minutes", 10))
    actions = rules.get("actions", [])
    if not isinstance(actions, list):
        actions = []

    count, recent_rows = _count_recent_violations(window_minutes=window_minutes)
    _append_log("incident_check", {"count": count, "threshold": threshold, "window_minutes": window_minutes})

    if count < threshold:
        return {"triggered": False, "reason": "below_threshold", "count": count, "threshold": threshold}

    if _already_triggered_recently(window_minutes):
        return {"triggered": False, "reason": "already_triggered_in_window", "count": count, "threshold": threshold}

    incident: dict[str, Any] = {
        "time": _now_iso8601(),
        "count": count,
        "threshold": threshold,
        "window_minutes": window_minutes,
        "actions_executed": [],
        "recent_violations": recent_rows[-20:],
    }

    if "enable_quarantine" in actions:
        q = set_quarantine(enabled=True, reason="incident_threshold_exceeded")
        incident["actions_executed"].append({"action": "enable_quarantine", "result": q})

    if "create_incident_ticket" in actions:
        ticket = create_ticket(
            title=f"Incident detected: {count} violations in {window_minutes}m",
            owner_role="ops",
            priority=1,
            risk="high",
            workflow_id="WF-SYSTEM-HEALTH",
        )
        incident["actions_executed"].append({"action": "create_incident_ticket", "ticket_id": ticket["id"]})

    if "write_alert_log" in actions:
        _append_log(
            "incident_alert",
            {
                "message": "Violation threshold exceeded",
                "count": count,
                "threshold": threshold,
                "window_minutes": window_minutes,
            },
        )
        incident["actions_executed"].append({"action": "write_alert_log", "result": "logged"})

    _record_incident(incident)
    _append_log("incident_triggered", {"count": count, "threshold": threshold, "actions": incident["actions_executed"]})
    return {"triggered": True, "incident": incident}


def run_loop() -> None:
    _append_log("incident_watch_start", {"sleep_seconds": 60})
    while True:
        try:
            process_once()
        except Exception as exc:
            _append_log("incident_engine_error", {"error": str(exc)})
        time.sleep(60)


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R Incident Engine")
    parser.add_argument("--once", action="store_true", help="Run one incident check and exit")
    args = parser.parse_args()

    if args.once:
        result = process_once()
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0

    run_loop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
