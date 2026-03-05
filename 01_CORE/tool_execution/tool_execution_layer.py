from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from error_handler import handle_errors
from tool_executor import execute_tools
from tool_registry import build_tool_registry
from tool_router import route_tool
from tool_validator import validate_parameters

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = BASE_DIR.parent.parent
LOG_PATH = BASE_DIR / "tool_execution.log"


def _log(message: str) -> None:
  LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
  with LOG_PATH.open("a", encoding="utf-8") as handle:
    handle.write(f"{dt.datetime.now(dt.UTC).isoformat()} {message}\n")


def _execute(tool_name: str, params: dict, registry: dict) -> dict:
  validation = validate_parameters(tool_name, params, registry)
  if not validation["valid"]:
    return {"ok": False, "stage": "validation", "message": validation["error"]}

  route = route_tool(tool_name, registry)
  if not route.get("ok"):
    return {"ok": False, "stage": "routing", "message": route.get("message")}

  result = execute_tools(tool_name, params, WORKSPACE_ROOT)
  return {"ok": bool(result.get("ok", False)), "stage": "execution", "result": result}


def run_tool_execution_layer() -> dict:
  _log("tool execution run started")
  registry = build_tool_registry()
  executions = []
  try:
    executions.append({"tool": "shell", **_execute("shell", {"command": "echo VO3LK3R"}, registry)})
    executions.append({"tool": "filesystem", **_execute("filesystem", {"action": "list", "path": "01_CORE"}, registry)})
    executions.append({"tool": "api", **_execute("api", {"url": "mock://status", "method": "GET"}, registry)})
    executions.append(
      {
        "tool": "code",
        **_execute("code", {"language": "python", "code": "print('tool layer ok')"}, registry),
      }
    )
  except Exception as exc:  # noqa: BLE001
    executions.append({"tool": "internal", **handle_errors(exc, {"stage": "run_tool_execution_layer"})})

  payload = {
    "registry": registry,
    "executions": executions,
    "success_count": len([x for x in executions if x.get("ok")]),
    "failure_count": len([x for x in executions if not x.get("ok")]),
    "generated_at": dt.datetime.now(dt.UTC).isoformat(),
  }

  state_file = BASE_DIR / "data" / "tool_execution_state.json"
  state_file.parent.mkdir(parents=True, exist_ok=True)
  state_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")

  strategy_feed = WORKSPACE_ROOT / "01_CORE" / "strategy" / "tool_execution_feed.json"
  strategy_feed.parent.mkdir(parents=True, exist_ok=True)
  strategy_feed.write_text(json.dumps(payload, indent=2), encoding="utf-8")

  _log(
    "tool execution run completed "
    f"success={payload['success_count']} failures={payload['failure_count']}"
  )
  return {**payload, "state_file": str(state_file), "strategy_feed": str(strategy_feed)}


def _build_parser() -> argparse.ArgumentParser:
  parser = argparse.ArgumentParser(description="VO3LK3R Tool Execution Layer")
  parser.add_argument("--json", action="store_true", help="Print JSON output")
  return parser


def main() -> None:
  args = _build_parser().parse_args()
  result = run_tool_execution_layer()
  if args.json:
    print(json.dumps(result, indent=2))
    return
  print("status: ok")
  print(f"success: {result['success_count']}")
  print(f"failures: {result['failure_count']}")
  print(f"strategy_feed: {result['strategy_feed']}")
  print(f"log: {LOG_PATH}")


if __name__ == "__main__":
  main()
