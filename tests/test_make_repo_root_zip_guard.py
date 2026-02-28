from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest


def test_make_repo_root_zip_blocks_reports_outdir() -> None:
    pwsh = shutil.which("pwsh") or shutil.which("powershell")
    if not pwsh:
        pytest.skip("PowerShell is not available in PATH")

    repo_root = Path(__file__).resolve().parents[1]
    script = repo_root / "tools" / "make_repo_root_zip.ps1"
    assert script.exists()

    result = subprocess.run(
        [
            pwsh,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script),
            "-OutDir",
            r"reports\unsafe_statepack_out",
            "-Prefix",
            "TEST_BLOCK",
        ],
        cwd=repo_root,
        capture_output=True,
        text=True,
        timeout=30,
    )

    combined = f"{result.stdout}\n{result.stderr}"
    assert result.returncode != 0
    assert "Refusing OutDir under reports/" in combined
