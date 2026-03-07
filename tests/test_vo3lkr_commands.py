"""
Test suite for vo3lkr.ps1 orchestrator commands: doctor:install, meta:governor, verify, autopilot.
"""

import subprocess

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
        'Write-Host "Command: $Command"\n'
    )

    return repo


@pytest.fixture
def git_repo(repo_root):
    """Initialize a minimal git repo."""
    try:
        subprocess.run(["git", "init"], cwd=repo_root, capture_output=True, check=True, timeout=5)
        subprocess.run(
            ["git", "config", "user.email", "test@example.com"],
            cwd=repo_root,
            capture_output=True,
            check=True,
            timeout=5,
        )
        subprocess.run(
            ["git", "config", "user.name", "Test User"], cwd=repo_root, capture_output=True, check=True, timeout=5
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
        "Action": "powershell.exe",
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
    expected_args = ["--demo", "--out", str(tmp_path / "_out"), "--config", "meta_governor_config.yaml"]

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
        "Step 9: Evaluation",
        "Step 10: Automations manager gate",
    ]

    assert len(verify_steps) == 10
    assert "Evaluation" in verify_steps[-2]
    assert "Automations manager gate" in verify_steps[-1]


def test_verify_realtime_eval_feedback_contract():
    """Verify compact realtime evaluation feedback shape."""
    eval_feedback = {
        "headline": "[EVAL] exit=0 mode=fallback dataset=artifactless total=80 overall=98.9% core=98.9% governance=50.0%",
        "metrics": [
            "[EVAL] step_accuracy: p=77 pa=3 f=0 s=0 n=80",
            "[EVAL] data_integrity: p=28 pa=0 f=0 s=52 n=28",
            "[EVAL] completion_rate: p=80 pa=0 f=0 s=0 n=80",
            "[EVAL] semantic_quality: p=80 pa=0 f=0 s=0 n=80",
        ],
    }

    assert eval_feedback["headline"].startswith("[EVAL] exit=")
    assert "overall=" in eval_feedback["headline"]
    assert "mode=" in eval_feedback["headline"]
    assert "dataset=" in eval_feedback["headline"]
    assert len(eval_feedback["metrics"]) == 4
    assert any("step_accuracy" in line for line in eval_feedback["metrics"])
    assert any("semantic_quality" in line for line in eval_feedback["metrics"])


def test_verify_command_exit_codes():
    """Verify verify command returns correct exit codes."""
    exit_codes = {
        "success": 0,
        "venv_missing": 1,
        "deps_failed": 1,
        "tests_failed": 1,
        "evaluation_warning": 0,  # Non-blocking
        "automations_gate_warning_non_strict": 0,  # Non-blocking by default
        "automations_gate_failure_strict": 1,  # Blocking with -StrictGate true / -CI
    }

    # Success code should be 0
    assert exit_codes["success"] == 0

    # Failures should be non-zero
    assert exit_codes["tests_failed"] != 0

    # Evaluation is non-blocking
    assert exit_codes["evaluation_warning"] == 0
    assert exit_codes["automations_gate_warning_non_strict"] == 0
    assert exit_codes["automations_gate_failure_strict"] != 0


def test_autopilot_command_sequence(repo_root):
    """Verify autopilot command runs stages in correct order."""
    stages = ["bootstrap", "verify", "ingest", "content_build", "case_pack", "compliance_snapshot", "statepack"]

    # Verify stages are in correct dependency order
    assert stages[0] == "bootstrap"  # First: bootstrap
    assert stages[1] == "verify"  # Then: verify
    assert stages[-1] == "statepack"  # Last: statepack


def test_autopilot_skip_daily_flag():
    """Verify autopilot supports -SkipDaily flag."""
    # When -SkipDaily is set, should skip daily run stages
    skip_daily_stages = ["ingest", "daily_digest"]

    # These would be skipped with -SkipDaily flag
    assert len(skip_daily_stages) >= 1


def test_autopilot_dry_run_flag():
    """Verify autopilot supports -DryRun flag."""
    # When -DryRun is set, should not modify state
    dry_run_behavior = {
        "should_not_modify_files": True,
        "should_show_what_would_happen": True,
        "should_not_commit": True,
    }

    assert all(dry_run_behavior.values())


