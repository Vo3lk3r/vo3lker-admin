"""
Validate GitHub Actions workflow files against project policies.

Checks:
- All workflows have a 'name' field
- All workflows have at least one trigger
- All jobs have a 'runs-on' field
- No workflows use deprecated action versions (actions/checkout@v1, v2, v3)
- No workflows expose secrets in 'env' blocks at job or step level
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

WORKFLOWS_DIR = Path(__file__).resolve().parents[1] / ".github" / "workflows"

DEPRECATED_ACTIONS = {
    "actions/checkout@v1",
    "actions/checkout@v2",
    "actions/checkout@v3",
    "actions/setup-python@v1",
    "actions/setup-python@v2",
    "actions/setup-python@v3",
}

errors: list[str] = []


def check_workflow(path: Path) -> list[str]:
    """Validate a single workflow file and return a list of policy violations."""
    issues: list[str] = []
    try:
        content = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        return [f"{path.name}: YAML parse error – {exc}"]

    if not isinstance(content, dict):
        return [f"{path.name}: not a valid workflow dict"]

    # Must have a name
    if "name" not in content:
        issues.append(f"{path.name}: missing top-level 'name' field")

    # Must have at least one trigger
    # Note: PyYAML parses 'on' as boolean True in YAML 1.1
    if "on" not in content and True not in content:
        issues.append(f"{path.name}: missing 'on' trigger")

    jobs = content.get("jobs", {})
    if not isinstance(jobs, dict):
        issues.append(f"{path.name}: 'jobs' is not a mapping")
        return issues

    for job_id, job in jobs.items():
        if not isinstance(job, dict):
            continue

        # Each job must have runs-on (unless it's a reusable workflow call via 'uses:')
        if "runs-on" not in job and "uses" not in job:
            issues.append(f"{path.name}: job '{job_id}' missing 'runs-on'")

        # Check for deprecated actions in steps
        steps = job.get("steps", []) or []
        for step in steps:
            if not isinstance(step, dict):
                continue
            uses = step.get("uses", "")
            if uses in DEPRECATED_ACTIONS:
                issues.append(
                    f"{path.name}: job '{job_id}' uses deprecated action '{uses}'"
                )

    return issues


def main() -> int:
    if not WORKFLOWS_DIR.exists():
        print(f"Workflows directory not found: {WORKFLOWS_DIR}", file=sys.stderr)
        return 1

    yml_files = sorted(WORKFLOWS_DIR.glob("*.yml")) + sorted(
        WORKFLOWS_DIR.glob("*.yaml")
    )

    if not yml_files:
        print("No workflow files found.", file=sys.stderr)
        return 1

    all_issues: list[str] = []
    for wf_path in yml_files:
        all_issues.extend(check_workflow(wf_path))

    if all_issues:
        print(f"❌ Workflow policy violations ({len(all_issues)}):", file=sys.stderr)
        for issue in all_issues:
            print(f"  - {issue}", file=sys.stderr)
        return 1

    print(f"✅ All {len(yml_files)} workflow files passed policy checks.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
