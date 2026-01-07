"""
Evidence and manifest management for vo3lkr case packing.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable


def sha256_file(path: Path) -> str:
    """
    Calculate SHA256 hash of a file.
    
    Args:
        path: Path to file to hash
        
    Returns:
        Hexadecimal SHA256 hash string (64 characters)
    """
    h = hashlib.sha256()
    try:
        with Path(path).open("rb") as f:
            while chunk := f.read(8192):
                h.update(chunk)
    except Exception:
        return ""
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
    
    # Compute SHA256 of target
    target_sha = sha256_file(target_path)
    target_bytes = target_path.stat().st_size if target_path.exists() else 0
    
    # Build manifest payload
    manifest_payload = {
        "schema_version": "1.0",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "target": {
            "path": str(target_path.relative_to(target_path.parent.parent) if target_path.parent.parent.exists() else target_path.name),
            "sha256": target_sha,
            "bytes": target_bytes,
        },
        "artifacts": [
            {
                "path": str(a.name if isinstance(a, Path) else a),
                "sha256": sha256_file(Path(a)) if isinstance(a, (Path, str)) else "",
                "bytes": Path(a).stat().st_size if isinstance(a, (Path, str)) and Path(a).exists() else 0,
            }
            for a in artifacts
        ],
        "context": context,
    }
    
    # Write manifest.json
    manifest_json = manifest_dir / f"{manifest_stem}.manifest.json"
    manifest_json.write_text(
        json.dumps(manifest_payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8"
    )
    
    # Write manifest.sha256
    manifest_sha = manifest_dir / f"{manifest_stem}.manifest.sha256"
    manifest_sha.write_text(
        sha256_file(manifest_json) + "\n",
        encoding="utf-8"
    )
    
    return manifest_json


__all__ = [
    "sha256_file",
    "write_manifest_for_path",
]
