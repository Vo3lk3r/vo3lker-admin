from __future__ import annotations

from pathlib import Path

from src.automation import run_automation


def test_run_automation_reports_permission_error(tmp_path, monkeypatch):
    input_dir = tmp_path / "inputs"
    input_dir.mkdir()
    bad_file = input_dir / "bad.txt"
    bad_file.write_text("content", encoding="utf-8")

    original_read_text = Path.read_text

    def fake_read_text(self, *args, **kwargs):
        if self == bad_file:
            raise PermissionError("blocked")
        return original_read_text(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", fake_read_text)

    out_dir = tmp_path / "reports"
    rc = run_automation(project_root=tmp_path, input_path_str=str(input_dir), output_dir_str=str(out_dir))

    assert rc == 2
    reports = sorted(out_dir.glob("report_*.txt"))
    assert reports, "Expected a per-file report to be written for the skipped file"
    content = reports[0].read_text(encoding="utf-8")
    assert "Skip reason" in content


def test_run_automation_success_path(tmp_path):
    input_dir = tmp_path / "inputs"
    input_dir.mkdir()
    ok_file = input_dir / "ok.txt"
    ok_file.write_text("hello", encoding="utf-8")

    out_dir = tmp_path / "reports"
    rc = run_automation(project_root=tmp_path, input_path_str=str(input_dir), output_dir_str=str(out_dir))

    assert rc == 0
    reports = sorted(out_dir.glob("report_*.txt"))
    assert reports, "Expected a per-file success report to be written"
    report_text = reports[0].read_text(encoding="utf-8")
    assert "OK" in report_text