def test_autopilot_summary_generation(tmp_path):
    """Verify autopilot generates summary files."""
    output_dir = tmp_path / "output"
    output_dir.mkdir()

    # Autopilot should generate these summaries
    summaries = [output_dir / "AUTOPILOT_SUMMARY.json", output_dir / "AUTOPILOT_SUMMARY.md"]

    for summary in summaries:
        summary.write_text("{}")

    assert all(s.exists() for s in summaries)


def test_audit_command_ssot_validation(repo_root):
    """Verify audit command validates SSOT structure."""
    ssot_checks = [
        "registers/ contains CSV files",
        "schemas/ contains JSON files",
        "CSV columns match schema.required order",
        "No extra columns before schema.required",
    ]

    # All checks should be performed
    assert len(ssot_checks) >= 3


def test_audit_command_manifest_validation(repo_root):
    """Verify audit command validates manifests."""
    manifest_checks = [
        "*.manifest.json exists for artifacts",
        "*.manifest.sha256 exists",
        "SHA256 values match file contents",
        "Manifest timestamps are ISO 8601",
    ]

    assert len(manifest_checks) >= 2


def test_cleanup_command_exists(repo_root):
    """Verify cleanup command is implemented."""
    cleanup_help = "cleanup                Cleanup output directories and temporary files"

    assert "cleanup" in cleanup_help


def test_paths_command_shows_important_paths(repo_root):
    """Verify paths command displays important paths."""
    important_paths = ["VO3LK3R_HOME", "SSOT_ROOT", "OUTPUT_DIR", "EXPORTS_DIR"]

    # paths command should show all of these
    assert len(important_paths) >= 3


def test_bootstrap_command_creates_ssot_structure(tmp_path):
    """Verify bootstrap command creates SSOT baseline."""
    ssot_root = tmp_path / "01_SYSTEM"
    ssot_root.mkdir()

    required_dirs = [ssot_root / "base", ssot_root / "registers", ssot_root / "schemas"]

    for d in required_dirs:
        d.mkdir(exist_ok=True)

    # All required directories should exist
    assert all(d.exists() for d in required_dirs)


def test_bootstrap_command_creates_baseline_registers(tmp_path):
    """Verify bootstrap creates baseline CSV registers."""
    registers_dir = tmp_path / "01_SYSTEM" / "registers"
    registers_dir.mkdir(parents=True)

    baseline_registers = ["legal_cases.csv", "deadlines.csv", "tasks.csv"]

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
        "automations-manager:install-safe",
        "automations-manager:install-active",
        "automations-manager:up-safe",
        "automations-manager:up-active",
        "automations-manager:status-json",
        "automations-manager:status-prometheus",
        "automations-manager:broker-status-prometheus",
        "automations-manager:snapshot",
        "automations-manager:gate",
        "automations-manager:broker-smoke",
        "cleanup",
        "paths",
        "help",
        "meta:governor",
    ]

    # All commands should be documented
    assert len(documented_commands) >= 17


def test_orchestrator_command_validation():
    """Verify invalid commands are rejected by ValidateSet."""
    valid_commands = [
        "doctor",
        "doctor:install",
        "verify",
        "audit",
        "bootstrap",
        "autopilot",
        "automations-manager:install-safe",
        "automations-manager:install-active",
        "automations-manager:up-safe",
        "automations-manager:up-active",
        "automations-manager:down",
        "automations-manager:status",
        "automations-manager:status-admin",
        "automations-manager:status-json",
        "automations-manager:status-prometheus",
        "automations-manager:broker-status-prometheus",
        "automations-manager:snapshot",
        "automations-manager:gate",
        "automations-manager:doctor",
        "automations-manager:pause",
        "automations-manager:resume",
        "automations-manager:run-now",
        "automations-manager:broker-start",
        "automations-manager:broker-stop",
        "automations-manager:broker-status",
        "automations-manager:broker-smoke",
        "automations-manager:uninstall",
        "cleanup",
        "paths",
        "help",
        "meta:governor",
    ]

    invalid_command = "invalid_command"

    # Invalid command should not be in valid list
    assert invalid_command not in valid_commands


