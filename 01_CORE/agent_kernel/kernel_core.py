from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

try:
    from .agent_lifecycle import AgentLifecycle
    from .event_loop import AgentKernelEventLoop
    from .observability_engine import ObservabilityEngine
    from .root_config import ROOT
except ImportError:
    from agent_lifecycle import AgentLifecycle
    from event_loop import AgentKernelEventLoop
    from observability_engine import ObservabilityEngine
    from root_config import ROOT


class AgentKernel:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.lifecycle = AgentLifecycle(self.root)
        self.loop = AgentKernelEventLoop(self.root)
        self.obs = ObservabilityEngine(self.root)

    def create_agent(self, name: str, role: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        agent = self.lifecycle.create_agent(name, role, metadata)
        self.obs.log(agent["agent_id"], "create_agent", "", "ok", {"name": name, "role": role})
        return agent

    def start_agent(self, agent_id: str) -> dict[str, Any] | None:
        row = self.lifecycle.start_agent(agent_id)
        if row:
            self.obs.log(agent_id, "start_agent", "", "ok")
        return row

    def stop_agent(self, agent_id: str, reason: str = "manual_stop") -> dict[str, Any] | None:
        row = self.lifecycle.stop_agent(agent_id, reason)
        if row:
            self.obs.log(agent_id, "stop_agent", "", "ok", {"reason": reason})
        return row

    def restart_agent(self, agent_id: str) -> dict[str, Any] | None:
        row = self.lifecycle.restart_agent(agent_id)
        if row:
            self.obs.log(agent_id, "restart_agent", "", "ok")
        return row

    def run_cycle(self, agent_id: str, tool: str, args: dict[str, Any], approval_token: str = "") -> dict[str, Any]:
        return self.loop.run_once(agent_id, tool, args, approval_token=approval_token)

    def status(self) -> dict[str, Any]:
        return {
            "agents": self.lifecycle.list_agents(),
            "recent_logs": self.obs.recent(50),
        }

    def capabilities(self) -> dict[str, Any]:
        return self.loop.tools.capabilities()


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a minimal local agent-kernel smoke test or print capabilities.")
    parser.add_argument("--capabilities", action="store_true", help="Print kernel capability and gateway health report.")
    args = parser.parse_args()

    kernel = AgentKernel()
    if args.capabilities:
        print(json.dumps(kernel.capabilities(), ensure_ascii=True, indent=2))
        return 0

    agent = kernel.create_agent("kernel_default", "planner")
    kernel.start_agent(agent["agent_id"])
    result = kernel.run_cycle(agent["agent_id"], "read_file", {"path": "README.md"})
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
