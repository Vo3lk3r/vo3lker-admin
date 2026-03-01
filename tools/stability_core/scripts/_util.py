\
from __future__ import annotations
import json, hashlib
from pathlib import Path
from typing import Any

def load_json(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8", errors="ignore"))

def save_json(p: Path, obj: Any) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")

def sha256_file(p: Path, max_bytes: int = 5_000_000) -> str:
    h = hashlib.sha256()
    b = p.read_bytes()
    h.update(b[:max_bytes])
    return h.hexdigest()

def is_nonempty_text(p: Path, min_chars: int = 20) -> bool:
    try:
        t = p.read_text(encoding="utf-8", errors="ignore").strip()
        return len(t) >= min_chars
    except Exception:
        return False

def norm_glob(s: str) -> str:
    return s.replace("\\", "/").strip()
