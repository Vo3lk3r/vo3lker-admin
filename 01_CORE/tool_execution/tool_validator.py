from __future__ import annotations


def validate_parameters(tool_name: str, params: dict, registry: dict) -> dict:
  tools = registry.get("tools", {})
  spec = tools.get(tool_name)
  if not spec:
    return {"valid": False, "error": f"unknown tool: {tool_name}"}
  missing = [k for k in spec.get("requires", []) if k not in params]
  if missing:
    return {"valid": False, "error": f"missing params: {', '.join(missing)}"}
  return {"valid": True}
