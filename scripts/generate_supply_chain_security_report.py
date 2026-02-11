#!/usr/bin/env python3
"""Generate a markdown supply chain security report from SSOT definitions."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import yaml


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    src = root / "docs/ssot/supply_chain_security_2026.yml"
    dst = root / "output/audit/supply_chain_security_report_2026.md"
    dst.parent.mkdir(parents=True, exist_ok=True)

    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    controls = data.get("controls", {})
    framework = data.get("framework", {})
    verification = data.get("verification", {})
    tools = verification.get("tools", {})

    lines = [
        "# Supply Chain Security Report 2026",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Controls",
        f"- artifact_signing_required: {controls.get('artifact_signing_required')}",
        f"- provenance_attestation_required: {controls.get('provenance_attestation_required')}",
        f"- trusted_publishers_only: {controls.get('trusted_publishers_only')}",
        "",
        "## Framework",
        f"- slsa_target_level: {framework.get('slsa_target_level')}",
        f"- attestations: {', '.join(framework.get('attestations', []))}",
        "",
        "## Verification",
        f"- on_release: {verification.get('on_release')}",
        f"- block_if_unverified: {verification.get('block_if_unverified')}",
        f"- sbom_tool: {tools.get('sbom')}",
        f"- vulnerability_scan_tool: {tools.get('vulnerability_scan')}",
    ]

    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: wrote {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
