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
    if isinstance(payload, dict) and payload.get("schema_version") == "1.0" and isinstance(payload.get("state"), dict):
        normalized = dict(payload)
        normalized.setdefault("state_version", 0)
        return normalized, "v1", False

    if isinstance(payload, dict):
        normalized = {
            "schema_version": "1.0",
            "state_version": 0,
            "state": payload,
            "metadata": {
                "migrated_from": "legacy_raw_state",
            },
        }
        return normalized, "legacy_raw_state", True

    raise ValueError("shared_state payload must be a JSON object")


def _validate_v1(contract: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if contract.get("schema_version") != "1.0":
        errors.append("schema_version must be '1.0'")
    if not isinstance(contract.get("state_version"), int) or contract["state_version"] < 0:
        errors.append("state_version must be integer >= 0")
    if not isinstance(contract.get("state"), dict):
        errors.append("state must be an object")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate/migrate shared_state contract to v1")
    parser.add_argument("--input", default="output/shared_state.json", help="Path to shared_state JSON")
    parser.add_argument(
        "--normalized-out",
        default="output/shared_state.contract.v1.json",
        help="Path to write normalized v1 contract",
    )
    parser.add_argument(
        "--report-out",
        default="reports/phase4/shared_state_contract_check.json",
        help="Path to write validation report JSON",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    normalized_out = Path(args.normalized_out)
    report_out = Path(args.report_out)

    if not input_path.exists():
        print(f"[ERROR] shared_state input not found: {input_path}")
        return 2

    raw = json.loads(input_path.read_text(encoding="utf-8"))
    normalized, detected_format, migrated = _normalize(raw)
    errors = _validate_v1(normalized)
    valid = len(errors) == 0

    normalized_out.parent.mkdir(parents=True, exist_ok=True)
    report_out.parent.mkdir(parents=True, exist_ok=True)
    normalized_out.write_text(json.dumps(normalized, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report = {
        "timestamp_utc": _utc_now(),
        "input_path": str(input_path).replace("\\", "/"),
        "normalized_path": str(normalized_out).replace("\\", "/"),
        "schema_version": "1.0",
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
