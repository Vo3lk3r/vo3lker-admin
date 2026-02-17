#!/usr/bin/env python3
"""Validate enterprise operating model SSOT baseline artifacts."""

from __future__ import annotations

from pathlib import Path

import yaml

REQUIRED_FILES = [
    "docs/ssot/enterprise_operating_model_2026.yml",
    "docs/ssot/observability_slo_2026.yml",
    "docs/ssot/data_governance_2026.yml",
    "docs/ssot/secrets_lifecycle_2026.yml",
    "docs/ssot/dependency_governance_2026.yml",
    "docs/ssot/supply_chain_security_2026.yml",
    "docs/ssot/performance_engineering_2026.yml",
    "docs/ssot/disaster_recovery_2026.yml",
    "docs/ssot/incident_management_2026.yml",
    "docs/ssot/change_management_2026.yml",
    "docs/ssot/api_contract_governance_2026.yml",
    "docs/ssot/access_governance_2026.yml",
    "docs/ssot/finops_2026.yml",
    "docs/ssot/integration_tasks_2026.yml",
    "docs/runbooks/observability_service_degradation.md",
    "docs/runbooks/observability_latency_spike.md",
    "docs/runbooks/observability_error_rate_spike.md",
    "docs/policies/data_governance_request_flow.md",
    "docs/policies/secrets_rotation_playbook.md",
    "docs/policies/dependency_governance_policy.md",
    "docs/policies/supply_chain_security_policy.md",
    "docs/policies/release_supply_chain_checklist.md",
    "docs/policies/performance_review_playbook.md",
    "docs/policies/disaster_recovery_playbook.md",
    "docs/policies/incident_response_playbook.md",
    "docs/policies/incident_postmortem_template.md",
    "docs/policies/change_management_policy.md",
    "docs/policies/release_go_no_go_checklist.md",
    "docs/policies/api_contract_governance_policy.md",
    "docs/policies/api_deprecation_checklist.md",
    "docs/api/control_api_openapi.json",
    "docs/policies/access_governance_policy.md",
    "docs/policies/access_review_checklist.md",
    "docs/policies/finops_policy.md",
    "docs/policies/finops_review_checklist.md",
]


def load_yaml(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} is not a YAML object")
    return data


def validate_file(path: Path) -> list[str]:
    errors: list[str] = []
    if not path.exists():
        return [f"missing file: {path}"]
    if path.suffix.lower() in {".md", ".txt", ".json"}:
        return []
    try:
        data = load_yaml(path)
    except Exception as exc:
        return [f"invalid yaml: {path} ({exc})"]

    meta = data.get("meta")
    if not isinstance(meta, dict):
        errors.append(f"{path}: missing 'meta' object")
        return errors

    for key in ("year", "owner", "status", "last_updated", "source"):
        if key not in meta:
            errors.append(f"{path}: meta.{key} missing")
    return errors


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    errors: list[str] = []
    for rel in REQUIRED_FILES:
        errors.extend(validate_file(root / rel))

    tasks_path = root / "docs/ssot/integration_tasks_2026.yml"
    if tasks_path.exists():
        try:
            data = load_yaml(tasks_path)
            domains = data.get("domains")
            if not isinstance(domains, list):
                errors.append("docs/ssot/integration_tasks_2026.yml: domains must be a list")
            else:
                for domain in domains:
                    if not isinstance(domain, dict):
                        errors.append("docs/ssot/integration_tasks_2026.yml: domain entry must be an object")
                        continue
                    name = domain.get("name", "unknown")
                    tasks = domain.get("tasks")
                    if not isinstance(tasks, list):
                        errors.append(f"docs/ssot/integration_tasks_2026.yml: {name} tasks must be a list")
                        continue
                    if len(tasks) != 10:
                        errors.append(f"docs/ssot/integration_tasks_2026.yml: {name} must contain exactly 10 tasks")
                    for task in tasks:
                        if not isinstance(task, dict) or task.get("status") != "done":
                            errors.append(f"docs/ssot/integration_tasks_2026.yml: {name} has non-done task")
                            break
        except Exception as exc:
            errors.append(f"docs/ssot/integration_tasks_2026.yml: validation failed ({exc})")

    if errors:
        for err in errors:
            print(f"ERROR: {err}")
        print(f"FAILED: {len(errors)} validation error(s)")
        return 1

    print(f"OK: validated {len(REQUIRED_FILES)} operating model files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
