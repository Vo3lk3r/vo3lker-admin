import json
import subprocess
from pathlib import Path

def test_doctor_creates_summary():
    """Ensure the 'doctor' subcommand generates a valid DOCTOR_SUMMARY.json."""
    repo_root = Path(__file__).resolve().parents[1]
    output_dir = repo_root / "output"
    doctor_summary_path = output_dir / "DOCTOR_SUMMARY.json"

    # Remove existing summary if it exists
    if doctor_summary_path.exists():
        doctor_summary_path.unlink()

    # Run the 'doctor' subcommand
    subprocess.run([
        "pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass",
        "-File", str(repo_root / "vo3lkr.ps1"), "doctor"
    ], check=False)

    # Verify the summary file was created
    assert doctor_summary_path.exists(), "DOCTOR_SUMMARY.json was not created."

    # Validate the contents of the summary
    with open(doctor_summary_path, "r", encoding="utf-8") as f:
        summary = json.load(f)

    assert "timestamp" in summary, "Missing 'timestamp' in DOCTOR_SUMMARY.json."
    assert "repo_root" in summary, "Missing 'repo_root' in DOCTOR_SUMMARY.json."
    assert "status" in summary, "Missing 'status' in DOCTOR_SUMMARY.json."
    assert "checks" in summary, "Missing 'checks' in DOCTOR_SUMMARY.json."

def test_doctor_handles_no_patches():
    """Ensure the 'doctor' subcommand handles missing patches directory gracefully."""
    repo_root = Path(__file__).resolve().parents[1]
    patches_dir = repo_root / "patches"
    output_dir = repo_root / "output"
    doctor_summary_path = output_dir / "DOCTOR_SUMMARY.json"

    # Temporarily rename patches directory if it exists
    if patches_dir.exists():
        patches_dir.rename(patches_dir.with_suffix(".bak"))

    try:
        # Run the 'doctor' subcommand
        subprocess.run([
            "pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass",
            "-File", str(repo_root / "vo3lkr.ps1"), "doctor"
        ], check=False)

        # Verify the summary file was created
        assert doctor_summary_path.exists(), "DOCTOR_SUMMARY.json was not created."

        # Validate the contents of the summary
        with open(doctor_summary_path, "r", encoding="utf-8") as f:
            summary = json.load(f)

        assert "checks" in summary, "Missing 'checks' in DOCTOR_SUMMARY.json."
        assert isinstance(summary["checks"], list), "Expected 'checks' to be a list."
    finally:
        # Restore patches directory
        if patches_dir.with_suffix(".bak").exists():
            patches_dir.with_suffix(".bak").rename(patches_dir)
