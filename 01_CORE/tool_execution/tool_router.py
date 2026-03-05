from __future__ import annotations


def route_tool(tool_name: str, registry: dict) -> dict:
  tool = registry.get("tools", {}).get(tool_name)
  if not tool:
    return {"ok": False, "message": f"tool not found: {tool_name}"}
  return {"ok": True, "handler": tool["handler"]}
