from __future__ import annotations

import json
import shutil
import socket
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
MCP_DIR = ROOT / "01_CORE" / "mcp"
REGISTRY_FILE = MCP_DIR / "mcp_registry.json"
LOG_DIR = MCP_DIR / "logs"
STATUS_FILE = LOG_DIR / "mcp_status.json"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ensure_under_root(path: Path) -> Path:
    resolved = path.resolve()
    if resolved != ROOT and ROOT not in resolved.parents:
        raise ValueError(f"Path outside sandbox root: {resolved}")
    return resolved


def _read_registry() -> dict[str, Any]:
    _ensure_under_root(REGISTRY_FILE)
    payload = json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Invalid registry JSON object")
    return payload


def _port_active(port: int, host: str = "127.0.0.1", timeout: float = 0.5) -> bool:
    try:
        with socket.create_connection((host, int(port)), timeout=timeout):
            return True
    except OSError:
        return False


def _process_running(pid_file: Path) -> bool:
    if not pid_file.exists():
        return False
    try:
        pid = int(pid_file.read_text(encoding="utf-8").strip())
    except Exception:
        return False

    try:
        result = subprocess.run(
            ["pwsh", "-NoProfile", "-Command", f"Get-Process -Id {pid} | Out-Null"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        return result.returncode == 0
    except Exception:
        return False


def _tool_response(command: list[str]) -> dict[str, Any]:
    if not command:
        return {"ok": False, "reason": "missing_command"}

    executable = command[0]
    if shutil.which(executable) is None:
        return {"ok": False, "reason": f"missing_executable:{executable}"}

    version_flags = ["--version", "-v", "version"]
    for flag in version_flags:
        try:
            probe_cmd = [executable, flag]
            proc = subprocess.run(
                probe_cmd,
                capture_output=True,
                text=True,
                timeout=4,
                check=False,
                cwd=str(ROOT),
            )
            if proc.returncode == 0:
                return {"ok": True, "reason": "version_probe_ok", "stdout": (proc.stdout or "").strip()[:160]}
        except Exception:
            continue

    return {"ok": False, "reason": "probe_failed"}


def run_healthcheck(write_status: bool = False) -> dict[str, Any]:
    payload = _read_registry()
    servers = payload.get("servers", [])
    if not isinstance(servers, list):
        servers = []

    LOG_DIR.mkdir(parents=True, exist_ok=True)

    results: list[dict[str, Any]] = []
    running_count = 0
    for row in servers:
        if not isinstance(row, dict):
            continue

        name = str(row.get("name", "unknown"))
        status = str(row.get("status", "disabled")).lower()
        port = int(row.get("port", 0) or 0)
        command = row.get("command", [])
        if not isinstance(command, list):
            command = []

        pid_file = LOG_DIR / f"{name}.pid"
        process_running = _process_running(pid_file)
        port_active = _port_active(port) if port > 0 else False
        tool_probe = _tool_response([str(x) for x in command])

        healthy = status == "enabled" and tool_probe.get("ok", False) and (process_running or port_active)
        if healthy:
            running_count += 1

        result_row = {
            "name": name,
            "category": str(row.get("category", "")),
            "status": status,
            "server_running": process_running,
            "port": port,
            "port_active": port_active,
            "tool_response": bool(tool_probe.get("ok", False)),
            "tool_response_reason": str(tool_probe.get("reason", "")),
            "healthy": bool(healthy),
            "network_required": bool(row.get("network_required", False)),
        }
        results.append(result_row)

    overall = {
        "generated_at": _now(),
        "root": str(ROOT),
        "total_servers": len(results),
        "healthy_servers": running_count,
        "servers": results,
    }

    if write_status:
        _ensure_under_root(STATUS_FILE)
        STATUS_FILE.write_text(json.dumps(overall, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    return overall


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="VO3LK3R MCP healthcheck")
    parser.add_argument("--write-status", action="store_true", help="Write JSON status file")
    args = parser.parse_args()

    status = run_healthcheck(write_status=args.write_status)
    print(json.dumps(status, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
