import subprocess
import json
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
    subprocess.check_call([
        "pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass",
        "-File", str(repo_root / "vo3lkr.ps1"), "doctor"
    ])

    # Verify the summary file was created
    assert doctor_summary_path.exists(), "DOCTOR_SUMMARY.json was not created."

    # Validate the contents of the summary
    with open(doctor_summary_path, "r", encoding="utf-8") as f:
        summary = json.load(f)

    assert "timestamp" in summary, "Missing 'timestamp' in DOCTOR_SUMMARY.json."
    assert "repoRoot" in summary, "Missing 'repoRoot' in DOCTOR_SUMMARY.json."
    assert "gitStatus" in summary, "Missing 'gitStatus' in DOCTOR_SUMMARY.json."
    assert "oversizedFiles" in summary, "Missing 'oversizedFiles' in DOCTOR_SUMMARY.json."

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
        subprocess.check_call([
            "pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass",
            "-File", str(repo_root / "vo3lkr.ps1"), "doctor"
        ])

        # Verify the summary file was created
        assert doctor_summary_path.exists(), "DOCTOR_SUMMARY.json was not created."

        # Validate the contents of the summary
        with open(doctor_summary_path, "r", encoding="utf-8") as f:
            summary = json.load(f)

        assert "oversizedFiles" in summary, "Missing 'oversizedFiles' in DOCTOR_SUMMARY.json."
        assert len(summary["oversizedFiles"]) == 0, "Expected no oversized files when patches directory is missing."
    finally:
        # Restore patches directory
        if patches_dir.with_suffix(".bak").exists():
            patches_dir.with_suffix(".bak").rename(patches_dir)
