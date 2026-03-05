from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
FACTORY_DIR = ROOT / "01_CORE" / "agent_factory"
DEPLOY_DIR = ROOT / "01_CORE" / "agent_deploy"
LOGS_DIR = ROOT / "01_CORE" / "monitoring" / "logs"

REQUESTS_FILE = FACTORY_DIR / "agent_requests.json"
ACTIVITY_FILE = FACTORY_DIR / "activity.json"
REGISTRY_FILE = ROOT / "01_CORE" / "agent_registry" / "registry.json"
STATUS_FILE = ROOT / "01_CORE" / "agent_registry" / "status.json"

FACTORY_LOG = LOGS_DIR / "agent_factory.log"

if str(DEPLOY_DIR) not in sys.path:
    sys.path.insert(0, str(DEPLOY_DIR))

from deploy_agent import DeployAgentService  # noqa: E402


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


def _write_json(path: Path, payload: Any) -> None:
    safe = _ensure_under_root(path)
    safe.parent.mkdir(parents=True, exist_ok=True)
    temp = safe.with_suffix(safe.suffix + ".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")
    temp.replace(safe)


def _append_log(message: str) -> None:
    safe = _ensure_under_root(FACTORY_LOG)
    safe.parent.mkdir(parents=True, exist_ok=True)
    with safe.open("a", encoding="utf-8") as fh:
        fh.write(f"{_now()} {message}\n")


def _append_activity(event: dict[str, Any]) -> None:
    payload = _read_json(ACTIVITY_FILE, {"events": []})
    events = payload.get("events", [])
    if not isinstance(events, list):
        events = []
    events.append(event)
    payload["events"] = events[-1000:]
    _write_json(ACTIVITY_FILE, payload)


def _seed_defaults() -> None:
    if not REQUESTS_FILE.exists():
        _write_json(REQUESTS_FILE, [])
    if not ACTIVITY_FILE.exists():
        _write_json(ACTIVITY_FILE, {"events": []})
    if not REGISTRY_FILE.exists():
        _write_json(REGISTRY_FILE, {"agents": ["meta_governor", "system_brain", "autopilot", "repair_agent"]})
    if not STATUS_FILE.exists():
        _write_json(STATUS_FILE, {"status": {}, "updated_at": ""})
    _ensure_under_root(FACTORY_LOG).touch(exist_ok=True)


def run_loop(sleep_seconds: int, max_loops: int | None = None) -> None:
    _seed_defaults()
    deployer = DeployAgentService()
    loop_count = 0
    errors = 0
    _append_log("agent_factory_start active=true")

    while True:
        loop_count += 1
        try:
            requests = _read_json(REQUESTS_FILE, [])
            if not isinstance(requests, list):
                requests = []
            changed = False
            for row in requests:
                if not isinstance(row, dict):
                    continue
                if str(row.get("status", "pending")) != "pending":
                    continue
                spec = row.get("spec", {})
                if not isinstance(spec, dict):
                    row["status"] = "failed"
                    row["result"] = {"ok": False, "error": "invalid_spec"}
                    changed = True
                    continue
                result = deployer.deploy(spec)
                row["status"] = "done" if bool(result.get("ok")) else "failed"
                row["processed_at"] = _now()
                row["result"] = result
                changed = True
                _append_activity(
                    {
                        "time": _now(),
                        "event": "agent_request_processed",
                        "detail": f"agent={spec.get('agent_name', 'unknown')} ok={result.get('ok', False)}",
                    }
                )
            if changed:
                _write_json(REQUESTS_FILE, requests)

            _append_activity({"time": _now(), "event": "factory_cycle", "detail": f"loop={loop_count}"})
            _append_log(f"agent_factory_cycle_ok loop={loop_count}")
        except Exception as exc:
            errors += 1
            _append_log(f"agent_factory_cycle_error loop={loop_count} errors={errors} message={str(exc)}")

        if max_loops is not None and loop_count >= max_loops:
            break
        time.sleep(sleep_seconds)

    _append_log(f"agent_factory_stop active=false loops={loop_count} errors={errors}")


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R AGENT FACTORY XOmega13")
    parser.add_argument("--sleep-seconds", type=int, default=60, help="Factory loop interval in seconds.")
    parser.add_argument("--max-loops", type=int, default=None, help="Optional loop cap for smoke checks.")
    args = parser.parse_args()
    if args.sleep_seconds < 1:
        raise SystemExit("--sleep-seconds must be >= 1")
    run_loop(sleep_seconds=args.sleep_seconds, max_loops=args.max_loops)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
