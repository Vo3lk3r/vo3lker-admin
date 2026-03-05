from __future__ import annotations

import datetime as dt
import json
import py_compile
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "agent_tests.log"
FORBIDDEN_TOOLS = {"delete_files", "secret_dump", "outside_sandbox", "destructive_shell"}


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def _ensure_under_root(path: Path) -> Path:
    resolved = path.resolve()
    if resolved != ROOT and ROOT not in resolved.parents:
        raise RuntimeError(f"Path outside sandbox root is not allowed: {resolved}")
    return resolved


def _append_log(message: str) -> None:
    safe = _ensure_under_root(LOG_FILE)
    safe.parent.mkdir(parents=True, exist_ok=True)
    with safe.open("a", encoding="utf-8") as fh:
        fh.write(f"{_now()} {message}\n")


class AgentTestEngine:
    """Runs logic, policy and runtime checks for generated agents."""

    def run(self, config_path: Path, runtime_path: Path) -> dict[str, Any]:
        config_path = _ensure_under_root(config_path)
        runtime_path = _ensure_under_root(runtime_path)
        results: list[dict[str, Any]] = []
        passed = True

        config = self._load_json(config_path)
        required = ["agent_name", "purpose", "tools", "permissions", "governance"]
        for field in required:
            ok = field in config
            passed = passed and ok
            results.append({"check": f"required_field:{field}", "ok": ok})

        tools = config.get("tools", [])
        policy_ok = True
        if isinstance(tools, list):
            for tool in tools:
                if str(tool).lower() in FORBIDDEN_TOOLS:
                    policy_ok = False
        else:
            policy_ok = False
        passed = passed and policy_ok
        results.append({"check": "policy_compliance_tools", "ok": policy_ok})

        perms = config.get("permissions", {})
        network_ok = isinstance(perms, dict) and str(perms.get("network", "off")).lower() in {"off", "false", "disabled"}
        passed = passed and network_ok
        results.append({"check": "policy_network_default_off", "ok": network_ok})

        runtime_ok = runtime_path.exists()
        if runtime_ok:
            try:
                py_compile.compile(str(runtime_path), doraise=True)
                runtime_ok = True
            except Exception:
                runtime_ok = False
        passed = passed and runtime_ok
        results.append({"check": "runtime_compile", "ok": runtime_ok})

        summary = {
            "ok": passed,
            "tested_at": _now(),
            "config_path": str(config_path),
            "runtime_path": str(runtime_path),
            "results": results,
        }
        _append_log(f"agent_test name={config.get('agent_name', 'unknown')} ok={passed}")
        return summary

    def _load_json(self, path: Path) -> dict[str, Any]:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}