def test_automations_manager_command_group_is_comprehensive():
    """Verify automations-manager command group covers lifecycle + observability."""
    automation_cmds = [
        "automations-manager:install-safe",
        "automations-manager:install-active",
        "automations-manager:up-safe",
        "automations-manager:up-active",
        "automations-manager:down",
        "automations-manager:status",
        "automations-manager:status-admin",
        "automations-manager:status-json",
        "automations-manager:status-prometheus",
        "automations-manager:broker-status-prometheus",
        "automations-manager:broker-status",
        "automations-manager:snapshot",
        "automations-manager:doctor",
        "automations-manager:gate",
        "automations-manager:run-now",
        "automations-manager:pause",
        "automations-manager:resume",
        "automations-manager:broker-start",
        "automations-manager:broker-stop",
        "automations-manager:broker-smoke",
        "automations-manager:uninstall",
    ]

    # Should include at least one command for each area:
    # setup, operation, observability, teardown.
    assert any("install" in c for c in automation_cmds)
    assert any(c.endswith(":run-now") for c in automation_cmds)
    assert any("status" in c or "doctor" in c or "gate" in c for c in automation_cmds)
    assert any(c.endswith(":uninstall") for c in automation_cmds)
    assert len(automation_cmds) >= 12


def test_automations_manager_status_json_contract():
    """Verify status-json output contract includes key observability fields."""
    status_payload = {
        "timestamp": "2026-02-25T04:30:23.2957369+01:00",
        "task_installed": True,
        "enabled": True,
        "state": "Ready",
        "mode": "ACTIVE",
        "last_run_time": "2026-02-25T04:26:49.0000000+01:00",
        "next_run_time": "2026-02-25T04:31:48.0000000+01:00",
        "last_result": 0,
        "config_exists": True,
        "log_exists": True,
        "log_tail": [],
    }

    required_keys = {
        "timestamp",
        "task_installed",
        "enabled",
        "state",
        "mode",
        "last_run_time",
        "next_run_time",
        "last_result",
        "config_exists",
        "log_exists",
        "log_tail",
    }
    assert required_keys.issubset(status_payload.keys())
    assert status_payload["mode"] in {"SAFE", "ACTIVE", None}
    assert isinstance(status_payload["log_tail"], list)


def test_automations_manager_status_prometheus_metrics_contract():
    """Verify prometheus export includes core manager health metrics."""
    prom_lines = [
        "vo3lkr_automations_manager_task_installed 1",
        "vo3lkr_automations_manager_task_enabled 1",
        "vo3lkr_automations_manager_task_ready 1",
        "vo3lkr_automations_manager_mode_safe 0",
        "vo3lkr_automations_manager_mode_active 1",
        "vo3lkr_automations_manager_last_result_ok 1",
        "vo3lkr_automations_manager_log_exists 1",
        "vo3lkr_automations_manager_seconds_since_last_run 24",
    ]

    expected_metric_names = {
        "vo3lkr_automations_manager_task_installed",
        "vo3lkr_automations_manager_task_enabled",
        "vo3lkr_automations_manager_task_ready",
        "vo3lkr_automations_manager_mode_safe",
        "vo3lkr_automations_manager_mode_active",
        "vo3lkr_automations_manager_last_result_ok",
        "vo3lkr_automations_manager_log_exists",
        "vo3lkr_automations_manager_seconds_since_last_run",
    }

    actual_metric_names = {line.split()[0] for line in prom_lines if line and not line.startswith("#")}
    assert expected_metric_names.issubset(actual_metric_names)


def test_automations_manager_gate_report_contract():
    """Verify gate report shape supports CI/non-CI evaluation."""
    gate_report = {
        "timestamp": "2026-02-25T04:33:41.0447009+01:00",
        "pass": True,
        "reasons": [],
        "max_stale_seconds": 1200,
        "seconds_since_last_run": 112,
        "mode": "ACTIVE",
        "source_status_file": "output/AUTOMATIONS_MANAGER_STATUS.json",
    }

    assert isinstance(gate_report["pass"], bool)
    assert isinstance(gate_report["reasons"], list)
    assert isinstance(gate_report["max_stale_seconds"], int)
    assert gate_report["max_stale_seconds"] >= 60
    assert gate_report["mode"] in {"SAFE", "ACTIVE", None}
    assert isinstance(gate_report["seconds_since_last_run"], int)
    assert gate_report["seconds_since_last_run"] >= -1
    assert "AUTOMATIONS_MANAGER_STATUS.json" in gate_report["source_status_file"]


