from __future__ import annotations

import re
from typing import Any

try:
    from .root_config import ROOT
except ImportError:
    from root_config import ROOT


class SecurityGuard:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.dangerous = [
            re.compile(r"(?i)\brm\s+-rf\b"),
            re.compile(r"(?i)\bdel\s+/f\b"),
            re.compile(r"(?i)\bformat\b"),
            re.compile(r"(?i)\bshutdown\b"),
            re.compile(r"(?i)\breg\s+delete\b"),
            re.compile(r"(?i)\binvoke-expression\b"),
            re.compile(r"(?i)\bpowershell\s+-enc\b"),
            re.compile(r"(?i)\bcmd\s+/c\b"),
        ]
        self.secrets = [
            re.compile(r"(?i)(api[_-]?key|token|password|secret|authorization|bearer)"),
            re.compile(r"(?i)(id_rsa|\.pem|\.pfx|\.p12|\.env)"),
        ]
        self.system_paths = [
            re.compile(r"(?i)^([a-z]:\\)?windows(\\|$)"),
            re.compile(r"(?i)^([a-z]:\\)?program files( \\(x86\\))?(\\|$)"),
            re.compile(r"(?i)^([a-z]:\\)?programdata(\\|$)"),
        ]

    def _txt(self, value: Any) -> str:
        if value is None:
            return ""
        return value if isinstance(value, str) else str(value)

    def is_system_path(self, value: Any) -> bool:
        raw = self._txt(value).strip().replace("/", "\\")
        if not raw:
            return False
        try:
            p = Path(raw).resolve()
            if p != self.root and self.root not in p.parents:
                return True
        except Exception:
            pass
        trimmed = raw[3:] if len(raw) >= 3 and raw[1:3] == ":\\" else raw
        return any(rx.search(trimmed) for rx in self.system_paths)

    def has_secret(self, value: Any) -> bool:
        raw = self._txt(value)
        return any(rx.search(raw) for rx in self.secrets)

    def has_dangerous(self, value: Any) -> bool:
        raw = self._txt(value)
        return any(rx.search(raw) for rx in self.dangerous)

    def validate(self, tool: str, args: dict[str, Any]) -> tuple[bool, str]:
        if self.has_secret(tool):
            return False, "secret_pattern_in_tool"
        for key, value in args.items():
            k = self._txt(key)
            v = self._txt(value)
            if self.has_secret(k) or self.has_secret(v):
                return False, "secret_pattern_detected"
            if self.has_dangerous(v):
                return False, "dangerous_command_blocked"
            if k.lower() in {"path", "file", "filepath", "target_path"} and self.is_system_path(v):
                return False, "system_path_blocked"
        return True, "ok"
