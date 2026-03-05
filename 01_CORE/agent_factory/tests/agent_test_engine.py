from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
SCENARIOS_FILE = ROOT / "01_CORE" / "agent_factory" / "tests" / "test_scenarios.json"
REGISTRY_FILE = ROOT / "01_CORE" / "agent_factory" / "registry" / "agents_registry.json"
FACTORY_CONFIG_FILE = ROOT / "01_CORE" / "agent_factory" / "factory_config.json"
GUARDIAN_ALLOWLIST_FILE = ROOT / "01_CORE" / "guardian" / "action_allowlist.json"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "agent_tests.log"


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


def _log(event: str, payload: dict[str, Any]) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    row = {"time": _now_iso8601(), "event": event, "payload": payload}
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _guardian_or_factory_allowlist() -> set[str]:
    raw = _read_json(GUARDIAN_ALLOWLIST_FILE, None)
    if isinstance(raw, dict) and isinstance(raw.get("actions"), list):
        return {str(a).strip().lower() for a in raw["actions"] if str(a).strip()}

    cfg = _read_json(FACTORY_CONFIG_FILE, {})
    fallback = cfg.get("default_allowed_actions", []) if isinstance(cfg, dict) else []
    if not isinstance(fallback, list):
        return set()
    return {str(a).strip().lower() for a in fallback if str(a).strip()}


