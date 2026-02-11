#!/usr/bin/env python3
"""Generate a markdown dependency governance report from SSOT definitions."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import yaml


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    src = root / "docs/ssot/dependency_governance_2026.yml"
    dst = root / "output/audit/dependency_governance_report_2026.md"
    dst.parent.mkdir(parents=True, exist_ok=True)

    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    policy = data.get("policy", {})
    cve = policy.get("cve_sla", {})
    license_policy = data.get("license_policy", {})
    sbom = data.get("sbom", {})

    lines = [
        "# Dependency Governance Report 2026",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Policy",
        f"- lockfile_required: {policy.get('lockfile_required')}",
        f"- review_required_for_major_updates: {policy.get('review_required_for_major_updates')}",
        "",
        "## CVE SLA",
        f"- critical_days: {cve.get('critical_days')}",
        f"- high_days: {cve.get('high_days')}",
        f"- medium_days: {cve.get('medium_days')}",
        "",
        "## License Policy",
        f"- allowed: {', '.join(license_policy.get('allowed', []))}",
        f"- restricted: {', '.join(license_policy.get('restricted', []))}",
        f"- approval_required_for_restricted: {license_policy.get('approval_required_for_restricted')}",
        "",
        "## SBOM",
        f"- format: {sbom.get('format')}",
        f"- generation_cadence: {sbom.get('generation_cadence')}",
    ]

    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: wrote {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
