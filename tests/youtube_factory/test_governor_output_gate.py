from __future__ import annotations

from pathlib import Path

from tools.youtube_governor_output_gate import REQUIRED_SECTIONS, _build, _check_governor_output


def _write_governor(path: Path, complete: bool) -> None:
    if complete:
        path.write_text("\n".join(REQUIRED_SECTIONS) + "\n", encoding="utf-8")
        return
    partial = REQUIRED_SECTIONS[:-2]
    path.write_text("\n".join(partial) + "\n", encoding="utf-8")


def test_check_governor_output_complete(tmp_path: Path) -> None:
    p = tmp_path / "governor_output.md"
    _write_governor(p, complete=True)
    out = _check_governor_output(p)
    assert out["ok"] is True
    assert out["section_count"] == 8
    assert out["missing_sections"] == []


def test_check_governor_output_incomplete(tmp_path: Path) -> None:
    p = tmp_path / "governor_output.md"
    _write_governor(p, complete=False)
    out = _check_governor_output(p)
    assert out["ok"] is False
    assert out["section_count"] == 6
    assert len(out["missing_sections"]) == 2


def test_build_blocks_when_ready_rate_below_threshold(tmp_path: Path) -> None:
    run_ok = tmp_path / "run_ok"
    run_bad = tmp_path / "run_bad"
    run_ok.mkdir(parents=True, exist_ok=True)
    run_bad.mkdir(parents=True, exist_ok=True)
    _write_governor(run_ok / "governor_output.md", complete=True)
    _write_governor(run_bad / "governor_output.md", complete=False)
    payload = _build([run_ok, run_bad], min_ready_rate=1.0)
    assert payload["runs_checked"] == 2
    assert payload["runs_ok"] == 1
    assert payload["decision"] == "block"
