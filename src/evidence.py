"""
Evidence and manifest management for vo3lkr case packing.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path
from typing import Any

from src.errors import ErrorContext, FileAccessError, FileNotFoundError_

# Optional: Use hash cache for performance (disabled via config)
try:
    from src.config import get_settings
    from src.hash_cache import sha256_file_cached

    _CACHE_ENABLED = not get_settings().no_cache
except Exception:
    _CACHE_ENABLED = False


def sha256_file(path: Path) -> str:
    """
    Calculate SHA256 hash of a file (cached if enabled).

    Uses content-addressable cache keyed by (path, mtime, size).
    Caching can be disabled via: VO3LK3R_NO_CACHE=1

    Args:
        path: Path to file to hash

    Returns:
        Hexadecimal SHA256 hash string (64 characters)

    Performance:
        - Cache hit: ~100x faster than re-hashing
        - Typical hit rate: 80-90% on repeated runs

    Raises:
        FileNotFoundError_: If file does not exist
    """
    path_obj = Path(path)

    # Check file exists
    if not path_obj.exists():
        raise FileNotFoundError_(
            str(path_obj),
            expected_description="for hashing",
            context=ErrorContext(
                file_path="evidence.py", function_name="sha256_file", affected_data={"path": str(path_obj)}
            ),
        )

    # Use cached version if available
    if _CACHE_ENABLED:
        try:
            return sha256_file_cached(path_obj)
        except Exception:
            pass  # Fall through to uncached

    # Fallback: uncached hash computation
    h = hashlib.sha256()
    try:
        with path_obj.open("rb") as f:
            while chunk := f.read(8192):
                h.update(chunk)
    except Exception as e:
        raise FileAccessError(
            str(path_obj),
            operation="read",
            reason=str(e),
            context=ErrorContext(
                file_path="evidence.py", function_name="sha256_file", affected_data={"path": str(path_obj)}
            ),
        ) from e
    return h.hexdigest()


def write_manifest_for_path(
    *,
    target_path: Path,
    artifacts: Iterable[Path],
    context: dict[str, Any] | None = None,
    manifest_dir: Path | None = None,
    manifest_stem: str | None = None,
) -> Path:
    """
    Write manifest JSON and SHA256 files for evidence artifacts.

    Args:
        target_path: Path to the target artifact
        artifacts: List of artifact paths to include in manifest
        context: Optional context dictionary (case_id, kind, etc.)
        manifest_dir: Directory for manifest files (default: parent of target_path)
        manifest_stem: Stem for manifest files (default: target_path.stem)

    Returns:
        Path to created manifest.json file
    """
    target_path = Path(target_path).resolve()
    context = context or {}

    if manifest_dir is None:
        manifest_dir = target_path.parent
    else:
        manifest_dir = Path(manifest_dir).resolve()

    manifest_dir.mkdir(parents=True, exist_ok=True)

    if manifest_stem is None:
        manifest_stem = target_path.stem

    # repo_root = Path(__file__).resolve().parents[1]
    # debug = debug_paths_enabled()

    # Compute SHA256 of target
    target_sha = sha256_file(target_path)
    target_bytes = target_path.stat().st_size if target_path.exists() else 0

    # Build manifest payload
    # Use file mtime for determinism across runs (prevents timestamp-only hash drift).
    generated_at = datetime.fromtimestamp(target_path.stat().st_mtime).isoformat(timespec="seconds")
    manifest_payload = {
        "schema_version": "1.0",
        "generated_at": generated_at,
        "target": {
            "path": str(
                target_path.relative_to(target_path.parent.parent)
                if target_path.parent.parent.exists()
                else target_path.name
            ),
            "sha256": target_sha,
            "bytes": target_bytes,
        },
        "artifacts": [
            {
                "path": str(a.name if isinstance(a, Path) else a),
                "sha256": sha256_file(Path(a)) if isinstance(a, Path | str) else "",
                "bytes": Path(a).stat().st_size if isinstance(a, Path | str) and Path(a).exists() else 0,
            }
            for a in artifacts
        ],
        "context": context,
    }

    # Write manifest.json
    manifest_json = manifest_dir / f"{manifest_stem}.manifest.json"
    manifest_json.write_text(json.dumps(manifest_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Write manifest.sha256
    manifest_sha = manifest_dir / f"{manifest_stem}.manifest.sha256"
    manifest_sha.write_text(sha256_file(manifest_json) + "\n", encoding="utf-8")

    return manifest_json


# Alias for primary artifact manifest generation
write_manifest_for_primary = write_manifest_for_path


__all__ = [
    "sha256_file",
    "write_manifest_for_path",
    "write_manifest_for_primary",
]
