#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _normalize(payload: Any) -> tuple[dict[str, Any], str, bool]:
    if isinstance(payload, dict) and payload.get("schema_version") == "2.0":
        normalized = dict(payload)
        normalized.setdefault("state_version", 0)
        normalized.setdefault("state", {})
        normalized.setdefault(
            "conflict_resolution",
            {"policy": "last_writer_wins", "conflicts": [], "resolved_count": 0},
        )
        return normalized, "v2", False

    if isinstance(payload, dict):
        normalized = {
            "schema_version": "2.0",
            "state_version": 0,
            "state": payload.get("state", payload),
            "conflict_resolution": {
                "policy": "last_writer_wins",
                "conflicts": payload.get("conflicts", []),
                "resolved_count": len(payload.get("conflicts", [])),
            },
            "metadata": {"migrated_from": "legacy_or_v1"},
        }
        return normalized, "legacy_or_v1", True

    raise ValueError("shared_state payload must be a JSON object")


def _validate(contract: dict[str, Any]) -> list[str]:
    errors: list[str] = []

    if contract.get("schema_version") != "2.0":
        errors.append("schema_version must be '2.0'")
    if not isinstance(contract.get("state_version"), int) or contract["state_version"] < 0:
        errors.append("state_version must be integer >= 0")
    if not isinstance(contract.get("state"), dict):
        errors.append("state must be an object")

    conflict = contract.get("conflict_resolution")
    if not isinstance(conflict, dict):
        errors.append("conflict_resolution must be an object")
        return errors

    if conflict.get("policy") != "last_writer_wins":
        errors.append("conflict_resolution.policy must be 'last_writer_wins'")

    conflicts = conflict.get("conflicts")
    if not isinstance(conflicts, list):
        errors.append("conflict_resolution.conflicts must be an array")
        return errors

    resolved_count = conflict.get("resolved_count")
    if not isinstance(resolved_count, int) or resolved_count < 0:
        errors.append("conflict_resolution.resolved_count must be integer >= 0")

    if isinstance(resolved_count, int) and resolved_count != len(conflicts):
        errors.append("conflict_resolution.resolved_count must equal len(conflicts)")

    for idx, entry in enumerate(conflicts):
        if not isinstance(entry, dict):
            errors.append(f"conflict[{idx}] must be an object")
            continue
        for key in ("key", "winner", "loser", "reason", "resolved_at_utc"):
            if not isinstance(entry.get(key), str) or not entry.get(key):
                errors.append(f"conflict[{idx}].{key} must be non-empty string")

    return errors


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate/migrate shared_state contract to v2 with conflict checks.")
    parser.add_argument("--input", default="output/shared_state.json")
    parser.add_argument("--normalized-out", default="output/shared_state.contract.v2.json")
    parser.add_argument("--report-out", default="reports/phase6/shared_state_v2_check.json")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    input_path = Path(args.input)
    normalized_out = Path(args.normalized_out)
    report_out = Path(args.report_out)

    if not input_path.exists():
        print(f"[ERROR] shared_state input not found: {input_path}")
        return 2

    raw = json.loads(input_path.read_text(encoding="utf-8"))
    normalized, detected_format, migrated = _normalize(raw)
    errors = _validate(normalized)
    valid = len(errors) == 0

    normalized_out.parent.mkdir(parents=True, exist_ok=True)
    report_out.parent.mkdir(parents=True, exist_ok=True)
    normalized_out.write_text(json.dumps(normalized, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report = {
        "timestamp_utc": _utc_now(),
        "input_path": str(input_path).replace("\\", "/"),
        "normalized_path": str(normalized_out).replace("\\", "/"),
        "schema_version": "2.0",
        "detected_format": detected_format,
        "migrated": migrated,
        "valid": valid,
        "errors": errors,
    }
    report_out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(report, ensure_ascii=False))
    return 0 if valid else 10


if __name__ == "__main__":
    raise SystemExit(main())
