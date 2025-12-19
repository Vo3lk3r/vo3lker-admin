import subprocess
import sys
from pathlib import Path

def test_autopilot_dryrun():
    repo_root = Path(__file__).resolve().parents[1]
    cmd = [
        "pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass",
        "-File", str(repo_root / "vo3lkr.ps1"), "autopilot", "-DryRun"
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=repo_root)
    assert result.returncode == 0, f"DryRun should exit 0, got {result.returncode}"
    assert "[DRYRUN] Would run:" in result.stdout or "[DRYRUN] Would run:" in result.stderr, "DryRun output missing plan marker"
