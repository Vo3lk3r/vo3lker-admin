import subprocess
import json
from pathlib import Path

def test_exitcode_propagation_and_summary():
    """Test: External failure must propagate exit code and summary must include failure_step/message/command."""
    repo_root = Path(__file__).resolve().parents[1]
    output_dir = repo_root / "output"
    summary_path = output_dir / "AUTOPILOT_SUMMARY.json"

    # Simuliere einen Fehler: Führe autopilot mit absichtlich ungültigem Parameter aus
    result = subprocess.run([
        "pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass",
        "-File", str(repo_root / "vo3lkr.ps1"), "autopilot", "-Verify", "-Smoke", "-CI", "-Limit", "1", "-CaseId", "FAIL_TEST", "-UnknownFlag"
    ], cwd=str(repo_root), capture_output=True, text=True)

    # ExitCode muss ungleich 0 sein
    assert result.returncode != 0, "Failure did not propagate exit code!"

    # Summary muss Fehler dokumentieren
    if summary_path.exists():
        with open(summary_path, encoding="utf-8") as f:
            summary = json.load(f)
        assert any(k in summary for k in ("failure_step", "failure_message", "failure_command")), "Summary does not include failure info!"
    else:
        # Wenn kein Summary geschrieben wurde, ist das auch ein Fehler
        assert False, "AUTOPILOT_SUMMARY.json not written after failure!"
