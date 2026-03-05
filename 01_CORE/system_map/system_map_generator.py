from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agent_scanner import AgentScanner
from dependency_graph import DependencyGraph
from system_scanner import SystemScanner
from tool_scanner import ToolScanner


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


class SystemMapGenerator:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    self.map_path = self.root / "01_CORE" / "system_map" / "system_map.json"
    self.log_path = self.root / "01_CORE" / "system_map" / "system_map.log"

    self.system_scanner = SystemScanner(self.root)
    self.agent_scanner = AgentScanner(self.root)
    self.tool_scanner = ToolScanner(self.root)
    self.dependency_graph = DependencyGraph()

  def generate(self) -> dict[str, Any]:
    modules = self.system_scanner.to_dict(self.system_scanner.scan_modules())
    agents = self.agent_scanner.to_dict(self.agent_scanner.scan_agents())
    tools = self.tool_scanner.to_dict(self.tool_scanner.scan_tools())
    workflows = self.tool_scanner.scan_workflows()

    graph = self.dependency_graph.build(
      modules=modules,
      agents=agents,
      tools=tools,
      workflows=workflows,
    )

    payload: dict[str, Any] = {
      "generated_at": _utc_now_iso(),
      "root": str(self.root),
      "modules": modules,
      "agents": agents,
      "tools": tools,
      "workflows": workflows,
      "dependencies": graph,
      "dashboard_data": {
        "totals": {
          "modules": len(modules),
          "agents": len(agents),
          "tools": len(tools),
          "workflows": len(workflows),
          "nodes": graph["summary"]["node_count"],
          "edges": graph["summary"]["edge_count"],
        },
        "top_modules_by_files": sorted(
          [{"name": m["name"], "file_count": m["file_count"]} for m in modules],
          key=lambda x: x["file_count"],
          reverse=True,
        )[:10],
      },
    }
    self._write_json(self.map_path, payload)
    self._write_log(payload)
    return payload

  def _write_json(self, path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fp:
      json.dump(data, fp, indent=2, sort_keys=False)

  def _write_log(self, data: dict[str, Any]) -> None:
    totals = data.get("dashboard_data", {}).get("totals", {})
    lines = [
      f"[{_utc_now_iso()}] system map generation complete",
      f"modules={totals.get('modules', 0)}",
      f"agents={totals.get('agents', 0)}",
      f"tools={totals.get('tools', 0)}",
      f"workflows={totals.get('workflows', 0)}",
      f"nodes={totals.get('nodes', 0)}",
      f"edges={totals.get('edges', 0)}",
      "",
    ]
    self.log_path.parent.mkdir(parents=True, exist_ok=True)
    with self.log_path.open("a", encoding="utf-8") as fp:
      fp.write(" | ".join(lines[:-1]) + "\n")


def main() -> int:
  root = Path(__file__).resolve().parents[2]
  generator = SystemMapGenerator(root)
  generator.generate()
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
