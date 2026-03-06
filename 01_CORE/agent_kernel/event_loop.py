from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from .agent_lifecycle import AgentLifecycle
    from .memory_controller import MemoryController
    from .observability_engine import ObservabilityEngine
    from .tool_executor import ToolExecutor
except ImportError:
    from agent_lifecycle import AgentLifecycle
    from memory_controller import MemoryController
    from observability_engine import ObservabilityEngine
    from tool_executor import ToolExecutor

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


class AgentKernelEventLoop:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.lifecycle = AgentLifecycle(self.root)
        self.memory = MemoryController(self.root)
        self.tools = ToolExecutor(self.root)
        self.obs = ObservabilityEngine(self.root)

    def observe(self, agent_id: str) -> dict[str, Any]:
        agents = self.lifecycle.list_agents()
        agent = next((a for a in agents if a.get("agent_id") == agent_id), None)
        memory = self.memory.snapshot(agent_id)
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "agent": agent or {},
            "short_term_items": len(memory.get("short_term", [])),
            "long_term_items": len(memory.get("long_term", {})),
        }

    def reason(self, observation: dict[str, Any]) -> dict[str, Any]:
        agent = observation.get("agent", {}) if isinstance(observation, dict) else {}
        status = str(agent.get("status", "unknown")) if isinstance(agent, dict) else "unknown"
        decision = "act" if status == "running" else "idle"
        return {"decision": decision, "why": f"agent_status={status}"}

    def act(self, agent_id: str, decision: dict[str, Any], tool: str, args: dict[str, Any], approval_token: str = "") -> dict[str, Any]:
        if decision.get("decision") != "act":
            row = self.obs.log(agent_id, "idle", tool, "skipped", {"reason": decision.get("why", "")})
            return {"ok": True, "status": "idle", "log": row}

        result = self.tools.execute(agent_id, tool, args, approval_token=approval_token)
        status = "ok" if result.get("ok") else "failed"

        self.memory.remember_short(agent_id, {"tool": tool, "args": args, "result": result})
        self.memory.remember_long(agent_id, "last_result", result)
        self.memory.remember_vector(agent_id, f"tool={tool} status={status}", {"status": status})
        self.lifecycle.heartbeat(agent_id)

        row = self.obs.log(agent_id, "act", tool, status, {"result_status": result.get("status", "")})
        return {"ok": bool(result.get("ok")), "status": status, "result": result, "log": row}

    def run_once(self, agent_id: str, tool: str, args: dict[str, Any], approval_token: str = "") -> dict[str, Any]:
        observation = self.observe(agent_id)
        decision = self.reason(observation)
        action = self.act(agent_id, decision, tool, args, approval_token=approval_token)
        return {"observe": observation, "reason": decision, "act": action}
