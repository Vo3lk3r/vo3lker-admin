from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
CIV_DIR = ROOT / "01_CORE" / "civilization"
AUDITS_DIR = CIV_DIR / "audits"
GOV_DIR = CIV_DIR / "governance"
TICKETS_DIR = CIV_DIR / "tickets"
WORKFLOWS_DIR = CIV_DIR / "workflows"
INCENTIVES_DIR = CIV_DIR / "incentives"
MONITORING_LOGS_DIR = ROOT / "01_CORE" / "monitoring" / "logs"
QUEUE_FILE = ROOT / "01_CORE" / "queue" / "queue.json"

AUDIT_LOG = AUDITS_DIR / "audit_log.jsonl"
CIV_ENGINE_LOG = MONITORING_LOGS_DIR / "civ_engine.log"
CIV_GOV_LOG = MONITORING_LOGS_DIR / "civ_governance.log"
CIV_WF_LOG = MONITORING_LOGS_DIR / "civ_workflows.log"

APPROVAL_TOKEN = "APPROVE_DESTRUCTIVE_STEP"


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def ensure_under_root(path: Path) -> Path:
    resolved = path.resolve()
    if resolved != ROOT and ROOT not in resolved.parents:
        raise ValueError(f"Path outside sandbox root: {resolved}")
    return resolved


def ensure_dirs() -> None:
    for path in [
        CIV_DIR,
        AUDITS_DIR,
        GOV_DIR,
        TICKETS_DIR,
        WORKFLOWS_DIR,
        INCENTIVES_DIR,
        MONITORING_LOGS_DIR,
        QUEUE_FILE.parent,
    ]:
        ensure_under_root(path)
        path.mkdir(parents=True, exist_ok=True)


def read_json(path: Path, default: Any) -> Any:
    try:
        ensure_under_root(path)
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(path: Path, payload: Any) -> None:
    ensure_under_root(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")


def append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    ensure_under_root(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def append_text_log(path: Path, message: str) -> None:
    ensure_under_root(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(f"{now_iso()} {message}\n")


def audit_event(event_type: str, payload: dict[str, Any]) -> None:
    event = {
        "time": now_iso(),
        "event": event_type,
        **payload,
    }
    append_jsonl(AUDIT_LOG, event)


def redact_sensitive_values(payload: Any) -> Any:
    sensitive_keys = {"token", "password", "secret", "api_key", "authorization"}
    if isinstance(payload, dict):
        sanitized: dict[str, Any] = {}
        for key, value in payload.items():
            if str(key).lower() in sensitive_keys:
                sanitized[key] = "<redacted>"
            else:
                sanitized[key] = redact_sensitive_values(value)
        return sanitized
    if isinstance(payload, list):
        return [redact_sensitive_values(item) for item in payload]
    return payload


def sha256_file(path: Path) -> str:
    ensure_under_root(path)
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(8192)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def seed_file_if_missing(path: Path, content: Any) -> None:
    if path.exists():
        return
    if isinstance(content, (dict, list)):
        write_json(path, content)
    else:
        ensure_under_root(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(str(content), encoding="utf-8")
