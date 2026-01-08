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
        assert rc == 10, f"Expected denylist to reject {rel} with exit code 10 (COMPLIANCE_ERROR)"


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


def test_io_error_skips_file_and_continues(tmp_path, monkeypatch):
    root = tmp_path
    data_dir = root / "data"
    out_dir = root / "reports_io"
    data_dir.mkdir(parents=True, exist_ok=True)

    good = data_dir / "good.txt"
    bad = data_dir / "bad.txt"
    good.write_text("ok", encoding="utf-8")
    bad.write_text("fail", encoding="utf-8")

    real_read_text = Path.read_text

    def fake_read_text(self: Path, *args, **kwargs):
        if self.name == "bad.txt":
            raise PermissionError("denied")
        return real_read_text(self, *args, **kwargs)

    monkeypatch.setattr("src.automation.Path.read_text", fake_read_text)
    rc = run_automation(
        project_root=root,
        input_path_str=str(data_dir),
        output_dir_str=str(out_dir),
    )

    assert rc == 2, "Expected partial success exit code when a file is skipped"

    reports = list(out_dir.glob("report_*.txt"))
    assert len(reports) == 2, "Both files should yield reports (OK + skipped)"
    skipped_reports = [p for p in reports if "bad" in p.stem]
    assert skipped_reports, "Skipped file should still produce a report"
    content = skipped_reports[0].read_text(encoding="utf-8")
    # The error report should contain the FileAccessError wrapper message
    assert "Skip reason:" in content and ("FileAccessError" in content or "Permiss" in content.lower())
