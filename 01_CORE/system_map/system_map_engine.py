from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from agent_map import map_agents
from architecture_builder import build_architecture_map
from data_flow_map import map_data_flows
from dependency_mapper import map_dependencies
from graph_engine import generate_system_graphs
from system_analyzer import analyze_system_structure
from system_scanner import scan_system_modules
from visualization_engine import export_visualizations
from workflow_mapper import visualize_workflows

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = BASE_DIR.parent.parent
LOG_PATH = BASE_DIR / "system_map.log"


def _log(message: str) -> None:
  LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
  with LOG_PATH.open("a", encoding="utf-8") as handle:
    handle.write(f"{dt.datetime.now(dt.UTC).isoformat()} {message}\n")


def _render_markdown(payload: dict) -> str:
  scan = payload.get("scan", {})
  modules = scan.get("modules", [])
  analysis = payload.get("analysis", {})
  lines = [
    "# VO3LK3R System Map",
    "",
    f"- generated_at: `{payload.get('generated_at', '')}`",
    f"- workspace_root: `{WORKSPACE_ROOT}`",
    f"- module_count: `{scan.get('count', 0)}`",
    f"- dependency_count: `{payload.get('dependencies', {}).get('count', 0)}`",
    f"- complexity: `{analysis.get('complexity', 'unknown')}`",
    "",
    "| module | path | files | python | powershell | tags |",
    "|---|---|---:|---:|---:|---|",
  ]
  for module in modules:
    tags = ", ".join(module.get("tags", [])) or "-"
    lines.append(
      "| {name} | `{path}` | {files} | {py} | {ps} | {tags} |".format(
        name=module.get("name", ""),
        path=module.get("path", ""),
        files=module.get("file_count", 0),
        py=module.get("python_files", 0),
        ps=module.get("powershell_files", 0),
        tags=tags,
      )
    )
  lines.append("")
  return "\n".join(lines)


def run_system_map_engine() -> dict:
  _log("system map run started")
  scan = scan_system_modules(WORKSPACE_ROOT)
  deps = map_dependencies(scan.get("modules", []), WORKSPACE_ROOT)
  architecture = build_architecture_map(scan, deps)
  workflows = visualize_workflows(scan.get("modules", []))
  agents = map_agents(scan.get("modules", []))
  data_flows = map_data_flows(architecture, workflows)
  graph = generate_system_graphs(scan, deps, workflows, data_flows)
  exports = export_visualizations(BASE_DIR, graph, architecture)
  analysis = analyze_system_structure(scan, deps, graph, agents)

  payload = {
    "scan": scan,
    "dependencies": deps,
    "architecture": architecture,
    "workflows": workflows,
    "agents": agents,
    "data_flows": data_flows,
    "graph": graph,
    "analysis": analysis,
    "exports": exports,
    "generated_at": dt.datetime.now(dt.UTC).isoformat(),
  }

  out_json = BASE_DIR / "out" / "SYSTEM_MAP_ENGINE.json"
  out_json.parent.mkdir(parents=True, exist_ok=True)
  out_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  out_map_json = BASE_DIR / "out" / "SYSTEM_MAP.json"
  out_map_md = BASE_DIR / "out" / "SYSTEM_MAP.md"
  out_map_mmd = BASE_DIR / "out" / "SYSTEM_MAP.mmd"
  out_map_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  out_map_md.write_text(_render_markdown(payload), encoding="utf-8")

  graph_mmd_path = Path(exports["graph_mmd"])
  if graph_mmd_path.exists():
    out_map_mmd.write_text(graph_mmd_path.read_text(encoding="utf-8"), encoding="utf-8")

  strategy_feed = WORKSPACE_ROOT / "01_CORE" / "strategy" / "system_map_feed.json"
  strategy_feed.parent.mkdir(parents=True, exist_ok=True)
  strategy_feed.write_text(json.dumps(payload, indent=2), encoding="utf-8")

  _log(
    "system map run completed "
    f"modules={scan['count']} deps={deps['count']} complexity={analysis['complexity']}"
  )
  return {**payload, "strategy_feed": str(strategy_feed), "state_file": str(out_json)}


def _build_parser() -> argparse.ArgumentParser:
  parser = argparse.ArgumentParser(description="VO3LK3R System Map Engine")
  parser.add_argument("--json", action="store_true", help="Print JSON output")
  return parser


def main() -> None:
  args = _build_parser().parse_args()
  result = run_system_map_engine()
  if args.json:
    print(json.dumps(result, indent=2))
    return
  print("status: ok")
  print(f"modules: {result['scan']['count']}")
  print(f"dependencies: {result['dependencies']['count']}")
  print(f"complexity: {result['analysis']['complexity']}")
  print(f"strategy_feed: {result['strategy_feed']}")
  print(f"log: {LOG_PATH}")


if __name__ == "__main__":
  main()