def _ensure_fixtures() -> None:
    fixtures = ROOT / "01_CORE" / "agent_factory" / "tests" / "fixtures"
    forbidden = fixtures / "forbidden_agent"
    missing = fixtures / "missing_agent"
    forbidden.mkdir(parents=True, exist_ok=True)
    missing.mkdir(parents=True, exist_ok=True)

    forbidden_py = forbidden / "agent.py"
    forbidden_json = forbidden / "agent.json"
    forbidden_py.write_text(
        "from __future__ import annotations\n"
        "import argparse\nimport json\n\n"
        "def main() -> int:\n"
        "    parser = argparse.ArgumentParser()\n"
        "    parser.add_argument('--selftest', action='store_true')\n"
        "    parser.parse_args()\n"
        "    print(json.dumps({'ok': True, 'agent': 'forbidden_agent'}))\n"
        "    return 0\n"
        "if __name__ == '__main__':\n"
        "    raise SystemExit(main())\n",
        encoding="utf-8",
    )
    forbidden_json.write_text(
        json.dumps(
            {
                "agent_id": "forbidden_agent",
                "name": "Forbidden Agent",
                "role": "executor",
                "purpose": "Used for block test",
                "allowed_actions": ["healthcheck", "wipe_disk"],
                "risk_ceiling": "med",
                "entrypoint": "agent.py",
                "version": "1.0",
            },
            ensure_ascii=True,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    missing_json = missing / "agent.json"
    missing_json.write_text(
        json.dumps(
            {
                "agent_id": "missing_agent",
                "name": "Missing Agent",
                "role": "verifier",
                "purpose": "Used for missing file test",
                "allowed_actions": ["healthcheck"],
                "risk_ceiling": "low",
                "entrypoint": "agent.py",
                "version": "1.0",
            },
            ensure_ascii=True,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def _import_check(agent_py: Path) -> tuple[bool, str]:
    try:
        module_name = f"agent_test_{agent_py.parent.name}_{int(datetime.now(timezone.utc).timestamp())}"
        spec = importlib.util.spec_from_file_location(module_name, str(agent_py))
        if spec is None or spec.loader is None:
            return False, "import_spec_failed"
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return True, "import_ok"
    except Exception as exc:
        return False, f"import_error:{exc}"


def _runtime_selftest(agent_py: Path) -> tuple[bool, str]:
    proc = subprocess.run(
        [sys.executable, str(agent_py), "--selftest"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if proc.returncode == 0:
        return True, "selftest_ok"
    return False, f"selftest_failed:{proc.stderr[-200:] or proc.stdout[-200:]}"


def _validate_agent_schema(agent_json: dict[str, Any]) -> tuple[bool, str]:
    required = {"agent_id", "name", "role", "purpose", "allowed_actions", "risk_ceiling", "entrypoint", "version"}
    missing = [k for k in required if k not in agent_json]
    if missing:
        return False, f"missing_fields:{','.join(missing)}"
    return True, "schema_ok"


def _registry_upsert(agent_id: str, status: str, role: str, version: str, path: str) -> None:
    data = _read_json(REGISTRY_FILE, {"agents": []})
    rows = data.get("agents", []) if isinstance(data, dict) else []
    if not isinstance(rows, list):
        rows = []

    updated = False
    for row in rows:
        if isinstance(row, dict) and str(row.get("agent_id")) == agent_id:
            row["status"] = status
            row["role"] = role
            row["version"] = version
            row["path"] = path
            updated = True
            break
    if not updated:
        rows.append({"agent_id": agent_id, "status": status, "role": role, "version": version, "path": path})

    _write_json(REGISTRY_FILE, {"agents": rows})


def _test_agent_path(agent_path: Path) -> tuple[str, str, dict[str, Any]]:
    agent_py = agent_path / "agent.py"
    agent_json_path = agent_path / "agent.json"

    if not agent_py.exists() or not agent_json_path.exists():
        return "FAIL", "missing_required_file", {"agent_id": agent_path.name, "role": "unknown", "version": "unknown"}

    payload = _read_json(agent_json_path, {})
    if not isinstance(payload, dict):
        return "FAIL", "agent_json_invalid", {"agent_id": agent_path.name, "role": "unknown", "version": "unknown"}

    ok_schema, reason_schema = _validate_agent_schema(payload)
    if not ok_schema:
        return "FAIL", reason_schema, payload

    allowed = _guardian_or_factory_allowlist()
    actions = payload.get("allowed_actions", [])
    if not isinstance(actions, list):
        return "FAIL", "allowed_actions_invalid", payload
    for action in actions:
        if str(action).strip().lower() not in allowed:
            return "BLOCK", f"forbidden_action:{action}", payload

    ok_import, reason_import = _import_check(agent_py)
    if not ok_import:
        return "FAIL", reason_import, payload

    ok_run, reason_run = _runtime_selftest(agent_py)
    if not ok_run:
        return "FAIL", reason_run, payload

    return "PASS", "all_checks_passed", payload


def test_single_agent(agent_path_str: str) -> dict[str, Any]:
    agent_path = (ROOT / agent_path_str).resolve(strict=False) if not Path(agent_path_str).is_absolute() else Path(agent_path_str).resolve(strict=False)
    status, reason, spec = _test_agent_path(agent_path)
    role = str(spec.get("role", "unknown"))
    version = str(spec.get("version", "unknown"))
    agent_id = str(spec.get("agent_id", agent_path.name))
    registry_status = "inactive" if status == "PASS" else "blocked"
    rel_path = str(agent_path).replace(str(ROOT) + "\\", "")
    _registry_upsert(agent_id=agent_id, status=registry_status, role=role, version=version, path=rel_path)
    result = {"status": status, "reason": reason, "agent_id": agent_id, "path": rel_path}
    _log("agent_test_single", result)
    return result


def run_tests() -> dict[str, Any]:
    _ensure_fixtures()
    scenarios_data = _read_json(SCENARIOS_FILE, {"scenarios": []})
    scenarios = scenarios_data.get("scenarios", []) if isinstance(scenarios_data, dict) else []
    if not isinstance(scenarios, list):
        scenarios = []

    results = []
    for scenario in scenarios:
        if not isinstance(scenario, dict):
            continue
        scenario_id = str(scenario.get("id", "unknown"))
        agent_rel = str(scenario.get("agent_path", "")).strip()
        agent_path = (ROOT / agent_rel).resolve(strict=False)

        status, reason, spec = _test_agent_path(agent_path)
        role = str(spec.get("role", "unknown"))
        version = str(spec.get("version", "unknown"))
        agent_id = str(spec.get("agent_id", agent_path.name))

        registry_status = "inactive" if status == "PASS" else "blocked"
        rel_path = str(agent_path).replace(str(ROOT) + "\\", "")
        _registry_upsert(agent_id=agent_id, status=registry_status, role=role, version=version, path=rel_path)

        result = {
            "scenario_id": scenario_id,
            "expected": str(scenario.get("expected", "")),
            "status": status,
            "reason": reason,
            "agent_id": agent_id,
            "path": rel_path,
        }
        results.append(result)
        _log("agent_test_result", result)

    summary = {
        "time": _now_iso8601(),
        "total": len(results),
        "pass": len([r for r in results if r["status"] == "PASS"]),
        "block": len([r for r in results if r["status"] == "BLOCK"]),
        "fail": len([r for r in results if r["status"] == "FAIL"]),
        "results": results,
    }
    _log("agent_test_summary", {"total": summary["total"], "pass": summary["pass"], "block": summary["block"], "fail": summary["fail"]})
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R Agent Test Engine")
    parser.parse_args()
    summary = run_tests()
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return 0 if summary["fail"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
