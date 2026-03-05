from __future__ import annotations

from pathlib import Path
from typing import Any


def _contains_traversal(raw_path: str) -> bool:
    normalized = raw_path.replace("/", "\\")
    parts = [part for part in normalized.split("\\") if part]
    return ".." in parts


def _is_within_root(root: Path, candidate: Path) -> bool:
    try:
        root_real = root.resolve(strict=True)
    except FileNotFoundError:
        root_real = root.resolve(strict=False)

    try:
        candidate_real = candidate.resolve(strict=False)
    except Exception:
        return False

    if candidate_real == root_real:
        return True
    return root_real in candidate_real.parents


def validate_path_against_root(path_value: str, sandbox_root: str) -> dict[str, Any]:
    if not isinstance(path_value, str) or not path_value.strip():
        return {"allowed": False, "reason": "empty_path"}

    raw_path = path_value.strip()
    if _contains_traversal(raw_path):
        return {"allowed": False, "reason": "path_traversal_detected"}

    root = Path(sandbox_root)
    candidate = Path(raw_path)
    if not candidate.is_absolute():
        candidate = root / candidate

    if not _is_within_root(root, candidate):
        return {"allowed": False, "reason": "outside_sandbox_root_or_symlink_escape"}

    return {
        "allowed": True,
        "reason": "path_allowed",
        "resolved_path": str(candidate.resolve(strict=False)),
    }
