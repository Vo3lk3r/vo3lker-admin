from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import logging
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
CORE_DIR = ROOT / "01_CORE"
GOVERNOR_DIR = CORE_DIR / "governor"
SYSTEM_MAP_DIR = CORE_DIR / "system_map"
PROMPTS_DIR = CORE_DIR / "prompts"
PROMPT_LIBRARY_DIR = PROMPTS_DIR / "prompt_library"
PATCHSETS_DIR = CORE_DIR / "patchsets"
MEMORY_DIR = CORE_DIR / "memory"
TRUST_FILE = CORE_DIR / "trust" / "trust.json"
POLICY_FILE = CORE_DIR / "guardian" / "policy.yaml"
QUEUE_FILE = CORE_DIR / "queue" / "queue.json"
PORT_FILE = CORE_DIR / "monitoring" / "logs" / "port.txt"
QUEUE_WORKER_LOG = CORE_DIR / "monitoring" / "logs" / "queue.log"
START_DASHBOARD_SCRIPT = CORE_DIR / "monitoring" / "scripts" / "start_dashboard.ps1"
STOP_DASHBOARD_SCRIPT = CORE_DIR / "monitoring" / "scripts" / "stop_dashboard.ps1"
QUEUE_WORKER_SCRIPT = CORE_DIR / "monitoring" / "scripts" / "queue_worker.ps1"
RUN_LATEST_SAFE_SCRIPT = CORE_DIR / "vo3lkr_runner_pack_BC_telemetry_trust_v1" / "scripts" / "run_latest_safe.ps1"

SYSTEM_ARCH_FILE = SYSTEM_MAP_DIR / "system_architecture.json"
SYSTEM_AUDIT_FILE = SYSTEM_MAP_DIR / "system_audit.json"
IMPROVEMENT_PLAN_FILE = GOVERNOR_DIR / "improvement_plan.json"
ARCH_STATUS_FILE = GOVERNOR_DIR / "architecture_status.json"
AGENT_ACTIVITY_FILE = GOVERNOR_DIR / "agent_activity.json"
AGENT_BUS_FILE = GOVERNOR_DIR / "agent_bus.json"

ARCH_HISTORY_FILE = MEMORY_DIR / "architecture_history.json"
ERROR_HISTORY_FILE = MEMORY_DIR / "error_history.json"
PATCH_HISTORY_FILE = MEMORY_DIR / "patch_history.json"

LOG_DIR = CORE_DIR / "monitoring" / "logs"
SINGULARITY_LOG_FILE = LOG_DIR / "singularity.log"
SYSTEM_AUDIT_LOG_FILE = LOG_DIR / "system_audit.log"
PATCH_ENGINE_LOG_FILE = LOG_DIR / "patch_engine.log"
AGENT_ACTIVITY_LOG_FILE = LOG_DIR / "agent_activity.log"

TARGET_MODULES = {
    "governor",
    "monitoring",
    "queue",
    "runners",
    "agents",
    "guardian",
    "trust",
    "memory",
    "system_map",
    "autopilot",
    "repair",
    "cluster",
}

SYSTEM_MAP_MODULE_DIR = CORE_DIR / "system_map"
module_path = str(SYSTEM_MAP_MODULE_DIR)
if module_path not in sys.path:
    sys.path.insert(0, module_path)

REPAIR_MODULE_DIR = CORE_DIR / "repair"
repair_module_path = str(REPAIR_MODULE_DIR)
if repair_module_path not in sys.path:
    sys.path.insert(0, repair_module_path)

from system_map_engine import SystemMapEngine


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def _resolve_under_root(path: Path) -> Path:
    resolved = path.resolve()
    if resolved != ROOT and ROOT not in resolved.parents:
        raise RuntimeError(f"Path outside root blocked: {resolved}")
    return resolved


