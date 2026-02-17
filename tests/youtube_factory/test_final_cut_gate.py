from __future__ import annotations

from pathlib import Path

from tools.youtube_final_cut_gate import _build


def test_final_cut_gate_blocks_when_not_enough_approvals(tmp_path: Path) -> None:
    run1 = tmp_path / "r1"
    run2 = tmp_path / "r2"
    run1.mkdir()
    run2.mkdir()
    (run1 / "FINAL_CUT_CHECKLIST.md").write_text("# x", encoding="utf-8")
    (run1 / "FINAL_CUT_APPROVAL.json").write_text(
        '{"approved": true, "reviewer": "jan", "reviewed_at": "2026-01-01T00:00:00Z"}', encoding="utf-8"
    )
    (run2 / "FINAL_CUT_CHECKLIST.md").write_text("# x", encoding="utf-8")
    (run2 / "FINAL_CUT_APPROVAL.json").write_text(
        '{"approved": false, "reviewer": "", "reviewed_at": ""}', encoding="utf-8"
    )
    out = _build([run1, run2], min_rate=0.8)
    assert out["decision"] == "block"
    assert out["approved_runs"] == 1
