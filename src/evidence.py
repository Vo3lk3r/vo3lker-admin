from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            h.update(chunk)
    return h.hexdigest()


def write_manifest_for_path(
    *,
    target_path: Path,
    artifacts: list[Path] | None = None,
    context: dict[str, Any] | None = None,
    schema_version: str = "1.0",
    manifest_dir: Path | None = None,
    manifest_stem: str | None = None,
) -> tuple[Path, Path]:
    """Write an audit manifest for an arbitrary target path.

    By default, writes next to target_path using its stem:
    - <stem>.manifest.json
    - <stem>.manifest.sha256

    Optionally, you can set manifest_dir/manifest_stem to control where the
    manifest files are written and what they are named.
    """

    target_path = target_path.resolve()
    out_dir = (manifest_dir.resolve() if manifest_dir else target_path.parent)
    stem = manifest_stem or target_path.stem

    manifest_path = out_dir / f"{stem}.manifest.json"
    manifest_sha_path = out_dir / f"{stem}.manifest.sha256"

    paths = artifacts if artifacts is not None else [target_path]

    items: list[dict[str, Any]] = []
    for p in paths:
        p = p.resolve()
        items.append(
            {
                "name": p.name,
                "path": str(p),
                "bytes": p.stat().st_size if p.exists() else 0,
                "sha256": sha256_file(p) if p.exists() else "",
            }
        )

    payload: dict[str, Any] = {
        "schema_version": schema_version,
        "generated_at": datetime.now().isoformat(),
        "primary": {"name": target_path.name, "path": str(target_path)},
        "artifacts": items,
        "context": context or {},
    }

    manifest_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    manifest_sha_path.write_text(sha256_file(manifest_path) + "\n", encoding="utf-8")
    return manifest_path, manifest_sha_path


def write_manifest_for_primary(
    *,
    primary_path: Path,
    artifacts: list[Path],
    context: dict[str, Any] | None = None,
    schema_version: str = "1.0",
) -> tuple[Path, Path]:
    """Write an audit manifest next to a primary artifact.

    Creates two files next to primary_path:
    - <primary>.manifest.json
    - <primary>.manifest.sha256   (sha256 of the manifest json)

    The manifest includes sha256 + size for each artifact.
    """

    return write_manifest_for_path(
        target_path=primary_path,
        artifacts=artifacts,
        context=context,
        schema_version=schema_version,
    )
