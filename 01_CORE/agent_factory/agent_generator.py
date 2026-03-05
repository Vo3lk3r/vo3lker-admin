from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
CONFIG_FILE = ROOT / "01_CORE" / "agent_factory" / "factory_config.json"
TEMPLATES_DIR = ROOT / "01_CORE" / "agent_factory" / "templates"
AGENTS_ROOT = ROOT / "01_CORE" / "agents"
LOG_FILE = ROOT / "01_CORE" / "agent_factory" / "logs" / "agent_factory.log"
GUARDIAN_ALLOWLIST_FILE = ROOT / "01_CORE" / "guardian" / "action_allowlist.json"

try:
    from guardian.guardian_engine import validate_action, validate_path, record_violation
    GUARDIAN_AVAILABLE = True
except Exception:  # pragma: no cover
    GUARDIAN_AVAILABLE = False

    def validate_action(action: str, params: dict[str, Any] | None, approval_token: str) -> dict[str, Any]:
        return {"allowed": True, "reason": "guardian_unavailable"}

    def validate_path(path: str) -> dict[str, Any]:
        return {"allowed": True, "reason": "guardian_unavailable"}

    def record_violation(event: dict[str, Any]) -> None:
        _ = event


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def _append_log(event: str, payload: dict[str, Any]) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    row = {"time": _now_iso8601(), "event": event, "payload": payload}
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _guardian_allowlist() -> set[str]:
    raw = _read_json(GUARDIAN_ALLOWLIST_FILE, {"actions": []})
    actions = raw.get("actions", []) if isinstance(raw, dict) else []
    if not isinstance(actions, list):
        return set()
    return {str(a).strip().lower() for a in actions if str(a).strip()}


def _validate_template(template: dict[str, Any]) -> None:
    required = {"agent_id", "name", "role", "purpose", "allowed_actions", "risk_ceiling", "entrypoint", "version"}
    missing = [k for k in required if k not in template]
    if missing:
        raise ValueError(f"Template missing required fields: {missing}")

    role = str(template["role"]).lower()
    if role not in {"planner", "executor", "verifier", "repair"}:
        raise ValueError(f"Invalid role: {role}")

    risk = str(template["risk_ceiling"]).lower()
    if risk not in {"low", "med"}:
        raise ValueError(f"Invalid risk_ceiling: {risk}")

    actions = template["allowed_actions"]
    if not isinstance(actions, list) or not actions:
        raise ValueError("allowed_actions must be a non-empty list")

    allowed = _guardian_allowlist()
    for action in actions:
        action_name = str(action).strip().lower()
        if action_name not in allowed:
            raise ValueError(f"Template action not in Guardian allowlist: {action_name}")


def _guard_path(path: Path) -> None:
    if not GUARDIAN_AVAILABLE:
        return
    result = validate_path(str(path))
    if not result.get("allowed", False):
        event = {"decision": "block", "reason": result.get("reason", "path_blocked"), "path": str(path), "source": "agent_factory"}
        record_violation(event)
        _append_log("generator_blocked", event)
        raise PermissionError(f"Guardian blocked path: {result.get('reason', 'path_blocked')}")


def _guard_action(action: str, path: Path) -> None:
    if not GUARDIAN_AVAILABLE:
        return
    result = validate_action(
        action=action,
        params={"path": str(path), "network": False, "destructive": False, "write_mb": 0},
        approval_token="",
    )
    if not result.get("allowed", False):
        event = {"decision": "block", "reason": result.get("reason", "action_blocked"), "action": action, "path": str(path), "source": "agent_factory"}
        record_violation(event)
        _append_log("generator_blocked", event)
        raise PermissionError(f"Guardian blocked action: {result.get('reason', 'action_blocked')}")


