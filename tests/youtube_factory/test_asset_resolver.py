from __future__ import annotations

from pathlib import Path

from youtube_factory.utils.assets import ensure_asset_tree


def test_asset_tree_creation(tmp_path: Path) -> None:
    dirs = ensure_asset_tree(tmp_path)
    assert "fonts" in dirs
    assert all(p.exists() for p in dirs.values())
