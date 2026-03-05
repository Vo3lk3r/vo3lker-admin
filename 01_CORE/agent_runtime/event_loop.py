from __future__ import annotations

import json
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agent_communication import AgentCommunication
from agent_manager import AgentManager
from memory_engine import MemoryEngine
from task_scheduler import TaskScheduler
from tool_executor import ToolExecutor

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class AgentRuntimeEventLoop:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.manager = AgentManager(self.root)
        self.scheduler = TaskScheduler(self.root)
        self.memory = MemoryEngine(self.root)
        self.executor = ToolExecutor(self.root)
        self.comms = AgentCommunication(self.root)

        self.runtime_dir = self.root / "01_CORE" / "agent_runtime"
        self.log_file = self.runtime_dir / "runtime_logs" / "agent_runtime.log"
        self._stop_event = threading.Event()

    def _log(self, event: str, payload: dict[str, Any]) -> None:
        row = {"timestamp": _now(), "event": event, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def observe(self) -> dict[str, Any]:
        agents = self.manager.monitor_agents()
        queue = self.scheduler.snapshot()
        return {
            "agents_total": len(agents),
            "agents_running": len([a for a in agents if a.get("status") == "running"]),
            "tasks_queued": len([t for t in queue if t.get("status") == "queued"]),
            "tasks_assigned": len([t for t in queue if t.get("status") == "assigned"]),
        }

    def reason(self, observation: dict[str, Any]) -> dict[str, Any]:
        action = "idle"
        if int(observation.get("tasks_queued", 0)) > 0 and int(observation.get("agents_running", 0)) > 0:
            action = "dispatch_task"
        return {"decision": action, "observation": observation}

    def act(self, plan: dict[str, Any]) -> dict[str, Any]:
        if plan.get("decision") != "dispatch_task":
            return {"status": "idle"}

        running_agents = [a.get("agent_id", "") for a in self.manager.list_agents() if a.get("status") == "running"]
        running_agents = [x for x in running_agents if x]
        task = self.scheduler.assign_next(running_agents)
        if not task:
            return {"status": "no_task_or_agent"}

        agent_id = str(task.get("assigned_agent", ""))
        task_id = str(task.get("task_id", ""))
        payload = task.get("payload", {}) if isinstance(task.get("payload"), dict) else {}
        tool = str(payload.get("tool", "search"))
        args = payload.get("args", {}) if isinstance(payload.get("args"), dict) else {}

        result = self.executor.execute(agent_id, tool, args, session_id=f"{agent_id}:runtime")
        self.memory.append_short_term(agent_id, {"task_id": task_id, "tool": tool, "result": result})
        self.memory.upsert_long_term(agent_id, "last_task_result", result)
        self.memory.add_vector_memory(agent_id, f"task={task_id} tool={tool} status={result.get('status', 'unknown')}")

        if result.get("ok"):
            self.scheduler.mark_done(task_id)
            self.manager.heartbeat(agent_id)
            return {"status": "done", "task_id": task_id, "agent_id": agent_id, "result": result}

        self.scheduler.mark_failed(task_id, str(result.get("reason", "unknown_error")))
        self.comms.send("runtime", agent_id, {"type": "task_failed", "task_id": task_id, "reason": result.get("reason", "")})
        return {"status": "failed", "task_id": task_id, "agent_id": agent_id, "result": result}

    def run_once(self) -> dict[str, Any]:
        observation = self.observe()
        plan = self.reason(observation)
        outcome = self.act(plan)
        self._log("event_loop_tick", {"observation": observation, "plan": plan, "outcome": outcome})
        return {"observation": observation, "plan": plan, "outcome": outcome}

    def run_forever(self, interval_seconds: float = 1.0) -> None:
        self._stop_event.clear()
        while not self._stop_event.is_set():
            self.run_once()
            time.sleep(max(0.1, float(interval_seconds)))

    def stop(self) -> None:
        self._stop_event.set()
