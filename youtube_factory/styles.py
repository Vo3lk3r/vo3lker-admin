from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _load_profiles() -> dict[str, dict[str, Any]]:
    path = Path(__file__).resolve().parent / "config" / "style_profiles.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    return {str(k): dict(v) for k, v in data.items()}


STYLE_PROFILES: dict[str, dict[str, Any]] = _load_profiles()


def get_style_profile(style: str) -> dict[str, Any]:
    if style not in STYLE_PROFILES:
        raise ValueError(f"Unsupported style: {style}")
    return STYLE_PROFILES[style]
