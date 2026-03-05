from __future__ import annotations


AVAILABLE_TOOLS = {
  "shell",
  "filesystem",
  "git",
  "http",
  "python",
  "validator",
  "reporter",
}


def load_tools(requested_tools: list[str]) -> dict:
  requested = [tool.strip().lower() for tool in requested_tools if tool.strip()]
  enabled = [tool for tool in requested if tool in AVAILABLE_TOOLS]
  missing = [tool for tool in requested if tool not in AVAILABLE_TOOLS]
  return {"enabled": enabled, "missing": missing, "available": sorted(AVAILABLE_TOOLS)}
