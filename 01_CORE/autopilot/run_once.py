from __future__ import annotations

import argparse
import copy
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from execution_coordinator import execute_task
from guard_router import evaluate_task
from run_ledger import append_event, ensure_run_paths, write_summary
from verification_engine import verify_task

ROOT = Path(__file__).resolve().parents[2]
QUEUE_FILE = ROOT / "01_CORE" / "queue" / "queue.json"
TRUST_FILE = ROOT / "01_CORE" / "trust" / "trust.json"
RUNNERS_FILE = ROOT / "01_CORE" / "runners" / "runners.json"
TASK_SCHEMA_FILE = ROOT / "01_CORE" / "autopilot" / "task_schema.json"


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _contains_word(text: str, needle: str) -> bool:
    return needle in text.lower()


def infer_task_type(raw_task: dict[str, Any]) -> str:
    raw_type = str(raw_task.get("type", "")).strip().lower()
    title = str(raw_task.get("title", "")).strip().lower()
    goal = str(raw_task.get("goal", "")).strip().lower()
    payload = raw_task.get("payload", {})
    nested_task = payload.get("task", {}) if isinstance(payload, dict) else {}
    nested_action = str(nested_task.get("action", "")).strip().lower()
    haystack = " ".join([raw_type, title, goal, nested_action])

    if raw_type == "repo_guardian" or _contains_word(haystack, "repo_guardian"):
        return "repo_guardian_preflight"
    if _contains_word(haystack, "healthcheck"):
        return "healthcheck"
    if _contains_word(haystack, "dashboard") and _contains_word(haystack, "start"):
        return "dashboard_start"
    if _contains_word(haystack, "runner_test") or _contains_word(haystack, "self_test"):
        return "self_test"
    if _contains_word(haystack, "queue_worker"):
        return "queue_worker_once"
    if _contains_word(haystack, "system_scan"):
        return "system_scan"
    if raw_type == "manual_command" and _contains_word(haystack, "status"):
        return "status_snapshot"
    if raw_type in {"workflow_supervision"}:
        return "workflow_evidence"
    if raw_type == "manual_command" and _contains_word(haystack, "run_workflow"):
        return "workflow_evidence"
    if raw_type == "civilization_ticket":
        return "ticket_evidence"
    if raw_type == "manual_command" and _contains_word(haystack, "create_ticket"):
        return "ticket_evidence"
    if raw_type == "incident_response":
        return "incident_evidence"
    if _contains_word(haystack, "backup"):
        return "backup"
    return "unknown"


def _verification_mode(task_type: str) -> str:
    return {
        "healthcheck": "healthcheck_report",
        "repo_guardian_preflight": "repo_guardian_report",
        "dashboard_start": "dashboard_http",
        "self_test": "runner_self_test",
        "queue_worker_once": "log_append",
        "system_scan": "state_engine_report",
        "backup": "backup_report",
        "status_snapshot": "status_snapshot",
        "workflow_evidence": "workflow_evidence",
        "ticket_evidence": "ticket_evidence",
        "incident_evidence": "incident_evidence",
    }.get(task_type, "command_success")


def normalize_task(raw_task: dict[str, Any]) -> dict[str, Any]:
    payload = raw_task.get("payload", {})
    if not isinstance(payload, dict):
        payload = {}

    task_type = infer_task_type(raw_task)
    risk_level = str(raw_task.get("risk", payload.get("risk", "low"))).strip().lower() or "low"
    if risk_level not in {"low", "medium", "high", "destructive"}:
        risk_level = "low"

    source = str(payload.get("source", raw_task.get("source", "queue"))).strip() or "queue"
    status = str(raw_task.get("status", "queued")).strip().lower() or "queued"
    if status not in {"queued", "planned", "running", "done", "failed", "blocked", "approval_required"}:
        status = "queued"

    log_targets = [
        str(ROOT / "01_CORE" / "monitoring" / "logs" / "runner.log"),
        str(ROOT / "telemetry" / "logs"),
    ]
    if task_type == "healthcheck":
        log_targets.append(str(ROOT / "output" / "task_logs" / "healthcheck"))
    elif task_type == "repo_guardian_preflight":
        log_targets.append(str(ROOT / "tools" / "repo_guardian" / "out"))
    elif task_type == "dashboard_start":
        log_targets.append(str(ROOT / "01_CORE" / "monitoring" / "logs" / "server.log"))
    elif task_type in {"system_scan", "status_snapshot"}:
        log_targets.append(str(ROOT / "01_CORE" / "state_engine" / "data" / "current_state.json"))
    elif task_type == "workflow_evidence":
        log_targets.append(str(ROOT / "01_CORE" / "civilization" / "workflows" / "workflows.json"))
        log_targets.append(str(ROOT / "01_CORE" / "monitoring" / "logs" / "workflow.log"))
    elif task_type in {"ticket_evidence", "incident_evidence"}:
        log_targets.append(str(ROOT / "01_CORE" / "civilization" / "tickets" / "tickets.json"))

    return {
        "task_id": str(raw_task.get("id", raw_task.get("task_id", ""))).strip(),
        "created_at": str(raw_task.get("created_at", _now_iso())).strip(),
        "source": source,
        "task_type": task_type,
        "title": str(raw_task.get("title", task_type or "queue_task")).strip() or task_type,
        "payload": payload,
        "risk_level": risk_level,
        "requires_approval": risk_level == "destructive",
        "status": status,
        "verification": {"mode": _verification_mode(task_type)},
        "log_targets": log_targets,
    }


