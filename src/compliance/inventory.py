import hashlib
import os
from pathlib import Path
from datetime import datetime

EXCLUDE = {'.DS_Store', 'Thumbs.db', '__pycache__'}
EXCLUDE_EXT = {'.pyc'}

def normalize_rel(path: Path, base: Path) -> str:
    rel = os.path.relpath(str(path), str(base))
    return rel.replace('\\', '/')

def build_inventory(folder: Path, base: Path, debug_paths: bool = False) -> dict:
    entries = []
    for root, dirs, files in os.walk(folder):
        # Exclude noise dirs
        dirs[:] = [d for d in dirs if d not in EXCLUDE]
        for fname in files:
            if fname in EXCLUDE or any(fname.endswith(ext) for ext in EXCLUDE_EXT):
                continue
            fpath = Path(root) / fname
            rel = normalize_rel(fpath, base)
            if not debug_paths and (os.path.isabs(rel) or '..' in rel):
                continue
            try:
                size = fpath.stat().st_size
                with open(fpath, 'rb') as f:
                    sha = hashlib.sha256(f.read()).hexdigest()
            except Exception:
                size = 0
                sha = ''
            kind = fpath.suffix.lstrip('.') if fpath.suffix else 'file'
            entries.append({
                'path_rel': rel,
                'bytes': size,
                'sha256': sha,
                'kind': kind,
            })
    entries.sort(key=lambda e: e['path_rel'])
    return {
        'version': 1,
        'created_at': datetime.now().isoformat(),
        'base_path_rel': normalize_rel(base, base.parent),
        'entries': entries
    }
