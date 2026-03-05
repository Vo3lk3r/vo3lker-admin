from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import logging
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
CORE_DIR = ROOT / "01_CORE"
GOVERNOR_DIR = CORE_DIR / "governor"
SYSTEM_MAP_DIR = CORE_DIR / "system_map"
PATCHSETS_DIR = CORE_DIR / "patchsets"
MONITORING_LOG_DIR = CORE_DIR / "monitoring" / "logs"
QUEUE_FILE = CORE_DIR / "queue" / "queue.json"
RUNNERS_FILE = CORE_DIR / "runners" / "runners.json"
POLICY_FILE = CORE_DIR / "guardian" / "policy.yaml"
TRUST_FILE = CORE_DIR / "trust" / "trust.json"
GOVERNOR_STATUS_FILE = GOVERNOR_DIR / "status.json"

SYSTEM_ARCH_FILE = SYSTEM_MAP_DIR / "system_architecture.json"
SYSTEM_AUDIT_FILE = SYSTEM_MAP_DIR / "system_audit.json"
IMPROVEMENT_PLAN_FILE = GOVERNOR_DIR / "improvement_plan.json"
ARCH_STATUS_FILE = GOVERNOR_DIR / "architecture_status.json"

ARCH_AUDIT_LOG = MONITORING_LOG_DIR / "architecture_audit.log"
ARCH_ACTIONS_LOG = MONITORING_LOG_DIR / "architect_actions.log"
PATCH_GEN_LOG = MONITORING_LOG_DIR / "patch_generation.log"

TARGET_MODULES = [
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
]

SYSTEM_MAP_MODULE_DIR = CORE_DIR / "system_map"
module_path = str(SYSTEM_MAP_MODULE_DIR)
if module_path not in sys.path:
    sys.path.insert(0, module_path)

from system_map_engine import SystemMapEngine


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def _resolve_under_root(path: Path) -> Path:
    resolved = path.resolve()
    if resolved != ROOT and ROOT not in resolved.parents:
        raise RuntimeError(f"Path outside root blocked: {resolved}")
    return resolved


