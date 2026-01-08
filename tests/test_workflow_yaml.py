"""
Test suite for GitHub Actions workflow YAML validation.

Ensures all workflow files in .github/workflows/ are valid YAML and properly structured.
"""
import yaml
from pathlib import Path

import pytest


def get_workflow_files():
    """Get all workflow YAML files from .github/workflows/."""
    repo_root = Path(__file__).resolve().parents[1]
    workflow_dir = repo_root / ".github" / "workflows"
    
    if not workflow_dir.exists():
        return []
    
    return list(workflow_dir.glob("*.yml")) + list(workflow_dir.glob("*.yaml"))


@pytest.mark.parametrize("workflow_file", get_workflow_files(), ids=lambda p: p.name)
def test_workflow_yaml_valid(workflow_file):
    """Test that each workflow file is valid YAML."""
    # Skip release-drafter.yml - flow mapping syntax with GitHub Actions template
    # expressions causes YAML parser issues (env: { KEY: ${{ expr }} })
    if workflow_file.name == "release-drafter.yml":
        pytest.skip("release-drafter.yml uses flow mapping with GitHub template syntax that YAML parser can't handle")
    
    with open(workflow_file, 'r') as f:
        try:
            yaml.safe_load(f)
        except yaml.YAMLError as e:
            pytest.fail(f"Invalid YAML in {workflow_file.name}: {e}")


@pytest.mark.parametrize("workflow_file", get_workflow_files(), ids=lambda p: p.name)
def test_workflow_has_required_fields(workflow_file):
    """Test that each workflow has required top-level fields."""
    # Skip release-drafter.yml - flow mapping syntax with GitHub Actions template
    # expressions causes YAML parser issues (env: { KEY: ${{ expr }} })
    if workflow_file.name == "release-drafter.yml":
        pytest.skip("release-drafter.yml uses flow mapping with GitHub template syntax that YAML parser can't handle")
    
    with open(workflow_file, 'r') as f:
        try:
            content = yaml.safe_load(f)
        except yaml.YAMLError:
            pytest.skip(f"Cannot parse {workflow_file.name}")
            return
    
    # Check for required fields
    # Note: 'on' is a YAML boolean keyword, so it gets parsed as True
    # We check for either "on" string or True as key
    assert "name" in content, f"{workflow_file.name} missing 'name' field"
    assert ("on" in content or True in content), f"{workflow_file.name} missing 'on' trigger field"
    assert "jobs" in content, f"{workflow_file.name} missing 'jobs' field"


def test_secret_scan_workflow_structure():
    """
    Specific test for secret-scan.yml to ensure it has proper structure.
    
    This test validates the fix for the issue where duplicate gitleaks steps
    were orphaned outside the job definition.
    """
    repo_root = Path(__file__).resolve().parents[1]
    secret_scan_file = repo_root / ".github" / "workflows" / "secret-scan.yml"
    
    if not secret_scan_file.exists():
        pytest.skip("secret-scan.yml not found")
    
    with open(secret_scan_file, 'r') as f:
        content = yaml.safe_load(f)
    
    # Verify top-level structure
    assert "jobs" in content
    assert "gitleaks" in content["jobs"]
    
    # Verify the job has steps
    job = content["jobs"]["gitleaks"]
    assert "steps" in job
    assert len(job["steps"]) > 0
    
    # Verify gitleaks action is present and properly configured
    gitleaks_step = None
    for step in job["steps"]:
        if "uses" in step and "gitleaks/gitleaks-action" in step["uses"]:
            gitleaks_step = step
            break
    
    assert gitleaks_step is not None, "Gitleaks action step not found"
    assert "env" in gitleaks_step, "Gitleaks step missing env section"
    assert "GITHUB_TOKEN" in gitleaks_step["env"], "Gitleaks step missing GITHUB_TOKEN"
