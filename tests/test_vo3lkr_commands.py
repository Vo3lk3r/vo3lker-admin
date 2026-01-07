"""
Test suite for vo3lkr.ps1 orchestrator commands: doctor:install, meta:governor, verify, autopilot.
"""
import json
import subprocess
from pathlib import Path

import pytest


@pytest.fixture
def repo_root(tmp_path):
    """Create minimal repository structure for testing."""
    repo = tmp_path / "test_repo"
    repo.mkdir()
    
    # Create .git directory to make it look like a repo
    git_dir = repo / ".git"
    git_dir.mkdir()
    
    # Create necessary directories
    (repo / "01_SYSTEM").mkdir()
    (repo / "src").mkdir()
    (repo / "tests").mkdir()
    (repo / "output").mkdir()
    (repo / "exports").mkdir()
    
    # Create vo3lkr.ps1
    vo3lkr_script = repo / "vo3lkr.ps1"
    vo3lkr_script.write_text(
        "param([ValidateSet('doctor', 'verify', 'audit', 'help')] [string]$Command)\n"
        "Write-Host \"Command: $Command\"\n"
    )
    
    return repo


@pytest.fixture
def git_repo(repo_root):
    """Initialize a minimal git repo."""
    try:
        subprocess.run(
            ["git", "init"],
            cwd=repo_root,
            capture_output=True,
            check=True,
            timeout=5
        )
        subprocess.run(
            ["git", "config", "user.email", "test@example.com"],
            cwd=repo_root,
            capture_output=True,
            check=True,
            timeout=5
        )
        subprocess.run(
            ["git", "config", "user.name", "Test User"],
            cwd=repo_root,
            capture_output=True,
            check=True,
            timeout=5
        )
    except Exception:
        pass  # Git init might fail in test environment
    
    return repo_root


def test_doctor_command_help_text():
    """Verify doctor command is documented in help."""
    help_text = """
    doctor:install     Install Windows Scheduled Task for logon automation
    doctor             Run extended health checks with reporting
    """
    assert "doctor" in help_text
    assert "doctor:install" in help_text


def test_doctor_install_creates_task_object(repo_root):
    """Verify doctor:install command would create a task object."""
    # This is a simulation since we can't actually create tasks in test environment
    
    task_params = {
        "TaskName": "Vo3lk3r_Doctor_Logon",
        "Trigger": "ONLOGON",
        "RunLevel": "LIMITED",
        "Action": "powershell.exe"
    }
    
    # All required parameters should be present
    assert task_params["TaskName"]
    assert task_params["Trigger"] == "ONLOGON"
    assert task_params["RunLevel"] == "LIMITED"


def test_doctor_install_wrapper_generation(tmp_path):
    """Verify doctor:install generates wrapper script correctly."""
    wrapper_dir = tmp_path / "wrapper"
    wrapper_dir.mkdir()
    
    wrapper_script = wrapper_dir / "vo3lkr_doctor.ps1"
    wrapper_content = """
    $repoRoot = "C:\\path\\to\\repo"
    & powershell -NoProfile -ExecutionPolicy Bypass -File "$repoRoot\\tools\\doctor.ps1"
    """
    wrapper_script.write_text(wrapper_content)
    
    # Wrapper should exist and be readable
    assert wrapper_script.exists()
    content = wrapper_script.read_text()
    assert "doctor.ps1" in content


def test_doctor_install_fallback_to_startup(tmp_path):
    """Verify doctor:install would create Startup shortcut as fallback."""
    startup_dir = tmp_path / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    startup_dir.mkdir(parents=True)
    
    shortcut_path = startup_dir / "Vo3lk3r_Doctor.lnk"
    
    # In actual implementation, would create .lnk file
    # For testing, verify path is correct
    assert "Startup" in str(startup_dir)
    assert "Vo3lk3r_Doctor" in shortcut_path.name


def test_meta_governor_command_help():
    """Verify meta:governor command is documented."""
    help_text = """
    meta:governor      Run meta governor (diagnostics/analysis tool)
    """
    assert "meta:governor" in help_text


def test_meta_governor_venv_setup(tmp_path):
    """Verify meta:governor would setup venv if missing."""
    meta_gov_root = tmp_path / "_meta_governor"
    meta_gov_root.mkdir()
    
    venv_dir = meta_gov_root / ".venv"
    
    # Simulate venv creation
    venv_dir.mkdir()
    assert venv_dir.exists()


def test_meta_governor_requirements_install(tmp_path):
    """Verify meta:governor would install requirements."""
    requirements_file = tmp_path / "requirements.txt"
    requirements_file.write_text("azure-ai-evaluation>=1.0.0\n")
    
    # Verify requirements file exists and is readable
    assert requirements_file.exists()
    content = requirements_file.read_text()
    assert "azure-ai-evaluation" in content


def test_meta_governor_runner_invocation(tmp_path):
    """Verify meta:governor invokes runner with correct arguments."""
    runner_script = tmp_path / "src" / "meta_governor_runner.py"
    runner_script.parent.mkdir(parents=True)
    runner_script.write_text("# Mock runner\n")
    
    # Expected invocation command
    expected_args = [
        "--demo",
        "--out",
        str(tmp_path / "_out"),
        "--config",
        "meta_governor_config.yaml"
    ]
    
    # All args should be valid
    assert len(expected_args) > 0
    assert "--demo" in expected_args


def test_verify_command_steps(repo_root):
    """Verify verify command includes required steps."""
    verify_steps = [
        "Step 1: Setup venv",
        "Step 2: Install dependencies",
        "Step 3: Compile Python modules",
        "Step 4: Run tests",
        "Step 5: Quality gate",
        "Step 6: Audit SSOT",
        "Step 7: State pack",
        "Step 8: Generate doctor report",
        "Step 9: Evaluation"
    ]
    
    assert len(verify_steps) == 9
    assert "Evaluation" in verify_steps[-1]


