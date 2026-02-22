#!/usr/bin/env python3

from __future__ import annotations

import argparse
import shutil
from datetime import datetime
from pathlib import Path


def _ignore_runtime_noise(src_dir: str, names: list[str]) -> set[str]:
    # Prevent recursive snapshot growth and local cache noise.
    ignored: set[str] = set()
    src_root = Path(src_dir)
    src_path = src_root.as_posix().replace("\\", "/")
    if src_path.endswith("/logs") or src_path.endswith("logs"):
        for name in names:
            if (src_root / name).is_dir():
                ignored.add(name)
    for name in names:
        if name in {"__pycache__"}:
            ignored.add(name)
        if name.endswith(".pyc") or name.endswith(".tmp") or name.endswith(".bak"):
            ignored.add(name)
    return ignored


def _make_ignore_for_copy(src: Path, dst: Path):
    src_abs = src.resolve()
    dst_abs = dst.resolve()
    blocked_top: set[str] = set()

    if dst_abs.is_relative_to(src_abs):
        rel = dst_abs.relative_to(src_abs)
        if rel.parts:
            blocked_top.add(rel.parts[0])

    def _ignore(src_dir: str, names: list[str]) -> set[str]:
        ignored = _ignore_runtime_noise(src_dir, names)
        src_dir_path = Path(src_dir).resolve()
        if src_dir_path == src_abs:
            for top in blocked_top:
                if top in names:
                    ignored.add(top)
        return ignored

    return _ignore


def copy_any(src: Path, dst: Path):
    if src.is_dir():
        ignore = _make_ignore_for_copy(src, dst)
        shutil.copytree(src, dst, dirs_exist_ok=True, ignore=ignore)
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--out", default="snapshots")
    args = ap.parse_args()

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    base = Path(args.out) / f"snapshot_{ts}"
    base.mkdir(parents=True, exist_ok=True)

    for p in args.paths:
        src = Path(p)
        if not src.exists():
            continue
        rel = src.as_posix().lstrip("./")
        dst = base / rel
        copy_any(src, dst)

    print(str(base))


if __name__ == "__main__":
    main()
