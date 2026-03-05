from __future__ import annotations

import argparse
import datetime as dt
import json
import socket
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
CORE_DIR = ROOT / "01_CORE"
BRAIN_DIR = CORE_DIR / "brain"
KNOWLEDGE_GRAPH_FILE = CORE_DIR / "knowledge_graph" / "system_graph.json"
SYSTEM_MAP_FILE = CORE_DIR / "system_map" / "system_map.json"
QUEUE_FILE = CORE_DIR / "queue" / "queue.json"
MEMORY_DIR = CORE_DIR / "memory"
CONTEXT_DIR = CORE_DIR / "context"
MONITORING_LOG_DIR = CORE_DIR / "monitoring" / "logs"
PORT_FILE = MONITORING_LOG_DIR / "port.txt"

STATUS_FILE = BRAIN_DIR / "status.json"
DECISIONS_FILE = BRAIN_DIR / "decisions.json"
AGENT_MESSAGES_FILE = BRAIN_DIR / "agent_messages.json"

SYSTEM_EVENTS_FILE = MEMORY_DIR / "system_events.json"
DECISION_HISTORY_FILE = MEMORY_DIR / "decision_history.json"
TASK_HISTORY_FILE = MEMORY_DIR / "task_history.json"

BRAIN_LOG = MONITORING_LOG_DIR / "brain.log"
DECISIONS_LOG = MONITORING_LOG_DIR / "decisions.log"
MEMORY_LOG = MONITORING_LOG_DIR / "memory.log"
GRAPH_LOG = MONITORING_LOG_DIR / "graph.log"

for import_path in [
    CORE_DIR / "reasoning",
    CORE_DIR / "decisions",
    CORE_DIR / "context",
]:
    if str(import_path) not in sys.path:
        sys.path.insert(0, str(import_path))

from context_manager import ContextManager  # noqa: E402
from decision_engine import DecisionEngine  # noqa: E402
from reasoning_engine import ReasoningEngine  # noqa: E402


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def _ensure_under_root(path: Path) -> Path:
    resolved = path.resolve()
    if resolved != ROOT and ROOT not in resolved.parents:
        raise RuntimeError(f"Path outside sandbox root is not allowed: {resolved}")
    return resolved


def _append_log(path: Path, message: str) -> None:
    safe = _ensure_under_root(path)
    safe.parent.mkdir(parents=True, exist_ok=True)
    with safe.open("a", encoding="utf-8") as fh:
        fh.write(f"{_now()} {message}\n")


def _read_json(path: Path, default: Any) -> Any:
    safe = _ensure_under_root(path)
    try:
        return json.loads(safe.read_text(encoding="utf-8"))
    except Exception:
        return default


def _write_json_atomic(path: Path, value: Any) -> None:
    safe = _ensure_under_root(path)
    safe.parent.mkdir(parents=True, exist_ok=True)
    temp = safe.with_suffix(safe.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=True, indent=2), encoding="utf-8")
    temp.replace(safe)


def _seed_files() -> None:
    _write_json_atomic_if_missing(
        KNOWLEDGE_GRAPH_FILE,
        {
            "nodes": [],
            "edges": [],
            "relationships": [],
        },
    )
    _write_json_atomic_if_missing(SYSTEM_EVENTS_FILE, [])
    _write_json_atomic_if_missing(DECISION_HISTORY_FILE, [])
    _write_json_atomic_if_missing(TASK_HISTORY_FILE, [])
    _write_json_atomic_if_missing(DECISIONS_FILE, {"generated_at": _now(), "decisions": []})
    _write_json_atomic_if_missing(
        STATUS_FILE,
        {
            "active": False,
            "loop_count": 0,
            "last_run_at": "",
            "dashboard_online": False,
            "errors": 0,
        },
    )
    _write_json_atomic_if_missing(AGENT_MESSAGES_FILE, {"generated_at": _now(), "messages": []})

    for log_path in [BRAIN_LOG, DECISIONS_LOG, MEMORY_LOG, GRAPH_LOG]:
        _ensure_under_root(log_path).parent.mkdir(parents=True, exist_ok=True)
        _ensure_under_root(log_path).touch(exist_ok=True)


def _write_json_atomic_if_missing(path: Path, value: Any) -> None:
    safe = _ensure_under_root(path)
    if safe.exists():
        return
    _write_json_atomic(safe, value)


