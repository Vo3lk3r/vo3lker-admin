from __future__ import annotations

import datetime as dt
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
CONTROL_DIR = ROOT / "01_CORE" / "control_matrix"
AUTOMATION_CONTROL_FILE = CONTROL_DIR / "automation_control.json"
APPROVAL_TOKEN = "APPROVE_DESTRUCTIVE_STEP"


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def _ensure_under_root(path: Path) -> Path:
    resolved = path.resolve()
    if resolved != ROOT and ROOT not in resolved.parents:
        raise RuntimeError(f"Path outside sandbox root is not allowed: {resolved}")
    return resolved


def _read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(_ensure_under_root(path).read_text(encoding="utf-8"))
    except Exception:
        return default


def _write_json(path: Path, payload: Any) -> None:
    safe = _ensure_under_root(path)
    safe.parent.mkdir(parents=True, exist_ok=True)
    safe.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")


def _record_command(entry: dict[str, Any]) -> None:
    data = _read_json(AUTOMATION_CONTROL_FILE, {"allowed_modules": ["dashboard", "runner", "autopilot", "repair"], "last_commands": []})
    commands = data.get("last_commands", [])
    if not isinstance(commands, list):
        commands = []
    commands.append(entry)
    data["last_commands"] = commands[-200:]
    data["updated_at"] = _now()
    _write_json(AUTOMATION_CONTROL_FILE, data)


class CommandRouter:
    """Routes control commands to known local system scripts."""

    ALLOWED_MODULES = {"dashboard", "runner", "autopilot", "repair"}
    ACTIONS = {"start", "stop", "restart"}

    SCRIPT_MAP = {
        ("dashboard", "start"): ROOT / "01_CORE" / "monitoring" / "scripts" / "start_dashboard.ps1",
        ("dashboard", "stop"): ROOT / "01_CORE" / "monitoring" / "scripts" / "stop_dashboard.ps1",
    }

    def send(self, module: str, action: str, approval_token: str = "") -> dict[str, Any]:
        module = str(module).strip().lower()
        action = str(action).strip().lower()
        if module not in self.ALLOWED_MODULES:
            return {"ok": False, "error": "module_not_allowed", "module": module}
        if action not in self.ACTIONS:
            return {"ok": False, "error": "action_not_allowed", "action": action}

        destructive = action in {"stop", "restart"}
        if destructive and approval_token != APPROVAL_TOKEN:
            return {"ok": False, "error": "approval_token_required", "module": module, "action": action}

        script = self.SCRIPT_MAP.get((module, action))
        if script is None:
            result = {
                "ok": True,
                "module": module,
                "action": action,
                "mode": "virtual",
                "message": "Command accepted (no script mapping required).",
                "time": _now(),
            }
            _record_command(result)
            return result

        try:
            proc = subprocess.run(
                ["pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=180,
                check=False,
            )
            result = {
                "ok": proc.returncode == 0,
                "module": module,
                "action": action,
                "exit_code": proc.returncode,
                "stdout": proc.stdout[-2000:],
                "stderr": proc.stderr[-2000:],
                "time": _now(),
            }
            _record_command(result)
            return result
        except Exception as exc:
            result = {"ok": False, "module": module, "action": action, "error": str(exc), "time": _now()}
            _record_command(result)
            return result
