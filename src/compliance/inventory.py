import hashlib
import os
from datetime import datetime
from pathlib import Path

EXCLUDE = {".DS_Store", "Thumbs.db", "__pycache__"}
EXCLUDE_EXT = {".pyc"}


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
        dirs[:] = [d for d in dirs if d not in EXCLUDE]
        for fname in files:
            if fname in EXCLUDE or any(fname.endswith(ext) for ext in EXCLUDE_EXT):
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
            except Exception:
                size = 0
                sha = ""
                mtime = None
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
