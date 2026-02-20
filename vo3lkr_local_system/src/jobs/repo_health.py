"""Repo health job: drift check + guardian planning/scan summary."""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path
from typing import Any

import yaml


def _load_yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _run_cmd(args: list[str], cwd: Path) -> dict[str, Any]:
    started = time.perf_counter()
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=False)
    duration_ms = int((time.perf_counter() - started) * 1000)
    return {
        "cmd": args,
        "code": p.returncode,
        "ok": p.returncode == 0,
        "duration_ms": duration_ms,
        "stdout": (p.stdout or "").strip(),
        "stderr": (p.stderr or "").strip(),
    }


def _guardian_status_path(repo_root: Path) -> Path:
    day = time.strftime("%Y-%m-%d")
    return repo_root / "logs" / "gitguardian_autopilot" / "status" / f"{day}__status.json"


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _write_manual_gate(manual_root: Path, payload: dict[str, Any]) -> Path:
    task_id = f"repo-health-{int(time.time())}"
    d = manual_root / task_id
    d.mkdir(parents=True, exist_ok=True)
    (d / "APPROVE.txt").write_text("PENDING\n", encoding="utf-8")
    (d / "SUMMARY.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return d


def run_job_once(base_dir: Path = Path("vo3lkr_local_system"), repo_root: Path = Path(".")) -> dict[str, Any]:
    cfg_dir = base_dir / "config"
    paths = _load_yaml(cfg_dir / "paths.yml").get("paths", {})
    manual_review_root = Path(paths.get("manual_review", str(base_dir / "out/_MANUAL_REVIEW")))
    logs_root = Path(paths.get("logs", str(base_dir / "logs")))
    audit_dir = logs_root / "audit"
    audit_dir.mkdir(parents=True, exist_ok=True)
    manual_review_root.mkdir(parents=True, exist_ok=True)

    drift = _run_cmd(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            "scripts/drift_guard_run_once.ps1",
            "-DryRun",
            "-SkipExcludeUpdate",
        ],
        cwd=repo_root,
    )
    plan = _run_cmd(["python", "tools/gitguardian_autopilot/guardian.py", "plan"], cwd=repo_root)
    scan = _run_cmd(["python", "tools/gitguardian_autopilot/guardian.py", "scan"], cwd=repo_root)

    guardian_status = _load_json(_guardian_status_path(repo_root))
    blockers = guardian_status.get("planung", {}).get("blocker", [])
    secret_findings = guardian_status.get("secret_findings", [])
    ok = drift["ok"] and plan["ok"] and scan["ok"]
    requires_manual = bool(blockers) or len(secret_findings) > 0

    summary = {
        "job": "repo_health",
        "ts": int(time.time()),
        "ok": ok,
        "requires_manual_gate": requires_manual,
        "blockers": len(blockers),
        "secret_findings": len(secret_findings),
        "commands": {"drift_guard_dry_run": drift, "guardian_plan": plan, "guardian_scan": scan},
        "guardian_status": {
            "modus": guardian_status.get("modus"),
            "ergebnis": guardian_status.get("ergebnis"),
            "risiko": guardian_status.get("risiko"),
            "blocker": blockers,
            "secret_findings_count": len(secret_findings),
        },
    }

    manual_dir = None
    if requires_manual:
        manual_dir = _write_manual_gate(manual_review_root, summary)
        summary["manual_review_dir"] = manual_dir.as_posix()

    out = audit_dir / "repo_health_last.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "job": "repo_health",
        "ok": drift["ok"] and plan["ok"] and scan["ok"],
        "requires_manual_gate": requires_manual,
        "blockers": len(blockers),
        "secret_findings": len(secret_findings),
        "audit_file": out.as_posix(),
        "manual_review_dir": summary.get("manual_review_dir"),
    }