def _dashboard_online() -> bool:
    port_raw = PORT_FILE.read_text(encoding="utf-8").strip() if PORT_FILE.exists() else "8787"
    port = int(port_raw) if port_raw.isdigit() else 8787
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.6)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def _build_agent_messages(decisions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    recipients = {
        "planner_agent": "Planner Agent",
        "executor_agent": "Executor Agent",
        "verifier_agent": "Verifier Agent",
        "repair_agent": "Repair Agent",
        "architect_agent": "Architect Agent",
    }
    messages: list[dict[str, Any]] = []
    for decision in decisions:
        recipient_id = str(decision.get("selected_runner", "planner_agent"))
        messages.append(
            {
                "id": f"msg_{int(time.time() * 1000)}_{len(messages)}",
                "recipient": recipient_id,
                "recipient_name": recipients.get(recipient_id, recipient_id),
                "type": "task_decision",
                "payload": decision,
                "created_at": _now(),
            }
        )
    return messages


def _load_memory() -> dict[str, Any]:
    return {
        "system_events": _read_json(SYSTEM_EVENTS_FILE, []),
        "decision_history": _read_json(DECISION_HISTORY_FILE, []),
        "task_history": _read_json(TASK_HISTORY_FILE, []),
    }


def _append_memory(path: Path, row: dict[str, Any], limit: int = 5000) -> None:
    data = _read_json(path, [])
    if not isinstance(data, list):
        data = []
    data.append(row)
    if len(data) > limit:
        data = data[-limit:]
    _write_json_atomic(path, data)


def run_loop(sleep_seconds: int, max_loops: int | None = None) -> None:
    _seed_files()
    _append_log(BRAIN_LOG, "brain_start active=true")
    reasoning_engine = ReasoningEngine()
    decision_engine = DecisionEngine()
    context_manager = ContextManager(path=CONTEXT_DIR / "context_state.json")
    errors = 0
    loop_count = 0

    while True:
        loop_count += 1
        cycle_started_at = _now()
        try:
            graph = _read_json(KNOWLEDGE_GRAPH_FILE, {"nodes": [], "edges": [], "relationships": []})
            if not isinstance(graph, dict):
                graph = {"nodes": [], "edges": [], "relationships": []}
            _append_log(
                GRAPH_LOG,
                f"graph_loaded nodes={len(graph.get('nodes', []))} edges={len(graph.get('edges', []))}",
            )

            system_map = _read_json(SYSTEM_MAP_FILE, {})
            if not isinstance(system_map, dict):
                system_map = {}

            queue = _read_json(QUEUE_FILE, [])
            if not isinstance(queue, list):
                queue = []

            memory = _load_memory()
            context = context_manager.load()
            context["active_tasks"] = [q.get("id") for q in queue if isinstance(q, dict) and q.get("status") == "queued"]
            context_manager.save(context)

            reasoning = reasoning_engine.analyze(system_map=system_map, queue=queue, memory=memory)
            dashboard_online = _dashboard_online()
            decisions = decision_engine.generate(reasoning_output=reasoning, dashboard_online=dashboard_online)
            messages = _build_agent_messages(decisions)

            decisions_payload = {
                "generated_at": _now(),
                "dashboard_online": dashboard_online,
                "reasoning": reasoning,
                "decisions": decisions,
                "agent_messages_count": len(messages),
            }
            _write_json_atomic(DECISIONS_FILE, decisions_payload)
            _write_json_atomic(AGENT_MESSAGES_FILE, {"generated_at": _now(), "messages": messages})

            _append_memory(
                DECISION_HISTORY_FILE,
                {
                    "created_at": _now(),
                    "decisions_count": len(decisions),
                    "top_decision": decisions[0]["task"] if decisions else "",
                    "dashboard_online": dashboard_online,
                },
            )
            _append_memory(
                SYSTEM_EVENTS_FILE,
                {
                    "created_at": _now(),
                    "event": "brain_cycle_completed",
                    "queue_size": len(queue),
                    "decisions_count": len(decisions),
                },
            )

            _append_log(DECISIONS_LOG, f"decisions_generated count={len(decisions)}")
            _append_log(MEMORY_LOG, "memory_updated files=system_events,decision_history")

            status = {
                "active": True,
                "loop_count": loop_count,
                "last_run_at": cycle_started_at,
                "dashboard_online": dashboard_online,
                "queue_size": len(queue),
                "decisions_count": len(decisions),
                "errors": errors,
                "sleep_seconds": sleep_seconds,
                "root": str(ROOT),
            }
            _write_json_atomic(STATUS_FILE, status)

        except Exception as exc:
            errors += 1
            _append_log(BRAIN_LOG, f"brain_cycle_error errors={errors} message={str(exc)}")
            _append_memory(
                SYSTEM_EVENTS_FILE,
                {
                    "created_at": _now(),
                    "event": "brain_cycle_error",
                    "error": str(exc),
                    "errors": errors,
                },
            )

        if max_loops is not None and loop_count >= max_loops:
            break

        time.sleep(sleep_seconds)

    _write_json_atomic(
        STATUS_FILE,
        {
            "active": False,
            "loop_count": loop_count,
            "last_run_at": _now(),
            "errors": errors,
            "sleep_seconds": sleep_seconds,
            "root": str(ROOT),
        },
    )
    _append_log(BRAIN_LOG, "brain_stop active=false")


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R SYSTEM BRAIN XOmega7")
    parser.add_argument("--sleep-seconds", type=int, default=5, help="Brain cycle sleep interval in seconds.")
    parser.add_argument("--max-loops", type=int, default=None, help="Optional loop cap for smoke checks.")
    args = parser.parse_args()

    if args.sleep_seconds < 1:
        raise SystemExit("--sleep-seconds must be >= 1")

    try:
        run_loop(sleep_seconds=args.sleep_seconds, max_loops=args.max_loops)
    except KeyboardInterrupt:
        _append_log(BRAIN_LOG, "brain_interrupt keyboard_interrupt=true")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
