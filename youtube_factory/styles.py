from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any


def _load_profiles() -> dict[str, dict[str, Any]]:
    path = Path(__file__).resolve().parent / "config" / "style_profiles.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    return {str(k): dict(v) for k, v in data.items()}


def _load_overrides() -> dict[str, dict[str, Any]]:
    path = Path(__file__).resolve().parent / "config" / "benchmark_style_overrides.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {str(k): dict(v) for k, v in data.items()}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(dict(out[key]), value)
        else:
            out[key] = value
    return out


BASE_STYLE_PROFILES: dict[str, dict[str, Any]] = _load_profiles()
STYLE_OVERRIDES: dict[str, dict[str, Any]] = _load_overrides()


def _compose_profiles() -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for style, profile in BASE_STYLE_PROFILES.items():
        override = STYLE_OVERRIDES.get(style, {})
        out[style] = _deep_merge(profile, override)
    return out


STYLE_PROFILES: dict[str, dict[str, Any]] = _compose_profiles()


def get_style_profile(style: str) -> dict[str, Any]:
    if style not in STYLE_PROFILES:
        raise ValueError(f"Unsupported style: {style}")
    return STYLE_PROFILES[style]
