from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Tuple


@dataclass
class ValidationResult:
    ok: bool
    errors: List[str]


_REQUIRED_PROMPT_FIELDS = ("id", "name", "text")


def _load_json(path: Path) -> Dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    return json.loads(raw)


def _is_non_empty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_prompts_file(path: Path) -> ValidationResult:
    errors: List[str] = []

    if not path.exists():
        return ValidationResult(ok=False, errors=[f"file not found: {path}"])

    try:
        payload = _load_json(path)
    except Exception as exc:  # pragma: no cover - exercised in tests
        return ValidationResult(ok=False, errors=[f"invalid JSON: {exc}"])

    if not isinstance(payload, dict):
        return ValidationResult(ok=False, errors=["root must be an object"])

    prompts = payload.get("prompts")
    if not isinstance(prompts, list) or not prompts:
        errors.append("prompts must be a non-empty list")
        return ValidationResult(ok=False, errors=errors)

    seen_ids = set()
    for idx, item in enumerate(prompts):
        prefix = f"prompts[{idx}]"
        if not isinstance(item, dict):
            errors.append(f"{prefix} must be an object")
            continue

        for field in _REQUIRED_PROMPT_FIELDS:
            if field not in item:
                errors.append(f"{prefix}.{field} is missing")
                continue
            if not _is_non_empty_string(item[field]):
                errors.append(f"{prefix}.{field} must be a non-empty string")

        pid = item.get("id")
        if isinstance(pid, str):
            if pid in seen_ids:
                errors.append(f"duplicate id: {pid}")
            else:
                seen_ids.add(pid)

        tags = item.get("tags")
        if tags is not None:
            if not isinstance(tags, list):
                errors.append(f"{prefix}.tags must be a list of strings if present")
            else:
                for t in tags:
                    if not _is_non_empty_string(t):
                        errors.append(f"{prefix}.tags contains an invalid value")

        metadata = item.get("metadata")
        if metadata is not None and not isinstance(metadata, dict):
            errors.append(f"{prefix}.metadata must be an object if present")

    return ValidationResult(ok=not errors, errors=errors)


def load_validated_prompts(path: Path) -> Tuple[Dict[str, Any], ValidationResult]:
    result = validate_prompts_file(path)
    if not result.ok:
        return {}, result
    payload = _load_json(path)
    return payload, result


__all__ = ["ValidationResult", "validate_prompts_file", "load_validated_prompts"]
