from __future__ import annotations

import datetime as dt
import json
import logging
import subprocess
import urllib.request
from pathlib import Path
from typing import Any

APPROVAL_TOKEN = "APPROVE_DESTRUCTIVE_STEP"
ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
CORE_DIR = ROOT / "01_CORE"
REPAIR_DIR = CORE_DIR / "repair"
LOG_FILE = CORE_DIR / "monitoring" / "logs" / "repair.log"
PORT_FILE = CORE_DIR / "monitoring" / "logs" / "port.txt"
QUEUE_WORKER_LOG = CORE_DIR / "monitoring" / "logs" / "queue.log"

QUEUE_FILE = CORE_DIR / "queue" / "queue.json"
RUNNERS_FILE = CORE_DIR / "runners" / "runners.json"
TRUST_FILE = CORE_DIR / "trust" / "trust.json"
AGENTS_FILE = CORE_DIR / "agents" / "agents.json"

START_DASHBOARD_SCRIPT = CORE_DIR / "monitoring" / "scripts" / "start_dashboard.ps1"
STOP_DASHBOARD_SCRIPT = CORE_DIR / "monitoring" / "scripts" / "stop_dashboard.ps1"
QUEUE_WORKER_SCRIPT = CORE_DIR / "monitoring" / "scripts" / "queue_worker.ps1"
RUN_LATEST_SAFE_SCRIPT = CORE_DIR / "vo3lkr_runner_pack_BC_telemetry_trust_v1" / "scripts" / "run_latest_safe.ps1"


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def _resolve_under_root(path: Path) -> Path:
    resolved = path.resolve()
    if resolved != ROOT and ROOT not in resolved.parents:
        raise RuntimeError(f"Path outside root blocked: {resolved}")
    return resolved


