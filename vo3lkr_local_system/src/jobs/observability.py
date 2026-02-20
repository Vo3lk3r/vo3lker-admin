"""Observability job for local metrics/error snapshots."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import yaml


def _load_yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _recent_files(path: Path, pattern: str, limit: int = 15) -> list[str]:
    if not path.exists():
        return []
    files = sorted(path.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
    return [f.as_posix() for f in files[:limit]]


def run_job_once(base_dir: Path = Path("vo3lkr_local_system")) -> dict[str, Any]:
    cfg_dir = base_dir / "config"
    paths = _load_yaml(cfg_dir / "paths.yml").get("paths", {})
    logs_root = Path(paths.get("logs", str(base_dir / "logs")))
    metrics_dir = logs_root / "metrics"
    errors_dir = logs_root / "errors"
    audit_dir = logs_root / "audit"
    metrics_dir.mkdir(parents=True, exist_ok=True)
    errors_dir.mkdir(parents=True, exist_ok=True)
    audit_dir.mkdir(parents=True, exist_ok=True)

    hb = _read_json(metrics_dir / "scheduler_heartbeat.json")
    repo_health = _read_json(audit_dir / "repo_health_last.json")
    rh_guardian = repo_health.get("guardian_status", {}) if isinstance(repo_health, dict) else {}
    last_decisions = _recent_files(audit_dir, "*__decision.json")
    error_files = _recent_files(errors_dir, "*.log")

    now = int(time.time())
    snapshot = {
        "ts": now,
        "job": "observability",
        "heartbeat": hb,
        "repo_health": {
            "ok": repo_health.get("ok"),
            "blockers": repo_health.get("blockers", rh_guardian.get("blocker")),
            "secret_findings": repo_health.get("secret_findings", rh_guardian.get("secret_findings_count")),
            "requires_manual_gate": repo_health.get("requires_manual_gate"),
        },
        "recent_audit_decisions": last_decisions,
        "recent_error_logs": error_files,
    }

    summary = {
        "ts": now,
        "error_log_count": len(error_files),
        "latest_error_logs": error_files[:5],
        "severity": "HIGH" if len(error_files) >= 5 else ("MEDIUM" if error_files else "LOW"),
    }

    incident_template = f"""# INCIDENT NOTE (TEMPLATE)

Zeitpunkt: {time.strftime("%Y-%m-%d %H:%M:%S")}
Quelle: observability job

## Symptom
- Kurzbeschreibung:

## Auswirkungen
- Betroffene Jobs:
- Betroffene Outputs:

## Ersteinschätzung
- Schweregrad: {summary['severity']}
- Hinweise aus Error-Logs:
{chr(10).join([f"- {p}" for p in summary['latest_error_logs']]) if summary['latest_error_logs'] else "- Keine"}

## Sofortmaßnahmen
1. repo_health laufen lassen
2. guardian plan/scan prüfen
3. nur lokale sichere Korrekturen anwenden

## Nächste Schritte
1. Ursache eingrenzen
2. Fix verifizieren
3. Abschluss dokumentieren
"""

    snapshot_path = metrics_dir / "observability_snapshot.json"
    summary_path = errors_dir / "error_summary.json"
    incident_path = errors_dir / "INCIDENT_NOTE_TEMPLATE.md"
    snapshot_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    incident_path.write_text(incident_template, encoding="utf-8")

    return {
        "job": "observability",
        "snapshot": snapshot_path.as_posix(),
        "error_summary": summary_path.as_posix(),
        "incident_template": incident_path.as_posix(),
        "severity": summary["severity"],
        "error_log_count": summary["error_log_count"],
    }
