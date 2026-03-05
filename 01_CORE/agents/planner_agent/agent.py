from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CORE_DIR = ROOT / "01_CORE"
if str(CORE_DIR) not in sys.path:
    sys.path.insert(0, str(CORE_DIR))

from agent_factory.security.agent_sandbox_enforcer import safe_write, write_text
from agent_factory.security.rate_limiter import can_run, mark_run
from agent_factory.telemetry.agent_activity import log_event

WRITE_ROOTS = [p for p in os.environ.get("VO3LKR_AGENT_WRITE_ROOTS", "").split(";") if p]

AGENT_ID = "planner_agent"
AGENT_NAME = "Planner Agent"
ROLE = "planner"
ALLOWED_ACTIONS = ["healthcheck", "backup", "system_scan", "trust_report"]


def now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _write_action_artifact(action_name: str) -> dict:
    file_name = f"{action_name}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.json"
    payload = {
        "agent_id": AGENT_ID,
        "name": AGENT_NAME,
        "role": ROLE,
        "action": action_name,
        "time": now_iso8601(),
        "write_roots": WRITE_ROOTS,
    }
    return write_text(AGENT_ID, file_name, json.dumps(payload, ensure_ascii=True, indent=2) + "\n")


def run(action: str) -> dict:
    limit = can_run(AGENT_ID)
    if not bool(limit.get("allowed", False)):
        wait_seconds = int(limit.get("wait_seconds", 0))
        log_event(AGENT_ID, "warn", "rate_limited", {"wait_seconds": wait_seconds})
        if wait_seconds > 0:
            time.sleep(wait_seconds)
    mark_run(AGENT_ID)
    log_event(AGENT_ID, "info", "task_step", {"step": "run_start", "action": str(action)})
    action_name = str(action).strip().lower()
    if action_name not in ALLOWED_ACTIONS:
        log_event(AGENT_ID, "warn", "action_not_allowed", {"action": action_name})
        return {"ok": False, "agent_id": AGENT_ID, "reason": "action_not_allowed", "action": action_name}
    log_event(AGENT_ID, "info", "task_step", {"step": "write_artifact", "action": action_name})
    write_result = _write_action_artifact(action_name)
    result = {
        "ok": bool(write_result.get("ok", False)),
        "agent_id": AGENT_ID,
        "name": AGENT_NAME,
        "role": ROLE,
        "action": action_name,
        "time": now_iso8601(),
        "write": write_result,
    }
    if not result["ok"]:
        result["reason"] = "sandbox_write_blocked"
        log_event(AGENT_ID, "error", "task_error", {"action": action_name, "reason": result["reason"]})
    else:
        log_event(AGENT_ID, "info", "task_step", {"step": "run_complete", "action": action_name})
    return result


def selftest() -> dict:
    log_event(AGENT_ID, "info", "selftest", {"step": "start"})
    allowed = write_text(AGENT_ID, "selftest_allowed.txt", "sandbox allowed\n")
    forbidden_target = ROOT / "01_SYSTEM" / "agent_forbidden_test.txt"
    blocked = safe_write(AGENT_ID, str(forbidden_target), "sandbox forbidden\n")
    ok = bool(allowed.get("ok", False)) and (not bool(blocked.get("ok", False)))
    log_event(AGENT_ID, "info" if ok else "error", "selftest", {"step": "complete", "ok": ok})
    return {
        "ok": ok,
        "agent_id": AGENT_ID,
        "allowed_write": allowed,
        "forbidden_write": blocked,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=f"{AGENT_NAME} runtime")
    parser.add_argument("--selftest", action="store_true", help="Run smoke self-test")
    parser.add_argument("--action", default="healthcheck", help="Action to run")
    args = parser.parse_args()
    log_event(AGENT_ID, "info", "start", {"selftest": bool(args.selftest), "action": str(args.action)})
    if args.selftest:
        result = selftest()
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0 if bool(result.get("ok", False)) else 1
    try:
        result = run(args.action)
    except Exception as exc:
        log_event(AGENT_ID, "error", "error", {"message": str(exc)[:200]})
        result = {"ok": False, "agent_id": AGENT_ID, "reason": "unhandled_exception"}
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0 if bool(result.get("ok", False)) else 1


if __name__ == "__main__":
    raise SystemExit(main())
