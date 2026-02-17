"""Dump sanitized configuration for diagnostics."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, is_dataclass
from typing import Any

from src.config import get_settings

REDACT_KEYS = (
    "key",
    "token",
    "password",
    "secret",
    "api",
    "auth",
    "salt",
)


def _should_redact(name: str) -> bool:
    lower = name.lower()
    return any(part in lower for part in REDACT_KEYS)


def _redact(value: Any, name: str) -> Any:
    if _should_redact(name):
        return "REDACTED"
    return value


def _sanitize(data: dict[str, Any]) -> dict[str, Any]:
    sanitized: dict[str, Any] = {}
    for key, value in data.items():
        if is_dataclass(value):
            value = asdict(value)
        sanitized[key] = _redact(value, key)
    return sanitized


def main() -> int:
    parser = argparse.ArgumentParser(description="Dump vo3lkr settings (redacted).")
    parser.add_argument("--no-redact", action="store_true", help="Do not redact secrets.")
    args = parser.parse_args()

    settings = get_settings()
    payload = asdict(settings)
    if not args.no_redact:
        payload = _sanitize(payload)

    print(json.dumps(payload, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