class SelfRepairEngine:
    def __init__(self) -> None:
        REPAIR_DIR.mkdir(parents=True, exist_ok=True)
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

        self.logger = logging.getLogger("self_repair_engine")
        if not self.logger.handlers:
            self.logger.setLevel(logging.INFO)
            handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
            handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
            self.logger.addHandler(handler)

    def _read_json(self, path: Path, default: Any) -> Any:
        try:
            _resolve_under_root(path)
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return default

    def _write_json(self, path: Path, payload: Any) -> None:
        _resolve_under_root(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")

    def _run_ps(self, script: Path, args: list[str] | None = None) -> dict[str, Any]:
        resolved = _resolve_under_root(script)
        if not resolved.exists():
            return {"ok": False, "exit_code": 127, "stderr": f"missing_script:{resolved}", "stdout": ""}
        cmd = ["pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(resolved)] + (args or [])
        proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, timeout=300, check=False)
        return {"ok": proc.returncode == 0, "exit_code": proc.returncode, "stdout": proc.stdout[-2000:], "stderr": proc.stderr[-2000:]}

    def _dashboard_running(self) -> bool:
        if not PORT_FILE.exists():
            return False
        try:
            port_raw = PORT_FILE.read_text(encoding="utf-8").strip()
            port = int(port_raw)
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status", timeout=2) as response:
                return int(response.status) == 200
        except Exception:
            return False

    def _queue_worker_alive(self) -> bool:
        if not QUEUE_WORKER_LOG.exists():
            return False
        try:
            modified = dt.datetime.fromtimestamp(QUEUE_WORKER_LOG.stat().st_mtime, tz=dt.timezone.utc).astimezone()
            age_seconds = (dt.datetime.now(dt.timezone.utc).astimezone() - modified).total_seconds()
            return age_seconds <= 20 * 60
        except Exception:
            return False

    def _runner_alive(self) -> bool:
        rows = self._read_json(RUNNERS_FILE, [])
        if not isinstance(rows, list) or not rows:
            return False
        for row in rows:
            if not isinstance(row, dict):
                continue
            if not row.get("id"):
                continue
            if str(row.get("state") or "").lower() in {"running", "idle"}:
                return True
        return False

    def _missing_files(self) -> list[str]:
        required = [QUEUE_FILE, RUNNERS_FILE, TRUST_FILE, AGENTS_FILE]
        return [str(p) for p in required if not p.exists()]

    def _broken_scripts(self) -> list[str]:
        required = [START_DASHBOARD_SCRIPT, STOP_DASHBOARD_SCRIPT, QUEUE_WORKER_SCRIPT]
        broken: list[str] = []
        for script in required:
            if not script.exists():
                broken.append(str(script))
                continue
            if script.stat().st_size == 0:
                broken.append(str(script))
        return broken

    def _recreate_defaults(self) -> list[str]:
        repairs: list[str] = []
        if not QUEUE_FILE.exists():
            self._write_json(QUEUE_FILE, [])
            repairs.append("recreated_queue")
        if not RUNNERS_FILE.exists():
            self._write_json(
                RUNNERS_FILE,
                [
                    {"id": "codex_runner", "state": "idle", "last_update": _now(), "last_result": "repair_seed"},
                    {"id": "automation_runner", "state": "idle", "last_update": _now(), "last_result": "repair_seed"},
                ],
            )
            repairs.append("recreated_runners")
        if not TRUST_FILE.exists():
            self._write_json(
                TRUST_FILE,
                {"trust_score": 1.0, "successful_runs": 0, "failed_runs": 0, "repairs": 0, "policy_violations": 0, "last_update": _now()},
            )
            repairs.append("recreated_trust")
        if not AGENTS_FILE.exists():
            self._write_json(AGENTS_FILE, [{"id": "meta_governor", "role": "planner_guard_orchestrator", "state": "ready"}])
            repairs.append("recreated_agents")
        return repairs

    def _rollback_failed_patch(self) -> dict[str, Any]:
        patchsets_dir = CORE_DIR / "patchsets"
        if not patchsets_dir.exists():
            return {"ok": False, "reason": "patchsets_missing"}
        candidates = sorted([p for p in patchsets_dir.iterdir() if p.is_dir()], key=lambda p: p.stat().st_mtime, reverse=True)
        for candidate in candidates:
            rollback = candidate / "rollback.ps1"
            if rollback.exists():
                result = self._run_ps(rollback)
                return {"ok": bool(result["ok"]), "patchset": candidate.name, "result": result}
        return {"ok": False, "reason": "no_rollback_script_found"}

    def run_repair(self, approval_token: str = "") -> dict[str, Any]:
        issues: list[str] = []
        actions: list[dict[str, Any]] = []

        if not self._dashboard_running():
            issues.append("dashboard_not_running")
            _ = self._run_ps(STOP_DASHBOARD_SCRIPT)
            start_result = self._run_ps(START_DASHBOARD_SCRIPT)
            actions.append({"action": "restart_dashboard", "result": start_result})

        if not self._runner_alive():
            issues.append("runner_not_alive")
            result = self._run_ps(RUN_LATEST_SAFE_SCRIPT)
            actions.append({"action": "restart_runner", "result": result})

        if not self._queue_worker_alive():
            issues.append("queue_worker_not_alive")
            result = self._run_ps(QUEUE_WORKER_SCRIPT)
            actions.append({"action": "restart_queue_worker", "result": result})

        missing = self._missing_files()
        if missing:
            issues.append("missing_files")
            repairs = self._recreate_defaults()
            actions.append({"action": "recreate_missing_files", "missing": missing, "repairs": repairs})

        broken_scripts = self._broken_scripts()
        if broken_scripts:
            issues.append("broken_scripts")
            if approval_token == APPROVAL_TOKEN:
                rollback = self._rollback_failed_patch()
                actions.append({"action": "rollback_failed_patch", "result": rollback})
            else:
                actions.append({"action": "rollback_failed_patch_skipped", "reason": "missing_approval_token"})

        repaired_count = 0
        for action in actions:
            result = action.get("result")
            if isinstance(result, dict) and bool(result.get("ok", False)):
                repaired_count += 1
            if action.get("action") == "recreate_missing_files":
                repaired_count += len(action.get("repairs", []))

        summary = {
            "time": _now(),
            "issues_found": issues,
            "actions": actions,
            "repairs_performed": repaired_count,
            "ok": len(issues) == 0 or repaired_count > 0,
        }
        self.logger.info("repair_cycle issues=%s repairs=%s", len(issues), repaired_count)
        return summary


def main() -> None:
    engine = SelfRepairEngine()
    result = engine.run_repair()
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