def validate_normalized_task(task: dict[str, Any]) -> list[str]:
    schema = _read_json(TASK_SCHEMA_FILE, {})
    required = schema.get("required", [])
    errors: list[str] = []
    for field in required:
        value = task.get(field)
        if value is None:
            errors.append(f"missing:{field}")
            continue
        if isinstance(value, str) and not value.strip():
            errors.append(f"empty:{field}")
    if task.get("task_type") == "unknown":
        errors.append("unsupported:task_type")
    if not isinstance(task.get("payload"), dict):
        errors.append("invalid:payload")
    if not isinstance(task.get("log_targets"), list) or not task.get("log_targets"):
        errors.append("invalid:log_targets")
    verification = task.get("verification", {})
    if not isinstance(verification, dict) or not str(verification.get("mode", "")).strip():
        errors.append("invalid:verification")
    return errors


def _find_next_task(rows: list[dict[str, Any]]) -> tuple[int, dict[str, Any]] | tuple[None, None]:
    for idx, row in enumerate(rows):
        if isinstance(row, dict) and str(row.get("status", "")).strip().lower() == "queued":
            return idx, row
    return None, None


def _update_queue_item(rows: list[dict[str, Any]], index: int, raw_task: dict[str, Any], patch: dict[str, Any]) -> None:
    updated = copy.deepcopy(raw_task)
    updated.update(patch)
    rows[index] = updated


def _update_trust(trust_path: Path, *, succeeded: bool, policy_blocked: bool) -> dict[str, Any]:
    trust = _read_json(
        trust_path,
        {
            "trust_score": 1.0,
            "successful_runs": 0,
            "failed_runs": 0,
            "repairs": 0,
            "policy_violations": 0,
            "last_update": "",
            "manual_approval_required": False,
            "autopilot_allowed": True,
        },
    )
    trust["successful_runs"] = int(trust.get("successful_runs", 0)) + (1 if succeeded else 0)
    trust["failed_runs"] = int(trust.get("failed_runs", 0)) + (0 if succeeded else 1)
    trust["policy_violations"] = int(trust.get("policy_violations", 0)) + (1 if policy_blocked else 0)
    trust["last_update"] = _now_iso()
    score = 1.0 - (float(trust["failed_runs"]) * 0.03) - (float(trust["policy_violations"]) * 0.05)
    trust["trust_score"] = round(max(score, 0.0), 2)
    trust["manual_approval_required"] = trust["trust_score"] < 0.5
    trust["autopilot_allowed"] = not trust["manual_approval_required"]
    _write_json(trust_path, trust)
    return trust


