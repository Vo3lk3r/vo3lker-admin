import hashlib
import os
from datetime import datetime
from pathlib import Path

from src.config import settings
from src.errors import ErrorContext, ExitCode, FileAccessError


def normalize_rel(path: Path, base: Path) -> str:
    rel = os.path.relpath(str(path), str(base))
    rel = rel.replace("\\", "/")
    if rel in (".", ""):
        return "."
    if "/" not in rel:
        rel = f"./{rel}"
    return rel


def build_inventory(folder: Path, base: Path, debug_paths: bool = False) -> dict:
    entries = []
    max_mtime = None
    for root, dirs, files in os.walk(folder):
        # Exclude noise dirs
        dirs[:] = [d for d in dirs if d not in settings.denylist]
        for fname in files:
            if fname in settings.denylist or any(fname.endswith(ext) for ext in settings.denylist_ext):
                continue
            fpath = Path(root) / fname
            rel = normalize_rel(fpath, base)
            if not debug_paths and (os.path.isabs(rel) or ".." in rel):
                continue
            try:
                size = fpath.stat().st_size
                mtime = fpath.stat().st_mtime
                with open(fpath, "rb") as f:
                    sha = hashlib.sha256(f.read()).hexdigest()
            except (PermissionError, OSError) as e:
                # FAIL-FAST: Enforce governance gate on read errors (Exit 10)
                ctx = ErrorContext(
                    file_path=str(fpath),
                    function_name="build_inventory",
                    original_exception=e,
                    affected_data={"rel_path": rel},
                )
                raise FileAccessError(
                    f"Inventory build failed: Cannot read {fpath}",
                    operation="read_bytes",
                    reason=str(e),
                    context=ctx,
                    exit_code=ExitCode.COMPLIANCE_ERROR,
                ) from e

            kind = fpath.suffix.lstrip(".") if fpath.suffix else "file"
            entries.append(
                {
                    "path_rel": rel,
                    "bytes": size,
                    "sha256": sha,
                    "kind": kind,
                }
            )
            if mtime is not None:
                max_mtime = mtime if max_mtime is None else max(max_mtime, mtime)
    entries.sort(key=lambda e: e["path_rel"])
    created_at = datetime.fromtimestamp(max_mtime or 0).isoformat()
    return {
        "version": 1,
        "created_at": created_at,
        "base_path_rel": normalize_rel(base, base.parent),
        "entries": entries,
    }
