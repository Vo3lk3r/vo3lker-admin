import subprocess
import sys
from pathlib import Path

from src.version import __version__


def test_version_import():
    """Ensure version can be imported and follows SemVer-ish format."""
    assert __version__
    parts = __version__.split(".")
    assert len(parts) >= 3, f"Version {__version__} should be X.Y.Z"


def test_version_consistency():
    """Ensure pyproject.toml matches src.version."""
    root = Path(__file__).parent.parent
    pyproject = root / "pyproject.toml"
    if pyproject.exists():
        content = pyproject.read_text(encoding="utf-8")
        found = False
        for line in content.splitlines():
            if line.strip().startswith("version ="):
                toml_version = line.split("=")[1].strip().strip('"').strip("'")
                assert toml_version == __version__
                found = True
                break
        assert found, "Could not find version in pyproject.toml"


def test_cli_help():
    """Smoke test: Ensure CLI help command runs without error."""
    cmd = [sys.executable, "-m", "src.automation", "--help"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    assert result.returncode == 0
    assert "usage:" in result.stdout
    assert "--input" in result.stdout


def test_cli_version():
    """Smoke test: Ensure CLI version command runs and outputs correct version."""
    cmd = [sys.executable, "-m", "src.automation", "--version"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    assert result.returncode == 0
    # argparse output for version goes to stdout usually, sometimes stderr depending on python version
    output = result.stdout + result.stderr
    assert __version__ in output


def test_cli_fail_no_config():
    """Smoke test: Ensure CLI fails with expected code when args missing."""
    cmd = [sys.executable, "-m", "src.automation"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    assert result.returncode != 0
    # argparse exit code for error is 2
    assert result.returncode == 2
    assert "error" in result.stderr.lower() or "error" in result.stdout.lower()


def test_cli_dry_run(tmp_path):
    """Smoke test: Ensure dry-run works with minimal valid args."""
    input_file = tmp_path / "input.txt"
    input_file.write_text("test data")
    out_dir = tmp_path / "output"

    cmd = [sys.executable, "-m", "src.automation", "--input", str(input_file), "--out", str(out_dir), "--dry-run"]
    result = subprocess.run(cmd, capture_output=True, text=True)

    # Debug info if failed
    if result.returncode != 0:
        print(f"STDOUT: {result.stdout}")
        print(f"STDERR: {result.stderr}")

    assert result.returncode == 0