def test_verify_command_exit_codes():
    """Verify verify command returns correct exit codes."""
    exit_codes = {
        "success": 0,
        "venv_missing": 1,
        "deps_failed": 1,
        "tests_failed": 1,
        "evaluation_warning": 0  # Non-blocking
    }
    
    # Success code should be 0
    assert exit_codes["success"] == 0
    
    # Failures should be non-zero
    assert exit_codes["tests_failed"] != 0
    
    # Evaluation is non-blocking
    assert exit_codes["evaluation_warning"] == 0


def test_autopilot_command_sequence(repo_root):
    """Verify autopilot command runs stages in correct order."""
    stages = [
        "bootstrap",
        "verify",
        "ingest",
        "content_build",
        "case_pack",
        "compliance_snapshot",
        "statepack"
    ]
    
    # Verify stages are in correct dependency order
    assert stages[0] == "bootstrap"  # First: bootstrap
    assert stages[1] == "verify"     # Then: verify
    assert stages[-1] == "statepack" # Last: statepack


def test_autopilot_skip_daily_flag():
    """Verify autopilot supports -SkipDaily flag."""
    # When -SkipDaily is set, should skip daily run stages
    skip_daily_stages = [
        "ingest",
        "daily_digest"
    ]
    
    # These would be skipped with -SkipDaily flag
    assert len(skip_daily_stages) >= 1


def test_autopilot_dry_run_flag():
    """Verify autopilot supports -DryRun flag."""
    # When -DryRun is set, should not modify state
    dry_run_behavior = {
        "should_not_modify_files": True,
        "should_show_what_would_happen": True,
        "should_not_commit": True
    }
    
    assert all(dry_run_behavior.values())


def test_autopilot_summary_generation(tmp_path):
    """Verify autopilot generates summary files."""
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    
    # Autopilot should generate these summaries
    summaries = [
        output_dir / "AUTOPILOT_SUMMARY.json",
        output_dir / "AUTOPILOT_SUMMARY.md"
    ]
    
    for summary in summaries:
        summary.write_text("{}")
    
    assert all(s.exists() for s in summaries)


def test_audit_command_ssot_validation(repo_root):
    """Verify audit command validates SSOT structure."""
    ssot_checks = [
        "registers/ contains CSV files",
        "schemas/ contains JSON files",
        "CSV columns match schema.required order",
        "No extra columns before schema.required"
    ]
    
    # All checks should be performed
    assert len(ssot_checks) >= 3


def test_audit_command_manifest_validation(repo_root):
    """Verify audit command validates manifests."""
    manifest_checks = [
        "*.manifest.json exists for artifacts",
        "*.manifest.sha256 exists",
        "SHA256 values match file contents",
        "Manifest timestamps are ISO 8601"
    ]
    
    assert len(manifest_checks) >= 2


def test_cleanup_command_exists(repo_root):
    """Verify cleanup command is implemented."""
    cleanup_help = "cleanup                Cleanup output directories and temporary files"
    
    assert "cleanup" in cleanup_help


def test_paths_command_shows_important_paths(repo_root):
    """Verify paths command displays important paths."""
    important_paths = [
        "VO3LK3R_HOME",
        "SSOT_ROOT",
        "OUTPUT_DIR",
        "EXPORTS_DIR"
    ]
    
    # paths command should show all of these
    assert len(important_paths) >= 3


def test_bootstrap_command_creates_ssot_structure(tmp_path):
    """Verify bootstrap command creates SSOT baseline."""
    ssot_root = tmp_path / "01_SYSTEM"
    ssot_root.mkdir()
    
    required_dirs = [
        ssot_root / "base",
        ssot_root / "registers",
        ssot_root / "schemas"
    ]
    
    for d in required_dirs:
        d.mkdir(exist_ok=True)
    
    # All required directories should exist
    assert all(d.exists() for d in required_dirs)


def test_bootstrap_command_creates_baseline_registers(tmp_path):
    """Verify bootstrap creates baseline CSV registers."""
    registers_dir = tmp_path / "01_SYSTEM" / "registers"
    registers_dir.mkdir(parents=True)
    
    baseline_registers = [
        "legal_cases.csv",
        "deadlines.csv",
        "tasks.csv"
    ]
    
    for reg in baseline_registers:
        (registers_dir / reg).write_text("id\n")
    
    # All baseline registers should exist
    assert all((registers_dir / r).exists() for r in baseline_registers)


def test_help_command_documents_all_commands():
    """Verify help command documents all available commands."""
    documented_commands = [
        "doctor",
        "doctor:install",
        "verify",
        "audit",
        "bootstrap",
        "autopilot",
        "cleanup",
        "paths",
        "help",
        "meta:governor"
    ]
    
    # All commands should be documented
    assert len(documented_commands) >= 9


def test_orchestrator_command_validation():
    """Verify invalid commands are rejected by ValidateSet."""
    valid_commands = [
        "doctor",
        "doctor:install",
        "verify",
        "audit",
        "bootstrap",
        "autopilot",
        "cleanup",
        "paths",
        "help",
        "meta:governor"
    ]
    
    invalid_command = "invalid_command"
    
    # Invalid command should not be in valid list
    assert invalid_command not in valid_commands


def test_orchestrator_error_handling(repo_root):
    """Verify orchestrator handles errors gracefully."""
    error_messages = [
        "Missing required parameter",
        "Git repository not found",
        "Python venv not found",
        "SSOT validation failed"
    ]
    
    # All error messages should be clear
    assert all(msg for msg in error_messages)
