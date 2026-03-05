from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
REGISTRY_FILE = ROOT / "01_CORE" / "agent_factory" / "registry" / "agents_registry.json"
AGENT_LOGS_DIR = ROOT / "01_CORE" / "monitoring" / "logs" / "agents"
AUTOKILL_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "agent_autokill.log"
STATE_FILE = ROOT / "01_CORE" / "agent_factory" / "deploy" / "auto_kill_on_error_state.json"
QUARANTINE_ON_PS = ROOT / "05_SCRIPTS" / "vo3lkr_quarantine_on.ps1"
VALID_AGENT_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

try:
    from agent_factory.deploy.stop_agent import stop_agent
except Exception:
    core_dir = ROOT / "01_CORE"
    if str(core_dir) not in sys.path:
        sys.path.insert(0, str(core_dir))
    from agent_factory.deploy.stop_agent import stop_agent


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _now_iso8601() -> str:
    return _now().isoformat()


def _parse_time(value: str) -> datetime | None:
    text = str(value).strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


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
    AUTOKILL_LOG.parent.mkdir(parents=True, exist_ok=True)
    row = {"time": _now_iso8601(), "event": event, "payload": payload}
    with AUTOKILL_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _load_registry_rows() -> list[dict[str, Any]]:
    raw = _read_json(REGISTRY_FILE, {"agents": []})
    rows = raw.get("agents", []) if isinstance(raw, dict) else []
    if not isinstance(rows, list):
        return []
    result: list[dict[str, Any]] = []
    changed = False
    for row in rows:
        if not isinstance(row, dict):
            continue
        agent_id = str(row.get("agent_id", "")).strip()
        if not VALID_AGENT_ID.match(agent_id):
            continue
        normalized = dict(row)
        if "status" not in normalized:
            normalized["status"] = "inactive"
            changed = True
        if "role" not in normalized:
            normalized["role"] = "unknown"
            changed = True
        if "version" not in normalized:
            normalized["version"] = "unknown"
            changed = True
        if "path" not in normalized:
            normalized["path"] = f"01_CORE\\agents\\{agent_id}"
            changed = True
        if "updated_at" not in normalized:
            normalized["updated_at"] = _now_iso8601()
            changed = True
        result.append(normalized)
    if changed:
        _write_json(REGISTRY_FILE, {"agents": result})
    return result


def _update_registry_blocked(agent_id: str, reason: str) -> None:
    rows = _load_registry_rows()
    for row in rows:
        if str(row.get("agent_id")) == agent_id:
            row["status"] = "blocked"
            row["updated_at"] = _now_iso8601()
            row["last_status_reason"] = reason
            break
    _write_json(REGISTRY_FILE, {"agents": rows})


def _load_state() -> dict[str, Any]:
    state = _read_json(STATE_FILE, {"last_scan_time": "", "kill_events": []})
    if not isinstance(state, dict):
        state = {"last_scan_time": "", "kill_events": []}
    if not isinstance(state.get("kill_events"), list):
        state["kill_events"] = []
    return state


def _tail_events(agent_id: str, lines: int) -> list[dict[str, Any]]:
    path = AGENT_LOGS_DIR / f"{agent_id}.jsonl"
    if not path.exists():
        return []
    data = path.read_text(encoding="utf-8", errors="replace").splitlines()[-lines:]
    rows: list[dict[str, Any]] = []
    for line in data:
        text = line.strip()
        if not text:
            continue
        try:
            row = json.loads(text)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def _enable_quarantine() -> dict[str, Any]:
    if not QUARANTINE_ON_PS.exists():
        return {"ok": False, "error": "quarantine_script_missing", "path": str(QUARANTINE_ON_PS)}
    proc = subprocess.run(
        ["pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(QUARANTINE_ON_PS)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    return {"ok": proc.returncode == 0, "exit_code": proc.returncode, "stdout": proc.stdout[-400:], "stderr": proc.stderr[-400:]}


def run_once(lines: int = 200) -> dict[str, Any]:
    safe_lines = max(20, min(int(lines), 2000))
    rows = _load_registry_rows()
    allowed_agent_ids = [str(r.get("agent_id")) for r in rows if isinstance(r, dict)]

    state = _load_state()
    last_scan = _parse_time(str(state.get("last_scan_time", "")))
    now = _now()
    kills: list[dict[str, Any]] = []

    for agent_id in allowed_agent_ids:
        events = _tail_events(agent_id, safe_lines)
        new_errors: list[dict[str, Any]] = []
        for event in events:
            if str(event.get("agent_id", "")) != agent_id:
                continue
            if str(event.get("level", "")).lower() != "error":
                continue
            event_time = _parse_time(str(event.get("time", "")))
            if event_time is None:
                continue
            if last_scan is not None and event_time <= last_scan:
                continue
            new_errors.append(event)

        if not new_errors:
            continue

        first_error = new_errors[0]
        stop_result = stop_agent(agent_id, target_status="blocked", reason="auto_kill_error_event")
        _update_registry_blocked(agent_id, reason="auto_kill_error_event")
        payload = {
            "agent_id": agent_id,
            "event": first_error,
            "stop_result": stop_result,
        }
        _log("agent_autokilled", payload)
        kills.append({"time": _now_iso8601(), "agent_id": agent_id, "event": first_error})

    kill_events = state.get("kill_events", [])
    if not isinstance(kill_events, list):
        kill_events = []
    kill_events.extend(kills)

    window_start = now - timedelta(minutes=10)
    recent = []
    for item in kill_events:
        if not isinstance(item, dict):
            continue
        t = _parse_time(str(item.get("time", "")))
        if t is None:
            continue
        if t >= window_start:
            recent.append(item)

    quarantine_result: dict[str, Any] | None = None
    unique_agents = {str(item.get("agent_id", "")) for item in recent if str(item.get("agent_id", "")).strip()}
    if len(unique_agents) >= 2:
        quarantine_result = _enable_quarantine()
        _log("quarantine_trigger", {"unique_agents_10m": sorted(unique_agents), "result": quarantine_result})

    new_state = {"last_scan_time": now.isoformat(), "kill_events": recent}
    _write_json(STATE_FILE, new_state)

    summary = {
        "ok": True,
        "lines_scanned": safe_lines,
        "registered_agents": len(allowed_agent_ids),
        "killed_agents": len(kills),
        "killed": kills,
        "quarantine": quarantine_result,
    }
    _log("scan_cycle", {"registered_agents": len(allowed_agent_ids), "killed_agents": len(kills)})
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Auto-kill agents on error activity events")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--lines", type=int, default=200)
    args = parser.parse_args()
    result = run_once(lines=args.lines)
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
