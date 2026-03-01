#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DEFAULT_REQUIRED = [
    "docs/runbooks/PHASE15_GO_NO_GO_2026-03-01.md",
    "docs/runbooks/PHASE15_ENTRY_GATE_SNAPSHOT_2026-03-01.json",
    "docs/runbooks/PHASE15_KPI_TARGETS_SNAPSHOT_2026-03-01.json",
    "docs/runbooks/PHASE15_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json",
    "docs/runbooks/PHASE15_RISK_REGISTER_AUTOMATION_SNAPSHOT_2026-03-01.json",
    "docs/runbooks/PHASE15_INCIDENT_RECOVERY_CROSSPHASE_SNAPSHOT_2026-03-01.json",
    "docs/runbooks/PHASE15_EVAL_PROFILE_LIFECYCLE_SNAPSHOT_2026-03-01.json",
    "docs/runbooks/PHASE15_CROSS_AGENT_SLO_BURNRATE_SNAPSHOT_2026-03-01.json",
    "governance/decisions.jsonl",
    "NEXT_10_TASKS.md",
    "STATUS_REPORT.md",
]
DEFAULT_OPTIONAL = [
    "reports/phase15/governance_dashboard_latest.json",
    "reports/phase15/risk_register_automation_latest.json",
    "reports/phase15/incident_recovery_crossphase_latest.json",
    "reports/phase15/eval_profile_lifecycle_latest.json",
    "reports/phase15/cross_agent_slo_burnrate_latest.json",
]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def _deterministic_zip(zip_path: Path, base_dir: Path) -> None:
    fixed_dt = (1980, 1, 1, 0, 0, 0)
    files = [p for p in sorted(base_dir.rglob("*")) if p.is_file()]
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in files:
            rel = p.relative_to(base_dir).as_posix()
            info = zipfile.ZipInfo(rel)
            info.date_time = fixed_dt
            info.compress_type = zipfile.ZIP_DEFLATED
            with p.open("rb") as fh:
                zf.writestr(info, fh.read())


def _copy_with_rel(repo_root: Path, rel_path: str, stage_root: Path) -> Path:
    src = (repo_root / rel_path).resolve()
    dest = (stage_root / rel_path).resolve()
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    return dest


def build_pack(
    *,
    repo_root: Path,
    required: list[str],
    optional: list[str],
    out_zip: Path,
) -> dict[str, Any]:
    stage_root = out_zip.parent / f"{out_zip.stem}__stage"
    if stage_root.exists():
        shutil.rmtree(stage_root)
    stage_root.mkdir(parents=True, exist_ok=True)

    copied: list[dict[str, Any]] = []
    missing_required: list[str] = []
    missing_optional: list[str] = []

    for rel in required:
        src = (repo_root / rel).resolve()
        if not src.exists():
            missing_required.append(rel)
            continue
        dest = _copy_with_rel(repo_root, rel, stage_root)
        copied.append({"path": rel, "bytes": dest.stat().st_size, "sha256": _sha256(dest), "required": True})

    for rel in optional:
        src = (repo_root / rel).resolve()
        if not src.exists():
            missing_optional.append(rel)
            continue
        dest = _copy_with_rel(repo_root, rel, stage_root)
        copied.append({"path": rel, "bytes": dest.stat().st_size, "sha256": _sha256(dest), "required": False})

    manifest = {
        "generated_at_utc": _utc_now(),
        "schema_version": "1.0",
        "pack_type": "phase15_release_readiness_compliance_evidence",
        "required_count": len(required),
        "optional_count": len(optional),
        "copied_count": len(copied),
        "missing_required": missing_required,
        "missing_optional": missing_optional,
        "files": copied,
    }
    inv = stage_root / "00_INDEX" / "inventory.json"
    inv.parent.mkdir(parents=True, exist_ok=True)
    inv.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    _deterministic_zip(out_zip, stage_root)
    manifest["zip_sha256"] = _sha256(out_zip)
    manifest["zip_bytes"] = out_zip.stat().st_size
    manifest["status"] = "PASS" if not missing_required else "FAIL"
    return manifest


def render_md(report: dict[str, Any], out_zip: Path) -> str:
    lines = [
        "# phase14 Release-Readiness Compliance Evidence Pack",
        "",
        f"- Generated (UTC): `{report['generated_at_utc']}`",
        f"- Status: `{report['status']}`",
        f"- ZIP: `{str(out_zip).replace('\\\\', '/')}`",
        f"- ZIP SHA256: `{report['zip_sha256']}`",
        f"- Copied Files: `{report['copied_count']}`",
        f"- Missing Required: `{len(report['missing_required'])}`",
        f"- Missing Optional: `{len(report['missing_optional'])}`",
        "",
    ]
    if report["missing_required"]:
        lines.append("## Missing Required")
        lines.append("")
        for item in report["missing_required"]:
            lines.append(f"- `{item}`")
        lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Build phase14 release-readiness compliance evidence pack.")
    p.add_argument("--repo-root", default=".")
    p.add_argument("--out-zip", default="reports/phase14/compliance_evidence_pack_latest.zip")
    p.add_argument("--out-json", default="reports/phase14/compliance_evidence_pack_latest.json")
    p.add_argument("--out-md", default="reports/phase14/compliance_evidence_pack_latest.md")
    p.add_argument("--strict", action="store_true", help="Exit 10 when required evidence is missing.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    repo_root = Path(args.repo_root).resolve()
    out_zip = Path(args.out_zip)
    report = build_pack(repo_root=repo_root, required=DEFAULT_REQUIRED, optional=DEFAULT_OPTIONAL, out_zip=out_zip)

    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_md.write_text(render_md(report, out_zip), encoding="utf-8")

    print(
        json.dumps(
            {"status": report["status"], "missing_required": len(report["missing_required"]), "zip_bytes": report["zip_bytes"]}
        )
    )
    if args.strict and report["status"] != "PASS":
        return 10
    return 0


if __name__ == "__main__":
    raise SystemExit(main())





