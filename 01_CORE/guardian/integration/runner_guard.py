from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from guardian.guardian_engine import audit_log, record_violation, validate_action, validate_path
from guardian.integration.evidence_builder import build_evidence_pack

ROOT = Path(__file__).resolve().parents[3]
LOG_FILE = ROOT / "01_CORE" / "guardian" / "logs" / "guardian.log"


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _append_log(event: dict[str, Any]) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event, ensure_ascii=True) + "\n")


def guard_check(source: str, action: str, params: dict[str, Any] | None = None, approval_token: str = "") -> dict[str, Any]:
    params = params or {}
    event = {
        "time": _now_iso8601(),
        "source": source,
        "action": action,
        "params": params,
    }

    path_value = params.get("path")
    if isinstance(path_value, str) and path_value.strip():
        path_result = validate_path(path_value)
        if not path_result.get("allowed", False):
            blocked_event = {
                **event,
                "decision": "block",
                "reason": path_result.get("reason", "path_blocked"),
            }
            record_violation(blocked_event)
            build_evidence_pack(blocked_event)
            return {"allowed": False, "reason": blocked_event["reason"], "exit_code": 1}

    action_result = validate_action(action, params, approval_token)
    if not action_result.get("allowed", False):
        blocked_event = {
            **event,
            "decision": "block",
            "reason": action_result.get("reason", "action_blocked"),
        }
        record_violation(blocked_event)
        build_evidence_pack(blocked_event)
        return {"allowed": False, "reason": blocked_event["reason"], "exit_code": 1}

    allow_event = {**event, "decision": "allow", "reason": "guardian_pass"}
    audit_log(allow_event)
    build_evidence_pack(allow_event)
    return {"allowed": True, "reason": "guardian_pass", "exit_code": 0}


def execute_guarded(
    source: str,
    action: str,
    params: dict[str, Any] | None,
    approval_token: str,
    executor: Callable[[], tuple[bool, str]],
) -> dict[str, Any]:
    check = guard_check(source=source, action=action, params=params, approval_token=approval_token)
    if not check["allowed"]:
        return {"ok": False, "exit_code": 1, "status": "blocked", "reason": check["reason"]}

    ok, message = executor()
    status = "done" if ok else "failed"
    result = {"ok": ok, "exit_code": 0 if ok else 2, "status": status, "result": message}
    _append_log({"time": _now_iso8601(), "kind": "runner_guard_execute", "payload": {"source": source, "action": action, **result}})
    return result


def _main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Guardian Runner Hook")
    parser.add_argument("--source", required=True)
    parser.add_argument("--action", required=True)
    parser.add_argument("--path", default="")
    parser.add_argument("--token", default="")
    parser.add_argument("--network", action="store_true")
    parser.add_argument("--destructive", action="store_true")
    parser.add_argument("--write-mb", type=float, default=0.0)
    parser.add_argument("--command", default="")
    args = parser.parse_args()

    params = {
        "path": args.path,
        "network": bool(args.network),
        "destructive": bool(args.destructive),
        "write_mb": float(args.write_mb),
        "command": args.command,
    }
    result = guard_check(source=args.source, action=args.action, params=params, approval_token=args.token)
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0 if result["allowed"] else 1


if __name__ == "__main__":
    raise SystemExit(_main())
