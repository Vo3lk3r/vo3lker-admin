from __future__ import annotations

import re
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()

_SYSTEM_PATH_PATTERNS = [
    re.compile(r"(?i)^([a-z]:\\)?windows(\\|$)"),
    re.compile(r"(?i)^([a-z]:\\)?program files( \\(x86\\))?(\\|$)"),
    re.compile(r"(?i)^([a-z]:\\)?programdata(\\|$)"),
]
_SECRET_PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|token|password|secret|authorization|bearer)"),
    re.compile(r"(?i)(id_rsa|\.pem|\.pfx|\.p12|\.env)"),
]
_DANGEROUS_PATTERNS = [
    re.compile(r"(?i)\brm\s+-rf\b"),
    re.compile(r"(?i)\bdel\s+/f\b"),
    re.compile(r"(?i)\bformat\b"),
    re.compile(r"(?i)\bshutdown\b"),
    re.compile(r"(?i)\breg\s+delete\b"),
    re.compile(r"(?i)\binvoke-expression\b"),
    re.compile(r"(?i)\bpowershell\s+-enc\b"),
    re.compile(r"(?i)\bcmd\s+/c\b"),
]


class SafetyGuard:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()

    def _text(self, value: Any) -> str:
        if value is None:
            return ""
        return value if isinstance(value, str) else str(value)

    def is_system_path(self, value: Any) -> bool:
        raw = self._text(value).strip().replace("/", "\\")
        if not raw:
            return False
        try:
            resolved = Path(raw).resolve()
            if resolved != self.root and self.root not in resolved.parents:
                return True
        except Exception:
            pass
        trimmed = raw[3:] if len(raw) >= 3 and raw[1:3] == ":\\" else raw
        return any(pattern.search(trimmed) for pattern in _SYSTEM_PATH_PATTERNS)

    def has_secret_pattern(self, value: Any) -> bool:
        raw = self._text(value)
        return any(pattern.search(raw) for pattern in _SECRET_PATTERNS)

    def has_dangerous_pattern(self, value: Any) -> bool:
        raw = self._text(value)
        return any(pattern.search(raw) for pattern in _DANGEROUS_PATTERNS)

    def validate_action(self, tool: str, args: dict[str, Any]) -> tuple[bool, str]:
        if self.has_secret_pattern(tool):
            return False, "secret_pattern_in_tool"

        for key, value in args.items():
            k = self._text(key)
            v = self._text(value)

            if self.has_secret_pattern(k) or self.has_secret_pattern(v):
                return False, "secret_pattern_detected"
            if self.has_dangerous_pattern(v):
                return False, "dangerous_action_detected"
            if k.lower() in {"path", "file", "filepath", "target_path"} and self.is_system_path(v):
                return False, "system_path_blocked"

        if tool.lower() in {"shell", "exec", "command", "run_code"}:
            if self.has_dangerous_pattern(args.get("command", "")):
                return False, "dangerous_action_detected"

        return True, "ok"
