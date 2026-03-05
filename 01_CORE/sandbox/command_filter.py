from __future__ import annotations

import re


BLOCK_PATTERNS = [
  r"\brm\s+-rf\b",
  r"\bdel\s+/f\b",
  r"\bformat\s+[a-z]:",
  r"\bgit\s+reset\s+--hard\b",
  r"\bshutdown\b",
  r"\bmkfs\b",
]


def filter_dangerous_commands(command: str) -> dict:
  cmd = command.strip()
  for pattern in BLOCK_PATTERNS:
    if re.search(pattern, cmd, flags=re.IGNORECASE):
      return {"allowed": False, "reason": "blocked_pattern", "pattern": pattern, "command": cmd}
  return {"allowed": True, "reason": "allowed", "command": cmd}
