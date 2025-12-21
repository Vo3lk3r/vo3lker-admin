import subprocess
from pathlib import Path


def test_daily_run_next_actions_has_entries(tmp_path):
    """Next Actions section must exist and not contain TODO placeholder."""

    repo_root = Path(__file__).resolve().parents[1]
    script = repo_root / "tools" / "daily_run.ps1"

    # Use a copy of registers in a temp root to avoid mutating real data
    temp_root = tmp_path / "repo"
    shutil_cmd = [
        "pwsh",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-Command",
        f"Copy-Item -Path '{repo_root}' -Destination '{temp_root}' -Recurse -Force"
    ]
    # Minimal copy via Python if PowerShell copy fails is overkill; rely on pwsh available in repo toolchain.
    subprocess.run(shutil_cmd, check=True)

    out = subprocess.run(
        [
            "pwsh",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(temp_root / "tools" / "daily_run.ps1"),
        ],
        capture_output=True,
        text=True,
        check=True,
        cwd=str(temp_root),
    )
    stdout = out.stdout
    assert "## Next Actions" in stdout
    assert "TODO: build a prioritized list" not in stdout
    # Ensure at least one bullet is present
    assert any(line.strip().startswith("- ") for line in stdout.splitlines()), "Next Actions should include bullets"
