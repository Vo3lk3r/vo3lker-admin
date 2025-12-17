from __future__ import annotations

import os
from pathlib import Path


def debug_paths_enabled() -> bool:
    """Return True if absolute paths should be included for local debugging."""

    raw = (os.environ.get("VO3LK3R_DEBUG_PATHS") or "").strip().lower()
    return raw in {"1", "true", "yes", "on"}


def to_rel(path: Path, base: Path) -> str:
    """Convert a path to a deterministic, portable relative representation.

    If the path cannot be made relative to base (different drive, outside base, etc.),
    fall back to the file name.
    """

    p = path.resolve()
    b = base.resolve()
    try:
        rel = p.relative_to(b)
        return rel.as_posix()
    except Exception:
        return p.name


def maybe_abs(path: Path, debug: bool) -> str | None:
    if not debug:
        return None
    try:
        return str(path.resolve())
    except Exception:
        return str(path)


def redact_path_fields(*, path: Path, base: Path, debug: bool) -> dict[str, str]:
    """Return the standardized redacted path fields.

    - path: privacy-safe (same as path_rel)
    - path_rel: relative to base when possible
    - path_abs: absolute path only when debug enabled
    """

    rel = to_rel(path, base)
    out: dict[str, str] = {"path": rel, "path_rel": rel}
    abs_path = maybe_abs(path, debug)
    if abs_path is not None:
        out["path_abs"] = abs_path
    return out
