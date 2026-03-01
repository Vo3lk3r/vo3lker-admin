#!/usr/bin/env python3
"""Validate JSONL KPI event streams against event union schema."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import jsonschema
from jsonschema import Draft202012Validator, RefResolver


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _validate_jsonl(jsonl_path: Path, validator: Draft202012Validator) -> tuple[int, int]:
    ok = 0
    fail = 0
    with jsonl_path.open("r", encoding="utf-8") as handle:
        for lineno, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                validator.validate(instance=obj)
                ok += 1
            except Exception as exc:  # noqa: BLE001
                fail += 1
                print(f"[FAIL] {jsonl_path}:{lineno}: {exc}")
    return ok, fail


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--schema", required=True, help="Path to event_union schema JSON")
    parser.add_argument("--input", required=True, nargs="+", help="One or more JSONL files")
    args = parser.parse_args()

    schema_path = Path(args.schema)
    schema = _load_json(schema_path)
    base_schema_path = schema_path.parent / "event_base.schema.json"
    base_schema = _load_json(base_schema_path) if base_schema_path.exists() else {}
    store = {
        "event_base.schema.json": base_schema,
        "https://vo3lkr.local/schemas/event_base.schema.json": base_schema,
    }
    resolver = RefResolver.from_schema(schema, store=store)
    validator = Draft202012Validator(schema=schema, resolver=resolver)
    total_ok = 0
    total_fail = 0
    for file_path in args.input:
        path = Path(file_path)
        if not path.exists():
            print(f"[FAIL] missing input file: {path}")
            total_fail += 1
            continue
        ok, fail = _validate_jsonl(path, validator)
        total_ok += ok
        total_fail += fail

    print(f"validated_ok={total_ok} validated_fail={total_fail}")
    return 0 if total_fail == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
