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
REALITY_DIR = CORE_DIR / "reality_engine"
WORLD_DIR = CORE_DIR / "world_model"
BRAIN_DIR = CORE_DIR / "brain"
TRUST_FILE = CORE_DIR / "trust" / "trust.json"
QUEUE_FILE = CORE_DIR / "queue" / "queue.json"
LOGS_DIR = CORE_DIR / "monitoring" / "logs"

GOALS_FILE = REALITY_DIR / "goals.json"
PROJECT_STATE_FILE = REALITY_DIR / "project_state.json"
BUSINESS_GRAPH_FILE = REALITY_DIR / "business_graph.json"
FINANCE_FILE = REALITY_DIR / "finance.json"
STRATEGY_FILE = REALITY_DIR / "strategy.json"
PRIORITIES_FILE = REALITY_DIR / "priorities.json"
DECISION_FEED_FILE = REALITY_DIR / "decision_feed.json"
STATE_FILE = REALITY_DIR / "state.json"

REALITY_LOG = LOGS_DIR / "reality_engine.log"
STRATEGY_LOG = LOGS_DIR / "strategy.log"
FINANCE_LOG = LOGS_DIR / "finance.log"

if str(REALITY_DIR) not in sys.path:
    sys.path.insert(0, str(REALITY_DIR))

from priorities import PriorityEngine  # noqa: E402
from strategy_engine import StrategyEngine  # noqa: E402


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


def _seed_defaults() -> None:
    defaults: dict[Path, Any] = {
        GOALS_FILE: {
            "primary_goal": "autonomous income system",
            "monthly_target": 10000,
            "projects": ["vo3lk3r_ai_os", "youtube_automation", "pdf_products"],
            "owner": "volker",
            "currency": "EUR",
            "updated_at": "",
        },
        PROJECT_STATE_FILE: {"projects": [], "updated_at": ""},
        BUSINESS_GRAPH_FILE: {"streams": [], "platforms": [], "products": [], "updated_at": ""},
        FINANCE_FILE: {"revenue": 0.0, "costs": 0.0, "profit": 0.0, "growth": 0.0, "target": 10000.0, "currency": "EUR", "updated_at": ""},
        STRATEGY_FILE: {"generated_at": "", "findings": [], "recommendations": []},
        PRIORITIES_FILE: {"generated_at": "", "priorities": []},
        DECISION_FEED_FILE: {"generated_at": "", "targets": ["Meta Governor", "System Brain", "Autopilot Engine"], "decisions": []},
        STATE_FILE: {"active": False, "loop_count": 0, "updated_at": "", "errors": 0},
    }
    for path, payload in defaults.items():
        if not _ensure_under_root(path).exists():
            _write_json_atomic(path, payload)
    for log_path in [REALITY_LOG, STRATEGY_LOG, FINANCE_LOG]:
        _ensure_under_root(log_path).parent.mkdir(parents=True, exist_ok=True)
        _ensure_under_root(log_path).touch(exist_ok=True)


def _system_state() -> dict[str, Any]:
    queue = _read_json(QUEUE_FILE, [])
    trust = _read_json(TRUST_FILE, {})
    world_state = _read_json(WORLD_DIR / "world_state.json", {})
    brain_status = _read_json(BRAIN_DIR / "status.json", {})
    return {
        "queue_size": len(queue) if isinstance(queue, list) else 0,
        "trust_score": float(trust.get("trust_score", 0.0)) if isinstance(trust, dict) else 0.0,
        "world_generated_at": str(world_state.get("generated_at", "")) if isinstance(world_state, dict) else "",
        "brain_loop_count": int(brain_status.get("loop_count", 0)) if isinstance(brain_status, dict) else 0,
    }


def run_loop(sleep_seconds: int, max_loops: int | None = None) -> None:
    _seed_defaults()
    strategy_engine = StrategyEngine()
    priority_engine = PriorityEngine()
    loop_count = 0
    errors = 0
    _append_log(REALITY_LOG, "reality_engine_start active=true")

    while True:
        loop_count += 1
        try:
            goals = _read_json(GOALS_FILE, {})
            projects = _read_json(PROJECT_STATE_FILE, {})
            business = _read_json(BUSINESS_GRAPH_FILE, {})
            finance = _read_json(FINANCE_FILE, {})
            system_state = _system_state()

            finance["profit"] = float(finance.get("revenue", 0.0)) - float(finance.get("costs", 0.0))
            target = float(finance.get("target", goals.get("monthly_target", 0.0)))
            if target > 0:
                finance["growth"] = round((float(finance["revenue"]) / target) - 1.0, 4)
            else:
                finance["growth"] = 0.0
            finance["updated_at"] = _now()
            _write_json_atomic(FINANCE_FILE, finance)

            strategy = strategy_engine.generate(goals, projects, business, finance, system_state)
            ranked = priority_engine.rank(strategy.get("recommendations", []))

            priorities_payload = {"generated_at": _now(), "priorities": ranked}
            decisions_payload = {
                "generated_at": _now(),
                "targets": ["Meta Governor", "System Brain", "Autopilot Engine"],
                "decisions": ranked,
            }
            state_payload = {
                "active": True,
                "loop_count": loop_count,
                "updated_at": _now(),
                "errors": errors,
                "system_state": system_state,
            }

            _write_json_atomic(STRATEGY_FILE, strategy)
            _write_json_atomic(PRIORITIES_FILE, priorities_payload)
            _write_json_atomic(DECISION_FEED_FILE, decisions_payload)
            _write_json_atomic(STATE_FILE, state_payload)

            _append_log(STRATEGY_LOG, f"strategy_updated findings={len(strategy.get('findings', []))} recommendations={len(strategy.get('recommendations', []))}")
            _append_log(FINANCE_LOG, f"finance_updated revenue={finance.get('revenue', 0.0)} costs={finance.get('costs', 0.0)} profit={finance.get('profit', 0.0)}")
            _append_log(REALITY_LOG, f"reality_cycle_ok loop={loop_count} priorities={len(ranked)}")
        except Exception as exc:
            errors += 1
            _append_log(REALITY_LOG, f"reality_cycle_error loop={loop_count} errors={errors} message={str(exc)}")

        if max_loops is not None and loop_count >= max_loops:
            break
        time.sleep(sleep_seconds)

    _write_json_atomic(
        STATE_FILE,
        {
            "active": False,
            "loop_count": loop_count,
            "updated_at": _now(),
            "errors": errors,
        },
    )
    _append_log(REALITY_LOG, f"reality_engine_stop active=false loops={loop_count} errors={errors}")


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R REALITY ENGINE XOmega9")
    parser.add_argument("--sleep-seconds", type=int, default=60, help="Reality engine cycle interval in seconds.")
    parser.add_argument("--max-loops", type=int, default=None, help="Optional loop cap for smoke checks.")
    args = parser.parse_args()
    if args.sleep_seconds < 1:
        raise SystemExit("--sleep-seconds must be >= 1")

    try:
        run_loop(sleep_seconds=args.sleep_seconds, max_loops=args.max_loops)
    except KeyboardInterrupt:
        _append_log(REALITY_LOG, "reality_engine_interrupt keyboard_interrupt=true")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
