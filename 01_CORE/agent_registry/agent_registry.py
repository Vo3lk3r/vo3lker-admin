from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from agent_catalog import register_agents
from agent_discovery import discover_agents_by_skill
from agent_health_monitor import monitor_agent_status
from agent_lifecycle_manager import manage_agent_lifecycle
from agent_metadata_store import store_agent_metadata
from agent_permission_manager import manage_agent_permissions
from agent_routing_layer import route_tasks_to_agents
from agent_version_control import control_agent_versions
from capability_index import index_agent_capabilities

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = BASE_DIR.parent.parent
LOG_PATH = BASE_DIR / "agent_registry.log"


def _log(message: str) -> None:
  LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
  with LOG_PATH.open("a", encoding="utf-8") as handle:
    handle.write(f"{dt.datetime.now(dt.UTC).isoformat()} {message}\n")


def run_agent_registry(skill_request: str = "execution") -> dict:
  _log("agent registry run started")
  catalog = register_agents()
  capability = index_agent_capabilities(catalog)
  lifecycle = manage_agent_lifecycle(catalog)
  health = monitor_agent_status(lifecycle)
  permissions = manage_agent_permissions(catalog)
  versions = control_agent_versions(catalog)
  discovery = discover_agents_by_skill(capability, skill_request)
  routing = route_tasks_to_agents(skill_request, capability, health)

  metadata_file = BASE_DIR / "agent_metadata.json"
  metadata_store = store_agent_metadata(metadata_file, catalog)

  payload = {
    "catalog": catalog,
    "capability": capability,
    "lifecycle": lifecycle,
    "health": health,
    "permissions": permissions,
    "versions": versions,
    "discovery": discovery,
    "routing": routing,
    "metadata_store": metadata_store,
    "generated_at": dt.datetime.now(dt.UTC).isoformat(),
  }

  out = BASE_DIR / "data" / "agent_registry_state.json"
  out.parent.mkdir(parents=True, exist_ok=True)
  out.write_text(json.dumps(payload, indent=2), encoding="utf-8")

  strategy_feed = WORKSPACE_ROOT / "01_CORE" / "strategy" / "agent_registry_feed.json"
  strategy_feed.parent.mkdir(parents=True, exist_ok=True)
  strategy_feed.write_text(json.dumps(payload, indent=2), encoding="utf-8")

  _log(
    "agent registry run completed "
    f"agents={catalog['count']} "
    f"capabilities={capability['capability_count']} "
    f"selected={routing['selected_agent']}"
  )
  return {**payload, "state_file": str(out), "strategy_feed": str(strategy_feed)}


def _build_parser() -> argparse.ArgumentParser:
  parser = argparse.ArgumentParser(description="VO3LK3R Agent Registry")
  parser.add_argument("--skill", default="execution", help="Skill request for discovery/routing")
  parser.add_argument("--json", action="store_true", help="Print JSON output")
  return parser


def main() -> None:
  args = _build_parser().parse_args()
  result = run_agent_registry(skill_request=args.skill)
  if args.json:
    print(json.dumps(result, indent=2))
    return
  print("status: ok")
  print(f"agents: {result['catalog']['count']}")
  print(f"capabilities: {result['capability']['capability_count']}")
  print(f"selected_agent: {result['routing']['selected_agent']}")
  print(f"strategy_feed: {result['strategy_feed']}")
  print(f"log: {LOG_PATH}")


if __name__ == "__main__":
  main()
