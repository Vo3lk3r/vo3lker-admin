from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
AGENT_FACTORY_DIR = ROOT / "01_CORE" / "agent_factory"
AGENT_TESTS_DIR = ROOT / "01_CORE" / "agent_tests"
REGISTRY_DIR = ROOT / "01_CORE" / "agent_registry"
AGENTS_DIR = ROOT / "01_CORE" / "agents"

REGISTRY_FILE = REGISTRY_DIR / "registry.json"
STATUS_FILE = REGISTRY_DIR / "status.json"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "agent_deploy.log"

if str(AGENT_FACTORY_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_FACTORY_DIR))
if str(AGENT_TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_TESTS_DIR))

from agent_generator import AgentGenerator  # noqa: E402
from agent_test_engine import AgentTestEngine  # noqa: E402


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
    safe = _ensure_under_root(LOG_FILE)
    safe.parent.mkdir(parents=True, exist_ok=True)
    with safe.open("a", encoding="utf-8") as fh:
        fh.write(f"{_now()} {message}\n")


class DeployAgentService:
    """Validates, registers and starts generated agents."""

    def __init__(self) -> None:
        self.generator = AgentGenerator()
        self.tests = AgentTestEngine()

    def deploy(self, specification: dict[str, Any]) -> dict[str, Any]:
        generated = self.generator.generate(specification)
        config_path = Path(generated["config_path"])
        runtime_path = Path(generated["runtime_path"])

        test_result = self.tests.run(config_path=config_path, runtime_path=runtime_path)
        if not bool(test_result.get("ok", False)):
            _append_log(f"agent_deploy_blocked name={generated.get('agent_name', 'unknown')} reason=tests_failed")
            return {"ok": False, "stage": "tests", "generated": generated, "tests": test_result}

        register_result = self._register_agent(str(generated["agent_name"]))
        start_result = self._start_agent(runtime_path=runtime_path, agent_name=str(generated["agent_name"]))
        ok = bool(register_result.get("ok")) and bool(start_result.get("ok"))

        result = {
            "ok": ok,
            "stage": "deployed" if ok else "deployment_failed",
            "generated": generated,
            "tests": test_result,
            "registry": register_result,
            "start": start_result,
            "deployed_at": _now(),
        }
        _append_log(f"agent_deploy_result name={generated.get('agent_name', 'unknown')} ok={ok}")
        return result

    def _register_agent(self, agent_name: str) -> dict[str, Any]:
        reg = _read_json(REGISTRY_FILE, {"agents": []})
        if not isinstance(reg, dict):
            reg = {"agents": []}
        agents = reg.get("agents", [])
        if not isinstance(agents, list):
            agents = []
        if agent_name not in agents:
            agents.append(agent_name)
        reg["agents"] = sorted(set(str(a) for a in agents))
        _write_json(REGISTRY_FILE, reg)

        status = _read_json(STATUS_FILE, {"status": {}, "updated_at": ""})
        if not isinstance(status, dict):
            status = {"status": {}, "updated_at": ""}
        state_map = status.get("status", {})
        if not isinstance(state_map, dict):
            state_map = {}
        state_map[agent_name] = {"state": "registered", "updated_at": _now(), "last_exit_code": None}
        status["status"] = state_map
        status["updated_at"] = _now()
        _write_json(STATUS_FILE, status)
        return {"ok": True, "agent_name": agent_name}

    def _start_agent(self, runtime_path: Path, agent_name: str) -> dict[str, Any]:
        runtime_path = _ensure_under_root(runtime_path)
        if not runtime_path.exists():
            self._update_status(agent_name, "failed", 127)
            return {"ok": False, "error": "runtime_missing"}
        try:
            proc = subprocess.run(
                ["python", str(runtime_path)],
                cwd=str(AGENTS_DIR),
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            if proc.returncode == 0:
                self._update_status(agent_name, "running", 0)
            else:
                self._update_status(agent_name, "failed", proc.returncode)
            return {
                "ok": proc.returncode == 0,
                "exit_code": proc.returncode,
                "stdout": proc.stdout[-2000:],
                "stderr": proc.stderr[-2000:],
            }
        except Exception as exc:
            self._update_status(agent_name, "failed", -1)
            return {"ok": False, "error": str(exc)}

    def _update_status(self, agent_name: str, state: str, exit_code: int | None) -> None:
        status = _read_json(STATUS_FILE, {"status": {}, "updated_at": ""})
        if not isinstance(status, dict):
            status = {"status": {}, "updated_at": ""}
        state_map = status.get("status", {})
        if not isinstance(state_map, dict):
            state_map = {}
        state_map[agent_name] = {"state": state, "updated_at": _now(), "last_exit_code": exit_code}
        status["status"] = state_map
        status["updated_at"] = _now()
        _write_json(STATUS_FILE, status)
