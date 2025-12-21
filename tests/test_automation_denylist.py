from pathlib import Path

from src.automation import run_automation


def test_directory_denylist_rejects_generated_dirs(tmp_path):
    root = tmp_path
    out_dir = root / "reports"
    excluded = [
        "output",
        "out",
        "backup/subdir",
        ".venv",
        "__pycache__/nested",
        ".git/hooks",
    ]

    for rel in excluded:
        target = root / rel
        target.mkdir(parents=True, exist_ok=True)
        # place a txt to prove it would be processed without the denylist
        (target / "sample.txt").write_text("deny", encoding="utf-8")
        rc = run_automation(
            project_root=root,
            input_path_str=str(target),
            output_dir_str=str(out_dir),
        )
        assert rc == 1, f"Expected denylist to reject {rel}"


def test_directory_denylist_allows_regular_input(tmp_path):
    root = tmp_path
    data_dir = root / "data"
    out_dir = root / "reports_ok"
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "ok.txt").write_text("ok", encoding="utf-8")

    rc = run_automation(
        project_root=root,
        input_path_str=str(data_dir),
        output_dir_str=str(out_dir),
    )
    assert rc == 0
    reports = list(out_dir.glob("report_*.txt"))
    assert reports, "Expected a report to be written for allowed directory input"
