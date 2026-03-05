from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
CORE_DIR = ROOT / "01_CORE"
WORLD_DIR = CORE_DIR / "world_model"
LOGS_DIR = CORE_DIR / "monitoring" / "logs"

WORLD_GRAPH_FILE = WORLD_DIR / "world_graph.json"
SYSTEM_GRAPH_FILE = WORLD_DIR / "system_graph.json"
PROJECT_GRAPH_FILE = WORLD_DIR / "project_graph.json"
BUSINESS_GRAPH_FILE = WORLD_DIR / "business_graph.json"
ONTOLOGY_FILE = WORLD_DIR / "ontology.json"
WORLD_MEMORY_FILE = WORLD_DIR / "world_memory.json"
WORLD_STATE_FILE = WORLD_DIR / "world_state.json"
WORLD_INSIGHTS_FILE = WORLD_DIR / "world_insights.json"
WORLD_DECISIONS_FEED_FILE = WORLD_DIR / "world_decisions_feed.json"

WORLD_MODEL_LOG = LOGS_DIR / "world_model.log"
WORLD_GRAPH_LOG = LOGS_DIR / "world_graph.log"
REASONING_LOG = LOGS_DIR / "reasoning.log"

if str(WORLD_DIR) not in sys.path:
    sys.path.insert(0, str(WORLD_DIR))

from world_reasoning import WorldReasoning  # noqa: E402
from world_state_engine import WorldStateEngine  # noqa: E402


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def _ensure_under_root(path: Path) -> Path:
    resolved = path.resolve()
    if resolved != ROOT and ROOT not in resolved.parents:
        raise RuntimeError(f"Path outside sandbox root is not allowed: {resolved}")
    return resolved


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


def _append_log(path: Path, message: str) -> None:
    safe = _ensure_under_root(path)
    safe.parent.mkdir(parents=True, exist_ok=True)
    with safe.open("a", encoding="utf-8") as fh:
        fh.write(f"{_now()} {message}\n")


def _seed_files() -> None:
    defaults: dict[Path, Any] = {
        WORLD_GRAPH_FILE: {"nodes": [], "edges": [], "properties": {"version": "xo8", "status": "active"}},
        SYSTEM_GRAPH_FILE: {"modules": [], "agents": [], "runners": [], "apis": []},
        PROJECT_GRAPH_FILE: {"projects": []},
        BUSINESS_GRAPH_FILE: {"revenue_streams": [], "products": [], "platforms": [], "customers": {}},
        ONTOLOGY_FILE: {"entity_types": [], "relationships": []},
        WORLD_MEMORY_FILE: {"system_history": [], "project_history": [], "financial_events": []},
        WORLD_STATE_FILE: {"generated_at": "", "system": {}, "projects": {}, "business": {}},
        WORLD_INSIGHTS_FILE: {"generated_at": "", "findings": [], "improvements": [], "decisions_feed": []},
        WORLD_DECISIONS_FEED_FILE: {"generated_at": "", "targets": ["Meta Governor", "System Brain", "Autopilot Engine"], "decisions": []},
    }
    for path, payload in defaults.items():
        if not _ensure_under_root(path).exists():
            _write_json_atomic(path, payload)
    for log_path in [WORLD_MODEL_LOG, WORLD_GRAPH_LOG, REASONING_LOG]:
        _ensure_under_root(log_path).parent.mkdir(parents=True, exist_ok=True)
        _ensure_under_root(log_path).touch(exist_ok=True)


def _append_history(memory: dict[str, Any], state: dict[str, Any], insights: dict[str, Any]) -> dict[str, Any]:
    updated = dict(memory) if isinstance(memory, dict) else {}
    system_history = updated.get("system_history", [])
    project_history = updated.get("project_history", [])
    financial_events = updated.get("financial_events", [])

    if not isinstance(system_history, list):
        system_history = []
    if not isinstance(project_history, list):
        project_history = []
    if not isinstance(financial_events, list):
        financial_events = []

    system_history.append(
        {
            "at": _now(),
            "queue_size": int(state.get("system", {}).get("queue_size", 0)),
            "trust_score": float(state.get("system", {}).get("trust_score", 0.0)),
            "findings_count": len(insights.get("findings", [])),
        }
    )
    project_history.append(
        {
            "at": _now(),
            "project_count": int(state.get("projects", {}).get("project_count", 0)),
            "average_progress": float(state.get("projects", {}).get("average_progress", 0.0)),
        }
    )

    updated["system_history"] = system_history[-5000:]
    updated["project_history"] = project_history[-5000:]
    updated["financial_events"] = financial_events[-5000:]
    return updated


def run_loop(sleep_seconds: int, max_loops: int | None = None) -> None:
    _seed_files()
    state_engine = WorldStateEngine()
    reasoning = WorldReasoning()
    loop_count = 0
    errors = 0
    _append_log(WORLD_MODEL_LOG, "world_model_start active=true")

    while True:
        loop_count += 1
        try:
            state = state_engine.collect()
            insights = reasoning.analyze(state)
            memory = _read_json(WORLD_MEMORY_FILE, {"system_history": [], "project_history": [], "financial_events": []})
            updated_memory = _append_history(memory, state, insights)

            decisions = {
                "generated_at": _now(),
                "targets": ["Meta Governor", "System Brain", "Autopilot Engine"],
                "decisions": insights.get("decisions_feed", []),
            }

            _write_json_atomic(WORLD_STATE_FILE, state)
            _write_json_atomic(WORLD_INSIGHTS_FILE, insights)
            _write_json_atomic(WORLD_DECISIONS_FEED_FILE, decisions)
            _write_json_atomic(WORLD_MEMORY_FILE, updated_memory)

            world_graph = _read_json(WORLD_GRAPH_FILE, {"nodes": [], "edges": [], "properties": {}})
            nodes_count = len(world_graph.get("nodes", [])) if isinstance(world_graph, dict) else 0
            edges_count = len(world_graph.get("edges", [])) if isinstance(world_graph, dict) else 0
            _append_log(WORLD_GRAPH_LOG, f"world_graph_scanned nodes={nodes_count} edges={edges_count}")
            _append_log(
                REASONING_LOG,
                f"world_reasoning_completed findings={len(insights.get('findings', []))} decisions={len(insights.get('decisions_feed', []))}",
            )
            _append_log(
                WORLD_MODEL_LOG,
                f"world_model_cycle_ok loop={loop_count} queue_size={state.get('system', {}).get('queue_size', 0)}",
            )
        except Exception as exc:
            errors += 1
            _append_log(WORLD_MODEL_LOG, f"world_model_cycle_error loop={loop_count} errors={errors} message={str(exc)}")

        if max_loops is not None and loop_count >= max_loops:
            break
        time.sleep(sleep_seconds)

    _append_log(WORLD_MODEL_LOG, f"world_model_stop active=false loops={loop_count} errors={errors}")


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R WORLD MODEL XOmega8")
    parser.add_argument("--sleep-seconds", type=int, default=30, help="World model cycle interval in seconds.")
    parser.add_argument("--max-loops", type=int, default=None, help="Optional loop cap for smoke checks.")
    args = parser.parse_args()

    if args.sleep_seconds < 1:
        raise SystemExit("--sleep-seconds must be >= 1")

    try:
        run_loop(sleep_seconds=args.sleep_seconds, max_loops=args.max_loops)
    except KeyboardInterrupt:
        _append_log(WORLD_MODEL_LOG, "world_model_interrupt keyboard_interrupt=true")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
