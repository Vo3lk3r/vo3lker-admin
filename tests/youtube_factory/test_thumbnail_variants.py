from __future__ import annotations

from pathlib import Path

from youtube_factory.visuals.engine import build_thumbnail_variants


def test_thumbnail_variants_select_best(tmp_path: Path) -> None:
    result = build_thumbnail_variants(
        tmp_path, title="KI Prozesse einfach erklärt", style="tech_authority", keep_candidates=True
    )
    assert result["selected_variant"] in {1, 2, 3}
    assert Path(str(result["selected_path"])).exists()
    candidates = result["candidates"]
    assert len(candidates) == 3
    assert all(Path(str(item["path"])).exists() for item in candidates)