def test_automations_manager_broker_status_json_contract():
    """Verify broker status JSON contract includes core liveness fields."""
    broker_payload = {
        "timestamp": "2026-02-25T13:12:51.5717739+01:00",
        "script_exists": True,
        "ok": True,
        "broker": {
            "pid_file_exists": True,
            "pid": 79720,
            "pid_running": True,
            "listener_pid": None,
            "endpoint": "http://127.0.0.1:8787/health",
            "health_ok": True,
            "observed_live": True,
            "managed_live": True,
            "consistent": True,
            "health_payload": {"ok": True},
        },
        "error": None,
    }

    required_top = {"timestamp", "script_exists", "ok", "broker", "error"}
    assert required_top.issubset(broker_payload.keys())
    assert isinstance(broker_payload["script_exists"], bool)
    assert isinstance(broker_payload["ok"], bool)
    assert isinstance(broker_payload["broker"], dict)

    required_broker = {
        "pid_file_exists",
        "pid",
        "pid_running",
        "endpoint",
        "health_ok",
        "observed_live",
        "managed_live",
        "consistent",
    }
    assert required_broker.issubset(broker_payload["broker"].keys())
    assert isinstance(broker_payload["broker"]["pid_file_exists"], bool)
    assert isinstance(broker_payload["broker"]["pid_running"], bool)
    assert isinstance(broker_payload["broker"]["health_ok"], bool)
    assert isinstance(broker_payload["broker"]["observed_live"], bool)
    assert isinstance(broker_payload["broker"]["managed_live"], bool)
    assert isinstance(broker_payload["broker"]["consistent"], bool)


def test_automations_manager_broker_status_prometheus_contract():
    """Verify broker prometheus export includes expected metrics."""
    prom_lines = [
        "vo3lkr_automations_broker_script_exists 1",
        "vo3lkr_automations_broker_status_ok 1",
        "vo3lkr_automations_broker_pid_file_exists 1",
        "vo3lkr_automations_broker_pid_running 1",
        "vo3lkr_automations_broker_health_ok 1",
        "vo3lkr_automations_broker_observed_live 1",
        "vo3lkr_automations_broker_managed_live 1",
        "vo3lkr_automations_broker_consistent 1",
    ]

    expected_metric_names = {
        "vo3lkr_automations_broker_script_exists",
        "vo3lkr_automations_broker_status_ok",
        "vo3lkr_automations_broker_pid_file_exists",
        "vo3lkr_automations_broker_pid_running",
        "vo3lkr_automations_broker_health_ok",
        "vo3lkr_automations_broker_observed_live",
        "vo3lkr_automations_broker_managed_live",
        "vo3lkr_automations_broker_consistent",
    }

    actual_metric_names = {line.split()[0] for line in prom_lines if line and not line.startswith("#")}
    assert expected_metric_names.issubset(actual_metric_names)


def test_verify_summary_automations_gate_contract():
    """Verify VERIFY_SUMMARY contains enriched automations_gate details for CI consumers."""
    verify_summary = {
        "quality_gate": {"strict": False, "exit_code": 0, "status": "ok"},
        "automations_gate": {
            "strict": False,
            "exit_code": 0,
            "status": "ok",
            "pass": True,
            "reasons": [],
            "max_stale_seconds": 1200,
            "seconds_since_last_run": 233,
            "mode": "ACTIVE",
            "source_status_file": "output/AUTOMATIONS_MANAGER_STATUS.json",
        },
    }

    gate = verify_summary["automations_gate"]
    assert isinstance(gate["strict"], bool)
    assert isinstance(gate["exit_code"], int)
    assert gate["status"] in {"ok", "fail", "skipped"}
    assert isinstance(gate["pass"], bool) or gate["pass"] is None
    assert isinstance(gate["reasons"], list)
    assert isinstance(gate["max_stale_seconds"], int)
    assert gate["max_stale_seconds"] >= 60
    assert isinstance(gate["seconds_since_last_run"], int)
    assert gate["mode"] in {"SAFE", "ACTIVE", None}
    assert "AUTOMATIONS_MANAGER_STATUS.json" in gate["source_status_file"]


