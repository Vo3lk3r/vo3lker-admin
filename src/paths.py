"""
Path utilities and masking for vo3lkr.
"""

from __future__ import annotations

from pathlib import Path
from typing import TypeVar

T = TypeVar("T")


def debug_paths_enabled() -> bool:
    """Check if debug paths are enabled via centralized config."""
    try:
        from src.config import get_settings

        return get_settings().debug_paths
    except Exception:
        # Fallback if config import fails
        return False


def redact_path_fields(
    *,
    path: Path,
    base: Path,
    debug: bool = False,
) -> dict[str, str]:
    """
    Redact sensitive path information.

    Args:
        path: Path to redact
        base: Base/repo root path
        debug: If True, include absolute paths for debugging

    Returns:
        Dictionary with redacted path variants
    """
    path = Path(path).resolve()
    base = Path(base).resolve()

    # Try to get relative path
    try:
        rel = path.relative_to(base)
        rel_str = str(rel).replace("\\", "/")
    except ValueError:
        rel_str = None

    result: dict[str, str] = {
        "path": rel_str or str(path.name),
        "path_rel": rel_str or "",
        "path_abs": str(path) if debug else "",
    }

    return result


def to_rel(path: Path | str, base: Path | str) -> str:
    """
    Convert path to relative string, with forward slashes.
    """
    p = Path(path).resolve()
    b = Path(base).resolve()
    try:
        return str(p.relative_to(b)).replace("\\", "/")
    except ValueError:
        return str(p).replace("\\", "/")


__all__ = [
    "debug_paths_enabled",
    "redact_path_fields",
    "to_rel",
]
