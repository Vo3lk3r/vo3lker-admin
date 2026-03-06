from __future__ import annotations

import os
from pathlib import Path


def resolve_root() -> Path:
    env_root = os.environ.get("VO3LKR_ROOT", "").strip()
    if env_root:
        try:
            candidate = Path(env_root).resolve()
            if (candidate / "01_CORE").exists():
                return candidate
        except Exception:
            pass

    candidate = Path(__file__).resolve().parents[2]
    if (candidate / "01_CORE").exists():
        return candidate

    return candidate


ROOT = resolve_root()
