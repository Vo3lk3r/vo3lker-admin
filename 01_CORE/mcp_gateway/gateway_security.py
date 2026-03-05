from __future__ import annotations

import re
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()

SYSTEM_PATH_PATTERNS = [
    re.compile(r"(?i)^([a-z]:\\)?windows(\\|$)"),
    re.compile(r"(?i)^([a-z]:\\)?program files( \\(x86\\))?(\\|$)"),
    re.compile(r"(?i)^([a-z]:\\)?programdata(\\|$)"),
]

SECRET_PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|token|password|secret|authorization|bearer)"),
    re.compile(r"(?i)(id_rsa|\.pem|\.pfx|\.p12|\.env)"),
]

DANGEROUS_COMMAND_PATTERNS = [
    re.compile(r"(?i)\brm\s+-rf\b"),
    re.compile(r"(?i)\bdel\s+/f\b"),
    re.compile(r"(?i)\bformat\b"),
    re.compile(r"(?i)\bshutdown\b"),
    re.compile(r"(?i)\breg\s+delete\b"),
    re.compile(r"(?i)\binvoke-expression\b"),
    re.compile(r"(?i)\bpowershell\s+-enc\b"),
    re.compile(r"(?i)\bcmd\s+/c\b"),
]


def _normalize_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return str(value)


def is_system_path(path_value: str) -> bool:
    raw = _normalize_text(path_value).strip().replace("/", "\\")
    if not raw:
        return False

    try:
        candidate = Path(raw).resolve()
        if candidate != ROOT and ROOT not in candidate.parents:
            return True
    except Exception:
        pass

    trimmed = raw
    if len(trimmed) >= 3 and trimmed[1:3] == ":\\":
        trimmed = trimmed[3:]

    return any(pattern.search(trimmed) for pattern in SYSTEM_PATH_PATTERNS)


def contains_secret(value: Any) -> bool:
    text = _normalize_text(value)
    return any(pattern.search(text) for pattern in SECRET_PATTERNS)


def is_dangerous_command(value: Any) -> bool:
    text = _normalize_text(value)
    return any(pattern.search(text) for pattern in DANGEROUS_COMMAND_PATTERNS)


def check_request(tool: str, args: dict[str, Any]) -> tuple[bool, str]:
    tool_name = _normalize_text(tool)
    if contains_secret(tool_name):
        return False, "secret_pattern_in_tool"

    for key, value in args.items():
        key_text = _normalize_text(key)
        value_text = _normalize_text(value)

        if contains_secret(key_text) or contains_secret(value_text):
            return False, "secret_pattern_detected"

        if is_dangerous_command(value_text):
            return False, "dangerous_command_detected"

        if key_text.lower() in {"path", "file", "filepath", "target_path"}:
            if is_system_path(value_text):
                return False, "system_path_blocked"

    if tool_name.lower() in {"run_code", "shell", "exec", "command"}:
        command_text = _normalize_text(args.get("command", ""))
        if is_dangerous_command(command_text):
            return False, "dangerous_command_detected"

    return True, "ok"
