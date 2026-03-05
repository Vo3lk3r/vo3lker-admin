from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

from agent_event_loop import AgentEventLoop
from agent_lifecycle import AgentLifecycle
from agent_loader import AgentLoader
from agent_messaging import AgentMessaging
from context_manager import ContextManager
from resource_manager import ResourceManager
from runtime_monitor import RuntimeMonitor
from state_manager import StateManager
from tool_execution_layer import ToolExecutionLayer


class AgentRuntime:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    self.monitor = RuntimeMonitor(self.root / "01_CORE" / "agent_runtime" / "runtime.log")
    self.loader = AgentLoader(self.root)
    self.lifecycle = AgentLifecycle()
    self.event_loop = AgentEventLoop()
    self.tools = ToolExecutionLayer()
    self.context = ContextManager()
    self.messaging = AgentMessaging()
    self.resources = ResourceManager()
    self.state = StateManager()

  def load_agents(self) -> list[dict[str, Any]]:
    rows = self.loader.load_agents()
    loaded = self.lifecycle.load_agents(rows)
    for row in loaded:
      self.state.set_state(f"agent:{row.agent_id}", row.status)
    self.monitor.monitor_execution("load_agents", {"count": len(loaded)})
    return [asdict(x) for x in loaded]

  def manage_lifecycle(self, agent_id: str, action: str) -> dict[str, Any]:
    row = self.lifecycle.manage_lifecycle(agent_id, action)
    self.state.set_state(f"agent:{agent_id}", row.status)
    self.monitor.monitor_execution("lifecycle", {"agent_id": agent_id, "action": action, "status": row.status})
    return asdict(row)

  def register_agent_handler(self, agent_id: str, handler) -> None:
    self.event_loop.register_handler(agent_id, handler)

  def enqueue_agent_task(self, agent_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    row = self.event_loop.enqueue(agent_id, payload)
    self.monitor.monitor_execution("task_enqueued", {"agent_id": agent_id, "task_id": row.task_id})
    return asdict(row)

  def execute_agent_event_loop(self, limit: int = 50) -> list[dict[str, Any]]:
    results = self.event_loop.execute_agent_event_loop(limit=limit)
    for row in results:
      self.monitor.monitor_execution("task_result", row)
    self.state.set_state("event_loop", "running", {"processed": len(results)})
    return results

  def run_tools(self, tool_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    result = self.tools.run_tools(tool_name, payload)
    self.monitor.monitor_execution("tool_executed", {"tool_name": tool_name})
    return result

  def manage_context(self, agent_id: str, updates: dict[str, Any]) -> dict[str, Any]:
    row = self.context.manage_context(agent_id, updates)
    return asdict(row)

  def enable_agent_messaging(self, sender_id: str, recipient_id: str, topic: str, payload: dict[str, Any]) -> dict[str, Any]:
    row = self.messaging.enable_agent_messaging(sender_id, recipient_id, topic, payload)
    self.monitor.monitor_execution("message_sent", {"message_id": row.message_id})
    return asdict(row)

  def control_resources(self, owner_id: str, cpu: int, memory_mb: int) -> dict[str, Any]:
    ok, reason = self.resources.control_resources(owner_id, cpu, memory_mb)
    self.monitor.monitor_execution("resource_control", {"owner_id": owner_id, "ok": ok, "reason": reason})
    return {"ok": ok, "reason": reason}

  def track_runtime_state(self) -> dict[str, Any]:
    snap = self.state.snapshot()
    usage = asdict(self.resources.usage())
    return {"state": snap, "resources": usage}

  def monitor_execution(self, event: str, payload: dict[str, Any]) -> None:
    self.monitor.monitor_execution(event, payload)

  def shutdown(self) -> None:
    self.tools.shutdown()
    self.state.set_state("runtime", "stopped")
    self.monitor.monitor_execution("runtime_shutdown", {})


def _demo_handler(task_id: str, payload: dict[str, Any]) -> dict[str, Any]:
  return {"task_id": task_id, "ok": True, "payload": payload}


def main() -> int:
  root = Path(__file__).resolve().parents[2]
  runtime = AgentRuntime(root)
  loaded = runtime.load_agents()
  if loaded:
    aid = loaded[0]["agent_id"]
  else:
    aid = "agent-demo"
    runtime.lifecycle.load_agents([{"agent_id": aid, "name": "demo", "role": "worker", "capabilities": []}])
  runtime.register_agent_handler(aid, _demo_handler)
  runtime.enqueue_agent_task(aid, {"input": "hello"})
  print(runtime.execute_agent_event_loop(limit=5))
  runtime.shutdown()
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
