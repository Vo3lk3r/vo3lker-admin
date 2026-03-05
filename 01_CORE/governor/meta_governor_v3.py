from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import logging
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
CORE_DIR = ROOT / "01_CORE"
GOVERNOR_DIR = CORE_DIR / "governor"
QUEUE_FILE = CORE_DIR / "queue" / "queue.json"
RUNNERS_FILE = CORE_DIR / "runners" / "runners.json"
TRUST_FILE = CORE_DIR / "trust" / "trust.json"
MEMORY_DIR = CORE_DIR / "memory"
RUN_HISTORY_FILE = MEMORY_DIR / "run_history.json"
ERROR_HISTORY_FILE = MEMORY_DIR / "error_history.json"
PATCH_HISTORY_FILE = MEMORY_DIR / "patch_history.json"
POLICY_FILE = CORE_DIR / "guardian" / "policy.yaml"
STATUS_FILE = GOVERNOR_DIR / "status.json"
LOG_FILE = CORE_DIR / "monitoring" / "logs" / "governor.log"

APPROVAL_TOKEN = "APPROVE_DESTRUCTIVE_STEP"
NETWORK_TOKEN_PREFIX = "NETWORK_OK:"
VALID_STATUSES = {"queued", "planned", "running", "blocked", "done", "failed"}

RUNNER_MAP = {
    "code": "codex_runner",
    "codex": "codex_runner",
    "automation": "automation_runner",
    "patch": "patch_engine_runner",
    "patch_engine": "patch_engine_runner",
    "repo_guardian": "repo_guardian_runner",
    "guardian": "repo_guardian_runner",
}

RUNNER_SCRIPTS = {
    "codex_runner": CORE_DIR / "runners" / "codex_runner.ps1",
    "automation_runner": CORE_DIR / "runners" / "automation_runner.ps1",
    "patch_engine_runner": CORE_DIR / "runners" / "patch_engine_runner.ps1",
    "repo_guardian_runner": CORE_DIR / "runners" / "repo_guardian_runner.ps1",
}

SYSTEM_MAP_MODULE_DIR = CORE_DIR / "system_map"
AUTOPILOT_MODULE_DIR = CORE_DIR / "autopilot"
REPAIR_MODULE_DIR = CORE_DIR / "repair"

for module_dir in [SYSTEM_MAP_MODULE_DIR, AUTOPILOT_MODULE_DIR, REPAIR_MODULE_DIR]:
    module_dir.mkdir(parents=True, exist_ok=True)
    module_path = str(module_dir)
    if module_path not in sys.path:
        sys.path.insert(0, module_path)

from self_repair_engine import SelfRepairEngine
from system_map_engine import SystemMapEngine
from task_generator import AutopilotTaskGenerator

logger = logging.getLogger("meta_governor_v3")
if not logger.handlers:
    logger.setLevel(logging.INFO)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(handler)


