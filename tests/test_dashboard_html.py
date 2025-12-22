import subprocess
from pathlib import Path

def test_dashboard_always_writes_html(tmp_path):
    """Dashboard must always write HTML, even if LAST_SUMMARY.json is missing."""
    repo_root = Path(__file__).resolve().parents[1]
    out_dir = repo_root / "output" / "autopilot_scheduled"
    dash_path = out_dir / "LAST_DASHBOARD.html"
    summary_path = out_dir / "LAST_SUMMARY.json"

    # Remove summary if it exists
    if summary_path.exists():
        summary_path.unlink()
    if dash_path.exists():
        dash_path.unlink()

    # Run dashboard script
    subprocess.check_call([
        "pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass",
        "-File", str(repo_root / "tools" / "autopilot_dashboard.ps1"),
        "-RepoRoot", str(repo_root)
    ])

    assert dash_path.exists(), "Dashboard did not write HTML file."
    html = dash_path.read_text(encoding="utf-8")
    assert "No summary yet" in html or "missing" in html.lower(), "Dashboard HTML does not show missing summary message."