def _render_agent_py(spec: dict[str, Any]) -> str:
    allowed_actions = [str(a).strip().lower() for a in spec.get("allowed_actions", [])]
    payload = ", ".join([f'"{a}"' for a in allowed_actions])
    return (
        "from __future__ import annotations\n\n"
        "import argparse\n"
        "import json\n"
        "import os\n"
        "import sys\n"
        "import time\n"
        "from datetime import datetime, timezone\n"
        "from pathlib import Path\n\n"
        "ROOT = Path(__file__).resolve().parents[3]\n"
        "CORE_DIR = ROOT / \"01_CORE\"\n"
        "if str(CORE_DIR) not in sys.path:\n"
        "    sys.path.insert(0, str(CORE_DIR))\n\n"
        "from agent_factory.security.agent_sandbox_enforcer import safe_write, write_text\n"
        "from agent_factory.security.rate_limiter import can_run, mark_run\n"
        "from agent_factory.telemetry.agent_activity import log_event\n\n"
        "WRITE_ROOTS = [p for p in os.environ.get(\"VO3LKR_AGENT_WRITE_ROOTS\", \"\").split(\";\") if p]\n\n"
        f'AGENT_ID = "{spec["agent_id"]}"\n'
        f'AGENT_NAME = "{spec["name"]}"\n'
        f'ROLE = "{spec["role"]}"\n'
        f"ALLOWED_ACTIONS = [{payload}]\n\n"
        "def now_iso8601() -> str:\n"
        "    return datetime.now(timezone.utc).isoformat()\n\n"
        "def _write_action_artifact(action_name: str) -> dict:\n"
        "    file_name = f\"{action_name}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.json\"\n"
        "    payload = {\n"
        "        \"agent_id\": AGENT_ID,\n"
        "        \"name\": AGENT_NAME,\n"
        "        \"role\": ROLE,\n"
        "        \"action\": action_name,\n"
        "        \"time\": now_iso8601(),\n"
        "        \"write_roots\": WRITE_ROOTS,\n"
        "    }\n"
        "    return write_text(AGENT_ID, file_name, json.dumps(payload, ensure_ascii=True, indent=2) + \"\\n\")\n\n"
        "def run(action: str) -> dict:\n"
        "    limit = can_run(AGENT_ID)\n"
        "    if not bool(limit.get(\"allowed\", False)):\n"
        "        wait_seconds = int(limit.get(\"wait_seconds\", 0))\n"
        "        log_event(AGENT_ID, \"warn\", \"rate_limited\", {\"wait_seconds\": wait_seconds})\n"
        "        if wait_seconds > 0:\n"
        "            time.sleep(wait_seconds)\n"
        "    mark_run(AGENT_ID)\n"
        "    log_event(AGENT_ID, \"info\", \"task_step\", {\"step\": \"run_start\", \"action\": str(action)})\n"
        "    action_name = str(action).strip().lower()\n"
        "    if action_name not in ALLOWED_ACTIONS:\n"
        "        log_event(AGENT_ID, \"warn\", \"action_not_allowed\", {\"action\": action_name})\n"
        '        return {"ok": False, "agent_id": AGENT_ID, "reason": "action_not_allowed", "action": action_name}\n'
        "    log_event(AGENT_ID, \"info\", \"task_step\", {\"step\": \"write_artifact\", \"action\": action_name})\n"
        "    write_result = _write_action_artifact(action_name)\n"
        "    result = {\n"
        "        \"ok\": bool(write_result.get(\"ok\", False)),\n"
        "        \"agent_id\": AGENT_ID,\n"
        "        \"name\": AGENT_NAME,\n"
        "        \"role\": ROLE,\n"
        "        \"action\": action_name,\n"
        "        \"time\": now_iso8601(),\n"
        "        \"write\": write_result,\n"
        "    }\n"
        "    if not result[\"ok\"]:\n"
        "        result[\"reason\"] = \"sandbox_write_blocked\"\n"
        "        log_event(AGENT_ID, \"error\", \"task_error\", {\"action\": action_name, \"reason\": result[\"reason\"]})\n"
        "    else:\n"
        "        log_event(AGENT_ID, \"info\", \"task_step\", {\"step\": \"run_complete\", \"action\": action_name})\n"
        "    return result\n\n"
        "def selftest() -> dict:\n"
        "    log_event(AGENT_ID, \"info\", \"selftest\", {\"step\": \"start\"})\n"
        "    allowed = write_text(AGENT_ID, \"selftest_allowed.txt\", \"sandbox allowed\\n\")\n"
        "    forbidden_target = ROOT / \"01_SYSTEM\" / \"agent_forbidden_test.txt\"\n"
        "    blocked = safe_write(AGENT_ID, str(forbidden_target), \"sandbox forbidden\\n\")\n"
        "    ok = bool(allowed.get(\"ok\", False)) and (not bool(blocked.get(\"ok\", False)))\n"
        "    log_event(AGENT_ID, \"info\" if ok else \"error\", \"selftest\", {\"step\": \"complete\", \"ok\": ok})\n"
        "    return {\n"
        "        \"ok\": ok,\n"
        "        \"agent_id\": AGENT_ID,\n"
        "        \"allowed_write\": allowed,\n"
        "        \"forbidden_write\": blocked,\n"
        "    }\n\n"
        "def main() -> int:\n"
        "    parser = argparse.ArgumentParser(description=f\"{AGENT_NAME} runtime\")\n"
        "    parser.add_argument(\"--selftest\", action=\"store_true\", help=\"Run smoke self-test\")\n"
        "    parser.add_argument(\"--action\", default=\"healthcheck\", help=\"Action to run\")\n"
        "    args = parser.parse_args()\n"
        "    log_event(AGENT_ID, \"info\", \"start\", {\"selftest\": bool(args.selftest), \"action\": str(args.action)})\n"
        "    if args.selftest:\n"
        "        result = selftest()\n"
        "        print(json.dumps(result, ensure_ascii=True, indent=2))\n"
        "        return 0 if bool(result.get(\"ok\", False)) else 1\n"
        "    try:\n"
        "        result = run(args.action)\n"
        "    except Exception as exc:\n"
        "        log_event(AGENT_ID, \"error\", \"error\", {\"message\": str(exc)[:200]})\n"
        "        result = {\"ok\": False, \"agent_id\": AGENT_ID, \"reason\": \"unhandled_exception\"}\n"
        "    print(json.dumps(result, ensure_ascii=True, indent=2))\n"
        "    return 0 if bool(result.get(\"ok\", False)) else 1\n\n"
        "if __name__ == \"__main__\":\n"
        "    raise SystemExit(main())\n"
    )


