from __future__ import annotations


def build_tool_registry() -> dict:
  tools = {
    "shell": {"handler": "command_runner", "requires": ["command"]},
    "filesystem": {"handler": "filesystem_tool", "requires": ["action", "path"]},
    "browser": {"handler": "browser_tool", "requires": ["url"]},
    "api": {"handler": "api_connector", "requires": ["url"]},
    "code": {"handler": "code_execution_engine", "requires": ["language", "code"]},
  }
  return {"tools": tools, "count": len(tools)}