class MetaGovernorV3:
    def __init__(self) -> None:
        self.loop_count = 0
        self._ensure_defaults()
        self.system_map_engine = SystemMapEngine()
        self.task_generator = AutopilotTaskGenerator()
        self.repair_engine = SelfRepairEngine()

    def _now(self) -> str:
        return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")

    def _resolve_under_root(self, path: Path) -> Path:
        resolved = path.resolve()
        if resolved != ROOT and ROOT not in resolved.parents:
            raise RuntimeError(f"Path outside root blocked: {resolved}")
        return resolved

    def _read_json(self, path: Path, default: Any) -> Any:
        try:
            self._resolve_under_root(path)
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return default

    def _write_json(self, path: Path, payload: Any) -> None:
        self._resolve_under_root(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")

    def _read_policy(self) -> dict[str, Any]:
        default = {
            "sandbox_root": str(ROOT),
            "network_default": "off",
            "destructive_token_required": True,
            "manual_approval_trust_threshold": 0.5,
            "autopilot_trust_threshold": 0.7,
            "allowed_runners": ["codex_runner", "automation_runner", "patch_engine_runner", "repo_guardian_runner"],
        }
        if not POLICY_FILE.exists():
            POLICY_FILE.parent.mkdir(parents=True, exist_ok=True)
            POLICY_FILE.write_text(
                "\n".join(
                    [
                        f"sandbox_root: {ROOT}",
                        "network_default: off",
                        "destructive_token_required: true",
                        "manual_approval_trust_threshold: 0.5",
                        "autopilot_trust_threshold: 0.7",
                        "allowed_runners: [codex_runner, automation_runner, patch_engine_runner, repo_guardian_runner]",
                        "",
                    ]
                ),
                encoding="utf-8",
            )
            return default

        parsed = dict(default)
        for raw in POLICY_FILE.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw.split("#", 1)[0].strip()
            if not line or ":" not in line:
                continue
            key, value = [part.strip() for part in line.split(":", 1)]
            if key in {"sandbox_root", "network_default"}:
                parsed[key] = value
            elif key == "destructive_token_required":
                parsed[key] = value.lower() == "true"
            elif key in {"manual_approval_trust_threshold", "autopilot_trust_threshold"}:
                try:
                    parsed[key] = float(value)
                except ValueError:
                    pass
            elif key == "allowed_runners" and value.startswith("[") and value.endswith("]"):
                parsed[key] = [v.strip() for v in value[1:-1].split(",") if v.strip()]
        return parsed

    def _ensure_defaults(self) -> None:
        for path in [QUEUE_FILE.parent, RUNNERS_FILE.parent, TRUST_FILE.parent, MEMORY_DIR, POLICY_FILE.parent, STATUS_FILE.parent, LOG_FILE.parent]:
            self._resolve_under_root(path)
            path.mkdir(parents=True, exist_ok=True)

        if not QUEUE_FILE.exists():
            self._write_json(QUEUE_FILE, [])
        if not RUNNERS_FILE.exists():
            self._write_json(
                RUNNERS_FILE,
                [
                    {"id": "codex_runner", "state": "idle", "last_update": self._now(), "last_result": "none"},
                    {"id": "automation_runner", "state": "idle", "last_update": self._now(), "last_result": "none"},
                    {"id": "patch_engine_runner", "state": "idle", "last_update": self._now(), "last_result": "none"},
                    {"id": "repo_guardian_runner", "state": "idle", "last_update": self._now(), "last_result": "none"},
                ],
            )
        if not TRUST_FILE.exists():
            self._write_json(
                TRUST_FILE,
                {
                    "trust_score": 1.0,
                    "successful_runs": 0,
                    "failed_runs": 0,
                    "repairs": 0,
                    "policy_violations": 0,
                    "last_update": self._now(),
                },
            )
        if not RUN_HISTORY_FILE.exists():
            self._write_json(RUN_HISTORY_FILE, [])
        if not ERROR_HISTORY_FILE.exists():
            self._write_json(ERROR_HISTORY_FILE, [])
        if not PATCH_HISTORY_FILE.exists():
            self._write_json(PATCH_HISTORY_FILE, [])

        _ = self._read_policy()
        if not STATUS_FILE.exists():
            self._write_json(
                STATUS_FILE,
                {
                    "active": False,
                    "loop_count": 0,
                    "last_task_id": "",
                    "last_result": "none",
                    "autopilot_allowed": True,
                    "manual_approval_required": False,
                    "trust_score": 1.0,
                    "queue_size": 0,
                    "updated_at": self._now(),
                },
            )

    def _load_queue(self) -> list[dict[str, Any]]:
        rows = self._read_json(QUEUE_FILE, [])
        if not isinstance(rows, list):
            rows = []
        out: list[dict[str, Any]] = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            status = str(row.get("status") or "queued")
            if status not in VALID_STATUSES:
                status = "queued"
            out.append(
                {
                    "id": str(row.get("id") or f"task_{len(out)+1}"),
                    "title": str(row.get("title") or "Untitled task"),
                    "goal": str(row.get("goal") or row.get("title") or ""),
                    "type": str(row.get("type") or "automation"),
                    "priority": int(row.get("priority") or 0),
                    "risk": str(row.get("risk") or "low"),
                    "payload": row.get("payload") if isinstance(row.get("payload"), dict) else {},
                    "status": status,
                    "approval_token": str(row.get("approval_token") or ""),
                    "created_at": str(row.get("created_at") or self._now()),
                    "planned_at": row.get("planned_at"),
                    "started_at": row.get("started_at"),
                    "ended_at": row.get("ended_at"),
                    "runner": str(row.get("runner") or ""),
                    "plan": row.get("plan") if isinstance(row.get("plan"), list) else [],
                    "result": row.get("result") if isinstance(row.get("result"), dict) else {},
                }
            )
        return out

    def _save_queue(self, queue: list[dict[str, Any]]) -> None:
        self._write_json(QUEUE_FILE, queue)

    def _load_trust(self) -> dict[str, Any]:
        trust = self._read_json(TRUST_FILE, {})
        if not isinstance(trust, dict):
            trust = {}
        trust.setdefault("trust_score", 1.0)
        trust.setdefault("successful_runs", 0)
        trust.setdefault("failed_runs", 0)
        trust.setdefault("repairs", 0)
        trust.setdefault("policy_violations", 0)
        trust.setdefault("last_update", self._now())
        return trust

    def _save_trust(self, trust: dict[str, Any]) -> None:
        trust["last_update"] = self._now()
        self._write_json(TRUST_FILE, trust)

    def _load_runners(self) -> list[dict[str, Any]]:
        rows = self._read_json(RUNNERS_FILE, [])
        return rows if isinstance(rows, list) else []

    def _save_runners(self, rows: list[dict[str, Any]]) -> None:
        self._write_json(RUNNERS_FILE, rows)

    def _runner_for_type(self, task_type: str) -> str:
        return RUNNER_MAP.get(task_type.lower(), "automation_runner")

    def _planner(self, goal: str) -> list[dict[str, Any]]:
        normalized = goal.lower()
        if "monitoring" in normalized:
            steps = [
                "analyze_logs",
                "generate_script",
                "run_tests",
                "deploy_patch",
            ]
        else:
            steps = [
                "analyze_context",
                "propose_change",
                "execute_runner",
                "verify_and_record",
            ]
        out = []
        for idx, step in enumerate(steps, start=1):
            out.append({"order": idx, "step": step, "status": "pending"})
        return out

    def _prioritize(self, queue: list[dict[str, Any]]) -> list[dict[str, Any]]:
        candidates = [q for q in queue if q["status"] in {"queued", "planned"}]
        return sorted(candidates, key=lambda r: (-int(r.get("priority") or 0), str(r.get("created_at") or "")))

    def _guard(self, task: dict[str, Any], policy: dict[str, Any], trust: dict[str, Any]) -> tuple[bool, str]:
        if str(policy.get("sandbox_root") or "") != str(ROOT):
            return False, "sandbox_root_mismatch"

        payload = task.get("payload", {})
        network_requested = bool(payload.get("network", False))
        if network_requested and str(policy.get("network_default", "off")).lower() == "off":
            expected = f"{NETWORK_TOKEN_PREFIX}{task['id']}"
            if str(payload.get("network_token") or "") != expected:
                return False, "network_blocked"

        destructive = bool(payload.get("destructive", False)) or str(task.get("risk", "")).lower() == "destructive"
        if destructive and bool(policy.get("destructive_token_required", True)):
            if str(task.get("approval_token") or "") != APPROVAL_TOKEN:
                return False, "missing_destructive_approval"

        trust_score = float(trust.get("trust_score", 1.0))
        manual_threshold = float(policy.get("manual_approval_trust_threshold", 0.5))
        if trust_score < manual_threshold and str(task.get("approval_token") or "") != APPROVAL_TOKEN:
            return False, "trust_manual_approval_required"

        return True, "guard_pass"

    def _update_runner_state(self, runner_id: str, state: str, result: str) -> None:
        rows = self._load_runners()
        found = False
        for row in rows:
            if str(row.get("id")) == runner_id:
                row["state"] = state
                row["last_update"] = self._now()
                row["last_result"] = result
                found = True
                break
        if not found:
            rows.append({"id": runner_id, "state": state, "last_update": self._now(), "last_result": result})
        self._save_runners(rows)

    def _run_runner(self, runner_id: str, task_id: str) -> dict[str, Any]:
        script = RUNNER_SCRIPTS.get(runner_id)
        if script is None:
            return {"ok": False, "exit_code": 127, "stdout": "", "stderr": f"unknown_runner:{runner_id}"}
        script = self._resolve_under_root(script)
        if not script.exists():
            return {"ok": False, "exit_code": 127, "stdout": "", "stderr": f"missing_script:{script}"}

        cmd = ["pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script), "-TaskId", task_id, "-Root", str(ROOT)]
        proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, timeout=300, check=False)
        return {
            "ok": proc.returncode == 0,
            "exit_code": proc.returncode,
            "stdout": proc.stdout[-4000:],
            "stderr": proc.stderr[-4000:],
        }

    def _hash_files(self, paths: list[Path]) -> dict[str, str]:
        out: dict[str, str] = {}
        for path in paths:
            try:
                resolved = self._resolve_under_root(path)
                data = resolved.read_bytes()
                out[str(resolved.relative_to(ROOT)).replace("\\", "/")] = hashlib.sha256(data).hexdigest()
            except Exception:
                out[str(path)] = "unavailable"
        return out

    def _verify(self, task: dict[str, Any], run_result: dict[str, Any], guard_reason: str) -> dict[str, Any]:
        runner_log = LOG_FILE.parent / "runner.log"
        log_tail = ""
        if runner_log.exists():
            lines = runner_log.read_text(encoding="utf-8", errors="replace").splitlines()
            log_tail = "\n".join(lines[-100:])

        file_hashes = self._hash_files([QUEUE_FILE, RUNNERS_FILE, TRUST_FILE])
        log_contains_task = task["id"] in log_tail if log_tail else False
        ok = bool(run_result.get("ok", False)) and int(run_result.get("exit_code", 1)) == 0 and guard_reason == "guard_pass"

        return {
            "ok": ok,
            "exit_code": int(run_result.get("exit_code", 1)),
            "log_contains_task": log_contains_task,
            "file_hashes": file_hashes,
            "policy_compliance": guard_reason == "guard_pass",
        }

    def _append_memory(
        self,
        run_record: dict[str, Any],
        error_record: dict[str, Any] | None = None,
        patch_record: dict[str, Any] | None = None,
    ) -> None:
        run_history = self._read_json(RUN_HISTORY_FILE, [])
        if not isinstance(run_history, list):
            run_history = []
        run_history.append(run_record)
        run_history = run_history[-1000:]
        self._write_json(RUN_HISTORY_FILE, run_history)

        if error_record is not None:
            error_history = self._read_json(ERROR_HISTORY_FILE, [])
            if not isinstance(error_history, list):
                error_history = []
            error_history.append(error_record)
            error_history = error_history[-1000:]
            self._write_json(ERROR_HISTORY_FILE, error_history)

        if patch_record is not None:
            patch_history = self._read_json(PATCH_HISTORY_FILE, [])
            if not isinstance(patch_history, list):
                patch_history = []
            patch_history.append(patch_record)
            patch_history = patch_history[-1000:]
            self._write_json(PATCH_HISTORY_FILE, patch_history)

    def _update_trust(self, success: bool, policy_violation: bool, repairs: int = 0) -> dict[str, Any]:
        trust = self._load_trust()
        if success:
            trust["successful_runs"] = int(trust.get("successful_runs", 0)) + 1
        else:
            trust["failed_runs"] = int(trust.get("failed_runs", 0)) + 1
        trust["repairs"] = int(trust.get("repairs", 0)) + max(0, int(repairs))
        if policy_violation:
            trust["policy_violations"] = int(trust.get("policy_violations", 0)) + 1

        score = 1.0
        score -= min(int(trust.get("failed_runs", 0)), 20) * 0.02
        score -= min(int(trust.get("policy_violations", 0)), 20) * 0.03
        trust["trust_score"] = round(max(0.0, min(1.0, score)), 2)
        self._save_trust(trust)
        return trust

    def _save_status(self, payload: dict[str, Any]) -> None:
        payload["updated_at"] = self._now()
        self._write_json(STATUS_FILE, payload)

    def planner_output(self, goal: str) -> dict[str, Any]:
        return {
            "goal": goal,
            "generated_at": self._now(),
            "plan": self._planner(goal),
        }

    def process_once(self) -> dict[str, Any]:
        self.loop_count += 1
        system_map = self.system_map_engine.scan_and_write()
        generation_result = self.task_generator.generate_due()

        policy = self._read_policy()
        trust = self._load_trust()
        queue = self._load_queue()
        prioritized = self._prioritize(queue)

        autopilot_threshold = float(policy.get("autopilot_trust_threshold", 0.7))
        manual_threshold = float(policy.get("manual_approval_trust_threshold", 0.5))

        status_payload = {
            "active": True,
            "loop_count": self.loop_count,
            "last_task_id": "",
            "last_result": "idle",
            "autopilot_allowed": float(trust.get("trust_score", 1.0)) > autopilot_threshold,
            "manual_approval_required": float(trust.get("trust_score", 1.0)) < manual_threshold,
            "trust_score": float(trust.get("trust_score", 1.0)),
            "queue_size": len(queue),
            "system_map_modules": len(system_map.get("modules", [])),
            "generated_tasks": int(generation_result.get("generated_count", 0)),
        }

        if not prioritized:
            self._save_status(status_payload)
            logger.info("no queued tasks")
            return {"ok": True, "reason": "idle", "status": status_payload, "system_map": system_map, "task_generation": generation_result}

        task = prioritized[0]
        task["plan"] = self._planner(str(task.get("goal") or task.get("title") or ""))
        task["status"] = "planned"
        task["planned_at"] = self._now()

        for idx, row in enumerate(queue):
            if row["id"] == task["id"]:
                queue[idx] = task
                break
        self._save_queue(queue)

        guard_ok, guard_reason = self._guard(task, policy, trust)
        if not guard_ok:
            task["status"] = "blocked"
            task["ended_at"] = self._now()
            task["result"] = {"reason": guard_reason}
            for idx, row in enumerate(queue):
                if row["id"] == task["id"]:
                    queue[idx] = task
                    break
            self._save_queue(queue)
            trust = self._update_trust(success=False, policy_violation=True, repairs=0)
            self._append_memory(
                run_record={"time": self._now(), "task_id": task["id"], "status": "blocked", "reason": guard_reason},
                error_record={"time": self._now(), "task_id": task["id"], "error_type": "policy_block", "reason": guard_reason},
            )
            status_payload.update({"last_task_id": task["id"], "last_result": "blocked", "trust_score": float(trust["trust_score"])})
            self._save_status(status_payload)
            logger.warning("task blocked id=%s reason=%s", task["id"], guard_reason)
            return {"ok": False, "reason": guard_reason, "task_id": task["id"], "status": status_payload, "system_map": system_map, "task_generation": generation_result}

        runner = self._runner_for_type(task["type"])
        task["runner"] = runner
        task["status"] = "running"
        task["started_at"] = self._now()
        for idx, row in enumerate(queue):
            if row["id"] == task["id"]:
                queue[idx] = task
                break
        self._save_queue(queue)
        self._update_runner_state(runner, "running", f"task={task['id']}")
        logger.info("dispatch task=%s runner=%s", task["id"], runner)

        run_result = self._run_runner(runner, task["id"])
        verification = self._verify(task, run_result, guard_reason)

        task["ended_at"] = self._now()
        task["result"] = {"runner": runner, "run": run_result, "verification": verification}
        task["status"] = "done" if verification["ok"] else "failed"
        for idx, row in enumerate(queue):
            if row["id"] == task["id"]:
                queue[idx] = task
                break
        self._save_queue(queue)

        repair_summary = {"issues_found": [], "repairs_performed": 0, "actions": [], "ok": True}
        if not verification["ok"]:
            repair_summary = self.repair_engine.run_repair(approval_token=str(task.get("approval_token") or ""))

        self._update_runner_state(runner, "idle", f"{task['status']}:{task['id']}")
        trust = self._update_trust(
            success=verification["ok"],
            policy_violation=False,
            repairs=int(repair_summary.get("repairs_performed", 0)),
        )

        error_record = None
        patch_record = None
        if not verification["ok"]:
            error_record = {
                "time": self._now(),
                "task_id": task["id"],
                "error_type": "verification_failed",
                "details": verification,
            }

        if runner == "patch_engine_runner" or str(task.get("type", "")).lower() in {"patch", "patch_engine"}:
            patch_record = {
                "time": self._now(),
                "task_id": task["id"],
                "status": task["status"],
                "runner": runner,
                "verification_ok": bool(verification.get("ok", False)),
            }
        self._append_memory(
            run_record={
                "time": self._now(),
                "task_id": task["id"],
                "status": task["status"],
                "runner": runner,
                "verification": verification,
                "repair_summary": repair_summary,
            },
            error_record=error_record,
            patch_record=patch_record,
        )

        status_payload.update(
            {
                "last_task_id": task["id"],
                "last_result": task["status"],
                "autopilot_allowed": float(trust.get("trust_score", 1.0)) > autopilot_threshold,
                "manual_approval_required": float(trust.get("trust_score", 1.0)) < manual_threshold,
                "trust_score": float(trust.get("trust_score", 1.0)),
            }
        )
        self._save_status(status_payload)

        logger.info("task %s -> %s", task["id"], task["status"])
        return {
            "ok": True,
            "task_id": task["id"],
            "status": task["status"],
            "verification": verification,
            "repair_summary": repair_summary,
            "system_map": system_map,
            "task_generation": generation_result,
        }

    def loop(self, interval_seconds: int = 5, max_loops: int | None = None) -> None:
        logger.info("governor loop started interval=%s", interval_seconds)
        executed = 0
        while True:
            _ = self.process_once()
            executed += 1
            if max_loops is not None and executed >= max_loops:
                break
            time.sleep(interval_seconds)
        logger.info("governor loop stopped executed=%s", executed)


def main() -> None:
    parser = argparse.ArgumentParser(description="VO3LK3R Meta Governor v3")
    parser.add_argument("--once", action="store_true", help="Process one loop and exit")
    parser.add_argument("--interval", type=int, default=5, help="Loop sleep seconds")
    parser.add_argument("--max-loops", type=int, default=0, help="Maximum loop count (0 = infinite)")
    parser.add_argument("--plan-goal", type=str, default="", help="Only output planner JSON for goal")
    args = parser.parse_args()

    governor = MetaGovernorV3()

    if args.plan_goal:
        print(json.dumps(governor.planner_output(args.plan_goal), ensure_ascii=True, indent=2))
        return

    if args.once:
        result = governor.process_once()
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return

    max_loops = args.max_loops if args.max_loops > 0 else None
    governor.loop(interval_seconds=max(1, args.interval), max_loops=max_loops)


if __name__ == "__main__":
    main()