class ArchitectXO3:
    def __init__(self) -> None:
        for path in [GOVERNOR_DIR, SYSTEM_MAP_DIR, PATCHSETS_DIR, MONITORING_LOG_DIR]:
            _resolve_under_root(path)
            path.mkdir(parents=True, exist_ok=True)

        self.logger_actions = self._build_logger("architect_actions", ARCH_ACTIONS_LOG)
        self.logger_audit = self._build_logger("architecture_audit", ARCH_AUDIT_LOG)
        self.logger_patch = self._build_logger("patch_generation", PATCH_GEN_LOG)
        self.map_engine = SystemMapEngine()
        self.loop_count = 0

    def _build_logger(self, name: str, target: Path) -> logging.Logger:
        logger = logging.getLogger(name)
        if not logger.handlers:
            logger.setLevel(logging.INFO)
            handler = logging.FileHandler(target, encoding="utf-8")
            handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
            logger.addHandler(handler)
        return logger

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

    def _read_policy(self) -> dict[str, Any]:
        policy = {
            "network_default": "off",
            "destructive_token_required": True,
            "sandbox_root": str(ROOT),
        }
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

    def scan_architecture(self) -> dict[str, Any]:
        base = self.map_engine.scan_and_write()
        scripts = self._iter_scripts()
        modules = sorted([p.name for p in CORE_DIR.iterdir() if p.is_dir()], key=str.lower) if CORE_DIR.exists() else []

        monitoring_components: list[str] = []
        monitoring_dir = CORE_DIR / "monitoring"
        if monitoring_dir.exists():
            for item in monitoring_dir.iterdir():
                if item.is_dir():
                    monitoring_components.append(item.name)

        automation_pipelines = sorted(
            [
                "autopilot_task_generator",
                "queue_worker",
                "meta_governor_v2",
                "meta_governor_v3",
                "architect_xo3",
            ]
        )
        architecture = {
            "generated_at": _now(),
            "root": str(ROOT),
            "modules": modules,
            "scripts_count": len(scripts),
            "scripts_sample": [str(p.relative_to(ROOT)).replace("\\", "/") for p in scripts[:100]],
            "runners": base.get("runners", []),
            "agents": base.get("agents", []),
            "apis": base.get("apis", []),
            "automation_pipelines": automation_pipelines,
            "monitoring_components": sorted(monitoring_components),
        }
        self._write_json(SYSTEM_ARCH_FILE, architecture)
        self.logger_actions.info("scan_architecture modules=%s scripts=%s apis=%s", len(modules), len(scripts), len(base.get("apis", [])))
        return architecture

    def audit_architecture(self, architecture: dict[str, Any]) -> dict[str, Any]:
        modules = {str(m) for m in architecture.get("modules", [])}
        missing_modules = [m for m in TARGET_MODULES if m not in modules]
        redundant_modules = sorted([m for m in modules if m not in set(TARGET_MODULES)])

        broken_scripts: list[str] = []
        for script in self._iter_scripts():
            try:
                if script.stat().st_size == 0:
                    broken_scripts.append(str(script.relative_to(ROOT)).replace("\\", "/"))
            except Exception:
                continue

        policy = self._read_policy()
        policy_violations: list[str] = []
        if str(policy.get("sandbox_root", "")).strip() != str(ROOT):
            policy_violations.append("sandbox_root_mismatch")
        if str(policy.get("network_default", "off")).lower() != "off":
            policy_violations.append("network_not_off")
        if bool(policy.get("destructive_token_required", True)) is not True:
            policy_violations.append("destructive_token_not_enforced")

        queue = self._read_json(QUEUE_FILE, [])
        queue_size = len(queue) if isinstance(queue, list) else 0
        runners = self._read_json(RUNNERS_FILE, [])
        active_runners = 0
        if isinstance(runners, list):
            for row in runners:
                if isinstance(row, dict) and str(row.get("state", "")).lower() == "running":
                    active_runners += 1

        performance_bottlenecks: list[str] = []
        if queue_size > 25 and active_runners < 2:
            performance_bottlenecks.append("queue_backlog_vs_runner_capacity")
        if int(architecture.get("scripts_count", 0)) > 7000:
            performance_bottlenecks.append("script_inventory_large_consider_partitioning")
        if len(broken_scripts) > 5:
            performance_bottlenecks.append("many_broken_scripts")

        status = "ok"
        if missing_modules or broken_scripts or policy_violations:
            status = "warn"
        if policy_violations:
            status = "block"

        audit = {
            "generated_at": _now(),
            "status": status,
            "missing_modules": missing_modules,
            "redundant_modules": redundant_modules,
            "broken_scripts": broken_scripts[:200],
            "policy_violations": policy_violations,
            "performance_bottlenecks": performance_bottlenecks,
            "queue_size": queue_size,
            "active_runners": active_runners,
        }
        self._write_json(SYSTEM_AUDIT_FILE, audit)
        self.logger_audit.info(
            "audit status=%s missing=%s broken=%s policy=%s bottlenecks=%s",
            status,
            len(missing_modules),
            len(broken_scripts),
            len(policy_violations),
            len(performance_bottlenecks),
        )
        return audit

    def generate_improvement_plan(self, architecture: dict[str, Any], audit: dict[str, Any]) -> dict[str, Any]:
        recommendations: list[dict[str, Any]] = []

        if audit.get("missing_modules"):
            recommendations.append(
                {
                    "id": "create_missing_modules",
                    "priority": 1,
                    "type": "stability",
                    "details": f"Create missing modules: {', '.join(audit['missing_modules'])}",
                }
            )
        if audit.get("broken_scripts"):
            recommendations.append(
                {
                    "id": "repair_broken_scripts",
                    "priority": 1,
                    "type": "repair",
                    "details": "Repair or remove zero-byte scripts detected by architecture audit.",
                }
            )
        if "queue_backlog_vs_runner_capacity" in audit.get("performance_bottlenecks", []):
            recommendations.append(
                {
                    "id": "expand_runner_capacity",
                    "priority": 2,
                    "type": "performance",
                    "details": "Increase concurrent runner availability or reduce low-priority queue pressure.",
                }
            )
        if audit.get("redundant_modules"):
            recommendations.append(
                {
                    "id": "consolidate_redundant_modules",
                    "priority": 3,
                    "type": "refactor",
                    "details": f"Review non-target modules: {', '.join(audit['redundant_modules'])}",
                }
            )
        if not recommendations:
            recommendations.append(
                {
                    "id": "architecture_stable",
                    "priority": 3,
                    "type": "observation",
                    "details": "No critical architecture issues detected in current cycle.",
                }
            )

        plan = {
            "generated_at": _now(),
            "source": "architect_xo3",
            "architecture_digest": hashlib.sha256(json.dumps(architecture, sort_keys=True).encode("utf-8")).hexdigest(),
            "audit_status": str(audit.get("status", "unknown")),
            "recommendations": sorted(recommendations, key=lambda x: int(x.get("priority", 9))),
        }
        self._write_json(IMPROVEMENT_PLAN_FILE, plan)
        self.logger_actions.info("generate_improvement_plan recommendations=%s", len(plan["recommendations"]))
        return plan

    def _build_patchset_scripts(self, patch_id: str) -> tuple[str, str]:
        apply_script = f"""param()

$ErrorActionPreference = "Stop"

$Root = "C:\\Users\\volke\\Vo3lk3r"
$PatchId = "{patch_id}"
$PatchRoot = Join-Path $Root "01_CORE\\patchsets\\$PatchId"
$ChangesRoot = Join-Path $PatchRoot "changes"
$BackupRoot = Join-Path $PatchRoot "backup"
$StateFile = Join-Path $BackupRoot "state.json"
$LogFile = Join-Path $Root "01_CORE\\monitoring\\logs\\patch_generation.log"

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
$LogFile = Join-Path $Root "01_CORE\\monitoring\\logs\\patch_generation.log"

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

    def generate_patchset(self, architecture: dict[str, Any], plan: dict[str, Any]) -> dict[str, Any]:
        stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M%S")
        patch_id = f"{stamp}_architect_xo3_improvements"
        patch_root = PATCHSETS_DIR / patch_id
        changes_root = patch_root / "changes"
        _resolve_under_root(patch_root)
        changes_root.mkdir(parents=True, exist_ok=True)

        arch_target_rel = Path("01_CORE/system_map/system_architecture.json")
        plan_target_rel = Path("01_CORE/governor/improvement_plan.json")
        (changes_root / arch_target_rel).parent.mkdir(parents=True, exist_ok=True)
        (changes_root / plan_target_rel).parent.mkdir(parents=True, exist_ok=True)
        (changes_root / arch_target_rel).write_text(json.dumps(architecture, ensure_ascii=True, indent=2), encoding="utf-8")
        (changes_root / plan_target_rel).write_text(json.dumps(plan, ensure_ascii=True, indent=2), encoding="utf-8")

        manifest = {
            "id": patch_id,
            "scope_root": str(ROOT),
            "changes": [
                {"type": "write", "path": str(arch_target_rel).replace("/", "\\"), "sha256": "dynamic"},
                {"type": "write", "path": str(plan_target_rel).replace("/", "\\"), "sha256": "dynamic"},
            ],
            "rollback": True,
            "requires_approval": False,
        }
        (patch_root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=True, indent=2), encoding="utf-8")
        apply_script, rollback_script = self._build_patchset_scripts(patch_id)
        (patch_root / "apply.ps1").write_text(apply_script, encoding="utf-8")
        (patch_root / "rollback.ps1").write_text(rollback_script, encoding="utf-8")

        result = {
            "patch_id": patch_id,
            "path": str(patch_root),
            "files": [
                str((patch_root / "manifest.json").relative_to(ROOT)).replace("\\", "/"),
                str((patch_root / "apply.ps1").relative_to(ROOT)).replace("\\", "/"),
                str((patch_root / "rollback.ps1").relative_to(ROOT)).replace("\\", "/"),
            ],
        }
        self.logger_patch.info("patchset_generated patch_id=%s", patch_id)
        return result

    def _update_arch_status(self, architecture: dict[str, Any], audit: dict[str, Any], plan: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
        status = {
            "generated_at": _now(),
            "integration_target": "meta_governor_v2.py",
            "architecture_status": str(audit.get("status", "unknown")),
            "system_architecture_path": str(SYSTEM_ARCH_FILE),
            "system_audit_path": str(SYSTEM_AUDIT_FILE),
            "improvement_plan_path": str(IMPROVEMENT_PLAN_FILE),
            "latest_patchset": patch.get("patch_id", ""),
            "recommendation_count": len(plan.get("recommendations", [])),
        }
        self._write_json(ARCH_STATUS_FILE, status)
        return status

    def run_once(self) -> dict[str, Any]:
        self.loop_count += 1
        architecture = self.scan_architecture()
        audit = self.audit_architecture(architecture)
        plan = self.generate_improvement_plan(architecture, audit)
        patch = self.generate_patchset(architecture, plan)
        arch_status = self._update_arch_status(architecture, audit, plan, patch)
        result = {
            "ok": True,
            "loop_count": self.loop_count,
            "architecture_status": arch_status,
            "audit_status": audit.get("status", "unknown"),
            "patch_id": patch.get("patch_id", ""),
        }
        self.logger_actions.info("run_once complete loop=%s patch_id=%s", self.loop_count, patch.get("patch_id", ""))
        return result

    def loop(self, interval_seconds: int = 60, max_loops: int | None = None) -> None:
        executed = 0
        while True:
            _ = self.run_once()
            executed += 1
            if max_loops is not None and executed >= max_loops:
                break
            time.sleep(max(1, interval_seconds))


def main() -> None:
    parser = argparse.ArgumentParser(description="VO3LK3R Architect XO3")
    parser.add_argument("--once", action="store_true", help="Run one architecture cycle and exit")
    parser.add_argument("--interval", type=int, default=60, help="Loop sleep interval in seconds")
    parser.add_argument("--max-loops", type=int, default=0, help="Maximum loop count (0 = infinite)")
    args = parser.parse_args()

    architect = ArchitectXO3()
    if args.once:
        result = architect.run_once()
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return

    max_loops = args.max_loops if args.max_loops > 0 else None
    architect.loop(interval_seconds=args.interval, max_loops=max_loops)


if __name__ == "__main__":
    main()
