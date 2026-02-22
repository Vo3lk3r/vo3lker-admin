#!/usr/bin/env python3

from __future__ import annotations

import argparse
import re
from pathlib import Path

PATTERNS = [
    ("aws_access_key_id", r"\bAKIA[0-9A-Z]{16}\b"),
    ("aws_secret_key", r"(?i)\baws(.{0,20})?['\"][0-9a-zA-Z/+=]{40}['\"]\b"),
    ("generic_api_key", r"(?i)\b(api[_-]?key|token|secret)\b\s*[:=]\s*['\"][^'\"]{8,}['\"]"),
    ("private_key_block", r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    ("github_pat", r"\bghp_[A-Za-z0-9]{36}\b"),
]

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}


def scan_file(path: Path) -> list[str]:
    try:
        data = path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return []
    hits: list[str] = []
    for name, rx in PATTERNS:
        if re.search(rx, data):
            hits.append(name)
    return hits


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--max-mb", type=int, default=5)
    args = ap.parse_args()

    root = Path(args.root)
    findings: list[dict] = []
    for path in root.rglob("*"):
        if path.is_dir():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        try:
            if path.stat().st_size > args.max_mb * 1024 * 1024:
                continue
        except Exception:
            continue
        hits = scan_file(path)
        if hits:
            findings.append({"file": str(path), "hits": hits})

    if not findings:
        print("OK: no obvious secrets found")
        return

    print("BLOCKER: potential secrets found")
    for item in findings:
        print(f"- {item['file']}: {', '.join(item['hits'])}")


if __name__ == "__main__":
    main()