class SingularityXO5:
    def __init__(self) -> None:
        for path in [GOVERNOR_DIR, SYSTEM_MAP_DIR, PROMPTS_DIR, PROMPT_LIBRARY_DIR, PATCHSETS_DIR, MEMORY_DIR, LOG_DIR]:
            _resolve_under_root(path)
            path.mkdir(parents=True, exist_ok=True)

        self.singularity_logger = self._build_logger("singularity_xo5", SINGULARITY_LOG_FILE)
        self.audit_logger = self._build_logger("singularity_system_audit", SYSTEM_AUDIT_LOG_FILE)
        self.patch_logger = self._build_logger("singularity_patch_engine", PATCH_ENGINE_LOG_FILE)
        self.agent_logger = self._build_logger("singularity_agent_activity", AGENT_ACTIVITY_LOG_FILE)

        self.map_engine = SystemMapEngine()
        self.loop_count = 0
        self._ensure_defaults()

    def _build_logger(self, name: str, path: Path) -> logging.Logger:
        logger = logging.getLogger(name)
        if not logger.handlers:
            logger.setLevel(logging.INFO)
            handler = logging.FileHandler(path, encoding="utf-8")
            handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
            logger.addHandler(handler)
        return logger

    def _ensure_defaults(self) -> None:
        for file_path, default in [
            (SYSTEM_ARCH_FILE, {"generated_at": _now(), "modules": [], "agents": [], "scripts_count": 0, "runners": [], "apis": [], "automation_pipelines": []}),
            (SYSTEM_AUDIT_FILE, {"generated_at": _now(), "status": "unknown", "missing_modules": [], "redundant_modules": [], "broken_scripts": [], "security_risks": [], "performance_bottlenecks": []}),
            (IMPROVEMENT_PLAN_FILE, {"generated_at": _now(), "source": "singularity_xo5", "recommendations": []}),
            (ARCH_STATUS_FILE, {"generated_at": _now(), "status": "unknown"}),
            (AGENT_ACTIVITY_FILE, []),
            (AGENT_BUS_FILE, []),
            (ARCH_HISTORY_FILE, []),
            (ERROR_HISTORY_FILE, []),
            (PATCH_HISTORY_FILE, []),
        ]:
            if not file_path.exists():
                self._write_json(file_path, default)

        if not TRUST_FILE.exists():
            self._write_json(
                TRUST_FILE,
                {
                    "trust_score": 1.0,
                    "successful_runs": 0,
                    "failed_runs": 0,
                    "repairs": 0,
                    "policy_violations": 0,
                    "last_update": _now(),
                },
            )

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

    def _append_json_list(self, path: Path, entry: dict[str, Any], max_items: int = 1000) -> None:
        rows = self._read_json(path, [])
        if not isinstance(rows, list):
            rows = []
        rows.append(entry)
        rows = rows[-max_items:]
        self._write_json(path, rows)

    def _read_policy(self) -> dict[str, Any]:
        policy = {"network_default": "off", "destructive_token_required": True, "sandbox_root": str(ROOT)}
        if not POLICY_FILE.exists():
            return policy
        for raw in POLICY_FILE.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw.split("#", 1)[0].strip()
            if not line or ":" not in line:
                continue
            key, value = [part.strip() for part in line.split(":", 1)]
            if key == "network_default":
                policy[key] = value
            elif key == "destructive_token_required":
                policy[key] = value.lower() == "true"
            elif key == "sandbox_root":
                policy[key] = value
        return policy

    def _iter_scripts(self) -> list[Path]:
        scripts: list[Path] = []
        for path in ROOT.rglob("*"):
            try:
                if not path.is_file():
                    continue
                if path.suffix.lower() in {".ps1", ".py", ".cmd", ".bat", ".sh"}:
                    scripts.append(path)
            except Exception:
                continue
        return scripts

    def _dashboard_running(self) -> bool:
        if not PORT_FILE.exists():
            return False
        try:
            port = int(PORT_FILE.read_text(encoding="utf-8").strip())
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status", timeout=2) as response:
                return int(response.status) == 200
        except Exception:
            return False

    def _runner_healthy(self) -> bool:
        rows = self._read_json(CORE_DIR / "runners" / "runners.json", [])
        if not isinstance(rows, list):
            return False
        for row in rows:
            if isinstance(row, dict) and str(row.get("state", "")).lower() in {"idle", "running"}:
                return True
        return False

    def _queue_worker_alive(self) -> bool:
        if not QUEUE_WORKER_LOG.exists():
            return False
        try:
            age = time.time() - QUEUE_WORKER_LOG.stat().st_mtime
            return age <= (20 * 60)
        except Exception:
            return False

    def _restore_missing_files(self) -> list[str]:
        restored: list[str] = []
        required_defaults = {
            CORE_DIR / "queue" / "queue.json": [],
            CORE_DIR / "runners" / "runners.json": [
                {"id": "codex_runner", "state": "idle", "last_update": _now(), "last_result": "restore"},
                {"id": "automation_runner", "state": "idle", "last_update": _now(), "last_result": "restore"},
            ],
            TRUST_FILE: {
                "trust_score": 1.0,
                "successful_runs": 0,
                "failed_runs": 0,
                "repairs": 0,
                "policy_violations": 0,
                "last_update": _now(),
            },
        }
        for path, payload in required_defaults.items():
            if not path.exists():
                self._write_json(path, payload)
                restored.append(str(path.relative_to(ROOT)).replace("\\", "/"))
        return restored

    def perform_repair_cycle(self) -> dict[str, Any]:
        issues: list[str] = []
        actions: list[dict[str, Any]] = []

        if not self._dashboard_running():
            issues.append("dashboard_not_running")
            actions.append({"action": "restart_dashboard", "result": {"ok": False, "deferred": True, "reason": "safe_mode_no_external_exec"}})

        if not self._runner_healthy():
            issues.append("runner_not_healthy")
            actions.append({"action": "restart_runner", "result": {"ok": False, "deferred": True, "reason": "safe_mode_no_external_exec"}})

        if not self._queue_worker_alive():
            issues.append("queue_worker_not_alive")
            actions.append({"action": "restart_queue_worker", "result": {"ok": False, "deferred": True, "reason": "safe_mode_no_external_exec"}})

        restored = self._restore_missing_files()
        if restored:
            actions.append({"action": "restore_missing_files", "result": {"ok": True, "restored": restored}})

        repairs = 0
        for action in actions:
            result = action.get("result", {})
            if isinstance(result, dict) and bool(result.get("ok", False)):
                repairs += 1

        summary = {"time": _now(), "issues_found": issues, "actions": actions, "repairs_performed": repairs, "ok": len(issues) == 0 or repairs > 0}
        return summary

    def scan_architecture(self) -> dict[str, Any]:
        base = self.map_engine.scan_and_write()
        scripts = self._iter_scripts()
        modules = sorted([p.name for p in CORE_DIR.iterdir() if p.is_dir()], key=str.lower)
        architecture = {
            "generated_at": _now(),
            "root": str(ROOT),
            "modules": modules,
            "agents": base.get("agents", []),
            "scripts_count": len(scripts),
            "scripts_sample": [str(s.relative_to(ROOT)).replace("\\", "/") for s in scripts[:120]],
            "runners": base.get("runners", []),
            "apis": base.get("apis", []),
            "automation_pipelines": [
                "meta_governor_v2",
                "meta_governor_v3",
                "architect_xo3",
                "singularity_xo5",
                "autopilot_task_generator",
            ],
        }
        self._write_json(SYSTEM_ARCH_FILE, architecture)
        self._append_json_list(ARCH_HISTORY_FILE, architecture)
        self.singularity_logger.info("scan_architecture modules=%s scripts=%s", len(modules), len(scripts))
        return architecture

    def audit_architecture(self, architecture: dict[str, Any]) -> dict[str, Any]:
        modules = set(str(m) for m in architecture.get("modules", []))
        missing_modules = sorted(m for m in TARGET_MODULES if m not in modules)
        redundant_modules = sorted(m for m in modules if m not in TARGET_MODULES)

        broken_scripts: list[str] = []
        for script in self._iter_scripts():
            rel = str(script.relative_to(ROOT)).replace("\\", "/")
            if "/05_BACKUP/" in f"/{rel}" or "/03_ARCHIVE/" in f"/{rel}":
                continue
            if script.name == "__init__.py":
                continue
            try:
                if script.stat().st_size == 0:
                    broken_scripts.append(rel)
            except Exception:
                continue

        policy = self._read_policy()
        security_risks: list[str] = []
        if str(policy.get("network_default", "off")).lower() != "off":
            security_risks.append("network_default_not_off")
        if bool(policy.get("destructive_token_required", True)) is not True:
            security_risks.append("destructive_token_not_required")
        if str(policy.get("sandbox_root", "")).strip() != str(ROOT):
            security_risks.append("sandbox_root_mismatch")

        queue = self._read_json(QUEUE_FILE, [])
        queue_size = len(queue) if isinstance(queue, list) else 0
        performance_bottlenecks: list[str] = []
        if queue_size > 25:
            performance_bottlenecks.append("queue_backlog")
        if int(architecture.get("scripts_count", 0)) > 8000:
            performance_bottlenecks.append("script_inventory_too_large")

        status = "ok"
        if missing_modules or broken_scripts or security_risks or performance_bottlenecks:
            status = "warn"
        if security_risks:
            status = "block"

        audit = {
            "generated_at": _now(),
            "status": status,
            "missing_modules": missing_modules,
            "redundant_modules": redundant_modules,
            "broken_scripts": broken_scripts[:200],
            "security_risks": security_risks,
            "performance_bottlenecks": performance_bottlenecks,
            "queue_size": queue_size,
        }
        self._write_json(SYSTEM_AUDIT_FILE, audit)
        self.audit_logger.info("audit status=%s missing=%s broken=%s risks=%s", status, len(missing_modules), len(broken_scripts), len(security_risks))
        return audit

    def generate_prompts(self, architecture: dict[str, Any], audit: dict[str, Any]) -> dict[str, Any]:
        prompts = {
            "module_creation_prompt": {
                "name": "module_creation_prompt",
                "purpose": "Create missing modules safely in sandbox.",
                "input": {"missing_modules": audit.get("missing_modules", [])},
                "template": "Create module {module_name} under 01_CORE with logging and rollback-safe defaults.",
            },
            "runner_improvement_prompt": {
                "name": "runner_improvement_prompt",
                "purpose": "Improve runner orchestration and scheduling quality.",
                "input": {"runners": architecture.get("runners", [])},
                "template": "Optimize runner assignment, queue balancing, and failure handling for {runner_id}.",
            },
            "automation_task_prompt": {
                "name": "automation_task_prompt",
                "purpose": "Generate safe automation tasks with policy-aware payload.",
                "input": {"queue_size": audit.get("queue_size", 0)},
                "template": "Generate a low-risk task for system stability with network=false and destructive=false.",
            },
            "patch_generation_prompt": {
                "name": "patch_generation_prompt",
                "purpose": "Generate reversible patchset with manifest/apply/rollback.",
                "input": {"audit_status": audit.get("status", "unknown")},
                "template": "Create patchset {patch_id} with manifest, apply.ps1, rollback.ps1, and action logging.",
            },
        }

        for prompt_id, payload in prompts.items():
            self._write_json(PROMPT_LIBRARY_DIR / f"{prompt_id}.json", payload)

        library = {"generated_at": _now(), "prompts": list(prompts.values())}
        self._write_json(PROMPTS_DIR / "prompt_library.json", library)
        self.singularity_logger.info("generate_prompts count=%s", len(prompts))
        return library

    def orchestrate_agents(self, plan: dict[str, Any]) -> list[dict[str, Any]]:
        timestamp = _now()
        agents = [
            ("planner", "executor"),
            ("executor", "verifier"),
            ("verifier", "repair"),
            ("repair", "architect"),
            ("architect", "planner"),
        ]
        messages: list[dict[str, Any]] = []
        for idx, (sender, target) in enumerate(agents, start=1):
            message = {
                "id": f"msg_{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}_{idx}",
                "time": timestamp,
                "sender": sender,
                "target": target,
                "type": "architecture_cycle",
                "payload": {
                    "improvement_count": len(plan.get("recommendations", [])),
                    "status": plan.get("audit_status", "unknown"),
                },
            }
            messages.append(message)
            self._append_json_list(AGENT_ACTIVITY_FILE, message)
            self._append_json_list(AGENT_BUS_FILE, message)
            self.agent_logger.info("message sender=%s target=%s type=%s", sender, target, message["type"])
        return messages

    def generate_improvement_plan(self, architecture: dict[str, Any], audit: dict[str, Any]) -> dict[str, Any]:
        recommendations: list[dict[str, Any]] = []
        if audit.get("missing_modules"):
            recommendations.append({"id": "create_missing_modules", "priority": 1, "details": f"Create modules: {', '.join(audit['missing_modules'])}"})
        if audit.get("broken_scripts"):
            recommendations.append({"id": "repair_broken_scripts", "priority": 1, "details": "Fix zero-byte scripts in active workspace scopes."})
        if audit.get("security_risks"):
            recommendations.append({"id": "resolve_security_risks", "priority": 1, "details": f"Resolve: {', '.join(audit['security_risks'])}"})
        if audit.get("redundant_modules"):
            recommendations.append({"id": "review_redundant_modules", "priority": 3, "details": f"Review: {', '.join(audit['redundant_modules'])}"})
        if not recommendations:
            recommendations.append({"id": "architecture_stable", "priority": 3, "details": "No blocking issues detected."})

        plan = {
            "generated_at": _now(),
            "source": "singularity_xo5",
            "audit_status": audit.get("status", "unknown"),
            "architecture_digest": hashlib.sha256(json.dumps(architecture, sort_keys=True).encode("utf-8")).hexdigest(),
            "recommendations": sorted(recommendations, key=lambda x: int(x.get("priority", 9))),
        }
        self._write_json(IMPROVEMENT_PLAN_FILE, plan)
        return plan

    def _build_patch_scripts(self, patch_id: str) -> tuple[str, str]:
        apply_script = f"""param()
$ErrorActionPreference = "Stop"
$Root = "C:\\Users\\volke\\Vo3lk3r"
$PatchId = "{patch_id}"
$PatchRoot = Join-Path $Root "01_CORE\\patchsets\\$PatchId"
$ChangesRoot = Join-Path $PatchRoot "changes"
$BackupRoot = Join-Path $PatchRoot "backup"
$StateFile = Join-Path $BackupRoot "state.json"
$LogFile = Join-Path $Root "01_CORE\\monitoring\\logs\\patch_engine.log"
New-Item -ItemType Directory -Force -Path $BackupRoot | Out-Null
$state = [ordered]@{{ patch_id = $PatchId; created_files = @(); overwritten_files = @(); applied_at = (Get-Date -Format o) }}
$files = Get-ChildItem -Path $ChangesRoot -File -Recurse
foreach ($file in $files) {{
  $rel = $file.FullName.Substring($ChangesRoot.Length).TrimStart('\\')
  $target = Join-Path $Root $rel
  $targetDir = Split-Path -Parent $target
  New-Item -ItemType Directory -Force -Path $targetDir | Out-Null
  if (Test-Path -LiteralPath $target) {{
    $backupPath = Join-Path $BackupRoot $rel
    $backupDir = Split-Path -Parent $backupPath
    New-Item -ItemType Directory -Force -Path $backupDir | Out-Null
    Copy-Item -LiteralPath $target -Destination $backupPath -Force
    $state.overwritten_files += $rel
  }} else {{
    $state.created_files += $rel
  }}
  Copy-Item -LiteralPath $file.FullName -Destination $target -Force
}}
$state | ConvertTo-Json -Depth 8 | Set-Content -Path $StateFile -Encoding UTF8
Add-Content -Path $LogFile -Value "$(Get-Date -Format o) event=patch_apply patch_id=$PatchId files=$($files.Count)"
Write-Output "patch applied: $PatchId"
exit 0
"""
        rollback_script = f"""param()
$ErrorActionPreference = "Stop"
$Root = "C:\\Users\\volke\\Vo3lk3r"
$PatchId = "{patch_id}"
$PatchRoot = Join-Path $Root "01_CORE\\patchsets\\$PatchId"
$BackupRoot = Join-Path $PatchRoot "backup"
$StateFile = Join-Path $BackupRoot "state.json"
$LogFile = Join-Path $Root "01_CORE\\monitoring\\logs\\patch_engine.log"
if (-not (Test-Path -LiteralPath $StateFile)) {{
  Write-Output "nothing to rollback for $PatchId"
  exit 0
}}
$state = Get-Content -LiteralPath $StateFile -Raw | ConvertFrom-Json
foreach ($rel in @($state.overwritten_files)) {{
  $backupPath = Join-Path $BackupRoot $rel
  $target = Join-Path $Root $rel
  if (Test-Path -LiteralPath $backupPath) {{
    $targetDir = Split-Path -Parent $target
    New-Item -ItemType Directory -Force -Path $targetDir | Out-Null
    Copy-Item -LiteralPath $backupPath -Destination $target -Force
  }}
}}
foreach ($rel in @($state.created_files)) {{
  $target = Join-Path $Root $rel
  if (Test-Path -LiteralPath $target) {{
    Remove-Item -LiteralPath $target -Force
  }}
}}
Add-Content -Path $LogFile -Value "$(Get-Date -Format o) event=patch_rollback patch_id=$PatchId"
Write-Output "patch rolled back: $PatchId"
exit 0
"""
        return apply_script, rollback_script

    def create_patchset(self, architecture: dict[str, Any], plan: dict[str, Any], prompt_library: dict[str, Any]) -> dict[str, Any]:
        patch_id = f"{dt.datetime.now().strftime('%Y-%m-%d_%H%M%S')}_singularity_xo5"
        patch_root = PATCHSETS_DIR / patch_id
        changes_root = patch_root / "changes"
        changes_root.mkdir(parents=True, exist_ok=True)

        files_to_snapshot = {
            Path("01_CORE/system_map/system_architecture.json"): architecture,
            Path("01_CORE/governor/improvement_plan.json"): plan,
            Path("01_CORE/prompts/prompt_library.json"): prompt_library,
        }
        for rel_path, payload in files_to_snapshot.items():
            target = changes_root / rel_path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")

        manifest = {
            "id": patch_id,
            "scope_root": str(ROOT),
            "changes": [{"type": "write", "path": str(p).replace("/", "\\"), "sha256": "dynamic"} for p in files_to_snapshot.keys()],
            "rollback": True,
            "requires_approval": False,
        }
        (patch_root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=True, indent=2), encoding="utf-8")
        apply_script, rollback_script = self._build_patch_scripts(patch_id)
        (patch_root / "apply.ps1").write_text(apply_script, encoding="utf-8")
        (patch_root / "rollback.ps1").write_text(rollback_script, encoding="utf-8")
        self.patch_logger.info("patch_created patch_id=%s", patch_id)

        patch_record = {"time": _now(), "patch_id": patch_id, "status": "generated"}
        self._append_json_list(PATCH_HISTORY_FILE, patch_record)
        return {"patch_id": patch_id, "path": str(patch_root)}

    def _load_trust(self) -> dict[str, Any]:
        trust = self._read_json(TRUST_FILE, {})
        if not isinstance(trust, dict):
            trust = {}
        trust.setdefault("trust_score", 1.0)
        trust.setdefault("successful_runs", 0)
        trust.setdefault("failed_runs", 0)
        trust.setdefault("repairs", 0)
        trust.setdefault("policy_violations", 0)
        trust.setdefault("last_update", _now())
        return trust

    def _save_trust(self, trust: dict[str, Any]) -> None:
        trust["last_update"] = _now()
        self._write_json(TRUST_FILE, trust)

    def update_trust(self, audit: dict[str, Any], success: bool, repairs: int = 0) -> dict[str, Any]:
        trust = self._load_trust()
        if success:
            trust["successful_runs"] = int(trust.get("successful_runs", 0)) + 1
        else:
            trust["failed_runs"] = int(trust.get("failed_runs", 0)) + 1

        violations = len(audit.get("security_risks", []))
        trust["policy_violations"] = int(trust.get("policy_violations", 0)) + violations
        trust["repairs"] = int(trust.get("repairs", 0)) + max(0, int(repairs))

        score = 1.0
        score -= min(int(trust.get("failed_runs", 0)), 30) * 0.02
        score -= min(int(trust.get("policy_violations", 0)), 30) * 0.03
        trust["trust_score"] = round(max(0.0, min(1.0, score)), 2)
        trust["manual_approval_required"] = bool(trust["trust_score"] < 0.5)
        trust["autopilot_allowed"] = bool(trust["trust_score"] > 0.7)
        self._save_trust(trust)
        return trust

    def verify_patch(self, patch: dict[str, Any]) -> dict[str, Any]:
        patch_id = str(patch.get("patch_id", "")).strip()
        if not patch_id:
            return {"ok": False, "reason": "missing_patch_id"}
        patch_root = PATCHSETS_DIR / patch_id
        required = [patch_root / "manifest.json", patch_root / "apply.ps1", patch_root / "rollback.ps1"]
        missing = [str(p) for p in required if not p.exists()]
        if missing:
            return {"ok": False, "reason": "missing_patch_files", "missing": missing}
        manifest = self._read_json(patch_root / "manifest.json", {})
        if not isinstance(manifest, dict) or not manifest.get("rollback", False):
            return {"ok": False, "reason": "invalid_manifest_or_no_rollback"}
        return {"ok": True, "patch_id": patch_id}

    def run_once(self) -> dict[str, Any]:
        self.loop_count += 1
        architecture = self.scan_architecture()
        audit = self.audit_architecture(architecture)
        plan = self.generate_improvement_plan(architecture, audit)
        prompts = self.generate_prompts(architecture, audit)
        agent_messages = self.orchestrate_agents(plan)
        patch = self.create_patchset(architecture, plan, prompts)
        patch_verification = self.verify_patch(patch)
        repair_summary = self.perform_repair_cycle()

        success = str(audit.get("status", "warn")).lower() != "block" and bool(patch_verification.get("ok", False))
        trust = self.update_trust(audit, success=success, repairs=int(repair_summary.get("repairs_performed", 0)))
        if not success:
            self._append_json_list(
                ERROR_HISTORY_FILE,
                {"time": _now(), "error_type": "singularity_cycle_failure", "details": {"audit": audit, "patch_verification": patch_verification}},
            )

        arch_status = {
            "generated_at": _now(),
            "status": audit.get("status", "unknown"),
            "latest_patchset": patch.get("patch_id", ""),
            "recommendation_count": len(plan.get("recommendations", [])),
            "agent_message_count": len(agent_messages),
            "trust_score": trust.get("trust_score", 0.0),
            "patch_verified": bool(patch_verification.get("ok", False)),
            "repairs_performed": int(repair_summary.get("repairs_performed", 0)),
        }
        self._write_json(ARCH_STATUS_FILE, arch_status)
        self.singularity_logger.info(
            "cycle_complete loop=%s audit=%s patch_id=%s patch_ok=%s repairs=%s",
            self.loop_count,
            audit.get("status", "unknown"),
            patch.get("patch_id", ""),
            patch_verification.get("ok", False),
            repair_summary.get("repairs_performed", 0),
        )
        return {
            "ok": True,
            "loop_count": self.loop_count,
            "audit_status": audit.get("status", "unknown"),
            "patch_id": patch.get("patch_id", ""),
            "patch_verified": bool(patch_verification.get("ok", False)),
            "trust_score": trust.get("trust_score", 0.0),
            "manual_approval_required": bool(trust.get("manual_approval_required", False)),
            "autopilot_allowed": bool(trust.get("autopilot_allowed", False)),
            "repairs_performed": int(repair_summary.get("repairs_performed", 0)),
        }

    def loop(self, interval_seconds: int = 60, max_loops: int | None = None) -> None:
        executed = 0
        while True:
            _ = self.run_once()
            executed += 1
            if max_loops is not None and executed >= max_loops:
                break
            time.sleep(max(1, interval_seconds))


def main() -> None:
    parser = argparse.ArgumentParser(description="VO3LK3R Singularity Prompt XO5")
    parser.add_argument("--once", action="store_true", help="Run one loop and exit")
    parser.add_argument("--interval", type=int, default=60, help="Loop interval in seconds")
    parser.add_argument("--max-loops", type=int, default=0, help="Max loops (0=infinite)")
    args = parser.parse_args()

    orchestrator = SingularityXO5()
    if args.once:
        result = orchestrator.run_once()
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return

    max_loops = args.max_loops if args.max_loops > 0 else None
    orchestrator.loop(interval_seconds=args.interval, max_loops=max_loops)


if __name__ == "__main__":
    main()
