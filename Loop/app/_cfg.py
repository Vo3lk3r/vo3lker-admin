from __future__ import annotations

import json
from pathlib import Path

PACK_ROOT = Path(__file__).resolve().parents[1]
CFG_DIR = PACK_ROOT / "config"


def load_json(name: str) -> dict:
    return json.loads((CFG_DIR / name).read_text(encoding="utf-8"))


def repo_root(paths: dict) -> Path:
    return Path(paths["repo_root"])
