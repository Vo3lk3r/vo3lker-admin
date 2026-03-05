from __future__ import annotations

from pathlib import Path

from api_connector import call_api
from browser_tool import run_browser_tool
from code_execution_engine import run_code
from command_runner import run_shell_commands
from filesystem_tool import manage_filesystem


def execute_tools(tool_name: str, params: dict, workspace_root: Path) -> dict:
  if tool_name == "shell":
    return run_shell_commands(params["command"])
  if tool_name == "filesystem":
    return manage_filesystem(workspace_root, params["action"], params["path"], params.get("content", ""))
  if tool_name == "browser":
    return run_browser_tool(params["url"])
  if tool_name == "api":
    return call_api(params["url"], params.get("method", "GET"), params.get("payload"))
  if tool_name == "code":
    return run_code(params["language"], params["code"])
  return {"ok": False, "message": f"unsupported tool: {tool_name}"}
