from __future__ import annotations

import re


class CommandFilter:
  def __init__(self) -> None:
    self.block_patterns = [
      re.compile(r"\brm\s+-rf\b", re.IGNORECASE),
      re.compile(r"\bformat\b", re.IGNORECASE),
      re.compile(r"\bdel\s+/f\b", re.IGNORECASE),
      re.compile(r"\bshutdown\b", re.IGNORECASE),
      re.compile(r"\bnetsh\b", re.IGNORECASE),
      re.compile(r"\bgit\s+reset\s+--hard\b", re.IGNORECASE),
    ]

  def command_filtering(self, command: str) -> tuple[bool, str]:
    cmd = str(command or "").strip()
    if not cmd:
      return False, "empty_command"
    for pattern in self.block_patterns:
      if pattern.search(cmd):
        return False, f"blocked_pattern:{pattern.pattern}"
    return True, "command_allowed"