def process_once(queue_path: Path, trust_path: Path, runners_path: Path) -> dict[str, Any]:
    rows = _read_json(queue_path, [])
    if not isinstance(rows, list):
        raise RuntimeError(f"Queue file is not a list: {queue_path}")

    run_id = uuid.uuid4().hex[:12]
    run_paths = ensure_run_paths(run_id)
    append_event(run_paths["jsonl"], "cycle_started", {"queue_path": str(queue_path), "queued_items": len(rows)})

    index, raw_task = _find_next_task(rows)
    if raw_task is None:
        summary = {
            "ok": True,
            "run_id": run_id,
            "status": "idle",
            "message": "no_queued_tasks",
            "queue_path": str(queue_path),
            "ledger_json": str(run_paths["json"]),
            "ledger_jsonl": str(run_paths["jsonl"]),
        }
        write_summary(run_paths["json"], summary)
        append_event(run_paths["jsonl"], "cycle_idle", summary)
        return summary

    normalized = normalize_task(raw_task)
    schema_errors = validate_normalized_task(normalized)
    append_event(run_paths["jsonl"], "task_normalized", {"task_id": normalized["task_id"], "task_type": normalized["task_type"]})

    if schema_errors:
        _update_queue_item(
            rows,
            index,
            raw_task,
            {
                "status": "blocked",
                "planned_at": _now_iso(),
                "ended_at": _now_iso(),
                "result": {"ok": False, "error": "schema_validation_failed", "errors": schema_errors},
            },
        )
        _write_json(queue_path, rows)
        trust = _update_trust(trust_path, succeeded=False, policy_blocked=True)
        summary = {
            "ok": False,
            "run_id": run_id,
            "status": "blocked",
            "task": normalized,
            "schema_errors": schema_errors,
            "trust": trust,
            "ledger_json": str(run_paths["json"]),
            "ledger_jsonl": str(run_paths["jsonl"]),
        }
        write_summary(run_paths["json"], summary)
        append_event(run_paths["jsonl"], "task_blocked", summary)
        return summary

    planned_at = _now_iso()
    _update_queue_item(rows, index, raw_task, {"planned_at": planned_at, "status": "planned"})
    _write_json(queue_path, rows)

    guard = evaluate_task(normalized)
    append_event(run_paths["jsonl"], "guard_decision", guard)
    if not guard["approved"]:
        final_status = "approval_required" if guard["decision"] == "require_approval" else "blocked"
        _update_queue_item(
            rows,
            index,
            raw_task,
            {
                "planned_at": planned_at,
                "ended_at": _now_iso(),
                "status": final_status,
                "result": {"ok": False, "guard": guard},
            },
        )
        _write_json(queue_path, rows)
        trust = _update_trust(trust_path, succeeded=False, policy_blocked=True)
        summary = {
            "ok": False,
            "run_id": run_id,
            "status": final_status,
            "task": normalized,
            "guard": guard,
            "trust": trust,
            "ledger_json": str(run_paths["json"]),
            "ledger_jsonl": str(run_paths["jsonl"]),
        }
        write_summary(run_paths["json"], summary)
        append_event(run_paths["jsonl"], "cycle_completed", summary)
        return summary

    started_at = _now_iso()
    _update_queue_item(rows, index, raw_task, {"planned_at": planned_at, "started_at": started_at, "status": "running"})
    _write_json(queue_path, rows)

    execution = execute_task(normalized, runners_path=runners_path)
    append_event(run_paths["jsonl"], "execution_result", {"task_id": normalized["task_id"], "exit_code": execution["exit_code"], "ok": execution["ok"]})
    verification = verify_task(normalized, execution)
    append_event(run_paths["jsonl"], "verification_result", verification)

    success = bool(execution["ok"] and verification["ok"])
    final_status = "done" if success else "failed"
    ended_at = _now_iso()
    _update_queue_item(
        rows,
        index,
        raw_task,
        {
            "planned_at": planned_at,
            "started_at": started_at,
            "ended_at": ended_at,
            "status": final_status,
            "runner": execution["runner_id"],
            "result": {
                "ok": success,
                "guard": guard,
                "execution": execution,
                "verification": verification,
            },
        },
    )
    _write_json(queue_path, rows)
    trust = _update_trust(trust_path, succeeded=success, policy_blocked=False)

    summary = {
        "ok": success,
        "run_id": run_id,
        "status": final_status,
        "task": normalized,
        "guard": guard,
        "execution": execution,
        "verification": verification,
        "trust": trust,
        "queue_path": str(queue_path),
        "ledger_json": str(run_paths["json"]),
        "ledger_jsonl": str(run_paths["jsonl"]),
    }
    write_summary(run_paths["json"], summary)
    append_event(run_paths["jsonl"], "cycle_completed", {"run_id": run_id, "status": final_status, "ok": success})
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Run one guarded VO3LK3R autopilot cycle")
    parser.add_argument("--queue-file", default=str(QUEUE_FILE))
    parser.add_argument("--trust-file", default=str(TRUST_FILE))
    parser.add_argument("--runners-file", default=str(RUNNERS_FILE))
    args = parser.parse_args()

    result = process_once(Path(args.queue_file), Path(args.trust_file), Path(args.runners_file))
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0 if result.get("ok", False) or result.get("status") == "idle" else 1


if __name__ == "__main__":
    raise SystemExit(main())
