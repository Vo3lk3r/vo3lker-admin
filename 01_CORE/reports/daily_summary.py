from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
CONFIG_FILE = ROOT / "01_CORE" / "reports" / "report_config.json"
TIME_PREFIX = re.compile(r"^(\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?)")


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _parse_time(value: Any) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _parse_line_time(line: str) -> datetime | None:
    match = TIME_PREFIX.match(line.strip())
    if not match:
        return None
    text = match.group(1).replace(",", ".")
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    return dt.replace(tzinfo=timezone.utc)


def _iter_log_rows(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            dt = _parse_line_time(line)
            rows.append({"time": _to_iso(dt) if dt else "", "event": "log_line", "message": line})
            continue
        if isinstance(payload, dict):
            rows.append(payload)
    return rows


def _in_window(dt: datetime | None, start: datetime, end: datetime) -> bool:
    if dt is None:
        return False
    return start <= dt <= end


def _event_name(row: dict[str, Any], fallback: str) -> str:
    raw_event = row.get("event", "")
    if isinstance(raw_event, str):
        event = raw_event.strip()
        if event:
            return event
    elif isinstance(raw_event, dict):
        for key in ("action", "reason", "decision", "event"):
            value = str(raw_event.get(key, "")).strip()
            if value:
                return value
    reason = str(row.get("reason", "")).strip()
    if reason:
        return reason
    msg = str(row.get("message", "")).strip()
    if msg:
        return msg[:80]
    return fallback


def _collect_agent_errors(agent_logs_dir: Path, start: datetime, end: datetime) -> tuple[dict[str, int], Counter[str]]:
    counts: dict[str, int] = {}
    top = Counter()
    if not agent_logs_dir.exists():
        return counts, top
    for file in agent_logs_dir.glob("*.jsonl"):
        agent_id = file.stem
        rows = _iter_log_rows(file)
        errors = 0
        for row in rows:
            dt = _parse_time(row.get("time"))
            if not _in_window(dt, start, end):
                continue
            top[_event_name(row, "agent_event")] += 1
            if str(row.get("level", "")).lower() == "error":
                errors += 1
        counts[agent_id] = errors
    return counts, top


def build_report(config: dict[str, Any]) -> tuple[str, Path, dict[str, Any]]:
    now = _now_utc()
    hours = int(config.get("window_hours", 24))
    start = now - timedelta(hours=hours)

    sources = config.get("sources", {}) if isinstance(config, dict) else {}
    governor_log = ROOT / Path(str(sources.get("governor_log", "")))
    guardian_log = ROOT / Path(str(sources.get("guardian_log", "")))
    violations_file = ROOT / Path(str(sources.get("guardian_violations", "")))
    guardian_policy = ROOT / Path(str(sources.get("guardian_policy", "")))
    agent_registry_file = ROOT / Path(str(sources.get("agent_registry", "")))
    agent_logs_dir = ROOT / Path(str(sources.get("agent_logs_dir", "")))
    backup_log = ROOT / Path(str(sources.get("backup_log", "")))
    incident_log = ROOT / Path(str(sources.get("incident_log", "")))
    autokill_log = ROOT / Path(str(sources.get("autokill_log", "")))

    governor_rows = _iter_log_rows(governor_log)
    governor_24 = [row for row in governor_rows if _in_window(_parse_time(row.get("time")), start, now) or row.get("event") == "log_line"]
    governor_count = len(governor_24)

    guardian_rows = _iter_log_rows(guardian_log)
    guardian_24 = [row for row in guardian_rows if _in_window(_parse_time(row.get("time")), start, now)]
    guardian_violation_events = len([row for row in guardian_24 if str(row.get("kind", "")).lower() == "violation"])

    violations = _read_json(violations_file, [])
    if not isinstance(violations, list):
        violations = []
    violations_24 = [row for row in violations if isinstance(row, dict) and _in_window(_parse_time(row.get("time")), start, now)]

    policy = _read_json(guardian_policy, {})
    quarantine_enabled = bool(policy.get("quarantine_enabled", False)) if isinstance(policy, dict) else False
    quarantine_reason = str(policy.get("quarantine_reason", "")) if isinstance(policy, dict) else ""

    registry = _read_json(agent_registry_file, {"agents": []})
    reg_rows = registry.get("agents", []) if isinstance(registry, dict) else []
    if not isinstance(reg_rows, list):
        reg_rows = []
    status_counter = Counter(str(row.get("status", "unknown")) for row in reg_rows if isinstance(row, dict))

    agent_error_counts, agent_event_counter = _collect_agent_errors(agent_logs_dir, start, now)

    backup_rows = _iter_log_rows(backup_log)
    backup_24 = [row for row in backup_rows if _in_window(_parse_time(row.get("time")), start, now)]
    latest_backup = None
    for row in reversed(backup_rows):
        if str(row.get("event")) == "backup_created":
            latest_backup = row
            break
    backup_desc = "no backup record"
    if isinstance(latest_backup, dict):
        payload = latest_backup.get("payload", {}) if isinstance(latest_backup.get("payload"), dict) else {}
        backup_file = str(payload.get("backup_file", "")).strip()
        backup_time = str(payload.get("time", latest_backup.get("time", "")))
        size_text = "unknown"
        if backup_file:
            bf = Path(backup_file)
            if bf.exists():
                size_text = f"{bf.stat().st_size} bytes"
        backup_desc = f"{backup_time} | {Path(backup_file).name if backup_file else 'unknown_file'} | {size_text}"

    incident_rows = _iter_log_rows(incident_log)
    incident_24 = [row for row in incident_rows if _in_window(_parse_time(row.get("time")), start, now)]
    autokill_rows = _iter_log_rows(autokill_log)
    autokill_24 = [row for row in autokill_rows if _in_window(_parse_time(row.get("time")), start, now)]
    autokills_count = len([row for row in autokill_24 if str(row.get("event")) == "agent_autokilled"])
    threshold_events = len([row for row in incident_24 if str(row.get("event")) in {"incident_triggered", "incident_alert"}])

    top_counter: Counter[str] = Counter()
    for row in governor_24:
        top_counter[_event_name(row, "governor_event")] += 1
    for row in guardian_24:
        top_counter[_event_name(row, "guardian_event")] += 1
    for row in violations_24:
        if isinstance(row, dict):
            top_counter[_event_name(row, "guardian_violation")] += 1
    for row in backup_24:
        top_counter[_event_name(row, "backup_event")] += 1
    for row in incident_24:
        top_counter[_event_name(row, "incident_event")] += 1
    for row in autokill_24:
        top_counter[_event_name(row, "autokill_event")] += 1
    top_counter.update(agent_event_counter)
    top5 = top_counter.most_common(5)

    report_date = now.date().isoformat()
    output_dir = ROOT / Path(str(config.get("output_dir", "04_OUTPUT/reports")))
    report_file = output_dir / f"daily_{report_date}.md"

    agent_status_line = (
        f"active={status_counter.get('active', 0)}, "
        f"blocked={status_counter.get('blocked', 0)}, "
        f"inactive={status_counter.get('inactive', 0)}"
    )
    agent_error_lines = "\n".join([f"- `{agent}`: `{count}` errors" for agent, count in sorted(agent_error_counts.items())]) or "- none"
    top5_lines = "\n".join([f"- `{name}`: `{count}`" for name, count in top5]) or "- none"

    report = (
        f"# VO3LK3R Daily Summary ({report_date})\n\n"
        f"Window: `{_to_iso(start)}` -> `{_to_iso(now)}`\n\n"
        "## System Health (last 24h)\n"
        f"- Governor events in window: `{governor_count}`\n"
        f"- Governor log source: `{governor_log}`\n\n"
        "## Guardian (violations + quarantine state)\n"
        f"- Quarantine enabled: `{quarantine_enabled}`\n"
        f"- Quarantine reason: `{quarantine_reason or 'n/a'}`\n"
        f"- Violations (violations.json) in window: `{len(violations_24)}`\n"
        f"- Violation audit events (guardian.log) in window: `{guardian_violation_events}`\n\n"
        "## Agents (active/blocked + error counts)\n"
        f"- Registry status summary: `{agent_status_line}`\n"
        "- Error count by agent (last 24h):\n"
        f"{agent_error_lines}\n\n"
        "## Backups (last backup + size)\n"
        f"- Last backup: `{backup_desc}`\n"
        f"- Backup log events in window: `{len(backup_24)}`\n\n"
        "## Incidents (auto-kills, threshold events)\n"
        f"- Auto-kills in window: `{autokills_count}`\n"
        f"- Incident threshold events in window: `{threshold_events}`\n"
        f"- Incident log events in window: `{len(incident_24)}`\n\n"
        "## Top 5 actions/events\n"
        f"{top5_lines}\n"
    )

    meta = {
        "report_date": report_date,
        "report_file": str(report_file),
        "window_start": _to_iso(start),
        "window_end": _to_iso(now),
        "governor_events": governor_count,
        "violations_24h": len(violations_24),
        "autokills_24h": autokills_count,
    }
    return report, report_file, meta


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate VO3LK3R daily summary report")
    parser.add_argument("--config", default=str(CONFIG_FILE))
    args = parser.parse_args()

    config_path = Path(args.config)
    config = _read_json(config_path, {})
    if not isinstance(config, dict):
        raise SystemExit("Invalid report config JSON object")

    report, report_file, meta = build_report(config)
    _write_text(report_file, report)

    sources = config.get("sources", {}) if isinstance(config, dict) else {}
    daily_log = ROOT / Path(str(sources.get("daily_report_log", "01_CORE/monitoring/logs/daily_report.log")))
    _append_jsonl(
        daily_log,
        {
            "time": _to_iso(_now_utc()),
            "event": "daily_report_generated",
            "payload": meta,
        },
    )
    print(json.dumps({"ok": True, **meta}, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
