from __future__ import annotations

from pathlib import Path

ASSET_DIRS = [
    "fonts",
    "brand",
    "broll",
    "sfx",
    "music",
    "templates",
]


def ensure_asset_tree(root: Path) -> dict[str, Path]:
    base = root / "assets"
    base.mkdir(parents=True, exist_ok=True)
    resolved: dict[str, Path] = {}
    for name in ASSET_DIRS:
        target = base / name
        target.mkdir(parents=True, exist_ok=True)
        resolved[name] = target
    return resolved
