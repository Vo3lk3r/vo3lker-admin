from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _load_json(path: Path) -> dict[str, Any] | list[Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_batch_last(path: Path) -> list[str]:
    errors: list[str] = []
    if not path.exists():
        return [f"missing_batch_file:{path}"]
    payload = _load_json(path)
    if not isinstance(payload, list):
        return ["batch_not_list"]
    required = {"index", "topic", "exit_code", "stdout", "run_id", "dist", "qa"}
    for i, item in enumerate(payload):
        if not isinstance(item, dict):
            errors.append(f"batch_item_not_object:{i}")
            continue
        missing = sorted(required - set(item.keys()))
        if missing:
            errors.append(f"batch_item_missing_keys:{i}:{','.join(missing)}")
        run_id = str(item.get("run_id", "")).strip()
        if run_id and len(run_id) < 8:
            errors.append(f"batch_item_invalid_run_id:{i}:{run_id}")
    return errors


def validate_run_manifest(path: Path) -> list[str]:
    errors: list[str] = []
    if not path.exists():
        return [f"missing_manifest:{path}"]
    payload = _load_json(path)
    if not isinstance(payload, dict):
        return ["manifest_not_object"]
    required_top = {"run_id", "timestamp_utc", "inputs", "outputs", "checks"}
    missing_top = sorted(required_top - set(payload.keys()))
    if missing_top:
        errors.append(f"manifest_missing_keys:{','.join(missing_top)}")
    checks = payload.get("checks", {})
    if not isinstance(checks, dict):
        errors.append("manifest_checks_not_object")
        return errors
    if "qa_passed" not in checks:
        errors.append("manifest_missing_checks.qa_passed")
    if "qa_metrics" not in checks:
        errors.append("manifest_missing_checks.qa_metrics")
    return errors


def validate_master_summary(path: Path) -> list[str]:
    errors: list[str] = []
    if not path.exists():
        return [f"missing_summary:{path}"]
    payload = _load_json(path)
    if not isinstance(payload, dict):
        return ["summary_not_object"]
    required = {"run_id", "mode", "status", "steps", "started_at", "finished_at"}
    missing = sorted(required - set(payload.keys()))
    if missing:
        errors.append(f"summary_missing_keys:{','.join(missing)}")
    steps = payload.get("steps", [])
    if not isinstance(steps, list):
        errors.append("summary_steps_not_list")
    return errors
