from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    from .root_config import ROOT
    from .security_guard import SecurityGuard
except ImportError:
    from root_config import ROOT
    from security_guard import SecurityGuard
DEFAULT_APPROVAL_TOKEN = "APPROVE_DESTRUCTIVE_STEP"


class PolicyEngine:
    def __init__(self, root: Path = ROOT, approval_token: str = DEFAULT_APPROVAL_TOKEN) -> None:
        self.root = root.resolve()
        self.guard = SecurityGuard(self.root)
        self.approval_token = approval_token
        self.sensitive_tools = {"sandbox", "run_code"}

    def _sandbox_path_allowed(self, args: dict[str, Any]) -> bool:
        for key in ("path", "file", "filepath", "target_path"):
            value = args.get(key)
            if value is None:
                continue
            try:
                p = Path(str(value)).resolve()
                if p != self.root and self.root not in p.parents:
                    return False
            except Exception:
                return False
        return True

    def validate_tool_usage(self, tool: str, args: dict[str, Any], provided_token: str = "") -> tuple[bool, str]:
        safe, reason = self.guard.validate(tool, args)
        if not safe:
            return False, reason

        if not self._sandbox_path_allowed(args):
            return False, "sandbox_path_violation"

        if tool in self.sensitive_tools and provided_token != self.approval_token:
            return False, "approval_token_required"

        return True, "ok"