def generate_from_template(template_name: str) -> dict[str, Any]:
    cfg = _read_json(CONFIG_FILE, {})
    templates_dir = ROOT / Path(str(cfg.get("templates_dir", "01_CORE/agent_factory/templates")))
    agents_root = ROOT / Path(str(cfg.get("agents_root", "01_CORE/agents")))

    template_path = (templates_dir / template_name).resolve(strict=False)
    if not template_path.exists():
        raise FileNotFoundError(f"Template not found: {template_name}")

    _guard_path(template_path)
    template = _read_json(template_path, {})
    if not isinstance(template, dict):
        raise ValueError("Template must be a JSON object")
    _validate_template(template)

    agent_id = str(template["agent_id"]).strip()
    agent_dir = (agents_root / agent_id).resolve(strict=False)
    agent_py = agent_dir / "agent.py"
    agent_json = agent_dir / "agent.json"

    _guard_path(agent_dir)
    _guard_action("backup", agent_dir)

    agent_dir.mkdir(parents=True, exist_ok=True)
    agent_spec = dict(template)
    agent_spec["generated_at"] = _now_iso8601()
    agent_spec["entrypoint"] = str(Path(template.get("entrypoint", "agent.py")).name)

    agent_py.write_text(_render_agent_py(agent_spec), encoding="utf-8")
    _write_json(agent_json, agent_spec)

    result = {
        "ok": True,
        "template": template_name,
        "agent_id": agent_id,
        "agent_dir": str(agent_dir),
        "files": [str(agent_py), str(agent_json)],
        "guardian_integrated": GUARDIAN_AVAILABLE,
    }
    _append_log("agent_generated", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R Agent Generator")
    parser.add_argument("--template", required=True, help="Template filename, e.g. planner_agent.json")
    args = parser.parse_args()

    result = generate_from_template(args.template)
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