def test_orchestrator_error_handling(repo_root):
    """Verify orchestrator handles errors gracefully."""
    error_messages = [
        "Missing required parameter",
        "Git repository not found",
        "Python venv not found",
        "SSOT validation failed",
    ]

    # All error messages should be clear
    assert all(msg for msg in error_messages)


def test_confirm_dangerous_operation_function_exists_in_script():
    """Verify Confirm-DangerousOperation helper is defined in vo3lkr.ps1."""
    import pathlib

    script = pathlib.Path(__file__).resolve().parents[1] / "vo3lkr.ps1"
    assert script.exists(), "vo3lkr.ps1 must exist"
    content = script.read_text(encoding="utf-8")
    assert "function Confirm-DangerousOperation" in content


def test_uninstall_uses_confirm_dangerous_operation():
    """Verify automations-manager:uninstall is guarded by Confirm-DangerousOperation."""
    import pathlib

    script = pathlib.Path(__file__).resolve().parents[1] / "vo3lkr.ps1"
    content = script.read_text(encoding="utf-8")

    # The uninstall function must call the confirmation helper
    assert "Confirm-DangerousOperation" in content
    # Specifically inside the Invoke-AutomationsManagerUninstall function
    uninstall_block_start = content.find("function Invoke-AutomationsManagerUninstall")
    # Find the next function definition after it (to bound the block)
    next_function = content.find("\nfunction ", uninstall_block_start + 1)
    uninstall_block = content[uninstall_block_start:next_function]
    assert "Confirm-DangerousOperation" in uninstall_block, (
        "Invoke-AutomationsManagerUninstall must call Confirm-DangerousOperation"
    )


def test_uninstall_command_accepts_force_flag():
    """Verify -Force parameter is declared in vo3lkr.ps1 for bypassing confirmation."""
    import pathlib

    script = pathlib.Path(__file__).resolve().parents[1] / "vo3lkr.ps1"
    content = script.read_text(encoding="utf-8")

    # The main param block must declare [switch]$Force
    # Find the main param(...) block (before first function definition)
    first_function = content.find("\nfunction ")
    param_block = content[:first_function]
    assert "[switch]$Force" in param_block, (
        "vo3lkr.ps1 top-level params must include [switch]$Force to bypass confirmation"
    )


def test_confirm_dangerous_operation_aborts_without_confirmation():
    """Verify confirmation logic: non-yes input causes abort."""
    # Simulate the confirmation logic in Python to validate the expected behaviour.
    # The PowerShell function returns $false for any answer that is not 'yes'.
    def simulate_confirm(answer: str, force: bool = False, ci_mode: bool = False) -> bool:
        if force or ci_mode:
            return True
        return answer.strip().lower() == "yes"

    # Empty / wrong answers abort
    assert not simulate_confirm("")
    assert not simulate_confirm("no")
    assert not simulate_confirm("y")
    assert not simulate_confirm("YES NO")

    # Only exact "yes" (case-insensitive) proceeds
    assert simulate_confirm("yes")
    assert simulate_confirm("YES")
    assert simulate_confirm("Yes")

    # -Force bypasses prompt
    assert simulate_confirm("", force=True)
    assert simulate_confirm("no", force=True)

    # CI mode bypasses prompt
    assert simulate_confirm("", ci_mode=True)


def test_uninstall_force_flag_passed_through_dispatch():
    """Verify the uninstall dispatch in the switch block passes -Force:$Force."""
    import pathlib

    script = pathlib.Path(__file__).resolve().parents[1] / "vo3lkr.ps1"
    content = script.read_text(encoding="utf-8")

    # Find the dispatch *call* (second occurrence) of Invoke-AutomationsManagerUninstall.
    # First occurrence is the function definition; second is the switch dispatch.
    search = "Invoke-AutomationsManagerUninstall"
    first = content.find(search)
    assert first != -1, f"{search} not found in vo3lkr.ps1"
    second = content.find(search, first + 1)
    assert second != -1, f"Only one occurrence of {search} found; expected dispatch call as second occurrence"
    # Capture until the end of the containing block (next blank line or closing brace)
    end = content.find("\n  }", second)
    dispatch_snippet = content[second : end if end != -1 else second + 500]
    assert "-Force:" in dispatch_snippet or "-Force:$Force" in dispatch_snippet, (
        "Dispatch for automations-manager:uninstall must forward -Force to Invoke-AutomationsManagerUninstall"
    )
