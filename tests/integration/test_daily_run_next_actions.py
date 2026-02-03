import shutil
import subprocess
from pathlib import Path


def test_daily_run_next_actions_has_entries(tmp_path):
    """Next Actions section must exist and not contain TODO placeholder."""

    repo_root = Path(__file__).resolve().parents[2]
    script = repo_root / "tools" / "daily_run.ps1"

    # Use a minimal copy to avoid mutating real data and to keep the test fast.
    temp_root = tmp_path / "repo"
    temp_root.mkdir(parents=True, exist_ok=True)

    (temp_root / "tools").mkdir(parents=True, exist_ok=True)
    shutil.copy2(script, temp_root / "tools" / "daily_run.ps1")

    for rel in ("01_SYSTEM/base", "01_SYSTEM/registers"):
        src = repo_root / rel
        if src.exists():
            shutil.copytree(src, temp_root / rel, dirs_exist_ok=True)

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
    marker = "DAILY_REPORT_PATH="
    report_lines = [line for line in stdout.splitlines() if line.startswith(marker)]
    assert report_lines, "daily_run.ps1 did not emit DAILY_REPORT_PATH"
    report_path = Path(report_lines[-1].split("=", 1)[1].strip())
    report_text = report_path.read_text(encoding="utf-8")
    assert "## Next Actions" in report_text
    assert "TODO: build a prioritized list" not in report_text
    # Ensure at least one bullet is present
    assert any(line.strip().startswith("- ") for line in report_text.splitlines()), (
        "Next Actions should include bullets"
    )
